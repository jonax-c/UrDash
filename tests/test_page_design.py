"""Natural-language pages use free art direction, scoped data and two validated passes."""

import unittest
from copy import deepcopy

from test_prompt_presentation import CATALOG

from custom_components.urdash.contract import Problem, validate
from custom_components.urdash.live_generation import generate
from custom_components.urdash.page_design import (
    art_budget,
    fit_page,
    listening_spread,
    panel_minimums,
)

MARK = {
    "shape": "curve",
    "points": [1, 1, 40, 60, 80, 15],
    "fill": "none",
    "stroke": "primary",
    "width": 2,
    "opacity": 75,
    "copies": 1,
    "dx": 0,
    "dy": 0,
    "turn": 0,
    "animated": False,
}
PANEL = {
    "members": ["g1"],
    "span": 4,
    "columns": 2,
    "shape": "soft",
    "paint": "paper",
    "frame": "rule",
    "emphasis": "display",
    "align": "start",
}
PLAN = {
    "title": "霜降",
    "concept": "蝕刻玻璃",
    "illustration": "雪晶",
    "exclusions": ["陰影"],
    "colors": {
        "base": "#ecefff",
        "end": "#d4e3fa",
        "paper": "#ffffff",
        "ink": "#20272b",
        "primary": "#284e87",
        "secondary": "#114c75",
        "highlight": "#b49451",
    },
    "heading": "serif",
    "figures": "mono",
    "weight": 700,
    "tracking": 2,
    "titlePosition": "vertical",
    "arrangement": "spine",
    "ornamentPlacement": "seal",
    "numbering": True,
    "finish": "glass",
    "border": 1,
    "edge": "ink",
    "radius": 12,
    "gap": 8,
    "shadow": "neon",
    "motion": "drift",
    "gradient": True,
    "rows": [{"panels": [PANEL]}],
    "labels": [],
    "unresolved": [],
}


class Illustrator:
    provenance = "openai:test"

    def __init__(self):
        self.calls = []

    async def propose(self, name, instructions, context, schema):
        self.calls.append((name, instructions, context, schema))
        if name == "urdash_page":
            return deepcopy(PLAN)
        return {"banner": [dict(MARK, animated=True)], "ornament": [MARK]}


class PageDesignTest(unittest.IsolatedAsyncioTestCase):
    async def test_compiled_edition_retains_explicit_switch_effect(self):
        doc, *_ = await generate(
            Illustrator(),
            {"title": "家", "brief": "北極蝕刻版畫儀表板，開關使用淡入淡出。"},
            CATALOG,
            {},
        )
        self.assertEqual(doc["theme"]["switchEffect"], "fade")

    async def test_unchecked_disables_motion_in_both_page_passes(self):
        author = Illustrator()
        doc, *_ = await generate(
            author,
            {"title": "家", "brief": "北極蝕刻版畫儀表板，讓雪晶有呼吸動畫。"},
            CATALOG,
            {"generateAnimations": False},
        )
        self.assertIn("still", author.calls[0][2]["motionPolicy"])
        self.assertEqual(author.calls[1][2]["direction"]["motion"], "still")
        self.assertIs(doc["theme"]["stateMotion"], False)
        self.assertEqual(
            doc["views"][0]["composition"]["edition"]["page"]["motion"], "still"
        )

    async def test_unlisted_art_direction_and_feature_coverage(self):
        phases = []
        author = Illustrator()
        brief = "北極蝕刻版畫。目前時間、三日預報、今日用電去軸線長條圖。不要圓角不要玻璃、不要漸層不要陰影，靜態。"
        doc, _, plan, _ = await generate(
            author, {"title": "家", "brief": brief}, CATALOG, {}, report=phases.append
        )
        self.assertEqual(phases, ["plan", "illustrate", "compile"])
        self.assertEqual(
            [c[0] for c in author.calls], ["urdash_page", "urdash_illustration"]
        )
        for _, _, request, _ in author.calls:
            self.assertEqual(request["brief"], brief)
            self.assertNotIn("designBrief", request)
            self.assertNotIn("sensor.energy", str(request))
        self.assertTrue(plan["designAudit"]["restoredGroups"])
        view = doc["views"][0]
        self.assertNotIn("prototype", view["composition"])
        page = view["composition"]["edition"]["page"]
        self.assertEqual(
            (
                page["radius"],
                page["gradient"],
                page["finish"],
                page["shadow"],
                page["motion"],
            ),
            (0, False, "flat", "none", "still"),
        )
        self.assertEqual(page["rows"][0]["panels"][0]["shape"], "square")
        self.assertEqual(doc["theme"]["presentation"]["canvas"]["type"], "solid")
        nodes = {n["id"]: n for n in view["root"]["children"]}
        self.assertEqual(nodes["prompt_clock"]["display"], "time")
        self.assertEqual(nodes["prompt_forecast"]["item"]["count"], 3)
        self.assertFalse(nodes["prompt_history"]["axisLabels"])
        self.assertNotIn("lineColor", nodes["prompt_history"])
        self.assertEqual(
            {b["entityId"] for b in doc["bindings"].values()}, set(CATALOG)
        )
        for key, value in (("span", 0), ("members", ["unknown"]), ("paint", "url(x)")):
            edited = deepcopy(doc)
            edited["views"][0]["composition"]["edition"]["page"]["rows"][0]["panels"][
                0
            ][key] = value
            with self.assertRaises(Problem):
                validate(edited, CATALOG)

    async def test_short_request_and_one_structural_repair(self):
        class InvalidFirst(Illustrator):
            async def propose(self, *args):
                output = await super().propose(*args)
                if len(self.calls) == 1:
                    output["colors"]["primary"] = "javascript:1"
                return output

        author = InvalidFirst()
        repairs = []
        doc, _, _, _ = await generate(
            author,
            {"title": "家", "brief": "能源"},
            CATALOG,
            {},
            lambda: repairs.append(1),
        )
        self.assertEqual(repairs, [1])
        self.assertIn("sceneHint", author.calls[0][2])
        self.assertIn("repair", author.calls[1][2])
        self.assertEqual(
            doc["views"][0]["composition"]["edition"]["page"]["motion"], "drift"
        )

    def test_scene_expansion_keeps_player_as_first_compound_group(self):
        page = deepcopy(PLAN)
        page["rows"][0]["panels"][0]["members"] = ["lamp", "playing", "volume"]
        groups = {
            "g1": [{"field": "power", "id": "n1"}],
            "g2": [
                {"field": "media_title", "id": "n2"},
                {"field": "volume", "id": "n3"},
            ],
        }
        listening_spread(
            page, groups, {"n2": {"id": "playing"}, "n3": {"id": "volume"}}
        )
        self.assertEqual(page["arrangement"], "spread")
        self.assertEqual(
            [p["members"] for row in page["rows"] for p in row["panels"]],
            [["playing", "volume"], ["lamp"]],
        )

    def test_geometry_reflows_overcommitted_bands_without_dropping_members(self):
        page = deepcopy(PLAN)
        panels = [
            dict(PANEL, members=[str(i)], span=12 if not i else 1) for i in range(5)
        ]
        page["rows"] = [{"panels": panels}]
        children = [{"id": str(i), "type": "chart"} for i in range(5)]
        actions = fit_page(page, children)
        self.assertIn([0, "wrap"], actions)
        self.assertIn([0, "reserve"], actions)
        self.assertEqual([p for row in page["rows"] for p in row["panels"]], panels)
        for floors in panel_minimums(page, children):
            self.assertLessEqual(sum(floors) + (len(floors) - 1) * page["gap"], 1180)

    async def test_typographic_roles_and_tampered_geometry(self):
        class Author(Illustrator):
            async def propose(self, *args):
                result = await super().propose(*args)
                if args[0] == "urdash_page":
                    result["roles"] = {
                        "note": "sans",
                        "leadInk": "primary",
                        "readingInk": "secondary",
                    }
                return result

        doc, _, _, _ = await generate(
            Author(), {"title": "家", "brief": "手寫註記的手帳儀表板"}, CATALOG, {}
        )
        edition = doc["views"][0]["composition"]["edition"]
        self.assertEqual(edition["page"]["roles"]["note"], "manuscript")
        edition["minimums"][0][0] = 1
        with self.assertRaises(Problem):
            validate(doc, CATALOG)

    def test_vector_budgets_and_external_data(self):
        for mark in (
            dict(MARK, points=[1, 2, 3]),
            dict(MARK, copies=255),
            dict(MARK, shape="script"),
            dict(MARK, fill="url(x)"),
            dict(MARK, href="remote"),
            dict(MARK, points=[True, 0, 0, 0]),
        ):
            with self.assertRaises(Problem):
                art_budget({"banner": [mark], "ornament": [MARK]}, "$.art")
