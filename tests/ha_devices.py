"""Phase 2 validation on disposable HA only, via import and public commands."""

import asyncio
import json
import sys
from io import BytesIO
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
CAMERA = "camera.urdash_test_pattern"
PLAYER = "media_player.urdash_timeline"
RADIO = "media_player.urdash_radio"


async def device_project(owner, session, url, headers):
    sys.path.insert(0, str(ROOT))
    from custom_components.urdash.generation import compose

    scope = [CAMERA, PLAYER, RADIO]
    caps = await owner.request("urdash/capabilities/list")
    catalog = {key: caps[key] for key in scope}
    assert "seek_media" in catalog[PLAYER]["operations"]
    assert "seek_media" not in catalog[RADIO]["operations"]
    doc, _ = compose(
        {
            "title": "M3 實機 · 媒體與測試畫面",
            "brief": "Media controls and camera in two views",
        },
        catalog,
    )
    doc["theme"]["locale"] = "zh-Hant"
    # Label the deterministic test fixture, retaining the generated bindings.
    nodes = [n for v in doc["views"] for n in v["root"]["children"]]
    fields = {
        b["field"]: k for k, b in doc["bindings"].items() if b.get("entityId") == PLAYER
    }

    def find(key):
        return next(n for n in nodes if n.get("bindingId") == key)

    seek = find(fields["media_position"])
    camera_key = next(
        k for k, b in doc["bindings"].items() if b.get("entityId") == CAMERA
    )
    camera = find(camera_key)
    radio = find(
        next(
            k
            for k, b in doc["bindings"].items()
            if b.get("entityId") == RADIO and b["field"] == "media_position"
        )
    )
    seek["label"] = "三分鐘測試曲"
    camera["label"] = "合成測試畫面"
    radio["label"] = "直播"
    rest = [n for n in nodes if n not in (seek, camera, radio) and n["type"] != "text"]
    first, second = doc["views"]
    first["title"], second["title"] = "定位與串流", "播放控制"
    first["root"]["children"] = [seek, radio, camera]
    second["root"]["children"] = [
        *rest,
        {
            "id": "phone_wifi",
            "type": "button",
            "label": "手機 Wi-Fi",
            "disabledReason": "此面板無手機系統控制權，請至手機設定操作。",
        },
    ]
    bundle = {"format": "urdash-project", "version": 1, "document": doc, "photos": {}}
    async with session.post(
        url + "/api/urdash/project-import",
        headers=headers,
        json={"scope": scope, "bundle": bundle},
    ) as res:
        assert res.status == 201, await res.text()
        imported = await res.json()
    p = {"projectId": imported["projectId"]}
    rev = imported["revisionId"]
    await owner.request(
        "urdash/publication/publish",
        **p,
        revisionId=rev,
        expectedVersion=imported["version"],
        operationId="device-check",
    )
    return {**p, "revisionId": rev, "seek": seek, "camera": camera_key}


async def frames(session, url, headers):
    stream = await session.get(
        url + "/api/camera_proxy_stream/" + CAMERA, headers=headers
    )
    assert stream.status == 200
    seen = set()
    async with asyncio.timeout(8):
        while len(seen) < 3:
            line = await stream.content.readline()
            assert line
            if line.lower().startswith(b"content-length:"):
                length = int(line.split(b":")[1])
                assert (await stream.content.readline()).strip() == b""
                with Image.open(
                    BytesIO(await stream.content.readexactly(length))
                ) as im:
                    assert im.size == (480, 270)
                    seen.add(im.convert("RGB").tobytes())
    return stream


async def verify_devices(
    owner, viewer, user, viewer_token, session, url, headers, case=None, restore=False
):
    case = case or await device_project(owner, session, url, headers)
    p = {"projectId": case["projectId"]}
    rev = case["revisionId"]
    details = {**p, "revisionId": rev, "bindingId": case["camera"], "preview": False}

    async def share(viewers):
        meta = await owner.request("urdash/projects/get", **p)
        assert set(meta["viewers"]) <= {user} and meta["published"] == rev
        await owner.request(
            "urdash/projects/share",
            **p,
            expectedVersion=meta["version"],
            viewers=viewers,
        )

    async def clients(count):
        async with asyncio.timeout(10):
            while True:
                async with session.get(
                    url + "/api/states/" + CAMERA, headers=headers
                ) as resp:
                    if (await resp.json())["attributes"]["active_clients"] == count:
                        return
                await asyncio.sleep(0.15)

    await viewer.request("urdash/dashboard/details", **details, error="not_found")
    await share([user])
    await viewer.request("urdash/dashboard/subscribe", **p, preview=False)
    snap = await viewer.event("snapshot")
    slider = case["seek"]
    key = slider["bindingId"]
    current = snap["values"][key]
    assert current["playback"]["duration"] == 180
    args = {
        **p,
        "revisionId": rev,
        "actionId": slider["actionId"],
        "track": current["playback"]["track"],
    }
    await viewer.request(
        "urdash/actions/invoke", **args, input=181, error="invalid_input"
    )
    await viewer.request(
        "urdash/actions/invoke",
        **{**args, "track": "old"},
        input=81,
        error="stale_track",
    )
    target = 73 if current["value"] != 73 else 74
    assert (await viewer.request("urdash/actions/invoke", **args, input=target))[
        "status"
    ] == "accepted"
    event = await viewer.event("update")
    assert event["values"][key]["value"] == target
    process = await asyncio.create_subprocess_exec(
        "node",
        "tests/ha_camera_dom.js",
        cwd=ROOT,
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
    )

    async def send(message, expected):
        process.stdin.write(json.dumps(message).encode() + b"\n")
        await process.stdin.drain()
        result = await asyncio.wait_for(process.stdout.readline(), 8)
        assert result and json.loads(result) == expected, result

    try:
        await send(snap, [])
        first, second = snap["document"]["views"]
        for reason in ("leave", "closed"):
            print("Checking MJPEG", reason, flush=True)
            auth = await viewer.request("urdash/dashboard/details", **details)
            await send(
                {
                    "kind": "open",
                    "binding": case["camera"],
                    "revision": rev,
                    "details": auth,
                },
                [CAMERA],
            )
            stream = await frames(
                session, url, {"Authorization": "Bearer " + viewer_token}
            )
            try:
                await clients(1)
                if reason == "leave":
                    await send({"kind": "leave", "other": second["id"]}, [None])
                else:
                    await share([])
                    revoked = await viewer.event("closed")
                    assert revoked["code"] == "not_found"
                    await send(revoked, [None])
            finally:
                stream.close()
            await clients(0)
            print("Stopped MJPEG", reason, flush=True)
            if reason == "leave":
                await send({"kind": "return", "first": first["id"]}, [])
        await viewer.request("urdash/dashboard/details", **details, error="not_found")
        await viewer.request(
            "urdash/actions/invoke", **args, input=85, error="not_found"
        )
        print(
            f"PASS seek HA feedback {target}/180 s, stale and range denial, MJPEG 2 x 3 distinct frames 480x270, DOM native adapter, view exit + share revoked clients 1->0, restricted details/seek denied",
            flush=True,
        )
    finally:
        process.stdin.close()
        try:
            await asyncio.wait_for(process.wait(), 10)
        except TimeoutError:
            process.kill()
            await process.wait()
            raise
        finally:
            if restore:
                await share([user])
    assert process.returncode == 0
