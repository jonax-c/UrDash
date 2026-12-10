"""Cover the live provider contract and races using controlled provider responses."""

import asyncio
import json
import unittest
from copy import deepcopy
from time import time
from unittest.mock import AsyncMock, patch

from aiohttp import ClientSession, web
from aiohttp.test_utils import TestServer
from test_contract import CATALOG, PROJECT, compose

from custom_components.urdash.contract import Problem
from custom_components.urdash.jobs import GenerationJobs
from custom_components.urdash.live_generation import generate
from custom_components.urdash.projects import Projects
from custom_components.urdash.provider import OpenAIProvider


class ProviderStub:
    provenance = "openai:test"

    def __init__(self, *responses):
        self.responses = iter(responses)
        self.calls = []

    async def propose(self, name, instructions, context, schema):
        self.calls.append((name, context, schema))
        return deepcopy(next(self.responses))


def proposed_edit(*, theme=None, changes=()):
    return {"theme": theme, "changes": list(changes), "unresolved": []}


def change(target, **fields):
    return {
        "id": target,
        **dict.fromkeys(
            ("label", "text", "title", "gap", "direction", "columns", "order")
        ),
        **fields,
    }


class LiveGenerationTest(unittest.IsolatedAsyncioTestCase):
    async def test_real_responses_http_adapter_and_responsive_plan(self):
        requests = []
        model = "fixture-model"

        async def endpoint(request):
            self.assertEqual(request.headers["Authorization"], "Bearer fake-key")
            self.assertEqual(request.headers["Content-Type"], "application/json")
            payload = await request.json()
            self.assertEqual(payload["model"], model)
            self.assertIs(payload["store"], False)
            call = payload["text"]["format"]
            self.assertIs(call["strict"], True)
            context = json.loads(payload["input"])
            self.assertNotIn("fake-key", payload["input"])
            self.assertNotIn("denied.sensor", payload["input"])
            self.assertNotIn("credentials", payload["input"])
            requests.append(call["name"])
            slots = context["slots"]
            if call["name"] == "urdash_plan":
                proposal = {
                    "views": [
                        {
                            "id": "room",
                            "title": "Room",
                            "priority": 1,
                            "readings": [
                                item["id"] for item in slots if item["kind"] == "value"
                            ],
                            "controls": [
                                item["id"] for item in slots if item["kind"] != "value"
                            ],
                        }
                    ],
                    "unresolved": ["No humidity sensor was approved."],
                }
            else:
                group = context["plan"]["views"][0]
                proposal = {
                    "theme": {"accentColor": "#124468", "density": "compact"},
                    "views": [
                        {
                            "id": "room",
                            "columns": {"phone": 1, "tablet": 2, "desktop": 4},
                            "gap": "small",
                            "order": group["readings"] + group["controls"],
                        }
                    ],
                }
            return web.json_response(
                {
                    "status": "completed",
                    "output": [
                        {"type": "reasoning"},
                        {
                            "type": "message",
                            "content": [
                                {"type": "output_text", "text": json.dumps(proposal)}
                            ],
                        },
                    ],
                }
            )

        app = web.Application()
        app.router.add_post("/v1/responses", endpoint)
        async with TestServer(app) as server, ClientSession() as session:
            provider = OpenAIProvider(session, "fake-key", model)
            with patch(
                "custom_components.urdash.provider.OPENAI_RESPONSES",
                str(server.make_url("/v1/responses")),
            ):
                recipe = {
                    **PROJECT,
                    "scope": [*CATALOG, "denied.sensor"],
                    "credentials": "private",
                }
                doc, warnings, plan, provenance = await generate(
                    provider, recipe, CATALOG, {}
                )
        self.assertEqual(requests, ["urdash_plan", "urdash_layout"])
        self.assertEqual(provenance, "openai:fixture-model")
        self.assertEqual(doc["views"][0]["root"]["responsive"]["tablet"]["columns"], 2)
        self.assertEqual(doc["views"][0]["root"]["responsive"]["phone"]["columns"], 1)
        self.assertEqual(len(doc["actions"]), 3)
        self.assertEqual(warnings, plan["unresolved"])

    async def test_style_then_node_refinement_preserves_unrelated_content(self):
        base, _ = compose(PROJECT, CATALOG)
        project = {**PROJECT, "revisions": {"old": {"document": base}}}
        provider = ProviderStub(
            proposed_edit(theme={"accentColor": "#123456", "density": None})
        )
        styled, _, _, _ = await generate(
            provider, project, CATALOG, {"baseRevisionId": "old", "styleOnly": True}
        )
        self.assertEqual(
            styled, {**base, "theme": {**base["theme"], "accentColor": "#123456"}}
        )
        project["revisions"]["new"] = {"document": styled}
        node = styled["views"][1]["root"]["children"][0]
        key = "node:" + node["id"]
        provider = ProviderStub(
            proposed_edit(changes=[change("node:outside", label="Bad scope")]),
            proposed_edit(changes=[change(key, label="Ceiling light")]),
        )
        document, _, _, _ = await generate(
            provider,
            project,
            CATALOG,
            {
                "baseRevisionId": "new",
                "nodeId": node["id"],
                "brief": "Rename this light",
            },
        )
        expected = deepcopy(styled)
        expected["views"][1]["root"]["children"][0]["label"] = "Ceiling light"
        self.assertEqual(document, expected)
        self.assertEqual(list(provider.calls[0][1]["targets"]), [key])
        self.assertIn("failedProposal", provider.calls[1][1])
        self.assertEqual(provider.calls[1][1]["repair"]["path"], "$.changes")

    async def test_style_only_refuses_content_changes_after_one_repair(self):
        base, _ = compose(PROJECT, CATALOG)
        project = {**PROJECT, "revisions": {"old": {"document": base}}}
        node_id = base["views"][0]["root"]["children"][0]["id"]
        invalid = proposed_edit(
            changes=[change("node:" + node_id, text="Change content")]
        )
        stub = ProviderStub(invalid, invalid)
        with self.assertRaises(Problem) as error:
            await generate(
                stub, project, CATALOG, {"baseRevisionId": "old", "styleOnly": True}
            )
        self.assertEqual(error.exception.code, "invalid_document")
        self.assertEqual(len(stub.calls), 2)


class JobLifecycleTest(unittest.IsolatedAsyncioTestCase):
    actor = "owner"

    async def asyncSetUp(self):
        self.db = Projects({}, AsyncMock())
        self.pid = (
            await self.db.create(
                self.actor, PROJECT["title"], PROJECT["brief"], CATALOG
            )
        )["projectId"]
        self.jobs = GenerationJobs(self.db, None, asyncio.create_task)
        job = await self.jobs.start(
            self.pid, self.actor, {"expectedVersion": 1}, lambda _: CATALOG
        )
        await self.jobs.tasks[job["jobId"]]
        self.revision = self.db.records[self.pid]["draft"]
        await self.db.publish(
            self.pid,
            self.actor,
            2,
            self.revision,
            "test-publication",
            lambda _: CATALOG,
        )

    def assert_preserved(self, job_id, status, code=None):
        project = self.db.records[self.pid]
        current = self.jobs.status(project, job_id)
        self.assertEqual(current["status"], status)
        if code:
            self.assertEqual(current["diagnostic"]["code"], code)
        self.assertEqual(project["draft"], self.revision)
        self.assertEqual(project["published"], self.revision)
        self.assertEqual(list(project["revisions"]), [self.revision])

    async def test_cancel_even_if_provider_returns_after_cancellation(self):
        started = asyncio.Event()

        async def late(*args):
            try:
                started.set()
                await asyncio.Future()
            except asyncio.CancelledError:
                doc, warnings = compose(PROJECT, CATALOG)
                return doc, warnings, {}, "late"

        with patch("custom_components.urdash.jobs.generate", late):
            job = (
                await self.jobs.start(
                    self.pid, self.actor, {"expectedVersion": 3}, lambda _: CATALOG
                )
            )["jobId"]
            task = self.jobs.tasks[job]
            await started.wait()
            await self.jobs.cancel(self.pid, self.actor, job)
            await task
        self.assert_preserved(job, "canceled")

    async def test_failure_and_timeout_preserve_draft_and_published(self):
        async def timeout(*args):
            await asyncio.Future()

        for mock, code in (
            (
                AsyncMock(side_effect=Problem("provider_unavailable")),
                "provider_unavailable",
            ),
            (timeout, "generation_timeout"),
        ):
            with (
                patch("custom_components.urdash.jobs.generate", mock),
                patch("custom_components.urdash.jobs.DEADLINE_SECONDS", 0.05),
            ):
                job = (
                    await self.jobs.start(
                        self.pid, self.actor, {"expectedVersion": 3}, lambda _: CATALOG
                    )
                )["jobId"]
                await self.jobs.tasks[job]
            self.assert_preserved(job, "failed", code)

    async def test_restart_marks_unfinished_job_failed(self):
        job, _ = await self.db.start_job(
            self.pid, self.actor, 3, self.revision, time() + 120
        )
        await self.db.transition_job(self.pid, self.actor, job["jobId"], "running")
        reloaded = Projects(deepcopy(self.db.records), AsyncMock())
        self.db = reloaded
        self.jobs = GenerationJobs(reloaded, None, asyncio.create_task)
        await self.jobs.recover()
        self.assert_preserved(job["jobId"], "failed", "generation_interrupted")
