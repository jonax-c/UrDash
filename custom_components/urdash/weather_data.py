"""Interpret public HA weather attributes without identifying the provider."""

from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from itertools import pairwise

from homeassistant.components.weather.const import WeatherEntityFeature as Weather
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util.dt import parse_datetime

MAX_PERIODS = {"hourly": 48, "daily": 14}
PERIODS = {"hourly": Weather.FORECAST_HOURLY, "daily": Weather.FORECAST_DAILY}


def timestamp(row, zone=UTC):
    raw = row.get("datetime") if isinstance(row, Mapping) else None
    try:
        stamp = parse_datetime(raw) if isinstance(raw, str) else raw
        if not isinstance(stamp, datetime):
            return None
        if stamp.tzinfo is None:
            stamp = stamp.replace(tzinfo=zone)
        return stamp.astimezone(UTC)
    except (ValueError, OverflowError, TypeError):
        return None


def attribute_forecasts(attrs):
    records = attrs.get("forecast")
    if isinstance(records, Mapping):
        return {
            key: records[key]
            for key in PERIODS
            if isinstance(records.get(key), (list, tuple)) and records[key]
        }
    if not isinstance(records, (list, tuple)) or not records:
        return {}
    period = attrs.get("forecast_type")
    if period not in tuple(PERIODS):
        times = sorted({t for row in records if (t := timestamp(row)) is not None})
        if not times:
            return {}
        period = (
            "hourly"
            if any(b - a < timedelta(hours=20) for a, b in pairwise(times))
            else "daily"
        )
    return {period: records}


def forecast_periods(attrs):
    legacy = attribute_forecasts(attrs)
    flags = attrs.get("supported_features") or 0
    return [name for name, flag in PERIODS.items() if flags & flag or name in legacy]


def quantity(units, attrs, kind, value, row=None):
    """Service results already use the entity display units, not API native units."""
    key = kind + "_unit"
    source = (row or {}).get(key) or attrs.get(key)
    system = "accumulated_precipitation" if kind == "precipitation" else kind
    target = getattr(units, system + "_unit", None)
    if target is None:
        return value, source or ""
    if value is not None and source and source != target:
        try:
            value = round(getattr(units, system)(value, source), 4)
        except (HomeAssistantError, TypeError, ValueError, KeyError, OverflowError):
            value = None
    return value, str(target)
