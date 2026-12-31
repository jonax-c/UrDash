"""Typed, owner-only presentation edits. Never accept a client document or JSON path."""

from copy import deepcopy
from hashlib import sha256
from json import dumps

from . import structure, tuning
from .contract import ADJUSTABLE, ICON_DEFAULTS, Problem, iter_nodes, valid_geometry
from .dashboard_composition import media_groups
from .icon_catalog import DISPLAY_ICONS
from .illustrations import has_illustration, validate_art

LIMITS = {"title": 160, "label": 120, "text": 500, "bundledIcon": 96}


def fields(doc, catalog, *, carry_icons=False, groups_out=None):
    """Return mutable targets with semantic identities for this authorized document."""
    result = {}
    for view in doc["views"]:
        vid = view["id"]
        if not (view.get("composition") or view.get("weather")):
            result["document.title"] = (doc, "title", ())
            result["document.titleScale"] = (doc, "titleScale", ())
            result["document.hideTitle"] = (doc, "hideTitle", ())
        if not doc["theme"].get("sculptedBoard"):
            result[f"view.{vid}.title"] = (view, "title", (bool(view.get("weather")),))
            if view.get("composition") or view.get("weather"):
                result[f"view.{vid}.titleScale"] = (
                    view,
                    "titleScale",
                    (bool(view.get("weather")),),
                )
                result[f"view.{vid}.hideTitle"] = (
                    view,
                    "hideTitle",
                    (bool(view.get("weather")),),
                )
            if structure.mast_allowed(doc, view):
                for attr in structure.MAST:
                    result[f"view.{vid}.{attr}"] = (view, attr, ("mast",))
            if has_illustration(view, doc["theme"]):
                for attr in ("headerArt", "hideIllustration"):
                    result[f"view.{vid}.{attr}"] = (view, attr, ())
        weather = list(view.get("weather", {}).values())
        players = media_groups(
            view["root"].get("children", []), doc["bindings"], doc["actions"]
        )
        nested = {n for group in players for n in group.values()}
        for node in iter_nodes(view["root"]):
            if node["id"] in nested:
                continue
            kind = node["type"]
            if kind not in ("text", "value", "switch", "slider"):
                continue
            if node["id"] in weather or any(
                k in node
                for k in (
                    "stateStyle",
                    "kioskPill",
                    "kioskDetails",
                    "viewerName",
                    "disabledReason",
                    "playback",
                    "readout",
                    "switchTile",
                    "stepButtons",
                    "dimmerPowerId",
                    "kioskSteps",
                    "energyReading",
                    "historyLevel",
                    "sculptedLevel",
                )
            ):
                continue
            binding = doc["bindings"].get(node.get("bindingId"))
            action = doc["actions"].get(node.get("actionId"))
            if binding and binding.get("entityId") not in catalog:
                continue
            if action:
                cap = catalog.get(action["entityId"], {})
                if (
                    action["operation"] not in cap.get("operations", ())
                    or cap.get("controls", {}).get(action["operation"], {}).get("risk")
                    == "confirm"
                ):
                    continue
            identity = (
                kind,
                node.get("role"),
                node.get("headingLevel"),
                binding,
                action,
            )
            key = f"node.{vid}.{node['id']}."
            attr = "text" if kind == "text" else "label"
            if attr in node:
                result[key + attr] = (node, attr, identity)
                if carry_icons or "bundledIcon" in node:
                    result[key + "bundledIcon"] = (node, "bundledIcon", identity)
                    if kind in ADJUSTABLE:
                        for prop in ICON_DEFAULTS:
                            result[key + prop] = (node, prop, identity)
        for node, props, groups in tuning.targets(doc, view):
            key = f"node.{vid}.{node['id']}."
            members = [node]
            if set(props).intersection(
                (*structure.FILTER, *structure.POWER, "foldBrightness")
            ):
                members = structure.members(node)
            elif groups:
                ids = {k for group in groups for k in group}
                members = [child for child in node["children"] if child["id"] in ids]
            signature = []
            authorized = True
            for member in sorted(members, key=lambda item: item["id"]):
                binding = doc["bindings"].get(member.get("bindingId"))
                action = doc["actions"].get(member.get("actionId"))
                if (
                    binding
                    and binding.get("entityId")
                    and binding["entityId"] not in catalog
                ):
                    authorized = False
                if action:
                    cap = catalog.get(action["entityId"], {})
                    if (
                        action["operation"] not in cap.get("operations", ())
                        or cap.get("controls", {})
                        .get(action["operation"], {})
                        .get("risk")
                        == "confirm"
                    ):
                        authorized = False
                signature.append((member["id"], member["type"], binding, action))
            if not authorized:
                continue
            if "readingScale" in props and "readingLabel" not in props:
                # These are label/icon fields, never the bound value or series.
                for prop in ("label", "bundledIcon"):
                    if prop in node and key + prop not in result:
                        result[key + prop] = (node, prop, (node["type"], signature))
            for attr in props:
                identity = (
                    node["type"],
                    signature,
                    [sorted(row) for row in groups],
                    node.get("item"),
                    bool(view.get("weather", {}).get("details"))
                    if node["id"] == view.get("weather", {}).get("conditionId")
                    else None,
                )
                result[key + attr] = (node, attr, identity)
                if attr == "cardOrder" and groups_out is not None:
                    groups_out[key + attr] = groups
    return result


def fingerprint(base, expected, changes):
    payload = dumps([base, expected, changes], sort_keys=True)
    return sha256(payload.encode()).hexdigest()


def apply_changes(base, changes, catalog):
    if not 1 <= len(changes) <= 64:
        raise Problem("invalid_input", "每次請修改 1 至 64 個欄位。")
    doc = deepcopy(base["document"])
    groups = {}
    available = fields(doc, catalog, groups_out=groups)
    protected = set(base.get("protected", []))
    seen = set()
    for change in changes:
        key = change["field"]
        if key not in available or key in seen:
            raise Problem("invalid_input", "欄位重複或已不允許編輯。")
        seen.add(key)
        node, attr, _ = available[key]
        value = change["value"]
        if attr == "readingLabel" and isinstance(value, str):
            value = value.strip()
        if attr in ("headerArt", "hideTitle", "hideIllustration", "titleScale"):
            if value is None:
                if change["protect"]:
                    raise Problem("invalid_input", "還原預設值時請解除保護。")
            elif attr == "titleScale":
                if not tuning.valid("readingScale", value):
                    raise Problem("invalid_input", "請選擇有效的標題大小。")
            elif attr == "headerArt":
                validate_art(value)
            elif type(value) is not bool:
                raise Problem("invalid_input", "請選擇顯示或隱藏。")
        elif attr in tuning.TUNING or attr in structure.MAST:
            if value is None:
                if change["protect"]:
                    raise Problem("invalid_input", "還原預設值時請解除保護。")
            elif not tuning.valid(attr, value, groups.get(key, ()), node=node):
                raise Problem("invalid_input", "請檢查標籤樣式、色碼、間距或排序範圍。")
        elif attr in ICON_DEFAULTS:
            if not valid_geometry(attr, value):
                raise Problem("invalid_input", "圖示位置或大小超出可用範圍。")
        elif (
            not isinstance(value, str)
            or not (value := value.strip())
            or len(value) > LIMITS[attr]
            or (attr == "bundledIcon" and value not in DISPLAY_ICONS)
        ):
            raise Problem("invalid_input", "請檢查文字長度或從內建圖示中選擇。")
        if value == node.get(attr, ICON_DEFAULTS.get(attr)) and change["protect"] == (
            key in protected
        ):
            raise Problem("invalid_input", "欄位沒有變更。")
        if (
            value is None
            or value == ICON_DEFAULTS.get(attr)
            or value == tuning.READING_DEFAULTS.get(attr)
        ) and not change["protect"]:
            node.pop(attr, None)
        else:
            node[attr] = deepcopy(value)
        if change["protect"]:
            protected.add(key)
        else:
            protected.discard(key)
    return doc, sorted(protected)


def carry(base, generated, catalog, release):
    """Reconcile after model validation, before final validation and atomic save."""
    locks = base.get("protected", [])
    if not set(release).issubset(locks):
        raise Problem("invalid_input", "請重新確認可解除保護的欄位。")
    if not locks:
        return generated, [], []
    before = fields(base["document"], catalog)
    doc = deepcopy(generated)
    after = fields(doc, catalog, carry_icons=True)
    retained, missing, overridden = [], 0, 0
    # Restore a protected symbol before considering the geometry attached to it.
    for key in sorted(locks):
        if key not in before or key not in after or before[key][2] != after[key][2]:
            missing += 1
            continue
        target, attr, _ = after[key]
        if (
            attr
            in (
                *structure.MAST,
                "headerArt",
                "hideTitle",
                "hideIllustration",
                "titleScale",
            )
            and key in release
        ):
            continue
        if attr in ICON_DEFAULTS and not target.get("bundledIcon"):
            missing += 1
            continue
        original = before[key][0][attr]
        if target.get(attr, ICON_DEFAULTS.get(attr)) != original or attr not in target:
            if key in release:
                continue
            target[attr] = original
            overridden += 1
        retained.append(key)
    if overridden and doc == base["document"]:
        raise Problem(
            "manual_protected",
            "修改的欄位受到保護。請勾選要交給 AI 調整的欄位，再試一次。",
        )
    warnings = []
    if overridden:
        warnings.append(
            {
                "code": "manual_retained",
                "message": f"已優先保留 {overridden} 項手動微調。",
            }
        )
    if missing:
        warnings.append(
            {
                "code": "manual_unmatched",
                "message": f"結構或授權已改變，有 {missing} 項微調待重新指定。",
            }
        )
    return doc, retained, warnings
