"""Owner edits through the same immutable draft store and generation jobs as HA."""

import asyncio
import json
import unittest
from copy import deepcopy
from unittest.mock import AsyncMock

from test_contract import CATALOG, PROJECT
from test_live_generation import ProviderStub, change, proposed_edit

from custom_components.urdash.contract import Problem
from custom_components.urdash.icon_catalog import DISPLAY_ICONS
from custom_components.urdash.jobs import GenerationJobs
from custom_components.urdash.manual import carry, fields
from custom_components.urdash.projects import Projects
from custom_components.urdash.transfer import encode_bundle, parse_import


def catalog(scope):
    return {key: CATALOG[key] for key in scope}


def update(key, value, protect=True):
    return {"field": key, "value": value, "protect": protect}


class ManualTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.persist = AsyncMock()
        self.db = Projects({}, self.persist)
        self.pid = (
            await self.db.create(
                "o", PROJECT["title"], PROJECT["brief"] + " Add icons.", CATALOG
            )
        )["projectId"]
        self.jobs = GenerationJobs(self.db, None, asyncio.create_task)
        job = await self.jobs.start(self.pid, "o", {"expectedVersion": 1}, catalog)
        await self.jobs.tasks[job["jobId"]]
        self.original = self.current
        self.rid = self.original["id"]
        await self.db.publish(self.pid, "o", 2, self.rid, "publish", catalog)
        self.node = self.original["document"]["views"][1]["root"]["children"][0]["id"]
        self.key = "node.lighting." + self.node + "."
        self.label = self.key + "label"
        self.icon = self.key + "bundledIcon"
        self.edits = [update(self.label, "閱讀燈"), update(self.icon, "sofa")]

    @property
    def project(self):
        return self.db.records[self.pid]

    @property
    def current(self):
        return self.project["revisions"][self.project["draft"]]

    def edit(self, changes=None, *, revision=None, version=3, op="op", actor="o"):
        return self.db.manual_edit(
            self.pid,
            actor,
            version,
            revision or self.rid,
            op,
            self.edits if changes is None else changes,
            catalog,
        )

    async def test_icon_geometry_locked_and_released_individually(self):
        offset, scale = self.key + "iconOffset", self.key + "iconScale"
        await self.edit([update(offset, {"x": 5, "y": -8}), update(scale, 115)])
        base = self.current
        self.assertEqual(set(base["protected"]), {offset, scale})
        self.assertEqual(self.project["published"], self.rid)
        self.jobs.provider = ProviderStub(
            proposed_edit(
                changes=[
                    change(
                        "node:" + self.node, iconScale=85, iconOffset={"x": 1, "y": 1}
                    )
                ]
            )
        )
        job = await self.jobs.start(
            self.pid,
            "o",
            {
                "brief": "縮小圖示，向右下移動",
                "baseRevisionId": base["id"],
                "expectedVersion": 4,
                "release": [scale],
            },
            catalog,
        )
        await self.jobs.tasks[job["jobId"]]
        self.assertEqual(self.current["protected"], [offset])
        lamp = self.current["document"]["views"][1]["root"]["children"][0]
        self.assertEqual(lamp["iconOffset"], {"x": 5, "y": -8})
        self.assertEqual(lamp["iconScale"], 85)
        self.assertEqual(self.project["published"], self.rid)

    async def test_icon_placement_export_keeps_geometry_without_private_locks(self):
        await self.edit(
            [
                update(self.key + "iconScale", 115),
                update(self.key + "iconOffset", {"x": -8, "y": 5}),
            ]
        )
        source = self.current["document"]
        exported = json.loads(encode_bundle(self.project, source, None))
        scope, bundle = parse_import(
            json.dumps({"scope": self.project["scope"], "bundle": exported})
        )
        result = await self.db.import_draft(
            "new-owner",
            bundle["document"],
            scope,
            {},
            catalog,
            AsyncMock(),
            AsyncMock(),
        )
        imported = self.db.records[result["projectId"]]
        revision = imported["revisions"][imported["draft"]]
        self.assertEqual(revision["document"], source)
        self.assertFalse(revision.get("protected"))
        self.assertFalse(imported.get("published"))

    async def test_icon_geometry_validation_and_reset(self):
        for prop, values in [
            ("iconScale", [83, 116, True, "115%", 115.0]),
            (
                "iconOffset",
                [
                    {"x": 9, "y": 0},
                    {"x": -8, "y": False},
                    {"x": 1},
                    {"x": 1, "y": 0, "z": 1},
                    "translate(1px)",
                    0,
                ],
            ),
        ]:
            for value in values:
                with self.assertRaises(Problem):
                    await self.edit([*self.edits, update(self.key + prop, value)])
                self.assertEqual(self.current, self.original)
        await self.edit([update(self.key + "iconScale", 85)])
        await self.edit(
            [update(self.key + "iconScale", 100, False)],
            revision=self.current["id"],
            version=4,
            op="reset",
        )
        self.assertEqual(self.original["document"], self.current["document"])
        self.assertFalse(self.current.get("protected"))

    async def test_snapshot_replay_checkout_and_restore(self):
        original = deepcopy(self.original)
        result = await self.edit(
            [
                *self.edits,
                update("view.lighting.title", "光"),
                update("node.overview.readings.text", "室內"),
                update("document.title", "我的家"),
            ]
        )
        self.assertEqual(self.current["parent"], self.rid)
        self.assertEqual(self.current["provenance"], "manual")
        self.assertEqual(len(self.current["protected"]), 5)
        self.assertEqual(self.project["published"], self.rid)
        self.assertEqual(self.project["revisions"][self.rid], original)
        self.assertEqual(len(DISPLAY_ICONS), 246)
        for key in ("bindings", "actions", "theme"):
            self.assertEqual(self.current["document"][key], original["document"][key])
        await self.db.publish(self.pid, "o", 4, result["revisionId"], "p2", catalog)
        await self.db.checkout(self.pid, "o", 5, self.rid)
        self.assertEqual(self.project["published"], result["revisionId"])
        await self.db.publish(self.pid, "o", 6, self.rid, "p3", catalog, kind="restore")
        self.assertEqual(self.project["published"], self.rid)

    async def test_duplicate_replay_stale_and_storage_failure(self):
        self.persist.side_effect = OSError()
        with self.assertRaises(OSError):
            await self.edit()
        self.assertEqual(self.current, self.original)
        self.persist.side_effect = None
        result = await self.edit()
        count = self.persist.call_count
        self.assertEqual(await self.edit(), result)
        self.assertEqual(self.persist.call_count, count)
        with self.assertRaises(Problem) as error:
            await self.edit(self.edits[:1])
        self.assertEqual(error.exception.code, "operation_conflict")
        with self.assertRaises(Problem) as error:
            await self.edit(op="else")
        self.assertEqual(error.exception.code, "stale_revision")

    async def test_reject_entire_batch_and_viewer(self):
        for item in [
            update(self.key + "actionId", "abc"),
            update(self.icon, "external"),
            update(self.icon, " "),
            update("document.title", " "),
            update(self.label, "duplicate"),
            update("view.overview.title", "字" * 161),
        ]:
            with self.assertRaises(Problem):
                await self.edit([self.edits[0], item])
            self.assertEqual(self.current, self.original)
        await self.db.share(self.pid, "o", 3, ["v"])
        with self.assertRaises(Problem) as error:
            await self.edit(actor="v", version=4)
        self.assertEqual(error.exception.code, "forbidden")
        await self.db.update(self.pid, "o", 4, {"scope": ["light.relay"]}, catalog)
        with self.assertRaises(Problem):
            await self.edit(version=5)
        self.assertEqual(self.current, self.original)

    async def test_semantic_target_must_match_and_release_is_per_field(self):
        await self.edit()
        candidate = deepcopy(self.current["document"])
        node = candidate["views"][1]["root"]["children"][0]
        candidate["bindings"][node["bindingId"]]["entityId"] = "light.relay"
        node["label"] = "另一盞燈"
        doc, locks, notes = carry(self.current, candidate, CATALOG, [])
        self.assertEqual(doc, candidate)
        self.assertFalse(locks)
        self.assertEqual(notes[0]["code"], "manual_unmatched")
        node["id"] = "another_node"
        self.assertFalse(carry(self.current, candidate, CATALOG, [])[1])
        self.assertNotIn(self.label, fields(self.current["document"], {}))
        await self.edit(
            [update(self.label, "閱讀燈", False)],
            revision=self.current["id"],
            version=4,
            op="unlock",
        )
        self.assertEqual(self.current["protected"], [self.icon])

    async def test_provider_release_only_changed_and_locked_conflict_no_commit(self):
        await self.edit()
        base = self.current
        for release in ([], [self.icon], [self.label]):
            stub = ProviderStub(
                proposed_edit(changes=[change("node:" + self.node, label="新名稱")])
            )
            self.jobs.provider = stub
            job = await self.jobs.start(
                self.pid,
                "o",
                {
                    "brief": "改名字",
                    "baseRevisionId": base["id"],
                    "release": release,
                    "expectedVersion": 4,
                },
                catalog,
            )
            await self.jobs.tasks[job["jobId"]]
            self.assertNotIn("protected", stub.calls[0][1])
            if self.label not in release:
                self.assertEqual(self.current, base)
                self.assertEqual(
                    self.project["job"]["diagnostic"]["code"], "manual_protected"
                )
        self.assertEqual(self.current["protected"], [self.icon])
        self.assertEqual(
            self.current["document"]["views"][1]["root"]["children"][0]["label"],
            "新名稱",
        )
        self.assertEqual(self.project["published"], self.rid)

    async def test_provider_keeps_protected_icon_while_changing_theme(self):
        await self.edit()
        self.jobs.provider = ProviderStub(
            proposed_edit(
                theme={"accentColor": "#112233", "density": None},
                changes=[change("node:" + self.node, bundledIcon="play")],
            )
        )
        job = await self.jobs.start(
            self.pid,
            "o",
            {
                "brief": "改色和圖示",
                "baseRevisionId": self.current["id"],
                "expectedVersion": 4,
            },
            catalog,
        )
        await self.jobs.tasks[job["jobId"]]
        self.assertEqual(self.current["document"]["theme"]["accentColor"], "#112233")
        self.assertEqual(
            self.current["document"]["views"][1]["root"]["children"][0]["bundledIcon"],
            "sofa",
        )
        self.assertEqual(self.current["diagnostics"][-1]["code"], "manual_retained")
