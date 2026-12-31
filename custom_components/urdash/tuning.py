"""Presentation-only edits. The same policy applies to imports and manual changes."""

from . import structure
from .contract import COLOR, CONTRACT, iter_nodes, require, valid_geometry
from .dashboard_composition import control_groups, media_groups
from .dashboard_theme import PRESET_FLAGS
from .icon_catalog import DISPLAY_ICONS
from .weather_data import MAX_PERIODS

COLORS = ("surfaceTone", "accentTone")
SPACING = {"cardPadding": (8, 32), "cardGap": (8, 32)}
VISIBILITY = ("hideNote", "hideIcon", "hideReading")
READINGS = ("value", "meter", "slider", "chart", "seriesDay", "periodUsage")
READING_DEFAULTS = {"readingOffset": {"x": 0, "y": 0}, "readingScale": 100}
LABEL_MODES = ("labelMode", "rainLabelMode", "windLabelMode")
LABEL_STYLES = ("text", "icon", "both")
FORECAST_LENGTHS = {
    "forecastDays": MAX_PERIODS["daily"],
    "forecastSlots": MAX_PERIODS["hourly"],
}
FORECAST_FIELDS = ("condition", "temperature", "low", "rain", "probability", "wind")
FORECAST_DENSITIES = ("compact", "detailed")
FORECAST = (*FORECAST_LENGTHS, "forecastFields", "forecastDensity")
TUNING = (
    *structure.STRUCTURE,
    *FORECAST,
    *LABEL_MODES,
    *COLORS,
    *SPACING,
    *VISIBILITY,
    "cardOrder",
    *READING_DEFAULTS,
    "readingLabel",
    "readingIcon",
)
CONTROLS = ("switch", "slider", "select", "button")


def valid(prop, value, groups=(), *, node=None):
    if prop in structure.STRUCTURE or prop in structure.MAST:
        return structure.valid(prop, value, node)
    if prop in FORECAST_LENGTHS:
        offset = node["item"]["offset"] if prop == "forecastDays" and node else 0
        return type(value) is int and 1 <= value <= FORECAST_LENGTHS[prop] - offset
    if prop == "forecastDensity":
        return value in FORECAST_DENSITIES
    if prop == "forecastFields":
        return (
            isinstance(value, list)
            and 1 <= len(value) <= len(FORECAST_FIELDS)
            and all(isinstance(v, str) and v in FORECAST_FIELDS for v in value)
            and len(set(value)) == len(value)
            and not (node and node["type"] == "chart" and "low" in value)
        )
    if prop in LABEL_MODES:
        return value in LABEL_STYLES
    if prop == "readingScale":
        return type(value) is int and value in (85, 100, 115, 130)
    if prop == "readingOffset":
        return valid_geometry("iconOffset", value)
    if prop == "readingLabel":
        return isinstance(value, str) and bool(value.strip()) and len(value) <= 120
    if prop == "readingIcon":
        return isinstance(value, str) and value in DISPLAY_ICONS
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
    if any(doc["theme"].get(k) for k in PRESET_FLAGS):
        return
    root = view["root"]
    weather = view.get("weather")
    weather_ids = set()
    if weather:
        weather_ids = {v for k, v in weather.items() if k.endswith("Id")}
        # Keep condition artwork, station, units and day order under HA control.
        pairs = [[weather["temperatureId"], weather["humidityId"]]]
        if "forecastId" in weather and "hourlyId" in weather:
            pairs.append([weather["forecastId"], weather["hourlyId"]])
        yield root, ["cardGap", "cardOrder"], pairs
        for node in root["children"]:
            if node["id"] in weather_ids and not node.get("disabledReason"):
                modes = []
                if node["id"] in (weather.get("forecastId"), weather.get("hourlyId")):
                    if weather.get("layout"):
                        modes = [
                            "forecastDays"
                            if node["type"] == "seriesDay"
                            else "forecastSlots",
                            "forecastFields",
                            "forecastDensity",
                        ]
                        if weather.get("details"):
                            modes.extend(["rainLabelMode", "windLabelMode"])
                elif weather.get("details") or node["id"] != weather["conditionId"]:
                    modes = ["labelMode"]
                yield (
                    node,
                    [
                        *READING_DEFAULTS,
                        *modes,
                        *(
                            ["hideReading"]
                            if weather.get("details")
                            and node["id"] == weather["conditionId"]
                            else []
                        ),
                        "readingLabel",
                        "readingIcon",
                        "hideIcon",
                        *COLORS,
                        "cardPadding",
                    ],
                    [],
                )
    comp = view.get("composition", {})
    fixed = (
        weather_ids
        | set(comp.get("openingIds", []))
        | set(comp.get("leadWeatherIds", []))
    )
    for group in media_groups(
        root.get("children", []), doc["bindings"], doc["actions"]
    ):
        fixed.update(
            k for role, k in group.items() if role not in ("volume", "set_volume")
        )

    def visit(n, allow_note=False, secondary=False):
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
            )
        ):
            return
        kind = n["type"]
        if kind in ("grid", "stack"):
            groups = order_groups(doc, view, n)
            props = ["cardGap", *structure.group_fields(doc, view, n)]
            if groups:
                props.append("cardOrder")
            yield n, props, groups
            # A static note can never be the last visible content in a group.
            has_content = any(
                c["type"] != "text" or c.get("headingLevel") for c in n["children"]
            )
            # A secondary reading may disappear only alongside a permanent
            # reading. Never remove a control, alert, or the last measurement.
            principal = False
            for child in n["children"]:
                yield from visit(child, has_content, principal)
                if (
                    child["type"] in ("value", "meter")
                    and child.get("bindingId")
                    and child["id"] not in fixed
                ):
                    principal = True
        elif kind == "details" and n.get("label") and n.get("bindingId"):
            props = ["labelMode"]
            if (
                structure.general(doc, view)
                and n.get("nextEvent")
                and not n.get("kioskDetails")
            ):
                props.append("eventDisplay")
            yield n, props, []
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
            if kind == "chart":
                props.extend(structure.chart_fields(doc, view, n))
            binding = doc["bindings"].get(n.get("bindingId"), {})
            if kind in ("switch", "select", *READINGS) and binding.get("field") not in (
                "active",
                "alarm",
                "lock",
                "smoke",
                "leak",
            ):
                props.extend(COLORS)
                if kind in READINGS and n.get("bindingId"):
                    props.extend(READING_DEFAULTS)
                    if n.get("label"):
                        props.append("labelMode")
                    if (
                        secondary
                        and kind in ("value", "meter")
                        and binding.get("source") == "entity"
                        and CONTRACT["fieldTypes"].get(binding.get("field")) == "number"
                        and n["id"] not in (comp.get("heroId"), comp.get("featureId"))
                        and not comp.get("edition")
                        and not n.get("actionId")
                    ):
                        props.append("hideReading")
                    if "bundledIcon" not in n:
                        props.append("readingIcon")
                if "bundledIcon" in n or "readingIcon" in props:
                    props.append("hideIcon")
            yield n, props, []

    if weather:
        for child in root["children"]:
            if child["id"] not in weather_ids:
                yield from visit(child)
    else:
        yield from visit(root)


def validate_tuning(doc, view, path):
    edited = [n for n in iter_nodes(view["root"]) if n.keys() & set(TUNING)]
    if not edited:
        return
    allowed = {n["id"]: (props, groups) for n, props, groups in targets(doc, view)}
    for node in edited:
        props, groups = allowed.get(node["id"], ((), ()))
        if "plotHours" in node:
            require(
                "plotHours" in props
                and type(node["plotHours"]) is int
                and node["plotHours"] <= doc["bindings"][node["bindingId"]]["hours"],
                path,
                "Chart exceeds its history window",
            )
        for prop in node.keys() & set(TUNING):
            require(
                prop in props and valid(prop, node[prop], groups, node=node),
                path + "." + prop,
                "Invalid card appearance or sibling order",
            )
