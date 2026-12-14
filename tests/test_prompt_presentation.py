"""Verify prompt-led presentation and required localized cards across generation."""

import unittest
from copy import deepcopy

from custom_components.urdash.contract import Problem, iter_nodes, validate
from custom_components.urdash.generation import compose
from custom_components.urdash.live_generation import generate

CATALOG = {
    "sensor.water": {
        "fields": ["value"],
        "operations": [],
        "label": "Water usage",
        "unit": "L",
    },
    "sensor.energy": {
        "fields": ["value"],
        "operations": [],
        "label": "Today energy",
        "unit": "kWh",
    },
    "weather.home": {
        "fields": ["condition", "temperature"],
        "operations": [],
        "label": "Weather",
        "forecastPeriods": ["daily", "hourly"],
        "units": {"temperature": "°C"},
    },
}
BRIEF = "深色藍紫漸層玻璃擬態，大時鐘、今日用電長條圖與天氣預報。"


def nodes(doc):
    return {
        node["id"]: node for view in doc["views"] for node in iter_nodes(view["root"])
    }


class PromptPresentationTest(unittest.IsolatedAsyncioTestCase):
    def test_theme_clock_chart_forecast_and_authorized_sources(self):
        doc, _ = compose({"title": "家", "brief": BRIEF}, CATALOG)
        theme = doc["theme"]
        self.assertEqual((theme["locale"], theme["colorScheme"]), ("zh-Hant", "dark"))
        style = theme["presentation"]
        self.assertEqual(
            (style["cardStyle"], style["canvas"]["type"]), ("glass", "linear")
        )
        self.assertLess(style["opacity"], 1)
        self.assertGreater(style["blur"], 0)
        by_id = nodes(doc)
        composition = doc["views"][0]["composition"]
        self.assertEqual(composition["heroId"], "prompt_clock")
        self.assertEqual(composition["featureId"], "prompt_history")
        self.assertLessEqual(len(composition["statusIds"]), 3)
        for invalid_selection in (
            ["prompt_clock"],
            ["missing"],
            [composition["statusIds"][0]] * 2,
        ):
            invalid = deepcopy(doc)
            invalid["views"][0]["composition"]["statusIds"] = invalid_selection
            with self.assertRaises(Problem):
                validate(invalid, CATALOG)
        clock = by_id["prompt_clock"]
        self.assertTrue(clock["largeClock"])
        self.assertEqual(doc["views"][0]["root"]["children"][0]["id"], "prompt_clock")
        self.assertEqual(by_id["prompt_history"]["shape"], "bars")
        self.assertEqual(
            doc["bindings"]["prompt_chart_series"]["entityId"], "sensor.energy"
        )
        self.assertEqual(doc["bindings"]["prompt_chart_series"]["window"], "localDay")
        self.assertEqual(
            doc["bindings"]["prompt_forecast_series"]["entityId"], "weather.home"
        )
        self.assertEqual(by_id["prompt_forecast"]["type"], "seriesDay")
        self.assertTrue(
            any(node.get("stateFormat") == "condition" for node in by_id.values())
        )
        invalid = deepcopy(doc)
        invalid["theme"]["presentation"]["textColor"] = "#120E26"
        with self.assertRaisesRegex(Problem, "readable"):
            validate(invalid, CATALOG)

    def test_pastel_surfaces_and_approved_chart_selection(self):
        doc, _ = compose({"title": "家", "brief": "淺色粉彩，用水量趨勢圖"}, CATALOG)
        style = doc["theme"]["presentation"]
        self.assertEqual(style["cardStyle"], "pastel")
        self.assertGreater(len(set(style["cardPalette"])), 2)
        self.assertEqual(
            doc["bindings"]["prompt_chart_series"]["entityId"], "sensor.water"
        )
        self.assertEqual(nodes(doc)["prompt_history"]["shape"], "line")
        unavailable, warnings = compose(
            {"title": "家", "brief": "粉彩大時鐘與天氣預報"},
            {
                "sensor.water": CATALOG["sensor.water"],
            },
        )
        self.assertNotIn("prompt_forecast", nodes(unavailable))
        self.assertTrue(any("核准" in line for line in warnings))

    async def test_live_generator_keeps_required_slots_despite_omissions(self):
        class Provider:
            provenance = "openai:test"

            async def propose(self, name, _instructions, context, schema):
                if name == "urdash_plan":
                    assert context["appearance"]["cardStyle"] == "glass"
                    history = next(
                        slot
                        for slot in context["slots"]
                        if slot["id"] == "prompt_history"
                    )
                    assert (history["shape"], history["window"]) == ("bars", "localDay")
                    reading = next(
                        slot["id"]
                        for slot in context["slots"]
                        if slot.get("field") == "condition" and slot["kind"] == "value"
                    )
                    return {
                        "views": [
                            {
                                "id": "home",
                                "title": "Overview",
                                "priority": 1,
                                "readings": [reading],
                                "controls": [],
                            }
                        ],
                        "unresolved": [],
                    }
                self.assert_plan(context)
                result = {key: [] for key in schema["properties"]}
                group = context["plan"]["views"][0]
                result["theme"] = {
                    "accentColor": "#A63270",
                    "density": "comfortable",
                    "secondaryColor": None,
                }
                result["views"] = [
                    {
                        "id": "home",
                        "columns": {"phone": 1, "tablet": 2, "desktop": 3},
                        "gap": "medium",
                        "order": list(reversed(group["readings"])),
                    }
                ]
                result["compositions"] = [
                    {
                        "viewId": "home",
                        "heroId": "prompt_forecast",
                        "featureId": "prompt_forecast",
                        "statusIds": [group["readings"][1], "missing"],
                    }
                ]
                result["localizedLabels"] = [
                    {"target": group["readings"][1], "label": "目前天氣"},
                    {"target": "prompt_history", "label": "無法提供長條圖"},
                ]
                return result

            @staticmethod
            def assert_plan(context):
                assert context["appearance"]["cardStyle"] == "glass"
                roles = context["compositionCandidates"]["home"]
                assert "prompt_clock" in roles["heroId"]
                assert "prompt_forecast" in roles["featureId"]
                assert {"prompt_clock", "prompt_history", "prompt_forecast"} <= set(
                    context["plan"]["views"][0]["readings"]
                )

        doc, _, _, provenance = await generate(
            Provider(), {"title": "家", "brief": BRIEF}, CATALOG, {}
        )
        self.assertEqual(provenance, "openai:test")
        self.assertEqual(doc["views"][0]["root"]["children"][0]["id"], "prompt_clock")
        cards = nodes(doc)
        composition = doc["views"][0]["composition"]
        self.assertEqual(composition["heroId"], "prompt_clock")
        self.assertEqual(composition["featureId"], "prompt_history")
        self.assertEqual(len(composition["statusIds"]), 1)
        self.assertEqual(cards["prompt_history"]["shape"], "bars")
        self.assertEqual(cards["prompt_history"]["label"], "今日用電長條圖")
        self.assertTrue(any(card.get("label") == "目前天氣" for card in cards.values()))
        for key in ("prompt_clock", "prompt_history", "prompt_forecast"):
            self.assertEqual(
                cards[key]["responsive"]["desktop"]["placement"]["columns"], 3
            )
