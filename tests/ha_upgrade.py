"""Verify an upgrade and rollback using two v3 archives and a local provider."""

import argparse
import asyncio
import json
import secrets
import shutil
import socket
import tempfile
from pathlib import Path
from zipfile import ZipFile

from aiohttp import ClientSession, ClientTimeout, web
from aiohttp.test_utils import TestServer
from ha_acceptance import (
    ROOT,
    Client,
    check_service_catalog,
    instance,
    post,
    ready,
    token,
    wait_job,
)

SCOPE = ["light.kitchen_lamp", "sensor.kitchen_temperature"]
MODEL = "fixture/custom:upgrade"


def install(folder, package):
    with ZipFile(package) as archive:
        files = [entry.filename for entry in archive.infolist() if not entry.is_dir()]
        assert files and archive.testzip() is None
        assert all(
            Path(name).parts[:2] == ("custom_components", "urdash")
            and ".." not in Path(name).parts
            for name in files
        )
        component = folder / "custom_components/urdash"
        if component.exists():
            shutil.rmtree(component)
        archive.extractall(folder, members=files)


async def provider_check(session, url, headers, entry_id, mock_url, secret=None):
    endpoint = url + "/api/config/config_entries/options/flow"
    form = await post(session, endpoint, headers=headers, json={"handler": entry_id})
    fields = {field["name"]: field for field in form["data_schema"]}
    assert "default" not in fields["api_key"]
    if secret is None:
        assert fields["model"]["default"] == MODEL
        assert fields["base_url"]["description"]["suggested_value"] == mock_url
    step = endpoint + "/" + form["flow_id"]
    options = {"provider": "openai", "model": MODEL, "base_url": mock_url}
    if secret is not None:
        options["api_key"] = secret
    await post(session, step, headers=headers, json=options)
    check = await post(
        session, step, headers=headers, json={"next_step_id": "test_connection"}
    )
    assert "Connection successful" in check["description_placeholders"]["result"]
    if secret is not None:
        saved = await post(
            session, step, headers=headers, json={"next_step_id": "save"}
        )
        assert saved["type"] == "create_entry"
    else:
        async with session.delete(step, headers=headers) as response:
            response.raise_for_status()


async def create_project(client):
    async with asyncio.timeout(25):
        while (
            not set(SCOPE) <= (await client.request("urdash/capabilities/list")).keys()
        ):
            await asyncio.sleep(0.2)
    created = await client.request(
        "urdash/projects/create",
        title="Upgrade fixture",
        brief="Show kitchen temperature and light.",
        scope=SCOPE,
    )
    project = {"projectId": created["projectId"]}
    published = await wait_job(client, project, expectedVersion=1)
    assert published["status"] == "completed"
    await client.request(
        "urdash/publication/publish",
        **project,
        expectedVersion=2,
        revisionId=published["revisionId"],
        operationId="upgrade",
    )
    draft = await wait_job(client, project, expectedVersion=3)
    assert (
        draft["status"] == "completed"
        and draft["revisionId"] != published["revisionId"]
    )
    return project, {True: draft["revisionId"], False: published["revisionId"]}


async def verify_versions(client, project, revisions):
    documents = {}
    for preview, revision in revisions.items():
        await client.request("urdash/dashboard/subscribe", **project, preview=preview)
        event = await client.event("snapshot")
        assert event["revisionId"] == revision
        assert any(value.get("value") == 22.5 for value in event["values"].values())
        documents[preview] = event["document"]
    return documents


async def run(baseline, candidate):
    fixture_key = secrets.token_urlsafe(24)
    probes = 0

    async def receive(request):
        nonlocal probes
        payload = await request.json()
        assert request.headers["Authorization"] == "Bearer " + fixture_key
        assert payload["model"] == MODEL
        assert json.loads(payload["input"]) == {"ok": True}
        probes += 1
        return web.json_response(
            {
                "status": "completed",
                "output": [
                    {
                        "type": "message",
                        "content": [{"type": "output_text", "text": '{"ok":true}'}],
                    },
                ],
            }
        )

    mock_app = web.Application()
    mock_app.router.add_post("/custom/v1/responses", receive)
    with tempfile.TemporaryDirectory(prefix="urdash-v3-upgrade-") as directory:
        folder = Path(directory)
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            port = listener.getsockname()[1]
        url = f"http://127.0.0.1:{port}"
        config = (
            (ROOT / "tests/ha/configuration.yaml")
            .read_text()
            .replace("18123", str(port))
        )
        (folder / "configuration.yaml").write_text(config)
        async with (
            TestServer(mock_app) as mock,
            ClientSession(timeout=ClientTimeout(total=40)) as session,
        ):
            mock_url = str(mock.make_url("/custom/v1"))
            for index, (phase, package) in enumerate(
                (
                    ("M2 baseline", baseline),
                    ("M3 upgrade", candidate),
                    ("M2 rollback", baseline),
                )
            ):
                install(folder, package)
                async with instance(folder, url, session):
                    if index == 0:
                        user = await post(
                            session,
                            url + "/api/onboarding/users",
                            json={
                                "name": "QA Owner",
                                "username": "owner",
                                "password": secrets.token_urlsafe(20),
                                "language": "en",
                                "client_id": url + "/",
                            },
                        )
                        access = await token(session, url, user["auth_code"])
                        headers = {"Authorization": "Bearer " + access}
                        flow = await post(
                            session,
                            url + "/api/config/config_entries/flow",
                            headers=headers,
                            json={"handler": "urdash", "show_advanced_options": False},
                        )
                        await post(
                            session,
                            url + "/api/config/config_entries/flow/" + flow["flow_id"],
                            headers=headers,
                            json={},
                        )
                    client = await Client.connect(session, url, access)
                    await ready(client)
                    await check_service_catalog(client)
                    [entry] = await client.request(
                        "config_entries/get", domain="urdash"
                    )
                    if index == 0:
                        entry_id = entry["entry_id"]
                        project, revisions = await create_project(client)
                        documents = await verify_versions(client, project, revisions)
                        await provider_check(
                            session, url, headers, entry_id, mock_url, fixture_key
                        )
                    else:
                        assert entry["entry_id"] == entry_id
                        assert await client.request("urdash/generation/provider") == {
                            "name": "openai"
                        }
                        assert (
                            await verify_versions(client, project, revisions)
                            == documents
                        )
                        await provider_check(session, url, headers, entry_id, mock_url)
                    await client.ws.close()
                print(
                    phase
                    + ": project, distinct draft and publication, config entry and provider probe OK",
                    flush=True,
                )
    assert probes == 3


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    asyncio.run(run(args.baseline, args.candidate))
