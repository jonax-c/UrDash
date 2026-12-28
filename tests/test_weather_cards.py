"""Verify that generated weather designs keep their authorized live readings."""

import unittest
from copy import deepcopy
from types import SimpleNamespace

from homeassistant.core import State

from custom_components.urdash.contract import Problem, validate
from custom_components.urdash.devices import fields_for, reading
from custom_components.urdash.generation import compose
from custom_components.urdash.live_generation import (
    apply_patch,
    generate,
    weather_design,
)

WEATHER = {
    "label": "Weather sensor",
    "fields": ["condition", "current_temperature", "humidity"],
    "operations": [],
    "forecastPeriods": ["daily"],
}
CATALOG = {"weather.home": WEATHER}


class WeatherCardTests(unittest.IsolatedAsyncioTestCase):
    def test_condition_policy_in_generation_and_refinement(self):
        for brief, look, motion in (
            ("目前天氣動畫", "nocturne", "live"),
            ("雨夜天氣卡，雨絲動畫，跟著目前天氣切換", "nocturne", "live"),
            ("雪山天氣卡，雪花動畫轉晴換成日暈", "alpine", "live"),
            ("粉彩手繪天氣卡，晴天呼吸，多雲漂移", "storybook", "live"),
            ("雷雨天氣卡，雨絲與閃電動畫，雨停後自動停止", "storm", "precipitation"),
            ("海邊天氣卡，動畫隨天氣變化", "coast", "live"),
            ("海邊天氣卡，靜態無動畫", "coast", "none"),
            ("天氣卡，風速與溫度", "editorial", "none"),
        ):
            with self.subTest(brief=brief):
                doc, _ = compose({"title": "天氣", "brief": brief}, CATALOG)
                config = doc["views"][0]["weather"]
                self.assertEqual((config["look"], config["effect"]), (look, motion))
                if motion != "none":
                    self.assertEqual(weather_design(config)["effect"], motion)
                validate(doc, CATALOG)
        patch = {"theme": None, "changes": [], "unresolved": []}
        changed = apply_patch(doc, patch, {"brief": "目前天氣狀態的動畫"}, CATALOG)
        self.assertEqual(changed["views"][0]["weather"]["effect"], "live")
        self.assertEqual(changed["bindings"], doc["bindings"])
        self.assertEqual(
            apply_patch(changed, patch, {"brief": "關閉動畫"}, CATALOG),
            {**doc, "theme": {**doc["theme"], "stateMotion": False}},
        )

    async def test_weather_motion_defaults_and_static_override(self):
        for brief, options, expected in (
            ("天氣卡", {}, "live"),
            ("天氣卡，雨停後停止動畫", {}, "precipitation"),
            ("天氣卡，雨絲動畫", {"generateAnimations": False}, "none"),
            ("靜態天氣卡", {"generateAnimations": True}, "none"),
        ):
            result, *_ = await generate(
                None, {"title": "窗外", "brief": brief}, CATALOG, options
            )
            self.assertEqual(result["views"][0]["weather"]["effect"], expected)
            self.assertEqual(result["theme"]["stateMotion"], expected != "none")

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
                assert set(context["plan"]["views"][0]["readings"]) == {
                    value for role, value in roles.items() if role.endswith("Id")
                }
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
        for periods in (["daily", "hourly"], ["hourly"], []):
            station = "weather.openweathermap"
            live, _, _, _ = await generate(
                Provider(),
                {
                    "title": "天氣",
                    "brief": "高山天氣卡，緩慢下落的雪花，每日與逐時預報",
                },
                {station: {**WEATHER, "forecastPeriods": periods}},
                {},
            )
            bindings = list(live["bindings"].values())
            self.assertEqual({b["entityId"] for b in bindings}, {station})
            self.assertEqual(
                {b["period"] for b in bindings if b["source"] == "forecast"},
                set(periods),
            )
            self.assertEqual(len(bindings), 3 + len(periods))

    def test_openweathermap_hourly_only_both_named_and_current_only(self):
        for periods, brief, keys in [
            ([], "天氣卡", set()),
            (["hourly"], "天氣卡", {"hourlyId"}),
            (["hourly", "daily"], "逐時天氣卡", {"hourlyId"}),
            (["hourly", "daily"], "每小時和每日天氣卡", {"hourlyId", "forecastId"}),
        ]:
            station = "weather.openweathermap"
            doc, warnings = compose(
                {"title": "測站", "brief": brief},
                {station: {**WEATHER, "forecastPeriods": periods}},
            )
            self.assertFalse(warnings)
            card = doc["views"][0]["weather"]
            self.assertEqual(card.keys() & {"hourlyId", "forecastId"}, keys)
            self.assertEqual(
                {b["entityId"] for b in doc["bindings"].values()}, {station}
            )
        doc, _ = compose(
            {"title": "測站", "brief": "使用 weather.openweathermap 製作天氣卡"},
            {**CATALOG, station: WEATHER},
        )
        self.assertEqual(doc["bindings"]["prompt_forecast_series"]["entityId"], station)

    async def test_service_timeout_or_invalid_response_uses_matching_attribute_only(
        self,
    ):
        from unittest.mock import AsyncMock

        from homeassistant.util.unit_system import METRIC_SYSTEM

        from custom_components.urdash.weather_data import forecast_periods
        from custom_components.urdash.weather_series import read_forecast

        entity = "weather.station"
        attrs = {
            "supported_features": 3,
            "forecast": [
                None,
                {
                    "datetime": "2026-09-08",
                    "temperature": 77,
                    "templow": 59,
                    "precipitation": 0.5,
                    "wind_speed": 10,
                    "condition": "clear-night",
                },
            ],
            "temperature_unit": "°F",
            "temperature": 68,
            "wind_speed": 10,
            "wind_speed_unit": "mph",
            "precipitation_unit": "in",
        }
        state = State(entity, "partlycloudy", attrs)
        context = object()
        service = AsyncMock(
            side_effect=[
                TimeoutError(),
                {entity: {"forecast": [None, {"datetime": "broken"}]}},
                {},
            ]
        )
        hass = SimpleNamespace(
            config=SimpleNamespace(units=METRIC_SYSTEM, time_zone="Asia/Taipei"),
            states=SimpleNamespace(get=lambda _: state),
            services=SimpleNamespace(async_call=service),
        )
        self.assertEqual(
            fields_for(state, {}), ["condition", "current_temperature", "humidity"]
        )
        self.assertEqual(reading(hass, entity, "current_temperature")["value"], 20)
        self.assertEqual(reading(hass, entity, "humidity")["status"], "unavailable")
        self.assertAlmostEqual(reading(hass, entity, "condition")["windSpeed"], 4.4704)
        for _ in range(2):
            result = await read_forecast(
                hass, {"entityId": entity, "period": "daily"}, context
            )
            first = result["points"][0]
            self.assertEqual(
                (first["high"], first["low"], first["precipitation"]), (25, 15, 12.7)
            )
            self.assertEqual(first["time"], "2026-09-07T16:00:00+00:00")
            service.assert_called_with(
                "weather",
                "get_forecasts",
                {"entity_id": entity, "type": "daily"},
                blocking=True,
                return_response=True,
                context=context,
            )
        self.assertEqual(
            (
                await read_forecast(
                    hass, {"entityId": entity, "period": "hourly"}, context
                )
            )["status"],
            "unavailable",
        )
        self.assertEqual(forecast_periods({"forecast": attrs["forecast"]}), ["daily"])

    async def test_metric_to_us_units_and_service_priority(self):
        from unittest.mock import AsyncMock

        from homeassistant.util.unit_system import US_CUSTOMARY_SYSTEM

        from custom_components.urdash.weather_series import read_forecast

        entity = "weather.garden"
        state = State(
            entity,
            "partlycloudy",
            {
                "temperature_unit": "°C",
                "temperature": 0,
                "precipitation_unit": "mm",
                "wind_speed_unit": "m/s",
                "supported_features": 1,
                "forecast": [{"datetime": "2026-12-01", "temperature": 99}],
            },
        )
        response = {
            entity: {
                "forecast": [
                    {
                        "datetime": "2026-12-01",
                        "temperature": 20,
                        "templow": 0,
                        "wind_speed": 4.4704,
                        "precipitation": 25.4,
                    }
                ]
            }
        }
        hass = SimpleNamespace(
            config=SimpleNamespace(units=US_CUSTOMARY_SYSTEM, time_zone="UTC"),
            states=SimpleNamespace(get=lambda _: state),
            services=SimpleNamespace(async_call=AsyncMock(return_value=response)),
        )
        self.assertEqual(reading(hass, entity, "current_temperature")["value"], 32)
        result = await read_forecast(
            hass, {"entityId": entity, "period": "daily"}, None
        )
        self.assertEqual(
            (result["unit"], result["windUnit"], result["precipitationUnit"]),
            ("°F", "mph", "in"),
        )
        first = result["points"][0]
        self.assertEqual(
            (first["high"], first["low"], first["windSpeed"], first["precipitation"]),
            (68, 32, 10, 1),
        )
