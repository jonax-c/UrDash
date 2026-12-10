"""Build viewer-safe snapshots before sending any document or state."""

from copy import deepcopy

from homeassistant.auth.permissions.const import POLICY_CONTROL, POLICY_READ

from .contract import CONTRACT, Problem
from .devices import catalog, permitted, reading
from .projects import access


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
    values, entities, actions = {}, set(), set()
    for key, b in doc["bindings"].items():
        entity = b["entityId"]
        if entity not in p["scope"] or not permitted(user, entity, POLICY_READ):
            continue
        entities.add(entity)
        values[key] = {"status": "unavailable"}
        if entity in caps and b["field"] in caps[entity]["fields"]:
            values[key] = reading(hass, entity, b["field"])

    for key, a in doc["actions"].items():
        entity = a["entityId"]
        if permitted(user, entity, POLICY_CONTROL) and (
            entity not in caps or a["operation"] in caps[entity]["operations"]
        ):
            actions.add(key)

    def redact(node):
        if "bindingId" in node and node["bindingId"] not in values:
            return {"type": "text", "id": node["id"], "text": "Unavailable"}
        result = node.copy()
        if "actionId" in node and node["actionId"] not in actions:
            result["type"] = "value"
            del result["actionId"]
        if "children" in node:
            result["children"] = [redact(child) for child in node["children"]]
        return result

    public = {
        key: deepcopy(doc[key])
        for key in ("schemaVersion", "theme", "title", "defaultViewId")
    }
    public["views"] = [{**v, "root": redact(v["root"])} for v in doc["views"]]
    return {
        "kind": "snapshot",
        "revisionId": rid,
        "document": public,
        "values": values,
    }, entities
