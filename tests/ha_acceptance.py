"""Run the packaged M1 flow across two real HA processes, using loopback only."""

import asyncio
import json
import secrets
import signal
import socket
import sys
import tempfile
from contextlib import asynccontextmanager
from pathlib import Path
from zipfile import ZipFile

from aiohttp import ClientError, ClientSession, ClientTimeout, web
from aiohttp.test_utils import TestServer

ROOT = Path(__file__).resolve().parents[1]


@asynccontextmanager
async def instance(folder, url, session):
    log = (folder / "acceptance.log").open("ab")
    server = await asyncio.create_subprocess_exec(
        sys.executable,
        "-m",
        "homeassistant",
        "--skip-pip",
        "-c",
        str(folder),
        cwd=folder,
        stdout=log,
        stderr=log,
    )
    try:
        async with asyncio.timeout(180):
            while True:
                if server.returncode is not None:
                    raise RuntimeError("HA exited during startup")
                try:
                    async with session.get(
                        url + "/api/", timeout=ClientTimeout(total=2)
                    ) as response:
                        if response.status == 401:
                            break
                except (ClientError, TimeoutError):
                    pass
                await asyncio.sleep(0.25)
        yield
    except BaseException:
        print(
            (folder / "acceptance.log").read_text(errors="replace")[-4000:],
            file=sys.stderr,
        )
        raise
    finally:
        if server.returncode is None:
            server.send_signal(signal.SIGTERM)
            try:
                await asyncio.wait_for(server.wait(), 35)
            except TimeoutError:
                server.kill()
                await server.wait()
        log.close()


class Client:
    def __init__(self, ws):
        self.ws = ws
        self.mid = 0
        self.events = []

    @classmethod
    async def connect(cls, session, url, token):
        ws = await session.ws_connect(url + "/api/websocket")
        assert (await ws.receive_json())["type"] == "auth_required"
        await ws.send_json({"type": "auth", "access_token": token})
        assert (await ws.receive_json())["type"] == "auth_ok"
        return cls(ws)

    async def request(self, command, error=None, **fields):
        self.mid += 1
        await self.ws.send_json({"id": self.mid, "type": command, **fields})
        while True:
            msg = await self.ws.receive_json(timeout=20)
            if msg["type"] == "event":
                self.events.append(msg["event"])
                continue
            assert msg["id"] == self.mid, msg
            if error:
                assert msg.get("error", {}).get("code") == error, msg
                return
            assert msg["success"], msg
            return msg.get("result")

    async def event(self, kind):
        async with asyncio.timeout(15):
            while True:
                event = (
                    self.events.pop(0)
                    if self.events
                    else (await self.ws.receive_json())["event"]
                )
                if kind is None or event["kind"] == kind:
                    return event


async def post(session, url, **kwargs):
    async with session.post(url, **kwargs) as res:
        res.raise_for_status()
        return await res.json()


async def token(session, url, code):
    result = await post(
        session,
        url + "/auth/token",
        data={"grant_type": "authorization_code", "code": code, "client_id": url + "/"},
    )
    return result["access_token"]


async def ready(client):
    async with asyncio.timeout(30):
        while "urdash" not in await client.request("get_panels"):
            await asyncio.sleep(0.1)


async def check_service_catalog(client):
    """Exercise the HA frontend bootstrap command on the real server."""
    async with asyncio.timeout(30):
        while True:
            services = await client.request("get_services")
            if "light" in services:
                break
            await asyncio.sleep(0.1)
    assert "turn_off" in services["light"]
    assert services["light"]["turn_on"]["fields"]["brightness_pct"]["selector"]


async def run(folder, session, url):
    password = secrets.token_urlsafe(20)
    async with instance(folder, url, session):
        initial = await post(
            session,
            url + "/api/onboarding/users",
            json={
                "name": "M1 Owner",
                "username": "owner",
                "password": password,
                "language": "en",
                "client_id": url + "/",
            },
        )
        owner_token = await token(session, url, initial["auth_code"])
        headers = {"Authorization": "Bearer " + owner_token}
        flow = await post(
            session,
            url + "/api/config/config_entries/flow",
            headers=headers,
            json={"handler": "urdash", "show_advanced_options": False},
        )
        assert flow["type"] == "form", flow
        finish = await post(
            session,
            url + "/api/config/config_entries/flow/" + flow["flow_id"],
            headers=headers,
            json={},
        )
        assert finish["type"] == "create_entry", finish
        owner = await Client.connect(session, url, owner_token)
        await owner.request("get_config")
        await ready(owner)
        await check_service_catalog(owner)
        async with session.get(url + "/urdash-assets/panel.js") as response:
            assert response.status == 200 and "urdash-panel" in await response.text()
        scope = ["light.kitchen_lamp", "light.relay_lamp", "sensor.kitchen_temperature"]
        caps = await owner.request("urdash/capabilities/list")
        assert "set_brightness" in caps[scope[0]]["operations"]
        assert "set_brightness" not in caps[scope[1]]["operations"]
        user = (
            await owner.request("config/auth/create", name="M1 Viewer", group_ids=[])
        )["user"]["id"]
        await owner.request(
            "config/auth_provider/homeassistant/create",
            user_id=user,
            username="viewer",
            password=password,
        )
        login = await post(
            session,
            url + "/auth/login_flow",
            json={
                "handler": ["homeassistant", None],
                "client_id": url + "/",
                "redirect_uri": url + "/",
            },
        )
        signed = await post(
            session,
            url + "/auth/login_flow/" + login["flow_id"],
            json={"client_id": url + "/", "username": "viewer", "password": password},
        )
        viewer_token = await token(session, url, signed["result"])
        viewer = await Client.connect(session, url, viewer_token)
        p = await owner.request(
            "urdash/projects/create",
            title="Kitchen",
            brief="Show temperature and lighting in two views.",
            scope=scope,
        )
        project = {"projectId": p["projectId"]}
        assert await viewer.request("urdash/projects/list") == []
        await viewer.request("urdash/projects/get", error="not_found", **project)
        rid = (await wait_job(owner, project, expectedVersion=1))["revisionId"]
        await owner.request("urdash/dashboard/subscribe", preview=True, **project)
        draft = await owner.event("snapshot")
        assert len(draft["document"]["views"]) == 2 and any(
            v.get("value") == 22.5 for v in draft["values"].values()
        )
        publish = {
            **project,
            "revisionId": rid,
            "expectedVersion": 2,
            "operationId": "publish-m1",
        }
        published = await owner.request("urdash/publication/publish", **publish)
        assert await owner.request("urdash/publication/publish", **publish) == published
        await owner.request(
            "urdash/publication/publish",
            error="stale_revision",
            **{**publish, "operationId": "late"},
        )
        await owner.request(
            "urdash/projects/share", expectedVersion=3, viewers=[user], **project
        )
        await viewer.request("urdash/dashboard/subscribe", preview=False, **project)
        hidden = await viewer.event("snapshot")
        assert hidden["values"] == {} and "Kitchen lamp" not in json.dumps(hidden)
        await viewer.request(
            "urdash/dashboard/subscribe", preview=True, error="forbidden", **project
        )
        controls = draft["document"]["views"][1]["root"]["children"]
        power = next(
            n["actionId"]
            for n in controls
            if n["type"] == "switch" and n["label"] == "Kitchen lamp"
        )
        slider = next(n for n in controls if n["type"] == "slider")
        action = {**project, "revisionId": rid}
        await viewer.request(
            "urdash/actions/invoke",
            error="forbidden",
            actionId=power,
            input=True,
            **action,
        )
        await owner.request(
            "config/auth/update", user_id=user, group_ids=["system-users"]
        )
        visible = await viewer.event("snapshot")
        assert len(visible["values"]) == 4
        await owner.ws.close()
        await viewer.ws.close()
    async with instance(folder, url, session):
        owner = await Client.connect(session, url, owner_token)
        viewer = await Client.connect(session, url, viewer_token)
        await ready(owner)
        await check_service_catalog(owner)
        assert (await viewer.request("urdash/projects/get", **project))[
            "published"
        ] == rid
        await viewer.request("urdash/dashboard/subscribe", preview=False, **project)
        # HA starts the sidebar before all template platforms finish restoring.
        async with asyncio.timeout(30):
            while True:
                recovered = await viewer.event(None)
                assert recovered["revisionId"] == rid
                if (
                    recovered["values"].get(slider["bindingId"], {}).get("status")
                    == "ready"
                ):
                    break
        await viewer.request(
            "urdash/actions/invoke", actionId=power, input=True, **action
        )
        await viewer.request(
            "urdash/actions/invoke", actionId=slider["actionId"], input=35, **action
        )
        async with asyncio.timeout(10):
            while True:
                changed = await viewer.event("update")
                if changed["values"].get(slider["bindingId"], {}).get("value") == 35:
                    break
        async with session.get(
            url + "/api/states/light.kitchen_lamp", headers=headers
        ) as res:
            actual = await res.json()
            assert (
                actual["state"] == "on"
                and round(actual["attributes"]["brightness"] * 100 / 255) == 35
            )
        await owner.request(
            "urdash/projects/share", expectedVersion=4, viewers=[], **project
        )
        assert (await viewer.event("closed"))["code"] == "not_found"
        await viewer.request(
            "urdash/actions/invoke",
            error="not_found",
            actionId=power,
            input=False,
            **action,
        )
        await verify_revision_lifecycle(owner, viewer, project, rid)
        await verify_beta(owner, session, url, headers)
        await verify_provider_options(owner, session, url, headers)
        await owner.ws.close()
        await viewer.ws.close()
    print(
        "PASS packaged config flow, get_services, generation, projections, publication, restart, live light services, revocation, M2 history, provider probe, endpoint/model reload and M3 climate/shade/scene/media/weather/Recorder"
    )


async def wait_job(client, project, **inputs):
    job = await client.request("urdash/generation/start", **project, **inputs)
    async with asyncio.timeout(12):
        while True:
            state = await client.request("urdash/generation/status", **project, **job)
            if state["status"] not in ("running", "queued"):
                return state
            await asyncio.sleep(0.05)


async def verify_revision_lifecycle(owner, viewer, project, initial):
    caps = await owner.request("urdash/capabilities/list", domain="light", limit=1)
    assert list(caps["entities"]) == ["light.kitchen_lamp"] and caps["cursor"]
    next_page = await owner.request(
        "urdash/capabilities/list", domain="light", cursor=caps["cursor"], limit=1
    )
    assert (
        list(next_page["entities"]) == ["light.relay_lamp"] and not next_page["cursor"]
    )
    original = await owner.request(
        "urdash/revisions/get", **project, revisionId=initial
    )
    await owner.request(
        "urdash/projects/update", expectedVersion=5, brief="Lighting first", **project
    )
    generated = await wait_job(owner, project, expectedVersion=6)
    assert generated["status"] == "completed"
    newer = generated["revisionId"]
    recent = await owner.request("urdash/revisions/list", **project)
    assert [rev["id"] for rev in recent] == [newer, initial]
    assert recent[0]["parent"] == initial
    assert (await owner.request("urdash/projects/get", **project))[
        "published"
    ] == initial
    await owner.request(
        "urdash/publication/publish",
        **project,
        revisionId=newer,
        expectedVersion=7,
        operationId="new",
    )
    await owner.request(
        "urdash/generation/start",
        **project,
        expectedVersion=8,
        baseRevisionId=initial,
        error="stale_revision",
    )
    failed = await wait_job(
        owner, project, expectedVersion=8, baseRevisionId=newer, styleOnly=True
    )
    assert (
        failed["status"] == "failed"
        and failed["diagnostic"]["code"] == "provider_unavailable"
    )
    assert (await owner.request("urdash/projects/get", **project))["draft"] == newer
    await owner.request(
        "urdash/revisions/checkout", **project, revisionId=initial, expectedVersion=8
    )
    assert (await owner.request("urdash/projects/get", **project))["published"] == newer
    restore = dict(
        project, revisionId=initial, expectedVersion=9, operationId="restore"
    )
    assert (await owner.request("urdash/publication/restore", **restore))[
        "revisionId"
    ] == initial
    assert (await owner.request("urdash/publication/restore", **restore))[
        "version"
    ] == 10
    assert (
        await owner.request("urdash/revisions/get", **project, revisionId=initial)
        == original
    )
    await owner.request("urdash/dashboard/subscribe", preview=False, **project)
    assert (await owner.event("snapshot"))["revisionId"] == initial
    await viewer.request("urdash/revisions/list", error="not_found", **project)
    await owner.request("urdash/projects/delete", expectedVersion=10, **project)
    assert (await owner.event("closed"))["code"] == "not_found"
    await owner.request("urdash/projects/get", error="not_found", **project)


async def verify_beta(owner, session, url, headers):
    scope = [
        "sensor.kitchen_temperature",
        "cover.fixture_shade",
        "scene.fixture_relay_on",
        "climate.fixture_thermostat",
        "media_player.fixture_player",
        "weather.fixture_weather",
    ]
    async with asyncio.timeout(20):
        while True:
            caps = await owner.request("urdash/capabilities/list")
            if all(entity in caps for entity in scope):
                break
            await asyncio.sleep(0.1)
    assert "set_cover_position" in caps[scope[1]]["operations"]
    assert "activate_scene" in caps[scope[2]]["operations"]
    created = await owner.request(
        "urdash/projects/create",
        title="M3 HA beta fixture",
        brief="Show a temperature history chart, weather forecast, and device controls.",
        scope=scope,
    )
    project = {"projectId": created["projectId"]}
    job = await wait_job(owner, project, expectedVersion=1)
    assert job["status"] == "completed", job.get("diagnostic")
    revision = job["revisionId"]
    record = await owner.request("urdash/revisions/get", **project, revisionId=revision)
    doc = record["document"]
    chart = next(
        node
        for view in doc["views"]
        for node in view["root"]["children"]
        if node["type"] == "chart"
    )
    snapshot_used = await owner.request(
        "urdash/dashboard/history",
        **project,
        preview=True,
        revisionId=revision,
        bindingId=chart["bindingId"],
    )
    assert snapshot_used["status"] == "ready", snapshot_used.get("reason")
    assert len(snapshot_used["points"]) == 24
    assert any(item["value"] is None for item in snapshot_used["points"])
    assert snapshot_used["extrema"]["max"]["value"] == 22.5
    for binding_id, binding in doc["bindings"].items():
        if binding["source"] != "forecast":
            continue
        forecast = await owner.request(
            "urdash/dashboard/history",
            **project,
            preview=True,
            revisionId=revision,
            bindingId=binding_id,
        )
        assert forecast["status"] == "ready", forecast.get("reason")
        points = forecast["points"]
        if binding["period"] == "hourly":
            assert [point["value"] for point in points] == [22, None, 24]
            assert points[2]["precipitationProbability"] == 20
        else:
            assert [(point["high"], point["low"]) for point in points] == [(25, 18)]
    assert {
        binding["period"]
        for binding in doc["bindings"].values()
        if binding["source"] == "forecast"
    } == {"hourly", "daily"}
    await owner.request(
        "urdash/publication/publish",
        **project,
        expectedVersion=2,
        revisionId=revision,
        operationId="beta",
    )
    for operation, value in (
        ("set_cover_position", 35),
        ("activate_scene", None),
        ("set_hvac_mode", "heat"),
        ("set_temperature", 23),
        ("pause_media", None),
        ("set_volume", 35),
    ):
        action = next(
            key
            for key, item in doc["actions"].items()
            if item["operation"] == operation
        )
        assert await owner.request(
            "urdash/actions/invoke",
            **project,
            revisionId=revision,
            actionId=action,
            input=value,
        ) == {"status": "accepted"}
    async with session.get(
        url + "/api/states/input_number.shade_position", headers=headers
    ) as response:
        assert float((await response.json())["state"]) == 35
    async with session.get(
        url + "/api/states/input_boolean.relay", headers=headers
    ) as response:
        assert (await response.json())["state"] == "on"
    for entity, state, attr, value in (
        ("climate.fixture_thermostat", "heat", "temperature", 23),
        ("media_player.fixture_player", "paused", "volume_level", 0.35),
    ):
        async with asyncio.timeout(5):
            while True:
                async with session.get(
                    url + "/api/states/" + entity, headers=headers
                ) as response:
                    observed = await response.json()
                if (
                    observed["state"] == state
                    and observed["attributes"].get(attr) == value
                ):
                    break
                await asyncio.sleep(0.05)
    await owner.request("urdash/projects/delete", expectedVersion=3, **project)


async def verify_provider_options(owner, session, url, headers):
    [entry] = await owner.request("config_entries/get", domain="urdash")
    endpoint = url + "/api/config/config_entries/options/flow"
    fixture_key = "test-only-credential"
    default_model = "gpt-4.1-mini"
    custom_model = "local-team/my-model:latest"
    observed = []
    probes = []

    async def start(base_url="", model=default_model):
        flow = await post(
            session, endpoint, headers=headers, json={"handler": entry["entry_id"]}
        )
        assert flow["type"] == "form" and fixture_key not in json.dumps(flow)
        fields = {field["name"]: field for field in flow["data_schema"]}
        assert fields["base_url"]["description"]["suggested_value"] == base_url
        assert (
            fields["model"]["default"] == model
            and "text" in fields["model"]["selector"]
        )
        return endpoint + "/" + flow["flow_id"]

    async def choose(form_url, step):
        return await post(
            session, form_url, headers=headers, json={"next_step_id": step}
        )

    async def save(form_url, options):
        review = await post(session, form_url, headers=headers, json=options)
        assert review["type"] == "menu" and "save" in review["menu_options"]
        assert fixture_key not in json.dumps(review)
        saved = await choose(form_url, "save")
        assert saved["type"] == "create_entry" and fixture_key not in json.dumps(saved)

    async def wait_for_provider(name):
        async with asyncio.timeout(30):
            while True:
                await owner.ws.send_json(
                    {"type": "urdash/generation/provider", "id": owner.mid + 1}
                )
                owner.mid += 1
                result = await owner.ws.receive_json(timeout=5)
                if (
                    result.get("id") == owner.mid
                    and result.get("result", {}).get("name") == name
                ):
                    break
                await asyncio.sleep(0.1)

    async def receive_request(request):
        assert request.headers["Authorization"] == "Bearer " + fixture_key
        payload = await request.json()
        if payload["text"]["format"]["name"] == "urdash_connection_test":
            assert json.loads(payload["input"]) == {"ok": True}
            probes.append((request.path, payload["model"]))
            if payload["model"] == "missing/model":
                return web.json_response(
                    {"error": {"code": "model_not_found", "message": fixture_key}},
                    status=404,
                )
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
        observed.append((request.path, payload["model"]))
        return web.Response(status=503, text=fixture_key)

    app = web.Application()
    app.router.add_post("/v1/responses", receive_request)
    app.router.add_post("/proxy/v1/responses", receive_request)
    async with TestServer(app) as mock:
        created = await owner.request(
            "urdash/projects/create",
            title="Endpoint test",
            brief="Show temperature",
            scope=["sensor.kitchen_temperature"],
        )
        project = {"projectId": created["projectId"]}
        baseline = await wait_job(owner, project, expectedVersion=1)
        assert baseline["status"] == "completed"

        form_url = await start()
        invalid = await post(
            session,
            form_url,
            headers=headers,
            json={
                "provider": "openai",
                "model": " ",
                "base_url": "https://user:secret@example.test",
            },
        )
        assert invalid["errors"] == {
            "api_key": "invalid_key",
            "model": "invalid_model",
            "base_url": "invalid_base_url",
        }
        assert "user:secret" not in json.dumps(invalid)

        first_base = str(mock.make_url("/"))
        staged = await post(
            session,
            form_url,
            headers=headers,
            json={
                "provider": "openai",
                "base_url": first_base,
                "api_key": fixture_key,
            },
        )
        assert staged["type"] == "menu" and staged["menu_options"] == [
            "test_connection",
            "save",
            "edit",
        ]
        assert fixture_key not in json.dumps(staged)
        tested = await choose(form_url, "test_connection")
        assert tested["step_id"] == "test_result"
        assert "Connection successful" in tested["description_placeholders"]["result"]
        assert fixture_key not in json.dumps(tested)
        assert await owner.request("urdash/generation/provider") == {
            "name": "deterministic"
        }
        assert (await owner.request("urdash/projects/get", **project))[
            "draft"
        ] == baseline["revisionId"]
        assert [p["id"] for p in await owner.request("urdash/projects/list")] == [
            project["projectId"]
        ]
        assert probes == [("/v1/responses", default_model)] and observed == []
        saved = await choose(form_url, "save")
        assert saved["type"] == "create_entry" and fixture_key not in json.dumps(saved)
        await wait_for_provider("openai")
        result = await wait_job(owner, project, expectedVersion=2)
        assert result["diagnostic"]["code"] == "provider_unavailable"
        assert fixture_key not in json.dumps(result)
        assert observed == [("/v1/responses", default_model)]

        await owner.request("urdash/dashboard/subscribe", preview=True, **project)
        assert (await owner.event("snapshot"))["revisionId"] == baseline["revisionId"]
        second_base = str(mock.make_url("/proxy/v1/"))
        await save(
            await start(first_base),
            {
                "provider": "openai",
                "base_url": second_base,
                "model": custom_model,
            },
        )
        await owner.event("closed")
        await wait_for_provider("openai")
        result = await wait_job(owner, project, expectedVersion=2)
        assert result["diagnostic"]["code"] == "provider_unavailable"
        assert fixture_key not in json.dumps(result)
        assert observed == [
            ("/v1/responses", default_model),
            ("/proxy/v1/responses", custom_model),
        ]

        form_url = await start(second_base, custom_model)
        staged = await post(
            session,
            form_url,
            headers=headers,
            json={
                "provider": "openai",
                "model": "missing/model",
                "base_url": second_base,
            },
        )
        assert staged["type"] == "menu"
        failed = await choose(form_url, "test_connection")
        assert "selected model" in failed["description_placeholders"]["result"]
        assert fixture_key not in json.dumps(failed)
        edited = await choose(form_url, "edit")
        assert edited["type"] == "form" and fixture_key not in json.dumps(edited)
        staged = await post(
            session,
            form_url,
            headers=headers,
            json={
                "provider": "openai",
                "model": custom_model,
                "base_url": second_base,
            },
        )
        assert staged["type"] == "menu"
        tested = await choose(form_url, "test_connection")
        assert "Connection successful" in tested["description_placeholders"]["result"]
        assert probes == [
            ("/v1/responses", default_model),
            ("/proxy/v1/responses", "missing/model"),
            ("/proxy/v1/responses", custom_model),
        ]

        await owner.request("urdash/projects/delete", expectedVersion=2, **project)
        await save(
            await start(second_base, custom_model),
            {"provider": "openai", "model": custom_model},
        )
        await save(await start(model=custom_model), {"provider": "deterministic"})
        await wait_for_provider("deterministic")


async def main():
    with tempfile.TemporaryDirectory(prefix="urdash-m1-") as tmp:
        folder = Path(tmp)
        with ZipFile(ROOT / "dist/urdash.zip") as archive:
            archive.extractall(folder)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        config = (
            (ROOT / "tests/ha/configuration.yaml")
            .read_text()
            .replace("18123", str(port))
        )
        (folder / "configuration.yaml").write_text(config)
        async with ClientSession(timeout=ClientTimeout(total=40)) as session:
            await run(folder, session, f"http://127.0.0.1:{port}")


if __name__ == "__main__":
    asyncio.run(main())
