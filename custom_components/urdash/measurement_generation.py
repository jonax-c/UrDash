"""Compile explicit measurement and series requests using the approved scope."""

import re

from .contract import Problem, iter_nodes
from .measurement import (
    timestamp,
    validate_data_binding,
    validate_measurement_node,
    validate_tank_recipe,
)


def arguments(brief, key):
    return [
        part.rstrip(".,")
        for part in re.findall(rf"(?<!\w){key}=(\S+)", brief, re.IGNORECASE)
    ]


def build_gauge(bindings, children, options, live, diagnostics):
    if not options("gauge"):
        return
    entity = options("gauge")[0]
    ref = live.get(entity)
    if not ref:
        diagnostics.append("Select an approved numeric gauge reading.")
        return
    scale = {}
    for name, field in (("gauge_target", "target"), ("gauge_capacity", "capacity")):
        if args := options(name):
            value, separator, unit = args[0].partition(":")
            try:
                if not separator:
                    raise ValueError
                scale[field] = {"value": float(value), "unit": unit}
            except ValueError:
                diagnostics.append("Provide a numeric gauge scale and unit.")
                return
    if args := options("gauge_scale"):
        source = live.get(args[0])
        if not source:
            diagnostics.append("The gauge range sensor is outside the approved scope.")
            return
        scale["bindingId"] = source
    gauge = {
        "id": "measured_liquid",
        "type": "meter",
        "label": "Measured liquid",
        "bindingId": ref,
        "shape": "liquidCircle",
        "min": 0,
        "fullScale": scale,
    }
    try:
        validate_measurement_node(gauge, "$", bindings)
    except Problem as error:
        diagnostics.append(str(error))
        return
    children.append(gauge)


def build_tanks(bindings, children, options, live, diagnostics):
    requested = options("tank")
    total = options("tank_total")
    if not requested and not total:
        return
    calibration = {}
    tanks = []
    try:
        for argument in requested:
            entity, table = argument.split(",", 1)
            points = [list(map(float, pair.split(":"))) for pair in table.split(";")]
            tanks.append({"bindingId": live[entity], "points": points})
        if tanks:
            calibration["tanks"] = tanks
        if total:
            calibration["totalId"] = live[total[0]]
        if args := options("tank_capacity_l"):
            calibration["capacityLiters"] = float(args[0])
    except (KeyError, ValueError):
        diagnostics.append(
            "Provide authorized tank levels and a valid height-to-liters table."
        )
        return
    inputs = [tank["bindingId"] for tank in tanks]
    if total:
        inputs.append(calibration["totalId"])
    recipe = {
        "source": "derived",
        "operation": "tankVolume",
        "inputs": inputs,
        "unit": "L",
        "calibration": calibration,
    }
    try:
        validate_tank_recipe(recipe, "$", bindings)
    except Problem as error:
        diagnostics.append(str(error))
        return
    bindings["calibrated_volume"] = recipe
    bindings["calibrated_percent"] = {**recipe, "operation": "tankPercent", "unit": "%"}
    children.extend(
        [
            {
                "id": "tank_liters",
                "type": "value",
                "label": "Tank volume",
                "bindingId": "calibrated_volume",
            },
            {
                "id": "tank_percent",
                "type": "meter",
                "label": "Tank capacity",
                "bindingId": "calibrated_percent",
                "shape": "tank",
                "min": 0,
                "max": 100,
            },
        ]
    )


def build_series(bindings, children, options, catalog, diagnostics):
    for index, argument in enumerate(options("usage")[:8]):
        parts = argument.split(",")
        if len(parts) not in (3, 4):
            diagnostics.append("Use usage=entity,window,unit[,method].")
            continue
        entity, window, unit = parts[:3]
        method = (
            parts[3]
            if len(parts) == 4
            else "statistics"
            if window.endswith("Year")
            else "states"
        )
        entry = {
            "source": "consumption",
            "entityId": entity,
            "field": "value",
            "window": window,
            "method": method,
            "unit": unit,
        }
        try:
            capability = catalog.get(entity, {})
            validate_data_binding(entry, "$", capability)
        except Problem as error:
            diagnostics.append(str(error))
            continue
        key = f"period_use_{index}"
        bindings[key] = entry
        children.append(
            {
                "id": key,
                "type": "periodUsage",
                "label": capability["label"] + " · " + window,
                "bindingId": key,
            }
        )
    if args := options("tariff"):
        entity, _, attribute = args[0].partition(",")
        capability = catalog.get(entity, {})
        entry = {
            "source": "tariff",
            "entityId": entity,
            "field": "value",
            "attribute": attribute or "raw_today",
        }
        try:
            validate_data_binding(entry, "$", capability)
        except Problem as error:
            diagnostics.append(str(error))
        else:
            key = "published_tariff"
            bindings[key] = entry
            children.append(
                {
                    "id": key,
                    "type": "chart",
                    "shape": "bars",
                    "label": "Published hourly tariff",
                    "bindingId": key,
                }
            )
    if args := options("daily_series"):
        parts = args[0].split(",")
        if len(parts) not in (5, 7):
            diagnostics.append(
                "Use daily_series=entity,offset,count,field,display[,min,max]."
            )
            return
        entity, offset, count, field, display = parts[:5]
        capability = catalog.get(entity, {})
        try:
            item = {
                "offset": int(offset),
                "count": int(count),
                "field": field,
                "display": display,
            }
            if len(parts) == 7:
                item.update(min=float(parts[5]), max=float(parts[6]))
        except ValueError:
            diagnostics.append("Provide valid daily slot numbers and meter bounds.")
            return
        if entity.startswith("weather.") and "daily" in capability.get(
            "forecastPeriods", ()
        ):
            entry = {
                "source": "forecast",
                "entityId": entity,
                "period": "daily",
                "field": "condition",
            }
            item["anchor"] = "today"
        elif entity.startswith("sensor.") and "value" in capability.get("fields", ()):
            entry = {
                "source": "history",
                "entityId": entity,
                "mode": "statistics",
                "field": "value",
                "window": "previousCalendarWeek",
                "hours": 168,
                "bucketMinutes": 1440,
                "aggregation": "mean",
            }
            item["anchor"] = "previousWeek"
        else:
            diagnostics.append("Select an approved daily forecast or Recorder sensor.")
            return
        key = "daily_items"
        node = {
            "id": key,
            "type": "seriesDay",
            "label": capability["label"] + " · Daily",
            "bindingId": key,
            "item": item,
        }
        try:
            validate_measurement_node(node, "$", {key: entry})
        except Problem as error:
            diagnostics.append(str(error))
            return
        bindings[key] = entry
        children.append(node)


def add_annotations(doc, options, diagnostics):
    rules = []
    if args := options("annotation_at"):
        if timestamp(args[0]) is None:
            diagnostics.append("Use an offset-aware annotation timestamp.")
        else:
            rules.append({"select": "timestamp", "timestamp": args[0]})
    if args := options("annotation_between"):
        start, _, stop = args[0].partition(",")
        a, b = timestamp(start), timestamp(stop)
        if a is None or b is None or a >= b:
            diagnostics.append("Use an ordered pair of offset-aware annotation bounds.")
        else:
            rules.append(
                {"select": "interval", "interval": {"from": start, "to": stop}}
            )
    if not rules:
        return
    scope = options("annotation_chart")
    charts = [
        node
        for view in doc["views"]
        for node in iter_nodes(view["root"])
        if node["type"] == "chart"
        and (
            not scope or doc["bindings"][node["bindingId"]].get("entityId") == scope[0]
        )
    ]
    if scope:
        # A generated tariff is the schedule source for this explicitly selected entity.
        tariff = [
            node
            for node in charts
            if doc["bindings"][node["bindingId"]]["source"] == "tariff"
        ]
        charts = tariff or charts
    if len(charts) != 1:
        diagnostics.append("Choose one chart for source-time annotations.")
        return
    chart = charts[0]
    chart["annotations"] = [*rules, *chart.get("annotations", [])][:4]


def add_measurements(document, brief, catalog, diagnostics):
    root = document["views"][0]["root"]
    if "children" not in root:
        return
    children = root["children"]
    bindings = document["bindings"]
    live = {
        entry["entityId"]: key
        for key, entry in bindings.items()
        if entry["source"] == "entity" and entry["field"] == "value"
    }

    def options(key):
        return arguments(brief, key)

    build_gauge(bindings, children, options, live, diagnostics)
    build_tanks(bindings, children, options, live, diagnostics)
    build_series(bindings, children, options, catalog, diagnostics)
    add_annotations(document, options, diagnostics)
