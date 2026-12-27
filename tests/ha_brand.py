"""Run against a local HA >= 2026.3 with the matching frontend after make build."""

import asyncio
import hashlib
import secrets
import socket
import tempfile
from pathlib import Path
from zipfile import ZipFile

from aiohttp import ClientSession, ClientTimeout
from ha_acceptance import ROOT, Client, instance, post, ready, token


async def verify(folder, url, session):
    initial = await post(
        session,
        url + "/api/onboarding/users",
        json={
            "name": "Brand fixture",
            "username": "owner",
            "password": secrets.token_urlsafe(24),
            "language": "en",
            "client_id": url + "/",
        },
    )
    owner = await token(session, url, initial["auth_code"])
    headers = {"Authorization": "Bearer " + owner}
    endpoint = url + "/api/config/config_entries/flow"
    flow = await post(
        session,
        endpoint,
        headers=headers,
        json={"handler": "urdash", "show_advanced_options": False},
    )
    result = await post(
        session, endpoint + "/" + flow["flow_id"], headers=headers, json={}
    )
    assert result["type"] == "create_entry"
    client = await Client.connect(session, url, owner)
    try:
        config = await client.request("get_config")
        print("Home Assistant", config["version"], flush=True)
        await ready(client)
        brand = await client.request("brands/access_token")
        images = sorted((folder / "custom_components/urdash/brand").glob("*.png"))
        assert len(images) == 8
        routes = ["integration"]
        if tuple(map(int, config["version"].split(".")[:2])) >= (2026, 11):
            routes.append("marketplace")
        for route in routes:
            for image in images:
                path = f"/api/brands/{route}/urdash/{image.name}"
                async with session.get(
                    url + path, params={"token": brand["token"]}, allow_redirects=False
                ) as response:
                    assert response.status == 200, path
                    assert response.content_type == "image/png", path
                    # A successful CDN response can still be a placeholder.
                    data = await response.read()
                    assert (
                        data
                        == image.read_bytes()
                        == (ROOT / image.relative_to(folder)).read_bytes()
                    ), path
                    print(
                        "PASS",
                        path,
                        len(data),
                        hashlib.sha256(data).hexdigest()[:12],
                        flush=True,
                    )
    finally:
        await client.ws.close()


async def main():
    with tempfile.TemporaryDirectory(prefix="urdash-brand-") as path:
        folder = Path(path)
        with ZipFile(ROOT / "dist/urdash.zip") as archive:
            archive.extractall(folder)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        url = f"http://127.0.0.1:{port}"
        (folder / "configuration.yaml").write_text(
            "homeassistant:\n  name: Brand test\n  time_zone: Asia/Taipei\n"
            f"http:\n  server_host: 127.0.0.1\n  server_port: {port}\n"
            "frontend:\nconfig:\nbrands:\n"
        )
        async with (
            ClientSession(timeout=ClientTimeout(total=30)) as session,
            instance(folder, url, session),
        ):
            await verify(folder, url, session)


if __name__ == "__main__":
    asyncio.run(main())
