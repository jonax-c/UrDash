"""Generate the compact environment panel and Boolean status tiles."""

import re

from .contract import iter_nodes, record, require
from .derived import binding_type

READOUTS = (
    ("outdoor", "cloud", "Outdoor temperature", "Temperatuur Buiten", 0),
    ("humidity", "humidity", "Indoor humidity", "Luchtvochtigheid Binnen", 1),
    ("indoor", "thermometer", "Indoor temperature", "Temperatuur Binnen", 1),
)
SWITCHES = (
    ("cake", "Birthday", "Verjaardag"),
    ("dog", "Dog walk", "Hond"),
    ("graduation", "Study", "Studie"),
    ("shield", "Shield", "Beveiliging"),
    ("washer", "Washer", "Wasmachine"),
    ("ev", "EV connected", "EV Connected"),
)
CAPTIONS = {"dog": "Dog minutes", "graduation": "Study minutes"}
GROUP_IDS = (
    "energyBoard",
    "widgetBoard",
    "sculptedBoard",
    "sculptedForecastView",
    "sensorHistoryBoard",
    "wideWeatherBoard",
    "roomEVKiosk",
    "darkHomeOverview",
    "utilitiesBoard",
    "energy_status",
    "weather_readouts",
    "status_tiles",
)
FIELDS = {
    "layer": ("appearance",),
    "value": ("readout",),
    "switch": ("switchTile",),
}
ASSIGNMENT = re.compile(
    r"\b(outdoor|humidity|indoor|cake|dog|graduation|shield|washer|ev|"
    r"dog_minutes|graduation_minutes)\s*=\s*([a-z_]+\.[a-z0-9_]+)\b"
)


def assignments(brief):
    return dict(ASSIGNMENT.findall(brief))


def requested(brief, assigned):
    return (
        any(key in assigned for key, *_ in READOUTS)
        or any(cue in brief for cue in ("weather readout", "天氣讀值", "溫濕度卡")),
        any(key in assigned for key, *_ in SWITCHES)
        or any(cue in brief for cue in ("status tiles", "狀態磚", "開關磚")),
    )


def validate_tile(node, path, bindings, binding):
    if "readout" in node:
        at = path + ".readout"
        style = node["readout"]
        record(style, at, ("icon",), ("digits", "compactUnit", "locale"))
        require(
            style["icon"] in tuple(icon for _, icon, *_ in READOUTS),
            at + ".icon",
            "Unknown readout icon",
        )
        require(
            binding_type(binding) == "number"
            and binding["source"] in ("entity", "derived"),
            at,
            "Readouts need a live number",
        )
        require(
            "digits" not in style
            or type(style["digits"]) is int
            and 0 <= style["digits"] <= 2,
            at + ".digits",
            "Expected zero to two fraction digits",
        )
        require(
            "compactUnit" not in style or type(style["compactUnit"]) is bool,
            at + ".compactUnit",
            "Expected Boolean",
        )
        require(
            style.get("locale") in (None, "en", "nl-NL"),
            at + ".locale",
            "Unsupported locale",
        )
    if "switchTile" in node:
        at = path + ".switchTile"
        style = node["switchTile"]
        record(
            style,
            at,
            ("icon",),
            ("onText", "offText", "captionBindingId", "captionUnit", "variant"),
        )
        require(
            (
                style["icon"] in ("wifi", "bluetooth", "alarm", "notifications")
                if style.get("variant") == "sculpted"
                else style["icon"]
                in (
                    *tuple(key for key, *_ in SWITCHES),
                    "bulb",
                    "water",
                    "power",
                    "lock",
                    "moon",
                )
            ),
            at + ".icon",
            "Unknown switch icon",
        )
        require(
            style.get("variant")
            in (
                None,
                "lamp",
                "habit",
                "sculpted",
                "history",
                "wide",
                "kiosk",
                "kioskPower",
                "kioskAccess",
                "kioskNeutral",
            ),
            at + ".variant",
            "Unknown tile variant",
        )
        for field in ("onText", "offText", "captionUnit"):
            if field in style:
                text = style[field]
                require(
                    isinstance(text, str)
                    and text.isprintable()
                    and 0 < len(text.strip()) <= (24 if field == "captionUnit" else 60),
                    at + "." + field,
                    "Expected short text",
                )
        if "captionBindingId" in style:
            key = style["captionBindingId"]
            require(
                isinstance(key, str) and key in bindings,
                at + ".captionBindingId",
                "Unknown caption binding",
            )
            caption = bindings[key]
            require(
                caption["source"] in ("entity", "derived")
                and binding_type(caption) == "number",
                at + ".captionBindingId",
                "Caption needs a live number",
            )
        if style.get("variant") == "habit":
            require(
                "captionBindingId" in style
                and bindings[style["captionBindingId"]]["source"] == "derived"
                and bindings[style["captionBindingId"]]["operation"] == "percentage",
                at + ".captionBindingId",
                "A habit uses a live completion ratio",
            )
        require(
            "captionUnit" not in style or "captionBindingId" in style,
            at + ".captionUnit",
            "Caption unit needs a caption binding",
        )


def validate_environment(node, path):
    if "appearance" not in node:
        return
    if node["appearance"] == "kioskRoomPhoto":
        children = node["children"]
        require(
            len(children) == 2
            and all(
                isinstance(child, dict) and child.get("type") == "grid"
                for child in children
            ),
            path + ".children",
            "Expected room readings and shortcuts",
        )
        return
    child_kind = (
        {"wideWeatherPhoto": "wideWeather", "wideRoomPhoto": "wideRoom"}.get(
            node["appearance"]
        )
        if isinstance(node["appearance"], str)
        else None
    )
    if child_kind:
        children = node["children"]
        require(
            len(children) == 1
            and isinstance(children[0], dict)
            and children[0].get("type") == child_kind,
            path + ".children",
            "Expected the matching wide dashboard card",
        )
        return
    require(
        node["appearance"] == "environmentReadouts",
        path + ".appearance",
        "Unknown layer appearance",
    )
    children = node["children"]
    require(
        len(children) == 2
        and all(isinstance(child, dict) for child in children)
        and children[0].get("type") == "text"
        and children[0].get("headingLevel") in (2, 3, 4)
        and children[1].get("type") == "grid"
        and children[1].get("columns") == 3
        and isinstance(children[1].get("children"), list)
        and len(children[1]["children"]) == 3
        and all(
            isinstance(child, dict)
            and child.get("type") == "value"
            and "readout" in child
            for child in children[1]["children"]
        ),
        path + ".children",
        "Expected a heading and three numeric readouts",
    )


def grid(key, columns, children):
    return {
        "id": key,
        "type": "grid",
        "columns": columns,
        "gap": "small",
        "children": children,
    }


def assemble(root, brief, bindings, actions, diagnostics, related=None):
    assigned = assignments(brief)
    wants_weather, wants_switches = requested(brief, assigned)
    if not (wants_weather or wants_switches):
        return
    nodes = list(iter_nodes(root))
    if related:
        nodes.extend(iter_nodes(related))
    dutch = "dutch" in brief or "welkom" in brief or "荷蘭" in brief

    def pick(role, labels, kind):
        selection = []
        for node in nodes:
            if node["type"] != kind or "bindingId" not in node:
                continue
            binding = bindings[node["bindingId"]]
            if binding["source"] != "entity":
                continue
            if (kind == "value" and binding_type(binding) != "number") or (
                kind == "switch"
                and actions[node["actionId"]]["operation"]
                not in ("set_switch_power", "set_power", "set_fan_power")
            ):
                continue
            if role in assigned:
                matched = binding["entityId"] == assigned[role]
            else:
                matched = node["label"].casefold() in labels
            if matched:
                selection.append(node)
        if len(selection) == 1:
            return selection[0]
        return None

    def complete(items, label):
        selected = [node for _, node in items if node is not None]
        if len(selected) == len(items) == len({node["id"] for node in selected}):
            return True
        missing = ", ".join(role for role, node in items if node is None)
        diagnostics.append(
            f"{label}: approve a distinct compatible entity for {missing or 'each slot'}."
        )
        return False

    groups, consumed = [], set()
    if wants_weather:
        selections = [
            (role, pick(role, (en.casefold(), nl.casefold()), "value"))
            for role, _, en, nl, _ in READOUTS
        ]
        if complete(selections, "Weather readouts"):
            values = []
            for (_, icon, english, dutch_label, precision), (_, node) in zip(
                READOUTS, selections, strict=True
            ):
                consumed.add(node["id"])
                display = {
                    "icon": icon,
                    "digits": precision,
                    "compactUnit": icon != "thermometer",
                }
                if dutch:
                    display["locale"] = "nl-NL"
                values.append(
                    {
                        **node,
                        "label": dutch_label if dutch else english,
                        "readout": display,
                    }
                )
            groups.append(
                {
                    "id": "weather_readouts",
                    "type": "layer",
                    "appearance": "environmentReadouts",
                    "anchor": "top",
                    "children": [
                        {
                            "id": "weather_readouts_heading",
                            "type": "text",
                            "headingLevel": 3,
                            "text": "Welkom" if dutch else "Welcome",
                        },
                        grid("weather_readouts_grid", 3, values),
                    ],
                }
            )

    if wants_switches:
        selections = [
            (role, pick(role, (role, en.casefold(), nl.casefold()), "switch"))
            for role, en, nl in SWITCHES
        ]
        if complete(selections, "Status tiles"):
            buttons = []
            for (icon, english, dutch_label), (_, node) in zip(
                SWITCHES, selections, strict=True
            ):
                consumed.add(node["id"])
                style = {"icon": icon}
                if dutch:
                    style.update(onText="Aan", offText="Uit")
                    style.update(
                        {
                            "cake": {"onText": "Feest"},
                            "shield": {
                                "onText": "Uitgeschakeld",
                                "offText": "Ingeschakeld",
                            },
                            "ev": {"onText": "EV Charging", "offText": "EV Connected"},
                        }.get(icon, {})
                    )
                if icon in CAPTIONS:
                    caption = pick(
                        icon + "_minutes", (CAPTIONS[icon].casefold(),), "value"
                    )
                    if caption:
                        consumed.add(caption["id"])
                        style["captionBindingId"] = caption["bindingId"]
                        if dutch:
                            style["captionUnit"] = "Minuten"
                    elif icon + "_minutes" in assigned:
                        diagnostics.append(f"Approve a numeric caption for {icon}.")
                buttons.append(
                    {
                        **node,
                        "label": dutch_label if dutch else english,
                        "switchTile": style,
                    }
                )
            groups.append(grid("status_tiles", 3, buttons))

    if not groups:
        return

    def prune(node):
        if "children" in node:
            node["children"] = [
                child for child in node["children"] if child["id"] not in consumed
            ]
            for child in node["children"]:
                prune(child)

    # Keep the two compact groups together beside the existing energy and light cards.
    prune(root)
    if related:
        prune(related)
    tiles = root["children"]
    by_id = {node["id"]: node for node in tiles}
    if {"energy_environment", "energy_power", "energy_lights"} <= by_id.keys():
        environment, power, lights = (
            by_id[key]
            for key in ("energy_environment", "energy_power", "energy_lights")
        )
        for node in (power, lights):
            node.pop("responsive", None)
        right = grid("energy_details", 1, [power, *environment["children"][1:], lights])
        right["responsive"] = {"desktop": {"placement": {"columns": 2}}}
        left = grid("energy_status", 1, groups)
        left["placement"] = {"align": "start"}
        tiles[:] = [tiles[0], left, right]
    else:
        tiles[1:1] = groups
