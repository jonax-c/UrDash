import unittest
from copy import deepcopy

from test_live_generation import ProviderStub

from custom_components.urdash.contract import Problem, iter_nodes, validate
from custom_components.urdash.generation import compose
from custom_components.urdash.icon_catalog import (
    ACTION_ICONS,
    CLASS_ICONS,
    DOMAIN_ICONS,
    FIELD_ICONS,
    ICONS,
    LABEL_ICONS,
)
from custom_components.urdash.live_generation import generate

CATALOG = {
    "sensor.indoor_air": {
        "label": "Indoor air",
        "deviceClass": "carbon_dioxide",
        "fields": ["value"],
        "operations": [],
    },
    "switch.coffee_maker": {
        "label": "Coffee maker",
        "fields": ["active"],
        "operations": ["set_switch_power"],
    },
}
PROJECT = {"title": "Home", "brief": "Show indoor air and the coffee maker."}


def components(doc):
    return [
        node
        for view in doc["views"]
        for node in iter_nodes(view["root"])
        if "bindingId" in node
    ]


class BundledIconTest(unittest.IsolatedAsyncioTestCase):
    def test_deterministic_icon_selection_preserves_binding_and_action(self):
        self.assertTrue(set(CLASS_ICONS.values()) <= ICONS.keys())
        self.assertTrue(set(DOMAIN_ICONS.values()) <= ICONS.keys())
        self.assertTrue(set(FIELD_ICONS.values()) <= ICONS.keys())
        self.assertTrue(set(ACTION_ICONS.values()) <= ICONS.keys())
        self.assertTrue({name for _, name in LABEL_ICONS} <= ICONS.keys())

        base, _ = compose(PROJECT, CATALOG)
        decorated, _ = compose(
            {**PROJECT, "brief": PROJECT["brief"] + " 加上圖示。"}, CATALOG
        )
        self.assertEqual(
            {node["label"]: node.pop("bundledIcon") for node in components(decorated)},
            {"Indoor air": "co2", "Coffee maker": "coffeeMaker"},
        )
        self.assertEqual(base, decorated)

    def test_catalog_id_only_and_only_on_compatible_nodes(self):
        base, _ = compose(PROJECT, CATALOG)
        for selection in (
            "constructor",
            "notRegistered",
            "https://test.invalid/svg",
            "<svg/>",
            [],
        ):
            with (
                self.subTest(selection=selection),
                self.assertRaises(Problem) as failure,
            ):
                doc = deepcopy(base)
                components(doc)[0]["bundledIcon"] = selection
                validate(doc, CATALOG)
            self.assertTrue(
                failure.exception.diagnostic["path"].endswith(".bundledIcon")
            )

        base["views"][0]["root"]["bundledIcon"] = "co2"
        with self.assertRaises(Problem):
            validate(base, CATALOG)

    async def test_live_provider_selects_a_registered_icon_and_can_repair_invalid_selection(
        self,
    ):
        decorated, _ = compose(
            {**PROJECT, "brief": "Show the readings with icons."}, CATALOG
        )
        reading, control = components(decorated)
        layout = {
            "theme": {"accentColor": "#337766", "density": "comfortable"},
            "views": [
                {
                    "id": "home",
                    "columns": {"phone": 1, "tablet": 2, "desktop": 2},
                    "gap": "medium",
                    "order": [reading["id"], control["id"]],
                }
            ],
        }
        provider = ProviderStub(
            {
                "views": [
                    {
                        "id": "home",
                        "title": "Home",
                        "priority": 1,
                        "readings": [reading["id"]],
                        "controls": [control["id"]],
                    }
                ],
                "unresolved": [],
            },
            {**layout, "iconSelections": [{"target": "unplanned", "icon": "co2"}]},
            {
                **layout,
                "iconSelections": [{"target": reading["id"], "icon": "airQuality"}],
            },
        )
        doc, _, _, _ = await generate(
            provider, PROJECT, CATALOG, {"brief": "Show the readings with icons."}
        )
        self.assertIn("iconSelections", provider.calls[1][2]["properties"])
        self.assertEqual(provider.calls[1][1]["iconTargets"][reading["id"]], "co2")
        self.assertIn("garage", provider.calls[1][1]["bundledIcons"])
        self.assertEqual(provider.calls[2][1]["repair"]["path"], "$.iconSelections")
        self.assertEqual(
            [node["bundledIcon"] for node in components(doc)],
            ["airQuality", "coffeeMaker"],
        )
        self.assertEqual(doc["bindings"], decorated["bindings"])
        self.assertEqual(doc["actions"], decorated["actions"])
