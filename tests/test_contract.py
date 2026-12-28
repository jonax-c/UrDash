import json
import re
import unittest
from copy import deepcopy
from pathlib import Path

from custom_components.urdash.contract import Problem, validate
from custom_components.urdash.devices import service_call
from custom_components.urdash.generation import compose

ROOT = Path(__file__).resolve().parents[1]
CATALOG = {
    "sensor.kitchen_temperature": {
        "fields": ["value"],
        "operations": [],
        "label": "Temperature",
    },
    "light.kitchen": {
        "fields": ["power", "brightness"],
        "operations": ["set_power", "set_brightness"],
        "label": "Main light",
    },
    "light.relay": {"fields": ["power"], "operations": ["set_power"], "label": "Relay"},
}
PROJECT = {"title": "Kitchen", "brief": "Kitchen temperature and lighting."}


class ContractTest(unittest.TestCase):
    def setUp(self):
        self.doc, self.warnings = compose(PROJECT, CATALOG)

    def check_bad(self, doc, path):
        with self.assertRaises(Problem) as failure:
            validate(doc, CATALOG)
        self.assertEqual(failure.exception.diagnostic["path"], path)
        self.assertEqual(failure.exception.code, "invalid_document")

    def test_motion_design_must_be_a_boolean(self):
        for value in (0, 1, "true", None, {}):
            with self.subTest(value=value):
                doc = deepcopy(self.doc)
                doc["theme"]["stateMotion"] = value
                self.check_bad(doc, "$.theme.stateMotion")

    def test_switch_effect_is_a_closed_choice(self):
        for value in (True, "blink", "url(foo)", [], None):
            doc = deepcopy(self.doc)
            doc["theme"]["switchEffect"] = value
            self.check_bad(doc, "$.theme.switchEffect")

    def test_spec_sample(self):
        blocks = re.findall(
            r"```json\n(.*?)\n```",
            (ROOT / "docs/urdash-v3-spec.md").read_text(),
            re.DOTALL,
        )
        sample = next(
            doc
            for block in blocks
            if (doc := json.loads(block)).get("schemaVersion") == 1
        )
        validate(sample, CATALOG)

    def test_two_views_and_shared_fixture(self):
        self.assertEqual(self.warnings, [])
        self.assertEqual(
            self.doc, json.loads((ROOT / "tests/two_views.json").read_text())
        )
        self.assertEqual(len(self.doc["views"]), 2)
        self.assertFalse(
            any(
                a["entityId"] == "light.relay" and a["operation"] == "set_brightness"
                for a in self.doc["actions"].values()
            )
        )

    def test_schema_version_and_extra_fields(self):
        for version in [True, 2, 1.0]:
            self.check_bad({**self.doc, "schemaVersion": version}, "$.schemaVersion")
        self.check_bad({**self.doc, "script": "bad"}, "$.script")

    def test_nesting_and_ids(self):
        root = self.doc["views"][0]["root"]
        root["children"].append(root["children"][0])
        self.check_bad(self.doc, "$.views[0].root.children[2].id")
        root["children"] = [{"id": "oops", "type": "iframe"}]
        self.check_bad(self.doc, "$.views[0].root.children[0].type")
        root["children"] = [{"id": "text", "type": "text", "text": "x", "children": []}]
        self.check_bad(self.doc, "$.views[0].root.children[0].children")

    def test_bad_binding_action_and_scope(self):
        slider = self.doc["views"][1]["root"]["children"][1]
        key = slider["actionId"]
        self.doc["actions"][key]["input"] = "boolean"
        self.check_bad(self.doc, "$.actions." + key + ".input")
        self.doc["actions"][key]["input"] = "number"
        slider["bindingId"] = "missing"
        self.check_bad(self.doc, "$.views[1].root.children[1].bindingId")
        self.doc["actions"][key]["entityId"] = "light.unapproved"
        self.check_bad(self.doc, "$.actions." + key + ".entityId")

    def test_resource_budgets(self):
        self.check_bad({**self.doc, "title": "漢" * 90000}, "$")
        self.check_bad({**self.doc, "views": self.doc["views"] * 5}, "$.views")
        self.check_bad(
            {**self.doc, "bindings": {str(i): {} for i in range(129)}}, "$.bindings"
        )
        self.check_bad(
            {**self.doc, "actions": {str(i): {} for i in range(129)}}, "$.actions"
        )
        root = self.doc["views"][0]["root"]
        root["children"] = [
            {"id": "n" + str(i), "type": "text", "text": "ok"} for i in range(300)
        ]
        self.check_bad(self.doc, "$.views[0].root.children[299]")
        tree = {"id": "last", "type": "text", "text": "ok"}
        for i in range(8):
            tree = {"id": "s" + str(i), "type": "stack", "children": [tree]}
        self.doc["views"][0]["root"] = tree
        self.check_bad(self.doc, "$.views[0].root" + ".children[0]" * 8)

    def test_layout_and_cross_entity_mismatch(self):
        root = deepcopy(self.doc["views"][1]["root"])
        self.doc["views"][1]["root"] = root
        root["responsive"]["phone"]["columns"] = False
        self.check_bad(self.doc, "$.views[1].root.responsive.phone.columns")
        root["responsive"]["phone"]["columns"] = 1
        root["children"][0]["actionId"] = root["children"][2]["actionId"]
        self.check_bad(self.doc, "$.views[1].root.children[0].actionId")

    def test_action_bounds(self):
        light = {"entityId": "light.kitchen", "operation": "set_brightness"}
        for invalid in (-1, 101, True, "35", 0.5):
            with self.assertRaises(Problem):
                service_call(light, invalid)
        self.assertEqual(
            service_call(light, 35),
            ("turn_on", {"entity_id": "light.kitchen", "brightness_pct": 35}),
        )

    def test_partial_scope(self):
        doc, notes = compose(PROJECT, {"light.relay": CATALOG["light.relay"]})
        self.assertEqual(len(doc["actions"]), 1)
        self.assertTrue(notes)


class LayoutContractTest(unittest.TestCase):
    def setUp(self):
        self.document, _ = compose(PROJECT, CATALOG)
        root = self.document["views"][0]["root"]
        root["responsive"] = {"phone": {"columns": 1}, "desktop": {"columns": 16}}
        self.layer = {
            "id": "header",
            "type": "layer",
            "children": [],
            "anchor": "top",
            "surface": {
                "paint": {
                    "type": "linear",
                    "angle": 60,
                    "stops": [
                        {"color": "#102536", "position": 0},
                        {"color": "#243f5c", "position": 100},
                    ],
                }
            },
            "responsive": {
                "desktop": {"placement": {"column": 2, "columns": 15, "rows": 2}}
            },
        }
        root["children"].append(self.layer)

    def test_16_column_layer_fits_all_active_profiles(self):
        validate(self.document, CATALOG)
        self.layer["responsive"]["desktop"]["placement"]["columns"] = 16
        with self.assertRaisesRegex(Problem, "exceeds desktop columns"):
            validate(self.document, CATALOG)
        self.layer["responsive"]["desktop"]["placement"]["columns"] = 15
        self.layer["placement"] = {"columns": 2}
        with self.assertRaisesRegex(Problem, "exceeds phone columns"):
            validate(self.document, CATALOG)

    def test_surface_things_are_values_not_markup(self):
        paint = self.layer["surface"]["paint"]
        paint["stops"][0]["color"] = "url(https://fixture.invalid/image)"
        with self.assertRaisesRegex(Problem, "Expected a hex color"):
            validate(self.document, CATALOG)
        paint["stops"][0]["color"] = "#102536"
        paint["stops"][0]["position"] = 100
        paint["stops"][1]["position"] = 50
        with self.assertRaisesRegex(Problem, "Expected ordered positions"):
            validate(self.document, CATALOG)
