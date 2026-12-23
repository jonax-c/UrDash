"""Verify that generated weather designs keep their authorized live readings."""

import unittest
from copy import deepcopy
from types import SimpleNamespace

from homeassistant.core import State

from custom_components.urdash.contract import Problem, validate
from custom_components.urdash.devices import fields_for, reading
from custom_components.urdash.generation import compose
from custom_components.urdash.live_generation import generate

WEATHER = {
    "label": "Weather sensor",
    "fields": ["condition", "current_temperature", "humidity"],
    "operations": [],
    "forecastPeriods": ["daily"],
}
CATALOG = {"weather.home": WEATHER}


class WeatherCardTests(unittest.IsolatedAsyncioTestCase):
    def test_distinct_looks_and_motion_defaults(self):
        examples = (
            (
                "深色玻璃雨夜天氣卡，緩慢雨絲，減少動態時靜態替代",
                "nocturne",
                "rain",
                "cinematic",
            ),
            ("粉彩手繪天氣卡，日暈緩慢呼吸", "storybook", "sunHalo", "collage"),
            ("黑白靜態天氣卡", "editorial", "none", "ledger"),
            ("黃昏漸層天氣卡，靜態", "afterglow", "none", "panorama"),
            ("高山天氣卡，飄落雪花", "alpine", "snow", "fieldnotes"),
        )
        for prompt, look, effect, layout in examples:
            with self.subTest(look=look):
                doc, warnings = compose({"title": "天氣", "brief": prompt}, CATALOG)
                self.assertEqual(warnings, [])
                view = doc["views"][0]
                self.assertEqual(
                    (view["weather"]["look"], view["weather"]["effect"]), (look, effect)
                )
                self.assertEqual(view["weather"]["layout"], layout)
                self.assertEqual(len(view["root"]["children"]), 4)
                self.assertEqual(doc["actions"], {})
        doc, warnings = compose(
            {"title": "天氣", "brief": examples[0][0]},
            {
                "weather.home": {
                    **WEATHER,
                    "fields": ["condition", "current_temperature"],
                }
            },
        )
        self.assertNotIn("weather", doc["views"][0])
        self.assertTrue(any("請核准" in text for text in warnings))

    def test_ha_current_temperature_uses_weather_attributes_and_units(self):
        state = State(
            "weather.home",
            "snowy",
            {"temperature": -3.5, "temperature_unit": "°C", "humidity": 82},
        )
        hass = SimpleNamespace(states=SimpleNamespace(get=lambda _key: state))
        self.assertEqual(
            fields_for(state, {}), ["condition", "current_temperature", "humidity"]
        )
        self.assertEqual(
            reading(hass, "weather.home", "current_temperature"),
            {"status": "ready", "value": -3.5, "unit": "°C"},
        )
        unavailable = State("weather.home", "unavailable")
        hass.states.get = lambda _key: unavailable
        self.assertEqual(
            reading(hass, "weather.home", "current_temperature"),
            {"status": "unavailable"},
        )

    def test_reject_mixed_devices_unknown_look_and_bad_forecast(self):
        doc, _ = compose({"title": "天氣", "brief": "高山雪花天氣卡"}, CATALOG)
        for field, value in (
            ("look", "random-svg"),
            ("layout", "raw-grid"),
            ("effect", "raw-css"),
            ("forecastId", "missing"),
        ):
            unsafe = deepcopy(doc)
            unsafe["views"][0]["weather"][field] = value
            with self.assertRaises(Problem):
                validate(unsafe, CATALOG)
        unsafe = deepcopy(doc)
        link = next(
            binding
            for binding in unsafe["bindings"].values()
            if binding["field"] == "humidity"
        )
        link["entityId"] = "weather.other"
        with self.assertRaisesRegex(Problem, "one approved weather entity"):
            validate(unsafe, {**CATALOG, "weather.other": WEATHER})

    async def test_live_plan_keeps_weather_roles_together(self):
        class Provider:
            provenance = "openai:test"

            async def propose(self, name, _instructions, context, schema):
                roles = context["weatherCard"]
                if name == "urdash_plan":
                    return {
                        "views": [
                            {
                                "id": "main",
                                "title": "雪林",
                                "priority": 1,
                                "readings": [roles["temperatureId"]],
                                "controls": [],
                            }
                        ],
                        "unresolved": [],
                    }
                assert context["weatherLooks"]
                assert len(context["plan"]["views"][0]["readings"]) == 4
                response = {field: [] for field in schema["properties"]}
                response.update(
                    theme={
                        "accentColor": "#3F6759",
                        "secondaryColor": None,
                        "density": "comfortable",
                    },
                    views=[
                        {
                            "id": "main",
                            "columns": {"phone": 1, "tablet": 2, "desktop": 3},
                            "gap": "medium",
                            "order": context["plan"]["views"][0]["readings"],
                        }
                    ],
                    weatherDesign=(
                        {"look": "alpine", "layout": "fieldnotes"}
                        if "repair" in context
                        else {"look": "editorial", "layout": "ledger"}
                    ),
                )
                return response

        doc, _, plan, source = await generate(
            Provider(),
            {"title": "天氣", "brief": "高山天氣卡，緩慢下落的雪花"},
            CATALOG,
            {},
        )
        self.assertEqual(source, "openai:test")
        audit = plan["designAudit"]
        self.assertEqual(audit["response"], {"look": "alpine", "layout": "fieldnotes"})
        self.assertEqual(audit["request"]["expected"]["effect"], "snow")
        self.assertIn("repairInputSHA256", audit["stages"]["urdash_layout"])
        self.assertEqual(doc["views"][0]["weather"]["look"], "alpine")
        self.assertEqual(doc["views"][0]["weather"]["effect"], "snow")
        self.assertEqual(doc["views"][0]["weather"]["layout"], "fieldnotes")
        custom, _ = compose(
            {"title": "天氣", "brief": "高山天氣卡，飄落雪花，選表格排版"}, CATALOG
        )
        appearance = custom["views"][0]["weather"]
        self.assertEqual(
            (appearance["look"], appearance["effect"], appearance["layout"]),
            ("alpine", "snow", "ledger"),
        )
        # Stored documents before the layout field remain valid.
        del custom["views"][0]["weather"]["layout"]
        validate(custom, CATALOG)
        self.assertEqual(len(doc["bindings"]), 4)
