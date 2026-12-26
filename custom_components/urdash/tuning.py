"""Presentation-only edits. The same policy applies to imports and manual changes."""

from .contract import COLOR, iter_nodes, require
from .dashboard_composition import control_groups, media_groups
from .dashboard_theme import PRESET_FLAGS

COLORS = ("surfaceTone", "accentTone")
SPACING = {"cardPadding": (8, 32), "cardGap": (8, 32)}
VISIBILITY = ("hideNote", "hideIcon")
TUNING = (*COLORS, *SPACING, *VISIBILITY, "cardOrder")
CONTROLS = ("switch", "slider", "select", "button")


def valid(prop, value, groups=()):
    if prop in COLORS:
        return isinstance(value, str) and COLOR.fullmatch(value) is not None
    if prop in SPACING:
        low, high = SPACING[prop]
        return type(value) is int and low <= value <= high
    if prop in VISIBILITY:
        return value is True
    return (
        prop == "cardOrder"
        and bool(groups)
        and isinstance(value, list)
        and len(value) == len(groups)
        and all(
            isinstance(row, list)
            and all(isinstance(k, str) for k in row)
            and sorted(row) == sorted(ids)
            for row, ids in zip(value, groups, strict=True)
        )
    )


def order_groups(doc, view, parent):
    """Only permute siblings occupying the same reading region, never CSS order."""
    nodes = parent["children"]
    comp = view.get("composition", {}) if view["root"] is parent else {}
    fixed = {
        comp.get("heroId"),
        comp.get("featureId"),
        *comp.get("openingIds", []),
        *comp.get("leadWeatherIds", []),
    }
    for group in media_groups(nodes, doc["bindings"], doc["actions"]):
        fixed.update(group.values())
    # An assembled device card is positioned by its first node. Plain grids
    # keep multipart devices fixed rather than splitting their members.
    layered = comp and doc["theme"].get("presentation", {}).get("finish") == "layered"
    for group in control_groups(nodes, doc["actions"]):
        fixed.update(group[1:] if layered else group)
    buckets = {}
    for n in nodes:
        key = n["id"]
        if (
            key in fixed
            or n.get("disabledReason")
            or n.get("appearance")
            or n.get("placement", {}).get("column")
        ):
            continue
        if n["type"] not in (
            *CONTROLS,
            "value",
            "chart",
            "meter",
            "seriesDay",
            "grid",
            "stack",
            "periodUsage",
        ):
            continue
        if not comp:
            bucket = "siblings"
        elif key in comp.get("roomIds", []):
            bucket = "rooms"
        elif key in comp.get("statusIds", []):
            bucket = "status"
        elif n["type"] in CONTROLS:
            bucket = "controls"
        else:
            bucket = "readings"
        buckets.setdefault(bucket, []).append(key)
    groups = list(buckets.values())
    if "edition" in comp:
        movable = {key for ids in groups for key in ids}
        groups = [
            [k for k in p["members"] if k in movable]
            for row in comp["edition"]["page"]["rows"]
            for p in row["panels"]
        ]
    return [g for g in groups if len(g) > 1]


def targets(doc, view):
    """Yield (node, properties, order groups) for generic layout surfaces."""
    if "weather" in view or any(doc["theme"].get(k) for k in PRESET_FLAGS):
        return
    root = view["root"]
    comp = view.get("composition", {})
    fixed = set(comp.get("openingIds", [])) | set(comp.get("leadWeatherIds", []))
    for group in media_groups(
        root.get("children", []), doc["bindings"], doc["actions"]
    ):
        fixed.update(group.values())

    def visit(n, allow_note=False):
        if n["id"] in fixed or any(
            k in n
            for k in (
                "appearance",
                "disabledReason",
                "stateStyle",
                "stepButtons",
                "playback",
                "switchTile",
                "viewerName",
                "readout",
                "dimmerToggleId",
                "dimmerPowerId",
            )
        ):
            return
        kind = n["type"]
        if kind in ("grid", "stack"):
            groups = order_groups(doc, view, n)
            props = ["cardGap"]
            if groups:
                props.append("cardOrder")
            yield n, props, groups
            # A static note can never be the last visible content in a group.
            has_content = any(
                c["type"] != "text" or c.get("headingLevel") for c in n["children"]
            )
            for child in n["children"]:
                yield from visit(child, has_content)
        elif kind == "text":
            if (
                allow_note
                and not n.get("headingLevel")
                and n.get("role", "body") in ("body", "caption")
            ):
                yield n, ["hideNote"], []
        elif kind in (
            "switch",
            "slider",
            "value",
            "select",
            "button",
            "chart",
            "meter",
            "seriesDay",
            "periodUsage",
        ):
            props = ["cardPadding"]
            binding = doc["bindings"].get(n.get("bindingId"), {})
            if kind in ("switch", "slider", "value", "select") and binding.get(
                "field"
            ) not in ("active", "alarm", "lock", "smoke", "leak"):
                props.extend(COLORS)
                if "bundledIcon" in n:
                    props.append("hideIcon")
            yield n, props, []

    yield from visit(root)


def validate_tuning(doc, view, path):
    edited = [n for n in iter_nodes(view["root"]) if n.keys() & set(TUNING)]
    if not edited:
        return
    allowed = {n["id"]: (props, groups) for n, props, groups in targets(doc, view)}
    for node in edited:
        props, groups = allowed.get(node["id"], ((), ()))
        for prop in node.keys() & set(TUNING):
            require(
                prop in props and valid(prop, node[prop], groups),
                path + "." + prop,
                "Invalid card appearance or sibling order",
            )
