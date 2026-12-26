"""Select allowlisted decorative SVG names for generated dashboard nodes."""

import re

from .contract import CONTRACT, iter_nodes

ICONS = CONTRACT["bundledIcons"]
DISPLAY_ICONS = frozenset(ICONS) | {"media_playing", "media_paused"}
ICON_NODE_TYPES = frozenset(
    (
        "text",
        "clock",
        "value",
        "meter",
        "switch",
        "slider",
        "select",
        "chart",
        "details",
        "seriesDay",
        "periodUsage",
        "button",
    )
)
ICON_REQUEST = re.compile(r"\bicons?\b|圖示|圖標|图示|图标|アイコン", re.IGNORECASE)
CLASS_ICONS = {
    "aqi": "airQuality",
    "atmospheric_pressure": "barometer",
    "awning": "blinds",
    "battery": "battery",
    "battery_charging": "batteryCharging",
    "blind": "blinds",
    "carbon_dioxide": "co2",
    "carbon_monoxide": "carbonMonoxideAlarm",
    "current": "lightningMeter",
    "curtain": "curtain",
    "door": "door",
    "energy": "energyMeter",
    "gas": "gasMeter",
    "garage": "garage",
    "garage_door": "garage",
    "humidity": "humidity",
    "illuminance": "sun",
    "lock": "lock",
    "monetary": "energyPrice",
    "motion": "motionSensor",
    "moisture": "waterLeak",
    "occupancy": "presenceSensor",
    "opening": "doorOpen",
    "outlet": "outlet",
    "pm1": "particulates",
    "pm10": "particulates",
    "pm25": "particulates",
    "power": "bolt",
    "precipitation": "rainGauge",
    "precipitation_intensity": "rainGauge",
    "presence": "presenceSensor",
    "pressure": "barometer",
    "problem": "warning",
    "shade": "blinds",
    "shutter": "blinds",
    "signal_strength": "signal",
    "smoke": "smokeAlarm",
    "temperature": "thermometer",
    "voltage": "lightningMeter",
    "water": "water",
    "window": "window",
    "wind_direction": "windDirection",
    "wind_speed": "wind",
}
DOMAIN_ICONS = {
    "binary_sensor": "sensor",
    "calendar": "calendar",
    "camera": "securityCamera",
    "climate": "thermostat",
    "cover": "blinds",
    "fan": "fanBlades",
    "input_boolean": "switchToggle",
    "light": "bulb",
    "media_player": "music",
    "scene": "scene",
    "sensor": "sensor",
    "switch": "switchToggle",
    "vacuum": "robot",
    "weather": "sunCloud",
}
FIELD_ICONS = {
    "battery": "battery",
    "brightness": "brightness",
    "current_temperature": "thermometer",
    "humidity": "humidity",
    "hvac_mode": "airConditioner",
    "target_temperature": "thermostat",
    "volume": "speaker",
}
ACTION_ICONS = {
    "dock_vacuum": "vacuumDock",
    "next_track": "next",
    "pause_media": "pause",
    "pause_vacuum": "pause",
    "play_media": "play",
    "previous_track": "previous",
    "start_vacuum": "robot",
    "stop_cover": "stop",
}
# Match identifiers as well as display labels. Keep longer names ahead of their prefixes.
LABEL_ICONS = (
    ("air purifier", "airPurifier"),
    ("carbon monoxide", "carbonMonoxideAlarm"),
    ("coffee maker", "coffeeMaker"),
    ("color temperature", "colorTemperature"),
    ("dishwasher", "dishwasher"),
    ("dryer", "dryer"),
    ("ev charger", "evCharger"),
    ("garage door", "garage"),
    ("guest mode", "visitor"),
    ("heat pump", "airConditioner"),
    ("heart rate", "heartRate"),
    ("microwave", "microwave"),
    ("nas", "nas"),
    ("pm 2 5", "particulates"),
    ("recycling", "recycle"),
    ("refrigerator", "fridge"),
    ("router", "router"),
    ("soil moisture", "soilMoisture"),
    ("solar panel", "solarPanel"),
    ("uv index", "uvIndex"),
    ("vacation mode", "vacation"),
    ("water heater", "waterHeater"),
    ("water leak", "waterLeak"),
)


def suggested_icon(node, bindings, actions, catalog):
    if node["type"] == "clock":
        return "calendar" if node["display"] == "date" else "clock"

    binding = bindings.get(node.get("bindingId"), {})
    action = actions.get(node.get("actionId"), {})
    entity = binding.get("entityId") or action.get("entityId")
    if entity is None:
        return None
    capability = catalog[entity]
    domain = entity.split(".", 1)[0]
    label = (
        " "
        + re.sub(r"[\W_]+", " ", (entity + " " + capability["label"]).casefold())
        + " "
    )

    return (
        FIELD_ICONS.get(binding.get("field"))
        or ACTION_ICONS.get(action.get("operation"))
        or next((icon for phrase, icon in LABEL_ICONS if f" {phrase} " in label), None)
        or CLASS_ICONS.get(capability.get("deviceClass"))
        or DOMAIN_ICONS.get(domain)
    )


def add_bundled_icons(document, catalog):
    for view in document["views"]:
        for node in iter_nodes(view["root"]):
            if node["type"] in ICON_NODE_TYPES:
                icon = suggested_icon(
                    node, document["bindings"], document["actions"], catalog
                )
                if icon:
                    node["bundledIcon"] = icon
