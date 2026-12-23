"""Read filtered HA calendar events and dispatch authoritative relative controls."""

import asyncio
from datetime import UTC, datetime, time, timedelta
from math import ceil, floor
from unicodedata import normalize
from weakref import WeakValueDictionary
from zoneinfo import ZoneInfo

from homeassistant.auth.permissions.const import POLICY_READ
from homeassistant.components.calendar import DATA_COMPONENT
from homeassistant.exceptions import HomeAssistantError

from .contract import CONTRACT, Problem, finite, iter_nodes
from .devices import action_ready, catalog, permitted, reading, service_call
from .projects import access


def title_key(title):
    return normalize("NFC", title.strip()).casefold()


def local_instant(value, zone):
    if not isinstance(value, datetime):
        return datetime.combine(value, time.min, tzinfo=zone)
    return value if value.tzinfo else value.replace(tzinfo=zone)


def next_event(events, query, now, until, zone, *, upcoming=False):
    start, end, folded = now.timestamp(), until.timestamp(), title_key(query)
    matches = []
    for event in events:
        title = event.summary.strip()
        if folded not in title_key(title):
            continue
        begins, finishes = (
            local_instant(value, zone) for value in (event.start, event.end)
        )
        first, last = begins.timestamp(), finishes.timestamp()
        if (
            first < end
            and last > start
            and last > first
            and (not upcoming or first > start)
        ):
            matches.append(
                (
                    first,
                    last,
                    title_key(title),
                    title,
                    not isinstance(event.start, datetime),
                )
            )
    if not matches:
        return {"status": "empty"}
    first, _, _, title, all_day = min(matches)
    begins = datetime.fromtimestamp(first, zone)
    return {
        "status": "ready",
        "title": title[:160],
        "startsAt": begins.isoformat(),
        "days": max(0, (begins.date() - now.astimezone(zone).date()).days),
        **({"allDay": all_day} if upcoming else {}),
    }


async def read_countdown(hass, entity_id, selector, *, upcoming=False):
    state = hass.states.get(entity_id)
    component = hass.data.get(DATA_COMPONENT)
    entity = component.get_entity(entity_id) if component else None
    if state is None or state.state in ("unknown", "unavailable") or entity is None:
        return {"status": "unavailable"}
    zone = ZoneInfo(hass.config.time_zone)
    now = datetime.now(UTC).astimezone(zone)
    until = now + timedelta(days=selector.get("days", 60))
    try:
        async with asyncio.timeout(8):
            events = await entity.async_get_events(hass, now, until)
    except (HomeAssistantError, NotImplementedError, OSError, TimeoutError):
        return {"status": "unavailable"}
    cutoff = datetime.now(UTC).astimezone(zone) if upcoming else now
    return next_event(
        events, selector["contains"], cutoff, until, zone, upcoming=upcoming
    )


async def calendar_result(hass, records, user, msg):
    pointer = "draft" if msg["preview"] else "published"

    def check():
        project = access(records, msg["projectId"], user.id, write=msg["preview"])
        if not user.is_active or project[pointer] != msg["revisionId"]:
            raise Problem("not_found", "Calendar unavailable.")
        document = project["revisions"][project[pointer]]["document"]
        binding = document["bindings"].get(msg["bindingId"], {})
        entity = binding.get("entityId")
        upcoming = binding.get("field") == "calendar_event" and any(
            node.get("nextEvent") and node.get("bindingId") == msg["bindingId"]
            for view in document["views"]
            for node in iter_nodes(view["root"])
        )
        if (
            ("eventFilter" not in binding and not upcoming)
            or entity not in project["scope"]
            or not permitted(user, entity, POLICY_READ)
        ):
            raise Problem("not_found", "Calendar unavailable.")
        return binding, upcoming

    binding, upcoming = check()
    result = await read_countdown(
        hass,
        binding["entityId"],
        binding.get("eventFilter", {"contains": ""}),
        upcoming=upcoming,
    )
    check()
    return result


def step_target(value, direction, limits, endpoint=False):
    if options := limits.get("options"):
        if value not in options:
            return None
        index = options.index(value) + (1 if direction == "up" else -1)
        return options[index] if 0 <= index < len(options) else None
    if not finite(value) or not all(key in limits for key in ("min", "max", "step")):
        return None
    low, high, step = (limits[key] for key in ("min", "max", "step"))
    if (direction == "up" and value >= high) or (direction == "down" and value <= low):
        return None
    # Fan services use whole percentages even if the advertised step is fractional.
    offset = (0.5 if direction == "up" else -0.5) if endpoint else 0
    quotient = (value + offset - low) / step
    if endpoint:
        index = ceil(quotient - 1e-7) - (direction == "down")
    else:
        index = (
            floor(quotient + 1e-7) + 1
            if direction == "up"
            else ceil(quotient - 1e-7) - 1
        )
    target = round(max(low, low + index * step), 10)
    if target > high:
        return high if endpoint else None
    return target


async def relative_action(hass, conn, runtime, msg):
    actor, pid, revision, aid = (
        conn.user.id,
        msg["projectId"],
        msg["revisionId"],
        msg["actionId"],
    )

    def check():
        user = conn.user
        p = access(runtime["projects"].records, pid, actor, write=False)
        if not user.is_active or p["published"] != revision:
            raise Problem("stale_revision", "Reload the published dashboard.")
        doc = p["revisions"][revision]["document"]
        action = doc["actions"].get(aid)
        if (
            not action
            or action["entityId"] not in p["scope"]
            or not any(
                node.get("actionId") == aid
                and (node.get("stepButtons") or node.get("kioskSteps"))
                for view in doc["views"]
                for node in iter_nodes(view["root"])
            )
        ):
            raise Problem("forbidden", "No approved relative control.")
        entity, operation = action["entityId"], action["operation"]
        limits = (
            catalog(hass, user, [entity])
            .get(entity, {})
            .get("controls", {})
            .get(operation)
        )
        if (
            not limits
            or limits.get("risk") != "normal"
            or not action_ready(hass, entity, operation)
        ):
            raise Problem("forbidden", "Relative control unavailable.")
        return action, limits

    action, _ = check()
    entity = action["entityId"]
    locks = runtime.setdefault("stepLocks", WeakValueDictionary())
    lock = locks.get(entity)
    if lock is None:
        locks[entity] = lock = asyncio.Lock()
    async with lock:
        action, limits = check()
        operation = action["operation"]
        field = CONTRACT["operations"][operation][0]
        current = reading(hass, entity, field)["value"]
        target = step_target(
            current, msg["direction"], limits, operation == "set_speed"
        )
        if target is None:
            return {"status": "at_limit", "value": current}
        service, data = service_call(action, target, limits)
        if operation == "set_speed":
            target = data["percentage"]
        if target == current:
            return {"status": "at_limit", "value": current}
        await hass.services.async_call(
            entity.split(".")[0],
            service,
            data,
            blocking=True,
            context=conn.context(msg),
        )
        try:
            async with asyncio.timeout(3):
                while True:
                    state = reading(hass, entity, field)
                    if state.get("value") == target:
                        check()
                        return {"status": "accepted", "value": target}
                    if state["status"] != "ready":
                        raise Problem(
                            "capability_unavailable", "Relative control unavailable."
                        )
                    await asyncio.sleep(0.05)
        except TimeoutError as error:
            raise Problem(
                "unconfirmed", "Live state did not confirm the step."
            ) from error
