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
        if "emergency" in label:
            node["surface"] = {"paint": {"type": "solid", "color": "#dceee0"}}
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


def titled_layer(key, label, children):
    return {
        "id": key,
        "type": "layer",
        "anchor": "top",
        "children": [
            {
                "id": key + "_heading",
                "type": "text",
                "headingLevel": 3,
                "text": label,
            },
            *children,
        ],
    }


def arrange_kiosk(views):
    overview, controls = (view["root"]["children"] for view in views)
    photo = next((node for node in overview if node["type"] == "image"), None)
    fan = next((node for node in controls if node["type"] == "tabs"), None)
    if not photo or not fan:
        return
    summary = [
        node for node in overview if node is not photo and node["id"] != "readings"
    ]
    if not summary:
        return
    photo["placement"] = {"aspectRatio": 0.75, "align": "start"}
    photo["responsive"] = {
        profile: {"placement": {"aspectRatio": 1, "align": "start"}}
        for profile in ("phone", "tablet")
    }
    controls.remove(fan)
    overview[:] = [photo, titled_layer("kiosk_status", "Room status", summary), fan]
    if not controls:
        views.pop()


def group_security(views, bindings, actions):
    tiles = views[0]["root"]["children"]
    contact = [node for node in tiles if node["id"] == "contact_count"]
    rooms = [
        node
        for node in tiles
        if bindings.get(node.get("bindingId"), {}).get("field") == "active"
    ]
    if not contact or not rooms:
        return
    readings = [
        node
        for node in tiles
        if node not in (*contact, *rooms) and node["id"] != "readings"
    ]
    favorites = []
    if len(views) == 2:
        controls = views[1]["root"]["children"]
        favorites = [
            node
            for node in controls
            if actions.get(node.get("actionId"), {}).get("operation")
            == "activate_scene"
        ]
        if favorites:
            controls[:] = [node for node in controls if node not in favorites]
            if not controls:
                views.pop()
    for node in readings:
        for band in node.get("thresholds", []):
            band["color"] = "#f2a28d"
    energy = titled_layer("security_energy", "Energy", readings)
    for profile, columns in (("desktop", 3), ("tablet", 2)):
        energy.setdefault("responsive", {})[profile] = {
            "placement": {"columns": columns}
        }
    charts = [node for node in readings if node["type"] == "chart"]
    if charts and len(readings) > len(charts):
        energy["children"] = [
            energy["children"][0],
            {
                "id": "energy_summary",
                "type": "grid",
                "columns": 2,
                "responsive": {"phone": {"columns": 1}},
                "children": readings,
            },
        ]
    tiles[:] = [
        energy,
        *(
            [titled_layer("security_favorites", "Favorites", favorites)]
            if favorites
            else []
        ),
        titled_layer("security_status", "Status", contact),
        titled_layer("security_rooms", "Rooms", rooms),
    ]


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
    groups["Habits"] = [
        {
            "id": "habit_rings",
            "type": "grid",
            "columns": 2,
            "gap": "small",
            "children": rings,
        }
    ]
    tiles[:] = [
        titled_layer("widget_" + label.lower(), label, groups[label])
        for label in ("Activity", "System", "Habits", "Focus")
    ] + remainder
    return True


def arrange_heating(views, theme, bindings, actions):
    tiles = views[0]["root"]["children"]
    controls = views[1]["root"]["children"]
    heating = [
        node
        for node in tiles + controls
        if (
            bindings.get(node.get("bindingId"), {})
            or actions.get(node.get("actionId"), {})
        )
        .get("entityId", "")
        .startswith("climate.")
    ]
    utilities = [
        node
        for node in tiles
        if node["type"] in ("value", "meter")
        and any(
            term in node["label"].casefold() for term in ("water", "annual", "daily")
        )
    ]
    equipment = [node for node in controls if node not in heating]
    for node in equipment:
        if node["type"] == "switch" and "emergency" in node["label"].casefold():
            node.setdefault("surface", {})["paint"] = {
                "type": "solid",
                "color": "#1a4b3b",
            }
    status = [
        node
        for node in tiles
        if bindings.get(node.get("bindingId"), {})
        .get("entityId", "")
        .startswith("vacuum.")
    ]
    remaining = [
        node
        for node in tiles
        if node not in heating + utilities + status
        and node["id"] not in ("readings", "clock_greeting")
    ]
    tiles[:] = [
        *([titled_layer("heating_status", "Heating", heating)] if heating else []),
        *remaining,
        *(
            [titled_layer("utility_status", "Utilities", utilities)]
            if utilities
            else []
        ),
    ]
    if equipment or status:
        section = titled_layer(
            "equipment_status",
            "Equipment",
            [
                {
                    "id": "equipment_controls",
                    "type": "grid",
                    "columns": 2,
                    "gap": "small",
                    "responsive": {"phone": {"columns": 1}},
                    "children": status + equipment,
                }
            ],
        )
        section["responsive"] = {"desktop": {"placement": {"columns": 2}}}
        tiles.append(section)
    theme.update(colorScheme="dark", accentColor="#84d4d1", density="compact")
    views.pop()


def arrange(views, brief, theme, bindings, actions):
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
    if "clock rail" in brief:
        theme["navigationClock"] = True
        tiles[:] = [node for node in tiles if node["id"] != "clock_time"]
    if "filled sparkline" in brief:
        pair_sensor_histories(tiles, bindings)
        if (
            "wide light controls" in brief
            and len(views) == 2
            and any(tile["id"].startswith("history_card_") for tile in tiles)
        ):
            controls = views[1]["root"]["children"]
            clocks = [node for node in tiles if node["type"] == "clock"]
            sensors = [node for node in tiles if node["id"].startswith("history_card_")]
            others = [
                node
                for node in tiles
                if node not in clocks + sensors and node["id"] != "readings"
            ]
            tiles[:] = [
                *([titled_layer("sensor_greeting", "Home", clocks)] if clocks else []),
                {
                    "id": "sensor_pair",
                    "type": "grid",
                    "columns": 2,
                    "gap": "small",
                    "children": sensors,
                },
                *others,
                titled_layer("room_lights", "Lights", controls),
            ]
            views.pop()
            root.update(
                columns=1,
                responsive={"phone": {"columns": 1}, "desktop": {"columns": 1}},
            )
    if "room photo" in brief and "tabbed fan" in brief and len(views) == 2:
        arrange_kiosk(views)
    if "dark overview" in brief and "translucent" in brief:
        group_security(views, bindings, actions)
        theme.update(colorScheme="dark", accentColor="#84d4d1")
    if "tank and bar" in brief:
        tank = [node for node in tiles if node.get("shape") == "tank"]
        if tank:
            pair = [
                node for node in tiles if node.get("bindingId") == tank[0]["bindingId"]
            ]
            index = tiles.index(tank[0])
            tiles[:] = [node for node in tiles if node not in pair]
            tiles.insert(index, titled_layer("oil_storage", "Oil storage", pair))
        batteries = [
            node
            for node in tiles
            if node["type"] == "value" and "battery" in node["label"].casefold()
        ]
        if batteries:
            tiles[:] = [node for node in tiles if node not in batteries]
            tiles.append(titled_layer("battery_status", "Battery", batteries))
    if (
        "clock rail" in brief
        and "controls on the same page" in brief
        and len(views) == 2
    ):
        arrange_heating(views, theme, bindings, actions)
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
                    {"position": 0, "color": "#b7c9fa"},
                    {"position": 100, "color": "#f0b9d8"},
                ],
            },
            "radius": 12,
        }
        if "lighting on the same page" in brief and len(views) == 2:
            controls = views[1]["root"]["children"]
            lighting = titled_layer(
                "energy_lights",
                "Lighting",
                [
                    {
                        "id": "energy_light_tiles",
                        "type": "grid",
                        "columns": 3,
                        "responsive": {"phone": {"columns": 1}},
                        "children": controls,
                    }
                ],
            )
            lighting["responsive"] = {
                "tablet": {"placement": {"columns": 2}},
                "desktop": {"placement": {"columns": 3}},
            }
            flow = next((node for node in tiles if node["type"] == "flow"), None)
            if flow:
                header = tiles[0]
                header.update(
                    text="Energy and lighting", headingLevel=2, role="headline"
                )
                header["surface"]["paint"]["stops"] = [
                    {"position": 0, "color": "#503880"},
                    {"position": 100, "color": "#8d3168"},
                ]
                theme.update(colorScheme="dark", accentColor="#bca7f3")
                entity = bindings[flow["connections"][0]["bindingId"]]["entityId"]
                energy = [
                    node
                    for node in tiles[1:]
                    if node is flow
                    or bindings.get(node.get("bindingId"), {}).get("entityId") == entity
                ]
                environment = [node for node in tiles[1:] if node not in energy]
                power = titled_layer("energy_power", "Grid", energy)
                power["responsive"] = {"desktop": {"placement": {"columns": 2}}}
                tiles[:] = [
                    header,
                    titled_layer("energy_environment", "Environment", environment),
                    power,
                ]
            tiles.append(lighting)
            views.pop()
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
        if theme.get("colorScheme") == "dark":
            surfaces = {
                "paint": {"type": "translucent", "color": "#244344", "alpha": 0.86},
                "radius": 12,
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
            condition["responsive"] = {
                profile: {"placement": {"align": "start"}}
                for profile in ("phone", "tablet")
            }
            layer = {
                "id": "weather_feature",
                "type": "layer",
                "anchor": "top",
                "children": [
                    {
                        "id": "weather_photo",
                        "type": "layer",
                        "anchor": "bottom",
                        "placement": {"aspectRatio": 2.2},
                        "surface": {"radius": 12},
                        "backdrop": {
                            "assetId": photo["assetId"],
                            "focalPoint": photo.get("focalPoint", [50, 50]),
                        },
                        "children": [condition],
                    }
                ],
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
            tiles.insert(0, layer)
            if "media" in brief and "16 columns" in brief and len(views) == 2:
                controls = views[1]["root"]["children"]
                media_status = [
                    node
                    for node in tiles
                    if bindings.get(node.get("bindingId"), {})
                    .get("entityId", "")
                    .startswith("media_player.")
                ]
                media_controls = [
                    node
                    for node in controls
                    if actions.get(node.get("actionId"), {})
                    .get("entityId", "")
                    .startswith("media_player.")
                ]
                if media_status or media_controls:
                    tiles[:] = [node for node in tiles if node not in media_status]
                    feature = titled_layer(
                        "weather_media", "Media", media_status + media_controls
                    )
                    feature["responsive"] = {
                        "desktop": {"placement": {"columns": 6, "rows": 2}}
                    }
                    tiles.insert(1, feature)
                    controls[:] = [
                        node for node in controls if node not in media_controls
                    ]
                    if not controls:
                        views.pop()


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
        root = views[0]["root"]["children"]
        status = next((node for node in root if node["id"] == "kiosk_status"), None)
        (status["children"] if status else root).append(
            {
                "id": "view_shortcuts",
                "type": "stack",
                "direction": "horizontal",
                "children": children,
            }
        )
