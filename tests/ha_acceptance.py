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

from aiohttp import ClientError, ClientSession, ClientTimeout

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
    services = await client.request("get_services")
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
        job = await owner.request(
            "urdash/generation/start", expectedVersion=1, **project
        )
        async with asyncio.timeout(10):
            while True:
                state = await owner.request(
                    "urdash/generation/status", **project, **job
                )
                if state["status"] == "completed":
                    break
                assert state["status"] in ("running", "queued"), state
                await asyncio.sleep(0.05)
        rid = state["revisionId"]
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
        await owner.ws.close()
        await viewer.ws.close()
    print(
        "PASS packaged config flow, get_services, generation, projections, publication, restart, live light services and revocation"
    )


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
