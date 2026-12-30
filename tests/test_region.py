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

    async def ask(self, key=None, pending=None, actor="owner"):
        return await self.jobs.refine_region(
            self.pid,
            actor,
            {
                "expectedVersion": 2,
                "baseRevisionId": self.rid,
                "pending": pending or [],
                "field": key or self.rain,
                "instruction": "只改選取區",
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
