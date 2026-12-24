"""Verify prompt-led presentation and required localized cards across generation."""

import unittest
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import patch

from custom_components.urdash.contract import Problem, iter_nodes, validate
from custom_components.urdash.dashboard_composition import apply_composition
from custom_components.urdash.generation import compose
from custom_components.urdash.live_generation import complete_plan, generate
from custom_components.urdash.projection import project_view

CATALOG = {
    "sensor.water": {
        "fields": ["value"],
        "operations": [],
        "label": "Water usage",
        "unit": "L",
    },
    "sensor.energy": {
        "fields": ["value"],
        "operations": [],
        "label": "Today energy",
        "unit": "kWh",
    },
    "weather.home": {
        "fields": ["condition", "temperature"],
        "operations": [],
        "label": "Weather",
        "forecastPeriods": ["daily", "hourly"],
        "units": {"temperature": "°C"},
    },
}
BRIEF = "深色藍紫漸層玻璃擬態，大時鐘、今日用電長條圖與天氣預報。"


def nodes(doc):
    return {
        node["id"]: node for view in doc["views"] for node in iter_nodes(view["root"])
    }


class PromptPresentationTest(unittest.IsolatedAsyncioTestCase):
    def test_theme_clock_chart_forecast_and_authorized_sources(self):
        doc, _ = compose({"title": "家", "brief": BRIEF}, CATALOG)
        theme = doc["theme"]
        self.assertEqual((theme["locale"], theme["colorScheme"]), ("zh-Hant", "dark"))
        style = theme["presentation"]
        self.assertEqual(
            (style["cardStyle"], style["canvas"]["type"]), ("glass", "linear")
        )
        self.assertLess(style["opacity"], 1)
        self.assertGreater(style["blur"], 0)
        by_id = nodes(doc)
        composition = doc["views"][0]["composition"]
        self.assertEqual(composition["heroId"], "prompt_clock")
        self.assertEqual(composition["featureId"], "prompt_history")
        self.assertLessEqual(len(composition["statusIds"]), 3)
        for invalid_selection in (
            ["prompt_clock"],
            ["missing"],
            [composition["statusIds"][0]] * 2,
        ):
            invalid = deepcopy(doc)
            invalid["views"][0]["composition"]["statusIds"] = invalid_selection
            with self.assertRaises(Problem):
                validate(invalid, CATALOG)
        clock = by_id["prompt_clock"]
        self.assertTrue(clock["largeClock"])
        self.assertEqual(doc["views"][0]["root"]["children"][0]["id"], "prompt_clock")
        self.assertEqual(by_id["prompt_history"]["shape"], "bars")
        self.assertEqual(
            doc["bindings"]["prompt_chart_series"]["entityId"], "sensor.energy"
        )
        self.assertEqual(doc["bindings"]["prompt_chart_series"]["window"], "localDay")
        self.assertEqual(
            doc["bindings"]["prompt_forecast_series"]["entityId"], "weather.home"
        )
        self.assertEqual(by_id["prompt_forecast"]["type"], "seriesDay")
        self.assertTrue(
            any(node.get("stateFormat") == "condition" for node in by_id.values())
        )
        invalid = deepcopy(doc)
        invalid["theme"]["presentation"]["textColor"] = "#120E26"
        with self.assertRaisesRegex(Problem, "readable"):
            validate(invalid, CATALOG)

    def test_pastel_surfaces_and_approved_chart_selection(self):
        doc, _ = compose({"title": "家", "brief": "淺色粉彩，用水量趨勢圖"}, CATALOG)
        style = doc["theme"]["presentation"]
        self.assertEqual(style["cardStyle"], "pastel")
        self.assertGreater(len(set(style["cardPalette"])), 2)
        self.assertEqual(
            doc["bindings"]["prompt_chart_series"]["entityId"], "sensor.water"
        )
        self.assertEqual(nodes(doc)["prompt_history"]["shape"], "line")
        unavailable, warnings = compose(
            {"title": "家", "brief": "粉彩大時鐘與天氣預報"},
            {
                "sensor.water": CATALOG["sensor.water"],
            },
        )
        self.assertNotIn("prompt_forecast", nodes(unavailable))
        self.assertTrue(any("核准" in line for line in warnings))

    def test_named_compositions_and_live_opening_nodes(self):
        contacts = {
            "binary_sensor.front_door": {
                "label": "Front door",
                "fields": ["active"],
                "operations": [],
                "openingSensor": True,
            },
            "binary_sensor.side_window": {
                "label": "Side window",
                "fields": ["active"],
                "operations": [],
                "openingSensor": True,
            },
            "binary_sensor.lock_state": {
                "label": "Lock",
                "fields": ["active"],
                "operations": [],
            },
        }
        cases = [
            ("科技風漸層", "console"),
            ("淺色北歐風", "counter"),
            ("能源監控綠色系", "trends"),
            ("臥室睡眠深藍夜色", "rest"),
            ("水藍色浴室", "waterline"),
            ("玄關安防，門窗開啟清單", "watch"),
            ("兒童房粉彩", "mosaic"),
            ("辦公室專注白灰", "desk"),
            ("花園灌溉自然風", "garden"),
            ("全屋總覽，安防狀態", "rooms"),
        ]
        for prompt, layout in cases:
            with self.subTest(layout=layout):
                doc, _ = compose({"title": "Home", "brief": prompt}, contacts)
                config = doc["views"][0]["composition"]
                self.assertEqual(config["layout"], layout)
                if layout == "watch":
                    ids = {nodes(doc)[key]["bindingId"] for key in config["openingIds"]}
                    self.assertEqual(
                        {doc["bindings"][key]["entityId"] for key in ids},
                        {"binary_sensor.front_door", "binary_sensor.side_window"},
                    )
                    self.assertFalse(
                        set(config["statusIds"]) & set(config["openingIds"])
                    )
                    wrong = deepcopy(doc)
                    wrong["views"][0]["composition"]["openingIds"].append(
                        config["statusIds"][0]
                    )
                    with self.assertRaisesRegex(Problem, "approved opening"):
                        validate(wrong, contacts)
                self.assertNotIn("openingIds", config if layout != "watch" else {})

    def test_prototype_preserves_style_selection_scope_and_explicit_overrides(self):
        catalog = {
            **CATALOG,
            "sensor.bedroom": {
                "fields": ["value"],
                "operations": [],
                "label": "Bedroom",
                "unit": "°C",
            },
        }
        doc, _ = compose({"title": "Home", "brief": "全屋總覽，深色玻璃擬態"}, catalog)
        view = doc["views"][0]
        self.assertNotIn("prototype", view["composition"])
        saved_bindings = deepcopy(doc["bindings"])
        style = doc["theme"]["presentation"]
        style.update(
            defaults="content-fit",
            rhythm="tasks",
            equalHeight=True,
            controlColor="#CC55BB",
        )

        apply_composition(
            view, doc["theme"], doc["bindings"], brief="全屋總覽", catalog=catalog
        )
        self.assertEqual(view["composition"]["prototype"], "room-atlas")
        room_bindings = [
            nodes(doc)[key]["bindingId"] for key in view["composition"]["roomIds"]
        ]
        self.assertEqual(
            {doc["bindings"][key]["entityId"] for key in room_bindings},
            {"sensor.bedroom"},
        )
        validate(doc, catalog)

        apply_composition(
            view, doc["theme"], doc["bindings"], {"layout": "trends"}, catalog=catalog
        )
        self.assertEqual(view["composition"]["prototype"], "energy-report")
        style["rhythm"] = "summary"
        apply_composition(
            view, doc["theme"], doc["bindings"], {"layout": "trends"}, catalog=catalog
        )
        self.assertEqual(view["composition"]["prototype"], "meter-wall")
        apply_composition(
            view,
            doc["theme"],
            doc["bindings"],
            {"layout": "trends"},
            brief="dashboard_prototype=agenda-desk",
            catalog=catalog,
        )
        self.assertEqual(view["composition"]["prototype"], "agenda-desk")
        self.assertTrue(style["equalHeight"])
        self.assertEqual(style["controlColor"], "#CC55BB")
        self.assertEqual(doc["bindings"], saved_bindings)
        validate(doc, catalog)
        view["composition"]["prototype"] = "arbitrary"
        with self.assertRaisesRegex(Problem, "composition prototype"):
            validate(doc, catalog)

    def test_visual_direction_is_validated_separately_from_composition(self):
        doc, _ = compose({"title": "Home", "brief": "兒童房粉彩"}, CATALOG)
        view = doc["views"][0]
        self.assertNotIn("visual", view["composition"])
        doc["theme"]["presentation"].update(defaults="content-fit", rhythm="tasks")
        apply_composition(
            view,
            doc["theme"],
            doc["bindings"],
            brief="兒童房粉彩 dashboard_art=living-ribbon",
            catalog=CATALOG,
        )
        config = view["composition"]
        self.assertEqual(config["prototype"], "sticker-collage")
        self.assertEqual(config["visual"]["motif"], "soundwave")
        self.assertTrue(config["visual"]["motion"])
        config["visual"]["shape"] = "stationery"
        config["visual"]["motion"] = False
        validate(doc, CATALOG)
        bad = deepcopy(doc)
        bad["views"][0]["composition"]["visual"]["shape"] = "url(custom)"
        with self.assertRaisesRegex(Problem, "registered visual"):
            validate(bad, CATALOG)
        config["visual"].update(motif="paper-cut", motion=True)
        with self.assertRaisesRegex(Problem, "soundwave"):
            validate(doc, CATALOG)

    def test_bare_scenes_infer_distinct_layouts_and_supported_features(self):
        cases = (
            ("客廳", "console", "dark", "glass", "prompt_clock"),
            ("廚房", "counter", "light", "solid", "prompt_history"),
            ("能源", "trends", "light", "solid", "prompt_history"),
            ("兒童房", "mosaic", "light", "pastel", None),
        )
        for brief, layout, scheme, surface, feature in cases:
            with self.subTest(brief=brief):
                doc, _ = compose({"title": brief, "brief": brief}, CATALOG)
                validate(doc, CATALOG)
                theme = doc["theme"]
                self.assertEqual(theme["locale"], "zh-Hant")
                self.assertEqual(theme["colorScheme"], scheme)
                self.assertEqual(theme["presentation"]["cardStyle"], surface)
                self.assertEqual(theme["presentation"]["finish"], "layered")
                self.assertEqual(doc["views"][0]["composition"]["layout"], layout)
                if brief == "能源":
                    self.assertEqual(doc["views"][0]["composition"]["statusIds"], [])
                if feature:
                    self.assertIn(feature, nodes(doc))
                if feature == "prompt_history":
                    chart = nodes(doc)[feature]
                    self.assertTrue(chart["axisLabels"])
                    binding = doc["bindings"][chart["bindingId"]]
                    self.assertEqual(binding["window"], "rolling")
                    self.assertEqual(
                        binding["entityId"],
                        "sensor.energy" if brief == "能源" else "sensor.water",
                    )

        kitchen, warnings = compose(
            {"title": "廚房", "brief": "廚房"},
            {"sensor.energy": CATALOG["sensor.energy"]},
        )
        self.assertNotIn("prompt_history", nodes(kitchen))
        self.assertFalse(warnings)
        explicit, _ = compose({"title": "家", "brief": "客廳，淺色北歐。"}, CATALOG)
        self.assertEqual(explicit["theme"]["colorScheme"], "light")
        self.assertEqual(explicit["views"][0]["composition"]["layout"], "counter")

    def test_player_plan_keeps_seek_as_a_control_in_the_progress_slot(self):
        from custom_components.urdash.dashboard_composition import media_groups

        scope = {
            "media_player.study": {
                "label": "Study",
                "fields": ["state", "media_position", "media_duration", "media_title"],
                "operations": ["seek_media", "play_media"],
            }
        }
        doc, _ = compose({"title": "家", "brief": "客廳"}, scope)
        slots = {n["id"]: n for v in doc["views"] for n in v["root"]["children"]}
        players = media_groups(slots.values(), doc["bindings"], doc["actions"])
        self.assertEqual(len(players), 1)
        player = players[0]
        plan = {
            "views": [
                {
                    "id": "listen",
                    "title": "Listen",
                    "priority": 1,
                    "readings": [],
                    "controls": [player["play_media"]],
                }
            ],
            "unresolved": [],
        }
        complete_plan(plan, slots, players=players)
        self.assertIn(player["media_position"], plan["views"][0]["controls"])
        self.assertIn(player["media_duration"], plan["views"][0]["readings"])
        self.assertEqual(
            doc["actions"][slots[player["media_position"]]["actionId"]]["operation"],
            "seek_media",
        )

    def test_player_completion_and_projection_keep_authorized_players_separate(self):
        scope = {
            "media_player.living": {
                "label": "Living player",
                "fields": [
                    "state",
                    "media_title",
                    "media_duration",
                    "media_position",
                    "volume",
                ],
                "operations": ["play_media", "pause_media", "set_volume"],
                "controls": {"play_media": {}, "pause_media": {}, "set_volume": {}},
            },
            "media_player.denied": {
                "label": "Denied player",
                "fields": ["media_title"],
                "operations": [],
            },
        }
        doc, _ = compose({"title": "家", "brief": "客廳"}, scope)
        view = doc["views"][0]
        view["root"]["children"].extend(
            card for rest in doc["views"][1:] for card in rest["root"]["children"]
        )
        doc["views"] = [view]
        slots = {node["id"]: node for node in view["root"]["children"]}
        roles = {
            item["field"]: key
            for key, node in slots.items()
            if (item := doc["bindings"].get(node.get("bindingId")))
            and item["entityId"] == "media_player.living"
        } | {
            item["operation"]: key
            for key, node in slots.items()
            if (item := doc["actions"].get(node.get("actionId")))
        }
        plan = {
            "views": [
                {
                    "id": "scene",
                    "title": "客廳",
                    "priority": 1,
                    "readings": [],
                    "controls": [roles["play_media"]],
                }
            ],
            "unresolved": [],
        }
        complete_plan(plan, slots, players=[roles])
        self.assertIn(roles["pause_media"], plan["views"][0]["controls"])
        self.assertIn(roles["set_volume"], plan["views"][0]["controls"])
        self.assertIn(roles["media_duration"], plan["views"][0]["readings"])
        self.assertIn(roles["media_position"], plan["views"][0]["readings"])
        record = {
            "owner": "owner",
            "viewers": ["viewer"],
            "published": "r",
            "revisions": {"r": {"document": doc}},
            "scope": list(scope),
        }
        caps = dict(scope["media_player.living"])
        caps["controls"] = {"play_media": {}, "set_volume": {}}
        with (
            patch(
                "custom_components.urdash.projection.catalog",
                return_value={"media_player.living": caps},
            ),
            patch(
                "custom_components.urdash.projection.permitted",
                side_effect=lambda _, entity, _policy: entity == "media_player.living",
            ),
            patch(
                "custom_components.urdash.projection.reading",
                return_value={"status": "ready", "value": 5},
            ),
            patch(
                "custom_components.urdash.projection.action_ready", return_value=True
            ),
        ):
            snapshot, _ = project_view(
                None,
                {"p": record},
                "p",
                SimpleNamespace(id="viewer", is_active=True),
                False,
            )
        groups = snapshot["document"]["views"][0]["composition"]["mediaGroups"]
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0]["media_title"], roles["media_title"])
        self.assertEqual(groups[0]["play_media"], roles["play_media"])
        self.assertNotIn("pause_media", groups[0])
        self.assertNotIn("media_player.", repr(groups))
        self.assertNotIn("mediaGroups", view["composition"])

    async def test_unstyled_live_brief_can_select_a_full_treatment(self):
        class Provider:
            provenance = "openai:test"

            async def propose(self, name, instructions, context, schema):
                if name == "urdash_plan":
                    assert context["brief"] == "即時資訊 dashboard_layout=auto"
                    return {
                        "views": [
                            {
                                "id": "metrics",
                                "title": "資源讀值",
                                "priority": 1,
                                "readings": [
                                    slot["id"]
                                    for slot in context["slots"]
                                    if slot["kind"] == "value"
                                ],
                                "controls": [],
                            }
                        ],
                        "unresolved": [],
                    }
                assert "dayGlass" in context["treatments"]
                assert "trends" in context["dashboardLayouts"]
                group = context["plan"]["views"][0]
                return {
                    "theme": {
                        "accentColor": "#16728D",
                        "density": "compact",
                        "secondaryColor": None,
                        "treatment": "dayGlass",
                    },
                    "views": [
                        {
                            "id": "metrics",
                            "columns": {"phone": 1, "tablet": 2, "desktop": 3},
                            "gap": "small",
                            "order": group["readings"],
                        }
                    ],
                    "compositions": [
                        {
                            "viewId": "metrics",
                            "layout": "trends",
                            "heroId": group["readings"][0],
                            "featureId": None,
                            "statusIds": [],
                        }
                    ],
                    "localizedLabels": [],
                }

        catalog = {key: CATALOG[key] for key in ("sensor.water", "sensor.energy")}
        doc, _, _, _ = await generate(
            Provider(),
            {"title": "家", "brief": "即時資訊 dashboard_layout=auto"},
            catalog,
            {},
        )
        theme = doc["theme"]
        self.assertEqual(theme["colorScheme"], "light")
        self.assertEqual(theme["presentation"]["cardStyle"], "glass")
        self.assertEqual(theme["presentation"]["canvas"]["type"], "linear")
        self.assertEqual(doc["views"][0]["composition"]["layout"], "trends")
        self.assertEqual(
            {binding["entityId"] for binding in doc["bindings"].values()},
            catalog.keys(),
        )

    async def test_live_generator_keeps_required_slots_despite_omissions(self):
        class Provider:
            provenance = "openai:test"

            async def propose(self, name, instructions, context, schema):
                for phrase in (
                    "Art direction",
                    "nested surface",
                    "focal point",
                    "Traditional",
                ):
                    assert phrase in instructions
                brief = context["designBrief"]
                assert "Selected Design brief:" in instructions
                assert "circuit trace field" in instructions
                assert "No white inner panels" in instructions
                assert set(brief["description"]) == {
                    "composition",
                    "motif",
                    "shape",
                    "typography",
                    "material",
                    "palette",
                    "anchor",
                    "avoid",
                }
                assert brief["expected"]["palette"]["scheme"] == "dark"
                if name == "urdash_plan":
                    assert context["appearance"]["cardStyle"] == "glass"
                    history = next(
                        slot
                        for slot in context["slots"]
                        if slot["id"] == "prompt_history"
                    )
                    assert (history["shape"], history["window"]) == ("bars", "localDay")
                    reading = next(
                        slot["id"]
                        for slot in context["slots"]
                        if slot.get("field") == "condition" and slot["kind"] == "value"
                    )
                    return {
                        "views": [
                            {
                                "id": "home",
                                "title": "Overview",
                                "priority": 1,
                                "readings": [reading],
                                "controls": [],
                            }
                        ],
                        "unresolved": [],
                    }
                self.assert_plan(context)
                result = {key: [] for key in schema["properties"]}
                result["designPlan"] = deepcopy(brief["expected"])
                if "repair" not in context:
                    result["designPlan"]["motif"] = "paper-cut"
                group = context["plan"]["views"][0]
                result["theme"] = {
                    "accentColor": "#A63270",
                    "density": "comfortable",
                    "secondaryColor": None,
                }
                result["views"] = [
                    {
                        "id": "home",
                        "columns": {"phone": 1, "tablet": 2, "desktop": 3},
                        "gap": "medium",
                        "order": list(reversed(group["readings"])),
                    }
                ]
                result["compositions"] = [
                    {
                        "viewId": "home",
                        "heroId": "prompt_forecast",
                        "featureId": "prompt_forecast",
                        "statusIds": [group["readings"][1], "missing"],
                    }
                ]
                result["localizedLabels"] = [
                    {"target": group["readings"][1], "label": "目前天氣"},
                    {"target": "prompt_history", "label": "無法提供長條圖"},
                ]
                return result

            @staticmethod
            def assert_plan(context):
                assert context["appearance"]["cardStyle"] == "glass"
                roles = context["compositionCandidates"]["home"]
                assert "prompt_clock" in roles["heroId"]
                assert "prompt_forecast" in roles["featureId"]
                assert {"prompt_clock", "prompt_history", "prompt_forecast"} <= set(
                    context["plan"]["views"][0]["readings"]
                )

        repaired = []
        doc, _, plan, provenance = await generate(
            Provider(),
            {"title": "家", "brief": BRIEF + " dashboard_art=instrument-deck"},
            CATALOG,
            {},
            lambda: repaired.append(True),
        )
        self.assertEqual(provenance, "openai:test")
        self.assertEqual(repaired, [True])
        audit = plan["designAudit"]
        self.assertEqual(audit["response"], audit["request"]["expected"])
        self.assertIn("repairInputSHA256", audit["stages"]["urdash_layout"])
        self.assertEqual(len(audit["stages"]["urdash_plan"]["inputSHA256"]), 64)
        config = doc["views"][0]["composition"]
        self.assertEqual(
            (config["prototype"], config["visual"]["intensity"]),
            ("instrument-deck", "expressive"),
        )
        self.assertEqual(config["visual"]["motif"], audit["response"]["motif"])
        self.assertEqual(doc["views"][0]["root"]["children"][0]["id"], "prompt_clock")
        cards = nodes(doc)
        composition = doc["views"][0]["composition"]
        self.assertEqual(composition["heroId"], "prompt_clock")
        self.assertEqual(composition["featureId"], "prompt_history")
        self.assertEqual(len(composition["statusIds"]), 1)
        self.assertEqual(cards["prompt_history"]["shape"], "bars")
        self.assertEqual(cards["prompt_history"]["label"], "今日用電長條圖")
        self.assertTrue(any(card.get("label") == "目前天氣" for card in cards.values()))
        for key in ("prompt_clock", "prompt_history", "prompt_forecast"):
            self.assertEqual(
                cards[key]["responsive"]["desktop"]["placement"]["columns"], 3
            )
