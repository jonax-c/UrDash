"""Validation for bounded composition and surface primitives."""

from .contract import COLOR, finite, record, require

PROFILES = ("phone", "tablet", "desktop")
PRESENTATION = ("placement", "surface")


def bounded(value, low, high):
    return finite(value) and low <= value <= high


def floor_region(region, existing, path):
    record(region, path, ("x", "y", "width", "height"))
    x, y, width, height = (region[key] for key in ("x", "y", "width", "height"))
    require(
        bounded(x, 0, 100)
        and bounded(y, 0, 100)
        and bounded(width, 12, 100)
        and bounded(height, 16, 100)
        and x + width <= 100
        and y + height <= 100,
        path,
        "Room must fit in the plan with at least 12% width and 16% height",
    )
    right, bottom = x + width, y + height
    require(
        all(
            right <= left or x >= end or bottom <= top or y >= base
            for left, top, end, base in existing
        ),
        path,
        "Floor plan rooms cannot overlap",
    )
    return x, y, right, bottom


def color(value):
    return isinstance(value, str) and bool(COLOR.fullmatch(value))


def paint(value, path):
    kind = value.get("type") if isinstance(value, dict) else None
    require(
        kind in ("solid", "translucent", "linear", "radial"), path, "Unknown paint type"
    )
    if kind in ("solid", "translucent"):
        record(
            value, path, ("type", "color"), ("alpha",) if kind == "translucent" else ()
        )
        require(color(value["color"]), path + ".color", "Expected a hex color")
        require(
            bounded(value.get("alpha", 1), 0, 1),
            path + ".alpha",
            "Expected 0–1 opacity",
        )
        return
    record(value, path, ("type", "stops"), ("angle",) if kind == "linear" else ())
    require(
        bounded(value.get("angle", 180), 0, 360),
        path + ".angle",
        "Expected 0–360 degrees",
    )
    stops = value["stops"]
    require(
        isinstance(stops, list) and 2 <= len(stops) <= 8,
        path + ".stops",
        "Expected two through eight stops",
    )
    previous = -1
    for index, stop in enumerate(stops):
        at = f"{path}.stops[{index}]"
        record(stop, at, ("position", "color"))
        position = stop["position"]
        require(
            bounded(position, 0, 100) and position >= previous,
            at + ".position",
            "Expected ordered positions from 0 to 100",
        )
        require(color(stop["color"]), at + ".color", "Expected a hex color")
        previous = position


def validate_presentation(props, path):
    if "placement" in props:
        placement = props["placement"]
        at = path + ".placement"
        record(placement, at, (), ("column", "columns", "rows", "align", "aspectRatio"))
        for key in ("column", "columns", "rows"):
            if key in placement:
                require(
                    type(placement[key]) is int and 1 <= placement[key] <= 16,
                    at + "." + key,
                    "Expected an integer from 1 to 16",
                )
        require(
            placement.get("align", "stretch") in ("start", "center", "end", "stretch"),
            at + ".align",
            "Unknown alignment",
        )
        require(
            bounded(placement.get("aspectRatio", 1), 0.2, 5),
            at + ".aspectRatio",
            "Expected aspect ratio from 0.2 to 5",
        )
    if "surface" not in props:
        return
    surface = props["surface"]
    at = path + ".surface"
    record(surface, at, (), ("paint", "radius", "border", "shadows"))
    if "paint" in surface:
        paint(surface["paint"], at + ".paint")
    if "radius" in surface:
        require(
            bounded(surface["radius"], 0, 128),
            at + ".radius",
            "Expected 0–128 px radius",
        )
    if "border" in surface:
        border = surface["border"]
        record(border, at + ".border", ("color", "width"))
        require(
            color(border["color"]) and bounded(border["width"], 0, 8),
            at + ".border",
            "Expected a hex color and 0–8 px width",
        )
    shadows = surface.get("shadows", [])
    require(
        isinstance(shadows, list) and len(shadows) <= 4,
        at + ".shadows",
        "Expected at most four shadows",
    )
    for index, shadow in enumerate(shadows):
        key = f"{at}.shadows[{index}]"
        record(shadow, key, ("x", "y", "blur", "spread", "color"), ("inset",))
        require(
            bounded(shadow["x"], -64, 64) and bounded(shadow["y"], -64, 64),
            key,
            "Invalid shadow offset",
        )
        require(
            bounded(shadow["blur"], 0, 96) and bounded(shadow["spread"], -64, 64),
            key,
            "Invalid shadow radius",
        )
        require(
            color(shadow["color"]) and type(shadow.get("inset", False)) is bool,
            key,
            "Invalid shadow color or inset",
        )


def chart_thresholds(node, path):
    thresholds = node.get("thresholds", [])
    require(
        isinstance(thresholds, list) and len(thresholds) <= 16,
        path + ".thresholds",
        "Expected at most 16 thresholds",
    )
    previous = None
    for index, threshold in enumerate(thresholds):
        at = f"{path}.thresholds[{index}]"
        record(threshold, at, ("atLeast", "color", "label"))
        value = threshold["atLeast"]
        require(
            finite(value) and (previous is None or previous < value),
            at + ".atLeast",
            "Expected strictly increasing thresholds",
        )
        require(color(threshold["color"]), at + ".color", "Expected a hex color")
        label = threshold["label"]
        require(
            isinstance(label, str) and 0 < len(label.strip()) <= 64,
            at + ".label",
            "Expected a short threshold name",
        )
        previous = value


def state_style(style, value_type, assets, path):
    require(
        value_type in ("boolean", "enum", "number"),
        path,
        "Unsupported state style binding type",
    )
    record(style, path, ("default", "rules"))

    def appearance(values, at, match=()):
        record(values, at, match, ("text", "fill", "assetId"))
        if "fill" in values:
            require(color(values["fill"]), at + ".fill", "Expected a hex color")
        if "text" in values:
            text = values["text"]
            require(
                isinstance(text, str) and 0 < len(text.strip()) <= 64,
                at + ".text",
                "Expected short state text",
            )
        if "assetId" in values:
            asset = values["assetId"]
            require(
                isinstance(asset, str)
                and assets.get(asset, {}).get("type") == "vector",
                at + ".assetId",
                "Expected a known vector asset",
            )

    appearance(style["default"], path + ".default")
    rules = style["rules"]
    require(
        isinstance(rules, list) and len(rules) <= 16,
        path + ".rules",
        "Expected at most 16 rules",
    )
    used = set()
    previous = float("-inf")
    key = "atLeast" if value_type == "number" else "equals"
    for index, rule in enumerate(rules):
        at = f"{path}.rules[{index}]"
        appearance(rule, at, (key,))
        match = rule[key]
        if value_type == "number":
            require(
                finite(match) and match > previous,
                at,
                "Expected strictly increasing thresholds",
            )
            previous = match
        else:
            valid = (
                type(match) is bool
                if value_type == "boolean"
                else isinstance(match, str) and 0 < len(match) <= 64
            )
            require(
                valid and match not in used,
                at,
                "Expected a unique value of the binding type",
            )
            used.add(match)
