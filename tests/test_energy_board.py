"""Verify the generated board keeps secondary bindings scoped through publication."""

import unittest
from types import SimpleNamespace
from unittest.mock import patch

from test_live_generation import ProviderStub

from custom_components.urdash.contract import Problem, iter_nodes, validate
from custom_components.urdash.generation import compose
from custom_components.urdash.live_generation import generate
from custom_components.urdash.projection import project_view

CATALOG = {
    "sensor.grid": {"fields": ["value"], "operations": [], "label": "Net"},
    "sensor.house": {"fields": ["value"], "operations": [], "label": "Huis"},
    "sensor.energy": {"fields": ["value"], "operations": [], "label": "Grafiek"},
    "calendar.occupant": {
        "fields": ["calendar_event"],
        "operations": [],
        "label": "Agenda",
    },
}
PROJECT = {
    "title": "House",
    "brief": "Dutch energy dashboard with history. grid=sensor.grid house=sensor.house trace=sensor.energy event1=calendar.occupant",
}


def member(document, key):
    return next(
        node
        for view in document["views"]
        for node in iter_nodes(view["root"])
        if node["id"] == key
    )


class EnergyBoardTest(unittest.IsolatedAsyncioTestCase):
    async def test_live_layout_composes_single_board_and_keeps_nested_bindings(self):
        provider = ProviderStub(
            {
                "views": [
                    {
                        "id": "main",
                        "title": "Overview",
                        "priority": 1,
                        "readings": ["energyBoard"],
                        "controls": [],
                    }
                ],
                "unresolved": [],
            },
            {
                "theme": {"accentColor": "#AA5D99", "density": "compact"},
                "views": [
                    {
                        "id": "main",
                        "columns": {"phone": 1, "tablet": 2, "desktop": 3},
                        "gap": "medium",
                        "order": ["energyBoard"],
                    },
                ],
            },
        )
        expected, _ = compose(PROJECT, CATALOG)
        doc, warnings, _, _ = await generate(provider, PROJECT, CATALOG, {})
        self.assertEqual(doc["views"][0]["root"], expected["views"][0]["root"])
        self.assertEqual(doc["bindings"], expected["bindings"])
        self.assertTrue(any("slots unavailable" in warning for warning in warnings))

    def test_vertex_and_calendar_projection_redacts_each_independent_permission(self):
        doc, _ = compose(PROJECT, CATALOG)
        topology = member(doc, "board_topology")
        house = topology["vertices"][-1]
        denied = house["readings"][0]["bindingId"]
        viewer = SimpleNamespace(id="viewer", is_active=True)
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
            patch("custom_components.urdash.projection.catalog", return_value=CATALOG),
            patch(
                "custom_components.urdash.projection.permitted",
                side_effect=lambda _, entity, _policy: (
                    entity not in ("sensor.house", "calendar.occupant")
                ),
            ),
            patch(
                "custom_components.urdash.projection.reading",
                return_value={"status": "ready", "value": 2},
            ),
        ):
            snapshot, _ = project_view(None, records, "p", viewer, False)
        self.assertNotIn(denied, snapshot["values"])
        public = member(snapshot["document"], "board_topology")["vertices"]
        self.assertIsNone(public[-1]["readings"][0]["bindingId"])
        self.assertIsNotNone(public[1]["readings"][0]["bindingId"])
        self.assertEqual(member(snapshot["document"], "board_calendar")["items"], [])
        connection = topology["connections"][0]
        original = connection["route"][1]["controls"][0]["x"]
        connection["route"][1]["controls"][0]["x"] = -1
        with self.assertRaisesRegex(Problem, "Route point outside"):
            validate(doc, CATALOG)
        connection["route"][1]["controls"][0]["x"] = original
        house["readings"][0]["unit"] = "kWh"
        with self.assertRaisesRegex(Problem, "Use W or kW"):
            validate(doc, CATALOG)

    def test_grid_gross_readings_do_not_create_net_edges(self):
        catalog = {
            **CATALOG,
            "sensor.in": CATALOG["sensor.grid"],
            "sensor.out": CATALOG["sensor.grid"],
        }
        for net in (False, True):
            brief = "Dutch energy dashboard grid_import=sensor.in grid_export=sensor.out house=sensor.house"
            if net:
                brief += " grid=sensor.grid"
            doc, _ = compose({**PROJECT, "brief": brief}, catalog)
            flow = member(doc, "board_topology")
            slots = next(v["readings"] for v in flow["vertices"] if v["id"] == "grid")
            self.assertEqual(
                [doc["bindings"][s["bindingId"]]["entityId"] for s in slots],
                (["sensor.grid"] if net else []) + ["sensor.in", "sensor.out"],
            )
            edges = [e for e in flow["connections"] if e["from"] == "grid"]
            self.assertEqual(
                [e["bindingId"] for e in edges], [slots[0]["bindingId"]] if net else []
            )
            if net:
                slots.append(slots[-1])
                with self.assertRaisesRegex(Problem, "three independent"):
                    validate(doc, catalog)
