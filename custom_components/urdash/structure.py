"""Presentation contracts for one selectable region. No binding or service edits."""

from .dashboard_composition import control_groups, media_groups
from .dashboard_theme import PRESET_FLAGS

MAST = ("titleAnchor", "artScale")
PLOTS = ("plotHours", "plotStyle", "plotAxes")
FILTER = ("onlyActive", "roomSort", "rowLimit")
POWER = ("visibleReadings", "displayPower")
STRUCTURE = (*PLOTS, *FILTER, *POWER, "foldBrightness", "eventDisplay")
UNITS = ("W", "kW")
CHOICES = {
    "titleAnchor": ("bottom-left", "bottom-right", "top-left", "top-right"),
    "artScale": (25, 50, 75, 100),
    "plotStyle": ("line", "bars", "area"),
    "plotAxes": ("hidden", "visible"),
    "displayPower": UNITS,
    "eventDisplay": ("days", "date"),
    "foldBrightness": ("collapsed", "expanded"),
    "onlyActive": ("on", "all"),
    "roomSort": ("area", "original"),
}


def general(doc, view):
    theme = doc["theme"]
    return not (
        view.get("weather")
        or theme.get("presentation", {}).get("reference")
        or any(theme.get(k) for k in PRESET_FLAGS)
    )


def mast_allowed(doc, view):
    return general(doc, view) and bool(view.get("composition", {}).get("edition"))


def members(node):
    return [n for n in node.get("children", []) if n["type"] != "text"]


def group_fields(doc, view, node):
    if not general(doc, view) or view.get("composition"):
        return ()
    rows = members(node)
    if not rows or any(
        c.keys()
        & {
            "appearance",
            "placement",
            "stateStyle",
            "disabledReason",
            "switchTile",
            "dimmerPowerId",
            "dimmerToggleId",
            "playback",
            "stepButtons",
            "readout",
            "kioskPill",
        }
        for c in rows
    ):
        return ()
    bindings = [doc["bindings"].get(c.get("bindingId"), {}) for c in rows]
    if not all(b.get("source") == "entity" for b in bindings):
        return ()
    if control_groups(rows, doc["actions"]) or media_groups(
        rows, doc["bindings"], doc["actions"]
    ):
        return ()
    roles = [
        (c["type"], b["field"], b["entityId"].split(".")[0])
        for c, b in zip(rows, bindings, strict=True)
    ]
    if all(
        kind in ("switch", "value")
        and (
            field == "power"
            and domain in ("light", "fan")
            or field == "active"
            and domain in ("switch", "input_boolean")
        )
        for kind, field, domain in roles
    ):
        return FILTER
    if all(
        kind == "value" and field == "value" and domain == "sensor"
        for kind, field, domain in roles
    ):
        return POWER
    if ("slider", "brightness", "light") in roles and all(
        role
        in (
            ("slider", "brightness", "light"),
            ("switch", "power", "light"),
            ("slider", "cover_position", "cover"),
        )
        for role in roles
    ):
        return ("foldBrightness",)
    return ()


def chart_fields(doc, view, node):
    binding = doc["bindings"].get(node.get("bindingId"), {})
    if (
        general(doc, view)
        and binding.get("source") == "history"
        and not node.keys()
        & {"widgetChart", "sensorCard", "darkHours", "annotations", "variants"}
    ):
        return PLOTS if binding["window"] == "rolling" else PLOTS[1:]
    return ()


def valid(prop, value, node):
    if prop in CHOICES:
        return type(value) in (str, int) and value in CHOICES[prop]
    if prop in ("plotHours", "rowLimit"):
        return type(value) is int and 1 <= value <= (168 if prop == "plotHours" else 64)
    if prop == "visibleReadings":
        ids = {n["id"] for n in members(node)}
        return (
            isinstance(value, list)
            and 0 < len(value) <= len(ids)
            and all(isinstance(k, str) and k in ids for k in value)
            and len(set(value)) == len(value)
        )
    return False
