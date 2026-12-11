"""Compose and edit floor plans using the project's approved devices."""

from math import ceil, sqrt

from .contract import CONTRACT, Problem, iter_nodes, record, require


def arrange_floor_plan(doc, brief, project, catalog):
    if not any(term in brief for term in ("floor plan", "floorplan", "平面圖")):
        return
    photos = project.get("images", {})
    nodes = [node for view in doc["views"] for node in view["root"]["children"]]
    photo = next(
        (
            node
            for node in nodes
            if node["type"] == "image"
            and any(
                term in photos[node["assetId"]]["label"].casefold()
                for term in ("floor plan", "floorplan", "平面圖")
            )
            and 0.5
            <= doc["assets"][node["assetId"]]["width"]
            / doc["assets"][node["assetId"]]["height"]
            <= 2.5
        ),
        None,
    )
    grouped = {}
    for node in nodes:
        if node is photo or node["id"] in ("readings", "no_lights"):
            continue
        action = doc["actions"].get(node.get("actionId"), {})
        binding = doc["bindings"].get(node.get("bindingId"), {})
        capability = catalog.get(action.get("entityId") or binding.get("entityId"), {})
        label = capability.get("area") or capability.get("label") or "Other devices"
        grouped.setdefault(label, []).append(node)
    if not grouped:
        return
    limit = CONTRACT["maxFloorRooms"]
    rooms = list(grouped.items())
    if len(rooms) > limit:
        overflow = [node for _, children in rooms[limit - 1 :] for node in children]
        rooms = [*rooms[: limit - 1], ("More devices", overflow)]
    columns = min(3, ceil(sqrt(len(rooms))))
    rows = ceil(len(rooms) / columns)
    width, height = 100 // columns, 100 // rows
    panels = []
    for index, (label, children) in enumerate(rooms):
        room = f"room_{index + 1}"
        for child in children:
            child.pop("placement", None)
            for profile in child.get("responsive", {}).values():
                profile.pop("placement", None)
        panels.append(
            {
                "id": room,
                "label": label,
                "region": {
                    "x": (index % columns) * width + 1,
                    "y": (index // columns) * height + 1,
                    "width": width - 2,
                    "height": height - 2,
                },
                "root": {"id": "floor_" + room, "type": "stack", "children": children},
            }
        )
    floor = {
        "id": "floor_plan",
        "type": "floorPlan",
        "label": "Floor plan",
        "panels": panels,
    }
    if photo:
        floor["backdrop"] = {"assetId": photo["assetId"]}
    doc["views"] = [{"id": "overview", "title": "Floor plan", "root": floor}]
    doc["defaultViewId"] = "overview"


def set_regions(document, node_id, regions):
    floor = next(
        (
            node
            for view in document["views"]
            for node in iter_nodes(view["root"])
            if node["id"] == node_id and node["type"] == "floorPlan"
        ),
        None,
    )
    if floor is None:
        raise Problem("not_found", "Floor plan unavailable in the current draft.")
    room_ids = tuple(panel["id"] for panel in floor["panels"])
    record(regions, "$.regions", room_ids)
    require(
        any(panel["region"] != regions[panel["id"]] for panel in floor["panels"]),
        "$.regions",
        "Change at least one room position or size",
    )
    for panel in floor["panels"]:
        panel["region"] = regions[panel["id"]]
