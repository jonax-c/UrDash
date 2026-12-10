"""Validation for local-only SVG primitives and weather icon references."""

from .contract import COLOR, CONTRACT, finite, identifier, record, require, string

PHASES = ("day", "night")
CONDITIONS = (
    "clear-night",
    "cloudy",
    "exceptional",
    "fog",
    "hail",
    "lightning",
    "lightning-rainy",
    "partlycloudy",
    "pouring",
    "rainy",
    "snowy",
    "snowy-rainy",
    "sunny",
    "windy",
    "windy-variant",
)
SHAPES = {
    "circle": ("cx", "cy", "r"),
    "ellipse": ("cx", "cy", "rx", "ry"),
    "rect": ("x", "y", "width", "height"),
    "line": ("x1", "y1", "x2", "y2"),
    "path": ("commands",),
}
PATH_POINTS = {"M": 1, "L": 1, "Q": 2, "C": 3, "Z": 0}


def fraction(value):
    return finite(value) and 0 <= value <= 1


def color(value):
    return isinstance(value, str) and (
        value in ("none", "accentColor") or COLOR.fullmatch(value)
    )


def point(x, y, width, height):
    return finite(x) and finite(y) and 0 <= x <= width and 0 <= y <= height


def paint(value, path, width, height):
    if color(value):
        return
    require(isinstance(value, dict), path, "Expected a local color or gradient")
    kind = value.get("type")
    require(kind in ("linear", "radial"), path + ".type", "Invalid gradient kind")
    keys = ("x1", "y1", "x2", "y2") if kind == "linear" else ("cx", "cy", "r")
    record(value, path, ("type", "stops", *keys))
    if kind == "linear":
        require(
            point(value["x1"], value["y1"], width, height)
            and point(value["x2"], value["y2"], width, height),
            path,
            "Gradient extends outside the viewport",
        )
    else:
        require(
            point(value["cx"], value["cy"], width, height)
            and finite(value["r"])
            and 0 < value["r"] <= max(width, height),
            path,
            "Invalid radial gradient",
        )
    stops = value["stops"]
    require(
        isinstance(stops, list) and 2 <= len(stops) <= CONTRACT["maxGradientStops"],
        path + ".stops",
        "Invalid gradient stop count",
    )
    previous = -1
    for index, stop in enumerate(stops):
        key = f"{path}.stops[{index}]"
        record(stop, key, ("at", "color"), ("opacity",))
        require(
            fraction(stop["at"])
            and previous <= stop["at"]
            and color(stop["color"])
            and stop["color"] != "none",
            key,
            "Invalid or unordered gradient stop",
        )
        require(
            fraction(stop.get("opacity", 1)),
            key + ".opacity",
            "Expected opacity in [0, 1]",
        )
        previous = stop["at"]


def shape_geometry(shape, path, width, height):
    kind = shape["kind"]
    if kind == "path":
        commands = shape["commands"]
        require(
            isinstance(commands, list) and bool(commands),
            path + ".commands",
            "Expected typed path commands",
        )
        for index, command in enumerate(commands):
            key = f"{path}.commands[{index}]"
            record(command, key, ("op", "points"))
            op = command["op"]
            points = command["points"]
            require(
                isinstance(op, str) and op in PATH_POINTS and (index > 0 or op == "M"),
                key + ".op",
                "Unsupported path command",
            )
            require(
                isinstance(points, list)
                and len(points) == PATH_POINTS[op] * 2
                and all(
                    point(points[i], points[i + 1], width, height)
                    for i in range(0, len(points), 2)
                ),
                key + ".points",
                "Invalid path coordinates",
            )
        return len(commands)
    require(
        all(finite(shape[key]) for key in SHAPES[kind]),
        path,
        "Expected finite geometry",
    )
    if kind == "line":
        endpoints = ((shape["x1"], shape["y1"]), (shape["x2"], shape["y2"]))
    elif kind == "rect":
        require(
            shape["width"] > 0 and shape["height"] > 0,
            path,
            "Expected positive dimensions",
        )
        endpoints = (
            (shape["x"], shape["y"]),
            (shape["x"] + shape["width"], shape["y"] + shape["height"]),
        )
    else:
        rx, ry = (
            (shape["r"], shape["r"]) if kind == "circle" else (shape["rx"], shape["ry"])
        )
        require(rx > 0 and ry > 0, path, "Expected positive radii")
        endpoints = (
            (shape["cx"] - rx, shape["cy"] - ry),
            (shape["cx"] + rx, shape["cy"] + ry),
        )
    require(
        all(point(x, y, width, height) for x, y in endpoints),
        path,
        "Geometry extends outside the viewport",
    )
    return 0


def animation_tracks(tracks, layers, path, width, height):
    require(
        isinstance(tracks, list) and len(tracks) <= CONTRACT["maxAnimationTracks"],
        path,
        "Exceeded animation budget",
    )
    seen = set()
    for index, track in enumerate(tracks):
        key = f"{path}[{index}]"
        record(
            track, key, ("layerId", "property", "from", "to", "durationMs", "repeat")
        )
        layer, prop = track["layerId"], track["property"]
        require(
            isinstance(layer, str) and layer in layers,
            key + ".layerId",
            "Unknown animation layer",
        )
        require(
            prop in ("translate", "rotate", "scale", "opacity"),
            key + ".property",
            "Unknown animation property",
        )
        group = (layer, "opacity" if prop == "opacity" else "transform")
        require(
            group not in seen, key + ".property", "Duplicate animation track for layer"
        )
        seen.add(group)
        for value in (track["from"], track["to"]):
            if prop == "translate":
                valid = (
                    isinstance(value, list)
                    and len(value) == 2
                    and all(finite(v) for v in value)
                    and abs(value[0]) <= width
                    and abs(value[1]) <= height
                )
            elif prop == "opacity":
                valid = fraction(value)
            elif prop == "scale":
                valid = finite(value) and 0 < value <= 16
            else:
                valid = finite(value) and abs(value) <= 3600
            require(valid, key, "Invalid animation endpoint")
        duration = track["durationMs"]
        require(
            type(duration) is int and 500 <= duration <= 60000,
            key + ".durationMs",
            "Expected duration from 500 to 60000 ms",
        )
        require(track["repeat"] in ("once", "loop"), key + ".repeat", "Invalid repeat")


def validate_assets(assets):
    require(
        isinstance(assets, dict) and len(assets) <= CONTRACT["maxAssets"],
        "$.assets",
        "Exceeded asset budget",
    )
    for asset_id, asset in assets.items():
        path = f"$.assets.{asset_id}"
        require(identifier(asset_id), path, "Invalid asset ID")
        if isinstance(asset, dict) and asset.get("type") == "image":
            record(asset, path, ("type", "width", "height"))
            width, height = asset["width"], asset["height"]
            require(
                all(
                    character in "0123456789abcdef"
                    for character in asset_id.removeprefix("img_")
                )
                and asset_id.startswith("img_")
                and len(asset_id) == 68,
                path,
                "Expected an approved image ID",
            )
            require(
                type(width) is int
                and type(height) is int
                and 0 < width * height <= 16_000_000
                and width > 0,
                path,
                "Image size exceeds pixel budget",
            )
            continue
        record(asset, path, ("type", "width", "height", "layers"), ("animations",))
        require(asset["type"] == "vector", path + ".type", "Unsupported asset type")
        width, height = asset["width"], asset["height"]
        require(
            finite(width)
            and finite(height)
            and 0 < width <= 4096
            and 0 < height <= 4096,
            path,
            "Invalid viewport",
        )
        layers = asset["layers"]
        require(
            isinstance(layers, list) and 1 <= len(layers) <= CONTRACT["maxShapes"],
            path + ".layers",
            "Invalid layer count",
        )
        seen, shapes, commands = set(), 0, 0
        for index, layer in enumerate(layers):
            key = f"{path}.layers[{index}]"
            record(layer, key, ("id", "shapes"), ("opacity",))
            require(
                identifier(layer["id"]) and layer["id"] not in seen,
                key + ".id",
                "Invalid or duplicate layer ID",
            )
            seen.add(layer["id"])
            require(
                fraction(layer.get("opacity", 1)),
                key + ".opacity",
                "Expected opacity in [0, 1]",
            )
            require(
                isinstance(layer["shapes"], list) and bool(layer["shapes"]),
                key + ".shapes",
                "Expected a nonempty shape array",
            )
            shapes += len(layer["shapes"])
            require(
                shapes <= CONTRACT["maxShapes"],
                key + ".shapes",
                "Exceeded shape budget",
            )
            for position, shape in enumerate(layer["shapes"]):
                ref = f"{key}.shapes[{position}]"
                require(
                    isinstance(shape, dict)
                    and isinstance(shape.get("kind"), str)
                    and shape["kind"] in SHAPES,
                    ref,
                    "Unsupported vector shape",
                )
                record(
                    shape,
                    ref,
                    ("kind", *SHAPES[shape["kind"]]),
                    ("fill", "stroke", "strokeWidth", "opacity"),
                )
                commands += shape_geometry(shape, ref, width, height)
                require(
                    commands <= CONTRACT["maxPathCommands"],
                    ref,
                    "Exceeded path command budget",
                )
                for prop in ("fill", "stroke"):
                    paint(shape.get(prop, "none"), ref + "." + prop, width, height)
                require(
                    fraction(shape.get("opacity", 1)),
                    ref + ".opacity",
                    "Expected opacity in [0, 1]",
                )
                stroke = shape.get("strokeWidth", 1)
                require(
                    finite(stroke) and 0 <= stroke <= max(width, height),
                    ref + ".strokeWidth",
                    "Invalid stroke width",
                )
        animation_tracks(
            asset.get("animations", []), seen, path + ".animations", width, height
        )


def validate_icon(node, path, bindings, assets):
    decorative = node.get("decorative", False)
    require(type(decorative) is bool, path + ".decorative", "Expected Boolean")
    if "assetId" in node:
        require(
            "bindingId" not in node and "variants" not in node,
            path,
            "Expected fixed artwork or weather variants",
        )
        require(
            isinstance(node["assetId"], str)
            and assets.get(node["assetId"], {}).get("type") == "vector",
            path + ".assetId",
            "Unknown asset",
        )
        require(
            decorative or string(node.get("label")),
            path + ".label",
            "Provide a label or mark as decorative",
        )
        return
    ref = node.get("bindingId")
    require(
        isinstance(ref, str)
        and ref in bindings
        and bindings[ref]["source"] == "entity"
        and bindings[ref]["field"] == "condition",
        path + ".bindingId",
        "Expected weather condition binding",
    )
    validate_variants(node.get("variants", []), path, assets)


def validate_variants(variants, path, assets):
    require(
        isinstance(variants, list) and len(variants) <= CONTRACT["maxAssets"],
        path + ".variants",
        "Exceeded variant budget",
    )
    seen = set()
    for index, variant in enumerate(variants):
        key = f"{path}.variants[{index}]"
        record(variant, key, ("condition", "assetId"), ("phase",))
        condition, phase = variant["condition"], variant.get("phase")
        require(
            condition in CONDITIONS and (phase is None or phase in PHASES),
            key,
            "Invalid weather variant",
        )
        require((condition, phase) not in seen, key, "Duplicate condition and phase")
        seen.add((condition, phase))
        require(
            isinstance(variant["assetId"], str)
            and assets.get(variant["assetId"], {}).get("type") == "vector",
            key + ".assetId",
            "Unknown asset",
        )
