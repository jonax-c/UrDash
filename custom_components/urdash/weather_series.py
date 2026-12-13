"""Read weather forecasts through the installed entity's read-only adapter."""

from datetime import UTC, timedelta
from zoneinfo import ZoneInfo

from homeassistant.components.weather import async_get_forecasts_service
from homeassistant.components.weather.const import DATA_COMPONENT, WeatherEntityFeature
from homeassistant.core import ServiceCall
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util.dt import parse_datetime, utcnow

from .devices import number
from .vector_contract import CONDITIONS

PERIODS = {
    "hourly": WeatherEntityFeature.FORECAST_HOURLY,
    "daily": WeatherEntityFeature.FORECAST_DAILY,
}
MAX_PERIODS = {"hourly": 48, "daily": 14}


def forecast_points(records, period, zone):
    forecasts = {}
    for point in records:
        stamp = point.get("datetime")
        stamp = parse_datetime(stamp) if isinstance(stamp, str) else None
        if stamp is None or stamp.tzinfo is None:
            continue
        forecasts[stamp.astimezone(UTC)] = point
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
        delta = timedelta(hours=1)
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
        value = number(row.get("temperature"))
        result.append(
            {
                "time": stamp.isoformat(),
                "end": (start + (i + 1) * delta).astimezone(UTC).isoformat(),
                "value": value,
                "high": value,
                "low": number(row.get("templow")),
                "condition": condition if condition in CONDITIONS else None,
                "phase": ("day" if phase else "night") if type(phase) is bool else None,
                "precipitationProbability": number(
                    row.get("precipitation_probability")
                ),
            }
        )
    return result


async def read_forecast(hass, binding, context):
    eid, period = binding["entityId"], binding["period"]
    component = hass.data.get(DATA_COMPONENT)
    weather = component.get_entity(eid) if component else None
    state = hass.states.get(eid)
    if (
        weather is None
        or not weather.available
        or state is None
        or not ((weather.supported_features or 0) & PERIODS[period])
    ):
        return {"status": "unavailable", "reason": "Forecast unavailable"}
    try:
        response = await async_get_forecasts_service(
            weather,
            ServiceCall(
                hass,
                "weather",
                "get_forecasts",
                {"type": period},
                context=context,
                return_response=True,
            ),
        )
    except HomeAssistantError:
        return {"status": "unavailable", "reason": "Forecast unavailable"}
    points = forecast_points(
        response["forecast"], period, ZoneInfo(hass.config.time_zone)
    )
    return {
        "status": "ready" if points else "unavailable",
        "points": points,
        "timeZone": hass.config.time_zone,
        "observedAt": utcnow().isoformat(),
        "unit": state.attributes.get(
            "temperature_unit", str(hass.config.units.temperature_unit)
        ),
        "reason": "" if points else "Forecast has no periods",
    }
