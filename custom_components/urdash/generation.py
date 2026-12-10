"""Deterministic provider for the first two-view acceptance fixture."""

from hashlib import sha256

from .contract import CONTRACT, Problem, validate


def fixture_document(project, catalog):
    if not catalog:
        raise Problem(
            "capability_unavailable",
            "Select an accessible temperature sensor or light.",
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
    overview.append({"id": "readings", "type": "text", "text": "Temperature readings"})
    for entity, cap in sorted(catalog.items()):
        entity_key = sha256(entity.encode()).hexdigest()[:16]
        for field in cap["fields"]:
            key = f"b{entity_key}_{field}"
            bindings[key] = {"source": "entity", "entityId": entity, "field": field}
            dest = overview if field == "value" else lighting
            node = {
                "id": "n" + key,
                "type": "value",
                "bindingId": key,
                "label": cap["label"]
                + (" brightness" if field == "brightness" else ""),
            }
            for op in cap["operations"]:
                target, typ = CONTRACT["operations"][op]
                if target != field:
                    continue
                action_id = f"a{entity_key}_{field}"
                actions[action_id] = {"entityId": entity, "operation": op, "input": typ}
                node.update(
                    type="switch" if typ == "boolean" else "slider", actionId=action_id
                )
            dest.append(node)
    if not lighting:
        lighting.append(
            {
                "id": "no_lights",
                "type": "text",
                "text": "No lights in the approved scope.",
            }
        )
        diagnostics.append("No supported light in scope.")
    if not any(b["field"] == "value" for b in bindings.values()):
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
    return doc, diagnostics


def compose(project, catalog):
    doc, diagnostics = fixture_document(project, catalog)
    validate(doc, catalog)
    return doc, diagnostics
