"""Verify the wide preset's asset scoping and fixed composition."""

import unittest

from test_live_generation import ProviderStub

from custom_components.urdash.contract import Problem, iter_nodes, validate
from custom_components.urdash.generation import compose
from custom_components.urdash.live_generation import generate

CATALOG = {
    "weather.home": {
        "label": "Weather",
        "fields": ["condition"],
        "operations": [],
        "forecastPeriods": ["hourly", "daily"],
    },
    "input_boolean.hall": {
        "label": "Hall light",
        "fields": ["active"],
        "operations": ["set_switch_power"],
    },
    "sensor.inside": {"label": "Inside", "fields": ["value"], "operations": []},
}
PHOTO = {"id": "img_" + "a" * 64, "label": "Sky", "width": 200, "height": 100}
PROJECT = {
    "title": "Home",
    "brief": 'Wide weather and rooms. intro=true name="Alex" weather=weather.home '
    'living_temp=sensor.inside weather_photo="Sky" garden=input_boolean.some_other '
    "hallway=input_boolean.hall",
    "images": {PHOTO["id"]: PHOTO},
}


class WideWeatherTest(unittest.IsolatedAsyncioTestCase):
    def test_fallback_keeps_independent_bindings_and_unique_operable_target(self):
        doc, _ = compose(PROJECT, CATALOG)
        nodes = {node["id"]: node for node in iter_nodes(doc["views"][0]["root"])}
        self.assertEqual(
            nodes["wide_weather_photo"]["backdrop"]["assetId"], PHOTO["id"]
        )
        self.assertNotIn("backdrop", nodes["wide_room_photo_living"])
        self.assertEqual(
            {action["entityId"] for action in doc["actions"].values()},
            {"input_boolean.hall"},
        )
        weather = nodes["wide_weather_readings"]
        weather["hourlyId"] = weather["dailyId"]
        with self.assertRaisesRegex(Problem, "matching authorised"):
            validate(doc, CATALOG)

    async def test_live_planner_keeps_scoped_backdrop_and_forecasts(self):
        provider = ProviderStub(
            {
                "views": [
                    {
                        "id": "main",
                        "title": "Main",
                        "priority": 1,
                        "readings": ["wideWeatherBoard"],
                        "controls": [],
                    }
                ],
                "unresolved": [],
            },
            {
                "theme": {"accentColor": "#56C98F", "density": "comfortable"},
                "views": [
                    {
                        "id": "main",
                        "columns": {"phone": 1, "tablet": 2, "desktop": 3},
                        "gap": "medium",
                        "order": ["wideWeatherBoard"],
                    }
                ],
            },
        )
        expected, _ = compose(PROJECT, CATALOG)
        actual, _, _, _ = await generate(provider, PROJECT, CATALOG, {})
        for field in ("views", "bindings", "actions", "assets"):
            self.assertEqual(actual[field], expected[field])
