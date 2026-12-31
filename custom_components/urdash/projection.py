"""Build viewer-safe snapshots before sending any document or state."""

from copy import deepcopy

from homeassistant.auth.permissions.const import POLICY_READ

from .contract import CONTRACT, Problem, iter_nodes
from .dashboard_composition import control_groups, media_groups
from .derived import add_summaries
from .devices import action_ready, catalog, permitted, reading
from .icon_catalog import suggested_icon
from .measurement import DATA_SOURCES
from .projects import access
from .structure import group_fields
from .tuning import READINGS


def state_effect(binding, capability):
    """Project only a safe effect role, never an entity name or animation code."""
    if binding.get("source") != "entity":
        return None
    domain = binding["entityId"].partition(".")[0]
    field = binding["field"]
    if domain == "light" and field == "power":
        return "light"
    if domain == "cover" and field in ("cover_position", "state"):
        return "curtain"
    if domain == "media_player" and field == "state":
        return "media"
    if field == "active" and capability.get("deviceClass") in (
        "smoke",
        "moisture",
        "gas",
        "carbon_monoxide",
        "safety",
        "problem",
        "tamper",
        "sound",
    ):
        return "alert"
    if field in ("power", "active", "oscillation"):
        return "toggle"
    if field == "condition":
        return "weather"
    if field == "brightness":
        return "brightness"
    if field in ("media_position", "media_duration", "calendar_event", "camera_state"):
        return None
    return "reading"


def project_view(hass, records, pid, user, preview):
    p = access(records, pid, user.id, write=preview)
    if not user.is_active:
        raise Problem("not_found")
    rid = p["draft" if preview else "published"]
    if not rid:
        raise Problem("not_found", "No dashboard revision available.")
    doc = p["revisions"][rid]["document"]
    if doc["schemaVersion"] != CONTRACT["version"]:
        raise Problem("invalid_document", "Upgrade UrDash to open this dashboard.")
    caps = catalog(hass, user, p["scope"])
    values, entities, actions = {}, set(), {}
    daily = {
        node["bindingId"]
        for view in doc["views"]
        for node in iter_nodes(view["root"])
        if node["type"] == "seriesDay"
    }
    for key, b in doc["bindings"].items():
        if b["source"] == "derived":
            continue
        entity = b["entityId"]
        if entity not in p["scope"] or not permitted(user, entity, POLICY_READ):
            continue
        entities.add(entity)
        values[key] = {"status": "unavailable"}
        if b["source"] in DATA_SOURCES or key in daily:
            if state := hass.states.get(entity):
                values[key] = {
                    "status": "loading",
                    "version": state.last_updated.isoformat(),
                }
        elif b["source"] in ("history", "forecast"):
            values[key] = {"status": "loading"}
        elif entity in caps and b["field"] in caps[entity]["fields"]:
            reading_value = reading(hass, entity, b["field"])
            if "eventFilter" in b:
                # The unfiltered title is not part of this binding's public result.
                reading_value = {
                    "status": reading_value["status"],
                    "version": hass.states.get(entity).last_updated.isoformat(),
                }
            values[key] = reading_value

    add_summaries(doc["bindings"], values, caps)

    for key, a in doc["actions"].items():
        entity = a["entityId"]
        details = caps.get(entity, {}).get("controls", {}).get(a["operation"])
        if details is not None:
            entities.add(entity)
            actions[key] = {
                **details,
                "enabled": action_ready(hass, entity, a["operation"]),
            }

    presentation = doc["theme"].get("presentation", {})
    content_fit = presentation.get(
        "defaults"
    ) == "content-fit" and not presentation.get("reference")

    label_symbols = {}

    def redact(node):
        if node["type"] == "darkCard":
            card = node.copy()
            card["rows"] = [
                [
                    part
                    if "text" in part or part["bindingId"] in values
                    else {"text": "—"}
                    for part in row
                ]
                for row in card["rows"]
            ]
            if card.get("headingId") not in values:
                card.pop("headingId", None)
            if (
                card.get("actionId") not in actions
                or "bindingId" in card
                and card["bindingId"] not in values
            ):
                card.pop("actionId", None)
                card.pop("bindingId", None)
            return card
        if "bindingId" in node and node["bindingId"] not in values:
            if node["type"] == "wideWeather":
                return {
                    key: value
                    for key, value in node.items()
                    if key in ("type", "id")
                    or key == "temperatureId"
                    and value in values
                }
            if (
                node["type"] in ("kioskHeader", "sensorGreeting")
                or node.get("kioskDetails")
                or node.get("kioskPill")
            ):
                return {
                    key: value
                    for key, value in node.items()
                    if key != "bindingId"
                    and (
                        key
                        not in (
                            "temperatureId",
                            "residentOneId",
                            "residentTwoId",
                            "kioskSpeedId",
                        )
                        or value in values
                    )
                }
            if node["type"] == "widgetHeading":
                return {
                    **{key: value for key, value in node.items() if key != "bindingId"},
                    "aside": "—",
                }
            return {"type": "text", "id": node["id"], "text": "Unavailable"}
        result = node.copy()
        # Give the editor the same safe icon hint as the published card. Do
        # not expose the entity ID or persist a choice over a custom icon.
        if (
            (preview or node.get("labelMode") in ("icon", "both"))
            and node["type"] in (*READINGS, "details")
            and node.get("bindingId") in values
            and doc["bindings"][node["bindingId"]].get("entityId") in caps
            and not node.get("bundledIcon")
            and (symbol := suggested_icon(node, doc["bindings"], doc["actions"], caps))
        ):
            label_symbols[node["bindingId"]] = symbol
        if doc["theme"].get("stateMotion") and node.get("bindingId") in values:
            binding = doc["bindings"][node["bindingId"]]
            if effect := state_effect(binding, caps.get(binding.get("entityId"), {})):
                result["stateEffect"] = effect
        if (
            node["type"] == "slider"
            and doc["bindings"].get(node.get("bindingId"), {}).get("field")
            == "media_position"
        ):
            result["playback"] = True
        if content_fit and node["type"] == "icon" and node.get("bindingId") in values:
            field = doc["bindings"][node["bindingId"]]["field"]
            if field in ("condition", "camera_state"):
                result["readingKind"] = field
        for key in (
            "temperatureId",
            "humidityId",
            "hourlyId",
            "dailyId",
            "forecastId",
            "residentOneId",
            "residentTwoId",
            "kioskSpeedId",
        ):
            if result.get(key) not in values:
                result.pop(key, None)
        if result.get("dimmerToggleId") not in actions:
            result.pop("dimmerToggleId", None)
        if "actionId" in node and node["actionId"] not in actions:
            if any(
                key in node for key in ("controlIcon", "kioskActionIcon", "kioskPill")
            ):
                result.pop("actionId")
                result["disabledReason"] = (
                    "No approved Home Assistant operation is available."
                )
                return result
            if "bindingId" not in node:
                return {"type": "text", "id": node["id"], "text": "Unavailable"}
            if "switchTile" not in node:
                result["type"] = "value"
                result.pop("kioskSteps", None)
                result.pop("stepButtons", None)
                result.pop("dimmerPowerId", None)
                result.pop("dimmerToggleId", None)
            del result["actionId"]
        if (tile := result.get("switchTile")) and tile.get(
            "captionBindingId"
        ) not in values:
            result["switchTile"] = {
                key: value
                for key, value in tile.items()
                if key not in ("captionBindingId", "captionUnit")
            }
        if "children" in node:
            result["children"] = [redact(child) for child in node["children"]]
        if "panels" in node:
            result["panels"] = []
            for panel in node["panels"]:
                safe = {**panel, "root": redact(panel["root"])}
                if node["type"] == "floorPlan":
                    dependencies = [
                        child
                        for child in iter_nodes(panel["root"])
                        if "bindingId" in child or "actionId" in child
                    ]
                    if dependencies and not any(
                        child.get("bindingId") in values
                        or child.get("actionId") in actions
                        for child in dependencies
                    ):
                        safe["label"] = "Unavailable room"
                result["panels"].append(safe)
        if node["type"] == "overviewList":
            result["items"] = [
                item for item in node["items"] if item["bindingId"] in values
            ]
        if "vertices" in node:
            result["vertices"] = [
                {
                    **vertex,
                    **(
                        {
                            "readings": [
                                {
                                    **reading,
                                    "bindingId": reading["bindingId"]
                                    if reading["bindingId"] in values
                                    else None,
                                }
                                for reading in vertex["readings"]
                            ]
                        }
                        if "readings" in vertex
                        else {}
                    ),
                }
                for vertex in node["vertices"]
            ]
        if "connections" in node:
            result["connections"] = [
                {
                    **edge,
                    "bindingId": edge["bindingId"]
                    if edge["bindingId"] in values
                    else None,
                }
                for edge in node["connections"]
            ]
        return result

    public = {
        key: deepcopy(doc[key])
        for key in ("schemaVersion", "theme", "title", "defaultViewId")
    }
    if "titleScale" in doc:
        public["titleScale"] = doc["titleScale"]
    if "hideTitle" in doc:
        public["hideTitle"] = doc["hideTitle"]
    public["views"] = []
    layered = presentation.get("finish") == "layered"
    visible_bindings = {key: doc["bindings"][key] for key in values}
    visible_actions = {key: doc["actions"][key] for key in actions}
    for view in doc["views"]:
        projected = {**view, "root": redact(view["root"])}
        # Publish only the relative order, never HA room names or entity ids.
        visible_nodes = {n["id"]: n for n in iter_nodes(projected["root"])}
        for group in iter_nodes(view["root"]):
            if (
                group["type"] not in ("grid", "stack")
                or group["id"] not in visible_nodes
                or not (
                    preview
                    or group.get("roomSort") == "area"
                    or group.get("foldBrightness")
                )
            ):
                continue
            props = group_fields(doc, view, group)
            if "foldBrightness" in props:
                visible_nodes[group["id"]]["brightnessIds"] = [
                    c["id"]
                    for c in group["children"]
                    if visible_bindings.get(c.get("bindingId"), {}).get("field")
                    == "brightness"
                ]
            if "roomSort" not in props:
                continue
            rooms = {}
            for child in group["children"]:
                key = child.get("bindingId")
                if key in visible_bindings:
                    area = caps.get(visible_bindings[key]["entityId"], {}).get(
                        "area", ""
                    )
                    rooms[child["id"]] = (not area, area.casefold())
            visible_nodes[group["id"]]["roomRank"] = sorted(rooms, key=rooms.get)
        if layered and "composition" in view and not view.get("weather"):
            children = projected["root"]["children"]
            projected["composition"] = {
                **view["composition"],
                "mediaGroups": media_groups(
                    children, visible_bindings, visible_actions
                ),
                "controlGroups": control_groups(children, visible_actions),
            }
        public["views"].append(projected)
    if "assets" in doc:
        public["assets"] = deepcopy(doc["assets"])
    return {
        "kind": "snapshot",
        "revisionId": rid,
        "document": public,
        "values": values,
        "controls": actions,
        **({"labelSymbols": label_symbols} if label_symbols else {}),
    }, entities
