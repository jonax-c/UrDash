"""Portable, owner-authorized snapshots and private draft recovery."""

import asyncio
import base64
import json
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from typing import ClassVar

from aiohttp import web
from homeassistant.components.http import KEY_HASS, KEY_HASS_USER, HomeAssistantView
from PIL import Image

from .contract import CONTRACT, Problem, record, require, validate
from .devices import catalog
from .images import IMAGE_BYTES, PIXELS, lookup, remove_images, save_file
from .projects import find_revision, validate_project_document

FORMAT = "urdash-project"
MAX_TRANSFER = 24 * 1024**2
MAX_BUNDLE = MAX_TRANSFER - 65536  # Leave room for the confirmed entity scope.


def encode_bundle(project, document, folder):
    photos = {}
    total = 0
    for asset_id, asset in document.get("assets", {}).items():
        if asset["type"] != "image":
            continue
        photo = project["images"][asset_id]
        total += 4 * ((photo["size"] + 2) // 3)
        if total > MAX_BUNDLE:
            raise Problem(
                "transfer_too_large", "The revision exceeds the 24 MiB export limit."
            )
        with (folder / asset_id).open("rb") as source:
            contents = source.read(IMAGE_BYTES + 1)
        if (
            len(contents) != photo["size"]
            or asset_id != "img_" + sha256(contents).hexdigest()
        ):
            raise Problem(
                "invalid_document", "An approved photo is missing or damaged."
            )
        photos[asset_id] = {
            "label": photo["label"],
            "data": base64.b64encode(contents).decode("ascii"),
        }
    result = json.dumps(
        {"format": FORMAT, "version": 1, "document": document, "photos": photos},
        ensure_ascii=False,
    ).encode()
    if len(result) > MAX_BUNDLE:
        raise Problem(
            "transfer_too_large", "The revision exceeds the 24 MiB export limit."
        )
    return result


def parse_import(raw):
    try:
        incoming = json.loads(raw)
    except (ValueError, RecursionError):
        raise Problem(
            "invalid_document", "Choose a valid UrDash project JSON file."
        ) from None
    record(incoming, "$", ("scope", "bundle"))
    scope = incoming["scope"]
    require(
        isinstance(scope, list)
        and 0 < len(scope) <= CONTRACT["maxBindings"]
        and all(isinstance(entity, str) and 0 < len(entity) <= 255 for entity in scope),
        "$.scope",
        "Select the available entities to approve for this import",
    )
    bundle = incoming["bundle"]
    record(bundle, "$.bundle", ("format", "version", "document", "photos"))
    require(
        bundle["format"] == FORMAT
        and type(bundle["version"]) is int
        and bundle["version"] == 1,
        "$.bundle",
        "Unsupported UrDash project export version",
    )
    return scope, bundle


def clean_webp(contents, asset):
    """Preserve the approved hash while rejecting metadata and non-still containers."""
    end = len(contents)
    if not (
        12 < end <= IMAGE_BYTES
        and contents[:4] == b"RIFF"
        and contents[8:12] == b"WEBP"
        and int.from_bytes(contents[4:8], "little") + 8 == end
    ):
        return False
    offset = 12
    while offset + 8 <= end:
        if contents[offset : offset + 4] not in (b"VP8 ", b"VP8L", b"VP8X", b"ALPH"):
            return False
        length = int.from_bytes(contents[offset + 4 : offset + 8], "little")
        offset += 8 + length + length % 2
    if offset != end:
        return False
    try:
        with Image.open(BytesIO(contents), formats=("WEBP",)) as image:
            if (
                image.size != (asset["width"], asset["height"])
                or image.width * image.height > PIXELS
                or image.n_frames != 1
            ):
                return False
            image.load()
    except (OSError, ValueError, Image.DecompressionBombError):
        return False
    return True


def decode_photos(document, photos):
    expected = {
        key: asset
        for key, asset in document.get("assets", {}).items()
        if asset["type"] == "image"
    }
    record(photos, "$.bundle.photos", tuple(expected))
    images, files = {}, {}
    for key, asset in expected.items():
        path = "$.bundle.photos." + key
        photo = photos[key]
        record(photo, path, ("label", "data"))
        label, data = photo["label"], photo["data"]
        require(
            isinstance(label, str)
            and 0 < len(label.strip()) <= 120
            and label.isprintable(),
            path,
            "Invalid photo description",
        )
        require(
            isinstance(data, str) and len(data) <= 4 * ((IMAGE_BYTES + 2) // 3),
            path,
            "Invalid photo payload",
        )
        try:
            value = base64.b64decode(data, validate=True)
        except ValueError:
            raise Problem("invalid_document", "Invalid photo encoding", path) from None
        require(
            key == "img_" + sha256(value).hexdigest() and clean_webp(value, asset),
            path,
            "Invalid or damaged portable photo",
        )
        files[key] = value
        images[key] = {
            "id": key,
            "label": label.strip(),
            "width": asset["width"],
            "height": asset["height"],
            "size": len(value),
        }
    return images, files


class UrDashTransfer(HomeAssistantView):
    url = "/api/urdash/project-import"
    extra_urls: ClassVar[list[str]] = [
        "/api/urdash/projects/{project}/export/{revision}"
    ]
    name = "api:urdash:transfer"

    async def get(self, request, project=None, revision=None):
        if project is None:
            raise web.HTTPNotFound
        hass, user, _, p = lookup(request, project, write=True)
        folder = Path(hass.config.path(".storage", "urdash.v3.images", project))
        async with hass.data["urdash"]["image_uploads"]:
            try:
                document = find_revision(p, revision)["document"]
                validate_project_document(p, document, catalog(hass, user, p["scope"]))
                result = await hass.async_add_executor_job(
                    encode_bundle, p, document, folder
                )
                _, _, _, latest = lookup(request, project, write=True)
                if latest["version"] != p["version"]:
                    return self.json_message(
                        "Project changed. Refresh and export again.", 409
                    )
                validate_project_document(
                    latest, document, catalog(hass, user, latest["scope"])
                )
            except FileNotFoundError:
                return self.json_message("An approved photo is missing.", 409)
            except Problem as error:
                code = (
                    413
                    if error.code == "transfer_too_large"
                    else 404
                    if error.code == "not_found"
                    else 409
                )
                return self.json_message(str(error), code)
        return web.Response(
            body=result,
            content_type="application/json",
            headers={
                "Content-Disposition": 'attachment; filename="urdash-project.json"',
                "Cache-Control": "private, no-store",
                "X-Content-Type-Options": "nosniff",
            },
        )

    async def post(self, request, project=None, revision=None):
        hass, user = request.app[KEY_HASS], request[KEY_HASS_USER]
        runtime = hass.data.get("urdash")
        if project is not None or not runtime or not user.is_active:
            raise web.HTTPNotFound
        async with runtime["image_uploads"]:
            raw = bytearray()
            try:
                async with asyncio.timeout(30):
                    async for block in request.content.iter_chunked(65536):
                        raw.extend(block)
                        if len(raw) > MAX_TRANSFER:
                            return self.json_message("The import exceeds 24 MiB.", 413)
                scope, bundle = await hass.async_add_executor_job(parse_import, raw)
                allowed = catalog(hass, user, scope)
                require(
                    set(scope) <= allowed.keys(),
                    "$.scope",
                    "An approved import entity is unavailable",
                )
                document = bundle["document"]
                await hass.async_add_executor_job(validate, document, allowed)
                require(
                    len(document["title"]) <= 160,
                    "$.title",
                    "Use a dashboard title of at most 160 characters",
                )
                images, files = await hass.async_add_executor_job(
                    decode_photos, document, bundle["photos"]
                )

                async def store(pid):
                    folder = Path(hass.config.path(".storage", "urdash.v3.images", pid))
                    for asset_id, value in files.items():
                        await hass.async_add_executor_job(
                            save_file, folder, asset_id, value
                        )

                async def remove(pid):
                    await remove_images(hass, pid)

                def current_catalog(entities):
                    return catalog(hass, user, entities) if user.is_active else {}

                result = await asyncio.shield(
                    hass.async_create_task(
                        runtime["projects"].import_draft(
                            user.id,
                            document,
                            scope,
                            images,
                            current_catalog,
                            store,
                            remove,
                        )
                    )
                )
            except TimeoutError:
                return self.json_message("Project upload timed out.", 408)
            except Problem as error:
                return self.json_message(f"{error.diagnostic['path']}: {error}", 400)
            except OSError:
                return self.json_message("Could not save the imported draft.", 500)
        return self.json(result, status_code=201)
