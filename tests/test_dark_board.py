"""Check the 007 layout, approved sources and its previous local day."""

import unittest
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from test_live_generation import ProviderStub

from custom_components.urdash.contract import Problem, iter_nodes, validate
from custom_components.urdash.generation import compose
from custom_components.urdash.history import intervals
from custom_components.urdash.live_generation import generate

CATALOG = {
    "sensor.price": {"label": "Price", "fields": ["value"], "operations": []},
    "input_boolean.guest": {
        "label": "Guest",
        "fields": ["active"],
        "operations": ["set_switch_power"],
    },
    "input_boolean.movie": {
        "label": "Movie",
        "fields": ["active"],
        "operations": ["set_switch_power"],
    },
}
PROJECT = {
    "title": "Home",
    "brief": 'Dark home overview. name="Jayday" price=sensor.price '
    "guest=input_boolean.guest movie=input_boolean.movie home_mode=input_boolean.denied "
    "price_previous_day=true",
}


class DarkBoardTest(unittest.IsolatedAsyncioTestCase):
    def test_approved_inputs_and_bounded_presentation(self):
        doc, _ = compose(PROJECT, CATALOG)
        nodes = {n["id"]: n for n in iter_nodes(doc["views"][0]["root"])}
        self.assertEqual(
            doc["bindings"]["dark_hourly_price"]["window"], "previousLocalDay"
        )
        self.assertNotIn("actionId", nodes["dark_home_mode"])
        nodes["dark_guest"]["bindingId"] = nodes["dark_movie"]["bindingId"]
        with self.assertRaisesRegex(Problem, "same switch target"):
            validate(doc, CATALOG)
        nodes["dark_guest"]["bindingId"] = nodes["dark_guest"]["rows"][0][0][
            "bindingId"
        ]
        nodes["dark_energy"]["rows"][0][0]["digits"] = 12
        with self.assertRaisesRegex(Problem, "Invalid live field presentation"):
            validate(doc, CATALOG)

    def test_previous_local_day_keeps_spring_and_fall_day_lengths(self):
        zone = ZoneInfo("America/New_York")
        for now, hours in (
            (datetime(2026, 3, 9, 14, tzinfo=UTC), 23),
            (datetime(2026, 11, 2, 14, tzinfo=UTC), 25),
        ):
            start, end = intervals({"window": "previousLocalDay"}, now, zone)
            self.assertEqual((end - start), timedelta(hours=hours))
            self.assertEqual(start.astimezone(zone).hour, 0)
            self.assertEqual(end.astimezone(zone).hour, 0)

    async def test_live_planner_preserves_composition_and_approved_card_rows(self):
        provider = ProviderStub(
            {
                "views": [
                    {
                        "id": "main",
                        "title": "Main",
                        "priority": 1,
                        "readings": [],
                        "controls": ["darkHomeOverview"],
                    }
                ],
                "unresolved": [],
            },
            {
                "theme": {"accentColor": "#d2aa52", "density": "comfortable"},
                "views": [
                    {
                        "id": "main",
                        "columns": {"phone": 1, "tablet": 2, "desktop": 3},
                        "gap": "medium",
                        "order": ["darkHomeOverview"],
                    }
                ],
            },
        )
        expected, _ = compose(PROJECT, CATALOG)
        actual, _, _, _ = await generate(provider, PROJECT, CATALOG, {})
        self.assertTrue(actual["theme"]["darkHomeOverview"])
        for field in ("views", "bindings", "actions"):
            self.assertEqual(actual[field], expected[field])
