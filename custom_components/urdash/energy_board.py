"""Scoped composition and presentation options for the compact energy board."""

import re

from .contract import COLOR, finite, iter_nodes, record, require
from .derived import binding_type
from .reference_tiles import grid

APPEARANCES = {
    "grid": (
        "energyBoard",
        "energyCard",
        "energyReadings",
        "energyUsage",
        "energyPeaks",
        "energyLights",
        "energyBulbs",
        "energyDoors",
        "energyBanner",
    ),
}
ICONS = (
    "avatar",
    "home",
    "import",
    "export",
    "bolt",
    "ev",
    "solar",
    "battery",
    "peak",
    "average",
    "grid",
)
ASSIGNMENT = re.compile(r"\b([a-z][a-z0-9_]*)\s*=\s*([a-z_]+\.[a-z0-9_]+)\b")


def numeric_binding(key, bindings):
    binding = bindings.get(key) if isinstance(key, str) else None
    return (
        binding
        and binding["source"] in ("entity", "derived")
        and binding_type(binding) == "number"
    )


def validate_number_style(style, path):
    require(
        "digits" not in style
        or type(style["digits"]) is int
        and 0 <= style["digits"] <= 2,
        path + ".digits",
        "Use zero to two decimal digits",
    )
    require(
        style.get("unit") in (None, "W", "kW"),
        path + ".unit",
        "Use W or kW",
    )
    require(
        "signed" not in style or type(style["signed"]) is bool,
        path + ".signed",
        "Expected Boolean",
    )


def validate_route(steps, path, width, height):
    def point(value, at, optional=()):
        record(value, at, ("x", "y"), optional)
        x, y = value["x"], value["y"]
        require(
            finite(x) and finite(y) and 0 <= x <= width and 0 <= y <= height,
            at,
            "Route point outside the flow viewport",
        )

    require(
        isinstance(steps, list) and 1 <= len(steps) <= 8,
        path,
        "Use one to eight route points",
    )
    for index, step in enumerate(steps):
        at = f"{path}[{index}]"
        point(step, at, ("controls",))
        if "controls" in step:
            controls = step["controls"]
            require(
                isinstance(controls, list) and len(controls) == 2,
                at,
                "A cubic step uses two controls",
            )
            for coordinate, control in enumerate(controls):
                point(control, f"{at}.controls[{coordinate}]")


def validate_vertices(vertex, path, bindings):
    if "icon" in vertex:
        require(vertex["icon"] in ICONS, path + ".icon", "Unknown energy icon")
    if "color" in vertex:
        require(
            isinstance(vertex["color"], str) and COLOR.fullmatch(vertex["color"]),
            path + ".color",
            "Use hex paint",
        )
    readings = vertex.get("readings", [])
    require(
        isinstance(readings, list) and len(readings) <= 3,
        path + ".readings",
        "Use up to three independent readings",
    )
    for i, item in enumerate(readings):
        key = f"{path}.readings[{i}]"
        record(item, key, ("bindingId", "label"), ("unit", "digits", "signed"))
        require(
            numeric_binding(item["bindingId"], bindings),
            key + ".bindingId",
            "Expected a live numeric binding",
        )
        require(
            isinstance(item["label"], str) and 0 < len(item["label"].strip()) <= 60,
            key + ".label",
            "Expected a short label",
        )
        validate_number_style(item, key)


def validate_list(node, path, bindings):
    kind = node["display"]
    require(
        kind in ("presence", "countdown", "calendar"),
        path + ".display",
        "Unknown list display",
    )
    require(
        node.get("locale") in (None, "nl-NL", "en"),
        path + ".locale",
        "Unsupported locale",
    )
    entries = node["items"]
    require(
        isinstance(entries, list) and len(entries) <= 8,
        path + ".items",
        "Use up to eight items",
    )
    for index, entry in enumerate(entries):
        at = f"{path}.items[{index}]"
        record(
            entry, at, ("bindingId", "label"), ("icon",) if kind == "presence" else ()
        )
        if "icon" in entry:
            require(
                entry["icon"] in ("male", "female"),
                at + ".icon",
                "Unknown presence symbol",
            )
        ref = entry["bindingId"]
        binding = bindings.get(ref) if isinstance(ref, str) else None
        require(
            binding is not None
            and binding["source"] == "entity"
            and (
                binding_type(binding) == "boolean"
                if kind == "presence"
                else binding["field"] == "calendar_event"
            ),
            at + ".bindingId",
            "Expected an approved presence or calendar binding",
        )
        require(
            isinstance(entry["label"], str) and 0 < len(entry["label"].strip()) <= 60,
            at + ".label",
            "Expected a short label",
        )


def extra_bindings(node):
    if card := node.get("sensorCard"):
        yield card["readingId"]
    for key in (
        "temperatureId",
        "humidityId",
        "hourlyId",
        "dailyId",
        "residentOneId",
        "residentTwoId",
        "kioskSpeedId",
        "headingId",
        "dimmerPowerId",
    ):
        if ref := node.get(key):
            yield ref
    for row in node.get("rows", ()) if node["type"] == "darkCard" else ():
        for part in row:
            if ref := part.get("bindingId"):
                yield ref
    if scale := node.get("fullScale", {}).get("bindingId"):
        yield scale
    if forecast := node.get("forecastId"):
        yield forecast
    if caption := node.get("switchTile", {}).get("captionBindingId"):
        yield caption
    for item in node.get("items", ()):
        yield item["bindingId"]
    for edge in node.get("connections", ()):
        yield edge["bindingId"]
    for vertex in node.get("vertices", ()):
        for reading in vertex.get("readings", ()):
            yield reading["bindingId"]


def component(key, columns, children):
    return {**grid(key, columns, children), "appearance": key}


def energy_board(doc, brief, diagnostics):
    if not any(
        cue in brief
        for cue in (
            "001 energy dashboard",
            "dutch energy dashboard",
            "荷蘭文能源儀表板",
        )
    ):
        return
    chosen = dict(ASSIGNMENT.findall(brief))
    bindings, actions = doc["bindings"], doc["actions"]
    nodes = {
        node["id"]: node for view in doc["views"] for node in iter_nodes(view["root"])
    }
    absent = []

    def reference(role, *, field=None, source="entity", numeric=False):
        entity = chosen.get(role)
        key = next(
            (
                key
                for key, binding in bindings.items()
                if entity
                and binding.get("entityId") == entity
                and binding["source"] == source
                and (field is None or binding["field"] == field)
                and (not numeric or binding_type(binding) == "number")
            ),
            None,
        )
        if key is None:
            absent.append(role)
        return key

    def text(key, label):
        return {"id": key, "type": "text", "text": label}

    def list_node(key, tag, layout, roles):
        items = []
        for role, label, field, *symbols in roles:
            if ref := reference(role, field=field):
                items.append(
                    {
                        "label": label,
                        "bindingId": ref,
                        **({"icon": symbols[0]} if symbols else {}),
                    }
                )
        return {
            "id": key,
            "type": "overviewList",
            "label": tag,
            "display": layout,
            "locale": "nl-NL",
            "items": items,
        }

    def number(role, label, icon, digits=2, unit=None):
        if ref := reference(role, numeric=True):
            style = {"icon": icon, "digits": digits}
            if unit:
                style["unit"] = unit
            return {
                "id": "board_" + role,
                "type": "value",
                "label": label,
                "bindingId": ref,
                "energyReading": style,
            }
        return text("board_" + role, "—")

    def light(role, label):
        entity = chosen.get(role)
        allowed = ("set_power", "set_switch_power")
        aid = next(
            (
                key
                for key, action in actions.items()
                if action["entityId"] == entity and action["operation"] in allowed
            ),
            None,
        )
        if aid is None:
            absent.append(role)
            return text("board_" + role, label + " · —")
        field = "power" if actions[aid]["operation"] == "set_power" else "active"
        if ref := reference(role, field=field):
            return {
                "id": "board_" + role,
                "type": "switch",
                "label": label,
                "bindingId": ref,
                "actionId": aid,
                "switchTile": {
                    "icon": "bulb",
                    "variant": "lamp",
                    "onText": "Aan",
                    "offText": "Uit",
                },
            }
        return text("board_" + role, label + " · —")

    def door(role, label):
        if ref := reference(role, field="active"):
            return {
                "id": "board_" + role,
                "type": "value",
                "label": label,
                "bindingId": ref,
                "door": True,
            }
        return text("board_" + role, label + " · —")

    banner = component(
        "energyBanner",
        4,
        [
            {"id": "board_avatar", "type": "boardAvatar"},
            list_node(
                "board_presence",
                "Aanwezigheid",
                "presence",
                [
                    ("home1", "Thuis", "active", "male"),
                    ("home2", "Afwezig", "active", "female"),
                ],
            ),
            list_node(
                "board_countdown",
                "Ophaaldagen",
                "countdown",
                [
                    (role, label, "calendar_event")
                    for role, label in (
                        ("gft", "GFT"),
                        ("pmd", "PMD"),
                        ("rest", "Huisvuil"),
                        ("paper", "Papier & Karton"),
                    )
                ],
            ),
            {
                "id": "board_clock",
                "type": "clock",
                "display": "time",
                "label": "Lokale tijd",
                "banner": True,
            },
        ],
    )

    vertices, connections = [], []
    coords = [
        ("solar", "Zon", "solar", 39, 36, "#B77ABA"),
        ("grid", "Net", "grid", 125, 36, "#9292EC"),
        ("car", "EV", "ev", 210, 36, "#CB639C"),
        ("battery", "Batterij", "grid", 39, 155, "#CB639C"),
        ("house", "Thuis", "home", 210, 155, "#9292EC"),
    ]
    # The descending branches bend inward into one horizontal bus at the lower nodes.
    routes = {
        "solar": [
            {"x": 39, "y": 83},
            {
                "x": 106,
                "y": 155,
                "controls": [{"x": 39, "y": 126}, {"x": 62, "y": 155}],
            },
        ],
        "grid": [
            {"x": 125, "y": 97},
            {
                "x": 106,
                "y": 155,
                "controls": [{"x": 125, "y": 143}, {"x": 117, "y": 155}],
            },
        ],
        "battery": [{"x": 106, "y": 155}],
    }
    for role, label, icon, x, y, color in coords:
        ref = reference(role, numeric=True)
        vertices.append(
            {
                "id": role,
                "label": label,
                "icon": icon,
                "x": x,
                "y": y,
                "color": color,
                "readings": [
                    {
                        "bindingId": ref,
                        "label": label,
                        "unit": "kW",
                        "digits": 1,
                        "signed": role == "battery",
                    }
                ]
                if ref
                else [],
            }
        )
        if role == "grid":
            for slot, caption in (
                ("grid_import", "Afname"),
                ("grid_export", "Injectie"),
            ):
                if slot in chosen and (measurement := reference(slot, numeric=True)):
                    vertices[-1]["readings"].append(
                        {
                            "bindingId": measurement,
                            "label": caption,
                            "unit": "kW",
                            "digits": 1,
                        }
                    )
        if ref and role != "house":
            connections.append(
                {
                    "from": role,
                    "to": "house",
                    **({"route": routes[role]} if role in routes else {}),
                    "bindingId": ref,
                    "positiveDirection": "forward",
                }
            )

    trace = reference("trace", field="value", source="history")
    chart = text("board_trace", "Verbruik · —")
    if trace:
        bindings[trace] = {**bindings[trace], "mode": "statistics"}
        chart = {
            "id": "board_trace",
            "type": "chart",
            "label": "Verbruik",
            "shape": "bars",
            "bindingId": trace,
            "axisLabels": True,
            "gridlines": {
                "horizontal": {"ticks": 4, "pattern": "dotted", "color": "#AFB6D8"}
            },
            "annotations": [
                {
                    "select": "max",
                    "size": 9,
                    "fill": "#B84A88",
                    "color": "#FFFFFF",
                    "squareTag": "2",
                }
            ],
        }

    energy = component(
        "energyCard",
        3,
        [
            component(
                "energyUsage",
                1,
                [
                    component(
                        "energyReadings",
                        4,
                        [
                            number(role, label, icon)
                            for role, label, icon in (
                                ("import_kwh", "Afname", "import"),
                                ("export_kwh", "Teruglevering", "export"),
                                ("solar_kwh", "Zon", "bolt"),
                                ("ev_kwh", "Laadpaal", "ev"),
                            )
                        ],
                    ),
                    chart,
                ],
            ),
            {
                "id": "board_topology",
                "type": "flow",
                "label": "Energiestroom",
                "width": 240,
                "height": 200,
                "appearance": "energyTopology",
                "vertices": vertices,
                "connections": connections,
            },
            component(
                "energyPeaks",
                1,
                [
                    number("peak", "Piekverbruik", "peak", 1, "W"),
                    number("average", "Gemiddeld verbruik", "average", 1, "W"),
                ],
            ),
        ],
    )
    calendar = list_node(
        "board_calendar",
        "Agenda",
        "calendar",
        [(f"event{i}", "Agenda", "calendar_event") for i in range(1, 6)],
    )
    lighting = component(
        "energyLights",
        2,
        [
            component(
                "energyBulbs",
                2,
                [
                    light(f"light{i}", name)
                    for i, name in enumerate(
                        (
                            "Woonkamer",
                            "Keuken",
                            "Eethoek",
                            "Studio",
                            "Badkamer",
                            "Toilet",
                        ),
                        1,
                    )
                ],
            ),
            component(
                "energyDoors",
                1,
                [
                    door(f"door{i}", name)
                    for i, name in enumerate(("Voordeur", "Zijdeur", "Terras"), 1)
                ],
            ),
        ],
    )
    root = component(
        "energyBoard",
        3,
        [
            banner,
            nodes.get("weather_readouts")
            or text("board_weather_missing", "Welkom · —"),
            energy,
            nodes.get("status_tiles") or text("board_status_missing", "Status · —"),
            calendar,
            lighting,
        ],
    )
    doc["views"] = [{"id": "overview", "title": "Overzicht", "root": root}]
    doc["defaultViewId"] = "overview"
    doc["theme"].update(
        energyBoard=True, colorScheme="dark", accentColor="#A38CEB", density="compact"
    )
    if absent:
        diagnostics.append("Energy dashboard slots unavailable: " + ", ".join(absent))
    members = list(iter_nodes(root))
    selected = {key for node in members for key in extra_bindings(node)}
    selected.update(node["bindingId"] for node in members if "bindingId" in node)
    doc["bindings"] = {
        key: binding for key, binding in bindings.items() if key in selected
    }
    used = {node.get("actionId") for node in members}
    doc["actions"] = {key: action for key, action in actions.items() if key in used}
