"""Authenticated reference-image generation. Uploaded bytes stay in memory."""

import asyncio
import json
from io import BytesIO

import voluptuous as vol
from homeassistant.components.http import KEY_HASS, KEY_HASS_USER, HomeAssistantView
from PIL import Image

from .contract import Problem
from .devices import catalog
from .images import IMAGE_BYTES, clean_image
from .projects import access
from .websocket import ID, PROJECT_BRIEF, PROJECT_FIELDS, VERSION

OPTIONS = {
    vol.Optional("generateAnimations"): bool,
    vol.Optional("locale"): vol.In(("en", "zh-Hant")),
}
NEW = vol.Schema({**PROJECT_FIELDS, **OPTIONS}, required=True)
EXISTING = vol.Schema(
    {
        "projectId": ID,
        "expectedVersion": VERSION,
        vol.Optional("brief"): PROJECT_BRIEF,
        **OPTIONS,
    },
    required=True,
)
METADATA_BYTES = 32 * 1024
JPEG_BYTES = 320 * 1024


def normalize_reference(data):
    source = clean_image(data)
    source.thumbnail((1400, 1400), Image.Resampling.LANCZOS)
    rgb = Image.new("RGB", source.size, "#FFFFFF")
    rgb.paste(source, mask=source.getchannel("A"))
    for size in (1400, 1024, 768):
        rgb.thumbnail((size, size), Image.Resampling.LANCZOS)
        output = BytesIO()
        rgb.save(output, "JPEG", quality=82)
        if output.tell() <= JPEG_BYTES:
            return output.getvalue()
    raise ValueError("The reference has too much detail. Choose a smaller image.")


async def read_part(part, name, limit):
    if part is None or part.name != name:
        raise ValueError("Choose one reference image.")
    value = bytearray()
    while block := await part.read_chunk(65536):
        value.extend(block)
        if len(value) > limit:
            raise Problem(
                "reference_too_large", "Choose a reference image no larger than 8 MiB."
            )
    return value


class UrDashReferenceGeneration(HomeAssistantView):
    url = "/api/urdash/reference-generation"
    name = "api:urdash:reference-generation"

    async def post(self, request):
        hass, user = request.app[KEY_HASS], request[KEY_HASS_USER]
        runtime = hass.data.get("urdash")
        if not user.is_active or not runtime:
            return self.json_message("UrDash is unavailable.", 404)
        jobs, projects = runtime["jobs"], runtime["projects"]
        if jobs.provider is None:
            return self.json_message(
                "Configure an image-capable OpenAI model in UrDash integration settings.",
                409,
            )

        async with runtime["image_uploads"]:
            try:
                async with asyncio.timeout(30):
                    form = await request.multipart()
                    metadata = json.loads(
                        await read_part(await form.next(), "request", METADATA_BYTES)
                    )
                    if not isinstance(metadata, dict):
                        raise TypeError("Invalid reference generation request.")
                    existing = "projectId" in metadata
                    fields = (EXISTING if existing else NEW)(metadata)
                    if existing:
                        project = access(
                            projects.records, fields["projectId"], user.id, write=True
                        )
                        if project["version"] != fields["expectedVersion"]:
                            raise Problem(
                                "stale_revision",
                                "Reload the project before generating again.",
                            )
                    data = await read_part(await form.next(), "image", IMAGE_BYTES)
                    if await form.next() is not None:
                        raise ValueError("Choose one reference image.")
                image = await hass.async_add_executor_job(normalize_reference, data)
                del data
                if not existing:
                    if (
                        set(fields["scope"])
                        - catalog(hass, user, fields["scope"]).keys()
                    ):
                        raise Problem(
                            "capability_unavailable", "Refresh the entity list."
                        )
                    project = await projects.create(
                        user.id, fields["title"], fields["brief"], fields["scope"]
                    )
                    fields["projectId"] = project["projectId"]
                    fields["expectedVersion"] = project["version"]
                job = await jobs.start(
                    fields["projectId"],
                    user.id,
                    fields,
                    lambda scope: catalog(hass, user, scope),
                    reference=image,
                )
            except TimeoutError:
                return self.json_message("Reference upload timed out.", 408)
            except Problem as error:
                status = {"not_found": 404, "reference_too_large": 413}.get(
                    error.code, 409
                )
                return self.json_message(error.diagnostic["message"], status)
            except (
                json.JSONDecodeError,
                UnicodeError,
                vol.Invalid,
                AssertionError,
                TypeError,
            ):
                return self.json_message("Invalid reference generation request.", 400)
            except ValueError as error:
                return self.json_message(str(error), 400)
        return self.json({"projectId": fields["projectId"], **job})
