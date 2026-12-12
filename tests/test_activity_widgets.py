"""Exercise 002's generation, exact weekly boundaries, and scoped inputs."""

import unittest
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from test_live_generation import ProviderStub

from custom_components.urdash.contract import Problem, iter_nodes, validate
from custom_components.urdash.generation import compose
from custom_components.urdash.history import intervals
from custom_components.urdash.live_generation import generate

CATALOG = {
    f"sensor.{key}": {"fields": ["value"], "operations": [], "label": key}
    for key in ("activity", "focus", "battery", "water", "water_goal")
}
CATALOG["input_boolean.water"] = {
    "fields": ["active"],
    "operations": ["set_switch_power"],
    "label": "Water",
}
PROJECT = {
    "title": "Daily",
    "brief": "Minimal activity widgets. activity=sensor.activity focus=sensor.focus "
    "battery=sensor.battery water=sensor.water water_goal=sensor.water_goal water_toggle=input_boolean.water",
}


def lookup(doc, node_id):
    return next(
        node
        for view in doc["views"]
        for node in iter_nodes(view["root"])
        if node["id"] == node_id
    )


class WidgetBoardTest(unittest.IsolatedAsyncioTestCase):
    def test_previous_calendar_week_spans_local_monday_and_dst(self):
        start, stop = intervals(
            {"window": "previousCalendarWeek"},
            datetime(2026, 3, 30, 12, tzinfo=UTC),
            ZoneInfo("Europe/Amsterdam"),
        )
        self.assertEqual(start.isoformat(), "2026-03-22T23:00:00+00:00")
        self.assertEqual(stop.isoformat(), "2026-03-29T22:00:00+00:00")
        self.assertEqual((stop - start).total_seconds() / 3600, 167)

    async def test_live_generation_keeps_ratio_inputs_and_capability(self):
        provider = ProviderStub(
            {
                "views": [
                    {
                        "id": "main",
                        "title": "Overview",
                        "priority": 1,
                        "readings": ["widgetBoard"],
                        "controls": [],
                    }
                ],
                "unresolved": [],
            },
            {
                "theme": {"accentColor": "#506C66", "density": "comfortable"},
                "views": [
                    {
                        "id": "main",
                        "columns": {"phone": 1, "tablet": 2, "desktop": 3},
                        "gap": "medium",
                        "order": ["widgetBoard"],
                    },
                ],
            },
        )
        expected, _ = compose(PROJECT, CATALOG)
        actual, warnings, _, _ = await generate(provider, PROJECT, CATALOG, {})
        self.assertEqual(actual["views"][0]["root"], expected["views"][0]["root"])
        self.assertEqual(actual["bindings"], expected["bindings"])
        self.assertEqual(actual["actions"], expected["actions"])
        self.assertTrue(any("online" in warning for warning in warnings))
        self.assertEqual(lookup(actual, "widget_system_heading")["aside"], "—")
        water = lookup(actual, "widget_water")
        self.assertEqual(water["type"], "switch")
        self.assertEqual(
            actual["bindings"][water["switchTile"]["captionBindingId"]]["operation"],
            "percentage",
        )

    def test_invalid_battery_thresholds_are_rejected(self):
        doc, _ = compose(PROJECT, CATALOG)
        battery = lookup(doc, "widget_battery")
        battery["segmentStyle"]["thresholds"][0] = 0.5
        with self.assertRaisesRegex(Problem, "thresholds"):
            validate(doc, CATALOG)
