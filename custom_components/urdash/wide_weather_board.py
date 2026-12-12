"""Generate the 16-column weather, media and room dashboard."""

import re

from .contract import iter_nodes, require, string
from .derived import binding_type
from .energy_board import extra_bindings
from .reference_tiles import grid

GRID_APPEARANCES = (
    "wideWeatherBoard",
    "wideIntro",
    "wideFrame",
    "wideHeader",
    "wideGreeting",
    "wideMedia",
    "wideMediaHeading",
    "wideMediaControls",
    "wideShortcuts",
    "wideHallway",
    "wideGarden",
    "wideBathroom",
    "wideScenes",
    "wideRooms",
)
ROOM_ICONS = ("sofa", "oven", "bed")


def validate_wide_board(node, path, bindings):
    kind = node["type"]
    if kind not in ("wideWeather", "wideRoom"):
        return
    if kind == "wideRoom":
        require(
            string(node["label"]) and len(node["label"]) <= 60,
            path + ".label",
            "Expected room label",
        )
        require(node["icon"] in ROOM_ICONS, path + ".icon", "Unknown room icon")

    def read(key):
        ref = node.get(key)
        return bindings.get(ref) if isinstance(ref, str) else None

    numeric = (
        ("temperatureId", "humidityId") if kind == "wideRoom" else ("temperatureId",)
    )
    for key in numeric:
        if key in node:
            binding = read(key)
            require(
                binding
                and binding["source"] == "entity"
                and binding_type(binding) == "number",
                path + "." + key,
                "Expected a live numeric reading",
            )
    if kind != "wideWeather":
        return
    condition = read("bindingId")
    if "bindingId" in node:
        require(
            condition
            and condition["source"] == "entity"
            and condition["field"] == "condition"
            and condition["entityId"].startswith("weather."),
            path + ".bindingId",
            "Expected current weather",
        )
    for period in ("hourly", "daily"):
        key = period + "Id"
        if key in node:
            forecast = read(key)
            require(
                condition
                and forecast
                and forecast["source"] == "forecast"
                and forecast["entityId"] == condition["entityId"]
                and forecast["period"] == period,
                path + "." + key,
                "Expected a matching authorised weather series",
            )


def wide_weather_board(doc, brief, catalog, project, diagnostics):
    if "wide weather and rooms" not in brief.casefold():
        return False
    chosen = dict(
        re.findall(
            r"\b([a-z][a-z0-9_]*)\s*=\s*([a-z_]+\.[a-z0-9_]+)\b", brief.casefold()
        )
    )
    literals = dict(
        re.findall(r'\b([a-z][a-z0-9_]*)="([^"\r\n]{1,72})"', brief, re.IGNORECASE)
    )
    literals = {key.casefold(): value.strip() for key, value in literals.items()}
    bindings, actions = doc["bindings"], doc["actions"]
    live = {
        (item["entityId"], item["field"]): key
        for key, item in bindings.items()
        if item["source"] == "entity"
    }
    controls = {
        (item["entityId"], item["operation"]): key for key, item in actions.items()
    }
    photos = {
        image["label"].casefold(): image for image in project.get("images", {}).values()
    }
    assets = {}
    absent = []

    def text(key, label, level=None):
        return {
            "id": key,
            "type": "text",
            "text": label,
            **({"headingLevel": level} if level else {}),
        }

    def block(key, columns, children):
        return {**grid(key, columns, children), "appearance": key}

    def layer(key, room, photo_role, child, focal):
        result = {
            "id": key,
            "type": "layer",
            "anchor": "top",
            "appearance": room,
            "children": [child],
        }
        label = literals.get(photo_role)
        if label and (photo := photos.get(label.casefold())):
            key = photo["id"]
            assets[key] = {
                "type": "image",
                "width": photo["width"],
                "height": photo["height"],
            }
            result["backdrop"] = {"assetId": key, "focalPoint": focal}
        elif label:
            absent.append(photo_role)
        return result

    def availability(role, name, domain="sensor"):
        entity = chosen.get(role, "")
        ref = live.get((entity, name)) if entity.startswith(domain + ".") else None
        if ref is None:
            absent.append(role)
        return ref

    def reading(key, role, field, label, domain="sensor"):
        ref = availability(role, field, domain)
        return (
            {"id": key, "type": "value", "label": label, "bindingId": ref}
            if ref
            else text(key, "—")
        )

    def media_button(icon, label, operation):
        ref = controls.get((chosen.get("player"), operation))
        return {
            "id": "wide_media_" + icon,
            "type": "button",
            "label": label,
            "controlIcon": icon,
            **(
                {"actionId": ref}
                if ref
                else {"disabledReason": "No approved media operation."}
            ),
        }

    def light(role, title):
        key = "wide" + title
        entity = chosen.get(role, "")
        field, op = (
            ("power", "set_power")
            if entity.startswith("light.")
            else ("active", "set_switch_power")
        )
        ref, action = live.get((entity, field)), controls.get((entity, op))
        if ref and action:
            contents = [
                {
                    "id": "wide_light_" + role,
                    "type": "switch",
                    "label": title,
                    "bindingId": ref,
                    "actionId": action,
                    "switchTile": {"icon": "bulb", "variant": "wide"},
                }
            ]
        else:
            absent.append(role)
            contents = [text("wide_light_" + role, title + " · Unavailable")]
        return block(key, 1, contents)

    def room(role, label, icon, focal):
        card = {
            "id": "wide_room_" + role,
            "type": "wideRoom",
            "label": label,
            "icon": icon,
        }
        for key, field in (("temperatureId", "temp"), ("humidityId", "humidity")):
            if ref := availability(role + "_" + field, "value"):
                card[key] = ref
        return layer(
            "wide_room_photo_" + role, "wideRoomPhoto", role + "_photo", card, focal
        )

    weather = {"id": "wide_weather_readings", "type": "wideWeather"}
    if condition := availability("weather", "condition", "weather"):
        weather["bindingId"] = condition
        weather.update(
            {
                item["period"] + "Id": key
                for key, item in bindings.items()
                if item["source"] == "forecast"
                and item["entityId"] == chosen.get("weather")
            }
        )
    if ref := availability("temperature", "value"):
        weather["temperatureId"] = ref

    transport = {
        **grid(
            "wide_transport",
            4,
            [
                media_button("previous", "Previous track", "previous_track"),
                media_button("play", "Play", "play_media"),
                media_button("pause", "Pause", "pause_media"),
                media_button("next", "Next track", "next_track"),
            ],
        ),
        "appearance": "sculptedTransport",
    }
    if ref := availability("player", "state", "media_player"):
        transport["bindingId"] = ref
    volume = availability("player", "volume", "media_player")
    volume_action = controls.get((chosen.get("player"), "set_volume"))
    volume_tile = (
        {
            "id": "wide_volume",
            "type": "slider",
            "label": "Volume",
            "bindingId": volume,
            "actionId": volume_action,
        }
        if volume and volume_action
        else reading("wide_volume", "player", "volume", "Volume", "media_player")
    )
    media = block(
        "wideMedia",
        1,
        [
            block(
                "wideMediaHeading",
                1,
                [
                    reading(
                        "wide_artist",
                        "player",
                        "media_artist",
                        "Artist",
                        "media_player",
                    ),
                    reading(
                        "wide_track", "player", "media_title", "Track", "media_player"
                    ),
                ],
            ),
            block("wideMediaControls", 2, [transport, volume_tile]),
        ],
    )

    scene = chosen.get("scene")
    scene_action = controls.get((scene, "activate_scene"))
    if not scene_action:
        absent.append("scene")
    scenes = block(
        "wideScenes",
        1,
        [
            text("wide_scenes_label", "Scenes", 3),
            {
                "id": "wide_scene",
                "type": "button",
                "label": catalog[scene]["label"]
                if scene_action
                else "Scene unavailable",
                **(
                    {"actionId": scene_action}
                    if scene_action
                    else {"disabledReason": "No approved scene."}
                ),
            },
        ],
    )
    name = literals.get("name", "").strip()
    greeting = [
        {
            "id": "wide_greeting",
            "type": "clock",
            "label": "Greeting",
            "display": "greeting",
        }
    ]
    if name and name.isprintable():
        greeting.append(text("wide_greeting_name", name))
    shell = block(
        "wideFrame",
        16,
        [
            block(
                "wideHeader",
                1,
                [
                    block("wideGreeting", 1, greeting),
                    text("wide_home_title", "Home", 2),
                ],
            ),
            layer(
                "wide_weather_photo",
                "wideWeatherPhoto",
                "weather_photo",
                weather,
                [50, 48],
            ),
            media,
            block(
                "wideShortcuts",
                4,
                [
                    light("hallway", "Hallway"),
                    light("garden", "Garden"),
                    block(
                        "wideBathroom",
                        1,
                        [
                            text("wide_bathroom_label", "Bathroom", 3),
                            reading("wide_bathroom", "bathroom", "value", "Humidity"),
                        ],
                    ),
                    scenes,
                ],
            ),
            block(
                "wideRooms",
                3,
                [
                    room("living", "Living Room", "sofa", [52, 56]),
                    room("kitchen", "Kitchen", "oven", [50, 54]),
                    room("bedroom", "Bedroom", "bed", [53, 44]),
                ],
            ),
        ],
    )
    intro = []
    if re.search(r"\bintro\s*=\s*true\b", brief, re.IGNORECASE):
        intro.append(
            block(
                "wideIntro",
                1,
                [
                    text("wide_intro_kicker", "New layout"),
                    text("wide_intro_title", "Wide screen", 2),
                    text(
                        "wide_intro_copy",
                        "On wide screens your dashboard fills\nthe whole width, with 16 columns.",
                    ),
                ],
            )
        )
    root = block("wideWeatherBoard", 1, [*intro, shell])
    used = {ref for node in iter_nodes(root) for ref in extra_bindings(node)}
    used.update(node["bindingId"] for node in iter_nodes(root) if "bindingId" in node)
    targets = {node.get("actionId") for node in iter_nodes(root)}
    doc.update(
        views=[{"id": "overview", "title": "Home", "root": root}],
        defaultViewId="overview",
        bindings={key: binding for key, binding in bindings.items() if key in used},
        actions={key: action for key, action in actions.items() if key in targets},
    )
    doc["theme"].update(
        wideWeatherBoard=True, colorScheme="dark", accentColor="#56C98F"
    )
    doc.pop("assets", None)
    if assets:
        doc["assets"] = assets
    if absent:
        diagnostics.append(
            "Wide dashboard slots unavailable: " + ", ".join(dict.fromkeys(absent))
        )
    return True
