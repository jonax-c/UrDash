"""UrDash sidebar integration."""

import asyncio
import json
from functools import partial
from pathlib import Path

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.json import save_json

from .confirmation import Confirmations
from .images import UrDashImages
from .jobs import GenerationJobs
from .projects import Projects
from .provider import DEFAULT_MODEL, OpenAIProvider
from .reference_upload import UrDashReferenceGeneration
from .transfer import UrDashTransfer
from .websocket import StateWatches, register

DOMAIN = "urdash"


def _load(path):
    if not path.exists():
        return {}
    data = json.loads(path.read_bytes())
    if data["version"] != 1:
        raise ValueError(
            "Unsupported UrDash storage version. Restore a compatible integration."
        )
    return data["projects"]


async def async_setup(hass, config):
    assets = Path(__file__).parent / "frontend"
    await hass.http.async_register_static_paths(
        [StaticPathConfig("/urdash-assets", str(assets), False)]
    )
    frontend.add_extra_js_url(hass, "/urdash-assets/brand.js")
    frontend.add_extra_js_url(hass, "/urdash-assets/lovelace.js")
    register(hass)
    hass.http.register_view(UrDashImages)
    hass.http.register_view(UrDashReferenceGeneration)
    hass.http.register_view(UrDashTransfer)
    return True


async def async_setup_entry(hass, entry):
    path = Path(hass.config.path(".storage", "urdash.v3.projects"))

    async def persist(records):
        await hass.async_add_executor_job(
            partial(
                save_json,
                str(path),
                {"version": 1, "projects": records},
                private=True,
                atomic_writes=True,
            )
        )

    projects = Projects(await hass.async_add_executor_job(_load, path), persist)
    provider = None
    if entry.options.get("provider") == "openai":
        provider = OpenAIProvider(
            async_get_clientsession(hass),
            entry.options["api_key"],
            entry.options.get("model", DEFAULT_MODEL),
            entry.options.get("base_url", ""),
        )
    jobs = GenerationJobs(projects, provider, hass.async_create_task)
    await jobs.recover()
    hass.data[DOMAIN] = {
        "projects": projects,
        "jobs": jobs,
        "image_uploads": asyncio.Semaphore(2),
        "watches": StateWatches(hass, entry),
        "confirmations": Confirmations(),
    }
    await panel_custom.async_register_panel(
        hass,
        DOMAIN,
        "urdash-panel",
        sidebar_title="UrDash",
        sidebar_icon="urdash:mark",
        module_url="/urdash-assets/panel.js",
    )
    return True


async def async_unload_entry(hass, entry):
    runtime = hass.data[DOMAIN]
    await runtime["jobs"].close()
    hass.data.pop(DOMAIN)
    for listener in tuple(runtime["projects"].listeners):
        listener(None)
    frontend.async_remove_panel(hass, DOMAIN)
    return True
