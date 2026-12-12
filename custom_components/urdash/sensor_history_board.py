"""Generate the compact sensor and room-light dashboard."""

import re

from .contract import iter_nodes, record, require, string
from .derived import binding_type
from .energy_board import extra_bindings
from .reference_tiles import grid

APPEARANCES = (
    "sensorHistoryBoard",
    "sensorHistoryPair",
    "sensorHistoryLights",
    "sensorHistoryLight",
)


def validate_sensor_history(node, path, bindings):
    def resolve(key):
        return bindings.get(key) if isinstance(key, str) else None

    if node["type"] == "sensorGreeting":
        if "name" in node:
            name = node["name"]
            require(
                string(name) and name.isprintable() and len(name) <= 40,
                path + ".name",
                "Expected a short name",
            )
        if "bindingId" in node:
            weather = resolve(node["bindingId"])
            require(
                weather
                and weather["source"] == "entity"
                and weather["entityId"].startswith("weather.")
                and weather["field"] == "condition",
                path + ".bindingId",
                "Expected an approved current weather condition",
            )
        if "temperatureId" in node:
            temperature = resolve(node["temperatureId"])
            require(
                temperature
                and temperature["source"] == "entity"
                and binding_type(temperature) == "number",
                path + ".temperatureId",
                "Expected a current numeric reading",
            )
    if "sensorCard" in node:
        at = path + ".sensorCard"
        card = node["sensorCard"]
        record(card, at, ("readingId", "icon"), ("digits",))
        current, history = resolve(card["readingId"]), resolve(node["bindingId"])
        require(
            node["shape"] == "area"
            and current
            and history
            and current["source"] == "entity"
            and history["source"] == "history"
            and current["entityId"] == history["entityId"]
            and current["field"] == history["field"]
            and binding_type(current) == "number",
            at + ".readingId",
            "Expected an area chart and a live reading of the same sensor",
        )
        digits = card.get("digits", 0)
        require(
            type(digits) is int and 0 <= digits <= 2,
            at + ".digits",
            "Expected zero to two fractional digits",
        )
        require(
            card["icon"] in ("thermometer", "humidity"),
            at + ".icon",
            "Unknown sensor icon",
        )
    if "historyLevel" in node:
        reading = resolve(node.get("bindingId"))
        require(
            node["historyLevel"] is True
            and node.get("orientation", "horizontal") == "horizontal"
            and reading
            and reading["source"] == "entity"
            and reading["field"] == "brightness",
            path + ".historyLevel",
            "Expected a horizontal brightness slider",
        )


def sensor_history_board(doc, brief, catalog, diagnostics):
    if "mobile sensor history" not in brief.casefold():
        return False
    chosen = dict(
        re.findall(
            r"\b([a-z][a-z0-9_]*)\s*=\s*([a-z_]+\.[a-z0-9_]+)\b", brief.casefold()
        )
    )
    bindings, actions = doc["bindings"], doc["actions"]
    live = {
        (b["entityId"], b["field"]): key
        for key, b in bindings.items()
        if b["source"] == "entity"
    }
    controls = {
        (action["entityId"], action["operation"]): key
        for key, action in actions.items()
    }
    missing = []

    def literal(key, max_length, default=None):
        match = re.search(
            rf'\b{key}="([^"\n]{{1,{max_length}}})"', brief, re.IGNORECASE
        )
        return match[1].strip() if match and match[1].strip().isprintable() else default

    def group(key, appearance, columns, children):
        return {**grid(key, columns, children), "appearance": appearance}

    def unavailable(key, label):
        missing.append(label)
        return {"id": key, "type": "text", "text": label + " · Unavailable"}

    def card(role, icon, digits, color):
        entity = chosen.get(role)
        reading = live.get((entity, "value"))
        key = "mobile_" + role
        if not reading or not entity.startswith("sensor."):
            return unavailable(key, role.capitalize())
        bindings[key] = {
            "source": "history",
            "entityId": entity,
            "field": "value",
            "window": "rolling",
            "hours": 24,
            "bucketMinutes": 60,
            "aggregation": "mean",
        }
        return {
            "id": key,
            "type": "chart",
            "label": catalog[entity]["label"],
            "bindingId": key,
            "shape": "area",
            "interpolation": "smooth",
            "lineColor": color,
            "showExtrema": True,
            "areaFill": {
                "baseline": "plotMin",
                "direction": "down",
                "opacity": 1,
                "stops": [
                    {"offset": 0, "color": color, "opacity": 0.28},
                    {"offset": 1, "color": color, "opacity": 0.04},
                ],
            },
            "sensorCard": {"readingId": reading, "icon": icon, "digits": digits},
        }

    def light(role):
        key = "mobile_" + role
        entity = chosen.get(role, "")
        power, trigger = (
            live.get((entity, "power")),
            controls.get((entity, "set_power")),
        )
        if not power or not trigger or not entity.startswith("light."):
            return group(
                key,
                "sensorHistoryLight",
                1,
                [unavailable(key + "_unavailable", role.capitalize())],
            )
        label = catalog[entity]["label"]
        brightness, adjust = (
            live.get((entity, "brightness")),
            controls.get((entity, "set_brightness")),
        )
        tile = {"icon": "bulb", "variant": "history"}
        children = [
            {
                "id": key + "_power",
                "type": "switch",
                "label": label,
                "bindingId": power,
                "actionId": trigger,
                "switchTile": tile,
            }
        ]
        if brightness:
            tile["captionBindingId"] = brightness
        if brightness and adjust:
            children.append(
                {
                    "id": key + "_brightness",
                    "type": "slider",
                    "label": label + " brightness",
                    "bindingId": brightness,
                    "actionId": adjust,
                    "historyLevel": True,
                }
            )
        return group(key, "sensorHistoryLight", 1, children)

    greeting = {"id": "mobile_greeting", "type": "sensorGreeting"}
    if name := literal("name", 40):
        greeting["name"] = name
    weather = live.get((chosen.get("weather"), "condition"))
    if weather and bindings[weather]["entityId"].startswith("weather."):
        greeting["bindingId"] = weather
    if degrees := live.get((chosen.get("weather_temperature"), "value")):
        greeting["temperatureId"] = degrees
    room = {
        "id": "mobile_room",
        "type": "text",
        "headingLevel": 3,
        "text": literal("room", 60, "Living Room"),
    }
    root = group(
        "sensorHistoryBoard",
        "sensorHistoryBoard",
        1,
        [
            greeting,
            group(
                "mobile_pair",
                "sensorHistoryPair",
                2,
                [
                    card("temperature", "thermometer", 1, "#E98550"),
                    card("humidity", "humidity", 0, "#46A5D9"),
                ],
            ),
            group(
                "mobile_lights",
                "sensorHistoryLights",
                1,
                [room, light("dimmer"), light("sconce")],
            ),
        ],
    )
    nodes = list(iter_nodes(root))
    used = {ref for node in nodes for ref in extra_bindings(node)}
    used.update(node["bindingId"] for node in nodes if "bindingId" in node)
    targets = {node.get("actionId") for node in nodes}
    doc.update(
        defaultViewId="overview",
        views=[{"id": "overview", "title": "Home", "root": root}],
        bindings={key: value for key, value in bindings.items() if key in used},
        actions={key: value for key, value in actions.items() if key in targets},
    )
    doc["theme"].update(
        sensorHistoryBoard=True, colorScheme="light", accentColor="#F58545"
    )
    doc.pop("assets", None)
    if missing:
        diagnostics.append("Sensor history slots unavailable: " + ", ".join(missing))
    return True
