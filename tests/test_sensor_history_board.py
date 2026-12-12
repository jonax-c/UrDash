"""Check generation and source isolation for the mobile sensor dashboard."""

import unittest

from test_live_generation import ProviderStub

from custom_components.urdash.contract import Problem, iter_nodes, validate
from custom_components.urdash.generation import compose
from custom_components.urdash.live_generation import generate

CATALOG = {
    "sensor.backyard": {"label": "Backyard", "fields": ["value"], "operations": []},
    "sensor.humidity": {"label": "Humidity", "fields": ["value"], "operations": []},
    "light.dimmer": {
        "label": "Living room light switch",
        "fields": ["power", "brightness"],
        "operations": ["set_power", "set_brightness"],
    },
    "light.sconce": {
        "label": "Living room sconce switch",
        "fields": ["power"],
        "operations": ["set_power"],
    },
}
PROJECT = {
    "title": "Home",
    "brief": 'Mobile sensor history. name="Jeremy" temperature=sensor.backyard humidity=sensor.humidity '
    "dimmer=light.dimmer sconce=light.sconce",
}


def nodes(board):
    return {node["id"]: node for node in iter_nodes(board["views"][0]["root"])}


class MobileSensorHistoryTest(unittest.IsolatedAsyncioTestCase):
    def test_mismatched_current_and_history_is_rejected(self):
        board, _ = compose(PROJECT, CATALOG)
        layout = nodes(board)
        self.assertEqual(layout["mobile_greeting"]["name"], "Jeremy")
        card = layout["mobile_temperature"]["sensorCard"]
        card["readingId"] = layout["mobile_humidity"]["sensorCard"]["readingId"]
        with self.assertRaisesRegex(Problem, "same sensor"):
            validate(board, CATALOG)

    def test_unapproved_dimmer_cannot_fall_back_to_another_light(self):
        board, warnings = compose(
            {
                **PROJECT,
                "brief": PROJECT["brief"].replace(
                    "dimmer=light.dimmer", "dimmer=light.unknown"
                ),
            },
            CATALOG,
        )
        self.assertTrue(any("Dimmer" in warning for warning in warnings))
        self.assertEqual(nodes(board)["mobile_dimmer"]["children"][0]["type"], "text")
        self.assertEqual(
            {action["entityId"] for action in board["actions"].values()},
            {"light.sconce"},
        )

    async def test_provider_plan_retains_live_history_and_two_independent_lights(self):
        provider = ProviderStub(
            {
                "views": [
                    {
                        "id": "main",
                        "title": "Main",
                        "priority": 1,
                        "readings": ["sensorHistoryBoard"],
                        "controls": [],
                    }
                ],
                "unresolved": [],
            },
            {
                "theme": {"accentColor": "#F58545", "density": "comfortable"},
                "views": [
                    {
                        "id": "main",
                        "columns": {"phone": 1, "tablet": 2, "desktop": 3},
                        "gap": "medium",
                        "order": ["sensorHistoryBoard"],
                    }
                ],
            },
        )
        expected, _ = compose(PROJECT, CATALOG)
        actual, _, _, _ = await generate(provider, PROJECT, CATALOG, {})
        self.assertEqual(actual["views"], expected["views"])
        self.assertEqual(actual["bindings"], expected["bindings"])
        self.assertEqual(actual["actions"], expected["actions"])
