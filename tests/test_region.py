"""A prompt is authorized against exactly one region and never writes a project."""

import asyncio
import unittest
from copy import deepcopy
from unittest.mock import AsyncMock

from test_manual import update
from test_weather_cards import WEATHER

from custom_components.urdash.contract import Problem
from custom_components.urdash.generation import compose
from custom_components.urdash.jobs import GenerationJobs
from custom_components.urdash.manual import carry
from custom_components.urdash.projects import Projects, add_draft


class RegionTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.caps = {"weather.home": dict(WEATHER, forecastPeriods=["daily", "hourly"])}
        self.db = Projects({}, AsyncMock())
        brief = "雨夜天氣卡，每日與逐時預報，顯示降水量。"
        self.pid = (await self.db.create("owner", "Home", brief, self.caps))[
            "projectId"
        ]
        self.project = self.db.records[self.pid]
        doc, _ = compose(self.project, self.caps)
        self.rid = add_draft(self.project, doc, provenance="fixture")["revisionId"]
        self.project.update(viewers=["viewer"], published=self.rid)
        self.doc = doc
        view = doc["views"][0]
        self.title = f"view.{view['id']}.title"
        self.zone = f"node.{view['id']}." + view["weather"]["forecastId"] + "."
        self.rain = self.zone + "rainLabelMode"
        self.wind = self.zone + "windLabelMode"
        self.jobs = GenerationJobs(self.db, AsyncMock(), asyncio.create_task)
        self.model = self.jobs.provider.propose
        self.answer = {"rainLabelMode": "icon"}
        self.model.side_effect = self.respond

    def respond(self, name, prompt, context, schema):
        self.assertEqual(name, "urdash_region")
        self.assertNotIn("weather.home", str(context))
        self.assertNotIn("bindings", str(context))
        self.assertFalse(schema["additionalProperties"])
        return {**dict.fromkeys(schema["properties"]), **self.answer}

    async def ask(
        self, key=None, pending=None, actor="owner", instruction="只改選取區"
    ):
        return await self.jobs.refine_region(
            self.pid,
            actor,
            {
                "expectedVersion": 2,
                "baseRevisionId": self.rid,
                "pending": pending or [],
                "field": key or self.rain,
                "instruction": instruction,
            },
            lambda _: self.caps,
        )

    async def test_daily_only_pending_unchanged_publish_separate(self):
        before = deepcopy(self.project)
        pending = [
            update(self.wind, "both", False),
            update(self.title, "保留的手動文字"),
        ]
        result = await self.ask(pending=pending)
        self.assertEqual(result["changes"], [update(self.rain, "icon")])
        self.assertEqual(self.project, before)
        self.assertNotIn("windLabelMode", self.model.await_args.args[-1]["properties"])
        self.assertNotIn("保留的手動文字", str(self.model.await_args))
        saved = await self.db.manual_edit(
            self.pid,
            "owner",
            2,
            self.rid,
            "save",
            pending + result["changes"],
            lambda _: self.caps,
        )
        project = self.db.records[self.pid]
        self.assertEqual(project["published"], self.rid)
        draft = project["revisions"][saved["revisionId"]]
        expected = deepcopy(self.doc)
        view = expected["views"][0]
        view["title"] = "保留的手動文字"
        target = next(
            n
            for n in view["root"]["children"]
            if n["id"] == view["weather"]["forecastId"]
        )
        target.update(rainLabelMode="icon", windLabelMode="both")
        self.assertEqual(draft["document"], expected)
        self.assertCountEqual(draft["protected"], [self.title, self.rain])

    async def test_title_scale_in_one_proposal_locks_separately(self):
        self.answer = {"titleScale": 115, "title": "窗外"}
        changes = (await self.ask(self.title))["changes"]
        self.assertCountEqual(
            changes, [update(self.title + "Scale", 115), update(self.title, "窗外")]
        )
        saved = await self.db.manual_edit(
            self.pid, "owner", 2, self.rid, "save", changes, lambda _: self.caps
        )
        draft = self.db.records[self.pid]["revisions"][saved["revisionId"]]
        after, locked, _ = carry(draft, self.doc, self.caps, [self.title])
        self.assertEqual(locked, [self.title + "Scale"])
        self.assertEqual(after["views"][0]["titleScale"], 115)
        self.assertEqual(after["views"][0]["title"], self.doc["views"][0]["title"])

    async def test_no_partial_results_or_protected_overwrites(self):
        before = deepcopy(self.project)
        for extra in (
            "bindingId",
            "title",
            "other.rainLabelMode",
            "actions",
            "cardOrder",
        ):
            self.answer = {"rainLabelMode": "icon", extra: "bad"}
            with self.subTest(extra=extra), self.assertRaises(Problem) as error:
                await self.ask()
            self.assertEqual(error.exception.code, "region_scope")
        self.answer = {"rainLabelMode": "icon"}
        with self.assertRaises(Problem) as error:
            await self.ask(pending=[update(self.rain, "both")])
        self.assertEqual(error.exception.code, "region_scope")
        for bad in ("hidden", 1, {}, None):
            self.answer = {"rainLabelMode": bad}
            with self.assertRaises(Problem):
                await self.ask()
        self.assertEqual(self.project, before)

    async def test_denied_before_and_after_call(self):
        with self.assertRaises(Problem) as error:
            await self.ask(actor="viewer")
        self.assertEqual(error.exception.code, "forbidden")
        with self.assertRaises(Problem):
            await self.ask("node.other.bad.bindingId")
        self.model.assert_not_awaited()

        def revoke(*args):
            self.caps.clear()
            return self.respond(*args)

        self.model.side_effect = revoke
        with self.assertRaises(Problem):
            await self.ask()
        self.assertFalse(self.jobs.illustrating)
        self.assertEqual(self.project["draft"], self.rid)

    async def test_outdated_result_and_outage_are_discarded(self):
        self.model.side_effect = OSError()
        with self.assertRaises(Problem) as error:
            await self.ask()
        self.assertEqual(error.exception.code, "generation_failed")

        def advance(*args):
            self.project["version"] += 1
            return self.respond(*args)

        self.model.side_effect = advance
        with self.assertRaises(Problem) as error:
            await self.ask()
        self.assertEqual(error.exception.code, "stale_revision")
        self.assertFalse(self.jobs.illustrating)
        self.assertEqual(self.project["draft"], self.rid)

    async def test_forecast_sentence_recovers_missing_model_fields_and_round_trips(
        self,
    ):
        self.answer = {}
        text = "預報改成五天預報，精簡顯示內容，只需要預報天氣 高低溫與降雨量"
        before = deepcopy(self.project)
        changes = (await self.ask(instruction=text))["changes"]
        self.assertEqual(self.project, before)
        _, _, context, schema = self.model.await_args.args
        self.assertEqual(context["instruction"], text)
        self.assertEqual(context["current"]["forecastDays"], 3)
        self.assertEqual(context["period"], "daily")
        self.assertNotIn("forecastSlots", schema["properties"])
        props = {
            "forecastDays": 5,
            "forecastDensity": "compact",
            "forecastFields": ["condition", "temperature", "low", "rain"],
        }
        locks = [self.zone + k for k in props]
        self.assertCountEqual(
            changes, [update(self.zone + k, v) for k, v in props.items()]
        )
        result = await self.db.manual_edit(
            self.pid, "owner", 2, self.rid, "days", changes, lambda _: self.caps
        )
        p = self.db.records[self.pid]
        self.assertEqual(p["published"], self.rid)
        draft = p["revisions"][result["revisionId"]]
        self.assertCountEqual(draft["protected"], locks)
        expected = deepcopy(self.doc)
        view = expected["views"][0]
        daily = next(
            n
            for n in view["root"]["children"]
            if n["id"] == view["weather"]["forecastId"]
        )
        daily.update(props)
        self.assertEqual(draft["document"], expected)
        carried, protected, _ = carry(
            draft, self.doc, self.caps, [self.zone + "forecastDensity"]
        )
        self.assertEqual(set(protected), set(locks) - {self.zone + "forecastDensity"})
        daily.pop("forecastDensity")
        self.assertEqual(carried, expected)

    async def test_hourly_fields_and_period_cannot_cross_regions(self):
        hourly = "node.overview." + self.doc["views"][0]["weather"]["hourlyId"] + "."
        self.answer = {
            "forecastSlots": 9,
            "forecastFields": ["rain", "wind", "temperature"],
        }
        changes = (
            await self.ask(
                hourly + "forecastFields", instruction="下九筆顯示風速、雨量與氣溫"
            )
        )["changes"]
        self.assertEqual(len(changes), 2)
        self.assertTrue(all(row["field"].startswith(hourly) for row in changes))
        self.assertNotIn("forecastDays", self.model.await_args.args[3]["properties"])
        for bad in (
            {"forecastDays": 5},
            {"forecastFields": ["low"]},
            {"forecastSlots": 49},
            {"forecastFields": ["temperature", "humidity"]},
        ):
            self.answer = bad
            with self.assertRaises(Problem):
                await self.ask(hourly + "forecastFields")
        self.answer = {}
        with self.assertRaisesRegex(Problem, "分時預報"):
            await self.ask(hourly + "forecastSlots", instruction="改成五天")

    async def test_forecast_refuses_partial_or_invalid_and_explains(self):
        before = deepcopy(self.project)
        for bad, word in [
            ({"forecastDays": 15}, "14"),
            ({"forecastDays": 0}, "14"),
            ({"forecastFields": []}, "風速"),
            ({"forecastFields": ["rain", "rain"]}, "風速"),
            ({"forecastFields": ["humidity"]}, "風速"),
            ({"forecastDensity": "verbose"}, "詳細"),
            ({"limitation": "measurement"}, "例如"),
            ({"limitation": "scope"}, "資料來源"),
            ({"forecastDays": 5, "bindingId": "other"}, "拒絕"),
        ]:
            self.answer = bad
            with self.subTest(bad=bad), self.assertRaisesRegex(Problem, word):
                await self.ask(instruction="改成五天")
        self.answer = {}
        self.answer = {"forecastDays": 5}
        with self.assertRaisesRegex(Problem, "紫外線"):
            await self.ask(instruction="顯示 5 天並加上紫外線")
        self.answer = {}
        for phrase in ("改成十五天", "改成20日", "顯示 0 天"):
            with self.assertRaisesRegex(Problem, "1 至 14 天"):
                await self.ask(instruction=phrase)
        with self.assertRaisesRegex(Problem, "保護"):
            await self.ask(
                instruction="精簡並改為五天",
                pending=[update(self.zone + "forecastDays", 4, False)],
            )
        self.assertEqual(self.project, before)
