"""A redraw cannot commit a revision, change device bindings or bypass ownership."""

import asyncio
import unittest
from copy import deepcopy
from unittest.mock import AsyncMock

from test_page_design import MARK, Illustrator
from test_prompt_presentation import CATALOG

from custom_components.urdash.contract import Problem, validate
from custom_components.urdash.covers import cover_design
from custom_components.urdash.jobs import GenerationJobs
from custom_components.urdash.live_generation import generate
from custom_components.urdash.manual import carry
from custom_components.urdash.projects import Projects, add_draft


class IllustrationTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.db = Projects({}, AsyncMock())
        self.pid = (
            await self.db.create("owner", "Home", "客廳，蝕刻玻璃與雪晶", CATALOG)
        )["projectId"]
        self.provider = Illustrator()
        project = self.project
        doc, _, plan, _ = await generate(self.provider, project, CATALOG, {})
        self.original = deepcopy(doc)
        self.view = doc["views"][0]["id"]
        self.prefix = f"view.{self.view}."
        self.rid = add_draft(project, doc, plan=plan, provenance="openai")["revisionId"]
        project.update(viewers=["reader"], published=self.rid)
        self.provider.propose = AsyncMock(
            return_value={"banner": [dict(MARK, stroke="ink")], "ornament": [MARK]}
        )
        self.jobs = GenerationJobs(self.db, self.provider, asyncio.create_task)
        self.request = {
            "expectedVersion": 2,
            "viewId": self.view,
            "baseRevisionId": self.rid,
        }

    @property
    def project(self):
        return self.db.records[self.pid]

    async def redraw(self, actor="owner", **kw):
        return await self.jobs.illustrate(self.pid, actor, {**self.request, **kw})

    async def test_candidate_only_then_explicit_commit_and_individual_locks(self):
        before = deepcopy(self.project)
        art = (await self.redraw())["art"]
        self.assertEqual(before, self.project)
        name, _, context, _ = self.provider.propose.await_args.args
        self.assertEqual(name, "urdash_illustration")
        self.assertIn("蝕刻", context["brief"])
        self.assertEqual(context["direction"]["illustration"], "雪晶")
        self.assertNotIn("sensor.", str(context))
        changes = [
            {"field": self.prefix + k, "value": v, "protect": True}
            for k, v in {
                "headerArt": art,
                "hideTitle": True,
                "hideIllustration": True,
                "title": "Home",
            }.items()
        ]
        await self.db.manual_edit(
            self.pid, "owner", 2, self.rid, "save", changes, lambda scope: CATALOG
        )
        draft = self.project["revisions"][self.project["draft"]]
        self.assertEqual(self.project["published"], self.rid)
        for item in ("bindings", "actions"):
            self.assertEqual(draft["document"][item], self.original[item])
        self.assertNotIn(
            "banner", cover_design(draft["document"], CATALOG.__contains__)
        )
        self.assertEqual(self.project["revisions"][self.rid]["document"], self.original)
        revised, locks, _ = carry(
            draft, self.original, CATALOG, [self.prefix + "hideIllustration"]
        )
        self.assertNotIn("hideIllustration", revised["views"][0])
        self.assertTrue(revised["views"][0]["hideTitle"])
        self.assertEqual(
            cover_design(revised, CATALOG.__contains__)["banner"], art["banner"]
        )
        self.assertEqual(len(locks), 3)

    async def test_bad_art_unchanged_failure_and_restricted_actor(self):
        original = deepcopy(self.project)
        for kw in ({"actor": "reader"}, {"viewId": "other"}, {"expectedVersion": 1}):
            with self.assertRaises(Problem):
                await self.redraw(**kw)
        self.provider.propose.assert_not_called()
        for mark in (
            dict(MARK, src="https://invalid.example"),
            dict(MARK, shape="script"),
            dict(MARK, copies=70),
            dict(MARK, points=[600, 500, 800, 900]),
            dict(MARK, animated=True),
        ):
            self.provider.propose.return_value = {"banner": [mark], "ornament": [MARK]}
            with self.assertRaises(Problem):
                await self.redraw()
        self.provider.propose.side_effect = TimeoutError()
        with self.assertRaisesRegex(Problem, "generation_timeout"):
            await self.redraw()
        self.assertEqual(self.project, original)
        self.assertFalse(self.jobs.illustrating)
        for prop, value in (
            ("hideIllustration", 1),
            ("hideTitle", "yes"),
            ("headerArt", {"banner": []}),
        ):
            invalid = deepcopy(self.original)
            invalid["views"][0][prop] = value
            with self.assertRaises(Problem):
                validate(invalid, CATALOG)

    async def test_duplicate_and_stale_result_rejected(self):
        waiting = asyncio.Event()
        finish = asyncio.Event()

        async def slow(*args):
            waiting.set()
            await finish.wait()
            return {"banner": [MARK], "ornament": [MARK]}

        self.provider.propose.side_effect = slow
        task = asyncio.create_task(self.redraw())
        await waiting.wait()
        with self.assertRaisesRegex(Problem, "operation_conflict"):
            await self.redraw()
        self.project["version"] += 1
        finish.set()
        with self.assertRaises(Problem) as error:
            await task
        self.assertEqual(error.exception.code, "stale_revision")
        self.assertEqual(self.project["draft"], self.rid)
        self.assertFalse(self.jobs.illustrating)
