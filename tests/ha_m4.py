"""Exercise the packaged M4 publication and recovery paths against HA."""

from copy import deepcopy
from io import BytesIO

from PIL import Image, ImageDraw

CARD_PATH = "urdash-m4-qa"
RESOURCE = "/urdash-assets/lovelace.js"


async def prepare_m4(
    owner, viewer, viewer_id, viewer_token, session, url, headers, scope, wait_job
):
    created = await owner.request(
        "urdash/projects/create",
        title="M4 Floor Plan",
        brief="Show a floor plan with approved room controls and kitchen temperature.",
        scope=scope,
    )
    project = {"projectId": created["projectId"]}
    image = Image.new("RGB", (600, 360), "#e4ebdf")
    draw = ImageDraw.Draw(image)
    for x, y in ((5, 5), (304, 5), (5, 184), (304, 184)):
        draw.rectangle((x, y, x + 289, y + 171), outline="#52746c", width=4)
    photo = BytesIO()
    image.save(photo, "PNG")
    async with session.post(
        url + "/api/urdash/images/" + project["projectId"],
        params={"label": "Test floor plan"},
        headers=headers,
        data=photo.getvalue(),
    ) as response:
        assert response.status == 200
        approved = await response.json()

    job = await wait_job(owner, project, expectedVersion=2)
    assert job["status"] == "completed", job.get("diagnostic")
    original = job["revisionId"]
    document = (
        await owner.request("urdash/revisions/get", **project, revisionId=original)
    )["document"]
    floor = document["views"][0]["root"]
    assert floor["type"] == "floorPlan" and len(floor["panels"]) == 3
    assert floor["backdrop"]["assetId"] == approved["id"]
    published = await owner.request(
        "urdash/publication/publish",
        **project,
        revisionId=original,
        expectedVersion=job["version"],
        operationId="m4-floor-base",
    )
    await viewer.request(
        "urdash/dashboard/subscribe", **project, preview=False, error="not_found"
    )
    shared = await owner.request(
        "urdash/projects/share",
        **project,
        expectedVersion=published["version"],
        viewers=[viewer_id],
    )
    regions = {panel["id"]: dict(panel["region"]) for panel in floor["panels"]}
    first, second = list(regions)[:2]
    edit = {
        **project,
        "expectedVersion": shared["version"],
        "revisionId": original,
        "nodeId": floor["id"],
    }
    await viewer.request(
        "urdash/revisions/floor_plan", **edit, regions=regions, error="forbidden"
    )
    await owner.request(
        "urdash/revisions/floor_plan",
        **edit,
        regions={**regions, first: regions[second]},
        error="invalid_document",
    )
    regions[first]["x"] += 1
    moved = await owner.request("urdash/revisions/floor_plan", **edit, regions=regions)
    await owner.request(
        "urdash/revisions/floor_plan", **edit, regions=regions, error="stale_revision"
    )
    assert (await owner.request("urdash/projects/get", **project))[
        "published"
    ] == original
    revision = moved["revisionId"]
    updated = (
        await owner.request("urdash/revisions/get", **project, revisionId=revision)
    )["document"]
    assert (
        updated["bindings"] == document["bindings"]
        and updated["actions"] == document["actions"]
    )
    assert updated["views"][0]["root"]["panels"][0]["region"] == regions[first]

    export_path = f"{url}/api/urdash/projects/{project['projectId']}/export/{revision}"
    async with session.get(export_path) as response:
        assert response.status == 401
    async with session.get(
        export_path, headers={"Authorization": "Bearer " + viewer_token}
    ) as response:
        assert response.status == 404
    async with session.get(export_path, headers=headers) as response:
        assert response.status == 200, await response.text()
        assert response.headers["Cache-Control"] == "private, no-store"
        bundle = await response.json()
    assert set(bundle) == {"format", "version", "document", "photos"}
    assert bundle["document"] == updated and list(bundle["photos"]) == [approved["id"]]
    import_path = url + "/api/urdash/project-import"
    before = await owner.request("urdash/projects/list")
    corrupt = deepcopy(bundle)
    corrupt["photos"][approved["id"]]["data"] = "YWJj"
    for options in (
        {"scope": scope[:-1], "bundle": bundle},
        {"scope": scope, "bundle": corrupt},
    ):
        async with session.post(import_path, headers=headers, json=options) as response:
            assert response.status == 400, await response.text()
    assert await owner.request("urdash/projects/list") == before
    async with session.post(
        import_path, headers=headers, json={"scope": scope, "bundle": bundle}
    ) as response:
        assert response.status == 201, await response.text()
        recovered = await response.json()
    draft = {"projectId": recovered["projectId"]}
    assert draft != project
    details = await owner.request("urdash/projects/get", **draft)
    assert details["published"] is None and details["viewers"] == []
    await viewer.request("urdash/projects/get", **draft, error="not_found")
    restored = await owner.request(
        "urdash/revisions/get", **draft, revisionId=recovered["revisionId"]
    )
    assert restored["document"] == updated
    await owner.request(
        "urdash/projects/update",
        **draft,
        expectedVersion=recovered["version"],
        title="M4 Recovered Draft",
    )
    async with session.get(
        f"{url}/api/urdash/images/{draft['projectId']}/{approved['id']}",
        params={"preview": "1", "revision": recovered["revisionId"]},
        headers=headers,
    ) as response:
        assert response.status == 200

    await owner.request(
        "urdash/publication/publish",
        **project,
        revisionId=revision,
        expectedVersion=moved["version"],
        operationId="m4-floor-moved",
    )
    await owner.request("lovelace/resources/create", res_type="module", url=RESOURCE)
    await owner.request(
        "lovelace/dashboards/create",
        title="UrDash M4 QA",
        url_path=CARD_PATH,
        show_in_sidebar=True,
        require_admin=False,
    )
    card = {
        "views": [
            {
                "title": "Floor plan",
                "path": "floor",
                "cards": [
                    {"type": "custom:urdash-dashboard", "project": project["projectId"]}
                ],
            }
        ]
    }
    await owner.request("lovelace/config/save", url_path=CARD_PATH, config=card)
    return project, original, revision, recovered, card


async def verify_m4_restart(
    owner, viewer, viewer_id, session, url, state, folder, headers
):
    project, original, revision, recovered, card = state
    listed = await owner.request("lovelace/resources/list")
    assert any(
        resource["url"] == RESOURCE and resource["type"] == "module"
        for resource in listed
    )
    assert await viewer.request("lovelace/config", url_path=CARD_PATH) == card
    async with session.get(url + RESOURCE) as response:
        assert response.status == 200 and "urdash-dashboard" in await response.text()
    for route in (f"/{CARD_PATH}/floor", "/urdash/" + project["projectId"]):
        async with session.get(url + route) as response:
            assert response.status == 200
    recovered_project = await owner.request(
        "urdash/projects/get", projectId=recovered["projectId"]
    )
    assert (
        recovered_project["draft"] == recovered["revisionId"]
        and recovered_project["published"] is None
    )
    await viewer.request("urdash/dashboard/subscribe", **project, preview=False)
    snapshot = await viewer.event("snapshot")
    assert snapshot["revisionId"] == revision
    asset_id = snapshot["document"]["views"][0]["root"]["backdrop"]["assetId"]
    photo_url = f"{url}/api/urdash/images/{project['projectId']}/{asset_id}"
    photo_params = {"revision": revision, "preview": "0"}
    async with session.get(photo_url, params=photo_params, headers=headers) as response:
        assert response.status == 200 and response.content_type == "image/webp"
        with Image.open(BytesIO(await response.read())) as photo:
            assert photo.size == (600, 360)
            photo.load()
    file = folder / ".storage" / "urdash.v3.images" / project["projectId"] / asset_id
    temporarily_missing = file.with_suffix(".held")
    file.rename(temporarily_missing)
    try:
        async with session.get(
            photo_url, params=photo_params, headers=headers
        ) as response:
            assert response.status == 404
        info = await owner.request("urdash/projects/get", **project)
        assert info["published"] == revision
    finally:
        temporarily_missing.rename(file)
    action_node = next(
        node
        for panel in snapshot["document"]["views"][0]["root"]["panels"]
        for node in panel["root"]["children"]
        if node.get("actionId") and node["type"] == "switch"
    )
    action = {
        **project,
        "revisionId": revision,
        "actionId": action_node["actionId"],
        "input": True,
    }
    meta = await owner.request("urdash/projects/get", **project)
    restored = await owner.request(
        "urdash/publication/restore",
        **project,
        revisionId=original,
        expectedVersion=meta["version"],
        operationId="m4-floor-restore",
    )
    assert (await viewer.event("snapshot"))["revisionId"] == original
    await viewer.request("urdash/actions/invoke", **action, error="stale_revision")
    restored = await owner.request(
        "urdash/publication/restore",
        **project,
        revisionId=revision,
        expectedVersion=restored["version"],
        operationId="m4-floor-restore-current",
    )
    assert (await viewer.event("snapshot"))["revisionId"] == revision
    await owner.request(
        "urdash/projects/share",
        **project,
        expectedVersion=restored["version"],
        viewers=[],
    )
    assert (await viewer.event("closed"))["code"] == "not_found"
    await viewer.request("urdash/actions/invoke", **action, error="not_found")
    meta = await owner.request("urdash/projects/get", **project)
    await owner.request(
        "urdash/projects/share",
        **project,
        expectedVersion=meta["version"],
        viewers=[viewer_id],
    )
    print(
        "PASS floor edit, published photo and missing-file fallback, owner-only export, damaged and denied import rollback, private photo round-trip, Lovelace resource/config, restart, restore and viewer revocation",
        flush=True,
    )
