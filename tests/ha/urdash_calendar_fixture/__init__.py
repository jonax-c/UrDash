"""Local test calendar with multiple events and private optional fields."""

from datetime import timedelta

from homeassistant.components.calendar import (
    DATA_COMPONENT,
    CalendarEntity,
    CalendarEvent,
)
from homeassistant.util.dt import now


class CollectionCalendar(CalendarEntity):
    _attr_name = "UrDash Collection"
    _attr_should_poll = False

    def __init__(self, day):
        self.events = [
            CalendarEvent(day, day + timedelta(days=1), "Paper collection"),
            CalendarEvent(
                day + timedelta(days=2),
                day + timedelta(days=3),
                "GFT pickup",
                description="Private details",
            ),
        ]

    @property
    def event(self):
        return self.events[0]

    async def async_get_events(self, hass, start_date, end_date):
        return self.events


async def async_setup(hass, config):
    await hass.data[DATA_COMPONENT].async_add_entities(
        [CollectionCalendar(now().date())]
    )
    return True
