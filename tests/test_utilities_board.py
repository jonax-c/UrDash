"""Verify utilities layout generation against approved entity roles."""

import unittest

from test_live_generation import ProviderStub

from custom_components.urdash.contract import Problem, iter_nodes, validate
from custom_components.urdash.generation import compose
from custom_components.urdash.live_generation import generate

CATALOG = {
    "sensor.level": {
        "label": "Oil fill",
        "unit": "%",
        "fields": ["value"],
        "operations": [],
    },
    "sensor.volume": {
        "label": "Volume",
        "unit": "L",
        "fields": ["value"],
        "operations": [],
    },
    "input_boolean.pump": {
        "label": "Pump",
        "fields": ["active"],
        "operations": ["set_switch_power"],
    },
    "light.neighbor": {
        "label": "Neighbor",
        "fields": ["power"],
        "operations": ["set_power"],
    },
}
PROJECT = {
    "title": "Utilities",
    "brief": "Heating and utilities board. oil_percent=sensor.level "
    "oil_liters=sensor.volume pump=input_boolean.pump light=light.unapproved "
    "hall_light=light.neighbor water_percent=sensor.volume",
}


class UtilitiesBoardTest(unittest.IsolatedAsyncioTestCase):
    def test_shared_oil_binding_and_explicit_equipment_targets(self):
        doc, _ = compose(PROJECT, CATALOG)
        nodes = {node["id"]: node for node in iter_nodes(doc["views"][0]["root"])}
        self.assertEqual(
            nodes["util_tank_fill"]["bindingId"], nodes["util_oil_bar"]["bindingId"]
        )
        self.assertEqual(nodes["util_water_meter"]["type"], "text")
        self.assertNotIn("actionId", nodes["util_light"])
        pump = nodes["util_pump"]
        self.assertEqual(
            doc["actions"][pump["actionId"]]["entityId"], "input_boolean.pump"
        )
        pump["bindingId"] = nodes["util_hall_light_hall"]["bindingId"]
        with self.assertRaisesRegex(Problem, "same switch target"):
            validate(doc, CATALOG)

    async def test_live_planner_preserves_complete_bound_board(self):
        provider = ProviderStub(
            {
                "views": [
                    {
                        "id": "main",
                        "title": "Main",
                        "priority": 1,
                        "readings": ["utilitiesBoard"],
                        "controls": [],
                    }
                ],
                "unresolved": [],
            },
            {
                "theme": {"accentColor": "#78c8e7", "density": "comfortable"},
                "views": [
                    {
                        "id": "main",
                        "columns": {"phone": 1, "tablet": 2, "desktop": 4},
                        "gap": "medium",
                        "order": ["utilitiesBoard"],
                    }
                ],
            },
        )
        expected, _ = compose(PROJECT, CATALOG)
        actual, _, _, _ = await generate(provider, PROJECT, CATALOG, {})
        self.assertTrue(actual["theme"]["utilitiesBoard"])
        for field in ("views", "bindings", "actions"):
            self.assertEqual(actual[field], expected[field])
