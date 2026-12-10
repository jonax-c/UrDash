"""Strict schema-v1 subset shared with the packaged renderer."""

import json
import re
from pathlib import Path

CONTRACT = json.loads((Path(__file__).parent / "frontend/contract.json").read_text())
IDENT = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,95}")
COLOR = re.compile(r"#[0-9a-fA-F]{6}")


class Problem(Exception):
    def __init__(self, code, message=None, path="$"):
        self.code = code
        self.diagnostic = {
            "code": code,
            "severity": "error",
            "path": path,
            "message": message or code,
        }
        super().__init__(self.diagnostic["message"])


def require(ok, path, message):
    if not ok:
        raise Problem("invalid_document", message, path)


def record(obj, path, required, optional=()):
    require(isinstance(obj, dict), path, "Expected object")
    for key in required:
        require(key in obj, f"{path}.{key}", "Required field")
    for key in obj:
        require(key in (*required, *optional), f"{path}.{key}", "Unsupported field")


def string(value):
    return isinstance(value, str) and bool(value.strip())


def identifier(value):
    return isinstance(value, str) and IDENT.fullmatch(value)


def validate(doc, catalog):
    c = CONTRACT
    try:
        size = len(
            json.dumps(
                doc, ensure_ascii=False, allow_nan=False, separators=(",", ":")
            ).encode()
        )
    except (ValueError, TypeError, RecursionError, UnicodeError):
        raise Problem("invalid_document", "Expected finite JSON") from None
    require(size <= c["maxBytes"], "$", "Document exceeds byte budget")
    record(
        doc,
        "$",
        (
            "schemaVersion",
            "title",
            "defaultViewId",
            "theme",
            "views",
            "bindings",
            "actions",
        ),
    )
    require(
        type(doc["schemaVersion"]) is int and doc["schemaVersion"] == c["version"],
        "$.schemaVersion",
        "Unsupported schema version. Upgrade UrDash.",
    )
    require(string(doc["title"]), "$.title", "Expected title")
    theme = doc["theme"]
    record(theme, "$.theme", (), ("accentColor", "density"))
    require(
        isinstance(theme.get("accentColor", ""), str)
        and COLOR.fullmatch(theme.get("accentColor", "#195E64")),
        "$.theme.accentColor",
        "Expected hex color",
    )
    require(
        theme.get("density", "comfortable") in ("compact", "comfortable"),
        "$.theme.density",
        "Invalid density",
    )
    for group, limit in (("bindings", "maxBindings"), ("actions", "maxActions")):
        entries = doc[group]
        require(
            isinstance(entries, dict) and len(entries) <= c[limit],
            "$." + group,
            "Invalid map or excess entries",
        )
        for key, item in entries.items():
            path = f"$.{group}.{key}"
            require(identifier(key), path, "Invalid ID")
            if group == "bindings":
                record(item, path, ("source", "entityId", "field"))
            else:
                record(item, path, ("entityId", "operation", "input"))
            entity = item["entityId"]
            require(
                isinstance(entity, str) and entity in catalog,
                path + ".entityId",
                "Outside capability catalog",
            )
            if group == "bindings":
                require(
                    item["source"] == "entity"
                    and isinstance(item["field"], str)
                    and item["field"] in catalog[entity]["fields"],
                    path + ".field",
                    "Unsupported reading",
                )
            else:
                op = item["operation"]
                require(
                    isinstance(op, str)
                    and op in catalog[entity]["operations"]
                    and op in c["operations"],
                    path + ".operation",
                    "Unsupported operation",
                )
                require(
                    item["input"] == c["operations"][op][1],
                    path + ".input",
                    "Incompatible action input",
                )
    views = doc["views"]
    require(
        isinstance(views, list) and 0 < len(views) <= c["maxViews"],
        "$.views",
        "Invalid view count",
    )
    nodes, view_ids = set(), set()

    def layout(props, path):
        if "columns" in props:
            n = props["columns"]
            require(
                type(n) is int and 1 <= n <= 16,
                path + ".columns",
                "Expected 1–16 columns",
            )
        if "direction" in props:
            require(
                props["direction"] in ("vertical", "horizontal"),
                path + ".direction",
                "Invalid stack direction",
            )
        if "gap" in props:
            require(
                props["gap"] in ("small", "medium", "large"),
                path + ".gap",
                "Unknown gap token",
            )

    def visit(node, path, depth):
        require(isinstance(node, dict), path, "Expected node")
        kind = node.get("type")
        require(
            isinstance(kind, str) and kind in c["nodes"],
            path + ".type",
            "Unsupported node type",
        )
        container = kind in ("grid", "stack")
        overrides = ("columns", "gap") if kind == "grid" else ("direction", "gap")
        extra = ("responsive", *overrides) if container else ()
        record(node, path, ("id", "type", *c["nodes"][kind]), extra)
        key = node["id"]
        require(
            identifier(key) and key not in nodes,
            path + ".id",
            "Invalid or duplicate node ID",
        )
        nodes.add(key)
        require(
            depth <= c["maxDepth"] and len(nodes) <= c["maxNodes"],
            path,
            "Exceeded tree budget",
        )
        if container:
            layout(node, path)
            responsive = node.get("responsive", {})
            record(responsive, path + ".responsive", (), ("phone", "tablet", "desktop"))
            for profile, props in responsive.items():
                p = f"{path}.responsive.{profile}"
                record(props, p, (), overrides)
                layout(props, p)
            require(
                isinstance(node["children"], list), path + ".children", "Expected array"
            )
            for index, child in enumerate(node["children"]):
                visit(child, f"{path}.children[{index}]", depth + 1)
        elif kind == "text":
            require(string(node["text"]), path + ".text", "Expected text")
        else:
            require(string(node["label"]), path + ".label", "Expected accessible label")
            ref = node["bindingId"]
            require(
                isinstance(ref, str) and ref in doc["bindings"],
                path + ".bindingId",
                "Unknown binding",
            )
            if "actionId" in node:
                aid = node["actionId"]
                require(
                    isinstance(aid, str) and aid in doc["actions"],
                    path + ".actionId",
                    "Unknown action",
                )
                action, binding = doc["actions"][aid], doc["bindings"][ref]
                op = "set_power" if kind == "switch" else "set_brightness"
                require(
                    action["operation"] == op
                    and binding["field"] == c["operations"][op][0]
                    and action["entityId"] == binding["entityId"],
                    path + ".actionId",
                    "Control does not match reading",
                )

    for i, view in enumerate(views):
        p = f"$.views[{i}]"
        record(view, p, ("id", "title", "root"))
        require(
            identifier(view["id"]) and view["id"] not in view_ids,
            p + ".id",
            "Invalid or duplicate view ID",
        )
        require(string(view["title"]), p + ".title", "Expected title")
        view_ids.add(view["id"])
        visit(view["root"], p + ".root", 1)
    require(
        isinstance(doc["defaultViewId"], str) and doc["defaultViewId"] in view_ids,
        "$.defaultViewId",
        "Unknown default view",
    )
