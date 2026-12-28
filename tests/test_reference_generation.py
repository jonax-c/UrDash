"""Verify authenticated uploads and the isolated reference-image provider path."""

import asyncio
import base64
import json
import unittest
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from aiohttp import ClientSession, FormData, web
from aiohttp.test_utils import TestServer
from homeassistant.components.http import KEY_HASS, KEY_HASS_USER
from PIL import Image

from custom_components.urdash.contract import Problem, validate
from custom_components.urdash.dashboard_composition import apply_composition
from custom_components.urdash.images import decode_image
from custom_components.urdash.live_generation import generate
from custom_components.urdash.provider import OpenAIProvider
from custom_components.urdash.reference_style import analyze_reference
from custom_components.urdash.reference_upload import (
    IMAGE_BYTES,
    JPEG_BYTES,
    UrDashReferenceGeneration,
    normalize_reference,
)

STYLE = {
    "layout": "trends",
    "scheme": "dark",
    "surface": "glass",
    "typography": "restrained",
    "icons": "disc",
    "corners": "soft",
    "density": "compact",
    "feature": "bars",
    "canvasStart": "#151925",
    "canvasEnd": "#252D42",
    "card": "#272322",
    "accent": "#C69339",
    "secondary": "#8596B0",
    "atmosphere": "glows",
    "arrangement": "bands",
    "cardShape": "capsule",
    "iconColoring": "roles",
    "controlTone": "accent",
    "leadContent": "live",
    "barAxes": "time",
    "favorites": "tiles",
    "iconIntensity": "vivid",
    "barColoring": "relative",
    "glowPrimary": "#203C5A",
    "glowSecondary": "#39304D",
    "barLow": "#5E9A66",
    "barMid": "#C69339",
    "barHigh": "#C5775A",
    "iconCool": "#6DAAC5",
    "iconWarm": "#CA6D58",
    "controlColumns": 3,
    "statusColumns": 5,
    "roomColumns": 6,
}
CATALOG = {
    "sensor.power": {
        "label": "Energy",
        "fields": ["value"],
        "operations": [],
        "unit": "kWh",
    }
}


def jpeg():
    output = BytesIO()
    Image.new("RGB", (1450, 320), "#15253D").save(
        output, "JPEG", comment=b"private-reference-comment"
    )
    return output.getvalue()


class ReferenceGenerationTest(unittest.IsolatedAsyncioTestCase):
    def test_oriented_uploads_strip_exif_before_thumbnail_and_photo_export(self):
        # Exercise both paths with EXIF orientation 6 (rotate clockwise).
        marker = "private-camera-owner"
        exif = Image.Exif()
        exif[274] = 6
        exif[315] = marker
        for fmt in ("JPEG", "PNG", "WEBP"):
            with self.subTest(fmt=fmt):
                source = BytesIO()
                Image.new("RGB", (1600, 800), "#38475F").save(
                    source, fmt, exif=exif.tobytes()
                )
                data = source.getvalue()
                self.assertIn(marker.encode(), data)
                thumbnail = normalize_reference(data)
                self.assertLessEqual(len(thumbnail), JPEG_BYTES)
                photo, dimensions = decode_image(data)
                self.assertEqual(dimensions[:2], (800, 1600))
                for payload, expected, size in (
                    (thumbnail, "JPEG", (700, 1400)),
                    (photo, "WEBP", (800, 1600)),
                ):
                    self.assertNotIn(marker.encode(), payload)
                    with Image.open(BytesIO(payload)) as decoded:
                        decoded.load()
                        self.assertEqual(decoded.format, expected)
                        self.assertEqual(decoded.size, size)
                        self.assertFalse(decoded.getexif())
                        self.assertNotIn("exif", decoded.info)

    async def test_only_style_reaches_generation_and_explicit_prompt_can_override(self):
        image = normalize_reference(jpeg())
        self.assertNotIn(b"private-reference-comment", image)
        with Image.open(BytesIO(image)) as asset:
            self.assertEqual(asset.width, 1400)
            self.assertFalse(asset.getexif())
        calls = []

        async def responses(request):
            payload = await request.json()
            schema = payload["text"]["format"]
            calls.append(schema["name"])
            self.assertIs(payload["store"], False)
            if schema["name"] == "urdash_reference_style":
                content = payload["input"][0]["content"]
                self.assertEqual(content[1]["type"], "input_image")
                self.assertEqual(
                    base64.b64decode(content[1]["image_url"].split(",")[1]), image
                )
                self.assertNotIn("sensor.power", str(payload))
                value = STYLE
            else:
                context = json.loads(payload["input"])
                self.assertNotIn("base64", str(payload))
                self.assertEqual(context["referenceStyle"], STYLE)
                self.assertEqual(context["dashboardComposition"], "trends")
                self.assertIn("reference_greeting", context["requiredSlots"])
                for check in (
                    "Hero proportion",
                    "Hero information density",
                    "Chart scaffolding",
                    "Visible controls",
                    "Icon pedestal saturation",
                ):
                    self.assertIn(check, payload["instructions"])
                if schema["name"] == "urdash_plan":
                    reading = next(
                        slot["id"]
                        for slot in context["slots"]
                        if slot["field"] == "value" and slot["source"] == "entity"
                    )
                    value = {
                        "views": [
                            {
                                "id": "power",
                                "title": "Energy",
                                "priority": 1,
                                "readings": [reading],
                                "controls": [],
                            }
                        ],
                        "unresolved": [],
                    }
                else:
                    group = context["plan"]["views"][0]
                    value = {
                        "theme": {
                            "density": "compact",
                            "accentColor": "#FF0000",
                            "secondaryColor": None,
                        },
                        "views": [
                            {
                                "id": "power",
                                "order": group["readings"],
                                "columns": {"phone": 1, "tablet": 2, "desktop": 3},
                                "gap": "small",
                            }
                        ],
                        "compositions": [
                            {
                                "viewId": "power",
                                "layout": "trends",
                                "heroId": group["readings"][0],
                                "featureId": "prompt_history",
                                "statusIds": [],
                            }
                        ],
                        "decorations": [],
                        "artwork": [],
                    }
            if "localizedLabels" in schema["schema"]["properties"]:
                value["localizedLabels"] = []
            return web.json_response(
                {
                    "status": "completed",
                    "output": [
                        {
                            "type": "message",
                            "content": [
                                {"type": "output_text", "text": json.dumps(value)},
                            ],
                        }
                    ],
                }
            )

        app = web.Application()
        app.router.add_post("/v1/responses", responses)
        async with TestServer(app) as server, ClientSession() as session:
            provider = OpenAIProvider(
                session, "test-key", "model", str(server.make_url("/v1"))
            )
            for brief, scheme in (("", "dark"), ("Use a light theme", "light")):
                calls.clear()
                doc, warnings, _, _ = await generate(
                    provider,
                    {"title": "Reference", "brief": brief},
                    CATALOG,
                    {"generateAnimations": not brief},
                    reference=image,
                )
                self.assertEqual(
                    calls, ["urdash_reference_style", "urdash_plan", "urdash_layout"]
                )
                self.assertEqual(warnings, [])
                self.assertIs(doc["theme"]["stateMotion"], not brief)
                self.assertEqual(doc["theme"]["colorScheme"], scheme)
                self.assertEqual(
                    doc["theme"]["presentation"]["reference"]["icons"], "disc"
                )
                self.assertEqual(
                    doc["views"][0]["composition"]["featureId"], "prompt_history"
                )
                appearance = doc["theme"]["presentation"]["reference"]
                self.assertEqual(appearance["arrangement"], "bands")
                self.assertEqual(appearance["controlTone"], "accent")
                self.assertEqual(appearance["roomColumns"], 6)
                self.assertEqual(appearance["barAxes"], "time")
                self.assertEqual(appearance["favorites"], "tiles")
                self.assertEqual(
                    doc["views"][0]["composition"]["heroId"], "reference_greeting"
                )
                self.assertEqual(
                    appearance["barColors"],
                    [STYLE[k] for k in ("barLow", "barMid", "barHigh")],
                )
                self.assertEqual(
                    appearance["iconColors"], [STYLE["iconCool"], STYLE["iconWarm"]]
                )
                self.assertEqual(len(appearance["glowColors"]), 2)
                self.assertNotIn("assets", doc)
                self.assertEqual(
                    {entry["entityId"] for entry in doc["bindings"].values()},
                    set(CATALOG),
                )
                if scheme == "dark":
                    self.assertEqual(doc["theme"]["accentColor"], STYLE["accent"])
                validate(doc, CATALOG)

    async def test_band_columns_are_bounded_and_room_readings_remain_live(self):
        provider = SimpleNamespace(
            describe_reference=AsyncMock(return_value={**STYLE, "roomColumns": 9})
        )
        with self.assertRaises(Problem):
            await analyze_reference(provider, b"jpeg")
        theme = {"presentation": {"reference": {"arrangement": "bands"}}}
        readings = [
            {"id": "energy", "type": "value", "bindingId": "one"},
            {"id": "inside", "type": "value", "bindingId": "two"},
        ]
        bindings = {
            "one": {"source": "entity", "entityId": "sensor.energy", "field": "value"},
            "two": {"source": "entity", "entityId": "sensor.inside", "field": "value"},
        }
        catalog = {"sensor.energy": {"unit": "kWh"}, "sensor.inside": {"unit": "°C"}}
        view = {"root": {"type": "grid", "children": readings}}
        apply_composition(view, theme, bindings, {"heroId": "inside"}, catalog=catalog)
        self.assertNotIn("heroId", view["composition"])
        self.assertIn("energy", view["composition"]["statusIds"])
        self.assertEqual(view["composition"]["roomIds"], ["inside"])
        self.assertNotIn("inside", view["composition"]["statusIds"])

    async def test_upload_rejects_images_and_denied_projects_before_start(self):
        mock_projects = SimpleNamespace(
            records={},
            create=AsyncMock(return_value={"projectId": "new", "version": 1}),
        )
        jobs = SimpleNamespace(
            provider=Mock(), start=AsyncMock(return_value={"jobId": "job"})
        )
        hass = SimpleNamespace(
            data={
                "urdash": {
                    "jobs": jobs,
                    "projects": mock_projects,
                    "image_uploads": asyncio.Semaphore(2),
                }
            }
        )
        hass.async_add_executor_job = AsyncMock(
            side_effect=lambda run, *args: run(*args)
        )
        app = web.Application()
        app[KEY_HASS] = hass

        async def authenticated(request):
            request[KEY_HASS_USER] = SimpleNamespace(id="owner", is_active=True)
            return await UrDashReferenceGeneration().post(request)

        app.router.add_post("/reference", authenticated)
        fields = {"title": "Reference", "brief": "", "scope": list(CATALOG)}

        def body(meta, data):
            request = FormData()
            request.add_field("request", json.dumps(meta))
            request.add_field(
                "image",
                BytesIO(data),
                filename="private.jpg",
                content_type="image/jpeg",
            )
            return request

        with patch(
            "custom_components.urdash.reference_upload.catalog", return_value=CATALOG
        ):
            async with TestServer(app) as server, ClientSession() as session:
                url = server.make_url("/reference")
                for meta, raw, status in (
                    ({"projectId": "missing", "expectedVersion": 1}, jpeg(), 404),
                    ({**fields, "scope": ["sensor.denied"]}, jpeg(), 409),
                    (fields, b"bad image", 400),
                    (fields, b"x" * (IMAGE_BYTES + 1), 413),
                ):
                    async with session.post(url, data=body(meta, raw)) as response:
                        self.assertEqual(response.status, status, await response.text())
                mock_projects.create.assert_not_awaited()
                jobs.start.assert_not_awaited()
                async with session.post(url, data=body(fields, jpeg())) as response:
                    self.assertEqual(response.status, 200, await response.text())
                    self.assertEqual(
                        await response.json(), {"projectId": "new", "jobId": "job"}
                    )
        mock_projects.create.assert_awaited_once_with(
            "owner", "Reference", "", list(CATALOG)
        )
        self.assertEqual(jobs.start.await_args.args[2]["brief"], "")
        self.assertNotIn("private.jpg", repr(jobs.start.await_args.args[2]))
        self.assertIsInstance(jobs.start.await_args.kwargs["reference"], bytes)

    async def test_invalid_style_cannot_supply_actions(self):
        provider = SimpleNamespace(
            describe_reference=AsyncMock(
                return_value={**STYLE, "actions": {"bad": "read"}}
            )
        )
        with self.assertRaisesRegex(Problem, "Unsupported field"):
            await generate(
                provider,
                {"title": "Reference", "brief": ""},
                CATALOG,
                {},
                reference=jpeg(),
            )
