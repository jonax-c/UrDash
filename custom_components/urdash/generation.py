"""Deterministic provider for the first two-view acceptance fixture."""

from hashlib import sha256

from .contract import CONTRACT, Problem, validate


def fixture_document(project, catalog):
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
    wants_history = any(term in brief for term in ("history", "chart", "trend"))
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
            dest.append(node)
            if field == "condition":
                overview.append(
                    {
                        "id": f"icon_{key}",
                        "type": "icon",
                        "bindingId": key,
                        "label": cap["label"],
                    }
                )
            if field == "value" and entity.startswith("sensor.") and wants_history:
                history = f"history_{key}"
                bindings[history] = {
                    "source": "history",
                    "entityId": entity,
                    "field": field,
                    "window": "rolling",
                    "hours": 24,
                    "bucketMinutes": 60,
                    "aggregation": "mean",
                }
                overview.append(
                    {
                        "id": "n" + history,
                        "type": "chart",
                        "bindingId": history,
                        "label": cap["label"] + " history",
                        "shape": "sparkline",
                        "showExtrema": True,
                    }
                )
        if "forecast" in brief or "weather" in brief:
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
    images = {}
    if any(word in brief for word in ("photo", "image", "照片")):
        for image in project.get("images", {}).values():
            key = image["id"]
            images[key] = {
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
        if not images:
            diagnostics.append(
                "Approve a project photo before generating a photo card."
            )
    if not lighting:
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
    if legacy and not any(b["field"] == "value" for b in bindings.values()):
        diagnostics.append("No temperature reading in scope.")
    doc = {
        "schemaVersion": 1,
        "title": project["title"],
        "defaultViewId": "lighting"
        if "lighting first" in project["brief"].casefold()
        else "overview",
        "theme": {"accentColor": "#195e64", "density": "comfortable"},
        "views": views,
        "bindings": bindings,
        "actions": actions,
    }
    if images:
        doc["assets"] = images
    return doc, diagnostics


def compose(project, catalog):
    doc, diagnostics = fixture_document(project, catalog)
    validate(doc, catalog)
    return doc, diagnostics
