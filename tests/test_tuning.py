"""The same layout policy guards manual edits, AI patches and imports."""

import unittest
from copy import deepcopy

from test_contract import CATALOG, PROJECT
from test_live_generation import change, proposed_edit
from test_manual import update

from custom_components.urdash.contract import Problem, validate
from custom_components.urdash.generation import compose
from custom_components.urdash.live_generation import apply_patch
from custom_components.urdash.manual import apply_changes, carry, fields


class TuningTest(unittest.TestCase):
    def setUp(self):
        self.cat = deepcopy(CATALOG)
        self.cat["light.kitchen"] = dict(self.cat["light.relay"], label="Main")
        self.doc, _ = compose(
            dict(PROJECT, brief=PROJECT["brief"] + " Add icons."), self.cat
        )
        self.base = {"document": self.doc}
        self.groups = {}
        fields(self.doc, self.cat, groups_out=self.groups)
        self.key = "node.lighting.lighting_grid."
        self.order = self.key + "cardOrder"
        self.a, self.b = self.groups[self.order][0]
        self.first = "node.lighting." + self.a + "."

    def test_readings_protect_only_presentation_and_reject_spoofing(self):
        available = fields(self.doc, self.cat)
        key = next(
            k
            for k in available
            if k.startswith("node.overview.") and k.endswith(".readingScale")
        )
        offset = key.removesuffix("Scale") + "Offset"
        prefix = key.rsplit(".", 1)[0] + "."
        node = available[key][0]
        doc, locks = apply_changes(
            self.base, [update(key, 130), update(offset, {"x": -8, "y": 4})], self.cat
        )
        validate(doc, self.cat)
        self.assertEqual(doc["bindings"], self.doc["bindings"])
        self.assertNotIn("readingScale", node)
        self.assertNotIn(key, fields(doc, {}))
        changed = apply_patch(
            doc,
            proposed_edit(
                changes=[
                    change(
                        "node:" + node["id"],
                        readingScale=85,
                        readingOffset={"x": 1, "y": 1},
                    )
                ]
            ),
            {"styleOnly": True},
            self.cat,
        )
        result, retained, _ = carry(
            {"document": doc, "protected": locks}, changed, self.cat, [key]
        )
        self.assertEqual(retained, [offset])
        target = fields(result, self.cat)[key][0]
        self.assertEqual(
            (target["readingScale"], target["readingOffset"]), (85, {"x": -8, "y": 4})
        )
        for prop, value in (
            ("value", 30),
            ("unit", "%"),
            ("bindingId", "other"),
            ("readingScale", True),
            ("readingScale", 200),
            ("readingOffset", {"x": 0, "y": 9}),
            ("readingOffset", {"x": 1.1, "y": 1}),
        ):
            with self.subTest(prop=prop), self.assertRaises(Problem):
                apply_changes(self.base, [update(prefix + prop, value)], self.cat)

    def test_independent_label_styles_are_protected_and_scoped(self):
        from test_weather_cards import CATALOG as weather

        doc, _ = compose({"title": "窗外", "brief": "雨夜天氣卡，三日預報"}, weather)
        view = doc["views"][0]
        node_id = view["weather"]["forecastId"]
        prefix = f"node.{view['id']}.{node_id}."
        rain, wind = prefix + "rainLabelMode", prefix + "windLabelMode"
        self.assertNotIn(rain, fields(doc, {}))
        edited, locks = apply_changes(
            {"document": doc}, [update(rain, "icon"), update(wind, "both")], weather
        )
        validate(edited, weather)
        self.assertEqual(edited["bindings"], doc["bindings"])
        changed = apply_patch(
            edited,
            proposed_edit(
                changes=[
                    change(
                        "node:" + node_id, rainLabelMode="text", windLabelMode="text"
                    )
                ]
            ),
            {"styleOnly": True},
            weather,
        )
        result, retained, _ = carry(
            {"document": edited, "protected": locks}, changed, weather, [wind]
        )
        self.assertEqual(retained, [rain])
        node = fields(result, weather)[rain][0]
        self.assertEqual(
            (node["rainLabelMode"], node["windLabelMode"]), ("icon", "text")
        )
        restored, locks = apply_changes(
            {"document": edited, "protected": locks},
            [update(rain, None, False), update(wind, None, False)],
            weather,
        )
        self.assertEqual((restored, locks), (doc, []))
        for prop, value in (
            ("labelMode", "icon"),
            ("rainLabelMode", "hide"),
            ("windLabelMode", True),
        ):
            with self.subTest(prop=prop), self.assertRaises(Problem):
                apply_changes(
                    {"document": doc}, [update(prefix + prop, value)], weather
                )

    def test_weather_fields_and_series_keep_live_bindings(self):
        from test_weather_cards import CATALOG as weather

        doc, _ = compose({"title": "窗外", "brief": "雨夜天氣卡，三日預報"}, weather)
        view = doc["views"][0]
        roles = view["weather"]
        prefix = "node." + view["id"] + "."
        temp = prefix + roles["temperatureId"] + "."
        edits = [
            update(temp + "readingLabel", "窗外溫度"),
            update(temp + "readingIcon", "sun"),
            update(temp + "readingScale", 115),
            update(temp + "accentTone", "#5F2244"),
            update(temp + "cardPadding", 24),
            update(temp + "hideIcon", True),
            update(prefix + roles["forecastId"] + ".readingOffset", {"x": 1, "y": 2}),
            update(
                prefix + view["root"]["id"] + ".cardOrder",
                [[roles["humidityId"], roles["temperatureId"]]],
            ),
        ]
        result, locks = apply_changes({"document": doc}, edits, weather)
        validate(result, weather)
        self.assertEqual(result["bindings"], doc["bindings"])
        self.assertEqual(len(locks), len(edits))
        for prop, value in (
            ("readingLabel", "   "),
            ("readingIcon", "foreign"),
            ("readingLabel", "x" * 121),
            ("hideNote", True),
            ("temperature", 98),
        ):
            with self.assertRaises(Problem):
                apply_changes({"document": doc}, [update(temp + prop, value)], weather)

    def test_immutable_changes_and_reset(self):
        changes = [
            update(self.first + "surfaceTone", "#FEFFEA"),
            update(self.first + "accentTone", "#aB7800"),
            update(self.first + "cardPadding", 32),
            update(self.first + "hideIcon", True),
            update(self.key + "cardGap", 8),
            update(self.order, [[self.b, self.a]]),
            update("node.overview.readings.hideNote", True),
        ]
        doc, locks = apply_changes(self.base, changes, self.cat)
        validate(doc, self.cat)
        self.assertEqual(len(locks), len(changes))
        self.assertEqual(doc["actions"], self.doc["actions"])
        self.assertEqual(doc["bindings"], self.doc["bindings"])
        grid = doc["views"][1]["root"]
        self.assertEqual(grid["children"][0]["id"], self.a)
        self.assertEqual(grid["cardOrder"], [[self.b, self.a]])
        self.assertIn("bundledIcon", grid["children"][0])
        restored, locks = apply_changes(
            {"document": doc, "protected": locks},
            [update(key, None, False) for key in locks],
            self.cat,
        )
        self.assertEqual((restored, locks), (self.doc, []))

    def test_reject_unsafe_visibility_colors_ranges_and_orders(self):
        for key, value in [
            (self.first + "hideNote", True),
            (self.first + "hideIcon", 1),
            (self.first + "surfaceTone", "url(https://invalid)"),
            (self.first + "accentTone", "#fff"),
            (self.first + "cardPadding", 7),
            (self.key + "cardGap", 33),
            (self.key + "cardGap", True),
            (self.order, [[self.a, self.a]]),
            (self.order, [[self.a, "readings"]]),
            (self.order, [[self.a], [self.b]]),
        ]:
            with self.subTest(key=key, value=value), self.assertRaises(Problem):
                apply_changes(self.base, [update(key, value)], self.cat)
        for prop, value in (("cardOrder", [[self.b]]), ("hideNote", True)):
            doc = deepcopy(self.doc)
            doc["views"][1]["root"][prop] = value
            with self.assertRaises(Problem):
                validate(doc, self.cat)

    def test_revoke_or_confirm_and_compound_controls(self):
        for cat in (
            {},
            {
                k: dict(v, controls={"set_power": {"risk": "confirm"}})
                for k, v in self.cat.items()
            },
        ):
            allowed = fields(self.doc, cat)
            self.assertNotIn(self.order, allowed)
            self.assertNotIn(self.first + "accentTone", allowed)
        paired, _ = compose(PROJECT, CATALOG)
        self.assertNotIn(self.order, fields(paired, CATALOG))

    def test_refinement_releases_only_changed_setting(self):
        color = self.first + "accentTone"
        hidden = self.first + "hideIcon"
        doc, locks = apply_changes(
            self.base, [update(color, "#000099"), update(hidden, True)], self.cat
        )
        patch = proposed_edit(
            changes=[change("node:" + self.a, accentTone="#992233", hideIcon=False)]
        )
        proposal = apply_patch(doc, patch, {}, self.cat)
        result, retained, warnings = carry(
            {"document": doc, "protected": locks}, proposal, self.cat, [color]
        )
        self.assertEqual(retained, [hidden])
        self.assertEqual(warnings[0]["code"], "manual_retained")
        card = result["views"][1]["root"]["children"][0]
        self.assertTrue(card["hideIcon"])
        self.assertEqual(card["accentTone"], "#992233")
        validate(result, self.cat)
