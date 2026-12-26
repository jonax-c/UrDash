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
