"""Compose a dark overview from named, approved Home Assistant roles."""

import re

from .contract import iter_nodes, record, require
from .derived import binding_type
from .reference_tiles import grid

APPEARANCES = (
    "darkHomeOverview",
    "darkHome",
    "darkHero",
    "darkWelcome",
    "darkBadges",
    "darkGroup",
    "darkFavorites",
    "darkStatus",
    "darkRooms",
    "darkDetail",
)
ICONS = (
    "home",
    "sofa",
    "faucet",
    "bed",
    "bolt",
    "grid",
    "shield",
    "sunCloud",
    "bulb",
    "profile",
    "movieClapper",
    "moon",
    "heater",
    "personWalk",
    "music",
    "guestBed",
    "shower",
    "sparkles",
    "coatRack",
)
TONES = ("neutral", "amber", "red", "blue", "violet")


def validate_dark(node, path, bindings, actions):
    if "darkHours" in node:
        require(
            node["darkHours"] is True and node["shape"] == "bars",
            path + ".darkHours",
            "Expected a compact hourly bar chart",
        )
    if node["type"] != "darkCard":
        return
    from .utilities_board import ICONS as UTILITY_ICONS

    utility = node.get("utilityCard")
    if "utilityCard" in node:
        at = path + ".utilityCard"
        record(utility, at, ("style",), ("eyebrow",))
        require(
            utility["style"]
            in ("reading", "badge", "stat", "battery", "resident", "equipment")
            and node.get("display", "card") == "card",
            at,
            "Unknown utilities card presentation",
        )
    require(
        node.get("display", "card") in ("card", "badge", "greeting")
        and node.get("icon") in (None, *ICONS, *(UTILITY_ICONS if utility else ()))
        and node.get("tone", "neutral")
        in (*TONES, *(("green", "rose") if utility else ())),
        path,
        "Unknown dark card presentation",
    )

    def short(value, length=96):
        return (
            isinstance(value, str) and value.isprintable() and 0 < len(value) <= length
        )

    require(short(node["label"]), path + ".label", "Expected a short card label")
    if utility and "eyebrow" in utility:
        require(
            short(utility["eyebrow"]),
            path + ".utilityCard.eyebrow",
            "Expected a short secondary label",
        )
    rows = node["rows"]
    require(
        isinstance(rows, list) and len(rows) <= 3,
        path + ".rows",
        "Expected up to three lines",
    )
    for index, row in enumerate(rows):
        at = f"{path}.rows[{index}]"
        require(
            isinstance(row, list) and 1 <= len(row) <= 5,
            at,
            "Expected one through five fields",
        )
        for part in row:
            record(
                part,
                at,
                (),
                (
                    "text",
                    "bindingId",
                    "digits",
                    "compact",
                    "unit",
                    "prefix",
                    "suffix",
                    "on",
                    "off",
                    "locale",
                ),
            )
            if "text" in part:
                require(
                    len(part) == 1 and short(part["text"]),
                    at,
                    "Expected short literal text",
                )
                continue
            key = part.get("bindingId")
            reading = bindings.get(key) if isinstance(key, str) else None
            require(
                reading and reading["source"] in ("entity", "derived"),
                at,
                "Expected an approved live field",
            )
            kind = binding_type(reading)
            require(
                (
                    "digits" not in part
                    or kind == "number"
                    and type(part["digits"]) is int
                    and 0 <= part["digits"] <= 2
                )
                and (
                    "compact" not in part
                    or kind == "number"
                    and type(part["compact"]) is bool
                )
                and all(
                    short(part[field])
                    for field in ("prefix", "suffix", "on", "off")
                    if field in part
                )
                and (
                    "locale" not in part
                    or utility
                    and kind == "number"
                    and part["locale"] == "de-DE"
                )
                and (
                    "unit" not in part
                    or short(part["unit"])
                    or utility
                    and part["unit"] == ""
                )
                and (kind == "boolean" or not ({"on", "off"} & part.keys()))
                and (kind == "number" or "unit" not in part),
                at,
                "Invalid live field presentation",
            )
    if "headingId" in node:
        key = node["headingId"]
        heading = bindings.get(key) if isinstance(key, str) else None
        require(
            heading
            and heading["source"] == "entity"
            and heading["field"] == "media_title",
            path + ".headingId",
            "Expected an approved media title",
        )
    if "actionId" not in node:
        require(
            "bindingId" not in node, path + ".bindingId", "Expected a switch action"
        )
        return
    target = node["actionId"]
    action = actions.get(target) if isinstance(target, str) else None
    require(
        action
        and node.get("display", "card") == "card"
        and action["input"] in ("boolean", "none"),
        path + ".actionId",
        "Expected an approved switch or no-input action",
    )
    key = node.get("bindingId")
    reading = bindings.get(key) if isinstance(key, str) else None
    if action["input"] == "none":
        require(
            "bindingId" not in node, path + ".bindingId", "Unexpected switch reading"
        )
    else:
        from .contract import CONTRACT

        require(
            reading
            and reading["source"] == "entity"
            and reading["entityId"] == action["entityId"]
            and reading["field"] == CONTRACT["operations"][action["operation"]][0],
            path + ".bindingId",
            "Expected the same switch target",
        )


def dark_board(doc, brief, diagnostics):
    if "dark home overview" not in brief.casefold():
        return False
    roles = dict(
        re.findall(r"\b([a-z][a-z0-9_]*)=([a-z_]+\.[a-z0-9_]+)\b", brief.casefold())
    )
    labels = {
        role.casefold(): text.strip()
        for role, text in re.findall(
            r'\b(name|price_title)="([^"\r\n]{1,72})"', brief, re.IGNORECASE
        )
    }
    bindings, actions = doc["bindings"], doc["actions"]
    fields = {
        (b["entityId"], b["field"]): key
        for key, b in bindings.items()
        if b["source"] == "entity"
    }
    operations = {(a["entityId"], a["operation"]): key for key, a in actions.items()}

    def block(key, appearance, children, columns=1):
        return {**grid(key, columns, children), "appearance": appearance}

    def text(key, label, level=None):
        return {
            "id": key,
            "type": "text",
            "text": label,
            **({"headingLevel": level} if level else {}),
        }

    def field(role, name="value"):
        return fields.get((roles.get(role), name))

    def part(ref, **style):
        return {"bindingId": ref, **style} if ref else {"text": "—"}

    def literal(label):
        return {"text": label}

    def control(role, operation=None):
        if operation:
            key = operations.get((roles.get(role), operation))
            return {"actionId": key} if key else {}
        for field_name, op in (("active", "set_switch_power"), ("power", "set_power")):
            reading, action = (
                field(role, field_name),
                operations.get((roles.get(role), op)),
            )
            if reading and action:
                return {"bindingId": reading, "actionId": action}
        return {}

    def card(key, label, icon=None, tone="neutral", *rows, display="card", target=None):
        return {
            "id": key,
            "type": "darkCard",
            "label": label,
            "display": display,
            "tone": tone,
            "rows": [list(row) for row in rows if row],
            **({"icon": icon} if icon else {}),
            **(target or {}),
        }

    def derived_count(key, refs):
        selected = list(dict.fromkeys(ref for ref in refs if ref))
        if selected:
            bindings[key] = {
                "source": "derived",
                "operation": "countMatching",
                "inputs": selected,
                "match": True,
                "unit": "",
            }
            return key
        return None

    home = field("home", "active")
    contact = field("contact", "active")
    light_count = derived_count(
        "dark_lights_on",
        [
            field(f"lights{i}", "power") or field(f"lights{i}", "active")
            for i in range(1, 8)
        ],
    )
    open_count = derived_count(
        "dark_open", [contact, field("second_contact", "active")]
    )
    weather = (
        part(field("weather", "condition")),
        literal(", "),
        part(field("outside"), digits=0, unit="°", compact=True),
        part(field("high"), digits=0, unit="°", compact=True, prefix=" · H "),
        part(field("low"), digits=0, unit="°", compact=True, prefix=" L "),
    )
    welcome = block(
        "dark_welcome",
        "darkWelcome",
        [
            card(
                "dark_greeting",
                labels.get("name") or "Home",
                None,
                "neutral",
                weather,
                display="greeting",
            ),
            block(
                "dark_badges",
                "darkBadges",
                [
                    card(
                        "dark_home_badge",
                        "Home",
                        "home",
                        "amber",
                        (part(home, on="Home", off="Away"),),
                        display="badge",
                    ),
                    card(
                        "dark_light_badge",
                        "Lights",
                        "bulb",
                        "amber",
                        (part(light_count, suffix=" on"),),
                        display="badge",
                    ),
                    card(
                        "dark_open_badge",
                        "Open contacts",
                        "shield",
                        "red",
                        (part(open_count, suffix=" open"),),
                        display="badge",
                    ),
                ],
                3,
            ),
        ],
    )
    price = field("price")
    previous = "price_previous_day=true" in brief.casefold()
    title = labels.get("price_title") or (
        "Yesterday's Electricity" if previous else "Today's Electricity"
    )
    if price and bindings[price]["entityId"].startswith("sensor."):
        bindings["dark_hourly_price"] = {
            "source": "history",
            "entityId": bindings[price]["entityId"],
            "field": "value",
            "window": "previousLocalDay" if previous else "localDay",
            "hours": 24,
            "bucketMinutes": 60,
            "mode": "statistics",
            "aggregation": "mean",
        }
        threshold = re.search(
            r"\bprice_peak=(\d{1,4}(?:\.\d{1,2})?)\b", brief.casefold()
        )
        peak = max(0.71, float(threshold[1])) if threshold else 2.2
        electricity = {
            "id": "dark_electricity",
            "type": "chart",
            "shape": "bars",
            "label": title,
            "bindingId": "dark_hourly_price",
            "darkHours": True,
            "thresholds": [
                {"atLeast": -1e6, "color": "#52865a", "label": "Off-peak"},
                {"atLeast": 0.7, "color": "#cba151", "label": "Regular"},
                {"atLeast": peak, "color": "#c66d4e", "label": "Peak"},
            ],
        }
    else:
        electricity = card("dark_electricity", title, "bolt", "amber", (literal("—"),))
        diagnostics.append("Select a numeric price sensor for hourly electricity bars.")

    def mode(key, title, icon, tone, on="On", off="Off"):
        return card(
            "dark_" + key,
            title,
            icon,
            tone,
            (part(field(key, "active") or field(key, "power"), on=on, off=off),),
            target=control(key),
        )

    favorites = [
        card(
            "dark_all_lights",
            "All Lights",
            "bulb",
            "amber",
            (literal("Living Room · Hallway"),),
            target=control("all_lights", "activate_scene"),
        ),
        card(
            "dark_home_status",
            "Home",
            "home",
            "amber",
            (part(home, on="You are home", off="Away"),),
        ),
        mode("home_mode", "Home Mode", "home", "amber", "Active"),
        mode("guest", "Guest Mode", "profile", "neutral"),
        mode("movie", "Movie Mode", "movieClapper", "neutral"),
        card(
            "dark_good_night",
            "Good Night",
            "moon",
            "neutral",
            (literal("Start bedtime"),),
            target=control("good_night", "activate_scene"),
        ),
        mode("night", "Night Mode", "moon", "neutral", "Night lights", "Normal lights"),
    ]
    status = [
        card(
            "dark_heating",
            "Heating",
            "heater",
            "neutral",
            (
                part(
                    field("heating", "active") or field("heating", "power"),
                    on="Heating",
                    off="Paused · Season off",
                ),
            ),
        ),
        card(
            "dark_energy",
            "Energy",
            "grid",
            "amber",
            (part(price, digits=2),),
            (
                part(
                    field("price_mode", "active"),
                    on="High pricing",
                    off="Normal pricing",
                ),
            ),
        ),
        card(
            "dark_security",
            "Security",
            "shield",
            "red",
            (part(contact, on="Kitchen window open", off="Kitchen window closed"),),
        ),
        card(
            "dark_presence",
            "Presence",
            "personWalk",
            "blue",
            (part(field("presence", "active"), on="Living Room", off="Away"),),
        ),
        card(
            "dark_player",
            "Media",
            "music",
            "violet",
            (part(field("player", "media_artist"), suffix=" · Bathroom"),),
            target={"headingId": track}
            if (track := field("player", "media_title"))
            else None,
        ),
    ]
    rooms = []
    for role, label, icon, tone in (
        ("living", "Living Room", "sofa", "amber"),
        ("kitchen", "Kitchen", "faucet", "red"),
        ("bedroom", "Bedroom", "bed", "neutral"),
        ("hallway", "Hallway", "coatRack", "amber"),
        ("bath", "Bath / Laundry", "shower", "neutral"),
        ("guest_room", "Guest Room", "guestBed", "neutral"),
    ):
        climate = (
            part(field(role + "_temp"), digits=1, compact=True),
            part(field(role + "_humidity"), digits=1, compact=True, prefix=" · "),
        )
        if role == "kitchen":
            rows = ((part(contact, on="Window open", off="Window closed"),), climate)
        else:
            sensor = field(role + "_lights")
            note = field(role + "_note", "active")
            notes = (
                (part(sensor, suffix=" lights on"),)
                if sensor
                else (
                    part(
                        note,
                        on="On",
                        off="Lights off" if role == "bedroom" else "TV off",
                    ),
                )
                if note
                else (
                    part(
                        field("washer", "active"),
                        on="Washer running",
                        off="Washer idle",
                    ),
                    part(field("player", "state"), prefix=" · Speaker "),
                )
                if role == "bath"
                else ()
            )
            rows = (climate, notes)
        rooms.append(card("dark_" + role, label, icon, tone, *rows))

    def group(key, title, cards, columns):
        return block(
            key,
            "darkGroup",
            [
                text(key + "_title", title, 3),
                block(key + "_cards", key, cards, columns),
            ],
        )

    overview = block(
        "dark_home_body",
        "darkHome",
        [
            block("dark_hero", "darkHero", [welcome, electricity], 2),
            group("darkFavorites", "Favorites", favorites, 3),
            group("darkStatus", "Status", status, 5),
            group("darkRooms", "Rooms", rooms, 6),
        ],
    )

    def tab_from_card(node):
        return {
            "id": node["id"].removeprefix("dark_"),
            "label": node["label"],
            "icon": node["icon"],
            "root": block(
                node["id"] + "_panel",
                "darkDetail",
                [{**node, "id": node["id"] + "_detail"}],
            ),
        }

    root = {
        "id": "darkHomeOverview",
        "type": "tabs",
        "appearance": "darkOverviewTabs",
        "label": "Home overview",
        "panels": [
            {"id": "home", "label": "Home", "root": overview},
            *(tab_from_card(node) for node in rooms + status[1:3]),
            tab_from_card(card("dark_weather", "Weather", "sunCloud", "blue", weather)),
        ],
    }
    members = list(iter_nodes(root))
    used = {node["bindingId"] for node in members if "bindingId" in node}
    used.update(
        part["bindingId"]
        for node in members
        for row in node.get("rows", ())
        for part in row
        if "bindingId" in part
    )
    for key in tuple(used):
        used.update(bindings[key].get("inputs", ()))
    used.update(node["headingId"] for node in members if "headingId" in node)
    targets = {node.get("actionId") for node in members}
    doc.update(
        views=[{"id": "overview", "title": "Home", "root": root}],
        defaultViewId="overview",
        bindings={key: value for key, value in bindings.items() if key in used},
        actions={key: value for key, value in actions.items() if key in targets},
    )
    doc["theme"].update(
        darkHomeOverview=True, colorScheme="dark", accentColor="#d2aa52"
    )
    doc.pop("assets", None)
    return True
