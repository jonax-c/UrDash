"""Validation and generation of the first Phase 2 functional components."""

import re

from .contract import CONTRACT, iter_nodes, record, require

VIEWER_GREETING = re.compile(
    r"viewer name|current user|signed[- ]in (?:user|viewer)|登入者|目前登入|登录者",
    re.IGNORECASE,
)
RELATIVE = re.compile(r"relative step|step buttons|加減|加减", re.IGNORECASE)
MATCHING = re.compile(
    r"matching summary|select and name|name (?:one|the first) open|點名|点名",
    re.IGNORECASE,
)


def validate_event_filter(value, path):
    record(value, path, ("contains",), ("days",))
    query = value["contains"]
    require(
        isinstance(query, str) and 0 < len(query.strip()) <= 80 and query.isprintable(),
        path + ".contains",
        "Expected a short literal event title filter",
    )
    require(
        type(value.get("days", 60)) is int and 1 <= value.get("days", 60) <= 90,
        path + ".days",
        "Expected a 1–90 day calendar horizon",
    )


def validate_features(node, path, bindings, actions):
    if "viewerName" in node:
        require(
            node["viewerName"] is True
            and (node["type"] == "sensorGreeting" or node.get("display") == "greeting"),
            path + ".viewerName",
            "Viewer name is available only on a greeting",
        )
    if "stepButtons" in node:
        require(
            node["stepButtons"] is True
            and not node.get("kioskSteps")
            and not node.get("dimmerPowerId"),
            path + ".stepButtons",
            "Expected a numeric or enum step control",
        )
    ref = node.get("bindingId")
    binding = bindings.get(ref, {}) if isinstance(ref, str) else {}
    if "calendarCountdown" in node:
        require(
            node["calendarCountdown"] is True and "eventFilter" in binding,
            path + ".calendarCountdown",
            "Expected a filtered calendar binding",
        )
    if "eventFilter" in binding:
        require(
            node.get("calendarCountdown") is True,
            path + ".bindingId",
            "A filtered calendar binding requires a countdown card",
        )
    if "dimmerPowerId" in node or "dimmerToggleId" in node:
        power_ref = node.get("dimmerPowerId")
        power = bindings.get(power_ref, {}) if isinstance(power_ref, str) else {}
        entity = binding.get("entityId", "")
        require(
            binding.get("source") == power.get("source") == "entity"
            and binding.get("field") == "brightness"
            and power.get("field") == "power"
            and entity.startswith("light.")
            and power.get("entityId") == entity
            and not node.get("kioskSteps"),
            path + ".dimmerPowerId",
            "Expected power and brightness of the same dimmable light",
        )
        if "dimmerToggleId" in node:
            aid = node["dimmerToggleId"]
            action = actions.get(aid, {}) if isinstance(aid, str) else {}
            require(
                action.get("entityId") == entity
                and action.get("operation") == "set_power",
                path + ".dimmerToggleId",
                "Expected an approved power action for the same light",
            )


def add_features(doc, brief, catalog, diagnostics):
    bindings, actions = doc["bindings"], doc["actions"]
    nodes = [node for view in doc["views"] for node in iter_nodes(view["root"])]
    roots = doc["views"]
    primary = roots[0]["root"]
    children = primary.get("children")
    if VIEWER_GREETING.search(brief):
        greetings = [
            node
            for node in nodes
            if node["type"] == "sensorGreeting" or node.get("display") == "greeting"
        ]
        for node in greetings:
            node["viewerName"] = True
            node.pop("name", None)
            if node["type"] == "darkCard":
                node["label"] = "Home"
        if not greetings and children is not None:
            children.insert(
                0,
                {
                    "id": "viewer_greeting",
                    "type": "clock",
                    "label": "Greeting",
                    "display": "greeting",
                    "viewerName": True,
                },
            )
        for node in nodes:
            if node.get("appearance") == "wideGreeting":
                node["children"] = [
                    child
                    for child in node["children"]
                    if child["id"] != "wide_greeting_name"
                ]

    step_requested = RELATIVE.search(brief)
    dimmer_requested = re.search(
        r"dimmer|dimming row|調光列|调光列", brief, re.IGNORECASE
    )
    by_field = {
        (binding["entityId"], binding["field"]): key
        for key, binding in bindings.items()
        if binding["source"] == "entity"
    }
    power_actions = {
        action["entityId"]: key
        for key, action in actions.items()
        if action["operation"] == "set_power"
    }
    combined = {}
    for node in nodes:
        binding = bindings.get(node.get("bindingId"), {})
        entity = binding.get("entityId")
        if (
            node["type"] == "slider"
            and binding.get("field") == "brightness"
            and (dimmer_requested or node.get("historyLevel"))
            and (power := by_field.get((entity, "power")))
        ):
            node["dimmerPowerId"] = power
            if not node.get("historyLevel") and entity in power_actions:
                node["dimmerToggleId"] = power_actions[entity]
                combined[power_actions[entity]] = node["id"]
        elif (
            step_requested
            and node["type"] in ("slider", "select")
            and not node.get("kioskSteps")
        ):
            node["stepButtons"] = True
    if combined:
        composite_ids = set(combined.values())
        # Keep a single visible toggle when the generated dimmer embeds that exact action.
        for node in nodes:
            if node.get("appearance") or "children" not in node:
                continue
            if not {child["id"] for child in node["children"]} & composite_ids:
                continue
            node["children"] = [
                child
                for child in node["children"]
                if child.get("actionId") not in combined or child["type"] != "switch"
            ]

    if children is None:
        return
    if query := re.search(
        r'\bcalendar_contains="([^"\r\n]{1,80})"', brief, re.IGNORECASE
    ):
        calendars = [entity for entity, field in by_field if field == "calendar_event"]
        requested = re.search(
            r"\bcalendar=(calendar\.[a-z0-9_]+)", brief, re.IGNORECASE
        )
        entity = (
            requested[1].lower()
            if requested
            else calendars[0]
            if len(calendars) == 1
            else None
        )
        title = query[1].strip()
        if entity not in calendars or not title:
            diagnostics.append(
                "Choose one approved calendar and a nonempty event filter."
            )
        else:
            bindings["filtered_event"] = {
                "source": "entity",
                "entityId": entity,
                "field": "calendar_event",
                "eventFilter": {"contains": title},
            }
            primary["children"].append(
                {
                    "id": "calendar_countdown",
                    "type": "value",
                    "label": "Next event",
                    "bindingId": "filtered_event",
                    "calendarCountdown": True,
                }
            )
    if MATCHING.search(brief):
        preference = re.search(r"\bprefer=([a-z_]+\.[a-z0-9_]+)", brief, re.IGNORECASE)
        preferred = preference[1].lower() if preference else None
        selection = re.search(
            r"\bmatch_field=([a-z_]+)\s+match_value=([a-z0-9_-]{1,64})\b",
            brief,
            re.IGNORECASE,
        )
        field, desired, label = "active", True, "Open doors and windows"
        if selection:
            field, literal = (part.casefold() for part in selection.groups())
            kind = CONTRACT["fieldTypes"].get(field)
            if kind not in ("boolean", "enum") or (
                kind == "boolean" and literal not in ("true", "false")
            ):
                diagnostics.append(
                    "Use a supported Boolean or enum field and a matching value."
                )
                return
            desired = literal == "true" if kind == "boolean" else literal
            label = "Matching entities"
        contacts = sorted(
            (
                entity
                for entity, candidate in by_field
                if candidate == field
                and (selection or catalog[entity].get("openingSensor"))
            ),
            key=lambda entity: (entity != preferred, entity),
        )
        if not 0 < len(contacts) <= 16:
            diagnostics.append(
                "Select one through sixteen compatible entities for the matching summary."
            )
        else:
            bindings["named_contact"] = {
                "source": "derived",
                "operation": "selectMatching",
                "unit": "",
                "match": desired,
                "inputs": [by_field[entity, field] for entity in contacts],
            }
            primary["children"].append(
                {
                    "id": "matching_contact",
                    "type": "value",
                    "label": label,
                    "bindingId": "named_contact",
                }
            )
