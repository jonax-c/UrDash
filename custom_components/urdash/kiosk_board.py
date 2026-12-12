"""Compose the room, EV and equipment kiosk from an explicit approved scope."""

import re

from .contract import iter_nodes, record, require
from .derived import binding_type
from .energy_board import extra_bindings
from .reference_tiles import grid

APPEARANCES = (
    "kioskBoard",
    "kioskColumns",
    "kioskRoomStats",
    "kioskRoomShortcuts",
    "kioskAccess",
    "kioskPills",
    "kioskCenter",
    "kioskPair",
    "kioskCard",
    "kioskEV",
    "kioskEVInfo",
    "kioskRight",
    "kioskLightPanel",
    "kioskLightHero",
    "kioskEquipmentPanel",
    "kioskEquipmentHero",
    "kioskEquipmentReadout",
    "kioskEquipmentActions",
    "kioskFoot",
)
TAB_APPEARANCES = ("kioskLights", "kioskEquipment")
ICONS = (
    "tv",
    "robot",
    "ev",
    "bulb",
    "fan",
    "camera",
    "calendar",
    "speaker",
    "broom",
    "moon",
    "sparkles",
    "kioskStatus",
)
HEADER_REFS = ("temperatureId", "residentOneId", "residentTwoId")


def validate_kiosk(node, path, bindings):
    def binding(field):
        key = node.get(field)
        return bindings.get(key) if isinstance(key, str) else None

    if node["type"] == "kioskHeader":
        for field in ("bindingId", *HEADER_REFS):
            if field not in node:
                continue
            source = binding(field)
            expected = {"bindingId": "enum", "temperatureId": "number"}.get(
                field, "boolean"
            )
            require(
                source
                and source["source"] == "entity"
                and binding_type(source) == expected
                and (field != "bindingId" or source["field"] == "condition"),
                path + "." + field,
                "Unexpected kiosk header reading",
            )
    if node["type"] == "kioskGlyph":
        require(node["icon"] in ICONS, path + ".icon", "Unknown kiosk glyph")
    if "kioskNumber" in node:
        style = node["kioskNumber"]
        at = path + ".kioskNumber"
        record(style, at, (), ("digits", "compact", "icon"))
        reading = binding("bindingId")
        require(
            reading
            and binding_type(reading) == "number"
            and type(style.get("digits", 0)) is int
            and 0 <= style.get("digits", 0) <= 2
            and type(style.get("compact", False)) is bool
            and style.get("icon") in (None, "bulb", "bolt", "music"),
            at,
            "Invalid kiosk number style",
        )
    if "kioskDetails" in node:
        reading = binding("bindingId")
        require(
            node["kioskDetails"] in ("camera", "calendar")
            and reading
            and reading["field"]
            == {"camera": "camera_state", "calendar": "calendar_event"}[
                node["kioskDetails"]
            ],
            path + ".kioskDetails",
            "Expected matching details capability",
        )
    if "kioskPill" in node:
        require(
            node["kioskPill"] in ("plain", "lock", "door", "moon"),
            path + ".kioskPill",
            "Unknown kiosk pill",
        )
    if "kioskActionIcon" in node:
        require(
            node["kioskActionIcon"] in ("headphones", "tv", "broom", "bubbles")
            and "controlIcon" not in node,
            path + ".kioskActionIcon",
            "Unknown kiosk action icon",
        )
    if "kioskSpeedId" in node:
        power, speed = binding("bindingId"), binding("kioskSpeedId")
        require(
            power
            and speed
            and power["source"] == speed["source"] == "entity"
            and power["field"] == "power"
            and speed["field"] == "speed"
            and power["entityId"] == speed["entityId"],
            path + ".kioskSpeedId",
            "Expected speed from the same fan",
        )
    if "kioskSteps" in node:
        reading = binding("bindingId")
        require(
            node["kioskSteps"] is True and reading and reading["field"] == "speed",
            path + ".kioskSteps",
            "Expected an authorized fan-speed slider",
        )


def kiosk_board(doc, brief, project, diagnostics):
    if "room and ev kiosk" not in brief.casefold():
        return False
    roles = dict(
        re.findall(
            r"\b([a-z][a-z0-9_]*)\s*=\s*([a-z_]+\.[a-z0-9_]+)\b", brief.casefold()
        )
    )
    pictures = {
        role.casefold(): title.strip()
        for role, title in re.findall(
            r'\b([a-z][a-z0-9_]*)="([^"\r\n]{1,72})"', brief, re.IGNORECASE
        )
    }
    time = re.search(
        r"\bcharge_time=((?:[01]\d|2[0-3]):[0-5]\d)\b", brief, re.IGNORECASE
    )
    photos = {
        photo["label"].casefold(): photo for photo in project.get("images", {}).values()
    }
    bindings, actions = doc["bindings"], doc["actions"]
    fields = {
        (value["entityId"], value["field"]): key
        for key, value in bindings.items()
        if value["source"] == "entity"
    }
    operations = {
        (value["entityId"], value["operation"]): key for key, value in actions.items()
    }

    def text(key, label, level=None):
        return {
            "id": key,
            "type": "text",
            "text": label,
            **({"headingLevel": level} if level else {}),
        }

    def block(key, appearance, children, cols=1):
        return {**grid(key, cols, children), "appearance": appearance}

    def field(role, attr):
        return fields.get((roles.get(role), attr))

    def operation(role, op):
        return operations.get((roles.get(role), op))

    def readonly(key, role, attr, label, **style):
        ref = field(role, attr)
        if ref:
            return {
                "id": key,
                "type": "value",
                "label": label,
                "bindingId": ref,
                **style,
            }
        if pill := style.get("kioskPill"):
            return action_button(key, label, kioskPill=pill)
        return text(key, label + " · —")

    def number(key, role, label, digits=0, compact=False, icon=None):
        return readonly(
            key,
            role,
            "value",
            label,
            kioskNumber={
                "digits": digits,
                "compact": compact,
                **({"icon": icon} if icon else {}),
            },
        )

    def action_button(key, label, role=None, op=None, **style):
        target = operation(role, op)
        return {
            "id": key,
            "type": "button",
            "label": label,
            **style,
            **(
                {"actionId": target}
                if target
                else {"disabledReason": "Keine freigegebene Home-Assistant-Aktion."}
            ),
        }

    def toggle(
        key,
        role,
        label,
        *,
        power=False,
        speed_oscillation=False,
        access_icon=None,
        pill=False,
    ):
        for name, op in (
            (("oscillation", "set_oscillation"),)
            if speed_oscillation
            else (
                ("power", "set_power"),
                ("active", "set_switch_power"),
                ("power", "set_fan_power"),
            )
        ):
            binding, action = field(role, name), operation(role, op)
            if binding and action:
                return {
                    "id": key,
                    "type": "switch",
                    "label": label,
                    "bindingId": binding,
                    "actionId": action,
                    "switchTile": {
                        "icon": "power" if power else access_icon or "bulb",
                        "variant": (
                            "kioskPower"
                            if power
                            else "kioskNeutral"
                            if speed_oscillation
                            else "kioskAccess"
                            if access_icon
                            else "kiosk"
                        ),
                    },
                }
        style = {"kioskPill": access_icon or "plain"} if pill else {}
        if field(role, "active"):
            return readonly(key, role, "active", label, **style)
        return action_button(key, label, **style)

    assets = {}

    def asset(role):
        photo = photos.get(pictures.get(role, "").casefold())
        if not photo:
            return None
        asset_id = photo["id"]
        assets[asset_id] = {
            "type": "image",
            "width": photo["width"],
            "height": photo["height"],
        }
        return asset_id

    def art(key, role, icon):
        if ref := asset(role):
            return {
                "id": key,
                "type": "image",
                "assetId": ref,
                "fit": "contain",
                "decorative": True,
            }
        return {"id": key, "type": "kioskGlyph", "icon": icon}

    def tabs(key, appearance, label, panels, initial=None):
        return {
            "id": key,
            "type": "tabs",
            "appearance": appearance,
            "label": label,
            "panels": [
                {"id": name, "label": title, "root": root}
                for name, title, root in panels
            ],
            **({"initialPanel": initial} if initial else {}),
        }

    def special_details(role, title, attr):
        ref = field(role, attr)
        return (
            {
                "id": "kiosk_" + role,
                "type": "details",
                "bindingId": ref,
                "label": title,
                "kioskDetails": role,
            }
            if ref
            else text("kiosk_" + role, title + " · Nicht verfügbar")
        )

    header = {"id": "kiosk_header", "type": "kioskHeader"}
    for key, role, attr in (
        ("bindingId", "weather", "condition"),
        ("temperatureId", "outside", "value"),
        ("residentOneId", "resident1", "active"),
        ("residentTwoId", "resident2", "active"),
    ):
        if ref := field(role, attr):
            header[key] = ref

    room = {
        "id": "kiosk_room",
        "type": "layer",
        "appearance": "kioskRoomPhoto",
        "anchor": "top",
        "children": [
            block(
                "kiosk_room_stats",
                "kioskRoomStats",
                [
                    number("kiosk_room_temp", "room_temp", "Temperatur", 2),
                    number("kiosk_room_lights", "room_lights", "Licht", icon="bulb"),
                    number("kiosk_room_power", "room_power", "Strom", icon="bolt"),
                    number("kiosk_room_music", "room_music", "Musik", icon="music"),
                    {
                        "id": "kiosk_room_sparkles",
                        "type": "kioskGlyph",
                        "icon": "sparkles",
                    },
                    {
                        "id": "kiosk_room_status",
                        "type": "kioskGlyph",
                        "icon": "kioskStatus",
                    },
                ],
                6,
            ),
            block(
                "kiosk_room_pills",
                "kioskRoomShortcuts",
                [
                    toggle("kiosk_lamp1", "light1", "Lampe 1"),
                    toggle("kiosk_ambient", "ambient", "Ambiente"),
                    toggle("kiosk_window", "window", "Küchenfenster", pill=True),
                    toggle("kiosk_balcony", "balcony", "Balkon", pill=True),
                    action_button("kiosk_room_tv", "TV", "player", "play_media"),
                    toggle("kiosk_room_fan1", "fan1", "Dyson Cool"),
                    toggle("kiosk_room_fan2", "fan2", "Dyson Pure"),
                ],
                4,
            ),
        ],
    }
    if ref := asset("room_photo"):
        room["backdrop"] = {"assetId": ref, "focalPoint": [0, 51]}

    charge = number("kiosk_charge", "charge", "Ladestand", compact=True)
    if charge["type"] == "value":
        charge.update(
            type="meter", min=0, max=100, shape="bar", fill="#4eaa5a", track="#f8faf8"
        )
    center = block(
        "kiosk_center",
        "kioskCenter",
        [
            block(
                "kiosk_media_row",
                "kioskPair",
                [
                    block(
                        "kiosk_media_card",
                        "kioskCard",
                        [
                            text("kiosk_media_title", "Multimedia", 3),
                            art("kiosk_media_art", "media_photo", "tv"),
                            block(
                                "kiosk_media_shortcuts",
                                "kioskPills",
                                [
                                    action_button(
                                        "kiosk_player_pause",
                                        "Musik pausieren",
                                        "player",
                                        "pause_media",
                                        kioskActionIcon="headphones",
                                    ),
                                    action_button(
                                        "kiosk_player_play",
                                        "TV abspielen",
                                        "player",
                                        "play_media",
                                        kioskActionIcon="tv",
                                    ),
                                ],
                                2,
                            ),
                        ],
                    ),
                    block(
                        "kiosk_vacuum_card",
                        "kioskCard",
                        [
                            text("kiosk_vacuum_title", "Rocky", 3),
                            art("kiosk_robot_art", "vacuum_photo", "robot"),
                            block(
                                "kiosk_vacuum_actions",
                                "kioskPills",
                                [
                                    action_button(
                                        "kiosk_rocky_start",
                                        "Reinigen",
                                        "vacuum",
                                        "start_vacuum",
                                        kioskActionIcon="broom",
                                    ),
                                    action_button(
                                        "kiosk_rocky_dock",
                                        "Zur Station zurückkehren",
                                        "vacuum",
                                        "dock_vacuum",
                                        kioskActionIcon="bubbles",
                                    ),
                                ],
                                2,
                            ),
                        ],
                    ),
                ],
                2,
            ),
            block(
                "kiosk_wallbox",
                "kioskEV",
                [
                    block(
                        "kiosk_ev_values",
                        "kioskEVInfo",
                        [
                            number("kiosk_power", "wallbox", "Wallbox", 2),
                            text(
                                "kiosk_fiat", "Fiat" + (" · " + time[1] if time else "")
                            ),
                            number("kiosk_remaining", "remaining", "Restzeit"),
                            number(
                                "kiosk_secondary",
                                "secondary_charge",
                                "Fiat Ladestand",
                                1,
                                True,
                            ),
                        ],
                        4,
                    ),
                    art("kiosk_ev_art", "ev_photo", "ev"),
                    charge,
                ],
            ),
            block(
                "kiosk_access",
                "kioskAccess",
                [
                    toggle(
                        "kiosk_entry",
                        "entry",
                        "Eingangstür",
                        access_icon="lock",
                        pill=True,
                    ),
                    action_button(
                        "kiosk_open_entry", "Gebäudetür öffnen", kioskPill="door"
                    ),
                    toggle(
                        "kiosk_night",
                        "night",
                        "Nachtmodus",
                        access_icon="moon",
                        pill=True,
                    ),
                ],
                3,
            ),
            block(
                "kiosk_information",
                "kioskPair",
                [
                    block(
                        "kiosk_cam_card",
                        "kioskCard",
                        [
                            art("kiosk_camera_art", "camera_photo", "camera"),
                            special_details("camera", "Kamera", "camera_state"),
                        ],
                    ),
                    block(
                        "kiosk_calendar_card",
                        "kioskCard",
                        [
                            special_details("calendar", "Kalender", "calendar_event"),
                        ],
                    ),
                ],
                2,
            ),
            block(
                "kiosk_footer",
                "kioskFoot",
                [
                    toggle("kiosk_guest", "guest", "Gästemodus"),
                    action_button("kiosk_stop", "Musik Stop", "player", "pause_media"),
                    readonly(
                        "kiosk_footer_temp",
                        "room_temp",
                        "value",
                        "Temperatur",
                        kioskPill="plain",
                        kioskNumber={"digits": 1},
                    ),
                    action_button("kiosk_shelly", "Shelly"),
                ],
                4,
            ),
        ],
    )

    rooms = (
        ("sleep", "Schlafen"),
        ("children", "Kinder"),
        ("wc", "WC"),
        ("hall", "Flur"),
        ("storage", "Abstell"),
        ("kitchen", "Küche"),
    )

    def light_panel(tab_key, role, title):
        temperature = tab_key + "_temp"
        children = [
            block(
                "kiosk_lamp_hero_" + tab_key,
                "kioskLightHero",
                [
                    number("kiosk_lamp_temp_" + tab_key, temperature, title, 1),
                    art("kiosk_lamp_art_" + tab_key, "lamp_photo", "bulb"),
                    toggle("kiosk_lamp_power_" + tab_key, role, title, power=True),
                ],
                3,
            ),
        ]
        if tab_key == "other":
            children.append(
                block(
                    "kiosk_other_places",
                    "kioskPills",
                    [
                        toggle("kiosk_place_" + room, "place_" + room, label)
                        for room, label in rooms
                    ],
                    6,
                )
            )
        return block("kiosk_lamp_panel_" + tab_key, "kioskLightPanel", children)

    lights = tabs(
        "kiosk_light_tabs",
        "kioskLights",
        "Licht",
        [
            ("living", "Wohnzimmer", light_panel("living", "light1", "Wohnzimmer")),
            ("bath", "Badezimmer", light_panel("bath", "bath", "Badezimmer")),
            (
                "other",
                "Andere",
                light_panel("other", "other_light", "Andere Räume"),
            ),
        ],
        "other",
    )

    def equipment(role, label, is_vacuum=False):
        key = "kiosk_equipment_" + role
        art_role, icon = (
            ("vacuum_photo", "robot") if is_vacuum else ("fan_photo", "fan")
        )
        controls = []
        if is_vacuum:
            controls.extend(
                [
                    action_button(key + "_start", "Reinigen", role, "start_vacuum"),
                    action_button(key + "_pause", "Pause", role, "pause_vacuum"),
                ]
            )
        else:
            ref, target = field(role, "speed"), operation(role, "set_speed")
            controls.append(
                {
                    "id": key + "_speed",
                    "type": "slider",
                    "label": label + " Geschwindigkeit",
                    "bindingId": ref,
                    "actionId": target,
                    "kioskSteps": True,
                }
                if ref and target
                else text(key + "_speed", "Geschwindigkeit · —")
            )
            controls.extend(
                [
                    toggle(key + "_night", "night", "Nachtmodus"),
                    toggle(
                        key + "_oscillate", role, "Oszillation", speed_oscillation=True
                    ),
                ]
            )
        speed = None if is_vacuum else field(role, "speed")
        return block(
            key,
            "kioskEquipmentPanel",
            [
                block(
                    key + "_hero",
                    "kioskEquipmentHero",
                    [
                        number(key + "_temp", "other_temp", "Andere Räume", 1),
                        art(key + "_art", art_role, icon),
                    ],
                    2,
                ),
                block(
                    key + "_readout",
                    "kioskEquipmentReadout",
                    [
                        readonly(
                            key + "_state",
                            role,
                            "state" if is_vacuum else "power",
                            label,
                            **({"kioskSpeedId": speed} if speed else {}),
                        ),
                        art(key + "_small", art_role, icon),
                        action_button(key + "_dock", "Station", role, "dock_vacuum")
                        if is_vacuum
                        else toggle(key + "_power", role, label, power=True),
                    ],
                    3,
                ),
                block(key + "_controls", "kioskEquipmentActions", controls, 3),
            ],
        )

    devices = tabs(
        "kiosk_equipment_tabs",
        "kioskEquipment",
        "Geräte",
        [
            (role, label, equipment(role, label, role == "vacuum"))
            for role, label in (
                ("fan1", "Dyson Cool"),
                ("fan2", "Dyson Pure"),
                ("vent", "Lüftung WC"),
                ("vacuum", "Staubsauger"),
            )
        ],
    )
    right = block("kiosk_right", "kioskRight", [lights, devices])
    root = block(
        "roomEVKiosk",
        "kioskBoard",
        [
            header,
            block("kiosk_columns", "kioskColumns", [room, center, right], 3),
        ],
    )
    members = list(iter_nodes(root))
    used = {ref for node in members for ref in extra_bindings(node)}
    used.update(node["bindingId"] for node in members if "bindingId" in node)
    targets = {node.get("actionId") for node in members}
    doc.update(
        views=[{"id": "overview", "title": "Kiosk", "root": root}],
        defaultViewId="overview",
        bindings={key: value for key, value in bindings.items() if key in used},
        actions={key: value for key, value in actions.items() if key in targets},
    )
    doc["theme"].update(roomEVKiosk=True, colorScheme="light", accentColor="#55a962")
    doc.pop("assets", None)
    if assets:
        doc["assets"] = assets
    missing = [
        role
        for role in ("room_temp", "charge", "fan1", "fan2", "camera", "calendar")
        if role not in roles
    ]
    if missing:
        diagnostics.append("Kiosk slots unavailable: " + ", ".join(missing))
    return True
