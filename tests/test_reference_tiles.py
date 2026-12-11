"""Check the compact readouts and status tiles through generation and authorization."""

import unittest
from types import SimpleNamespace
from unittest.mock import patch

from test_live_generation import ProviderStub

from custom_components.urdash.contract import Problem, iter_nodes, validate
from custom_components.urdash.devices import service_call
from custom_components.urdash.generation import compose
from custom_components.urdash.live_generation import generate
from custom_components.urdash.projection import project_view

READINGS = {
    "outdoor": ("Outdoor temperature", "°C"),
    "humidity": ("Indoor humidity", "%"),
    "indoor": ("Indoor temperature", "°C"),
    "dog_minutes": ("Dog minutes", "min"),
}
ICONS = ("cake", "dog", "graduation", "shield", "washer", "ev")
CATALOG = {
    **{
        f"sensor.{key}": {
            "label": label,
            "fields": ["value"],
            "operations": [],
            "unit": unit,
        }
        for key, (label, unit) in READINGS.items()
    },
    **{
        f"switch.{icon}": {
            "label": icon,
            "fields": ["active"],
            "operations": ["set_switch_power"],
            "controls": {"set_switch_power": {"risk": "normal"}},
        }
        for icon in ICONS
    },
}
PROJECT = {
    "title": "Status",
    "brief": "Dutch weather readout and status tiles; dog_minutes=sensor.dog_minutes.",
}


def find_node(doc, key):
    return next(
        node
        for view in doc["views"]
        for node in iter_nodes(view["root"])
        if node["id"] == key
    )


class ReferenceTilesTest(unittest.IsolatedAsyncioTestCase):
    def test_generated_groups_reuse_bindings_and_reject_invalid_capabilities(self):
        doc, warnings = compose(PROJECT, CATALOG)
        self.assertEqual(warnings, [])
        readouts = find_node(doc, "weather_readouts")
        self.assertEqual(readouts["children"][0]["text"], "Welkom")
        self.assertEqual(
            [node["readout"]["icon"] for node in readouts["children"][1]["children"]],
            ["cloud", "humidity", "thermometer"],
        )
        switches = find_node(doc, "status_tiles")["children"]
        self.assertEqual([node["switchTile"]["icon"] for node in switches], list(ICONS))
        for node, icon in zip(switches, ICONS, strict=True):
            action = doc["actions"][node["actionId"]]
            self.assertEqual(
                service_call(action, True), ("turn_on", {"entity_id": f"switch.{icon}"})
            )
        with self.assertRaises(Problem):
            service_call(
                {
                    "operation": "set_switch_power",
                    "entityId": "alarm_control_panel.house",
                },
                True,
            )
        switches[1]["switchTile"]["captionBindingId"] = switches[0]["bindingId"]
        with self.assertRaisesRegex(Problem, "Caption needs a live number"):
            validate(doc, CATALOG)

    async def test_live_planner_keeps_scoped_groups_and_secondary_binding(self):
        ids = ["weather_readouts", "status_tiles"]
        provider = ProviderStub(
            {
                "views": [
                    {
                        "id": "main",
                        "title": "Overview",
                        "priority": 1,
                        "readings": ids,
                        "controls": [],
                    }
                ],
                "unresolved": [],
            },
            {
                "theme": {"accentColor": "#AA5D99", "density": "comfortable"},
                "views": [
                    {
                        "id": "main",
                        "columns": {"phone": 1, "tablet": 2, "desktop": 3},
                        "gap": "medium",
                        "order": ids,
                    },
                ],
            },
        )
        doc, warnings, _, _ = await generate(provider, PROJECT, CATALOG, {})
        self.assertEqual(warnings, [])
        group = find_node(doc, "status_tiles")
        caption = group["children"][1]["switchTile"]["captionBindingId"]
        self.assertEqual(doc["bindings"][caption]["entityId"], "sensor.dog_minutes")
        self.assertEqual(len(doc["actions"]), 6)

    def test_permission_projection_removes_caption_and_keeps_read_only_tile(self):
        doc, _ = compose(PROJECT, CATALOG)
        viewer = SimpleNamespace(id="viewer", is_active=True)
        reduced = {
            key: {**value, "controls": {}}
            for key, value in CATALOG.items()
            if key != "sensor.dog_minutes"
        }
        records = {
            "p": {
                "owner": "owner",
                "viewers": ["viewer"],
                "published": "r",
                "revisions": {"r": {"document": doc}},
                "scope": list(CATALOG),
            }
        }
        with (
            patch("custom_components.urdash.projection.catalog", return_value=reduced),
            patch(
                "custom_components.urdash.projection.permitted",
                side_effect=lambda _, entity, _policy: entity in reduced,
            ),
            patch(
                "custom_components.urdash.projection.reading",
                return_value={"status": "ready", "value": False},
            ),
        ):
            snapshot, entities = project_view(None, records, "p", viewer, False)
        dog = find_node(snapshot["document"], "status_tiles")["children"][1]
        self.assertEqual(dog["type"], "switch")
        self.assertNotIn("actionId", dog)
        self.assertNotIn("captionBindingId", dog["switchTile"])
        self.assertNotIn("sensor.dog_minutes", entities)

    def test_missing_explicit_entity_never_falls_back_to_another_action(self):
        doc, warnings = compose(
            {**PROJECT, "brief": PROJECT["brief"] + " dog=switch.unapproved"}, CATALOG
        )
        self.assertTrue(any("dog" in warning for warning in warnings))
        self.assertFalse(
            any(
                "switchTile" in node
                for view in doc["views"]
                for node in iter_nodes(view["root"])
            )
        )
