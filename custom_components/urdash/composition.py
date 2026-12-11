"""Build optional typed card compositions from approved readings and brief cues."""

import re


def history_style(label, brief):
    query = {
        "window": "rolling",
        "hours": 24,
        "bucketMinutes": 60,
        "aggregation": "mean",
    }
    chart = {"shape": "sparkline", "showExtrema": True}
    label = label.casefold()
    if "seven daily bars" in brief and "activity" in label:
        query.update(
            window="localWeek", hours=168, bucketMinutes=1440, mode="statistics"
        )
        chart["shape"] = "bars"
    elif "focus sparkline" in brief and "focus" in label:
        query.update(
            window="localWeek", hours=168, bucketMinutes=1440, mode="statistics"
        )
    elif "recorder statistics" in brief:
        query.update(mode="statistics")
    if "history bars" in brief or "price bars" in brief and "price" in label:
        chart["shape"] = "bars"
        if "price" in label and (
            threshold := re.search(r"\bthreshold (\d{1,6})\b", brief)
        ):
            chart["thresholds"] = [
                {"atLeast": int(threshold[1]), "color": "#9b3427", "label": "Peak"}
            ]
    if "filled sparkline" in brief:
        chart["shape"] = "area"
    return query, chart


def decorate_reading(node, field, unit, brief):
    label = node["label"].casefold()
    if node["type"] == "slider" and "vertical slider" in brief:
        node["orientation"] = "vertical"
        node["surface"] = {
            "shadows": [
                {
                    "x": -2,
                    "y": -2,
                    "blur": 4,
                    "spread": 0,
                    "color": "#ffffff",
                    "inset": True,
                },
                {
                    "x": 2,
                    "y": 2,
                    "blur": 5,
                    "spread": 0,
                    "color": "#a8bbb5",
                    "inset": True,
                },
            ]
        }
    if node["type"] == "value" and field == "value" and unit == "%":
        if "segmented battery" in brief and "battery" in label:
            node.update(type="meter", shape="segments", min=0, max=100, segments=7)
        elif "charge bar" in brief and ("charge" in label or "battery" in label):
            node.update(type="meter", shape="bar", min=0, max=100)
        elif "liquid meter" in brief and "water" in label:
            node.update(type="meter", shape="liquidCircle", min=0, max=100)
        elif "tank and bar" in brief and "oil" in label:
            node.update(type="meter", shape="tank", min=0, max=100)
    if node["type"] == "switch" and "aus" in brief:
        node["stateStyle"] = {
            "default": {"text": "AN", "fill": "#276540"},
            "rules": [{"equals": False, "text": "AUS", "fill": "#276540"}],
        }


def add_habits(overview, bindings, catalog):
    parts = {}
    for key, binding in bindings.items():
        if binding["source"] != "entity" or binding["field"] != "value":
            continue
        label = catalog[binding["entityId"]]["label"]
        name, _, suffix = label.rpartition(" ")
        if name and suffix.casefold() in ("completed", "goal"):
            parts.setdefault(name, {})[suffix.casefold()] = key
    for index, (label, pair) in enumerate(parts.items()):
        if set(pair) != {"completed", "goal"}:
            continue
        key = f"habit_{index}"
        bindings[key] = {
            "source": "derived",
            "operation": "percentage",
            "inputs": [pair["completed"], pair["goal"]],
            "unit": "%",
        }
        overview.append(
            {
                "id": "meter_" + key,
                "type": "meter",
                "label": label,
                "shape": "ring",
                "bindingId": key,
                "min": 0,
                "max": 100,
            }
        )


def pair_sensor_histories(tiles, bindings):
    readings = {
        bindings[tile["bindingId"]]["entityId"]: tile
        for tile in tiles
        if tile["type"] == "value" and bindings[tile["bindingId"]]["source"] == "entity"
    }
    for chart in list(tiles):
        if chart["type"] != "chart" or chart["shape"] != "area":
            continue
        series = bindings[chart["bindingId"]]
        reading = readings.get(series["entityId"])
        if reading is None:
            continue
        index = tiles.index(reading)
        tiles.remove(chart)
        tiles[index] = {
            "id": "history_card_" + chart["id"],
            "type": "layer",
            "anchor": "top",
            "surface": {"paint": {"type": "solid", "color": "#ffffff"}, "radius": 12},
            "children": [reading, chart],
        }


def group_activity(tiles, bindings):
    groups = {}
    rings = [tile for tile in tiles if tile.get("shape") == "ring"]
    for tile in tiles:
        label = tile.get("label", "").casefold()
        if tile.get("shape") == "segments" and "battery" in label:
            groups["System"] = [tile]
        if tile["type"] == "chart":
            query = bindings[tile["bindingId"]]
            if query.get("window") == "localWeek" and tile["shape"] == "bars":
                groups["Activity"] = [tile]
            if query.get("window") == "localWeek" and tile["shape"] == "sparkline":
                groups["Focus"] = [tile]
    if set(groups) != {"Activity", "System", "Focus"} or not rings:
        return False
    groups["Habits"] = rings
    ungrouped = {item["bindingId"] for group in groups.values() for item in group}
    supporting = {
        member for ring in rings for member in bindings[ring["bindingId"]]["inputs"]
    }
    used_entities = {
        bindings[key]["entityId"]
        for key in ungrouped | supporting
        if "entityId" in bindings[key]
    }
    remainder = [
        tile
        for tile in tiles
        if tile.get("bindingId") not in ungrouped
        and bindings.get(tile.get("bindingId"), {}).get("entityId") not in used_entities
        and tile["id"] != "readings"
    ]
    tiles[:] = [
        {
            "id": "widget_" + label.lower(),
            "type": "layer",
            "anchor": "top",
            "children": [
                {"id": "heading_" + label.lower(), "type": "text", "text": label},
                *groups[label],
            ],
        }
        for label in ("Activity", "System", "Habits", "Focus")
    ] + remainder
    return True


def arrange(views, brief, theme, bindings):
    root = views[0]["root"]
    tiles = root["children"]
    if "16 columns" in brief:
        root["responsive"]["desktop"] = {"columns": 16}
        for tile in tiles:
            tile.setdefault("responsive", {}).setdefault("desktop", {})["placement"] = {
                "columns": 4
            }
    if "bottom dock" in brief or "clock rail" in brief:
        theme["navigation"] = {
            "phone": "dock",
            "tablet": "dock" if "bottom dock" in brief else "bar",
            "desktop": "rail",
        }
    if all(
        cue in brief for cue in ("seven daily bars", "habit ring", "focus sparkline")
    ) and group_activity(tiles, bindings):
        root["responsive"]["desktop"]["columns"] = 2
    if "filled sparkline" in brief:
        pair_sensor_histories(tiles, bindings)
        if (
            "wide light controls" in brief
            and len(views) == 2
            and any(tile["id"].startswith("history_card_") for tile in tiles)
        ):
            controls = views[1]["root"]["children"]
            tiles.extend(controls)
            views.pop()
            root["responsive"]["desktop"]["columns"] = 2
    if "gradient header" in brief:
        for profile, values in {
            "tablet": root["columns"],
            "desktop": root["responsive"]["desktop"]["columns"],
        }.items():
            tiles[0].setdefault("responsive", {}).setdefault(profile, {})[
                "placement"
            ] = {"columns": values}
        tiles[0]["surface"] = {
            "paint": {
                "type": "linear",
                "stops": [
                    {"position": 0, "color": "#c7e7ea"},
                    {"position": 100, "color": "#eff6de"},
                ],
            },
            "radius": 12,
        }
    if "pale raised" in brief or "translucent" in brief:
        surfaces = {
            "paint": {"type": "solid", "color": "#f6f8f4"},
            "radius": 12,
            "shadows": [{"x": 2, "y": 3, "blur": 8, "spread": 0, "color": "#c7d5d0"}],
        }
        if "translucent" in brief:
            root["surface"] = {
                "paint": {"type": "solid", "color": "#173333"},
                "radius": 12,
            }
            surfaces["paint"] = {
                "type": "translucent",
                "color": "#ffffff",
                "alpha": 0.9,
            }
        for tile in tiles:
            tile.setdefault("surface", surfaces)
    if "photo-backed" in brief:
        photo = next((tile for tile in tiles if tile["type"] == "image"), None)
        condition = next(
            (
                tile
                for tile in tiles
                if tile["type"] == "value"
                and bindings[tile["bindingId"]].get("field") == "condition"
            ),
            None,
        )
        if photo and condition:
            weather = bindings[condition["bindingId"]]["entityId"]
            forecasts = [
                tile
                for tile in tiles
                if tile["type"] == "chart"
                and bindings[tile["bindingId"]]["source"] == "forecast"
                and bindings[tile["bindingId"]]["entityId"] == weather
            ]
            tiles[:] = [
                tile
                for tile in tiles
                if tile not in [photo, condition, *forecasts]
                and tile["id"] != "readings"
            ]
            layer = {
                "id": "weather_feature",
                "type": "layer",
                "anchor": "bottom",
                "backdrop": {"assetId": photo["assetId"]},
                "children": [condition],
            }
            if forecasts:
                for chart in forecasts:
                    chart.pop("responsive", None)
                layer["children"].append(
                    {
                        "id": "weather_periods",
                        "type": "grid",
                        "columns": 2,
                        "responsive": {"phone": {"columns": 1}},
                        "children": forecasts,
                    }
                )
            if "16 columns" in brief:
                layer["responsive"] = {
                    "desktop": {"placement": {"columns": 10, "rows": 2}}
                }
                condition.pop("responsive", None)
            tiles.insert(0, layer)


def add_shortcuts(views, brief):
    shape = (
        "round"
        if "round shortcuts" in brief
        else "pill"
        if "shortcut pills" in brief
        else None
    )
    if not shape:
        return
    children = [
        {
            "id": f"shortcut_view_{index}",
            "type": "button",
            "label": view["title"],
            "viewId": view["id"],
            "shape": shape,
        }
        for index, view in enumerate(views[1:], 1)
    ]
    if "phone-system shortcut" in brief:
        children.append(
            {
                "id": "shortcut_phone_system",
                "type": "button",
                "label": "Phone controls",
                "shape": shape,
                "disabledReason": "No Home Assistant operation is available for this shortcut.",
            }
        )
    if children:
        views[0]["root"]["children"].append(
            {
                "id": "view_shortcuts",
                "type": "stack",
                "direction": "horizontal",
                "children": children,
            }
        )
