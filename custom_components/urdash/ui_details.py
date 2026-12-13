"""Optional Schema 1 presentation fields and generator presets."""

from copy import deepcopy

from .contract import finite, iter_nodes, record, require
from .layout_contract import color
from .measurement import timestamp

FIELDS = {
    "chart": (
        "gridlines",
        "annotations",
        "interpolation",
        "markers",
        "typography",
        "areaFill",
        "lineColor",
        "strokeGradient",
        "barTrack",
    ),
    "meter": ("typography", "liquidSurface", "segmentStyle"),
    "text": ("typography",),
    "value": ("typography",),
}

PAINT = color


def bounded(low, high, *, integer=False):
    return lambda value: (
        finite(value) and low <= value <= high and (not integer or type(value) is int)
    )


def choice(*values):
    return lambda value: value in values


def properties(obj, path, required=(), **fields):
    record(obj, path, required, fields)
    for key, value in obj.items():
        require(fields[key](value), f"{path}.{key}", f"Invalid {key}")


def gradient(stops, path):
    require(
        isinstance(stops, list) and 2 <= len(stops) <= 6, path, "Expected 2–6 stops"
    )
    for index, stop in enumerate(stops):
        properties(
            stop,
            f"{path}[{index}]",
            ("offset", "color"),
            offset=bounded(0, 1),
            color=PAINT,
            opacity=bounded(0, 1),
        )
    offsets = [stop["offset"] for stop in stops]
    require(
        offsets == sorted(set(offsets)) and offsets[0] == 0 and offsets[-1] == 1,
        path,
        "Use increasing offsets from 0 to 1",
    )


def validate_chart(node, path, source):
    shape = node["shape"]
    trace = shape in ("line", "sparkline", "area")
    if "gridlines" in node:
        record(node["gridlines"], path + ".gridlines", (), ("horizontal", "vertical"))
        for axis, values in node["gridlines"].items():
            properties(
                values,
                f"{path}.gridlines.{axis}",
                ticks=bounded(2, 8, integer=True),
                pattern=choice("solid", "dashed", "dotted"),
                color=PAINT,
                width=bounded(0.5, 3),
            )
    if "annotations" in node:
        at = path + ".annotations"
        rules = node["annotations"]
        require(
            isinstance(rules, list) and len(rules) <= 4, at, "Expected up to four rules"
        )
        for index, rule in enumerate(rules):
            item = f"{at}[{index}]"
            properties(
                rule,
                item,
                ("select",),
                select=choice(
                    "max",
                    "min",
                    "first",
                    "last",
                    "index",
                    "all",
                    "timestamp",
                    "interval",
                ),
                timestamp=lambda value: timestamp(value) is not None,
                interval=lambda value: (
                    isinstance(value, dict)
                    and value.keys() == {"from", "to"}
                    and timestamp(value["from"]) is not None
                    and timestamp(value["to"]) is not None
                    and timestamp(value["from"]) < timestamp(value["to"])
                ),
                squareTag=lambda value: (
                    isinstance(value, str) and len(value) == 1 and value.isalnum()
                ),
                index=bounded(0, 511, integer=True),
                position=choice("above", "below", "left", "right"),
                offset=bounded(0, 16),
                size=bounded(8, 14),
                content=choice("value", "icon", "both"),
                stack=choice("vertical", "horizontal"),
                unit=choice("none", "series", "degrees"),
                fill=PAINT,
                color=PAINT,
            )
            require(
                "squareTag" not in rule
                or rule.get("content", "value") == "value"
                and "fill" in rule,
                item,
                "Square tag requires a filled value label",
            )
            require(
                all(
                    (field in rule) == (rule["select"] == field)
                    for field in ("index", "timestamp", "interval")
                ),
                item,
                "Provide only the parameter for the chosen selector",
            )
            require(
                rule.get("content", "value") == "value" or source == "forecast",
                item,
                "Only forecast points have conditions",
            )
    if "interpolation" in node:
        require(
            trace and node["interpolation"] in ("linear", "smooth"),
            path + ".interpolation",
            "Expected a trace and linear or smooth interpolation",
        )
    if "markers" in node:
        require(trace, path + ".markers", "Endpoints require a trace")
        record(node["markers"], path + ".markers", (), ("start", "end"))
        for side, marker in node["markers"].items():
            properties(
                marker,
                f"{path}.markers.{side}",
                radius=bounded(1, 6),
                fill=PAINT,
                outline=PAINT,
                width=bounded(0, 3),
            )
    if "areaFill" in node:
        at = path + ".areaFill"
        require(shape == "area", at, "Paint requires an area chart")
        area = node["areaFill"]
        record(area, at, ("stops",), ("baseline", "direction", "opacity"))
        properties(
            area,
            at,
            baseline=choice("zero", "plotMin"),
            direction=choice("down", "up", "time"),
            opacity=bounded(0, 1),
            stops=lambda _: True,
        )
        gradient(area["stops"], at + ".stops")
    if "lineColor" in node:
        require(
            trace and PAINT(node["lineColor"]),
            path + ".lineColor",
            "Use hex paint on a trace",
        )
    if "strokeGradient" in node:
        at = path + ".strokeGradient"
        require(
            trace and source == "forecast",
            at,
            "Stroke gradient requires a forecast trace",
        )
        gradient(node["strokeGradient"], at)
    if "barTrack" in node:
        at = path + ".barTrack"
        require(shape == "bars", at, "Tracks require a bar chart")
        properties(
            node["barTrack"],
            at,
            trackWidth=bounded(0.1, 1),
            fillWidth=bounded(0.1, 1),
            trackRadius=bounded(0, 10),
            fillRadius=bounded(0, 10),
            gap=bounded(0, 0.5),
            color=PAINT,
        )


def validate_details(node, path, binding):
    if "typography" in node:
        properties(
            node["typography"],
            path + ".typography",
            letterSpacing=bounded(0, 0.24),
            casing=choice("natural", "uppercase", "lowercase"),
        )
    if node["type"] == "chart":
        validate_chart(node, path, binding["source"])
    if "liquidSurface" in node:
        at = path + ".liquidSurface"
        require(
            node["shape"] == "liquidCircle",
            at,
            "Surface requires a circular liquid meter",
        )
        properties(
            node["liquidSurface"],
            at,
            shape=choice("flat", "wave"),
            amplitude=bounded(0, 5),
            wavelength=bounded(20, 100),
        )
    if "segmentStyle" in node:
        at = path + ".segmentStyle"
        require(node["shape"] == "segments", at, "Style requires a segment meter")
        count = node["segments"]
        properties(
            node["segmentStyle"],
            at,
            gap=bounded(0, 12),
            active=PAINT,
            inactive=PAINT,
            thresholds=lambda items: (
                isinstance(items, list)
                and len(items) == count
                and all(finite(item) and 0 < item <= 1 for item in items)
                and items == sorted(set(items))
            ),
            heights=lambda items: (
                isinstance(items, list)
                and len(items) == count
                and all(finite(item) and 0.15 <= item <= 1 for item in items)
            ),
        )


TRACE = ("line", "sparkline", "area")
PRESETS = {
    "dotted gridlines": {
        "gridlines": {
            "horizontal": {"pattern": "dotted", "color": "#A9AFCD", "width": 1.25}
        }
    },
    "highest bar label": {
        "annotations": [{"select": "max", "fill": "#A14388", "color": "#FAFCFA"}]
    },
    "point values and icons": {
        "annotations": [
            {
                "select": "all",
                "position": "above",
                "content": "both",
                "offset": 3,
                "size": 11,
                "unit": "degrees",
            }
        ]
    },
    "smooth trend": {"interpolation": "smooth"},
    "outlined end marker": {
        "markers": {
            "end": {"fill": "#F9FDFB", "outline": "#43775C", "radius": 3, "width": 1.5}
        }
    },
    "forecast start marker": {
        "markers": {
            "start": {"fill": "#288342", "outline": "#134424", "radius": 4, "width": 1}
        }
    },
    "spaced small headings": {
        "typography": {"letterSpacing": 0.18, "casing": "uppercase"}
    },
    "independent area gradient": {
        "areaFill": {
            "baseline": "plotMin",
            "opacity": 0.65,
            "stops": [
                {"offset": 0, "color": "#53BBA6", "opacity": 0.85},
                {"offset": 1, "color": "#53BBA6", "opacity": 0},
            ],
        }
    },
    "gradient forecast line": {
        "strokeGradient": [
            {"offset": 0, "color": "#268545"},
            {"offset": 1, "color": "#16889A"},
        ]
    },
    "wave liquid surface": {"liquidSurface": {"shape": "wave"}},
    "full-height activity tracks": {
        "barTrack": {
            "trackWidth": 0.46,
            "fillWidth": 0.46,
            "trackRadius": 10,
            "fillRadius": 10,
            "color": "#CCDCD4",
        }
    },
    "stepped battery segments": {
        "segmentStyle": {"active": "#519C74", "inactive": "#D9E9DD"}
    },
}


def detail_preset(node, preset, bindings):
    """Return a presentation overlay only for a node compatible with the preset."""
    kind, shape = node["type"], node.get("shape")
    source = bindings.get(node.get("bindingId"), {}).get("source")
    eligible = {
        "dotted gridlines": kind == "chart",
        "highest bar label": kind == "chart" and shape == "bars",
        "point values and icons": kind == "chart" and source == "forecast",
        "smooth trend": kind == "chart" and shape in TRACE,
        "outlined end marker": kind == "chart" and shape in TRACE,
        "forecast start marker": kind == "chart"
        and shape in TRACE
        and source == "forecast",
        "spaced small headings": kind in ("text", "value", "meter", "chart")
        and (kind != "text" or "headingLevel" in node),
        "independent area gradient": kind == "chart" and shape == "area",
        "gradient forecast line": kind == "chart"
        and shape in TRACE
        and source == "forecast",
        "wave liquid surface": kind == "meter" and shape == "liquidCircle",
        "full-height activity tracks": kind == "chart" and shape == "bars",
        "stepped battery segments": kind == "meter" and shape == "segments",
    }
    if not eligible.get(preset):
        return {}
    appearance = deepcopy(PRESETS[preset])
    if preset == "independent area gradient":
        label = node["label"].casefold()
        if "temperature" in label or "humidity" in label:
            paint = "#C36526" if "temperature" in label else "#217DAD"
            appearance["lineColor"] = paint
            for stop in appearance["areaFill"]["stops"]:
                stop["color"] = paint
    if preset == "stepped battery segments":
        count = node["segments"]
        appearance["segmentStyle"]["heights"] = [
            round(0.35 + 0.65 * (index + 1) / count, 3) for index in range(count)
        ]
    return appearance


def apply_details(views, brief, bindings):
    requested = [preset for preset in PRESETS if preset in brief]
    for view in views:
        for node in iter_nodes(view["root"]):
            for preset in requested:
                appearance = detail_preset(node, preset, bindings)
                if markers := appearance.pop("markers", None):
                    node.setdefault("markers", {}).update(markers)
                node.update(appearance)
