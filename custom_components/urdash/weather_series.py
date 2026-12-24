"""Read authorized weather series through HA, with legacy attribute fallback."""

from collections.abc import Mapping
from datetime import UTC, timedelta
from zoneinfo import ZoneInfo

from homeassistant.exceptions import HomeAssistantError
from homeassistant.util.dt import utcnow

from .devices import number
from .vector_contract import CONDITIONS
from .weather_data import PERIODS, attribute_forecasts, quantity, timestamp

MAX_PERIODS = {"hourly": 48, "daily": 14}


def forecast_points(records, period, zone, *, units=None, attrs=None):
    if not isinstance(records, (list, tuple)):
        return []
    attrs = attrs or {}
    forecasts = {
        stamp: row for row in records if (stamp := timestamp(row, zone)) is not None
    }
    if not forecasts:
        return []
    start, last = min(forecasts), max(forecasts)
    daily = period == "daily"
    by_day = {}
    if daily:
        start = start.astimezone(zone)
        last = last.astimezone(zone).date()
        delta = timedelta(days=1)
        # Providers can keep a fixed UTC publication hour across a local DST change.
        for at, row in sorted(forecasts.items()):
            by_day.setdefault(at.astimezone(zone).date(), row)
    else:
        # A three-hour feed is not an hourly feed with two missing samples.
        steps = [(at - start).total_seconds() for at in forecasts]
        delta = timedelta(
            hours=3
            if len(steps) > 1 and all(step % 10800 == 0 for step in steps)
            else 1
        )
    result = []
    for i in range(MAX_PERIODS[period]):
        local_slot = start + i * delta
        stamp = local_slot.astimezone(UTC)
        key = local_slot.date() if daily else stamp
        if key > last:
            break
        row = (by_day if daily else forecasts).get(key, {})
        condition = row.get("condition")
        phase = row.get("is_daytime")
        value = quantity(
            units, attrs, "temperature", number(row.get("temperature")), row
        )[0]
        result.append(
            {
                "time": stamp.isoformat(),
                "end": (start + (i + 1) * delta).astimezone(UTC).isoformat(),
                "value": value,
                "high": value,
                "low": quantity(
                    units, attrs, "temperature", number(row.get("templow")), row
                )[0],
                "condition": condition if condition in CONDITIONS else None,
                "phase": ("day" if phase else "night") if type(phase) is bool else None,
                "precipitationProbability": number(
                    row.get("precipitation_probability")
                ),
                "precipitation": quantity(
                    units, attrs, "precipitation", number(row.get("precipitation")), row
                )[0],
                "windSpeed": quantity(
                    units, attrs, "wind_speed", number(row.get("wind_speed")), row
                )[0],
            }
        )
    return result


async def read_forecast(hass, binding, context):
    eid, period = binding["entityId"], binding["period"]
    state = hass.states.get(eid)
    if state is None or state.state == "unavailable":
        return {"status": "unavailable", "reason": "Forecast unavailable"}
    attrs = state.attributes
    units = hass.config.units
    zone = ZoneInfo(hass.config.time_zone)
    points = []
    if (attrs.get("supported_features") or 0) & PERIODS[period]:
        try:
            response = await hass.services.async_call(
                "weather",
                "get_forecasts",
                {"entity_id": eid, "type": period},
                blocking=True,
                return_response=True,
                context=context,
            )
            entry = response.get(eid) if isinstance(response, Mapping) else None
            if isinstance(entry, Mapping):
                points = forecast_points(
                    entry.get("forecast"), period, zone, units=units, attrs=attrs
                )
        except (HomeAssistantError, TimeoutError, ValueError, TypeError, KeyError):
            # Only fall back to the approved entity and requested period.
            pass
    if not points:
        points = forecast_points(
            attribute_forecasts(attrs).get(period),
            period,
            zone,
            units=units,
            attrs=attrs,
        )
    return {
        "status": "ready" if points else "unavailable",
        "period": period,
        "points": points,
        "timeZone": hass.config.time_zone,
        "observedAt": utcnow().isoformat(),
        "unit": str(units.temperature_unit),
        "windUnit": str(units.wind_speed_unit),
        "precipitationUnit": str(units.accumulated_precipitation_unit),
        "reason": "" if points else "Forecast has no periods",
    }
