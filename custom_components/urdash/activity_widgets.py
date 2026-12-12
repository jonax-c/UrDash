"""Compose and validate a scoped minimal activity dashboard."""

import re

from .contract import finite, iter_nodes, record, require
from .derived import binding_type
from .energy_board import extra_bindings
from .reference_tiles import grid

APPEARANCES = (
    "widgetBoard",
    "widgetHero",
    "widgetTop",
    "widgetBottom",
    "widgetActivityCard",
    "widgetSystemCard",
    "widgetHabitsCard",
    "widgetFocusCard",
    "widgetActivityStats",
    "widgetSystemStats",
    "widgetHabits",
    "widgetFooter",
)
ICONS = (
    "dumbbell",
    "laptop",
    "refresh",
    "leaf",
    "water",
    "book",
    "wifi",
    "storage",
    "cpu",
)


def validate_heading(node, path, bindings):
    require(node["icon"] in ICONS, path + ".icon", "Unknown widget icon")
    for key in ("label", "aside"):
        require(
            isinstance(node[key], str) and 0 < len(node[key].strip()) <= 40,
            path + "." + key,
            "Expected short heading text",
        )
    if "bindingId" in node:
        key = node["bindingId"]
        binding = bindings.get(key) if isinstance(key, str) else None
        require(
            binding
            and binding["source"] == "entity"
            and binding_type(binding) == "boolean",
            path + ".bindingId",
            "Expected authorized online state",
        )


def validate_widget_metric(style, path, node, binding):
    record(style, path, ("display",), ("icon", "positiveText", "negativeText"))
    shape = (
        {"battery": "segments", "habit": "ring"}.get(style["display"])
        if isinstance(style["display"], str)
        else None
    )
    require(
        style["display"] in ("stat", "ratio", "battery", "habit", "focus"),
        path + ".display",
        "Unknown widget reading",
    )
    require(
        (shape is None and node["type"] == "value")
        or (shape is not None and node.get("shape") == shape),
        path + ".display",
        "Widget reading does not match the node shape",
    )
    require(
        "icon" not in style or style["icon"] in ICONS,
        path + ".icon",
        "Unknown widget icon",
    )
    input_type = binding_type(binding)
    for key in ("positiveText", "negativeText"):
        if key in style:
            require(
                input_type == "boolean"
                and isinstance(style[key], str)
                and 0 < len(style[key].strip()) <= 32,
                path + "." + key,
                "Expected a short Boolean label",
            )
    require(
        input_type == "number"
        or style["display"] == "stat"
        and input_type == "boolean",
        path,
        "Widget needs a live reading",
    )


def validate_widget_chart(style, path, shape):
    record(style, path, ("display",), ("ceiling",))
    require(
        (style["display"], shape) in (("activity", "bars"), ("focus", "sparkline")),
        path + ".display",
        "Widget chart and shape do not match",
    )
    if "ceiling" in style:
        require(
            style["display"] == "activity"
            and finite(style["ceiling"])
            and style["ceiling"] > 0,
            path + ".ceiling",
            "Expected a positive activity scale",
        )


def component(key, columns, children):
    return {**grid(key, columns, children), "appearance": key}


def widget_board(doc, brief, diagnostics):
    if "minimal activity widgets" not in brief and "極簡活動小工具" not in brief:
        return
    chosen = dict(
        re.findall(r"\b([a-z][a-z0-9_]*)\s*=\s*([a-z_]+\.[a-z0-9_]+)\b", brief)
    )
    bindings, actions = doc["bindings"], doc["actions"]
    absent = []
    by_entity = {
        (b["entityId"], binding_type(b)): key
        for key, b in bindings.items()
        if b["source"] == "entity" and b["field"] in ("value", "active", "power")
    }

    def ref(role, expected="number"):
        key = by_entity.get((chosen.get(role), expected))
        if key is None:
            absent.append(role)
        return key

    def text(key, label, level=None):
        return {
            "id": key,
            "type": "text",
            "text": label,
            **({"headingLevel": level} if level else {}),
        }

    def heading(key, label, icon, aside, online=None):
        node = {
            "id": key,
            "type": "widgetHeading",
            "label": label,
            "icon": icon,
            "aside": aside,
        }
        if online:
            node["bindingId"] = online
        return node

    def reading(role, label, *, display="stat", icon=None, boolean=None, binding=None):
        key = binding or ref(role, "boolean" if boolean else "number")
        style = {"display": display}
        if icon:
            style["icon"] = icon
        if boolean:
            style.update(positiveText=boolean[0], negativeText=boolean[1])
        output = {
            "id": "widget_" + role,
            "label": label,
            "type": "value",
            "bindingId": key,
            "widgetMetric": style,
        }
        return output if key else text("widget_" + role, label + " · —")

    def ratio(role, goal):
        first, second = ref(role), ref(goal)
        if first and second and first != second:
            key = "widget_ratio_" + role
            bindings[key] = {
                "source": "derived",
                "operation": "percentage",
                "inputs": [first, second],
                "unit": "%",
            }
            return key
        return None

    def chart(role):
        key = ref(role)
        node_id = "widget_" + role + "_chart"
        if not key:
            return text(node_id, "—")
        activity = role == "activity"
        bindings[node_id] = {
            "source": "history",
            "field": "value",
            "entityId": bindings[key]["entityId"],
            "window": "previousCalendarWeek" if activity else "rolling",
            "hours": 168 if activity else 9,
            "bucketMinutes": 1440 if activity else 60,
            "mode": "statistics",
            "aggregation": "mean",
        }
        node = {
            "id": node_id,
            "type": "chart",
            "label": role.capitalize(),
            "bindingId": node_id,
            "shape": "bars" if activity else "sparkline",
            "widgetChart": {"display": role},
        }
        if activity:
            node["widgetChart"]["ceiling"] = 100
            node["barTrack"] = {
                "trackWidth": 0.35,
                "fillWidth": 0.35,
                "trackRadius": 10,
                "fillRadius": 10,
                "color": "#CED6D6",
            }
        else:
            node.update(
                interpolation="smooth",
                lineColor="#506C66",
                markers={
                    "end": {
                        "fill": "#506C66",
                        "outline": "#DEE5E4",
                        "radius": 6,
                        "width": 2,
                    }
                },
            )
        return node

    def habit(role, label, icon):
        key = ratio(role, role + "_goal")
        if not key:
            return text("widget_" + role, label + " · —")
        if role == "water" and "water_toggle" in chosen:
            toggle = ref("water_toggle", "boolean")
            op = next(
                (
                    aid
                    for aid, action in actions.items()
                    if action["entityId"] == chosen["water_toggle"]
                    and action["operation"] in ("set_switch_power", "set_power")
                ),
                None,
            )
            if toggle and op:
                return {
                    "id": "widget_water",
                    "type": "switch",
                    "label": label,
                    "bindingId": toggle,
                    "actionId": op,
                    "switchTile": {
                        "icon": icon,
                        "variant": "habit",
                        "captionBindingId": key,
                    },
                }
            absent.append("water_toggle action")
        return {
            "id": "widget_" + role,
            "type": "meter",
            "label": label,
            "bindingId": key,
            "shape": "ring",
            "min": 0,
            "max": 100,
            "widgetMetric": {"display": "habit", "icon": icon},
        }

    active_key = ratio("active_days", "active_goal")
    active_days = (
        reading("active_days", "ACTIVE DAYS", display="ratio", binding=active_key)
        if active_key
        else text("widget_active_days", "ACTIVE DAYS · —")
    )
    activity = component(
        "widgetActivityCard",
        1,
        [
            heading("widget_activity_heading", "ACTIVITY", "dumbbell", "7 DAYS"),
            chart("activity"),
            component(
                "widgetActivityStats",
                2,
                [active_days, reading("average_steps", "AVG STEPS")],
            ),
        ],
    )
    battery = reading("battery", "BATTERY", display="battery")
    if battery["type"] == "value":
        battery.update(
            type="meter",
            shape="segments",
            min=0,
            max=100,
            segments=8,
            segmentStyle={
                "heights": [0.39, 0.48, 0.57, 0.66, 0.8, 1, 0.89, 0.76],
                "thresholds": [0.12, 0.26, 0.4, 0.54, 0.68, 0.8, 0.92, 1],
                "gap": 9,
            },
        )
    online = ref("online", "boolean")
    system = component(
        "widgetSystemCard",
        1,
        [
            heading(
                "widget_system_heading",
                "SYSTEM",
                "laptop",
                "ONLINE" if online else "—",
                online,
            ),
            battery,
            component(
                "widgetSystemStats",
                3,
                [
                    reading("wifi", "WIFI", icon="wifi", boolean=("GOOD", "POOR")),
                    reading("storage", "STORAGE", icon="storage"),
                    reading("cpu", "CPU", icon="cpu"),
                ],
            ),
        ],
    )
    habits = component(
        "widgetHabitsCard",
        1,
        [
            heading("widget_habits_heading", "HABITS", "refresh", "THIS WEEK"),
            text("widget_habits_period", "STEPS"),
            component(
                "widgetHabits",
                4,
                [
                    habit("water", "WATER", "water"),
                    habit("move", "MOVE", "dumbbell"),
                    habit("read", "READ", "book"),
                    habit("selfcare", "SELF CARE", "leaf"),
                ],
            ),
        ],
    )
    focus = component(
        "widgetFocusCard",
        1,
        [
            heading("widget_focus_heading", "FOCUS", "leaf", "TODAY"),
            reading("focus", "ON TRACK", display="focus"),
            chart("focus"),
            text("widget_focus_footer", "SMALL STEPS MATTER"),
        ],
    )
    root = component(
        "widgetBoard",
        1,
        [
            component(
                "widgetHero",
                1,
                [
                    text("widget_kicker", "WIDGET CONCEPTS"),
                    text("widget_title", "Same Style. More to Love.", 2),
                    text(
                        "widget_description",
                        "Minimal widgets for a calmer, more focused home screen.",
                    ),
                ],
            ),
            component("widgetTop", 2, [activity, system]),
            component("widgetBottom", 2, [habits, focus]),
            component(
                "widgetFooter",
                1,
                [text("widget_footer_text", "WIDGETS THAT FIT YOUR WORLD")],
            ),
        ],
    )
    doc["views"] = [{"id": "overview", "title": "Overview", "root": root}]
    doc["defaultViewId"] = "overview"
    doc["theme"].update(widgetBoard=True, colorScheme="light", accentColor="#506C66")
    if absent:
        diagnostics.append(
            "Widget slots unavailable: " + ", ".join(dict.fromkeys(absent))
        )
    members = list(iter_nodes(root))
    used = {ref for node in members for ref in extra_bindings(node)}
    used.update(node["bindingId"] for node in members if "bindingId" in node)
    for key in list(used):
        used.update(bindings[key].get("inputs", ()))
    doc["bindings"] = {key: binding for key, binding in bindings.items() if key in used}
    action_ids = {node.get("actionId") for node in members}
    doc["actions"] = {
        key: action for key, action in actions.items() if key in action_ids
    }
