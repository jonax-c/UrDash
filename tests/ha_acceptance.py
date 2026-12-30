"""Exercise the package across two isolated Home Assistant processes."""

import argparse
import asyncio
import json
import os
import secrets
import shutil
import signal
import socket
import sys
import tempfile
from contextlib import asynccontextmanager
from io import BytesIO
from ipaddress import IPv4Address, IPv4Network
from pathlib import Path
from zipfile import ZipFile

from aiohttp import ClientError, ClientSession, ClientTimeout, web
from aiohttp.test_utils import TestServer
from ha_devices import device_project, verify_devices
from ha_m4 import prepare_m4, verify_m4_restart
from ha_measurements import verify_measurements
from ha_references import APPROVED_PHOTOS, KIOSK_PHOTOS, WIDE_PHOTOS, verify_references
from ha_weather import verify_weather
from PIL import Image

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


def write_private_json(path, payload):
    with open(
        path, "x", opener=lambda name, flags: os.open(name, flags, 0o600)
    ) as target:
        json.dump(payload, target)


async def run(folder, session, url, capture_ready, approved_photos, evidence_dir):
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
        assert (
            await viewer.request("urdash/projects/covers", projectIds=[p["projectId"]])
            == {}
        )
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
        assert draft["animations"] is hidden["animations"] is True
        motion = "urdash/settings/animations"
        await viewer.request(motion, enabled=False, error="forbidden")
        assert await owner.request(motion) == {"enabled": True}
        assert await owner.request(motion, enabled=False) == {"enabled": False}
        for subscriber in (owner, viewer):
            assert await subscriber.event("motion") == {
                "kind": "motion",
                "animations": False,
            }
        await viewer.request(
            "urdash/dashboard/subscribe", preview=True, error="forbidden", **project
        )
        assert draft["document"]["theme"]["stateMotion"] is True
        controls = draft["document"]["views"][1]["root"]["children"]
        assert {node["stateEffect"] for node in controls} == {"light", "brightness"}
        assert "stateEffect" not in json.dumps(hidden)
        await viewer.request(
            "urdash/revisions/refine_region",
            error="forbidden",
            **project,
            expectedVersion=4,
            baseRevisionId=rid,
            field="document.title",
            instruction="標題放大一點",
            pending=[],
        )
        await viewer.request(
            "urdash/revisions/illustrate",
            error="forbidden",
            **project,
            expectedVersion=4,
            baseRevisionId=rid,
            viewId="overview",
        )
        await viewer.request(
            "urdash/revisions/edit",
            error="forbidden",
            **project,
            expectedVersion=4,
            baseRevisionId=rid,
            operationId="viewer-edit",
            changes=[{"field": "document.title", "value": "new", "protect": True}],
        )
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
        assert visible["animations"] is False
        m4 = await prepare_m4(
            owner, viewer, user, viewer_token, session, url, headers, scope, wait_job
        )
        await owner.ws.close()
        await viewer.ws.close()
    if capture_ready:
        # The generated test owner exists. Mark only this fresh fixture as onboarded.
        onboarding = folder / ".storage/onboarding"
        state = json.loads(onboarding.read_text())
        state["data"]["done"] = ["user", "core_config", "analytics", "integration"]
        onboarding.write_text(json.dumps(state))
    async with instance(folder, url, session):
        owner = await Client.connect(session, url, owner_token)
        viewer = await Client.connect(session, url, viewer_token)
        await ready(owner)
        await check_service_catalog(owner)
        assert (await viewer.request("urdash/projects/get", **project))[
            "published"
        ] == rid
        await viewer.request(
            "urdash/projects/delete", error="forbidden", expectedVersion=1, **project
        )
        await viewer.request("urdash/dashboard/subscribe", preview=False, **project)
        assert await owner.request(motion) == {"enabled": False}
        restored = await viewer.event("snapshot")
        assert restored["animations"] is False and restored["revisionId"] == rid
        # HA starts the sidebar before all template platforms finish restoring.
        async with asyncio.timeout(30):
            recovered = restored
            while True:
                assert recovered["revisionId"] == rid
                if (
                    recovered["values"].get(slider["bindingId"], {}).get("status")
                    == "ready"
                ):
                    break
                recovered = await viewer.event(None)
        assert await owner.request(motion, enabled=True) == {"enabled": True}
        assert (await viewer.event("motion"))["animations"] is True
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
        # Watch the library from the restricted account. Revocation removes
        # the row and makes a late artwork request harmless.
        await viewer.request("urdash/projects/library")
        subscription = viewer.mid
        pid = project["projectId"]
        rows = (await viewer.event("library"))["rows"]
        visible = next(row for row in rows if row["id"] == pid)
        assert "draft" not in visible and "scope" not in visible
        cover = (await viewer.request("urdash/projects/covers", projectIds=[pid]))[pid]
        assert cover["revision"] == rid and "entityId" not in str(cover)
        await owner.request(
            "urdash/projects/share", expectedVersion=4, viewers=[], **project
        )
        notifications = {}
        while not {"closed", "library"}.issubset(notifications):
            event = await viewer.event(None)
            notifications[event["kind"]] = event
        assert not any(row["id"] == pid for row in notifications["library"]["rows"])
        assert await viewer.request("urdash/projects/covers", projectIds=[pid]) == {}
        await viewer.request("unsubscribe_events", subscription=subscription)
        assert notifications["closed"]["code"] == "not_found"
        await viewer.request(
            "urdash/actions/invoke",
            error="not_found",
            actionId=power,
            input=False,
            **action,
        )
        await verify_m4_restart(owner, viewer, user, session, url, m4, folder, headers)
        await verify_revision_lifecycle(owner, viewer, project, rid)
        await verify_weather(owner, session, url, headers, wait_job)
        await verify_beta(owner, viewer, user, session, url, headers)
        await verify_images(owner, viewer_token, user, session, url, headers)
        await verify_kiosk(owner, viewer, user, session, url, headers)
        await verify_provider_options(owner, session, url, headers)
        await verify_phase_two(owner, viewer, user, session, url, headers)
        # Kiosk test left this isolated viewer without any HA entity grants.
        case = await device_project(owner, session, url, headers)
        pid = {"projectId": case["projectId"]}

        async def share_fixture(viewers):
            meta = await owner.request("urdash/projects/get", **pid)
            await owner.request(
                "urdash/projects/share",
                **pid,
                expectedVersion=meta["version"],
                viewers=viewers,
            )

        await share_fixture([user])
        await viewer.request(
            "urdash/dashboard/details",
            **pid,
            revisionId=case["revisionId"],
            preview=False,
            bindingId=case["camera"],
            error="not_found",
        )
        await viewer.request(
            "urdash/actions/invoke",
            **pid,
            revisionId=case["revisionId"],
            actionId=case["seek"]["actionId"],
            input=12,
            error="forbidden",
        )
        await share_fixture([])
        await owner.request(
            "config/auth/update", user_id=user, group_ids=["system-users"]
        )
        devices_viewer = await Client.connect(session, url, viewer_token)
        try:
            await verify_devices(
                owner, devices_viewer, user, viewer_token, session, url, headers, case
            )
        finally:
            await devices_viewer.ws.close()
            await owner.request("config/auth/update", user_id=user, group_ids=[])
        await verify_measurements(owner, viewer, user, session, url, headers, wait_job)
        evidence = await verify_references(
            owner,
            viewer,
            session,
            url,
            headers,
            wait_job,
            folder / "home-assistant_v2.db",
            approved_photos,
            evidence_dir,
        )
        await owner.ws.close()
        await viewer.ws.close()
        if capture_ready:
            fixture = {
                "url": f"http://127.0.0.1:{url.rsplit(':', 1)[1]}",
                "username": "owner",
                "password": password,
                "evidence": str(evidence),
                "m4Project": m4[0]["projectId"],
            }
            await asyncio.to_thread(write_private_json, capture_ready, fixture)
            print(
                f"Reference fixture ready at {url}/urdash. Private login file: {capture_ready}",
                flush=True,
            )
            try:
                await asyncio.Event().wait()
            finally:
                capture_ready.unlink(missing_ok=True)
    print(
        "PASS packaged config flow, get_services, generation, projections, publication, restart, live light services, revocation, M2 history, provider probe, endpoint/model reload and M3 climate/shade/scene/media/weather/Recorder/signed power, contact summary, private photos, kiosk adapter and revocation"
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
    caps = await owner.request(
        "urdash/capabilities/list", domain="light", search="lamp", limit=1
    )
    assert list(caps["entities"]) == ["light.kitchen_lamp"] and caps["cursor"]
    next_page = await owner.request(
        "urdash/capabilities/list",
        domain="light",
        search="lamp",
        cursor=caps["cursor"],
        limit=1,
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


async def verify_beta(owner, viewer, viewer_id, session, url, headers):
    scope = [
        "sensor.kitchen_temperature",
        "cover.fixture_shade",
        "scene.fixture_relay_on",
        "climate.fixture_thermostat",
        "media_player.fixture_player",
        "weather.fixture_weather",
        "binary_sensor.kitchen_window",
        "binary_sensor.bedroom_window",
        "sensor.net_grid_power",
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
        brief="Show temperature history, weather forecast, device controls, an open window count for security, and grid power flow where import is positive.",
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
    periods = {
        binding["period"]: binding_id
        for binding_id, binding in doc["bindings"].items()
        if binding["source"] == "forecast"
    }
    assert periods.keys() == {"hourly", "daily"}

    async def forecast(period, preview=True):
        result = await owner.request(
            "urdash/dashboard/history",
            **project,
            preview=preview,
            revisionId=revision,
            bindingId=periods[period],
        )
        assert result["status"] == "ready", result.get("reason")
        assert result["timeZone"] == "Asia/Taipei"
        return result["points"]

    hourly = await forecast("hourly")
    daily = await forecast("daily")
    assert [point["value"] for point in hourly] == [22, None, 24, 25, 24, 23]
    assert hourly[2]["precipitationProbability"] == 20
    assert [(point["high"], point["low"]) for point in daily] == [
        (25, 18),
        (26, 19),
        (24, 17),
        (22, 16),
    ]
    await owner.request(
        "urdash/publication/publish",
        **project,
        expectedVersion=2,
        revisionId=revision,
        operationId="beta",
    )
    for period, control, change, expected in (
        (
            "hourly",
            "forecast_hour_two",
            26,
            [*hourly[:2], {**hourly[2], "value": 26, "high": 26}, *hourly[3:]],
        ),
        ("daily", "forecast_daily_low", 15, [{**daily[0], "low": 15}, *daily[1:]]),
    ):
        await post(
            session,
            url + "/api/services/input_number/set_value",
            headers=headers,
            json={"entity_id": "input_number." + control, "value": change},
        )
        async with asyncio.timeout(12):
            while await forecast(period, preview=False) != expected:
                await asyncio.sleep(0.1)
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
    await owner.request(
        "urdash/projects/share", expectedVersion=3, viewers=[viewer_id], **project
    )
    await viewer.request("urdash/dashboard/subscribe", preview=False, **project)
    before = await viewer.event("snapshot")
    assert before["values"]["open_contacts"]["value"] == 0
    flow = next(
        node
        for view in doc["views"]
        for node in view["root"]["children"]
        if node["type"] == "flow"
    )
    [edge] = flow["connections"]
    assert edge["positiveDirection"] == "forward"
    assert before["values"][edge["bindingId"]]["value"] == 90
    for watts in (-70, 0):
        await post(
            session,
            url + "/api/services/input_number/set_value",
            headers=headers,
            json={"entity_id": "input_number.grid_power", "value": watts},
        )
        async with asyncio.timeout(10):
            while True:
                update = await viewer.event("update")
                if update["values"].get(edge["bindingId"], {}).get("value") == watts:
                    break
        assert update["values"][edge["bindingId"]]["unit"] == "W"

    await post(
        session,
        url + "/api/services/input_boolean/turn_on",
        headers=headers,
        json={"entity_id": "input_boolean.kitchen_window"},
    )
    async with asyncio.timeout(10):
        while True:
            changed = await viewer.event("update")
            if changed["values"].get("open_contacts", {}).get("value") == 1:
                break
    bedroom = next(
        key
        for key, binding in doc["bindings"].items()
        if binding.get("entityId") == "binary_sensor.bedroom_window"
    )
    assert bedroom not in changed["values"]
    await post(
        session,
        url + "/api/states/binary_sensor.kitchen_window",
        headers=headers,
        json={"state": "unavailable", "attributes": {"device_class": "window"}},
    )
    unavailable = await viewer.event("update")
    assert unavailable["values"]["open_contacts"] == {"status": "unavailable"}
    await owner.request("config/auth/update", user_id=viewer_id, group_ids=[])
    redacted = await viewer.event("snapshot")
    assert "open_contacts" not in redacted["values"]
    assert "Open doors and windows" not in json.dumps(redacted)
    await owner.request("urdash/projects/delete", expectedVersion=4, **project)


async def verify_images(owner, viewer_token, user, session, url, headers):
    created = await owner.request(
        "urdash/projects/create",
        title="Private photos",
        brief="Show temperature and a kitchen photo",
        scope=["sensor.kitchen_temperature"],
    )
    pid = created["projectId"]
    project = {"projectId": pid}
    path = url + "/api/urdash/images/" + pid
    image_headers = {**headers, "Content-Type": "image/png"}
    async with session.post(
        path,
        params={"label": "Kitchen photo"},
        headers=image_headers,
        data=b"not an image",
    ) as response:
        assert response.status == 400
    buffer = BytesIO()
    Image.new("RGB", (8, 6), "teal").save(buffer, "PNG")
    async with session.post(
        path,
        params={"label": "Kitchen photo"},
        headers=image_headers,
        data=buffer.getvalue(),
    ) as response:
        assert response.status == 200, await response.text()
        image = await response.json()
    assert (image["width"], image["height"]) == (8, 6)
    job = await wait_job(owner, project, expectedVersion=2)
    assert job["status"] == "completed", job.get("diagnostic")
    revision = job["revisionId"]
    document = (
        await owner.request("urdash/revisions/get", **project, revisionId=revision)
    )["document"]
    assert document["assets"][image["id"]] == {"type": "image", "width": 8, "height": 6}
    image_path = path + "/" + image["id"]
    private = {"revision": revision, "preview": "1"}
    public = {"revision": revision}
    async with session.get(image_path, params=private, headers=headers) as response:
        assert response.status == 200 and response.content_type == "image/webp"
        assert response.headers["Cache-Control"] == "private, no-store"
        with Image.open(BytesIO(await response.read())) as raster:
            assert raster.size == (8, 6)
    async with session.get(image_path, params=private) as response:
        assert response.status == 401
    await owner.request(
        "urdash/publication/publish",
        **project,
        expectedVersion=3,
        revisionId=revision,
        operationId="private-image",
    )
    await owner.request("config/auth/update", user_id=user, group_ids=["system-users"])
    await owner.request(
        "urdash/projects/share", expectedVersion=4, viewers=[user], **project
    )
    viewer_headers = {"Authorization": "Bearer " + viewer_token}
    async with session.get(
        image_path, params=private, headers=viewer_headers
    ) as response:
        assert response.status == 404
    async with session.get(
        image_path, params=public, headers=viewer_headers
    ) as response:
        assert response.status == 200
    async with session.post(
        path,
        params={"label": "Unapproved"},
        headers=viewer_headers,
        data=buffer.getvalue(),
    ) as response:
        assert response.status == 404
    new_job = await wait_job(
        owner, project, expectedVersion=5, brief="Show temperature"
    )
    assert new_job["status"] == "completed"
    await owner.request(
        "urdash/publication/publish",
        **project,
        expectedVersion=6,
        revisionId=new_job["revisionId"],
        operationId="no-image",
    )
    async with session.get(
        image_path, params=public, headers=viewer_headers
    ) as response:
        assert response.status == 404
    await owner.request(
        "urdash/publication/restore",
        **project,
        expectedVersion=7,
        revisionId=revision,
        operationId="restore-image",
    )
    async with session.get(
        image_path, params=public, headers=viewer_headers
    ) as response:
        assert response.status == 200
    await owner.request(
        "urdash/projects/share", expectedVersion=8, viewers=[], **project
    )
    async with session.get(
        image_path, params=public, headers=viewer_headers
    ) as response:
        assert response.status == 404
    await owner.request("urdash/projects/delete", **project, expectedVersion=9)
    async with session.get(image_path, params=public, headers=headers) as response:
        assert response.status == 404


async def verify_kiosk(owner, viewer, viewer_id, session, url, headers):
    camera = "camera.kiosk"
    calendar = "calendar.kiosk"
    kitchen = "fan.kitchen_fan"
    bedroom = "fan.bedroom_fan"
    charge = "sensor.ev_charge"
    for entity, state, attributes in (
        (
            camera,
            "idle",
            {
                "friendly_name": "Entry camera",
                "entity_picture": "frame-must-stay-local",
            },
        ),
        (
            calendar,
            "off",
            {
                "friendly_name": "Family calendar",
                "message": "Private event fixture",
                "start_time": "2027-01-04 15:15:00",
            },
        ),
    ):
        await post(
            session,
            url + "/api/states/" + entity,
            headers=headers,
            json={"state": state, "attributes": attributes},
        )
    scope = [camera, calendar, kitchen, bedroom, charge]
    async with asyncio.timeout(15):
        while (
            not set(scope) <= (await owner.request("urdash/capabilities/list")).keys()
        ):
            await asyncio.sleep(0.1)
    created = await owner.request(
        "urdash/projects/create",
        title="Kiosk fixture",
        brief="Show tabbed fan controls, EV charge, camera and calendar",
        scope=scope,
    )
    project = {"projectId": created["projectId"]}
    job = await wait_job(owner, project, expectedVersion=1)
    assert job["status"] == "completed", job.get("diagnostic")
    revision = job["revisionId"]
    action = {**project, "revisionId": revision}
    record = await owner.request("urdash/revisions/get", **action)
    doc = record["document"]
    tabs = next(
        node
        for view in doc["views"]
        for node in view["root"]["children"]
        if node["type"] == "tabs"
    )
    assert {panel["label"] for panel in tabs["panels"]} == {
        "Kitchen fan",
        "Bedroom fan",
    }
    for panel in tabs["panels"]:
        assigned = {
            doc["actions"][item["actionId"]]["entityId"]
            for item in panel["root"]["children"]
        }
        assert assigned == {"fan." + panel["label"].lower().replace(" ", "_")}
    assert "Private event fixture" not in json.dumps(record)
    assert "frame-must-stay-local" not in json.dumps(record)

    def reading(entity):
        return next(
            key for key, value in doc["bindings"].items() if value["entityId"] == entity
        )

    await owner.request(
        "urdash/publication/publish", **action, expectedVersion=2, operationId="kiosk"
    )
    await owner.request(
        "urdash/projects/share", **project, expectedVersion=3, viewers=[viewer_id]
    )
    await viewer.request("urdash/dashboard/subscribe", **project, preview=False)
    dashboard = await viewer.event("snapshot")
    event = dashboard["values"][reading(calendar)]
    assert event["value"] == "Private event fixture" and event["startsAt"].endswith(
        "+08:00"
    )
    assert "frame-must-stay-local" not in json.dumps(dashboard)
    assert (
        await viewer.request(
            "urdash/dashboard/details",
            **action,
            preview=False,
            bindingId=reading(camera),
        )
    ) == {"entityId": camera}

    async def change(operation, value, error=None):
        key = next(
            key
            for key, item in doc["actions"].items()
            if item["operation"] == operation and item["entityId"] == kitchen
        )
        await owner.request(
            "urdash/actions/invoke", **action, actionId=key, input=value, error=error
        )

    await change("set_fan_power", False)
    await change("set_fan_power", True)
    await change("set_speed", 35)
    await change("set_oscillation", True)
    async with session.get(url + "/api/states/" + kitchen, headers=headers) as response:
        state = await response.json()
        assert (
            state["attributes"]["percentage"] == 35
            and state["attributes"]["oscillating"]
        )
    async with session.get(url + "/api/states/" + bedroom, headers=headers) as response:
        state = await response.json()
        assert state["attributes"]["percentage"] == 30
    await post(
        session,
        url + "/api/services/input_number/set_value",
        headers=headers,
        json={"entity_id": "input_number.ev_charge", "value": 76},
    )
    async with asyncio.timeout(12):
        while True:
            event = await viewer.event(None)
            if event["values"].get(reading(charge), {}).get("value") == 76:
                break
    await post(
        session,
        url + "/api/services/input_boolean/turn_off",
        headers=headers,
        json={"entity_id": "input_boolean.fan_available"},
    )
    async with asyncio.timeout(12):
        while True:
            event = await viewer.event(None)
            if event["values"].get(reading(kitchen), {}).get("status") == "unavailable":
                break
    await change("set_speed", 70, error="capability_unavailable")
    await owner.request("config/auth/update", user_id=viewer_id, group_ids=[])
    async with asyncio.timeout(12):
        while True:
            event = await viewer.event(None)
            if event.get("kind") == "snapshot" and not event["values"]:
                break
    await viewer.request(
        "urdash/dashboard/details",
        **action,
        preview=False,
        bindingId=reading(camera),
        error="not_found",
    )
    await owner.request("urdash/projects/delete", **project, expectedVersion=4)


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
        existing = [p["id"] for p in await owner.request("urdash/projects/list")]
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
            *existing,
            project["projectId"],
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
        edit_url = await start(first_base)
        blocked = await post(
            session,
            edit_url,
            headers=headers,
            json={
                "provider": "openai",
                "model": custom_model,
                "base_url": "https://other.invalid/v1",
            },
        )
        assert blocked["errors"] == {"api_key": "new_origin"}
        assert fixture_key not in json.dumps(blocked)
        second_base = str(mock.make_url("/proxy/v1/"))
        await save(
            edit_url,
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
            {"provider": "openai", "model": custom_model, "api_key": fixture_key},
        )
        await save(await start(model=custom_model), {"provider": "deterministic"})
        await wait_for_provider("deterministic")


async def verify_phase_two(owner, viewer, viewer_id, session, url, headers):
    contacts = ["binary_sensor.phase_two_a", "binary_sensor.phase_two_b"]

    async def contact(entity, label, value):
        await post(
            session,
            url + "/api/states/" + entity,
            headers=headers,
            json={
                "state": value,
                "attributes": {"friendly_name": label, "device_class": "window"},
            },
        )

    await contact(contacts[0], "First window", "on")
    await contact(contacts[1], "Preferred window", "on")
    project = await owner.request(
        "urdash/projects/create",
        title="Phase 2 fixture",
        brief='Greeting for the signed-in viewer, calendar_contains="GFT", matching summary of open contacts prefer=binary_sensor.phase_two_b.',
        scope=["calendar.urdash_collection", *contacts],
    )
    pid = {"projectId": project["projectId"]}
    job = await wait_job(owner, pid, expectedVersion=1)
    assert job["status"] == "completed", job.get("diagnostic")
    revision = {**pid, "revisionId": job["revisionId"]}
    fields = {**revision, "bindingId": "filtered_event"}
    proposed = await owner.request("urdash/dashboard/calendar", **fields, preview=True)
    assert proposed["title"] == "GFT pickup" and proposed["days"] in (1, 2)
    assert set(proposed) == {"title", "days", "status", "startsAt"}
    await owner.request(
        "urdash/publication/publish",
        **revision,
        expectedVersion=2,
        operationId="phase-two",
    )
    result = await owner.request("urdash/dashboard/calendar", **fields, preview=False)
    assert result == proposed
    owner.events.clear()
    await owner.request("urdash/dashboard/subscribe", **pid, preview=False)
    subscription = owner.mid
    shot = await owner.event("snapshot")
    assert shot["values"]["named_contact"]["value"] == "Preferred window"
    assert shot["values"]["named_contact"]["matches"] == 2
    assert "Paper collection" not in json.dumps(shot["values"]["filtered_event"])
    assert "M1 Owner" not in json.dumps(shot["document"])
    await contact(contacts[1], "Preferred window", "off")
    update = await owner.event("update")
    assert update["values"]["named_contact"]["value"] == "First window"
    assert update["values"]["named_contact"]["matches"] == 1
    await owner.request("unsubscribe_events", subscription=subscription)
    await viewer.request(
        "urdash/dashboard/calendar", **fields, preview=False, error="not_found"
    )
    await owner.request(
        "urdash/projects/share", **pid, expectedVersion=3, viewers=[viewer_id]
    )
    await owner.request("urdash/projects/share", **pid, expectedVersion=4, viewers=[])
    await viewer.request(
        "urdash/dashboard/calendar", **fields, preview=False, error="not_found"
    )
    print(
        "PASS Phase 2 filtered HA calendar, private viewer configuration, named contacts and project revocation",
        flush=True,
    )


async def main(port, capture_ready, host, approved_photos, evidence_dir):
    with tempfile.TemporaryDirectory(prefix="urdash-m1-") as tmp:
        folder = Path(tmp)
        with ZipFile(ROOT / "dist/urdash.zip") as archive:
            archive.extractall(folder)
        if not port:
            with socket.socket() as sock:
                sock.bind(("127.0.0.1", 0))
                port = sock.getsockname()[1]
        config = (
            (ROOT / "tests/ha/configuration.yaml")
            .read_text()
            .replace("server_port: 18123", f"server_port: {port}")
            .replace("server_host: 127.0.0.1", f"server_host: {host}")
        )
        shutil.copytree(
            ROOT / "tests/ha/urdash_calendar_fixture",
            folder / "custom_components/urdash_calendar_fixture",
            ignore=shutil.ignore_patterns("__pycache__"),
        )
        shutil.copytree(
            ROOT / "tests/ha/urdash_device_fixture",
            folder / "custom_components/urdash_device_fixture",
            ignore=shutil.ignore_patterns("__pycache__"),
        )
        config += "\nurdash_device_fixture:\n"
        (folder / "configuration.yaml").write_text(
            config + "\nurdash_calendar_fixture:\n"
        )
        async with ClientSession(timeout=ClientTimeout(total=40)) as session:
            await run(
                folder,
                session,
                f"http://{host}:{port}",
                capture_ready,
                approved_photos,
                evidence_dir,
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--host", type=IPv4Address, default="127.0.0.1")
    parser.add_argument(
        "--capture-ready",
        type=Path,
        help="Keep the capture fixture running and write its private login file",
    )
    parser.add_argument(
        "--approved-photos",
        type=Path,
        help="Use the approved 005 weather and 006 room JPEGs from this directory",
    )
    parser.add_argument(
        "--wide-photos",
        type=Path,
        help="Use the generated private 005 kitchen and bedroom PNGs",
    )
    parser.add_argument(
        "--kiosk-photos", type=Path, help="Use generated private 006 product stills"
    )
    parser.add_argument(
        "--evidence-dir", type=Path, help="Write evidence to a separate directory"
    )
    args = parser.parse_args()
    if not args.host.is_loopback and not (
        args.capture_ready
        and args.port >= 18124
        and args.host in IPv4Network("100.64.0.0/10")
    ):
        parser.error(
            "Non-loopback hosts require a tailnet IP, port >= 18124 and --capture-ready"
        )
    try:
        approved_photos = {
            label: (directory / filename).read_bytes()
            for directory, entries in (
                (args.approved_photos, APPROVED_PHOTOS),
                (args.wide_photos, WIDE_PHOTOS),
                (args.kiosk_photos, KIOSK_PHOTOS),
            )
            if directory is not None
            for label, filename in entries.items()
        }
    except OSError as error:
        parser.error(f"Could not read approved fixture photos: {error}")
    asyncio.run(
        main(
            args.port,
            args.capture_ready,
            args.host,
            approved_photos,
            args.evidence_dir.resolve() if args.evidence_dir is not None else None,
        )
    )
