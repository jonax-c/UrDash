"""Check kiosk generation with explicitly authorized entities and private photos."""

import unittest

from test_live_generation import ProviderStub

from custom_components.urdash.contract import Problem, iter_nodes, validate
from custom_components.urdash.generation import compose
from custom_components.urdash.live_generation import generate

CATALOG = {
    "fan.cool": {
        "label": "Dyson Cool",
        "fields": ["power", "speed"],
        "operations": ["set_fan_power", "set_speed"],
    },
    "fan.bedroom": {
        "label": "Bedroom",
        "fields": ["power", "speed"],
        "operations": ["set_fan_power", "set_speed"],
    },
    "sensor.outside": {"label": "Outside", "fields": ["value"], "operations": []},
    "input_boolean.resident": {
        "label": "Resident",
        "fields": ["active"],
        "operations": [],
    },
}
PHOTO = {"id": "img_" + "a" * 64, "label": "Lounge", "width": 400, "height": 800}
PROJECT = {
    "title": "Kiosk",
    "brief": "Room and EV kiosk. fan1=fan.cool outside=sensor.outside "
    'resident1=input_boolean.resident room_photo="Lounge" fan_photo="Unapproved"',
    "images": {PHOTO["id"]: PHOTO},
}


class KioskBoardTest(unittest.IsolatedAsyncioTestCase):
    def test_authorized_steps_and_initial_tabs_are_validated(self):
        doc, _ = compose(PROJECT, CATALOG)
        nodes = {node["id"]: node for node in iter_nodes(doc["views"][0]["root"])}
        self.assertEqual(nodes["kiosk_light_tabs"]["initialPanel"], "other")
        self.assertEqual(nodes["kiosk_room"]["backdrop"]["assetId"], PHOTO["id"])
        self.assertEqual(nodes["kiosk_equipment_fan1_art"]["type"], "kioskGlyph")
        self.assertTrue(nodes["kiosk_equipment_fan1_speed"]["kioskSteps"])
        self.assertEqual(nodes["kiosk_equipment_fan2_speed"]["type"], "text")
        self.assertEqual(
            {action["entityId"] for action in doc["actions"].values()}, {"fan.cool"}
        )
        nodes["kiosk_light_tabs"]["initialPanel"] = "not-a-room"
        with self.assertRaisesRegex(Problem, "Unknown initial tab"):
            validate(doc, CATALOG)
        nodes["kiosk_light_tabs"]["initialPanel"] = "other"
        nodes["kiosk_header"]["residentOneId"] = nodes["kiosk_header"]["temperatureId"]
        with self.assertRaisesRegex(Problem, "Unexpected kiosk header reading"):
            validate(doc, CATALOG)

    async def test_live_planner_keeps_board_and_auxiliary_bindings(self):
        provider = ProviderStub(
            {
                "views": [
                    {
                        "id": "main",
                        "title": "Main",
                        "priority": 1,
                        "readings": ["roomEVKiosk"],
                        "controls": [],
                    }
                ],
                "unresolved": [],
            },
            {
                "theme": {"accentColor": "#55a962", "density": "comfortable"},
                "views": [
                    {
                        "id": "main",
                        "columns": {"phone": 1, "tablet": 2, "desktop": 3},
                        "gap": "medium",
                        "order": ["roomEVKiosk"],
                    }
                ],
            },
        )
        expected, _ = compose(PROJECT, CATALOG)
        actual, _, _, _ = await generate(provider, PROJECT, CATALOG, {})
        self.assertTrue(actual["theme"]["roomEVKiosk"])
        for field in ("views", "bindings", "actions", "assets"):
            self.assertEqual(actual[field], expected[field])
