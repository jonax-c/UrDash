"""Cover the live provider contract and races using controlled provider responses."""

import asyncio
import json
import unittest
from copy import deepcopy
from time import time
from unittest.mock import AsyncMock, Mock, patch

from aiohttp import ClientConnectionError, ClientSession, web
from aiohttp.test_utils import TestServer
from test_contract import CATALOG, PROJECT, compose

from custom_components.urdash.contract import Problem
from custom_components.urdash.jobs import GenerationJobs
from custom_components.urdash.live_generation import generate
from custom_components.urdash.projects import Projects
from custom_components.urdash.provider import (
    DEFAULT_MODEL,
    OpenAIProvider,
    responses_url,
)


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
            (
                "bundledIcon",
                "label",
                "text",
                "title",
                "gap",
                "direction",
                "columns",
                "order",
            )
        ),
        **fields,
    }


class OpenAIEndpointTest(unittest.TestCase):
    def test_official_default_and_existing_entries(self):
        self.assertEqual(DEFAULT_MODEL, "gpt-4.1-mini")
        expected = "https://api.openai.com/v1/responses"
        self.assertEqual(OpenAIProvider(None, "fake-key", "fixture").endpoint, expected)
        for base in ("", "  ", "https://api.openai.com/v1/"):
            self.assertEqual(responses_url(base), expected)

    def test_custom_http_https_base_and_trailing_slashes(self):
        for base, endpoint in (
            ("http://127.0.0.1:8080", "http://127.0.0.1:8080/v1/responses"),
            ("http://proxy:8080/", "http://proxy:8080/v1/responses"),
            ("https://gateway.example/v1", "https://gateway.example/v1/responses"),
            (
                "https://gateway.example/proxy/v1///",
                "https://gateway.example/proxy/v1/responses",
            ),
            (
                " https://gateway.example/custom/ ",
                "https://gateway.example/custom/responses",
            ),
            ("http://[::1]:8080/v1/", "http://[::1]:8080/v1/responses"),
        ):
            with self.subTest(base=base):
                self.assertEqual(responses_url(base), endpoint)

    def test_malformed_urls_fail_with_safe_error(self):
        for base in (
            "gateway.example/v1",
            "ftp://gateway.example/v1",
            "https:///v1",
            "https://gateway.example:bad/v1",
            "https://gateway.example:65536/v1",
            "http://gateway.example:0/v1",
            "https://gateway.example:/v1",
            "https://bad host/v1",
            "https://gateway..example/v1",
            "http://[::1]suffix/v1",
            "https://user:secret@gateway.example/v1",
            "https://gateway.example/v1?token=secret",
            "https://gateway.example/v1#secret",
            "https://gateway.example/bad%escape",
            "https://gateway.example/v1/responses/",
        ):
            with (
                self.subTest(base=base),
                self.assertRaisesRegex(
                    ValueError, "^Enter an HTTP or HTTPS API base URL[.]$"
                ),
            ):
                responses_url(base)


class OpenAIConnectionTest(unittest.IsolatedAsyncioTestCase):
    api_key = "probe-test-credential"
    model = "local-team/test-model"

    async def run_probe(self, handler):
        app = web.Application()
        app.router.add_post("/proxy/v1/responses", handler)
        async with TestServer(app) as server, ClientSession() as session:
            provider = OpenAIProvider(
                session, self.api_key, self.model, str(server.make_url("/proxy/v1/"))
            )
            await provider.test_connection()

    async def test_probe_sends_only_a_small_structured_request(self):
        async def compatible(request):
            self.assertEqual(request.headers["Authorization"], "Bearer " + self.api_key)
            payload = await request.json()
            self.assertEqual(payload["model"], self.model)
            self.assertEqual(json.loads(payload["input"]), {"ok": True})
            self.assertIs(payload["store"], False)
            self.assertLessEqual(payload["max_output_tokens"], 128)
            output_format = payload["text"]["format"]
            self.assertEqual(output_format["type"], "json_schema")
            self.assertIs(output_format["strict"], True)
            self.assertNotIn(self.api_key, json.dumps(payload))
            return web.json_response(
                {
                    "status": "completed",
                    "output": [
                        {
                            "type": "message",
                            "content": [{"type": "output_text", "text": '{"ok":true}'}],
                        }
                    ],
                }
            )

        await self.run_probe(compatible)

    async def test_http_errors_classified_without_upstream_secrets(self):
        for status, code, expected in (
            (401, "invalid_api_key", "authentication_failed"),
            (403, "permission_denied", "authentication_failed"),
            (404, "model_not_found", "model_unavailable"),
            (400, "invalid_model", "model_unavailable"),
            (404, "not_found", "unsupported_endpoint"),
            (400, "unsupported_parameter", "unsupported_endpoint"),
            (504, "timeout", "connection_timeout"),
        ):

            async def rejected(request, error_code=code, http_status=status):
                return web.json_response(
                    {"error": {"code": error_code, "message": self.api_key}},
                    status=http_status,
                )

            with (
                self.subTest(status=status, code=code),
                self.assertRaises(Problem) as failure,
            ):
                await self.run_probe(rejected)
            self.assertEqual(failure.exception.code, expected)
            self.assertNotIn(self.api_key, str(failure.exception))

    async def test_http_200_without_matching_structured_output_fails(self):
        async def ignored_format(request):
            return web.json_response(
                {
                    "status": "completed",
                    "output": [
                        {
                            "type": "message",
                            "content": [
                                {
                                    "type": "output_text",
                                    "text": json.dumps(
                                        {"ok": 1, "secret": self.api_key}
                                    ),
                                }
                            ],
                        }
                    ],
                }
            )

        with self.assertRaises(Problem) as failure:
            await self.run_probe(ignored_format)
        self.assertEqual(failure.exception.code, "unsupported_endpoint")
        self.assertNotIn(self.api_key, str(failure.exception))

    async def test_connection_refused(self):
        session = Mock()
        session.post.side_effect = ClientConnectionError(self.api_key)
        provider = OpenAIProvider(session, self.api_key, self.model)
        with self.assertRaises(Problem) as failure:
            await provider.test_connection()
        self.assertEqual(failure.exception.code, "cannot_connect")
        self.assertNotIn(self.api_key, str(failure.exception))

    async def test_socket_read_timeout(self):
        async def delayed(request):
            await asyncio.sleep(0.15)
            return web.Response()

        with (
            patch("custom_components.urdash.provider.TEST_TIMEOUT_SECONDS", 0.05),
            self.assertRaises(Problem) as failure,
        ):
            await self.run_probe(delayed)
        self.assertEqual(failure.exception.code, "connection_timeout")


class LiveGenerationTest(unittest.IsolatedAsyncioTestCase):
    async def test_live_layout_preserves_nested_weather_photo(self):
        photo_id = "img_" + "a" * 64
        recipe = {
            "title": "Weather",
            "brief": "16 columns, photo-backed weather.",
            "images": {
                photo_id: {
                    "id": photo_id,
                    "label": "Mountain lake",
                    "width": 2304,
                    "height": 1008,
                }
            },
        }
        catalog = {
            "weather.local": {
                "label": "Weather",
                "fields": ["condition"],
                "operations": [],
            }
        }
        provider = ProviderStub(
            {
                "views": [
                    {
                        "id": "weather",
                        "title": "Weather",
                        "priority": 1,
                        "readings": ["weather_feature"],
                        "controls": [],
                    }
                ],
                "unresolved": [],
            },
            {
                "theme": {"accentColor": "#124468", "density": "compact"},
                "views": [
                    {
                        "id": "weather",
                        "columns": {"phone": 1, "tablet": 2, "desktop": 16},
                        "gap": "small",
                        "order": ["weather_feature"],
                    }
                ],
                "decorations": [],
                "artwork": [],
            },
        )
        doc, _, _, _ = await generate(provider, recipe, catalog, {})
        feature = doc["views"][0]["root"]["children"][0]
        self.assertEqual(feature["children"][0]["backdrop"]["assetId"], photo_id)
        self.assertEqual(doc["assets"][photo_id]["width"], 2304)

    async def test_real_responses_http_adapter_and_responsive_plan(self):
        requests = []
        model = "fixture-team/fixture-model:latest"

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
        app.router.add_post("/proxy/v1/responses", endpoint)
        async with TestServer(app) as server, ClientSession() as session:
            provider = OpenAIProvider(
                session, "fake-key", model, str(server.make_url("/proxy/v1/"))
            )
            recipe = {
                **PROJECT,
                "scope": [*CATALOG, "denied.sensor"],
                "credentials": "private",
            }
            doc, warnings, plan, provenance = await generate(
                provider, recipe, CATALOG, {}
            )
        self.assertEqual(requests, ["urdash_plan", "urdash_layout"])
        self.assertEqual(provenance, f"openai:{model}")
        self.assertEqual(doc["views"][0]["root"]["responsive"]["tablet"]["columns"], 2)
        self.assertEqual(doc["views"][0]["root"]["responsive"]["phone"]["columns"], 1)
        self.assertEqual(len(doc["actions"]), 3)
        self.assertEqual(warnings, plan["unresolved"])

    async def test_animation_choice_persists_across_revision_and_can_be_reversed(self):
        default, *_ = await generate(None, PROJECT, CATALOG, {})
        self.assertIs(default["theme"]["stateMotion"], True)
        doc, *_ = await generate(None, PROJECT, CATALOG, {"generateAnimations": False})
        self.assertIs(doc["theme"]["stateMotion"], False)
        for description, expected in [
            ("請換成深藍色，保留原本的動畫設定", False),
            ("加上動畫", True),
            ("變成淡紫色", True),
            ("把動畫關掉", False),
        ]:
            old = deepcopy(doc)
            recipe = {**PROJECT, "revisions": {"base": {"document": doc}}}
            patch = (
                proposed_edit(
                    theme={
                        "accentColor": "#224488" if not expected else "#8174AB",
                        "secondaryColor": None,
                        "density": None,
                    }
                )
                if "色" in description
                else proposed_edit()
            )
            doc, *_ = await generate(
                ProviderStub(patch),
                recipe,
                CATALOG,
                {"brief": description, "baseRevisionId": "base"},
            )
            self.assertEqual(recipe["revisions"]["base"]["document"], old)
            self.assertEqual(doc["bindings"], old["bindings"])
            self.assertIs(doc["theme"]["stateMotion"], expected)

    async def test_switch_effect_defaults_and_explicit_edits(self):
        for brief, expected in [
            ("客廳燈與天氣，太陽光暈", None),
            ("燈光不要淡入淡出", "transition"),
            ("燈光開關加上光暈", "glow"),
            ("Lights fade in and out", "fade"),
            ("開關圖示淡入淡出", "fade"),
        ]:
            doc, *_ = await generate(None, PROJECT, CATALOG, {"brief": brief})
            self.assertEqual(doc["theme"].get("switchEffect"), expected)
        for text, effect in [
            ("換成深藍色", "fade"),
            ("開關恢復預設轉場", "transition"),
        ]:
            edit = (
                proposed_edit(
                    theme={
                        "accentColor": "#334488",
                        "secondaryColor": None,
                        "density": None,
                    }
                )
                if effect == "fade"
                else proposed_edit()
            )
            doc, *_ = await generate(
                ProviderStub(edit),
                {**PROJECT, "revisions": {"old": {"document": doc}}},
                CATALOG,
                {"brief": text, "baseRevisionId": "old"},
            )
            self.assertEqual(doc["theme"]["switchEffect"], effect)
        static, *_ = await generate(
            None,
            PROJECT,
            CATALOG,
            {"brief": "開關淡入淡出", "generateAnimations": False},
        )
        self.assertFalse(static["theme"]["stateMotion"])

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
            proposed_edit(changes=[change(node["id"], label="Ceiling light")]),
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

    async def test_job_records_one_repair_on_failure_and_success(self):
        request = {
            "expectedVersion": 3,
            "baseRevisionId": self.revision,
            "styleOnly": True,
        }
        valid_patch = proposed_edit(theme={"accentColor": "#123456", "density": None})
        for proposal, status in (({}, "failed"), (valid_patch, "completed")):
            self.jobs.provider = ProviderStub({}, proposal)
            job_id = (
                await self.jobs.start(self.pid, self.actor, request, lambda _: CATALOG)
            )["jobId"]
            await self.jobs.tasks[job_id]
            project = self.db.records[self.pid]
            current = self.jobs.status(project, job_id)
            self.assertEqual((current["status"], current["repairs"]), (status, 1))
            self.assertEqual(len(self.jobs.provider.calls), 2)
            self.assertEqual(project["published"], self.revision)
            if status == "failed":
                self.assert_preserved(job_id, status, "invalid_document")

    async def test_cancel_even_if_provider_returns_after_cancellation(self):
        started = asyncio.Event()

        async def late(*args):
            args[5]("illustrate")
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
            record = self.db.records[self.pid]
            self.assertEqual(self.jobs.status(record, job)["phase"], "illustrate")
            self.assertNotIn("phase", record["job"])
            await self.jobs.cancel(self.pid, self.actor, job)
            await task
            self.assertNotIn(job, self.jobs.phases)
            self.assertNotIn("phase", self.jobs.status(self.db.records[self.pid], job))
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
