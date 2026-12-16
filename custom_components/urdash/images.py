"""Owner-approved raster uploads served only through authorized revisions."""

import asyncio
import re
import shutil
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import ClassVar

from aiohttp import web
from homeassistant.components.http import KEY_HASS, KEY_HASS_USER, HomeAssistantView
from PIL import Image, ImageOps, UnidentifiedImageError

from .contract import Problem
from .projects import access

IMAGE_BYTES = 8 * 1024**2
PROJECT_BYTES = 64 * 1024**2
PIXELS = 16_000_000
FORMATS = ("JPEG", "PNG", "WEBP")


def clean_image(data):
    if not 0 < len(data) <= IMAGE_BYTES:
        raise ValueError("Choose an image no larger than 8 MiB.")
    try:
        with Image.open(BytesIO(data), formats=FORMATS) as source:
            if (
                source.width * source.height > PIXELS
                or getattr(source, "n_frames", 1) != 1
            ):
                raise ValueError("Choose a still image of at most 16 megapixels.")
            source.load()
            oriented = ImageOps.exif_transpose(source).convert("RGBA")
            return Image.frombytes("RGBA", oriented.size, oriented.tobytes())
    except (OSError, UnidentifiedImageError, Image.DecompressionBombError, SyntaxError):
        raise ValueError("Choose a valid JPEG, PNG, or WebP image.") from None


def decode_image(data):
    clean = clean_image(data)
    output = BytesIO()
    clean.save(output, format="WEBP", quality=88, method=2)
    value = output.getvalue()
    if len(value) > IMAGE_BYTES:
        raise ValueError("The processed image exceeds 8 MiB.")
    return value, (*clean.size, len(value))


def save_file(folder, asset_id, value):
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=folder, delete=False) as file:
        temporary = Path(file.name)
        try:
            file.write(value)
            file.flush()
            temporary.replace(folder / asset_id)
        finally:
            temporary.unlink(missing_ok=True)


def lookup(request, project, *, write=False):
    hass = request.app[KEY_HASS]
    user = request[KEY_HASS_USER]
    runtime = hass.data.get("urdash")
    if not user.is_active or not runtime or not re.fullmatch(r"[a-f0-9]{32}", project):
        raise web.HTTPNotFound
    projects = runtime["projects"]
    try:
        record = access(projects.records, project, user.id, write=write)
    except Problem:
        raise web.HTTPNotFound from None
    return hass, user, projects, record


class UrDashImages(HomeAssistantView):
    url = "/api/urdash/images/{project}"
    extra_urls: ClassVar[list[str]] = ["/api/urdash/images/{project}/{asset}"]
    name = "api:urdash:images"

    async def post(self, request, project, asset=None):
        hass, user, projects, record = lookup(request, project, write=True)
        if asset is not None:
            raise web.HTTPNotFound
        label = request.query.get("label", "").strip()
        if not 0 < len(label) <= 120 or not label.isprintable():
            return self.json_message(
                "Supply an image description of at most 120 characters.", 400
            )
        async with hass.data["urdash"]["image_uploads"]:
            data = bytearray()
            try:
                async with asyncio.timeout(30):
                    async for block in request.content.iter_chunked(65536):
                        data.extend(block)
                        if len(data) > IMAGE_BYTES:
                            return self.json_message(
                                "Choose an image no larger than 8 MiB.", 413
                            )
            except TimeoutError:
                return self.json_message("Image upload timed out.", 408)
            try:
                value, (width, height, length) = await hass.async_add_executor_job(
                    decode_image, data
                )
            except ValueError as problem:
                return self.json_message(str(problem), 400)
            key = "img_" + sha256(value).hexdigest()
            approved = {
                "id": key,
                "label": label,
                "width": width,
                "height": height,
                "size": length,
            }
            folder = Path(hass.config.path(".storage", "urdash.v3.images", project))

            async def store():
                await hass.async_add_executor_job(save_file, folder, key, value)
                return lambda: hass.async_add_executor_job((folder / key).unlink, True)

            try:
                asset = await projects.approve_image(
                    project, user.id, record["version"], approved, PROJECT_BYTES, store
                )
            except Problem as problem:
                return self.json_message(str(problem), 409)
        return self.json(asset)

    async def get(self, request, project, asset=None):
        hass, user, _, record = lookup(request, project)
        preview = request.query.get("preview") == "1"
        pointer = "draft" if preview else "published"
        revision = request.query.get("revision")

        def can_read(record):
            if preview and record["owner"] != user.id:
                return False
            if (
                not revision
                or record[pointer] != revision
                or asset not in record.get("images", {})
            ):
                return False
            document = record["revisions"][revision]["document"]
            return document.get("assets", {}).get(asset, {}).get("type") == "image"

        if not can_read(record):
            raise web.HTTPNotFound
        path = Path(hass.config.path(".storage", "urdash.v3.images", project, asset))
        try:
            value = await hass.async_add_executor_job(path.read_bytes)
        except FileNotFoundError:
            raise web.HTTPNotFound from None
        _, _, _, latest = lookup(request, project)
        if not can_read(latest):
            raise web.HTTPNotFound
        return web.Response(
            body=value,
            content_type="image/webp",
            headers={
                "Cache-Control": "private, no-store",
                "X-Content-Type-Options": "nosniff",
            },
        )


async def remove_images(hass, project):
    path = Path(hass.config.path(".storage", "urdash.v3.images", project))
    await hass.async_add_executor_job(shutil.rmtree, path, True)
