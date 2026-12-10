"""Authenticated commands for project generation, revisions and dashboard operation."""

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
from .projection import project_view
from .projects import access, find_revision

ID = vol.All(str, vol.Length(min=1, max=96))
SHORT = vol.All(str, vol.Strip, vol.Length(min=1, max=160))
BRIEF = vol.All(str, vol.Strip, vol.Length(min=1, max=4000))
VERSION = vol.All(int, vol.Range(min=1))
PID = {"projectId": ID}
WRITE = {**PID, "expectedVersion": VERSION}
SCOPE = vol.All([ID], vol.Length(min=1, max=128))
PROJECT_FIELDS = {"title": SHORT, "brief": BRIEF, "scope": SCOPE}
PUBLISH = {**WRITE, "revisionId": ID, "operationId": ID}
COMMANDS = {
    "capabilities/list": {
        vol.Optional("search"): SHORT,
        vol.Optional("area"): SHORT,
        vol.Optional("domain"): ID,
        vol.Optional("cursor"): ID,
        vol.Optional("limit"): vol.All(int, vol.Range(min=1, max=128)),
    },
    "generation/provider": {},
    "projects/list": {},
    "projects/get": PID,
    "projects/create": PROJECT_FIELDS,
    "projects/update": {
        **WRITE,
        **{vol.Optional(k): v for k, v in PROJECT_FIELDS.items()},
    },
    "projects/delete": WRITE,
    "revisions/list": PID,
    "revisions/get": {**PID, "revisionId": ID},
    "revisions/checkout": {**WRITE, "revisionId": ID},
    "projects/share": {**WRITE, "viewers": vol.All([ID], vol.Length(max=128))},
    "generation/start": {
        **WRITE,
        vol.Optional("brief"): BRIEF,
        vol.Optional("baseRevisionId"): ID,
        vol.Optional("viewId"): ID,
        vol.Optional("nodeId"): ID,
        vol.Optional("styleOnly"): bool,
    },
    "generation/status": {**PID, "jobId": ID},
    "generation/cancel": {**PID, "jobId": ID},
    "publication/publish": PUBLISH,
    "publication/restore": PUBLISH,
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
        schema.update(
            {vol.Required(k) if isinstance(k, str) else k: v for k, v in fields.items()}
        )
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
        current = catalog(hass, user)
        search = msg.get("search", "").casefold()
        domain, area = msg.get("domain"), msg.get("area")
        matching = {
            key: item
            for key, item in sorted(current.items())
            if (not domain or key.split(".")[0] == domain)
            and (not area or item["area"].casefold() == area.casefold())
            and search
            in " ".join((key, item["label"], item["area"], item["device"])).casefold()
        }
        if "cursor" in msg or "limit" in msg:
            keys = [key for key in matching if key > msg.get("cursor", "")]
            limit = msg.get("limit", 128)
            return {
                "entities": {key: matching[key] for key in keys[:limit]},
                "cursor": keys[limit - 1] if len(keys) > limit else None,
            }
        return matching
    if name == "generation/provider":
        return {"name": "openai" if jobs.provider else "deterministic"}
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

    def current_catalog(scope):
        return catalog(hass, user, scope)

    if name == "projects/update":
        changes = {key: msg[key] for key in PROJECT_FIELDS if key in msg}
        if not changes:
            raise Problem("invalid_input", "No project changes supplied.")
        return await projects.update(
            pid, actor, msg["expectedVersion"], changes, current_catalog
        )
    if name == "projects/delete":
        result = await projects.delete(pid, actor, msg["expectedVersion"])
        if (job := p.get("job")) and (task := jobs.tasks.get(job["jobId"])):
            task.cancel()
        return result
    if name == "revisions/list":
        return [
            {
                key: revision.get(key)
                for key in ("id", "parent", "created", "provenance")
            }
            for revision in sorted(
                p["revisions"].values(), key=lambda r: r["created"], reverse=True
            )
        ]
    if name == "revisions/get":
        return find_revision(p, msg["revisionId"])
    if name == "revisions/checkout":
        return await projects.checkout(
            pid, actor, msg["expectedVersion"], msg["revisionId"]
        )
    if name == "projects/share":
        for viewer in set(msg["viewers"]):
            target = await hass.auth.async_get_user(viewer)
            if not target or target.system_generated or not target.is_active:
                raise Problem("invalid_input", "Unknown viewer.")
        return await projects.share(pid, actor, msg["expectedVersion"], msg["viewers"])
    if name in ("publication/publish", "publication/restore"):
        return await projects.publish(
            pid,
            actor,
            msg["expectedVersion"],
            msg["revisionId"],
            msg["operationId"],
            current_catalog,
            kind=name.split("/")[1],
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
        if not msg.get("baseRevisionId") and any(
            msg.get(key) for key in ("viewId", "nodeId", "styleOnly")
        ):
            raise Problem("invalid_input", "Select an existing draft for refinement.")
        return await jobs.start(pid, actor, msg, current_catalog)
    if name == "generation/cancel":
        return await jobs.cancel(pid, actor, msg["jobId"])
    return jobs.status(p, msg["jobId"])
