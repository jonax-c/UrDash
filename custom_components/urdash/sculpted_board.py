"""Compose the sculpted mobile board from explicitly approved HA entities."""

import re

from .contract import iter_nodes, require, string
from .derived import binding_type
from .energy_board import extra_bindings
from .reference_tiles import grid

APPEARANCES = (
    "sculptedBoard",
    "sculptedUpper",
    "sculptedQuick",
    "sculptedMedia",
    "sculptedTransport",
    "sculptedLower",
    "sculptedWeather",
    "sculptedConditions",
    "sculptedLevels",
    "sculptedForecastView",
)
SLOTS = ("sculptedBoard", "sculptedForecastView")
QUICK = (
    ("wifi", "Wi-Fi"),
    ("bluetooth", "Bluetooth"),
    ("alarm", "Alarm"),
    ("notifications", "Notifications"),
)
BUTTON_ICONS = (*[role for role, _ in QUICK], "previous", "play", "pause", "next")


def validate_sculpted(node, path, bindings, actions):
    def lookup(key):
        ref = node.get(key)
        return bindings.get(ref) if isinstance(ref, str) else None

    if node.get("appearance") == "sculptedTransport" and "bindingId" in node:
        state = lookup("bindingId")
        require(
            state
            and state["source"] == "entity"
            and state["entityId"].startswith("media_player.")
            and state["field"] == "state",
            path + ".bindingId",
            "Expected the selected player's state",
        )
        operations = {
            "previous": "previous_track",
            "play": "play_media",
            "pause": "pause_media",
            "next": "next_track",
        }
        children = node["children"]
        require(
            isinstance(children, list), path + ".children", "Expected media controls"
        )
        for index, child in enumerate(children):
            at = f"{path}.children[{index}]"
            require(
                isinstance(child, dict) and child.get("type") == "button",
                at,
                "Expected a media button",
            )
            icon, ref = child.get("controlIcon"), child.get("actionId")
            require(
                isinstance(icon, str) and icon in operations,
                at,
                "Expected a transport icon",
            )
            if ref is not None:
                target = actions.get(ref) if isinstance(ref, str) else None
                require(
                    target
                    and target["entityId"] == state["entityId"]
                    and target["operation"] == operations[icon],
                    at,
                    "Transport controls must match the selected player",
                )
    if node["type"] == "sculptedWeather":
        reading = lookup("bindingId")
        require(
            node["display"] in ("icon", "outlook")
            and string(node["label"])
            and reading
            and reading["source"] == "entity"
            and reading["entityId"].startswith("weather.")
            and reading["field"] == "condition",
            path,
            "Expected a current weather condition",
        )
        if "forecastId" in node:
            forecast = lookup("forecastId")
            require(
                node["display"] == "outlook"
                and forecast
                and forecast["source"] == "forecast"
                and forecast["period"] == "daily"
                and forecast["entityId"] == reading["entityId"],
                path + ".forecastId",
                "Expected a daily forecast from the same weather entity",
            )
    if "sculptedTemperature" in node:
        reading = lookup("bindingId")
        require(
            node["sculptedTemperature"] is True
            and reading
            and binding_type(reading) == "number",
            path + ".sculptedTemperature",
            "Expected a numeric temperature",
        )
    if "sculptedLevel" in node:
        require(
            node["sculptedLevel"] in ("percent", "speaker")
            and node.get("orientation") == "vertical",
            path + ".sculptedLevel",
            "Expected a vertical slider with a percent or speaker display",
        )
    if "controlIcon" in node:
        require(
            node["controlIcon"] in BUTTON_ICONS,
            path + ".controlIcon",
            "Unknown control icon",
        )


def sculpted_board(doc, brief, diagnostics):
    if "sculpted mobile controls" not in brief.casefold():
        return False
    chosen = dict(
        re.findall(
            r"\b([a-z][a-z0-9_]*)\s*=\s*([a-z_]+\.[a-z0-9_]+)\b", brief.casefold()
        )
    )
    bindings, actions = doc["bindings"], doc["actions"]
    by_field = {
        (b["entityId"], b["field"]): key
        for key, b in bindings.items()
        if b["source"] == "entity"
    }
    by_operation = {(a["entityId"], a["operation"]): key for key, a in actions.items()}
    missing = []

    def field(role, name, domain=None):
        entity = chosen.get(role, "")
        if domain and not entity.startswith(domain + "."):
            return None
        return by_field.get((entity, name))

    def action(role, operation):
        return by_operation.get((chosen.get(role), operation))

    def group(name, columns, children):
        return {**grid(name, columns, children), "appearance": name}

    def text(key, label="—"):
        return {"id": key, "type": "text", "text": label}

    def reading(key, label, binding, **style):
        return (
            {"id": key, "type": "value", "label": label, "bindingId": binding, **style}
            if binding
            else text(key)
        )

    def button(icon, label, operation=None):
        key = action("player", operation)
        return {
            "id": "sculpted_" + icon,
            "type": "button",
            "label": label,
            "controlIcon": icon,
            **(
                {"actionId": key}
                if key
                else {
                    "disabledReason": "No approved Home Assistant operation is available."
                }
            ),
        }

    quick = []
    for role, label in QUICK:
        ref, operation = field(role, "active"), action(role, "set_switch_power")
        quick.append(
            {
                "id": "sculpted_" + role,
                "type": "switch",
                "label": label,
                "bindingId": ref,
                "actionId": operation,
                "switchTile": {"icon": role, "variant": "sculpted"},
            }
            if ref and operation
            else button(role, label)
        )

    forecasts = {
        binding["period"]: key
        for key, binding in bindings.items()
        if binding["source"] == "forecast"
        and binding["entityId"] == chosen.get("weather")
    }
    condition = field("weather", "condition", "weather")

    def weather(display):
        key = "sculpted_" + display
        if not condition:
            return text(key, "Weather unavailable")
        return {
            "id": key,
            "type": "sculptedWeather",
            "label": "Current weather",
            "display": display,
            "bindingId": condition,
            **(
                {"forecastId": forecasts["daily"]}
                if display == "outlook" and "daily" in forecasts
                else {}
            ),
        }

    position, duration = (
        field("player", f"media_{name}", "media_player")
        for name in ("position", "duration")
    )
    progress = text("sculpted_progress", "Progress unavailable")
    if position and (seek := action("player", "seek_media")):
        progress = {
            "id": "sculpted_progress",
            "type": "slider",
            "label": "Playback progress",
            "bindingId": position,
            "actionId": seek,
        }
    elif position and duration:
        key = "sculpted_media_progress"
        bindings[key] = {
            "source": "derived",
            "operation": "percentage",
            "inputs": [position, duration],
            "unit": "%",
        }
        progress = {
            "id": "sculpted_progress",
            "type": "meter",
            "shape": "bar",
            "label": "Playback progress",
            "min": 0,
            "max": 100,
            "bindingId": key,
        }
    transport = group(
        "sculptedTransport",
        4,
        [
            button("previous", "Previous track", "previous_track"),
            button("play", "Play", "play_media"),
            button("pause", "Pause", "pause_media"),
            button("next", "Next track", "next_track"),
        ],
    )
    if state := field("player", "state", "media_player"):
        transport["bindingId"] = state

    def slider(role, name, domain, op, label, style):
        ref, target = field(role, name, domain), action(role, op)
        key = "sculpted_" + name
        if not ref or not target:
            missing.append(label)
            return text(key)
        return {
            "id": key,
            "type": "slider",
            "label": label,
            "bindingId": ref,
            "actionId": target,
            "orientation": "vertical",
            "sculptedLevel": style,
        }

    temperature = field("temperature", "value", "sensor")
    if not temperature:
        missing.append("Temperature")
    if not condition:
        missing.append("Weather")
    if not state:
        missing.append("Media")
    root = group(
        "sculptedBoard",
        1,
        [
            {"id": "sculpted_header", "type": "sculptedHeader"},
            group(
                "sculptedUpper",
                2,
                [
                    group("sculptedQuick", 2, quick),
                    group(
                        "sculptedMedia",
                        1,
                        [
                            reading(
                                "sculpted_track",
                                "Track",
                                field("player", "media_title", "media_player"),
                            ),
                            reading(
                                "sculpted_artist",
                                "Artist",
                                field("player", "media_artist", "media_player"),
                            ),
                            progress,
                            transport,
                        ],
                    ),
                ],
            ),
            group(
                "sculptedLower",
                2,
                [
                    group(
                        "sculptedWeather",
                        1,
                        [
                            group(
                                "sculptedConditions",
                                2,
                                [
                                    weather("icon"),
                                    reading(
                                        "sculpted_temperature",
                                        "Temperature",
                                        temperature,
                                        sculptedTemperature=True,
                                    ),
                                ],
                            ),
                            weather("outlook"),
                        ],
                    ),
                    group(
                        "sculptedLevels",
                        2,
                        [
                            slider(
                                "level",
                                "brightness",
                                "light",
                                "set_brightness",
                                "Brightness",
                                "percent",
                            ),
                            slider(
                                "player",
                                "volume",
                                "media_player",
                                "set_volume",
                                "Volume",
                                "speaker",
                            ),
                        ],
                    ),
                ],
            ),
        ],
    )
    views = [{"id": "overview", "title": "Overview", "root": root}]
    if forecasts:
        views.append(
            {
                "id": "forecast",
                "title": "Forecast",
                "root": group(
                    "sculptedForecastView",
                    1,
                    [
                        {
                            "id": "sculpted_forecast_" + period,
                            "type": "chart",
                            "bindingId": ref,
                            "label": period.capitalize() + " forecast",
                            "shape": "range" if period == "daily" else "line",
                        }
                        for period, ref in sorted(forecasts.items())
                    ],
                ),
            }
        )
    doc.update(views=views, defaultViewId="overview")
    doc["theme"].update(
        sculptedBoard=True,
        colorScheme="light",
        accentColor="#EAB522",
        navigation={width: "dock" for width in ("phone", "tablet", "desktop")},
    )
    if match := re.search(r'\bcredit="([^"\n]{1,80})"', brief):
        doc["theme"]["sculptedCredit"] = match[1]
    if missing:
        diagnostics.append("Sculpted slots unavailable: " + ", ".join(missing))

    nodes = [member for view in views for member in iter_nodes(view["root"])]
    used = {ref for node in nodes for ref in extra_bindings(node)}
    used.update(node["bindingId"] for node in nodes if "bindingId" in node)
    for key in list(used):
        used.update(bindings[key].get("inputs", ()))
    doc["bindings"] = {key: value for key, value in bindings.items() if key in used}
    targets = {node.get("actionId") for node in nodes}
    doc["actions"] = {key: value for key, value in actions.items() if key in targets}
    doc.pop("assets", None)
    return True
