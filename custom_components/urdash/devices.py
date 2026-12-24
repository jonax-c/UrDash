"""Allowlisted readings and current Home Assistant operation constraints."""

from datetime import datetime
from hashlib import sha256
from math import floor, isclose, isfinite
from zoneinfo import ZoneInfo

from homeassistant.auth.permissions.const import POLICY_CONTROL, POLICY_READ
from homeassistant.components.climate.const import ClimateEntityFeature as Climate
from homeassistant.components.cover import CoverEntityFeature as Cover
from homeassistant.components.fan import FanEntityFeature as Fan
from homeassistant.components.light import brightness_supported
from homeassistant.components.media_player.const import (
    MediaPlayerEntityFeature as Media,
)
from homeassistant.components.vacuum import VacuumEntityFeature as Vacuum
from homeassistant.helpers import area_registry, device_registry, entity_registry
from homeassistant.util.dt import parse_datetime

from .contract import CONTRACT, Problem
from .measurement import TARIFF_ATTRIBUTES
from .weather_data import forecast_periods, quantity

PERCENT = {"min": 0, "max": 100, "step": 1}
WINDOW_COVERINGS = {"awning", "blind", "curtain", "shade", "shutter"}
NUMERIC_ATTRIBUTES = {
    "speed": ("percentage", "%"),
    "cover_position": ("current_position", "%"),
    "current_temperature": ("current_temperature", None),
    "target_temperature": ("temperature", None),
    "media_duration": ("media_duration", "s"),
    "media_position": ("media_position", "s"),
    "battery": ("battery_level", "%"),
    "humidity": ("humidity", "%"),
}
TEXT_ATTRIBUTES = {"media_title": "media_title", "media_artist": "media_artist"}


def numeric_attribute(domain, field):
    if domain == "weather" and field == "current_temperature":
        return "temperature", None
    return NUMERIC_ATTRIBUTES.get(field, (TEXT_ATTRIBUTES.get(field, field), None))


BUTTONS = {
    "cover": (
        ("open_cover", Cover.OPEN, "open_cover"),
        ("close_cover", Cover.CLOSE, "close_cover"),
        ("stop_cover", Cover.STOP, "stop_cover"),
    ),
    "media_player": (
        ("play_media", Media.PLAY, "media_play"),
        ("pause_media", Media.PAUSE, "media_pause"),
        ("next_track", Media.NEXT_TRACK, "media_next_track"),
        ("previous_track", Media.PREVIOUS_TRACK, "media_previous_track"),
    ),
    "vacuum": (
        ("start_vacuum", Vacuum.START, "start"),
        ("pause_vacuum", Vacuum.PAUSE, "pause"),
        ("dock_vacuum", Vacuum.RETURN_HOME, "return_to_base"),
    ),
}
BUTTON_SERVICES = {
    operation: (domain, service)
    for domain, operations in BUTTONS.items()
    for operation, _, service in operations
} | {"activate_scene": ("scene", "turn_on")}
VALUE_SERVICES = {
    "set_brightness": ("light", "turn_on", "brightness_pct"),
    "set_oscillation": ("fan", "oscillate", "oscillating"),
    "set_speed": ("fan", "set_percentage", "percentage"),
    "set_cover_position": ("cover", "set_cover_position", "position"),
    "set_temperature": ("climate", "set_temperature", "temperature"),
    "set_hvac_mode": ("climate", "set_hvac_mode", "hvac_mode"),
    "seek_media": ("media_player", "media_seek", "seek_position"),
    "set_volume": ("media_player", "volume_set", "volume_level"),
}


def permitted(user, entity, policy):
    return user.is_active and user.permissions.check_entity(entity, policy)


def number(raw):
    try:
        if isinstance(raw, bool):
            return None
        value = float(raw)
        return value if isfinite(value) else None
    except (TypeError, ValueError, OverflowError):
        return None


def control_definitions(state):
    attrs = state.attributes
    flags = attrs.get("supported_features") or 0
    domain = state.domain
    defs = {}
    if domain == "light":
        defs["set_power"] = {}
        if brightness_supported(attrs.get("supported_color_modes") or set()):
            defs["set_brightness"] = PERCENT
    elif domain in ("switch", "input_boolean"):
        defs["set_switch_power"] = {}
    elif domain == "fan":
        if flags & Fan.TURN_ON and flags & Fan.TURN_OFF:
            defs["set_fan_power"] = {}
        if flags & Fan.SET_SPEED:
            reported_step = number(attrs.get("percentage_step"))
            step = reported_step if reported_step and 0 < reported_step <= 100 else 1
            defs["set_speed"] = {**PERCENT, "step": step, "partialEndpoint": True}
        if flags & Fan.OSCILLATE:
            defs["set_oscillation"] = {}
    elif domain == "climate":
        low, high = number(attrs.get("min_temp")), number(attrs.get("max_temp"))
        step = number(attrs.get("target_temp_step"))
        if (
            flags & Climate.TARGET_TEMPERATURE
            and low is not None
            and high is not None
            and low < high
        ):
            defs["set_temperature"] = {
                "min": low,
                "max": high,
                "step": step if step and step > 0 else 1,
            }
        modes = attrs.get("hvac_modes") or []
        if isinstance(modes, (list, tuple)):
            choices = [
                value
                for value in modes
                if value
                in ("off", "heat", "cool", "heat_cool", "auto", "dry", "fan_only")
            ]
            if choices:
                defs["set_hvac_mode"] = {"options": choices}
    elif domain == "cover":
        if attrs.get("device_class") not in WINDOW_COVERINGS:
            return defs
        if flags & Cover.SET_POSITION:
            defs["set_cover_position"] = PERCENT
    elif domain == "media_player":
        if flags & Media.VOLUME_SET:
            defs["set_volume"] = PERCENT
        duration, position = (
            number(attrs.get("media_duration")),
            number(attrs.get("media_position")),
        )
        if (
            flags & Media.SEEK
            and state.state in ("playing", "paused")
            and duration is not None
            and duration >= 1
            and position is not None
            and position >= 0
        ):
            defs["seek_media"] = {"min": 0, "max": floor(duration), "step": 1}
    elif domain == "scene":
        defs["activate_scene"] = {}

    for operation, flag, _ in BUTTONS.get(domain, ()):
        if flags & flag:
            defs[operation] = {}
    return defs


def fields_for(state, controls):
    domain = state.domain
    attrs = state.attributes
    if domain == "sensor":
        return (
            ["value"]
            if number(state.state) is not None or attrs.get("unit_of_measurement")
            else []
        )
    if domain == "light":
        return ["power", "brightness"] if "set_brightness" in controls else ["power"]
    if domain in ("binary_sensor", "switch", "input_boolean"):
        return ["active"]
    fields = {
        "fan": ["power"],
        "cover": ["state"],
        "climate": ["hvac_mode"],
        "media_player": ["state"],
        "vacuum": ["state"],
        "weather": ["condition", "current_temperature", "humidity"],
        "camera": ["camera_state"],
        "calendar": ["calendar_event"],
        "scene": [],
    }.get(domain)
    if fields is None:
        return []
    parameters = [CONTRACT["operations"][name][0] for name in controls]
    optional = {
        "fan": ("speed", "oscillation"),
        "cover": ("cover_position",),
        "climate": ("current_temperature", "target_temperature"),
        "media_player": (
            "volume",
            "media_title",
            "media_artist",
            "media_duration",
            "media_position",
        ),
        "vacuum": ("battery",),
    }
    for field in optional.get(domain, ()):
        attr, _unit = numeric_attribute(domain, field)
        # A live station may omit both timing fields; expose an indeterminate
        # progress slot without inferring any transport capability.
        if (
            field in parameters
            or attr in attrs
            or (field == "media_position" and state.state in ("playing", "paused"))
        ):
            fields.append(field)
    return fields


def catalog(hass, user, scope=None):
    entities = entity_registry.async_get(hass)
    devices = device_registry.async_get(hass)
    areas = area_registry.async_get(hass)
    states = (
        hass.states.async_all()
        if scope is None
        else (hass.states.get(e) for e in scope)
    )
    result = {}
    for state in states:
        if state is None or not permitted(user, state.entity_id, POLICY_READ):
            continue
        attrs = state.attributes
        controls = control_definitions(state)
        fields = fields_for(state, controls)
        if not permitted(user, state.entity_id, POLICY_CONTROL):
            controls = {}
        if not (fields or controls):
            continue
        entry = entities.async_get(state.entity_id)
        dev = devices.async_get(entry.device_id) if entry and entry.device_id else None
        area_id = (entry.area_id if entry else None) or (dev.area_id if dev else None)
        area = areas.async_get_area(area_id) if area_id else None
        result[state.entity_id] = {
            "label": str(attrs.get("friendly_name", state.entity_id)),
            **(
                {"unit": attrs["unit_of_measurement"]}
                if isinstance(attrs.get("unit_of_measurement"), str)
                else {}
            ),
            **(
                {"deviceClass": attrs["device_class"]}
                if isinstance(attrs.get("device_class"), str)
                else {}
            ),
            **(
                {"stateClass": attrs["state_class"]}
                if isinstance(attrs.get("state_class"), str)
                else {}
            ),
            **(
                {
                    "tariffAttributes": [
                        name
                        for name in TARIFF_ATTRIBUTES
                        if isinstance(attrs.get(name), (list, tuple))
                    ]
                }
                if state.domain == "sensor"
                and any(
                    isinstance(attrs.get(name), (list, tuple))
                    for name in TARIFF_ATTRIBUTES
                )
                else {}
            ),
            "fields": fields,
            "operations": list(controls),
            "controls": {
                name: {
                    **details,
                    "risk": "confirm" if name == "start_vacuum" else "normal",
                }
                for name, details in controls.items()
            },
            **(
                {"forecastPeriods": forecast_periods(attrs)}
                if state.domain == "weather"
                else {}
            ),
            **(
                {"openingSensor": True}
                if state.domain == "binary_sensor"
                and attrs.get("device_class") in ("door", "window", "opening")
                else {}
            ),
            "area": area.name if area else "",
            "device": (dev.name_by_user or dev.name or "") if dev else "",
        }
    return result


def playback(state):
    attrs = state.attributes
    duration = number(attrs.get("media_duration"))
    updated = attrs.get("media_position_updated_at")
    if isinstance(updated, str):
        try:
            updated = parse_datetime(updated)
        except (ValueError, OverflowError):
            updated = None
    stamp = (
        updated.timestamp() * 1000
        if isinstance(updated, datetime) and updated.tzinfo
        else None
    )
    # Detect a source replacement without forwarding a private media URL.
    track = tuple(
        attrs.get(key)
        for key in ("media_content_id", "media_title", "media_artist", "media_duration")
    )
    return {
        "duration": duration if duration and duration > 0 else None,
        "observed": stamp,
        "rate": int(state.state == "playing"),
        "track": sha256(repr(track).encode()).hexdigest(),
    }


def reading(hass, entity, field):
    state = hass.states.get(entity)
    if state is None or state.state == "unavailable":
        return {"status": "unavailable"}
    if state.state == "unknown" and (state.domain != "weather" or field == "condition"):
        return {"status": "unavailable"}
    attrs = state.attributes
    unit = ""
    if state.domain == "weather" and field == "current_temperature":
        value, unit = quantity(
            getattr(getattr(hass, "config", None), "units", None),
            attrs,
            "temperature",
            number(attrs.get("temperature")),
        )
    elif field in ("power", "active"):
        if state.state not in ("on", "off"):
            return {"status": "unavailable"}
        value = state.state == "on"
    elif field == "oscillation":
        value = attrs.get("oscillating")
        if type(value) is not bool:
            return {"status": "unavailable"}
    elif field in ("brightness", "volume"):
        attr, maximum = (
            ("brightness", 255) if field == "brightness" else ("volume_level", 1)
        )
        raw = number(attrs.get(attr))
        if state.state == "off" and field == "brightness":
            value = 0
        elif raw is None or not 0 <= raw <= maximum:
            return {"status": "unavailable"}
        else:
            value = round(raw * 100 / maximum)
        unit = "%"
    elif field in NUMERIC_ATTRIBUTES:
        attr, unit = numeric_attribute(state.domain, field)
        value = number(attrs.get(attr))
        if value is not None and (
            (field == "media_duration" and value <= 0)
            or (field == "media_position" and value < 0)
        ):
            value = None
        if field == "speed" and value is None and state.state == "off":
            value = 0
        if unit is None:
            unit = attrs.get("temperature_unit") or str(
                hass.config.units.temperature_unit
            )
    elif field in TEXT_ATTRIBUTES:
        value = attrs.get(TEXT_ATTRIBUTES[field])
        if not isinstance(value, str):
            value = None
    elif field == "calendar_event":
        title = attrs.get("message")
        date = attrs.get("start_time")
        result = {
            "status": "ready",
            "value": title[:160]
            if isinstance(title, str) and title
            else "No upcoming event",
            "unit": "",
        }
        if isinstance(date, str):
            parsed = parse_datetime(date)
            if parsed:
                if parsed.tzinfo is None:
                    parsed = parsed.replace(tzinfo=ZoneInfo(hass.config.time_zone))
                result["startsAt"] = parsed.isoformat()
                result["allDay"] = attrs.get("all_day") is True
        return result
    elif field in ("condition", "hvac_mode", "state", "camera_state"):
        value = state.state
    else:
        value = number(state.state)
        unit = attrs.get("unit_of_measurement", "")
    if value is None:
        return {"status": "unavailable"}
    result = {"status": "ready", "value": value, "unit": unit}
    if field == "media_position":
        result["playback"] = playback(state)
    if field == "condition" and "wind_speed" in attrs:
        result["windSpeed"], result["windUnit"] = quantity(
            hass.config.units, attrs, "wind_speed", number(attrs["wind_speed"])
        )
    if field == "condition" and type(attrs.get("is_daytime")) is bool:
        result["phase"] = "day" if attrs["is_daytime"] else "night"
    return result


def action_ready(hass, entity, operation):
    # A scene has no last activation timestamp before its first invocation.
    if operation == "activate_scene":
        state = hass.states.get(entity)
        return state is not None and state.state != "unavailable"
    return (
        reading(hass, entity, CONTRACT["operations"][operation][0] or "state")["status"]
        == "ready"
    )


def service_call(action, value, limits=None):
    entity = action["entityId"]
    domain = entity.split(".")[0]
    operation = action["operation"]
    data = {"entity_id": entity}
    if operation in ("set_power", "set_fan_power"):
        target = "light" if operation == "set_power" else "fan"
        if domain == target and type(value) is bool:
            return ("turn_on" if value else "turn_off"), data
    elif operation == "set_switch_power":
        if domain in ("switch", "input_boolean") and type(value) is bool:
            return ("turn_on" if value else "turn_off"), data
    elif operation in BUTTON_SERVICES:
        target, name = BUTTON_SERVICES[operation]
        if domain == target and value is None:
            return name, data
    elif operation in VALUE_SERVICES:
        target, name, parameter = VALUE_SERVICES[operation]
        kind = CONTRACT["operations"][operation][1]
        limits = (
            limits
            if limits is not None
            else (PERCENT if operation == "set_brightness" else {})
        )
        if domain == target:
            if kind == "boolean" and type(value) is bool:
                return name, {**data, parameter: value}
            if (
                kind == "enum"
                and isinstance(value, str)
                and value in limits.get("options", ())
            ):
                return name, {**data, parameter: value}
            if (
                kind == "number"
                and type(value) in (int, float)
                and number(value) is not None
                and "min" in limits
            ):
                low, high, step = limits["min"], limits["max"], limits["step"]
                steps = (value - low) / step
                if low <= value <= high and (
                    isclose(steps, round(steps), abs_tol=1e-6)
                    or (operation == "set_speed" and value == high)
                ):
                    if operation == "seek_media" and value != round(value):
                        raise Problem("invalid_input", "Expected whole seconds.")
                    if operation == "set_volume":
                        value /= 100
                    elif operation in (
                        "set_brightness",
                        "set_speed",
                        "set_cover_position",
                    ):
                        if value != round(value) and operation != "set_speed":
                            raise Problem(
                                "invalid_input",
                                "This operation expects a whole-number percentage.",
                            )
                        value = (
                            floor(value + 0.5)
                            if operation == "set_speed"
                            else round(value)
                        )
                    if operation == "set_brightness" and value == 0:
                        return "turn_off", data
                    return name, {**data, parameter: value}
    raise Problem(
        "invalid_input", "Input does not match this operation or its current limits."
    )
