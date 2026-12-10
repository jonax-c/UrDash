"""Authenticated commands for the first runnable dashboard."""

import asyncio
from datetime import timedelta

import voluptuous as vol
from homeassistant.auth import EVENT_USER_REMOVED, EVENT_USER_UPDATED
from homeassistant.components import websocket_api as ws
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.event import (
    async_track_state_change_event,
    async_track_time_interval,
)

from .contract import CONTRACT, Problem
from .devices import catalog, reading, service_call
from .generation import compose
from .projection import project_view
from .projects import access, check_version, uid

ID = vol.All(str, vol.Length(min=1, max=96))
SHORT = vol.All(str, vol.Strip, vol.Length(min=1, max=160))
BRIEF = vol.All(str, vol.Strip, vol.Length(min=1, max=4000))
VERSION = vol.All(int, vol.Range(min=1))
PID = {"projectId": ID}
WRITE = {**PID, "expectedVersion": VERSION}
COMMANDS = {
    "capabilities/list": {},
    "projects/list": {},
    "projects/get": PID,
    "projects/create": {
        "title": SHORT,
        "brief": BRIEF,
        "scope": vol.All([ID], vol.Length(min=1, max=128)),
    },
    "projects/share": {**WRITE, "viewers": vol.All([ID], vol.Length(max=128))},
    "generation/start": WRITE,
    "generation/status": {**PID, "jobId": ID},
    "generation/cancel": {**PID, "jobId": ID},
    "publication/publish": {**WRITE, "revisionId": ID, "operationId": ID},
    "dashboard/subscribe": {**PID, "preview": bool},
    "actions/invoke": {
        **PID,
        "revisionId": ID,
        "actionId": ID,
        "input": vol.Any(bool, int),
    },
}


def metadata(p, actor):
    public = {
        "id": p["id"],
        "title": p["title"],
        "published": p["published"],
        "owner": actor == p["owner"],
    }
    if public["owner"]:
        public.update(
            {k: p[k] for k in ("brief", "scope", "version", "draft", "viewers")}
        )
        public["diagnostics"] = (
            p["revisions"][p["draft"]]["diagnostics"] if p["draft"] else []
        )
    return public


def subscribe(hass, conn, msg, projects):
    pid = msg["projectId"]
    mid = msg["id"]
    snapshot, entities = project_view(
        hass, projects.records, pid, conn.user, msg["preview"]
    )
    callbacks = []
    stop_states = None

    @callback
    def stop():
        if stop_states:
            stop_states()
        for remove in callbacks:
            remove()
        projects.listeners.discard(project_changed)

    @callback
    def refresh(_=None):
        nonlocal snapshot, entities, stop_states
        try:
            current, allowed = project_view(
                hass, projects.records, pid, conn.user, msg["preview"]
            )
        except Problem as error:
            conn.send_event(mid, {"kind": "closed", "code": error.code})
            conn.subscriptions.pop(mid, None)
            stop()
            return
        if (
            current["document"] != snapshot["document"]
            or current["revisionId"] != snapshot["revisionId"]
        ):
            conn.send_event(mid, current)
        else:
            changed = {
                k: v
                for k, v in current["values"].items()
                if snapshot["values"].get(k) != v
            }
            if changed:
                conn.send_event(
                    mid,
                    {
                        "kind": "update",
                        "revisionId": current["revisionId"],
                        "values": changed,
                    },
                )
        if allowed != entities:
            if stop_states:
                stop_states()
            stop_states = (
                async_track_state_change_event(hass, allowed, refresh)
                if allowed
                else None
            )
        entities, snapshot = allowed, current

    @callback
    def project_changed(changed):
        if changed is None:
            conn.send_event(mid, {"kind": "closed", "code": "not_found"})
            conn.subscriptions.pop(mid, None)
            stop()
        elif changed == pid:
            refresh()

    projects.listeners.add(project_changed)
    if entities:
        stop_states = async_track_state_change_event(hass, entities, refresh)
    callbacks.extend(
        hass.bus.async_listen(event, refresh)
        for event in (EVENT_USER_UPDATED, EVENT_USER_REMOVED)
    )
    callbacks.append(async_track_time_interval(hass, refresh, timedelta(seconds=5)))
    conn.subscriptions[mid] = stop
    conn.send_result(mid)
    conn.send_event(mid, snapshot)


def register(hass):
    for name, fields in COMMANDS.items():
        schema = {vol.Required("type"): "urdash/" + name}
        schema.update({vol.Required(k): v for k, v in fields.items()})
        ws.async_register_command(
            hass, ws.websocket_command(schema)(ws.async_response(handle))
        )


async def handle(hass, conn, msg):
    try:
        result = await dispatch(hass, conn, msg)
        if msg["type"] != "urdash/dashboard/subscribe":
            conn.send_result(msg["id"], result)
    except Problem as e:
        conn.send_error(msg["id"], e.code, str(e))
    except (OSError, HomeAssistantError):
        conn.send_error(
            msg["id"],
            "operation_failed",
            "Operation failed. Refresh the dashboard before retrying.",
        )


async def dispatch(hass, conn, msg):
    runtime = hass.data.get("urdash")
    if not runtime or not conn.user.is_active:
        raise Problem("not_found")
    projects, jobs = runtime["projects"], runtime["jobs"]
    user = conn.user
    actor = user.id
    name = msg["type"].removeprefix("urdash/")
    if name == "capabilities/list":
        return catalog(hass, user)
    if name == "projects/create":
        if set(msg["scope"]) - catalog(hass, user, msg["scope"]).keys():
            raise Problem("capability_unavailable", "Refresh the entity list.")
        return await projects.create(actor, msg["title"], msg["brief"], msg["scope"])
    if name == "projects/list":
        return [
            metadata(p, actor)
            for p in projects.records.values()
            if p["owner"] == actor or (p["published"] and actor in p["viewers"])
        ]
    pid = msg["projectId"]
    p = access(
        projects.records,
        pid,
        actor,
        write=name not in ("projects/get", "actions/invoke", "dashboard/subscribe"),
    )
    if name == "projects/get":
        return metadata(p, actor)
    if name == "projects/share":
        for viewer in set(msg["viewers"]):
            target = await hass.auth.async_get_user(viewer)
            if not target or target.system_generated or not target.is_active:
                raise Problem("invalid_input", "Unknown viewer.")
        return await projects.share(pid, actor, msg["expectedVersion"], msg["viewers"])
    if name == "publication/publish":
        return await projects.publish(
            pid,
            actor,
            msg["expectedVersion"],
            msg["revisionId"],
            msg["operationId"],
            lambda scope: catalog(hass, user, scope),
        )
    if name == "dashboard/subscribe":
        subscribe(hass, conn, msg, projects)
        return None
    if name == "actions/invoke":
        if p["published"] != msg["revisionId"]:
            raise Problem("stale_revision", "Reload the published dashboard.")
        doc = p["revisions"][p["published"]]["document"]
        action = doc["actions"].get(msg["actionId"])
        if not action or action["entityId"] not in p["scope"]:
            raise Problem("forbidden")
        e = action["entityId"]
        if action["operation"] not in catalog(hass, user, [e]).get(e, {}).get(
            "operations", []
        ):
            raise Problem("forbidden")
        if (
            reading(hass, e, CONTRACT["operations"][action["operation"]][0])["status"]
            != "ready"
        ):
            raise Problem("capability_unavailable")
        service, data = service_call(action, msg["input"])
        await hass.services.async_call(
            "light", service, data, blocking=True, context=conn.context(msg)
        )
        return {"status": "accepted"}
    if name == "generation/start":
        check_version(p, msg["expectedVersion"])
        current = jobs.get(pid)
        if current and current["status"] in ("queued", "running"):
            raise Problem("operation_conflict", "Generation already in progress.")
        job = {"jobId": uid(), "status": "queued", "base": p["version"], "actor": actor}
        jobs[pid] = job

        async def generate():
            try:
                job["status"] = "running"
                async with asyncio.timeout(120):
                    doc, diagnostics = compose(p, catalog(hass, user, p["scope"]))
                    job.update(
                        await projects.save_draft(
                            pid, actor, job["base"], doc, diagnostics, job
                        )
                    )
                job["status"] = "completed"
            except asyncio.CancelledError:
                job["status"] = "canceled"
                raise
            except (Problem, TimeoutError, OSError, HomeAssistantError) as err:
                job.update(
                    status="failed",
                    diagnostic=err.diagnostic
                    if isinstance(err, Problem)
                    else {
                        "code": "generation_failed",
                        "severity": "error",
                        "path": "$",
                        "message": "Retry generation.",
                    },
                )

        job["task"] = hass.async_create_task(generate())
        return {"jobId": job["jobId"]}
    job = jobs.get(pid)
    if not job or msg["jobId"] != job["jobId"]:
        raise Problem("not_found")
    if name == "generation/cancel" and job["status"] in ("queued", "running"):
        async with projects.lock:
            if job["status"] in ("queued", "running"):
                job["task"].cancel()
                job["status"] = "canceled"
    return {k: v for k, v in job.items() if k != "task"}
