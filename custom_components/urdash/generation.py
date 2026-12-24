"""Deterministic provider for the first two-view acceptance fixture."""

import re
from hashlib import sha256

from .activity_widgets import widget_board
from .composition import (
    add_habits,
    add_shortcuts,
    arrange,
    decorate_reading,
    history_style,
    titled_layer,
)
from .contract import CONTRACT, Problem, validate
from .dark_board import dark_board
from .energy_board import energy_board
from .icon_catalog import ICON_REQUEST, add_bundled_icons
from .kiosk_board import kiosk_board
from .measurement_generation import add_measurements
from .phase_two import add_features
from .prompt_presentation import prepare_prompt_presentation
from .reference_tiles import assemble, assignments
from .sculpted_board import sculpted_board
from .sensor_history_board import sensor_history_board
from .spatial import arrange_floor_plan
from .ui_details import apply_details
from .utilities_board import utilities_board
from .wide_weather_board import wide_weather_board


def group_fans(controls, actions, catalog):
    fans = {}
    for control in controls:
        action = actions.get(control.get("actionId"))
        if action and action["entityId"].startswith("fan."):
            fans.setdefault(action["entityId"], []).append(control)
    if not 2 <= len(fans) <= 16:
        return False
    panels = []
    for entity, members in fans.items():
        key = sha256(entity.encode()).hexdigest()[:16]
        panels.append(
            {
                "id": "p" + key,
                "label": catalog[entity]["label"],
                "root": {"id": "stack_" + key, "type": "stack", "children": members},
            }
        )
    grouped = {item["id"] for items in fans.values() for item in items}
    controls[:] = [item for item in controls if item["id"] not in grouped]
    controls.append(
        {"id": "fan_controls", "type": "tabs", "label": "Fans", "panels": panels}
    )
    return True


def grid_flow(bindings, catalog, brief):
    import_positive = "import is positive" in brief
    export_positive = "export is positive" in brief
    candidates = [
        key
        for key, binding in bindings.items()
        if binding["source"] == "entity"
        and binding["field"] == "value"
        and catalog[binding["entityId"]].get("unit") in ("W", "kW")
    ]
    if import_positive == export_positive or len(candidates) != 1:
        return None
    return {
        "id": "grid_power_flow",
        "type": "flow",
        "label": "Grid power",
        "width": 240,
        "height": 64,
        "vertices": [
            {"id": "grid", "label": "Grid", "x": 32, "y": 35},
            {"id": "home", "label": "Home", "x": 208, "y": 35},
        ],
        "connections": [
            {
                "from": "grid",
                "to": "home",
                "bindingId": candidates[0],
                "positiveDirection": "forward" if import_positive else "reverse",
            }
        ],
    }


def media_state_icons(media, bindings, assets):
    states = [node for node in media if bindings[node["bindingId"]]["field"] == "state"]
    if not states:
        return
    icons = {
        "playing": [
            {
                "kind": "path",
                "commands": [
                    {"op": "M", "points": [6, 4]},
                    {"op": "L", "points": [20, 12]},
                    {"op": "L", "points": [6, 20]},
                    {"op": "Z", "points": []},
                ],
            }
        ],
        "paused": [
            {"kind": "rect", "x": x, "y": 4, "width": 4, "height": 16} for x in (6, 14)
        ],
    }
    rules = []
    for state, shapes in icons.items():
        asset_id = "media_" + state
        assets[asset_id] = {
            "type": "vector",
            "width": 24,
            "height": 24,
            "layers": [
                {
                    "id": "symbol",
                    "shapes": [{**shape, "fill": "accentColor"} for shape in shapes],
                }
            ],
        }
        rules.append({"equals": state, "assetId": asset_id})
    for node in states:
        node["stateStyle"] = {"default": {}, "rules": rules}


def fixture_document(project, catalog, *, content_fit=False):
    doc, diagnostics = _fixture_document(project, catalog)
    add_features(doc, project["brief"], catalog, diagnostics)
    add_measurements(doc, project["brief"], catalog, diagnostics)
    prepare_prompt_presentation(
        doc, project["brief"], catalog, diagnostics, content_fit=content_fit
    )
    return doc, diagnostics


def _fixture_document(project, catalog):
    if not catalog:
        raise Problem(
            "capability_unavailable",
            "Select an accessible supported entity.",
        )
    bindings, actions, diagnostics = {}, {}, []
    views = []
    for view_id, title in (("overview", "Overview"), ("lighting", "Lighting")):
        views.append(
            {
                "id": view_id,
                "title": title,
                "root": {
                    "id": view_id + "_grid",
                    "type": "grid",
                    "columns": 2,
                    "gap": "medium",
                    "responsive": {"phone": {"columns": 1}, "desktop": {"columns": 3}},
                    "children": [],
                },
            }
        )
    overview, lighting = (v["root"]["children"] for v in views)
    legacy = all(entity.split(".")[0] in ("light", "sensor") for entity in catalog)
    if not legacy:
        views[1]["title"] = "Controls"
    overview.append(
        {
            "id": "readings",
            "type": "text",
            "text": "Temperature readings" if legacy else "Readings",
        }
    )
    brief = project["brief"].casefold()
    if "clock" in brief or "greeting" in brief:
        overview.extend(
            [
                {
                    "id": "clock_time",
                    "type": "clock",
                    "label": "Time",
                    "display": "time",
                },
                {
                    "id": "clock_greeting",
                    "type": "clock",
                    "label": "Greeting",
                    "display": "greeting",
                },
            ]
        )
    reference_entities = set(assignments(brief).values())
    general_brief = re.sub(r"\b(?:annotation_chart|daily_series)=\S+", "", brief)
    wants_history = any(term in general_brief for term in ("history", "chart", "trend"))
    for entity, cap in sorted(catalog.items()):
        entity_key = sha256(entity.encode()).hexdigest()[:16]
        for field in cap["fields"]:
            key = f"b{entity_key}_{field}"
            bindings[key] = {"source": "entity", "entityId": entity, "field": field}
            dest = lighting if entity.startswith("light.") else overview
            node = {
                "id": "n" + key,
                "type": "value",
                "bindingId": key,
                "label": cap["label"]
                + (
                    " " + field.replace("_", " ")
                    if field not in ("value", "power", "active", "condition", "state")
                    else ""
                ),
            }
            if field in ("calendar_event", "camera_state"):
                node.update(type="details", label=cap["label"])
            for op in cap["operations"]:
                target, typ = CONTRACT["operations"][op]
                if target != field:
                    continue
                action_id = f"a{entity_key}_{field}"
                actions[action_id] = {"entityId": entity, "operation": op, "input": typ}
                node.update(
                    type={"boolean": "switch", "number": "slider", "enum": "select"}[
                        typ
                    ],
                    actionId=action_id,
                )
                dest = lighting
            if field == "media_position" and node["type"] == "value":
                node["playback"] = True
            decorate_reading(node, field, cap.get("unit"), brief)
            dest.append(node)
            if node.get("shape") == "tank":
                dest.append({**node, "id": node["id"] + "_bar", "shape": "bar"})
            if field == "condition":
                overview.append(
                    {
                        "id": f"icon_{key}",
                        "type": "icon",
                        "bindingId": key,
                        "label": cap["label"],
                    }
                )
            if (
                field == "value"
                and entity.startswith("sensor.")
                and wants_history
                and entity not in reference_entities
            ):
                history = f"history_{key}"
                query, style = history_style(cap["label"], brief)
                bindings[history] = {
                    "source": "history",
                    "entityId": entity,
                    "field": field,
                    **query,
                }
                overview.append(
                    {
                        "id": "n" + history,
                        "type": "chart",
                        "bindingId": history,
                        "label": cap["label"] + " history",
                        **style,
                    }
                )
        if any(
            cue in general_brief
            for cue in ("forecast", "weather", "sculpted mobile controls")
        ):
            for period in cap.get("forecastPeriods", []):
                key = f"forecast_{entity_key}_{period}"
                bindings[key] = {
                    "source": "forecast",
                    "entityId": entity,
                    "field": "condition",
                    "period": period,
                }
                overview.append(
                    {
                        "id": "n" + key,
                        "type": "chart",
                        "bindingId": key,
                        "label": cap["label"] + " " + period + " forecast",
                        "shape": "range" if period == "daily" else "line",
                    }
                )
        for operation in cap["operations"]:
            if CONTRACT["operations"][operation][1] != "none":
                continue
            action_id = f"a{entity_key}_{operation}"
            actions[action_id] = {
                "entityId": entity,
                "operation": operation,
                "input": "none",
            }
            lighting.append(
                {
                    "id": "n" + action_id,
                    "type": "button",
                    "actionId": action_id,
                    "label": f"{operation.replace('_', ' ').capitalize()} · {cap['label']}",
                }
            )
    if "open" in brief and any(
        term in brief for term in ("count", "summary", "security")
    ):
        contacts = [
            key
            for key, reading in bindings.items()
            if reading["source"] == "entity"
            and reading["field"] == "active"
            and catalog[reading["entityId"]].get("openingSensor")
        ]
        if 0 < len(contacts) <= 16:
            bindings["open_contacts"] = {
                "source": "derived",
                "operation": "countMatching",
                "inputs": contacts,
                "match": True,
                "unit": "",
            }
            overview.append(
                {
                    "id": "contact_count",
                    "bindingId": "open_contacts",
                    "type": "value",
                    "label": "Open doors and windows",
                }
            )
        else:
            diagnostics.append(
                "Select one through sixteen door or window sensors for the security summary."
            )
    if "habit ring" in brief:
        add_habits(overview, bindings, catalog)
    if "fan" in brief and "tab" in brief and not group_fans(lighting, actions, catalog):
        diagnostics.append(
            "Select two through sixteen controllable fans for tabbed controls."
        )
    if "power flow" in brief:
        if flow := grid_flow(bindings, catalog, brief):
            overview.append(flow)
        else:
            diagnostics.append(
                "Select one signed grid power sensor in W or kW and specify whether import or export is positive."
            )
    assets = {}
    if any(
        word in brief
        for word in ("photo", "image", "照片", "floor plan", "floorplan", "平面圖")
    ) and (
        project.get("images")
        or any(word in brief for word in ("photo", "image", "照片"))
    ):
        for image in project.get("images", {}).values():
            key = image["id"]
            assets[key] = {
                "type": "image",
                "width": image["width"],
                "height": image["height"],
            }
            overview.append(
                {
                    "id": key,
                    "type": "image",
                    "assetId": key,
                    "fit": "cover",
                    "alt": image["label"],
                }
            )
        if not assets:
            diagnostics.append(
                "Approve a project photo before generating a photo card."
            )
    device_brief = re.sub(r"\blight (?:background|theme|mode)\b", "", brief)
    has_explicit_lighting = any(term in device_brief for term in ("light", "two views"))
    if not lighting and not has_explicit_lighting:
        views.pop()
    elif not lighting:
        lighting.append(
            {
                "id": "no_lights",
                "type": "text",
                "text": "No lights in the approved scope."
                if legacy
                else "No controls in the approved scope.",
            }
        )
        diagnostics.append(
            "No supported light in scope."
            if legacy
            else "No supported control in scope."
        )
    if "bottom dock" in brief and "vertical slider" in brief and lighting:
        forecasts = [
            node
            for node in overview
            if bindings.get(node.get("bindingId"), {}).get("source") == "forecast"
        ]
        if forecasts and len(views) == 2:
            readings = [
                node
                for node in overview
                if node not in forecasts and node["id"] != "readings"
            ]
            vertical = [
                node for node in lighting if node.get("orientation") == "vertical"
            ]
            if len(vertical) == 2:
                weather = [
                    node
                    for node in readings
                    if bindings.get(node.get("bindingId"), {})
                    .get("entityId", "")
                    .startswith("weather.")
                ]
                media = [
                    node
                    for node in readings
                    if bindings.get(node.get("bindingId"), {})
                    .get("entityId", "")
                    .startswith("media_player.")
                ]
                media_state_icons(media, bindings, assets)
                transport = [
                    node
                    for node in lighting
                    if actions.get(node.get("actionId"), {})
                    .get("entityId", "")
                    .startswith("media_player.")
                    and node["type"] == "button"
                ]
                panels = [
                    titled_layer(id, label, entries)
                    for id, label, entries in (
                        ("current_weather", "Weather", weather),
                        ("media_playback", "Media", media + transport),
                    )
                    if entries
                ]
                for panel in panels:
                    panel["surface"] = {
                        "paint": {"type": "solid", "color": "#edf3ef"},
                        "radius": 16,
                        "shadows": [
                            {
                                "x": -3,
                                "y": -3,
                                "blur": 5,
                                "spread": 0,
                                "color": "#ffffff",
                            },
                            {
                                "x": 3,
                                "y": 3,
                                "blur": 6,
                                "spread": 0,
                                "color": "#c7d5d0",
                            },
                        ],
                    }
                overview[:] = [
                    *panels,
                    *[node for node in readings if node not in weather + media],
                    {
                        "id": "paired_levels",
                        "type": "grid",
                        "columns": 2,
                        "gap": "small",
                        "children": vertical,
                        "responsive": {"tablet": {"placement": {"columns": 2}}},
                    },
                    *[node for node in lighting if node not in vertical + transport],
                ]
            else:
                overview[:] = readings + lighting
            lighting[:] = forecasts
            views[1]["title"] = "Forecast"
    if legacy and not any(b.get("field") == "value" for b in bindings.values()):
        diagnostics.append("No temperature reading in scope.")
    doc = {
        "schemaVersion": 1,
        "title": project["title"],
        "defaultViewId": "lighting"
        if len(views) > 1 and "lighting first" in brief
        else "overview",
        "theme": {"accentColor": "#195e64", "density": "comfortable"},
        "views": views,
        "bindings": bindings,
        "actions": actions,
    }
    if utilities_board(doc, project["brief"], catalog):
        return doc, diagnostics
    arrange(views, brief, doc["theme"], bindings, actions)
    assemble(
        views[0]["root"],
        brief,
        bindings,
        actions,
        diagnostics,
        related=views[1]["root"] if len(views) > 1 else None,
    )
    if len(views) == 2 and not views[1]["root"]["children"]:
        views.pop()
    if len(views) == 1:
        doc["defaultViewId"] = views[0]["id"]
    if assets:
        doc["assets"] = assets
    arrange_floor_plan(doc, brief, project, catalog)
    if doc["views"][0]["root"]["type"] != "floorPlan":
        add_shortcuts(views, brief)
    if dark_board(doc, project["brief"], diagnostics):
        return doc, diagnostics
    if kiosk_board(doc, project["brief"], project, diagnostics):
        return doc, diagnostics
    if wide_weather_board(doc, project["brief"], catalog, project, diagnostics):
        return doc, diagnostics
    if sensor_history_board(doc, project["brief"], catalog, diagnostics):
        return doc, diagnostics
    if sculpted_board(doc, project["brief"], diagnostics):
        return doc, diagnostics
    energy_board(doc, brief, diagnostics)
    widget_board(doc, brief, diagnostics)
    if not (doc["theme"].get("energyBoard") or doc["theme"].get("widgetBoard")):
        apply_details(views, brief, bindings)
        if ICON_REQUEST.search(brief):
            add_bundled_icons(doc, catalog)
    return doc, diagnostics


def compose(project, catalog):
    doc, diagnostics = fixture_document(project, catalog)
    validate(doc, catalog)
    return doc, diagnostics
