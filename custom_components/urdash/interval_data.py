"""Read authorized tariffs and compute usage at local calendar boundaries."""

from datetime import UTC, datetime, time, timedelta
from itertools import pairwise
from math import floor, fsum
from zoneinfo import ZoneInfo

from .contract import finite
from .devices import number
from .measurement import CONSUMPTION_UNITS, convert_units, timestamp

UNAVAILABLE = {"status": "unavailable"}


def usage_bounds(window, now, zone):
    today = now.astimezone(zone).date()
    if window in ("localDay", "previousLocalDay"):
        first = today - timedelta(days=window == "previousLocalDay")
        last = first + timedelta(days=1)
    else:
        year = today.year - (window == "previousLocalYear")
        first = today.replace(year=year, month=1, day=1)
        last = first.replace(year=year + 1)
    return (
        datetime.combine(first, time.min, zone).astimezone(UTC),
        datetime.combine(last, time.min, zone).astimezone(UTC),
    )


def raw_increase(samples, start, end, unit, freshness):
    values = {
        stamp: number(value) if sample_unit == unit else None
        for stamp, value, sample_unit in samples
        if start - freshness <= stamp <= end
    }
    baseline = max((stamp for stamp in values if stamp <= start), default=None)
    if baseline is None or max(values) < end - freshness:
        return None
    amounts = [values[key] for key in sorted(values) if key >= baseline]
    if any(not finite(value) or value < 0 for value in amounts):
        return None
    return fsum(
        after - before if after >= before else after
        for before, after in pairwise(amounts)
    )


def sum_increase(records, start, end, complete):
    """Recorder row sums describe the end of each hourly bin."""
    if start.timestamp() % 3600 or complete and end.timestamp() % 3600:
        return None
    first = int(start.timestamp()) - 3600
    latest = floor(end.timestamp() / 3600) * 3600 - 3600
    values = {
        row["start"]: number(row.get("sum"))
        for row in records
        if first <= row["start"] <= latest
    }
    last = max(values, default=first)
    if last <= first or complete and last != latest:
        return None
    covered = [values.get(at) for at in range(first, int(last) + 1, 3600)]
    if any(not finite(value) for value in covered) or any(
        earlier > later for earlier, later in pairwise(covered)
    ):
        return None
    return covered[-1] - covered[0], datetime.fromtimestamp(last + 3600, UTC)


async def read_usage(hass, binding):
    if "recorder" not in hass.config.components or hass.is_stopping:
        return UNAVAILABLE
    from homeassistant.components.recorder import (
        get_instance,
        history,
        is_entity_recorded,
    )
    from homeassistant.components.recorder.statistics import (
        get_metadata,
        statistics_during_period,
    )

    entity = binding["entityId"]
    if not is_entity_recorded(hass, entity):
        return UNAVAILABLE
    state = hass.states.get(entity)
    if state is None or state.attributes.get("state_class") != "total_increasing":
        return UNAVAILABLE
    unit = state.attributes.get("unit_of_measurement")
    target = binding["unit"]
    if unit not in CONSUMPTION_UNITS or convert_units(1, unit, target) is None:
        return UNAVAILABLE
    now = datetime.now(UTC)
    start, end = usage_bounds(binding["window"], now, ZoneInfo(hass.config.time_zone))
    latest = min(now, end)
    if latest <= start:
        return UNAVAILABLE
    recorder = get_instance(hass)
    as_of = latest
    if binding["method"] == "states":
        gap = timedelta(minutes=binding.get("maxGapMinutes", 120))
        result = await recorder.async_add_executor_job(
            history.get_significant_states,
            hass,
            start - gap,
            latest + timedelta(microseconds=1),
            [entity],
            None,
            False,
            False,
            False,
            False,
        )
        samples = [
            (
                sample.last_updated,
                sample.state,
                sample.attributes.get("unit_of_measurement"),
            )
            for sample in (*result.get(entity, ()), state)
        ]
        change = raw_increase(samples, start, latest, unit, gap)
    else:
        if start.timestamp() % 3600 or now >= end and end.timestamp() % 3600:
            return UNAVAILABLE
        metadata = await recorder.async_add_executor_job(
            lambda: get_metadata(hass, statistic_ids={entity})
        )
        info = metadata.get(entity, (None, {}))[1]
        stat_unit = info.get("unit_of_measurement")
        if (
            not info.get("has_sum")
            or stat_unit not in CONSUMPTION_UNITS
            or convert_units(1, stat_unit, unit) is None
        ):
            return UNAVAILABLE
        result = await recorder.async_add_executor_job(
            statistics_during_period,
            hass,
            start - timedelta(hours=1),
            datetime.fromtimestamp(floor(latest.timestamp() / 3600) * 3600, UTC),
            {entity},
            "hour",
            None,
            {"sum"},
        )
        calculated = sum_increase(result.get(entity, ()), start, latest, now >= end)
        if calculated is None:
            return UNAVAILABLE
        change, as_of = calculated
    value = convert_units(change, unit, target)
    if value is None:
        return UNAVAILABLE
    return {
        "status": "ready",
        "value": value,
        "unit": target,
        "partial": as_of < end,
        "startsAt": start.isoformat(),
        "endsAt": end.isoformat(),
        "asOf": as_of.isoformat(),
        "timeZone": hass.config.time_zone,
    }


def tariff_day(records, now, zone):
    start, end = usage_bounds("localDay", now, zone)
    hour = timedelta(hours=1)
    values = {}
    for row in records:
        if not isinstance(row, dict):
            continue
        at, stop = timestamp(row.get("start")), timestamp(row.get("end"))
        value = number(row.get("value", row.get("price")))
        if at is None or stop is None or not finite(value):
            continue
        at, stop = at.astimezone(UTC), stop.astimezone(UTC)
        if not (
            start <= at < stop <= end and stop - at == hour and not (at - start) % hour
        ):
            continue
        values[at] = value if values.get(at, value) == value else None
    points = []
    for index in range((end - start) // hour):
        at = start + index * hour
        stop = at + hour
        phase = "elapsed" if stop <= now else "upcoming" if at > now else "current"
        points.append(
            {
                "time": at.isoformat(),
                "end": stop.isoformat(),
                "value": values.get(at),
                "tariffPhase": phase,
            }
        )
    return points


def read_tariff(hass, binding):
    state = hass.states.get(binding["entityId"])
    if state is None or state.state == "unavailable":
        return UNAVAILABLE
    rows = state.attributes.get(binding["attribute"])
    unit = state.attributes.get("unit_of_measurement")
    if (
        not isinstance(rows, list | tuple)
        or len(rows) > 192
        or not isinstance(unit, str)
        or not 0 < len(unit) <= 32
        or not unit.isprintable()
    ):
        return UNAVAILABLE
    points = tariff_day(rows, datetime.now(UTC), ZoneInfo(hass.config.time_zone))
    return {
        "status": "ready"
        if any(point["value"] is not None for point in points)
        else "unavailable",
        "points": points,
        "unit": unit,
        "timeZone": hass.config.time_zone,
        "published": True,
        "reason": ""
        if any(point["value"] is not None for point in points)
        else "No published tariff today",
    }
