"""Bounded Recorder queries with explicit empty buckets and pre-aggregation extrema."""

from datetime import UTC, datetime, time, timedelta
from statistics import fmean
from zoneinfo import ZoneInfo

from .contract import CONTRACT
from .devices import number

WINDOWS = ("rolling", "localDay")
AGGREGATIONS = ("mean", "min", "max", "last")


def intervals(query, now, zone):
    now = now.astimezone(UTC)
    if query["window"] == "localDay":
        today = now.astimezone(zone).date()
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
    records = await get_instance(hass).async_add_executor_job(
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
        (state.last_updated, number(state.state)) for state in records.get(entity, ())
    ]
    periods, extrema = buckets(
        samples, start, stop, binding["bucketMinutes"], binding["aggregation"]
    )
    state = hass.states.get(entity)
    unit = state.attributes.get("unit_of_measurement", "") if state else ""
    return {
        "status": "ready" if extrema else "unavailable",
        "points": periods,
        "unit": unit,
        "timeZone": hass.config.time_zone,
        "extrema": extrema,
        "reason": "" if extrema else "No readings in the selected interval",
    }
