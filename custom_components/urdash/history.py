"""Bounded Recorder queries with explicit empty buckets and pre-aggregation extrema."""

from datetime import UTC, datetime, time, timedelta
from itertools import pairwise
from math import ceil
from statistics import fmean
from zoneinfo import ZoneInfo

from .contract import CONTRACT
from .devices import number

WINDOWS = ("rolling", "localDay", "previousLocalDay")
AGGREGATIONS = ("mean", "min", "max", "last")


def intervals(query, now, zone):
    now = now.astimezone(UTC)
    if query["window"] in ("localWeek", "previousCalendarWeek"):
        today = now.astimezone(zone).date()
        if query["window"] == "previousCalendarWeek":
            today -= timedelta(days=today.weekday())
        return tuple(
            datetime.combine(day, time(), zone).astimezone(UTC)
            for day in (today - timedelta(days=7), today)
        )
    if query["window"] in ("localDay", "previousLocalDay"):
        today = now.astimezone(zone).date()
        if query["window"] == "previousLocalDay":
            today -= timedelta(days=1)
        start = datetime.combine(today, time(), zone).astimezone(UTC)
        stop = datetime.combine(today + timedelta(days=1), time(), zone).astimezone(UTC)
        return start, stop
    return now - timedelta(hours=query["hours"]), now


def buckets(samples, start, end, minutes, aggregation):
    step = timedelta(minutes=minutes)
    amount = (end - start + step - timedelta(microseconds=1)) // step
    if amount > CONTRACT["maxSeriesPoints"]:
        return [], {}
    groups = [[] for _ in range(amount)]
    valid = sorted(
        (
            (stamp, value)
            for stamp, value in samples
            if start <= stamp < end and value is not None
        ),
        key=lambda sample: sample[0],
    )
    for stamp, value in valid:
        groups[(stamp - start) // step].append(value)
    reducer = {
        "mean": fmean,
        "min": min,
        "max": max,
        "last": lambda values: values[-1],
    }[aggregation]
    periods = [
        {
            "time": (start + i * step).isoformat(),
            "end": min(start + (i + 1) * step, end).isoformat(),
            "value": reducer(group) if group else None,
            "low": min(group) if group else None,
            "high": max(group) if group else None,
        }
        for i, group in enumerate(groups)
    ]
    extrema = {}
    if valid:
        for label, index in (("min", min), ("max", max)):
            value = index(value for _, value in valid)
            stamp = next(stamp for stamp, sample in valid if sample == value)
            extrema[label] = {"value": value, "time": stamp.isoformat()}
    return periods, extrema


def statistics_points(records, start, stop, minutes, aggregation, *, local_days=None):
    """Use aligned Recorder bins without attributing extrema to arbitrary times."""
    step = timedelta(minutes=minutes)
    key = "state" if aggregation == "last" else aggregation
    source = {row["start"]: row for row in records}
    points, extrema = [], {}
    windows = (
        local_days
        if local_days is not None
        else (
            (start + index * step, start + (index + 1) * step)
            for index in range(min((stop - start) // step, CONTRACT["maxSeriesPoints"]))
        )
    )
    for at, end in windows:
        record = source.get(at.timestamp(), {})
        value = number(record.get(key))
        low = number(record.get("min"))
        high = number(record.get("max"))
        points.append(
            {
                "time": at.isoformat(),
                "end": end.isoformat(),
                "value": value,
                "low": low,
                "high": high,
            }
        )
        for field, sample in (("min", low), ("max", high)):
            previous = extrema.get(field, {}).get("value")
            if sample is not None and (
                previous is None
                or (sample < previous if field == "min" else sample > previous)
            ):
                extrema[field] = {"value": sample, "time": None}
    return points, extrema if set(extrema) == {"min", "max"} else {}


async def read_statistics(hass, binding, recorder, start, stop):
    from homeassistant.components.recorder.statistics import statistics_during_period

    entity = binding["entityId"]
    minutes = binding["bucketMinutes"]
    aggregation = binding["aggregation"]
    local_days = None
    if minutes == 1440:
        zone = ZoneInfo(hass.config.time_zone)
        day = start.astimezone(zone).date()
        boundaries = [
            datetime.combine(day + timedelta(days=index), time(), zone).astimezone(UTC)
            for index in range(8)
        ]
        local_days = list(pairwise(boundaries))
    else:
        window_seconds = minutes * 60
        # Query only complete bins inside the requested window, including empty bins.
        first = ceil(start.timestamp() / window_seconds) * window_seconds
        last = int(stop.timestamp()) // window_seconds * window_seconds
        start, stop = (
            datetime.fromtimestamp(first, UTC),
            datetime.fromtimestamp(last, UTC),
        )
    if stop <= start:
        return [], {}
    fields = {"state"} if aggregation == "last" else {"mean", "min", "max"}
    records = await recorder.async_add_executor_job(
        statistics_during_period,
        hass,
        start,
        stop,
        {entity},
        {5: "5minute", 60: "hour", 1440: "day"}[minutes],
        None,
        fields,
    )
    return statistics_points(
        records.get(entity, []),
        start,
        stop,
        minutes,
        aggregation,
        local_days=local_days,
    )


async def read_history(hass, binding):
    if "recorder" not in hass.config.components or hass.is_stopping:
        return {"status": "unavailable", "reason": "Recorder history is unavailable"}
    from homeassistant.components.recorder import (
        get_instance,
        history,
        is_entity_recorded,
    )

    entity = binding["entityId"]
    if not is_entity_recorded(hass, entity):
        return {"status": "unavailable", "reason": "Recorder excluded this entity"}
    start, stop = intervals(binding, datetime.now(UTC), ZoneInfo(hass.config.time_zone))
    latest = min(stop, datetime.now(UTC))
    recorder = get_instance(hass)
    if binding.get("mode") == "statistics":
        periods, extrema = await read_statistics(hass, binding, recorder, start, latest)
    else:
        records = await recorder.async_add_executor_job(
            history.get_significant_states,
            hass,
            start,
            latest,
            [entity],
            None,
            False,
            False,
            False,
            True,
        )
        samples = [
            (state.last_updated, number(state.state))
            for state in records.get(entity, ())
        ]
        periods, extrema = buckets(
            samples, start, stop, binding["bucketMinutes"], binding["aggregation"]
        )
    ready = any(period["value"] is not None for period in periods)
    state = hass.states.get(entity)
    unit = state.attributes.get("unit_of_measurement", "") if state else ""
    return {
        "status": "ready" if ready else "unavailable",
        "points": periods,
        "unit": unit,
        "timeZone": hass.config.time_zone,
        "extrema": extrema,
        "reason": ""
        if ready
        else "Recorder has insufficient data in the selected interval",
    }
