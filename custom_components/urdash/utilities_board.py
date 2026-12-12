"""Compose a German utilities dashboard from approved entity roles."""

import re
from copy import deepcopy

from .contract import iter_nodes
from .energy_board import extra_bindings
from .reference_tiles import grid

GRID_APPEARANCES = (
    "utilitiesBoard",
    "utilitiesStatus",
    "utilitiesResidents",
    "utilitiesMatrix",
    "utilitiesCentral",
    "utilitiesTemperatures",
    "utilitiesOil",
    "utilitiesOilTank",
    "utilitiesOilReadings",
    "utilitiesOilFigures",
    "utilitiesClimate",
    "utilitiesEnergy",
    "utilitiesBatteries",
    "utilitiesEquipment",
    "utilitiesWater",
    "utilitiesWaterGauge",
    "utilitiesSummary",
)
ICONS = (
    "statusGrid",
    "coatRack",
    "washer",
    "heater",
    "ev",
    "wrench",
    "roomGrid",
    "thermometer",
    "water",
    "humidity",
    "bolt",
    "battery",
    "flame",
    "fanBlades",
    "bulbOutline",
    "outlet",
    "power",
    "waterCheck",
    "residentShort",
    "residentLong",
    "sunCloud",
)


def utilities_board(doc, brief, catalog):
    if "heating and utilities board" not in brief.casefold():
        return False
    roles = dict(
        re.findall(r"\b([a-z][a-z0-9_]*)=([a-z_]+\.[a-z0-9_]+)\b", brief.casefold())
    )
    names = {
        role.casefold(): name.strip()
        for role, name in re.findall(
            r'\b(resident_one_name|resident_two_name)="([^"\r\n]{1,48})"',
            brief,
            re.IGNORECASE,
        )
    }
    year = re.search(r"\bmeter_year=(\d{4})\b", brief.casefold())
    bindings, actions = doc["bindings"], doc["actions"]
    fields = {
        (binding["entityId"], binding["field"]): key
        for key, binding in bindings.items()
        if binding["source"] == "entity"
    }
    operations = {
        (action["entityId"], action["operation"]): key
        for key, action in actions.items()
    }

    def block(key, appearance, children, columns=1):
        return {**grid(key, columns, children), "appearance": appearance}

    def text(key, label, heading=False):
        return {
            "id": key,
            "type": "text",
            "text": label,
            **({"headingLevel": 3} if heading else {}),
        }

    def field(role, name="value"):
        return fields.get((roles.get(role), name))

    def boolean(role):
        return field(role, "active") or field(role, "power")

    def part(ref, **style):
        return {"bindingId": ref, **style} if ref else {"text": "—"}

    def value(role, **style):
        return part(field(role), **style)

    def state(role, on="AN", off="AUS"):
        return part(boolean(role), on=on, off=off)

    def action(role, operation):
        return operations.get((roles.get(role), operation))

    def card(
        key, title, *rows, icon=None, tone=None, style="reading", eyebrow=None, **target
    ):
        return {
            "id": key,
            "type": "darkCard",
            "label": title,
            "rows": [list(row) for row in rows],
            "utilityCard": {
                "style": style,
                **({"eyebrow": eyebrow} if eyebrow else {}),
            },
            **({"icon": icon} if icon else {}),
            **({"tone": tone} if tone else {}),
            **target,
        }

    def equipment(role, title, eyebrow, icon, *, tone=None, writable=False, extra=()):
        binding = boolean(role)
        operation = action(role, "set_switch_power") or action(role, "set_power")
        target = (
            {"bindingId": binding, "actionId": operation}
            if writable and binding and operation
            else {}
        )
        rows = [*([extra] if extra else []), (state(role),)]
        return card(
            f"util_{role}",
            title,
            *rows,
            icon=icon,
            tone=tone,
            style="equipment",
            eyebrow=eyebrow,
            **target,
        )

    def meter(key, role, label, shape, fill):
        if (
            not (ref := field(role))
            or catalog[bindings[ref]["entityId"]].get("unit") != "%"
        ):
            return text(key, "—")
        return {
            "id": key,
            "type": "meter",
            "label": label,
            "bindingId": ref,
            "shape": shape,
            "min": 0,
            "max": 100,
            "fill": fill,
            "track": "#102936",
            **(
                {
                    "liquidSurface": {
                        "shape": "wave",
                        "amplitude": 1.4,
                        "wavelength": 100,
                    }
                }
                if shape == "liquidCircle"
                else {}
            ),
        }

    temperature = block(
        "util_temperatures",
        "utilitiesTemperatures",
        [
            card("util_" + role, label, (value(role, digits=1),), icon=icon, tone=tone)
            for role, label, icon, tone in (
                ("supply", "Vorlauf", "thermometer", "red"),
                ("return_temp", "Rücklauf", "thermometer", "blue"),
                ("hot_water", "Warmwasser", "water", "blue"),
            )
        ],
        3,
    )
    figures = block(
        "util_oil_figures",
        "utilitiesOilFigures",
        [
            card(
                "util_" + role,
                label,
                (value(role, digits=digits, unit=""),),
                style="stat",
            )
            for role, label, digits in (
                ("oil_tank1", "Tank 1 mm", 0),
                ("oil_tank2", "Tank 2 mm", 0),
                ("oil_tank3", "Tank 3 mm", 0),
                ("oil_price", "Heizölpreis ct/l", 1),
                ("oil_year", f"Verbrauch {year[1]} L" if year else "Verbrauch L", 0),
            )
        ],
        6,
    )
    oil = block(
        "util_oil",
        "utilitiesOil",
        [
            text("util_oil_title", "Heizöl-Tank", heading=True),
            card(
                "util_oil_badge",
                "Ölstand",
                (state("oil_normal", "NORMAL", "NIEDRIG"),),
                tone="green",
                style="badge",
            ),
            block(
                "util_oil_tank",
                "utilitiesOilTank",
                [
                    card(
                        "util_oil_tank_values",
                        "Füllstand",
                        (value("oil_percent", digits=0, compact=True),),
                        (value("oil_liters", locale="de-DE", digits=0),),
                        style="stat",
                    ),
                    meter(
                        "util_tank_fill",
                        "oil_percent",
                        "Ölfüllstand",
                        "tank",
                        "#42bf84",
                    ),
                ],
            ),
            block(
                "util_oil_readings",
                "utilitiesOilReadings",
                [
                    card(
                        "util_oil_volume",
                        "Ölvolumen",
                        (value("oil_liters", locale="de-DE", digits=0, unit="Liter"),),
                        style="stat",
                    ),
                    card(
                        "util_oil_level",
                        "Level",
                        (value("oil_level", digits=0, prefix="Level · "),),
                        (value("oil_percent", digits=0, compact=True),),
                        style="stat",
                    ),
                    meter(
                        "util_oil_bar", "oil_percent", "Ölfüllstand", "bar", "#4bc79a"
                    ),
                    figures,
                ],
            ),
        ],
        2,
    )
    central = block(
        "util_central",
        "utilitiesCentral",
        [
            text("util_central_title", "Zentralheizung", heading=True),
            card(
                "util_heat_badge",
                "Zentralheizung",
                (state("heating_active", "AKTIV", "INAKTIV"),),
                tone="blue",
                style="badge",
            ),
            temperature,
            oil,
        ],
        2,
    )
    climate = block(
        "util_climate",
        "utilitiesClimate",
        [
            card(
                "util_humidity",
                "Luftfeuchte",
                (value("humidity", digits=0),),
                icon="humidity",
                tone="amber",
            ),
            card(
                "util_room",
                "Klima",
                (state("warm", "warm", "kühl"),),
                eyebrow="Tankraum",
            ),
        ],
    )
    energy = block(
        "util_energy",
        "utilitiesEnergy",
        [
            text("util_energy_title", "Energie", heading=True),
            card(
                "util_power",
                "Momentanleistung",
                (value("power", digits=0),),
                style="stat",
            ),
            card(
                "util_heating_energy",
                "Heizung",
                (value("heating_energy", digits=2),),
                icon="bolt",
            ),
            card(
                "util_light_energy",
                "Licht",
                (value("light_energy", digits=2),),
                icon="bulbOutline",
            ),
        ],
        2,
    )
    batteries = block(
        "util_batteries",
        "utilitiesBatteries",
        [
            text("util_batteries_title", "Batterie", heading=True),
            *[
                card(
                    "util_battery_" + role,
                    label,
                    (value("battery_" + role, digits=0),),
                    icon="battery",
                    tone="green",
                    style="battery",
                )
                for role, label in (
                    ("burner", "Brenner"),
                    ("pump", "Pumpenstand"),
                    ("circuit", "Heizkreis"),
                    ("hot_water", "Warmwasser"),
                    ("water", "Wassersensor"),
                    ("thermostat", "Thermostat"),
                )
            ],
        ],
    )
    equipment_cards = block(
        "util_equipment",
        "utilitiesEquipment",
        [
            equipment(
                "burner",
                "Brenner",
                "Heizungsanlage",
                "flame",
                extra=(
                    value("ignitions", digits=0, suffix="x"),
                    {"text": " Zündungen"},
                ),
            ),
            equipment("pump", "Pumpe", "Heizkreis", "fanBlades", writable=True),
            equipment("light", "Licht", "Heizung", "bulbOutline", writable=True),
            equipment(
                "circuit",
                "Stromkreis",
                "Heizungsanlage",
                "outlet",
                tone="blue",
                writable=True,
            ),
            equipment(
                "emergency",
                "Notschalter",
                "Heizungsanlage",
                "power",
                tone="green",
                writable=True,
            ),
            equipment("water_sensor", "Status", "Wassersensor", "waterCheck"),
        ],
        3,
    )
    water = block(
        "util_water",
        "utilitiesWater",
        [
            text("util_water_title", "Wasserzähler", heading=True),
            block(
                "util_water_gauge",
                "utilitiesWaterGauge",
                [
                    meter(
                        "util_water_meter",
                        "water_percent",
                        "Wasserfüllstand",
                        "liquidCircle",
                        "#5db9e5",
                    ),
                    card(
                        "util_water_gauge_total",
                        "m³ / Jahr",
                        (value("water_year", locale="de-DE", digits=0, unit=""),),
                        style="stat",
                    ),
                ],
            ),
            card(
                "util_water_year",
                f"Jahresverbrauch {year[1]}" if year else "Jahresverbrauch",
                (value("water_year", locale="de-DE", digits=0),),
            ),
            card("util_water_day", "Tagesverbrauch", (value("water_day", digits=0),)),
            card(
                "util_water_temp",
                "Kaltwasser",
                (value("water_temp", digits=1), {"text": "  ◇ Cold"}),
                icon="thermometer",
            ),
        ],
    )
    main = block(
        "util_heating",
        "utilitiesMatrix",
        [central, climate, energy, batteries, equipment_cards, water],
        4,
    )

    def panel(key, label, icon, root):
        return {"id": key, "label": label, "icon": icon, "root": root}

    def summary(key, *cards):
        selected = deepcopy(cards)
        for item in selected:
            for node in iter_nodes(item):
                node["id"] += "_" + key
        return block("util_summary_" + key, "utilitiesSummary", list(selected), 2)

    vacuum = [
        card("util_vacuum_" + operation, label, icon=icon, actionId=key)
        for operation, label, icon in (
            ("start_vacuum", "Reinigung starten", "power"),
            ("pause_vacuum", "Reinigung pausieren", "power"),
            ("dock_vacuum", "Zur Station", "outlet"),
        )
        if (key := action("vacuum", operation))
    ]
    if field("vacuum", "state"):
        vacuum.insert(
            0,
            card(
                "util_vacuum",
                "Saugroboter",
                (part(field("vacuum", "state")),),
                icon="outlet",
            ),
        )
    tabs = {
        "id": "utilities_tabs",
        "type": "tabs",
        "appearance": "utilitiesTabs",
        "label": "Bereiche",
        "initialPanel": "heating",
        "panels": [
            panel("home", "Home", "statusGrid", summary("home", climate, energy)),
            panel(
                "hall",
                "Flur",
                "coatRack",
                summary(
                    "hall",
                    equipment(
                        "hall_light", "Licht", "Flur", "bulbOutline", writable=True
                    ),
                ),
            ),
            panel("utility", "HWR", "washer", summary("utility", water, *vacuum)),
            panel("heating", "Heizung", "heater", main),
            panel(
                "garage",
                "Garage",
                "ev",
                summary(
                    "garage",
                    equipment(
                        "garage_light", "Licht", "Garage", "bulbOutline", writable=True
                    ),
                ),
            ),
            panel(
                "workshop",
                "Werkstatt",
                "wrench",
                summary(
                    "workshop",
                    equipment(
                        "workshop_light",
                        "Licht",
                        "Werkstatt",
                        "bulbOutline",
                        writable=True,
                    ),
                ),
            ),
            panel(
                "overview",
                "Übersichten",
                "roomGrid",
                summary("overview", central, batteries),
            ),
        ],
    }
    residents = block(
        "util_residents",
        "utilitiesResidents",
        [
            card(
                "util_" + role,
                names.get(role + "_name") or label,
                (state(role, "Zuhause", "Unterwegs"),),
                icon=icon,
                tone=tone,
                style="resident",
            )
            for role, label, icon, tone in (
                ("resident_one", "Person 1", "residentShort", "blue"),
                ("resident_two", "Person 2", "residentLong", "rose"),
            )
            if boolean(role) or role + "_name" in names
        ],
        2,
    )
    status = block(
        "util_status",
        "utilitiesStatus",
        [
            card(
                "util_device_power",
                "Geräteakku",
                (value("device_battery", digits=0),),
                icon="battery",
                style="badge",
            )
        ]
        if field("device_battery")
        else [],
    )
    root = block("utilitiesBoard", "utilitiesBoard", [status, tabs, residents])
    members = list(iter_nodes(root))
    used = {node["bindingId"] for node in members if "bindingId" in node}
    used.update(ref for node in members for ref in extra_bindings(node))
    targets = {node.get("actionId") for node in members}
    doc.update(
        views=[{"id": "heating", "title": "Heizung", "root": root}],
        defaultViewId="heating",
        bindings={key: binding for key, binding in bindings.items() if key in used},
        actions={key: target for key, target in actions.items() if key in targets},
    )
    doc["theme"].update(utilitiesBoard=True, colorScheme="dark", accentColor="#78c8e7")
    for key in ("navigation", "navigationClock"):
        doc["theme"].pop(key, None)
    doc.pop("assets", None)
    return True
