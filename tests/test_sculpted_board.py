"""Check the sculpted layout's generation and scoped binding contract."""

import unittest

from test_live_generation import ProviderStub

from custom_components.urdash.contract import Problem, iter_nodes, validate
from custom_components.urdash.generation import compose
from custom_components.urdash.live_generation import generate

CATALOG = {
    "weather.house": {
        "label": "Weather",
        "fields": ["condition"],
        "forecastPeriods": ["daily"],
        "operations": [],
    },
    "sensor.outside": {"label": "Outside", "fields": ["value"], "operations": []},
    "media_player.room": {
        "label": "Player",
        "fields": [
            "state",
            "media_title",
            "media_artist",
            "media_position",
            "media_duration",
            "volume",
        ],
        "operations": [
            "play_media",
            "pause_media",
            "next_track",
            "previous_track",
            "set_volume",
        ],
    },
    "light.dimmer": {
        "label": "Dimmer",
        "fields": ["brightness"],
        "operations": ["set_brightness"],
    },
    "input_boolean.wifi": {
        "label": "Wi-Fi",
        "fields": ["active"],
        "operations": ["set_switch_power"],
    },
}
PROJECT = {
    "title": "Sculpted",
    "brief": "Sculpted mobile controls. weather=weather.house player=media_player.room "
    'level=light.dimmer temperature=sensor.outside wifi=input_boolean.wifi credit="Design Study"',
}


def get_node(doc, key):
    return next(
        node
        for view in doc["views"]
        for node in iter_nodes(view["root"])
        if node["id"] == key
    )


class SculptedBoardTest(unittest.IsolatedAsyncioTestCase):
    def test_only_explicitly_assigned_controls_and_checked_node_types(self):
        board, warnings = compose(PROJECT, CATALOG)
        self.assertEqual(board["theme"]["sculptedCredit"], "Design Study")
        self.assertEqual(get_node(board, "sculpted_bluetooth")["type"], "button")
        self.assertEqual(get_node(board, "sculpted_wifi")["type"], "switch")
        self.assertTrue(
            all(action["entityId"] in CATALOG for action in board["actions"].values())
        )
        self.assertFalse(warnings)
        get_node(board, "sculpted_outlook")["forecastId"] = get_node(
            board, "sculpted_wifi"
        )["bindingId"]
        with self.assertRaisesRegex(Problem, "daily forecast"):
            validate(board, CATALOG)

    def test_missing_media_does_not_control_another_catalog_device(self):
        board, warnings = compose(
            {
                **PROJECT,
                "brief": PROJECT["brief"].replace(
                    "player=media_player.room", "player=media_player.other"
                ),
            },
            CATALOG,
        )
        self.assertTrue(any("Media" in warning for warning in warnings))
        self.assertTrue(get_node(board, "sculpted_pause")["disabledReason"])
        self.assertFalse(
            any(
                action["entityId"].startswith("media_player.")
                for action in board["actions"].values()
            )
        )

    async def test_live_planner_retains_dock_ids_and_lookup_dependencies(self):
        slots = [("readings", "sculptedForecastView"), ("home", "sculptedBoard")]
        provider = ProviderStub(
            {
                "views": [
                    {
                        "id": key,
                        "title": key,
                        "priority": order,
                        "readings": [slot],
                        "controls": [],
                    }
                    for order, (key, slot) in enumerate(slots, 1)
                ],
                "unresolved": [],
            },
            {
                "theme": {"accentColor": "#EAB522", "density": "comfortable"},
                "views": [
                    {
                        "id": key,
                        "columns": {"phone": 1, "tablet": 2, "desktop": 3},
                        "gap": "medium",
                        "order": [slot],
                    }
                    for key, slot in slots
                ],
            },
        )
        expected, _ = compose(PROJECT, CATALOG)
        actual, _, _, _ = await generate(provider, PROJECT, CATALOG, {})
        self.assertEqual(actual["defaultViewId"], "overview")
        self.assertEqual(
            {view["id"] for view in actual["views"]}, {"overview", "forecast"}
        )
        self.assertEqual(actual["bindings"], expected["bindings"])
        self.assertEqual(actual["actions"], expected["actions"])
        self.assertEqual(
            get_node(actual, "sculptedTransport"),
            get_node(expected, "sculptedTransport"),
        )

    def test_seek_is_explicit_and_old_meter_remains_when_not_supported(self):
        player = CATALOG["media_player.room"]
        seekable = {
            **CATALOG,
            "media_player.room": {
                **player,
                "operations": [*player["operations"], "seek_media"],
            },
        }
        board, _ = compose(PROJECT, seekable)
        progress = get_node(board, "sculpted_progress")
        self.assertEqual(progress["type"], "slider")
        self.assertEqual(
            board["actions"][progress["actionId"]]["operation"], "seek_media"
        )
        self.assertEqual(
            board["bindings"][progress["bindingId"]]["field"], "media_position"
        )
        self.assertEqual(
            get_node(compose(PROJECT, CATALOG)[0], "sculpted_progress")["type"], "meter"
        )
