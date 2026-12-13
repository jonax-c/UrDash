"""Data contracts for read-only Phase 2 measurements and series."""

import re
from bisect import bisect_right
from datetime import datetime
from itertools import pairwise
from math import fsum

from .contract import CONTRACT, finite, record, require

TARIFF_ATTRIBUTES = ("raw_today", "prices", "tariffs")
WINDOWS = ("localDay", "previousLocalDay", "localYear", "previousLocalYear")
TANK_RECIPES = ("tankVolume", "tankPercent")
SERIES_SOURCES = ("history", "forecast", "tariff")
DATA_SOURCES = ("consumption", "tariff")
UNITS = CONTRACT["measurementUnits"]
CONSUMPTION_UNITS = ("L", "m³", "Wh", "kWh")
TIMESTAMP = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])"
)


def convert_units(value, source, target):
    if not finite(value):
        return None
    if source == target:
        return value
    for family in UNITS:
        if source in family and target in family:
            result = value * family[source] / family[target]
            return result if finite(result) else None
    return None


def timestamp(value):
    if not isinstance(value, str) or not TIMESTAMP.fullmatch(value):
        return None
    try:
        result = datetime.fromisoformat(value)
        if result.tzinfo is not None:
            return result
    except ValueError:
        pass
    return None


def validate_data_binding(binding, path, capability):
    source = binding["source"]
    require(
        binding["entityId"].startswith("sensor.") and binding["field"] == "value",
        path,
        "Use an approved numeric sensor for this data source",
    )
    unit = capability.get("unit")
    if source == "tariff":
        require(
            binding["attribute"] in TARIFF_ATTRIBUTES
            and binding["attribute"] in capability.get("tariffAttributes", ())
            and isinstance(unit, str)
            and 0 < len(unit) <= 32
            and unit.isprintable(),
            path,
            "Select an advertised tariff attribute and its declared unit",
        )
        return
    method, window, requested = binding["method"], binding["window"], binding["unit"]
    gap = binding.get("maxGapMinutes", 120)
    require(
        capability.get("stateClass") == "total_increasing"
        and unit in CONSUMPTION_UNITS
        and requested in CONSUMPTION_UNITS
        and convert_units(1, unit, requested) is not None,
        path,
        "Select a compatible total_increasing meter and output unit",
    )
    require(
        window in WINDOWS
        and method in ("states", "statistics")
        and (method == "statistics" or window.endswith("Day"))
        and ("maxGapMinutes" not in binding or method == "states")
        and type(gap) is int
        and 5 <= gap <= 1440,
        path,
        "Invalid consumption window, Recorder method or sample freshness",
    )


def validate_measurement_node(node, path, bindings):
    if "fullScale" in node:
        scale = node["fullScale"]
        key = path + ".fullScale"
        record(scale, key, (), ("target", "capacity", "bindingId"))
        require("max" not in node, key, "Use a fixed max or a full-scale source")
        for field in ("target", "capacity"):
            if field in scale:
                item = scale[field]
                record(item, key + "." + field, ("value", "unit"))
                require(
                    finite(item["value"])
                    and item["value"] > 0
                    and isinstance(item["unit"], str)
                    and len(item["unit"]) <= 24
                    and (not item["unit"] or item["unit"].isprintable()),
                    key + "." + field,
                    "Expected a positive scale and explicit unit",
                )
        if "bindingId" in scale:
            ref = scale["bindingId"]
            member = bindings.get(ref, {}) if isinstance(ref, str) else {}
            require(
                ref != node.get("bindingId")
                and member.get("source") == "entity"
                and CONTRACT["fieldTypes"].get(member.get("field")) == "number",
                key + ".bindingId",
                "Expected a distinct live numeric scale binding",
            )

    ref = node.get("bindingId")
    binding = bindings.get(ref, {}) if isinstance(ref, str) else {}
    source = binding.get("source")
    if source == "consumption" or node["type"] == "periodUsage":
        require(
            source == "consumption" and node["type"] == "periodUsage",
            path + ".bindingId",
            "A period usage card requires a consumption binding",
        )
    if source == "tariff":
        require(
            node["type"] == "chart",
            path + ".bindingId",
            "A tariff binding requires a chart",
        )
    if node["type"] != "seriesDay":
        return
    require(
        source == "forecast"
        and binding["period"] == "daily"
        or source == "history"
        and binding["bucketMinutes"] == 1440
        and binding["window"] in ("localWeek", "previousCalendarWeek"),
        path + ".bindingId",
        "Expected a daily forecast or daily Recorder buckets",
    )
    item = node["item"]
    record(
        item,
        path + ".item",
        ("anchor", "offset", "count", "field", "display"),
        ("min", "max"),
    )
    offset, count, field, display = (
        item[key] for key in ("offset", "count", "field", "display")
    )
    require(
        (
            item["anchor"] in ("today", "seriesStart")
            or item["anchor"] == "previousWeek"
            and source == "history"
        )
        and type(offset) is int
        and type(count) is int
        and 0 <= offset < 14
        and 1 <= count <= 14
        and offset + count <= 14
        and (
            field == "value"
            or source == "forecast"
            and field in ("low", "high", "precipitationProbability")
        )
        and display in ("value", "meter", "weather")
        and (
            display != "weather"
            or source == "forecast"
            and field != "precipitationProbability"
        ),
        path + ".item",
        "Invalid daily range, field or presentation",
    )
    require(
        finite(item.get("min"))
        and finite(item.get("max"))
        and item["min"] < item["max"]
        if display == "meter"
        else "min" not in item and "max" not in item,
        path + ".item",
        "Only meter children require ordered numeric bounds",
    )


def validate_tank_recipe(binding, path, bindings):
    unit = binding["unit"]
    info = binding.get("calibration")
    record(info, path + ".calibration", (), ("totalId", "capacityLiters", "tanks"))
    tanks = info.get("tanks", [])
    require(
        (
            binding["operation"] == "tankVolume"
            and unit in ("L", "m³")
            or binding["operation"] == "tankPercent"
            and unit == "%"
        )
        and isinstance(tanks, list)
        and len(tanks) <= 8,
        path + ".calibration",
        "Invalid tank count or output unit",
    )
    if "capacityLiters" in info:
        require(
            finite(info["capacityLiters"]) and info["capacityLiters"] > 0,
            path + ".calibration.capacityLiters",
            "Expected a positive rated capacity",
        )
    refs = []
    if "totalId" in info:
        refs.append(info["totalId"])
    for index, tank in enumerate(tanks):
        key = f"{path}.calibration.tanks[{index}]"
        record(tank, key, ("bindingId", "points"))
        refs.append(tank["bindingId"])
        points = tank["points"]
        require(
            isinstance(points, list)
            and 2 <= len(points) <= 32
            and all(
                isinstance(pair, list)
                and len(pair) == 2
                and all(finite(n) and n >= 0 for n in pair)
                for pair in points
            ),
            key + ".points",
            "Expected 2–32 finite height/volume pairs",
        )
        require(
            points[0][1] == 0
            and points[-1][1] > 0
            and all(a[0] < b[0] and a[1] <= b[1] for a, b in pairwise(points)),
            key + ".points",
            "Height must increase and liters must rise from zero without decreasing",
        )
    require(
        bool(refs)
        and all(isinstance(ref, str) and ref in binding["inputs"] for ref in refs)
        and len(set(refs)) == len(refs)
        and set(refs) == set(binding["inputs"])
        and all(bindings[ref]["source"] == "entity" for ref in refs)
        and len({bindings[ref]["entityId"] for ref in refs}) == len(refs),
        path + ".calibration",
        "Use distinct approved live sensors for aggregate and tanks",
    )


def calibrated_volume(height, points):
    if height is None or not points[0][0] <= height <= points[-1][0]:
        return None
    index = bisect_right(points, height, key=lambda point: point[0])
    if index == len(points):
        return points[-1][1]
    bottom, top = points[index - 1], points[index]
    return bottom[1] + (height - bottom[0]) / (top[0] - bottom[0]) * (
        top[1] - bottom[1]
    )


def evaluate_tanks(binding, values):
    info = binding["calibration"]
    tanks = info.get("tanks", ())
    unit = binding["unit"]

    def measured(ref, target_unit):
        sample = values.get(ref, {})
        if sample.get("status") == "ready":
            return convert_units(sample.get("value"), sample.get("unit"), target_unit)
        return None

    total = measured(info.get("totalId"), "L")
    if total is None or total < 0:
        parts = [
            calibrated_volume(measured(tank["bindingId"], "mm"), tank["points"])
            for tank in tanks
        ]
        if not parts or any(part is None for part in parts):
            return {"status": "unavailable"}
        total = fsum(parts)
    if binding["operation"] == "tankPercent":
        capacity = info.get("capacityLiters") or fsum(
            tank["points"][-1][1] for tank in tanks
        )
        result = total / capacity * 100 if capacity else None
    else:
        result = convert_units(total, "L", unit)
    return (
        {"status": "ready", "value": result, "unit": unit}
        if finite(result)
        else {"status": "unavailable"}
    )
