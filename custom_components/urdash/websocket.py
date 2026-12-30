"""Authenticated commands for project generation, revisions and dashboard operation."""

from datetime import timedelta

import voluptuous as vol
from homeassistant.auth import EVENT_USER_REMOVED, EVENT_USER_UPDATED
from homeassistant.auth.permissions.const import POLICY_READ
from homeassistant.components import websocket_api as ws
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.event import (
    async_track_state_change_event,
    async_track_time_interval,
)

from .contract import Problem
from .covers import library_rows, project_covers
from .devices import action_ready, catalog, permitted, playback, service_call
from .history import read_history
from .images import remove_images
from .interval_data import read_tariff, read_usage
from .manual import fields as editable_fields
from .measurement import SERIES_SOURCES
from .phase_two_runtime import calendar_result, relative_action
from .projection import project_view
from .projects import access, find_revision
from .weather_series import read_forecast

ID = vol.All(str, vol.Length(min=1, max=96))
SHORT = vol.All(str, vol.Strip, vol.Length(min=1, max=160))
BRIEF = vol.All(str, vol.Strip, vol.Length(min=1, max=4000))
VERSION = vol.All(int, vol.Range(min=1))
PID = {"projectId": ID}
WRITE = {**PID, "expectedVersion": VERSION}
SCOPE = vol.All([ID], vol.Length(min=1, max=128))
PROJECT_BRIEF = vol.All(str, vol.Strip, vol.Length(max=4000))
PROJECT_FIELDS = {"title": SHORT, "brief": PROJECT_BRIEF, "scope": SCOPE}
PUBLISH = {**WRITE, "revisionId": ID, "operationId": ID}
FIELD = vol.All(str, vol.Length(min=1, max=225))
COMMANDS = {
    "capabilities/list": {
        vol.Optional("search"): SHORT,
        vol.Optional("area"): SHORT,
        vol.Optional("domain"): ID,
        vol.Optional("cursor"): ID,
        vol.Optional("limit"): vol.All(int, vol.Range(min=1, max=128)),
    },
    "generation/provider": {},
    "settings/animations": {vol.Optional("enabled"): bool},
    "projects/list": {vol.Optional("compact"): bool},
    "projects/library": {},
    "projects/covers": {"projectIds": vol.All([ID], vol.Length(min=1, max=8))},
    "projects/get": PID,
    "projects/create": PROJECT_FIELDS,
    "projects/update": {
        **WRITE,
        **{vol.Optional(k): v for k, v in PROJECT_FIELDS.items()},
    },
    "projects/delete": WRITE,
    "revisions/list": PID,
    "revisions/illustrate": {**WRITE, "baseRevisionId": ID, "viewId": ID},
    "revisions/edit": {
        **WRITE,
        "baseRevisionId": ID,
        "operationId": ID,
        "changes": vol.All(
            [
                vol.Schema(
                    {
                        vol.Required("field"): FIELD,
                        vol.Required("value"): vol.Any(
                            vol.All(str, vol.Length(max=500)),
                            bool,
                            int,
                            None,
                            vol.Schema(
                                {
                                    vol.Required(k): vol.All(
                                        [dict], vol.Length(min=1, max=64)
                                    )
                                    for k in ("banner", "ornament")
                                }
                            ),
                            vol.All([[ID]], vol.Length(min=1, max=128)),
                            vol.Schema(
                                {vol.Required("x"): int, vol.Required("y"): int}
                            ),
                        ),
                        vol.Required("protect"): bool,
                    }
                )
            ],
            vol.Length(min=1, max=64),
        ),
    },
    "revisions/get": {**PID, "revisionId": ID},
    "revisions/checkout": {**WRITE, "revisionId": ID},
    "revisions/floor_plan": {**WRITE, "revisionId": ID, "nodeId": ID, "regions": dict},
    "projects/share": {**WRITE, "viewers": vol.All([ID], vol.Length(max=128))},
    "generation/start": {
        **WRITE,
        vol.Optional("brief"): BRIEF,
        vol.Optional("baseRevisionId"): ID,
        vol.Optional("viewId"): ID,
        vol.Optional("nodeId"): ID,
        vol.Optional("styleOnly"): bool,
        vol.Optional("generateAnimations"): bool,
        vol.Optional("release"): vol.All([FIELD], vol.Length(max=64)),
    },
    "generation/status": {**PID, "jobId": ID},
    "generation/cancel": {**PID, "jobId": ID},
    "publication/publish": PUBLISH,
    "publication/restore": PUBLISH,
    "dashboard/subscribe": {**PID, "preview": bool},
    "dashboard/history": {**PID, "preview": bool, "revisionId": ID, "bindingId": ID},
    "dashboard/details": {**PID, "preview": bool, "revisionId": ID, "bindingId": ID},
    "dashboard/calendar": {**PID, "preview": bool, "revisionId": ID, "bindingId": ID},
    "actions/step": {
        **PID,
        "revisionId": ID,
        "actionId": ID,
        "direction": vol.In(("up", "down")),
    },
    "actions/prepare": {
        **PID,
        "revisionId": ID,
        "actionId": ID,
        "input": vol.Any(None, bool, int, float, ID),
    },
    "actions/invoke": {
        **PID,
        "revisionId": ID,
        "actionId": ID,
        "input": vol.Any(None, bool, int, float, ID),
        vol.Optional("confirmation"): ID,
        vol.Optional("track"): ID,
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
        public["images"] = list(p.get("images", {}).values())
        public["diagnostics"] = (
            p["revisions"][p["draft"]]["diagnostics"] if p["draft"] else []
        )
    return public


class StateWatches:
    """Share live changes across dashboards with the same entitled entity set."""

    def __init__(self, hass, entry=None):
        self.hass = hass
        self.entry = entry
        self.motion_listeners = set()
        self.scopes = {}
        self.connections = {}

    @property
    def animations(self):
        return self.entry.data.get("animations", True)

    def set_animations(self, enabled):
        if enabled == self.animations:
            return
        # Presentation belongs to the integration, independent of provider options.
        self.hass.config_entries.async_update_entry(
            self.entry, data={**self.entry.data, "animations": enabled}
        )
        for notify in tuple(self.motion_listeners):
            notify()

    def reserve(self, conn):
        count = self.connections.get(conn, 0)
        if count >= 8 or sum(self.connections.values()) >= 64:
            raise Problem(
                "subscription_limit", "Close another dashboard before subscribing."
            )
        self.connections[conn] = count + 1

    def release(self, conn):
        count = self.connections[conn]
        if count == 1:
            del self.connections[conn]
        else:
            self.connections[conn] = count - 1

    def watch(self, entities, listener):
        if not entities:
            return None
        scope = frozenset(entities)
        if scope not in self.scopes:
            listeners = set()

            @callback
            def notify(event):
                for entry in tuple(listeners):
                    entry(event)

            stop = async_track_state_change_event(self.hass, scope, notify)
            self.scopes[scope] = (listeners, stop)
        listeners, stop = self.scopes[scope]
        listeners.add(listener)

        @callback
        def detach():
            listeners.discard(listener)
            if not listeners:
                stop()
                del self.scopes[scope]

        return detach


def subscribe(hass, conn, msg, projects, watches):
    pid = msg["projectId"]
    mid = msg["id"]
    snapshot, entities = project_view(
        hass, projects.records, pid, conn.user, msg["preview"]
    )
    watches.reserve(conn)
    callbacks = []
    stop_states = None
    closed = False

    @callback
    def motion_changed():
        conn.send_event(mid, {"kind": "motion", "animations": watches.animations})

    def send_snapshot(data):
        conn.send_event(mid, {**data, "animations": watches.animations})

    @callback
    def stop():
        nonlocal closed
        if closed:
            return
        closed = True
        watches.motion_listeners.discard(motion_changed)
        watches.release(conn)
        if stop_states:
            stop_states()
        for remove in callbacks:
            remove()
        projects.listeners.discard(project_changed)

    @callback
    def refresh(_=None):
        nonlocal snapshot, entities, stop_states
        if closed:
            return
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
            or current.get("controls") != snapshot.get("controls")
        ):
            send_snapshot(current)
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
            stop_states = watches.watch(allowed, refresh)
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
    watches.motion_listeners.add(motion_changed)
    stop_states = watches.watch(entities, refresh)
    callbacks.extend(
        hass.bus.async_listen(event, refresh)
        for event in (EVENT_USER_UPDATED, EVENT_USER_REMOVED)
    )
    callbacks.append(async_track_time_interval(hass, refresh, timedelta(seconds=5)))
    conn.subscriptions[mid] = stop
    conn.send_result(mid)
    send_snapshot(snapshot)


def watch_library(conn, mid, projects):
    previous = None

    @callback
    def refresh(_pid):
        nonlocal previous
        rows = (
            library_rows(projects.records, conn.user.id)
            if conn.user.is_active and _pid is not None
            else []
        )
        if rows != previous:
            previous = rows
            conn.send_event(mid, {"kind": "library", "rows": rows})

    projects.listeners.add(refresh)
    conn.subscriptions[mid] = lambda: projects.listeners.discard(refresh)
    conn.send_result(mid)
    refresh("")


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
        if msg["type"] not in ("urdash/dashboard/subscribe", "urdash/projects/library"):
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
    if name == "settings/animations":
        watches = runtime["watches"]
        if "enabled" in msg:
            if not user.is_admin:
                raise Problem("forbidden")
            watches.set_animations(msg["enabled"])
        return {"enabled": watches.animations}
    if name == "generation/provider":
        return {"name": "openai" if jobs.provider else "deterministic"}
    if name == "projects/create":
        if set(msg["scope"]) - catalog(hass, user, msg["scope"]).keys():
            raise Problem("capability_unavailable", "Refresh the entity list.")
        return await projects.create(actor, msg["title"], msg["brief"], msg["scope"])
    if name == "projects/library":
        return watch_library(conn, msg["id"], projects)
    if name == "projects/covers":
        return project_covers(
            projects.records,
            actor,
            msg["projectIds"],
            lambda eid: permitted(user, eid, POLICY_READ),
        )
    if name == "projects/list":
        if msg.get("compact"):
            return library_rows(projects.records, actor)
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
        write=name
        not in (
            "projects/get",
            "actions/invoke",
            "actions/prepare",
            "dashboard/subscribe",
            "dashboard/history",
            "dashboard/details",
            "dashboard/calendar",
            "actions/step",
        ),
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
        await remove_images(hass, pid)
        return result
    if name == "revisions/list":
        return [
            {
                **{
                    key: revision.get(key)
                    for key in ("id", "parent", "created", "provenance")
                },
                **(
                    {"editCount": len(revision["manual"]["result"]["changed"])}
                    if "manual" in revision
                    else {}
                ),
            }
            for revision in sorted(
                p["revisions"].values(), key=lambda r: r["created"], reverse=True
            )
        ]
    if name == "revisions/get":
        revision = find_revision(p, msg["revisionId"])
        groups = {}
        editable = editable_fields(
            revision["document"], current_catalog(p["scope"]), groups_out=groups
        )
        return {
            **{k: v for k, v in revision.items() if k != "manual"},
            "editable": list(editable),
            "orderGroups": groups,
        }
    if name == "revisions/illustrate":
        return await jobs.illustrate(pid, actor, msg)
    if name == "revisions/edit":
        return await projects.manual_edit(
            pid,
            actor,
            msg["expectedVersion"],
            msg["baseRevisionId"],
            msg["operationId"],
            msg["changes"],
            current_catalog,
        )
    if name == "revisions/checkout":
        return await projects.checkout(
            pid, actor, msg["expectedVersion"], msg["revisionId"]
        )
    if name == "revisions/floor_plan":
        return await projects.save_floor_plan(
            pid,
            actor,
            msg["expectedVersion"],
            msg["revisionId"],
            msg["nodeId"],
            msg["regions"],
            current_catalog,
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
        subscribe(hass, conn, msg, projects, runtime["watches"])
        return None
    if name == "dashboard/calendar":
        return await calendar_result(hass, projects.records, user, msg)
    if name == "actions/step":
        return await relative_action(hass, conn, runtime, msg)
    if name in ("dashboard/history", "dashboard/details"):
        revision = msg["revisionId"]
        pointer = "draft" if msg["preview"] else "published"
        if msg["preview"]:
            access(projects.records, pid, actor, write=True)
        if p[pointer] != revision:
            raise Problem("stale_revision", "Open the current dashboard revision.")
        binding = p["revisions"][revision]["document"]["bindings"].get(msg["bindingId"])
        details = name == "dashboard/details"
        if not binding or binding["source"] not in (
            ("entity",) if details else (*SERIES_SOURCES, "consumption")
        ):
            raise Problem("not_found", "Reading unavailable.")
        entity = binding["entityId"]
        if entity not in p["scope"] or not permitted(user, entity, POLICY_READ):
            raise Problem("not_found", "History series unavailable.")
        if details:
            if binding["field"] not in ("calendar_event", "camera_state"):
                raise Problem("not_found", "Details unavailable.")
            state = hass.states.get(entity)
            if state is None or state.state in ("unavailable", "unknown"):
                raise Problem("not_found", "Details unavailable.")
            return {"entityId": entity}
        if binding["source"] == "forecast":
            result = await read_forecast(hass, binding, conn.context(msg))
        elif binding["source"] == "consumption":
            result = await read_usage(hass, binding)
        elif binding["source"] == "tariff":
            result = read_tariff(hass, binding)
        else:
            result = await read_history(hass, binding)
        current = access(projects.records, pid, actor, write=msg["preview"])
        if (
            not user.is_active
            or current[pointer] != revision
            or entity not in current["scope"]
            or not permitted(user, entity, POLICY_READ)
        ):
            raise Problem("not_found", "History series unavailable.")
        return result
    if name in ("actions/prepare", "actions/invoke"):
        if p["published"] != msg["revisionId"]:
            raise Problem("stale_revision", "Reload the published dashboard.")
        doc = p["revisions"][p["published"]]["document"]
        action = doc["actions"].get(msg["actionId"])
        if not action or action["entityId"] not in p["scope"]:
            raise Problem("forbidden")
        e = action["entityId"]
        operation = action["operation"]
        device = catalog(hass, user, [e]).get(e, {})
        limits = device.get("controls", {}).get(operation)
        if limits is None:
            raise Problem("forbidden")
        if (
            operation == "seek_media"
            and msg.get("track") != playback(hass.states.get(e))["track"]
        ):
            raise Problem("stale_track", "Playback changed. Check the current track.")
        service, data = service_call(action, msg["input"], limits)
        confirm = limits["risk"] == "confirm"
        subject = (
            actor,
            pid,
            msg["revisionId"],
            msg["actionId"],
            type(msg["input"]),
            msg["input"],
        )
        if name == "actions/prepare":
            if not action_ready(hass, e, operation):
                raise Problem("capability_unavailable")
            if not confirm:
                raise Problem(
                    "invalid_input", "This action does not request confirmation."
                )
            return {
                "confirmation": runtime["confirmations"].prepare(subject),
                "device": device["label"],
            }
        if confirm:
            runtime["confirmations"].consume(msg.get("confirmation"), subject)
        if not action_ready(hass, e, operation):
            raise Problem("capability_unavailable")
        await hass.services.async_call(
            e.split(".")[0], service, data, blocking=True, context=conn.context(msg)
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
