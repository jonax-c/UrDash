import asyncio
import unittest
from time import time
from unittest.mock import AsyncMock

from test_contract import CATALOG, PROJECT, compose

from custom_components.urdash.contract import Problem
from custom_components.urdash.projects import Projects


class ProjectTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.save = AsyncMock()
        self.db = Projects({}, self.save)
        self.pid = (
            await self.db.create("owner", "Kitchen", "Show lighting", list(CATALOG))
        )["projectId"]
        self.doc, notes = compose(PROJECT, CATALOG)
        job, _ = await self.db.start_job(self.pid, "owner", 1, None, time() + 120)
        await self.db.transition_job(self.pid, "owner", job["jobId"], "running")
        self.rid = (await self.save_draft(job["jobId"], notes))["revisionId"]

    async def save_draft(self, job_id, notes=()):
        return await self.db.save_draft(
            self.pid,
            "owner",
            job_id,
            self.doc,
            list(notes),
            None,
            "test",
            lambda scope: CATALOG,
        )

    def publish(self, op, actor="owner", version=2):
        return self.db.publish(
            self.pid, actor, version, self.rid, op, lambda scope: CATALOG
        )

    async def test_concurrent_publication_idempotency(self):
        results = await asyncio.gather(
            self.publish("one"), self.publish("two"), return_exceptions=True
        )
        winner, loser = results
        self.assertEqual(loser.code, "stale_revision")
        self.assertEqual(await self.publish("one"), winner)
        with self.assertRaises(Problem) as failure:
            await self.publish("one", version=3)
        self.assertEqual(failure.exception.code, "operation_conflict")
        self.assertEqual(len(self.db.records[self.pid]["publications"]), 1)

    async def test_failed_storage_keeps_previous(self):
        await self.publish("one")
        before = self.db.records
        self.save.side_effect = OSError("disk full")
        with self.assertRaises(OSError):
            await self.publish("two", version=3)
        self.assertIs(before, self.db.records)

    async def test_canceled_and_stale_jobs(self):
        canceled, _ = await self.db.start_job(
            self.pid, "owner", 2, self.rid, time() + 120
        )
        await self.db.transition_job(self.pid, "owner", canceled["jobId"], "canceled")
        with self.assertRaisesRegex(Problem, "canceled"):
            await self.save_draft(canceled["jobId"])
        stale, _ = await self.db.start_job(self.pid, "owner", 2, self.rid, time() + 120)
        await self.db.transition_job(self.pid, "owner", stale["jobId"], "running")
        await self.publish("advance")
        with self.assertRaises(Problem) as failure:
            await self.save_draft(stale["jobId"])
        self.assertEqual(failure.exception.code, "stale_revision")
        self.assertEqual(self.db.records[self.pid]["draft"], self.rid)
        self.assertEqual(len(self.db.records[self.pid]["revisions"]), 1)

    async def test_revalidate_on_publish(self):
        with self.assertRaises(Problem):
            await self.db.publish(self.pid, "owner", 2, self.rid, "x", lambda _: {})
        self.assertIsNone(self.db.records[self.pid]["published"])

    async def test_viewer_cannot_publish(self):
        await self.publish("one")
        await self.db.share(self.pid, "owner", 3, ["viewer"])
        with self.assertRaises(Problem) as failure:
            await self.publish("two", "viewer", 4)
        self.assertEqual(failure.exception.code, "forbidden")

    async def test_checkout_and_restore_use_distinct_publication_operation(self):
        await self.publish("one")
        job, _ = await self.db.start_job(self.pid, "owner", 3, None, time() + 120)
        await self.db.transition_job(self.pid, "owner", job["jobId"], "running")
        second = (await self.save_draft(job["jobId"]))["revisionId"]
        await self.db.publish(self.pid, "owner", 4, second, "two", lambda _: CATALOG)
        await self.db.checkout(self.pid, "owner", 5, self.rid)
        self.assertEqual(self.db.records[self.pid]["published"], second)
        restored = await self.db.publish(
            self.pid, "owner", 6, self.rid, "restore", lambda _: CATALOG, kind="restore"
        )
        self.assertEqual(self.db.records[self.pid]["published"], self.rid)
        self.assertEqual(
            self.db.records[self.pid]["publications"]["restore"]["previous"], second
        )
        self.assertEqual(
            await self.db.publish(
                self.pid,
                "owner",
                6,
                self.rid,
                "restore",
                lambda _: CATALOG,
                kind="restore",
            ),
            restored,
        )
        with self.assertRaises(Problem) as failure:
            await self.db.publish(
                self.pid, "owner", 6, self.rid, "restore", lambda _: CATALOG
            )
        self.assertEqual(failure.exception.code, "operation_conflict")
