"""Strict schema-v1 subset shared with the packaged renderer."""

import json
import re
from math import isfinite
from pathlib import Path

CONTRACT = json.loads((Path(__file__).parent / "frontend/contract.json").read_text())
IDENT = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,95}")
COLOR = re.compile(r"#[0-9a-fA-F]{6}")


def finite(value):
    return type(value) in (int, float) and abs(value) <= 1e12 and isfinite(value)


class Problem(Exception):
    def __init__(self, code, message=None, path="$"):
        self.code = code
        self.diagnostic = {
            "code": code,
            "severity": "error",
            "path": path,
            "message": message or code,
        }
        super().__init__(self.diagnostic["message"])


def require(ok, path, message):
    if not ok:
        raise Problem("invalid_document", message, path)


def record(obj, path, required, optional=()):
    require(isinstance(obj, dict), path, "Expected object")
    for key in required:
        require(key in obj, f"{path}.{key}", "Required field")
    for key in obj:
        require(key in (*required, *optional), f"{path}.{key}", "Unsupported field")


def string(value):
    return isinstance(value, str) and bool(value.strip())


def identifier(value):
    return isinstance(value, str) and IDENT.fullmatch(value)


ICON_DEFAULTS = {"iconOffset": {"x": 0, "y": 0}, "iconScale": 100}
ADJUSTABLE = ("switch", "slider", "value")


def valid_geometry(attr, value):
    if attr == "iconScale":
        return type(value) is int and value in (85, 100, 115)
    return (
        attr == "iconOffset"
        and isinstance(value, dict)
        and set(value) == {"x", "y"}
        and all(type(v) is int and -8 <= v <= 8 for v in value.values())
    )


def iter_nodes(root):
    yield root
    for child in root.get("children", []):
        yield from iter_nodes(child)
    for panel in root.get("panels", []):
        yield from iter_nodes(panel["root"])


def validate_flow(node, path, bindings):
    from .energy_board import validate_route, validate_vertices

    require(string(node["label"]), path + ".label", "Expected flow label")
    width, height = node["width"], node["height"]
    require(
        finite(width) and finite(height) and 1 <= width <= 4096 and 1 <= height <= 4096,
        path,
        "Invalid flow viewport",
    )
    vertices, connections = node["vertices"], node["connections"]
    require(
        isinstance(vertices, list) and 1 <= len(vertices) <= CONTRACT["maxFlowNodes"],
        path + ".vertices",
        "Exceeded vertex budget",
    )
    require(
        isinstance(connections, list)
        and len(connections) <= CONTRACT["maxFlowConnections"],
        path + ".connections",
        "Exceeded connection budget",
    )
    ids = set()
    for index, vertex in enumerate(vertices):
        key = f"{path}.vertices[{index}]"
        record(vertex, key, ("id", "label", "x", "y"), ("readings", "color", "icon"))
        validate_vertices(vertex, key, bindings)
        require(
            identifier(vertex["id"])
            and vertex["id"] not in ids
            and string(vertex["label"]),
            key,
            "Invalid vertex identity",
        )
        ids.add(vertex["id"])
        x, y = vertex["x"], vertex["y"]
        require(
            finite(x) and finite(y) and 0 <= x <= width and 0 <= y <= height,
            key,
            "Vertex outside viewport",
        )
    for index, connection in enumerate(connections):
        key = f"{path}.connections[{index}]"
        record(
            connection,
            key,
            ("from", "to", "bindingId", "positiveDirection"),
            ("curve", "route"),
        )
        source, target = connection["from"], connection["to"]
        require(
            isinstance(source, str)
            and isinstance(target, str)
            and source in ids
            and target in ids
            and source != target,
            key,
            "Invalid edge endpoints",
        )
        require(
            connection["positiveDirection"] in ("forward", "reverse"),
            key,
            "Expected explicit positive direction",
        )
        ref = connection["bindingId"]
        binding = bindings.get(ref) if isinstance(ref, str) else None
        require(
            binding is not None
            and binding["source"] == "entity"
            and CONTRACT["fieldTypes"].get(binding["field"]) == "number",
            key + ".bindingId",
            "Expected signed numeric reading",
        )
        if "route" in connection:
            require(
                node.get("appearance") == "energyTopology"
                and "curve" not in connection,
                key + ".route",
                "Use routed segments on an energy topology",
            )
            validate_route(connection["route"], key + ".route", width, height)
        if curve := connection.get("curve"):
            record(curve, key + ".curve", ("x", "y"))
            x, y = curve["x"], curve["y"]
            require(
                finite(x) and finite(y) and 0 <= x <= width and 0 <= y <= height,
                key + ".curve",
                "Curve outside viewport",
            )
        elif "curve" in connection:
            require(False, key + ".curve", "Expected a valid curve control point")


def validate_image(image, path, assets):
    ref = image["assetId"]
    require(
        isinstance(ref, str) and assets.get(ref, {}).get("type") == "image",
        path + ".assetId",
        "Expected approved raster image",
    )
    if "focalPoint" in image:
        point = image["focalPoint"]
        require(
            isinstance(point, list)
            and len(point) == 2
            and all(finite(value) and 0 <= value <= 100 for value in point),
            path + ".focalPoint",
            "Expected two percentages from 0 to 100",
        )


def validate(doc, catalog):
    c = CONTRACT
    try:
        size = len(
            json.dumps(
                doc, ensure_ascii=False, allow_nan=False, separators=(",", ":")
            ).encode()
        )
    except (ValueError, TypeError, RecursionError, UnicodeError):
        raise Problem("invalid_document", "Expected finite JSON") from None
    require(size <= c["maxBytes"], "$", "Document exceeds byte budget")
    record(
        doc,
        "$",
        (
            "schemaVersion",
            "title",
            "defaultViewId",
            "theme",
            "views",
            "bindings",
            "actions",
        ),
        ("assets", "hideTitle", "titleScale"),
    )
    require(
        type(doc.get("hideTitle", False)) is bool,
        "$.hideTitle",
        "Expected visibility flag",
    )
    require(
        doc.get("titleScale", 100) in (85, 100, 115, 130)
        and type(doc.get("titleScale", 100)) is int,
        "$.titleScale",
        "Invalid title size",
    )
    from .derived import binding_type, validate_recipes
    from .layout_contract import (
        PRESENTATION,
        PROFILES,
        chart_thresholds,
        floor_region,
        state_style,
        validate_presentation,
    )
    from .vector_contract import validate_assets, validate_variants

    assets = doc.get("assets", {})
    validate_assets(assets)
    require(
        type(doc["schemaVersion"]) is int and doc["schemaVersion"] == c["version"],
        "$.schemaVersion",
        "Unsupported schema version. Upgrade UrDash.",
    )
    require(string(doc["title"]), "$.title", "Expected title")
    theme = doc["theme"]
    record(
        theme,
        "$.theme",
        (),
        (
            "accentColor",
            "locale",
            "presentation",
            "colorScheme",
            "density",
            "navigation",
            "navigationClock",
            "stateMotion",
            "switchEffect",
            "energyBoard",
            "widgetBoard",
            "sculptedBoard",
            "sensorHistoryBoard",
            "wideWeatherBoard",
            "roomEVKiosk",
            "darkHomeOverview",
            "utilitiesBoard",
            "sculptedCredit",
        ),
    )
    require(
        theme.get("switchEffect", "transition") in ("transition", "fade", "glow"),
        "$.theme.switchEffect",
        "Expected transition, fade or glow",
    )
    require(
        type(theme.get("stateMotion", False)) is bool,
        "$.theme.stateMotion",
        "Expected a state animation preference",
    )
    require(
        theme.get("colorScheme", "light") in ("light", "dark"),
        "$.theme.colorScheme",
        "Expected light or dark color scheme",
    )
    require(
        type(theme.get("navigationClock", False)) is bool,
        "$.theme.navigationClock",
        "Expected a boolean clock setting",
    )
    require(
        type(theme.get("energyBoard", False)) is bool,
        "$.theme.energyBoard",
        "Expected Boolean",
    )
    require(
        type(theme.get("widgetBoard", False)) is bool,
        "$.theme.widgetBoard",
        "Expected Boolean",
    )
    require(
        type(theme.get("sculptedBoard", False)) is bool,
        "$.theme.sculptedBoard",
        "Expected Boolean",
    )
    require(
        type(theme.get("sensorHistoryBoard", False)) is bool,
        "$.theme.sensorHistoryBoard",
        "Expected Boolean",
    )
    require(
        type(theme.get("wideWeatherBoard", False)) is bool,
        "$.theme.wideWeatherBoard",
        "Expected Boolean",
    )
    require(
        type(theme.get("roomEVKiosk", False)) is bool,
        "$.theme.roomEVKiosk",
        "Expected Boolean",
    )
    require(
        type(theme.get("darkHomeOverview", False)) is bool,
        "$.theme.darkHomeOverview",
        "Expected Boolean",
    )
    require(
        type(theme.get("utilitiesBoard", False)) is bool,
        "$.theme.utilitiesBoard",
        "Expected Boolean",
    )
    if "sculptedCredit" in theme:
        credit = theme["sculptedCredit"]
        require(
            string(credit) and credit.isprintable() and len(credit) <= 80,
            "$.theme.sculptedCredit",
            "Expected short plain text",
        )
    if "navigation" in theme:
        navigation = theme["navigation"]
        record(navigation, "$.theme.navigation", (), PROFILES)
        for profile, mode in navigation.items():
            require(
                mode in ("bar", "rail", "dock"),
                "$.theme.navigation." + profile,
                "Unknown navigation placement",
            )
    require(
        isinstance(theme.get("accentColor", ""), str)
        and COLOR.fullmatch(theme.get("accentColor", "#195E64")),
        "$.theme.accentColor",
        "Expected hex color",
    )
    require(
        theme.get("density", "comfortable") in ("compact", "comfortable"),
        "$.theme.density",
        "Invalid density",
    )
    from .dashboard_theme import validate_theme
    from .measurement import (
        DATA_SOURCES,
        SERIES_SOURCES,
        validate_data_binding,
        validate_measurement_node,
    )

    validate_theme(theme)

    for group, limit in (("bindings", "maxBindings"), ("actions", "maxActions")):
        entries = doc[group]
        require(
            isinstance(entries, dict) and len(entries) <= c[limit],
            "$." + group,
            "Invalid map or excess entries",
        )
        for key, item in entries.items():
            path = f"$.{group}.{key}"
            require(identifier(key), path, "Invalid ID")
            if group == "bindings":
                source = item.get("source") if isinstance(item, dict) else None
                if source == "derived":
                    continue
                extras = (
                    ("window", "hours", "bucketMinutes", "aggregation")
                    if source == "history"
                    else ()
                )
                if source == "forecast":
                    extras = ("period",)
                elif source == "tariff":
                    extras = ("attribute",)
                elif source == "consumption":
                    extras = ("window", "unit", "method")
                record(
                    item,
                    path,
                    ("source", "entityId", "field", *extras),
                    ("mode",)
                    if source == "history"
                    else ("eventFilter",)
                    if source == "entity"
                    else ("maxGapMinutes",)
                    if source == "consumption"
                    else (),
                )
            else:
                record(item, path, ("entityId", "operation", "input"))
            entity = item["entityId"]
            require(
                isinstance(entity, str) and entity in catalog,
                path + ".entityId",
                "Outside capability catalog",
            )
            if group == "bindings":
                require(
                    item["source"] in ("entity", *SERIES_SOURCES, "consumption")
                    and isinstance(item["field"], str)
                    and item["field"] in catalog[entity]["fields"],
                    path + ".field",
                    "Unsupported reading",
                )
                if item["source"] in DATA_SOURCES:
                    validate_data_binding(item, path, catalog[entity])
                if "eventFilter" in item:
                    from .phase_two import validate_event_filter

                    require(
                        entity.startswith("calendar.")
                        and item["field"] == "calendar_event",
                        path + ".eventFilter",
                        "Expected a live calendar event",
                    )
                    validate_event_filter(item["eventFilter"], path + ".eventFilter")
                if item["source"] == "forecast":
                    require(
                        entity.startswith("weather.")
                        and item["field"] == "condition"
                        and item["period"]
                        in catalog[entity].get("forecastPeriods", ()),
                        path + ".period",
                        "Unsupported weather forecast period",
                    )
                if item["source"] == "history":
                    require(
                        entity.startswith("sensor.") and item["field"] == "value",
                        path + ".field",
                        "History requires a numeric sensor",
                    )
                    require(
                        item["window"]
                        in (
                            "rolling",
                            "localDay",
                            "localWeek",
                            "previousCalendarWeek",
                            "previousLocalDay",
                        ),
                        path + ".window",
                        "Unsupported history window",
                    )
                    require(
                        item["aggregation"] in ("mean", "min", "max", "last"),
                        path + ".aggregation",
                        "Unsupported history aggregation",
                    )
                    hours, minutes = item["hours"], item["bucketMinutes"]
                    require(
                        type(hours) is int and 1 <= hours <= 168,
                        path + ".hours",
                        "Expected a 1–168 hour window",
                    )
                    mode = item.get("mode", "states")
                    require(
                        mode in ("states", "statistics"),
                        path + ".mode",
                        "Unknown Recorder source",
                    )
                    if item["window"] in ("localWeek", "previousCalendarWeek"):
                        require(
                            mode == "statistics" and minutes == 1440 and hours == 168,
                            path,
                            "Calendar week requires seven daily statistics buckets",
                        )
                    elif mode == "statistics":
                        require(
                            minutes in (5, 60),
                            path + ".bucketMinutes",
                            "Statistics require 5-minute or hourly buckets",
                        )
                    horizon = (
                        26 * 60
                        if item["window"] in ("localDay", "previousLocalDay")
                        else hours * 60
                    )
                    require(
                        type(minutes) is int
                        and 1 <= minutes <= 1440
                        and horizon <= minutes * c["maxSeriesPoints"],
                        path + ".bucketMinutes",
                        "Bucket size exceeds history point budget",
                    )
            else:
                op = item["operation"]
                require(
                    isinstance(op, str)
                    and op in catalog[entity]["operations"]
                    and op in c["operations"],
                    path + ".operation",
                    "Unsupported operation",
                )
                require(
                    item["input"] == c["operations"][op][1],
                    path + ".input",
                    "Incompatible action input",
                )
    validate_recipes(doc["bindings"])
    views = doc["views"]
    require(
        isinstance(views, list) and 0 < len(views) <= c["maxViews"],
        "$.views",
        "Invalid view count",
    )
    nodes, view_ids = set(), set()

    def layout(props, path):
        if "columns" in props:
            n = props["columns"]
            require(
                type(n) is int and 1 <= n <= 16,
                path + ".columns",
                "Expected 1–16 columns",
            )
        if "direction" in props:
            require(
                props["direction"] in ("vertical", "horizontal"),
                path + ".direction",
                "Invalid stack direction",
            )
        if "anchor" in props:
            require(
                props["anchor"] in ("top", "center", "bottom"),
                path + ".anchor",
                "Unknown content anchor",
            )
        if "gap" in props:
            require(
                props["gap"] in ("small", "medium", "large"),
                path + ".gap",
                "Unknown gap token",
            )

    from .activity_widgets import APPEARANCES as WIDGET_APPEARANCES
    from .activity_widgets import (
        validate_heading,
        validate_widget_chart,
        validate_widget_metric,
    )
    from .dark_board import APPEARANCES as DARK_APPEARANCES
    from .dark_board import ICONS as DARK_ICONS
    from .dark_board import validate_dark
    from .energy_board import APPEARANCES, ICONS, validate_list, validate_number_style
    from .icon_catalog import DISPLAY_ICONS as BUNDLED_ICONS
    from .icon_catalog import ICON_NODE_TYPES
    from .kiosk_board import APPEARANCES as KIOSK_APPEARANCES
    from .kiosk_board import TAB_APPEARANCES, validate_kiosk
    from .phase_two import validate_features
    from .reference_tiles import FIELDS as TILE_FIELDS
    from .reference_tiles import validate_environment, validate_tile
    from .sculpted_board import APPEARANCES as SCULPTED_APPEARANCES
    from .sculpted_board import validate_sculpted
    from .sensor_history_board import APPEARANCES as SENSOR_APPEARANCES
    from .sensor_history_board import validate_sensor_history
    from .tuning import TUNING, validate_tuning
    from .ui_details import FIELDS, validate_details
    from .utilities_board import GRID_APPEARANCES as UTILITY_APPEARANCES
    from .utilities_board import ICONS as UTILITY_ICONS
    from .wide_weather_board import GRID_APPEARANCES as WIDE_APPEARANCES
    from .wide_weather_board import validate_wide_board

    def visit(node, path, depth, parent_columns=None):
        require(isinstance(node, dict), path, "Expected node")
        kind = node.get("type")
        require(
            isinstance(kind, str) and kind in c["nodes"],
            path + ".type",
            "Unsupported node type",
        )
        container = kind in ("grid", "stack", "layer")
        overrides = {
            "grid": ("columns", "gap"),
            "stack": ("direction", "gap"),
            "layer": ("anchor", "gap"),
        }.get(kind, ())
        extra = (
            overrides
            if container
            else {
                "button": ("viewId",),
                "slider": ("orientation",),
                "meter": (
                    "orientation",
                    "segments",
                    "track",
                    "fill",
                    "rounded",
                    "max",
                    "fullScale",
                ),
                "icon": ("assetId", "bindingId", "variants", "label", "decorative"),
                "text": ("headingLevel", "role"),
                "image": ("alt", "decorative", "focalPoint"),
                "chart": ("showExtrema", "thresholds", "variants"),
            }.get(kind, ())
        )
        required = c["nodes"][kind]
        if kind == "button":
            required, extra = (
                ("label",),
                ("viewId", "actionId", "shape", "disabledReason", "controlIcon"),
            )
        extra = (
            *extra,
            *{
                "grid": ("appearance", "bindingId"),
                "button": ("kioskPill", "kioskActionIcon"),
                "flow": ("appearance",),
                "chart": ("axisLabels", "widgetChart", "sensorCard", "darkHours"),
                "darkCard": (
                    "display",
                    "icon",
                    "tone",
                    "actionId",
                    "bindingId",
                    "headingId",
                    "utilityCard",
                ),
                "value": (
                    "energyReading",
                    "door",
                    "widgetMetric",
                    "sculptedTemperature",
                    "kioskNumber",
                    "kioskPill",
                    "kioskSpeedId",
                ),
                "slider": ("sculptedLevel", "historyLevel", "kioskSteps"),
                "sensorGreeting": ("name", "bindingId", "temperatureId"),
                "wideWeather": ("bindingId", "temperatureId", "hourlyId", "dailyId"),
                "wideRoom": ("temperatureId", "humidityId"),
                "sculptedWeather": ("forecastId",),
                "meter": ("widgetMetric", "kioskNumber"),
                "details": ("kioskDetails", "nextEvent"),
                "tabs": ("initialPanel", "appearance"),
                "kioskHeader": (
                    "bindingId",
                    "temperatureId",
                    "residentOneId",
                    "residentTwoId",
                ),
                "widgetHeading": ("bindingId",),
                "clock": ("banner",),
                "overviewList": ("locale",),
            }.get(kind, ()),
        )
        if kind in ("layer", "floorPlan"):
            extra = (*extra, "backdrop")
        if kind in ("value", "meter", "switch", "slider", "select"):
            extra = (*extra, "stateStyle")
        record(
            node,
            path,
            ("id", "type", *required),
            (
                *extra,
                *{
                    "clock": ("viewerName", "largeClock"),
                    "sensorGreeting": ("viewerName",),
                    "darkCard": ("viewerName",),
                    "slider": ("stepButtons", "dimmerPowerId", "dimmerToggleId"),
                    "select": ("stepButtons",),
                    "value": ("calendarCountdown", "playback"),
                }.get(kind, ()),
                *(("stateFormat",) if kind in ("value", "select", "details") else ()),
                *FIELDS.get(kind, ()),
                *TILE_FIELDS.get(kind, ()),
                *(("bundledIcon",) if kind in ICON_NODE_TYPES else ()),
                *(ICON_DEFAULTS if kind in ADJUSTABLE else ()),
                *PRESENTATION,
                *TUNING,
                "responsive",
            ),
        )
        validate_presentation(node, path)
        validate_features(node, path, doc["bindings"], doc["actions"])
        validate_measurement_node(node, path, doc["bindings"])
        if "playback" in node:
            key = node.get("bindingId")
            b = doc["bindings"].get(key, {}) if isinstance(key, str) else {}
            require(
                node["playback"] is True
                and b.get("field") == "media_position"
                and b.get("source") == "entity",
                path + ".playback",
                "Expected a player position",
            )
        if "stateFormat" in node:
            ref = node.get("bindingId")
            b = doc["bindings"].get(ref, {}) if isinstance(ref, str) else {}
            formats = {
                "active": ("door", "window", "lock", "moisture", "running"),
                "condition": ("condition",),
                "hvac_mode": ("hvac",),
                "camera_state": ("camera",),
                "state": ("media", "cover"),
            }
            require(
                b.get("source") == "entity"
                and node["stateFormat"] in formats.get(b.get("field"), ()),
                path + ".stateFormat",
                "State display must match the live reading",
            )
        if "largeClock" in node:
            require(
                node["largeClock"] is True and node["display"] == "time",
                path + ".largeClock",
                "A large clock must display time",
            )

        for prop in ICON_DEFAULTS.keys() & node.keys():
            require(
                "bundledIcon" in node
                and "stateStyle" not in node
                and valid_geometry(prop, node[prop]),
                path + "." + prop,
                "Expected bounded geometry on a static bundled icon",
            )
        if "bundledIcon" in node:
            icon = node["bundledIcon"]
            require(
                isinstance(icon, str) and icon in BUNDLED_ICONS,
                path + ".bundledIcon",
                "Use a registered bundled icon ID",
            )
        if kind in ("grid", "flow") and "appearance" in node:
            require(
                node["appearance"]
                in (
                    (
                        *APPEARANCES["grid"],
                        *WIDGET_APPEARANCES,
                        *SCULPTED_APPEARANCES,
                        *SENSOR_APPEARANCES,
                        *WIDE_APPEARANCES,
                        *KIOSK_APPEARANCES,
                        *DARK_APPEARANCES,
                        *UTILITY_APPEARANCES,
                    )
                    if kind == "grid"
                    else ("energyTopology",)
                ),
                path + ".appearance",
                "Unknown appearance",
            )
        if kind == "grid" and "bindingId" in node:
            require(
                node.get("appearance") == "sculptedTransport",
                path + ".bindingId",
                "A binding on a grid requires sculpted transport",
            )
        validate_sculpted(node, path, doc["bindings"], doc["actions"])
        validate_sensor_history(node, path, doc["bindings"])
        validate_wide_board(node, path, doc["bindings"])
        validate_kiosk(node, path, doc["bindings"])
        validate_dark(node, path, doc["bindings"], doc["actions"])
        for flag in ("banner", "axisLabels", "door"):
            require(
                flag not in node or type(node[flag]) is bool,
                path + "." + flag,
                "Expected Boolean",
            )
        responsive = node.get("responsive", {})
        record(responsive, path + ".responsive", (), PROFILES)
        for profile, props in responsive.items():
            at = f"{path}.responsive.{profile}"
            record(props, at, (), (*overrides, *PRESENTATION))
            validate_presentation(props, at)
            layout(props, at)
        if parent_columns:
            for profile in PROFILES:
                placement = responsive.get(profile, {}).get(
                    "placement", node.get("placement", {})
                )
                require(
                    placement.get("column", 1) + placement.get("columns", 1) - 1
                    <= parent_columns[profile],
                    path + ".placement",
                    f"Grid placement exceeds {profile} columns",
                )
        key = node["id"]
        require(
            identifier(key) and key not in nodes,
            path + ".id",
            "Invalid or duplicate node ID",
        )
        nodes.add(key)
        require(
            depth <= c["maxDepth"] and len(nodes) <= c["maxNodes"],
            path,
            "Exceeded tree budget",
        )
        if "backdrop" in node:
            backdrop = node["backdrop"]
            at = path + ".backdrop"
            record(
                backdrop, at, ("assetId",), ("focalPoint",) if kind == "layer" else ()
            )
            validate_image(backdrop, at, assets)
            if kind == "floorPlan":
                asset = assets[backdrop["assetId"]]
                require(
                    0.5 <= asset["width"] / asset["height"] <= 2.5,
                    at,
                    "Floor plan images must have a 1:2 to 5:2 aspect ratio",
                )
        if container:
            layout(node, path)
            columns = (
                {
                    profile: responsive.get(profile, {}).get("columns", node["columns"])
                    for profile in PROFILES
                }
                if kind == "grid"
                else None
            )
            require(
                isinstance(node["children"], list), path + ".children", "Expected array"
            )
            if kind == "layer":
                validate_environment(node, path)
            for index, child in enumerate(node["children"]):
                visit(child, f"{path}.children[{index}]", depth + 1, columns)
        elif kind == "text":
            validate_details(node, path, None)
            require(string(node["text"]), path + ".text", "Expected text")
            require(
                node.get("role", "body") in ("body", "caption", "headline"),
                path + ".role",
                "Unknown text role",
            )
            if "headingLevel" in node:
                level = node["headingLevel"]
                require(
                    type(level) is int and 1 <= level <= 6,
                    path + ".headingLevel",
                    "Expected level 1 through 6",
                )
        elif kind == "clock":
            require(string(node["label"]), path + ".label", "Expected clock label")
            require(
                node["display"] in ("date", "time", "greeting"),
                path + ".display",
                "Invalid clock display",
            )
        elif kind == "image":
            validate_image(node, path, assets)
            require(
                node["fit"] in ("cover", "contain"), path + ".fit", "Unknown image fit"
            )
            decorative = node.get("decorative", False)
            require(
                type(decorative) is bool and (decorative or string(node.get("alt"))),
                path + ".alt",
                "Provide an image description or mark it decorative",
            )
        elif kind == "icon":
            from .vector_contract import validate_icon

            validate_icon(node, path, doc["bindings"], assets)
        elif kind in ("tabs", "floorPlan"):
            spatial = kind == "floorPlan"
            appearance = node.get("appearance")
            tab_icons = (
                DARK_ICONS
                if appearance == "darkOverviewTabs"
                else (UTILITY_ICONS if appearance == "utilitiesTabs" else ())
            )
            limit = c["maxFloorRooms"] if spatial else 16
            require(
                string(node["label"]),
                path + ".label",
                "Expected accessible tab group label",
            )
            panels = node["panels"]
            require(
                isinstance(panels, list) and 1 <= len(panels) <= limit,
                path + ".panels",
                f"Expected 1 through {limit} panels",
            )
            ids = set()
            regions = []
            for index, panel in enumerate(panels):
                p = f"{path}.panels[{index}]"
                record(
                    panel,
                    p,
                    ("id", "label", "root", "region")
                    if spatial
                    else ("id", "label", "root"),
                    ("icon",) if tab_icons else (),
                )
                if "icon" in panel:
                    require(panel["icon"] in tab_icons, p + ".icon", "Unknown tab icon")
                require(
                    identifier(panel["id"]) and panel["id"] not in ids,
                    p + ".id",
                    "Invalid or duplicate panel ID",
                )
                ids.add(panel["id"])
                require(string(panel["label"]), p + ".label", "Expected tab label")
                if spatial:
                    regions.append(
                        floor_region(panel["region"], regions, p + ".region")
                    )
                visit(panel["root"], p + ".root", depth + 1)
            if not spatial:
                initial = node.get("initialPanel")
                require(
                    initial is None or isinstance(initial, str) and initial in ids,
                    path + ".initialPanel",
                    "Unknown initial tab",
                )
                require(
                    node.get("appearance")
                    in (None, *TAB_APPEARANCES, "darkOverviewTabs", "utilitiesTabs"),
                    path + ".appearance",
                    "Unknown tab appearance",
                )
        elif kind == "overviewList":
            require(string(node["label"]), path + ".label", "Expected list label")
            validate_list(node, path, doc["bindings"])
        elif kind == "widgetHeading":
            validate_heading(node, path, doc["bindings"])
        elif kind in (
            "boardAvatar",
            "sculptedHeader",
            "sculptedWeather",
            "sensorGreeting",
            "wideWeather",
            "wideRoom",
            "kioskHeader",
            "kioskGlyph",
            "darkCard",
        ):
            pass
        elif kind == "flow":
            validate_flow(node, path, doc["bindings"])
        else:
            require(string(node["label"]), path + ".label", "Expected accessible label")
            if kind == "button":
                require(
                    sum(
                        target in node
                        for target in ("viewId", "actionId", "disabledReason")
                    )
                    == 1,
                    path,
                    "Expected one action, view target, or disabled explanation",
                )
                require(
                    node.get("shape", "standard") in ("standard", "round", "pill"),
                    path + ".shape",
                    "Unsupported button shape",
                )
                if "disabledReason" in node:
                    require(
                        string(node["disabledReason"])
                        and len(node["disabledReason"]) <= 160,
                        path + ".disabledReason",
                        "Expected short disabled explanation",
                    )
                    return
                if "viewId" in node:
                    require(
                        any(
                            isinstance(v, dict) and v.get("id") == node["viewId"]
                            for v in views
                        ),
                        path + ".viewId",
                        "Unknown view",
                    )
                    return
            binding = None
            if "bindingId" in node:
                ref = node["bindingId"]
                require(
                    isinstance(ref, str) and ref in doc["bindings"],
                    path + ".bindingId",
                    "Unknown binding",
                )
                binding = doc["bindings"][ref]
            if binding is not None:
                require(
                    (kind in ("chart", "seriesDay"))
                    == (binding["source"] in SERIES_SOURCES),
                    path + ".bindingId",
                    "Charts require a timestamped series",
                )
            if kind == "details":
                require(
                    binding["source"] == "entity"
                    and binding["field"] in ("calendar_event", "camera_state"),
                    path + ".bindingId",
                    "Expected calendar or camera reading",
                )
                if "nextEvent" in node:
                    require(
                        node["nextEvent"] is True
                        and binding["field"] == "calendar_event",
                        path + ".nextEvent",
                        "Expected a calendar event",
                    )
            if "stateStyle" in node:
                state_style(
                    node["stateStyle"],
                    binding_type(binding),
                    assets,
                    path + ".stateStyle",
                )
            validate_details(node, path, binding)
            validate_tile(node, path, doc["bindings"], binding)
            if "widgetMetric" in node:
                validate_widget_metric(
                    node["widgetMetric"], path + ".widgetMetric", node, binding
                )
            if "widgetChart" in node:
                validate_widget_chart(
                    node["widgetChart"], path + ".widgetChart", node["shape"]
                )
            if "energyReading" in node:
                at = path + ".energyReading"
                style = node["energyReading"]
                record(style, at, ("icon",), ("unit", "digits"))
                require(
                    style["icon"] in ICONS and binding_type(binding) == "number",
                    at,
                    "Use an energy icon and numeric reading",
                )
                validate_number_style(style, at)
            if node.get("door"):
                require(
                    binding["source"] == "entity" and binding["field"] == "active",
                    path + ".bindingId",
                    "Expected a contact reading",
                )
            if kind == "chart":
                chart_thresholds(node, path)
                if "variants" in node:
                    require(
                        binding["source"] == "forecast",
                        path + ".variants",
                        "Weather icon variants require a forecast",
                    )
                    validate_variants(node["variants"], path, assets)
                require(
                    node["shape"] in ("line", "sparkline", "area", "bars", "range"),
                    path + ".shape",
                    "Unsupported chart shape",
                )
                require(
                    "showExtrema" not in node or type(node["showExtrema"]) is bool,
                    path + ".showExtrema",
                    "Expected Boolean",
                )
            if "orientation" in node:
                require(
                    node["orientation"] in ("vertical", "horizontal"),
                    path + ".orientation",
                    "Invalid orientation",
                )
            if kind == "meter":
                require(
                    binding_type(binding) == "number",
                    path + ".bindingId",
                    "Expected numeric binding",
                )
                require(
                    finite(node["min"])
                    and (
                        "fullScale" in node
                        or (finite(node.get("max")) and node["min"] < node["max"])
                    ),
                    path,
                    "Invalid meter range",
                )
                require(
                    node["shape"]
                    in ("bar", "ring", "segments", "tank", "liquidCircle"),
                    path + ".shape",
                    "Unknown meter shape",
                )
                if node["shape"] == "segments" or "segments" in node:
                    require(
                        type(node.get("segments")) is int
                        and 1 <= node["segments"] <= 64,
                        path + ".segments",
                        "Expected 1 through 64 segments",
                    )
                for field in ("track", "fill"):
                    require(
                        field not in node
                        or isinstance(node[field], str)
                        and COLOR.fullmatch(node[field]),
                        path + "." + field,
                        "Expected a hex color",
                    )
                require(
                    "rounded" not in node or type(node["rounded"]) is bool,
                    path + ".rounded",
                    "Expected Boolean",
                )
            if "actionId" in node:
                aid = node["actionId"]
                require(
                    isinstance(aid, str) and aid in doc["actions"],
                    path + ".actionId",
                    "Unknown action",
                )
                action = doc["actions"][aid]
                field, input_type = c["operations"][action["operation"]]
                expected = {
                    "switch": "boolean",
                    "slider": "number",
                    "select": "enum",
                    "button": "none",
                }[kind]
                require(
                    input_type == expected
                    and (
                        (binding is None and field is None)
                        or (
                            binding is not None
                            and binding["source"] == "entity"
                            and binding["field"] == field
                            and action["entityId"] == binding["entityId"]
                        )
                    ),
                    path + ".actionId",
                    "Control does not match reading",
                )

    from .dashboard_composition import validate_composition
    from .weather_cards import validate_weather_card

    for i, view in enumerate(views):
        p = f"$.views[{i}]"
        record(
            view,
            p,
            ("id", "title", "root"),
            (
                "composition",
                "weather",
                "hideTitle",
                "hideIllustration",
                "headerArt",
                "titleAnchor",
                "artScale",
                "titleScale",
            ),
        )
        from . import structure

        for prop in structure.MAST:
            if prop in view:
                require(
                    structure.mast_allowed(doc, view)
                    and structure.valid(prop, view[prop], view),
                    p + "." + prop,
                    "Invalid masthead option",
                )
        if "titleScale" in view:
            require(
                type(view["titleScale"]) is int
                and view["titleScale"] in (85, 100, 115, 130)
                and bool(view.get("composition") or view.get("weather")),
                p + ".titleScale",
                "Invalid title size",
            )
        for flag in ("hideTitle", "hideIllustration"):
            require(
                type(view.get(flag, False)) is bool,
                p + "." + flag,
                "Expected visibility flag",
            )
        require(
            identifier(view["id"]) and view["id"] not in view_ids,
            p + ".id",
            "Invalid or duplicate view ID",
        )
        require(string(view["title"]), p + ".title", "Expected title")
        view_ids.add(view["id"])
        visit(view["root"], p + ".root", 1)
        if "composition" in view:
            validate_composition(
                view, theme, doc["bindings"], p + ".composition", catalog
            )
        if "weather" in view:
            validate_weather_card(view, theme, doc["bindings"], p + ".weather")
        if "headerArt" in view or "hideIllustration" in view:
            from .illustrations import has_illustration, validate_art

            require(has_illustration(view, theme), p, "Missing illustration slot")
            if "headerArt" in view:
                validate_art(view["headerArt"])
        validate_tuning(doc, view, p + ".root")
    require(
        isinstance(doc["defaultViewId"], str) and doc["defaultViewId"] in view_ids,
        "$.defaultViewId",
        "Unknown default view",
    )
