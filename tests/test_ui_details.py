"""Validate the same optional presentation fields for deterministic and live drafts."""

import unittest
from copy import deepcopy

from test_live_generation import ProviderStub

from custom_components.urdash.contract import Problem, iter_nodes, validate
from custom_components.urdash.generation import compose
from custom_components.urdash.live_generation import generate

CATALOG = {
    "sensor.activity": {"fields": ["value"], "label": "Activity", "operations": []},
    "sensor.focus": {"fields": ["value"], "label": "Focus", "operations": []},
    "sensor.battery": {
        "fields": ["value"],
        "label": "Battery",
        "unit": "%",
        "operations": [],
    },
    "sensor.water": {"fields": ["value"], "label": "Utility water", "operations": []},
    "weather.local": {"fields": ["condition"], "label": "Weather", "operations": []},
}
BRIEF = (
    "Activity history with seven daily bars, focus sparkline and segmented battery. "
    "Requested details: full-height activity tracks, stepped battery segments, "
    "spaced small headings, smooth trend, outlined end marker and dotted gridlines."
)


def nodes(doc):
    return [node for view in doc["views"] for node in iter_nodes(view["root"])]


class DetailsContractTest(unittest.TestCase):
    def test_deterministic_cues_work_outside_numbered_fixtures(self):
        old, _ = compose(
            {"title": "Example", "brief": BRIEF.split(" Requested")[0]}, CATALOG
        )
        detailed, _ = compose({"title": "Example", "brief": BRIEF}, CATALOG)
        self.assertEqual(detailed["bindings"], old["bindings"])
        self.assertEqual(detailed["actions"], old["actions"])
        self.assertFalse(any("typography" in node for node in nodes(old)))
        detail = nodes(detailed)
        self.assertTrue(any("typography" in node for node in detail))
        bars = next(node for node in detail if "barTrack" in node)
        self.assertEqual(bars["gridlines"]["horizontal"]["pattern"], "dotted")
        focus = next(node for node in detail if "markers" in node)
        self.assertEqual(focus["interpolation"], "smooth")
        battery = next(node for node in detail if "segmentStyle" in node)
        heights = battery["segmentStyle"]["heights"]
        self.assertEqual(len(heights), battery["segments"])
        self.assertEqual(heights, sorted(set(heights)))

    def test_rejects_unbounded_incompatible_and_arbitrary_fields(self):
        src, _ = compose({"title": "Example", "brief": BRIEF}, CATALOG)
        changes = [
            ("chart", {"gridlines": {"horizontal": {"width": 0}}}, ".width"),
            ("chart", {"strokeGradient": []}, ".strokeGradient"),
            ("chart", {"annotations": [{"select": "index"}]}, ".annotations[0]"),
            ("chart", {"annotations": [{"select": "max", "text": "raw"}]}, ".text"),
            (
                "chart",
                {"annotations": [{"select": "max", "content": "icon"}]},
                ".annotations[0]",
            ),
            ("meter", {"segmentStyle": {"heights": [0.5]}}, ".heights"),
            ("meter", {"liquidSurface": {"shape": "wave"}}, ".liquidSurface"),
            ("text", {"typography": {"letterSpacing": 0.5}}, ".letterSpacing"),
        ]
        for kind, edit, path in changes:
            with self.subTest(edit=edit):
                doc = deepcopy(src)
                node = next(node for node in nodes(doc) if node["type"] == kind)
                node.update(edit)
                with self.assertRaises(Problem) as caught:
                    validate(doc, CATALOG)
                self.assertTrue(caught.exception.diagnostic["path"].endswith(path))

    def test_gradient_requires_strictly_ordered_normalized_stops(self):
        src, _ = compose(
            {
                "title": "Traces",
                "brief": "Filled sparkline history and independent area gradient.",
            },
            CATALOG,
        )
        node = next(node for node in nodes(src) if "areaFill" in node)
        node["areaFill"]["stops"].reverse()
        with self.assertRaises(Problem) as caught:
            validate(src, CATALOG)
        self.assertTrue(caught.exception.diagnostic["path"].endswith(".areaFill.stops"))


class LiveDetailsTest(unittest.IsolatedAsyncioTestCase):
    async def test_provider_targets_planned_nested_node_and_repairs_unsafe_field(self):
        project = {"title": "Detail", "brief": BRIEF}
        source, _ = compose(project, CATALOG)
        slot = next(
            candidate
            for view in source["views"]
            for candidate in view["root"]["children"]
            if any("barTrack" in node for node in iter_nodes(candidate))
        )
        chart = next(node for node in iter_nodes(slot) if "barTrack" in node)
        plan = {
            "views": [
                {
                    "id": "activity",
                    "title": "Activity",
                    "priority": 1,
                    "readings": [slot["id"]],
                    "controls": [],
                }
            ],
            "unresolved": [],
        }
        proposal = {
            "theme": {"accentColor": "#156590", "density": "comfortable"},
            "views": [
                {
                    "id": "activity",
                    "columns": {"phone": 1, "tablet": 2, "desktop": 6},
                    "gap": "small",
                    "order": [slot["id"]],
                }
            ],
            "decorations": [],
            "artwork": [],
            "uiDetails": [{"target": chart["id"], "preset": "highest bar label"}],
            "uiOverrides": [
                {
                    "target": chart["id"],
                    "field": "gridlines",
                    "value": '{"vertical":{"ticks":3,"pattern":"dashed","width":2}}',
                }
            ],
        }
        invalid = deepcopy(proposal)
        invalid["uiOverrides"][0]["field"] = "bindingId"
        repairs = []
        provider = ProviderStub(plan, invalid, proposal)
        result, _, _, provenance = await generate(
            provider, project, CATALOG, {}, on_repair=lambda: repairs.append(True)
        )
        self.assertEqual(provenance, "openai:test")
        self.assertEqual(repairs, [True])
        target = next(node for node in nodes(result) if node["id"] == chart["id"])
        self.assertEqual(target["bindingId"], chart["bindingId"])
        self.assertEqual(
            result["bindings"][chart["bindingId"]],
            source["bindings"][chart["bindingId"]],
        )
        self.assertEqual(
            target["gridlines"],
            {"vertical": {"ticks": 3, "pattern": "dashed", "width": 2}},
        )
        self.assertEqual(target["annotations"][0]["select"], "max")
        self.assertIn(
            chart["id"], {item["id"] for item in provider.calls[1][1]["uiTargets"]}
        )
