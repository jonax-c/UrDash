"""UrDash sidebar integration."""

import json
from functools import partial
from pathlib import Path

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.helpers.json import save_json

from .projects import Projects
from .websocket import register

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
    register(hass)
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
    hass.data[DOMAIN] = {"projects": projects, "jobs": {}}
    await panel_custom.async_register_panel(
        hass,
        DOMAIN,
        "urdash-panel",
        sidebar_title="UrDash",
        sidebar_icon="mdi:view-dashboard",
        module_url="/urdash-assets/panel.js",
    )
    return True


async def async_unload_entry(hass, entry):
    runtime = hass.data.pop(DOMAIN)
    for listener in tuple(runtime["projects"].listeners):
        listener(None)
    for job in runtime["jobs"].values():
        if job["status"] in ("running", "queued"):
            job["task"].cancel()
    frontend.async_remove_panel(hass, DOMAIN)
    return True
