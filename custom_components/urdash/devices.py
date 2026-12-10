"""Allowlisted light operations and temperature readings for M1."""

from math import isfinite

from homeassistant.auth.permissions.const import POLICY_CONTROL, POLICY_READ
from homeassistant.components.light import brightness_supported
from homeassistant.helpers import area_registry, device_registry, entity_registry

from .contract import Problem


def permitted(user, entity, policy):
    return user.is_active and user.permissions.check_entity(entity, policy)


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
        if state.domain == "sensor" and attrs.get("device_class") == "temperature":
            fields = ["value"]
            ops = []
        elif state.domain == "light":
            fields = ["power"]
            ops = ["set_power"]
            if brightness_supported(attrs.get("supported_color_modes") or set()):
                fields.append("brightness")
                ops.append("set_brightness")
        else:
            continue
        entry = entities.async_get(state.entity_id)
        dev = devices.async_get(entry.device_id) if entry and entry.device_id else None
        area_id = (entry.area_id if entry else None) or (dev.area_id if dev else None)
        area = areas.async_get_area(area_id) if area_id else None
        result[state.entity_id] = {
            "label": str(attrs.get("friendly_name", state.entity_id)),
            "fields": fields,
            "operations": ops
            if permitted(user, state.entity_id, POLICY_CONTROL)
            else [],
            "area": area.name if area else "",
            "device": (dev.name_by_user or dev.name or "") if dev else "",
        }
    return result


def reading(hass, entity, field):
    state = hass.states.get(entity)
    if state is None or state.state in ("unknown", "unavailable"):
        return {"status": "unavailable"}
    unit = ""
    if field == "power":
        if state.state not in ("on", "off"):
            return {"status": "unavailable"}
        value = state.state == "on"
    elif field == "brightness":
        raw = state.attributes.get("brightness")
        if state.state == "off":
            value = 0
        elif type(raw) not in (float, int) or not 0 <= raw <= 255:
            return {"status": "unavailable"}
        else:
            value = round(raw * 100 / 255)
        unit = "%"
    else:
        try:
            value = float(state.state)
        except (ValueError, TypeError):
            return {"status": "unavailable"}
        if not isfinite(value):
            return {"status": "unavailable"}
        unit = state.attributes.get("unit_of_measurement", "")
    return {"status": "ready", "value": value, "unit": unit}


def service_call(action, value):
    data = {"entity_id": action["entityId"]}
    if action["operation"] == "set_power" and type(value) is bool:
        return ("turn_on" if value else "turn_off"), data
    if (
        action["operation"] == "set_brightness"
        and type(value) is int
        and 0 <= value <= 100
    ):
        return "turn_on", {**data, "brightness_pct": value}
    raise Problem(
        "invalid_input", "Expected a Boolean power or integer brightness from 0 to 100."
    )
