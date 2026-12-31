"""Local, all-or-nothing commands for a selected layout host.

Resolve references against this document only. No model-generated node IDs,
query changes, unit assumptions or arbitrary field paths.
"""

import re

from . import structure as st
from .contract import Problem, iter_nodes
from .tuning import order_groups

MEDIA = "複合播放器不能拆分、刪除播放鍵或移動音量。請保留整張播放器，或另選獨立的音量讀值調整外觀。"
GUIDE = {
    "plotHours": "請選取有足夠滾動歷史的圖表，或只輸入「改成折線，隱藏軸線」。",
    "plotAxes": "請選一般歷史圖，輸入「改成折線，隱藏軸線」。",
    "onlyActive": "請選一般開關清單群組，輸入「只顯示開啟中的，最多五列」。",
    "foldBrightness": "請選含獨立亮度滑桿的一般控制群組，輸入「收起亮度滑桿」。不可拆分複合控制。",
    "visibleReadings": "請選一般感測讀數群組，用完整名稱指定要保留的項目。",
    "displayPower": "只能換算 W、kW 功率。若含電量百分比或 kWh，請保留原單位，改用「只顯示太陽能和電池」。",
    "eventDisplay": "請選「下一個行程」日曆卡，輸入「顯示剩餘天數」。不會改變事件來源或篩選條件。",
    "titleAnchor": "請改選「標題與插畫」共同區域。單選標題可輸入「標題放大一點」。",
    "cardOrder": "請選同一個一般群組，使用同層的完整名稱，或在「卡片排序」逐項上下移動。",
}
NAMES = {
    "plotHours": "時間範圍",
    "plotAxes": "座標軸",
    "plotStyle": "圖表類型",
    "rowLimit": "列數",
    "roomSort": "房間排序",
    "onlyActive": "開啟狀態篩選",
    "displayPower": "功率單位",
    "visibleReadings": "讀數篩選",
    "eventDisplay": "行程倒數",
    "titleAnchor": "標題位置",
    "artScale": "插畫大小",
    "cardOrder": "排序",
    "cardGap": "間距",
    "foldBrightness": "亮度收合",
}
COUNT = (
    r"(\d{1,4}|[一二三四五六七八九兩]?十[一二三四五六七八九]?|[一二三四五六七八九兩])"
)


def number(s):
    if s.isdecimal():
        return int(s)
    digits = "零一二三四五六七八九"
    a, t, b = s.replace("兩", "二").partition("十")
    return (
        digits.index(a or "一") * 10 + digits.index(b or "零") if t else digits.index(a)
    )


def reject(reason, prop=""):
    raise Problem(
        "region_scope",
        f"{reason} 已拒絕整次修改。"
        + GUIDE.get(prop, "請一次選取一個區塊，或使用「修訂草稿」修改整頁。"),
    )


def name(row):
    if row.get("children"):
        return next(
            (n.get("text", "") for n in row["children"] if n["type"] == "text"), ""
        )
    return row.get("readingLabel") or row.get("label", "")


def match_row(text, rows):
    text = text.removesuffix("區")

    def label(r):
        return re.sub(r"\s+", "", name(r)).removesuffix("區")

    exact = [r for r in rows if label(r) == text]
    hits = exact or [r for r in rows if text and text in label(r)]
    if not text or len(hits) != 1:
        reject(f"選取區內找不到唯一的「{text[:35]}」。", "cardOrder")
    return hits[0]["id"]


def move(doc, view, node, a, b, swap):
    if (
        node.get("type") not in ("grid", "stack")
        or view.get("composition")
        or not st.general(doc, view)
    ):
        reject("這個版面沒有可自由移動的同層區塊。", "cardOrder")
    rows = st.members(node)
    first, second = match_row(a, rows), match_row(b, rows)
    groups = order_groups(doc, view, node)
    order = [list(g) for g in node.get("cardOrder", groups)]
    for g in order:
        if first == second or first not in g or second not in g:
            continue
        if swap:
            i, j = g.index(first), g.index(second)
            g[i], g[j] = g[j], g[i]
        else:
            if (
                node["type"] == "grid"
                and (
                    node.get("columns", 1) != 1
                    or any(
                        r.get("columns", 1) != 1
                        for r in node.get("responsive", {}).values()
                    )
                )
            ) or (node["type"] == "stack" and node.get("direction") == "horizontal"):
                reject("多欄只能調整順序，不能保證上下位置。", "cardOrder")
            g.remove(first)
            g.insert(g.index(second) + 1, first)
        return order
    reject("這兩項不能跨群組或拆開移動。", "cardOrder")


def parse(part, doc, view, node):
    if m := re.fullmatch(
        r"(?:只)?(?:顯示|保留|看)?(?:最近|過去|近)" + COUNT + r"小時", part
    ):
        return "plotHours", number(m[1])
    if m := re.fullmatch(r"(?:改成|改為|換成|使用)?(折線|長條|面積)圖?", part):
        return "plotStyle", {"折線": "line", "長條": "bars", "面積": "area"}[m[1]]
    if m := re.fullmatch(r"(隱藏|移除|不要|顯示)(?:座標)?軸線?", part):
        return "plotAxes", "visible" if m[1] == "顯示" else "hidden"
    if re.fullmatch(
        r"只(?:顯示|留|保留)(?:已)?(?:開啟|打開|開著)(?:中)?的?(?:開關|項目)?", part
    ):
        return "onlyActive", "on"
    if re.fullmatch(r"(?:依|按|根據)(?:房間|區域)排序", part):
        return "roomSort", "area"
    if m := re.fullmatch(
        r"(?:最多|上限|只顯示前)(?:顯示)?" + COUNT + r"[列筆項]", part
    ):
        return "rowLimit", number(m[1])
    if m := re.fullmatch(r"(?:把|將)?(.+?)[與和跟、](.+?)交換(?:位置|順序)?", part):
        return "cardOrder", move(doc, view, node, m[1], m[2], True)
    if m := re.fullmatch(r"(?:把|將)?(.+?)移[到至](.+?)(?:下面|下方|後面)", part):
        return "cardOrder", move(doc, view, node, m[1], m[2], False)
    if re.fullmatch(
        r"(?:把|將)?(?:亮度滑桿收起(?:來)?|收起亮度滑桿|折疊亮度滑桿)", part
    ):
        return "foldBrightness", "collapsed"
    if re.fullmatch(r"間距(?:加大|增加|大一點)", part):
        return "cardGap", min(
            32,
            node.get("cardGap", {"small": 8, "large": 24}.get(node.get("gap"), 12)) + 8,
        )
    if re.fullmatch(r"只(?:顯示|留下?|保留)(?:下一個|下一筆)(?:行程|事件)", part):
        return "eventDisplay", "date"
    if re.fullmatch(
        r"(?:改[成為])?(?:顯示)?(?:下一個(?:事件|行程)的?)?(?:剩餘|倒數)天數", part
    ):
        return "eventDisplay", "days"
    if m := re.fullmatch(
        r"(?:數值|單位|功率)?(?:改[成為]|換算[成為]|用)(kW|W)", part, re.IGNORECASE
    ):
        return "displayPower", "kW" if len(m[1]) > 1 else "W"
    if m := re.fullmatch(r"(?:把)?標題移[到至](左下|右下|左上|右上)角?", part):
        return "titleAnchor", dict(
            zip(
                ("左下", "右下", "左上", "右上"), st.CHOICES["titleAnchor"], strict=True
            )
        )[m[1]]
    if m := re.fullmatch(r"(?:把)?插畫縮小(?:至|到)?(一半|25%|50%|75%)", part):
        return "artScale", 50 if m[1] == "一半" else int(m[1][:-1])
    if (
        (m := re.fullmatch(r"只(?:顯示|保留|留下?)(.+)", part))
        and node.get("type")
        in (
            "grid",
            "stack",
        )
        and "visibleReadings" in st.group_fields(doc, view, node)
    ):
        return "visibleReadings", [
            match_row(label, st.members(node)) for label in re.split("[與和跟、]", m[1])
        ]
    return None


def check_order(doc, target, caps):
    """Moving a container must not bypass the restrictions on its children."""
    for node in iter_nodes(target):
        children = node.get("children", [])
        if (
            node.keys()
            & {
                "appearance",
                "stateStyle",
                "switchTile",
                "playback",
                "disabledReason",
                "placement",
                "panels",
                "stepButtons",
                "dimmerPowerId",
                "dimmerToggleId",
            }
            or st.control_groups(children, doc["actions"])
            or st.media_groups(children, doc["bindings"], doc["actions"])
        ):
            reject("這個區段含固定版面、狀態圖或複合控制。請改選只含獨立項目的群組。")
        action = doc["actions"].get(node.get("actionId"))
        if action:
            cap = caps.get(action["entityId"], {})
            op = action["operation"]
            if (
                op not in cap.get("operations", ())
                or cap.get("controls", {}).get(op, {}).get("risk") == "confirm"
            ):
                reject("這個區段含受限控制。請改選不需確認且有操作權的群組。")
        entity = doc["bindings"].get(node.get("bindingId"), {}).get("entityId")
        if entity and entity not in caps:
            reject("這個區段含已撤權的讀數。請重新核准實體或改選其他群組。")


def check_power(doc, target, caps, patch):
    if not patch.keys() & set(st.POWER) or not patch.get(
        "displayPower", target.get("displayPower")
    ):
        return
    selected = patch.get("visibleReadings", target.get("visibleReadings"))
    for row in st.members(target):
        if selected and row["id"] not in selected:
            continue
        entity = doc["bindings"][row["bindingId"]]["entityId"]
        if caps.get(entity, {}).get("unit") not in st.UNITS:
            reject(f"「{name(row)}」不是可換算的功率。", "displayPower")


def local(doc, target, key, allowed, text, locked=()):
    if "播放鍵" in text or re.search(r"(?:音量移|播放器.*進度條)", text):
        reject(MEDIA)
    if re.search(
        r"(?:改|換|移除|解除|更換|新增)(?:成|到|用)?(?:綁定|實體|資料來源|裝置命令)|(?:其他區塊|另一張卡)",
        text,
    ):
        reject("區域修改不能換綁定、改命令或操作其他區域。")
    view = next(
        (
            v
            for v in doc["views"]
            if key.startswith((f"view.{v['id']}.", f"node.{v['id']}."))
        ),
        None,
    )
    view = view or {}
    parts = [p for p in re.split(r"[,，。；;\n]+", re.sub(r"[ \t　]+", "", text)) if p]
    patch = {}
    rest = []
    for part in parts:
        cmd = parse(part, doc, view, target)
        if not cmd:
            rest.append(part)
            continue
        attr, value = cmd
        if attr not in allowed:
            reason = GUIDE.get(attr, "")
            if attr in st.MAST:
                reason = GUIDE["titleAnchor"]
            if attr in ("roomSort", "rowLimit"):
                reason = GUIDE["onlyActive"]
            if attr == "plotStyle":
                reason = GUIDE["plotAxes"]
            if attr in target or attr in locked:
                reject(
                    f"「{NAMES[attr]}」已受保護或有未儲存修改。請儲存草稿並解除該欄保護，再試一次。"
                )
            reject(f"所選區域不支援「{NAMES[attr]}」。" + reason)
        if attr in patch and patch[attr] != value and attr != "eventDisplay":
            reject(f"「{NAMES[attr]}」出現兩種要求。請只指定一種。")
        patch[attr] = value
    if patch and rest:
        reject(f"無法一併處理「{rest[0][:40]}」。請把這部分分開輸入。")
    return patch or None


def layout_schema(allowed, props):
    """Named references are user words, never project IDs or data from other cards."""
    if "cardOrder" in allowed:
        props["movePair"] = {
            "type": "object",
            "properties": {
                "operation": {"type": "string", "enum": ["swap", "below"]},
                "first": {"type": "string"},
                "second": {"type": "string"},
            },
            "required": ["operation", "first", "second"],
            "additionalProperties": False,
        }
    if "visibleReadings" in allowed:
        props["keepLabels"] = {"type": "array", "items": {"type": "string"}}


def named_patch(doc, key, target, text, patch):
    def literal(value):
        if not value.strip() or value not in text:
            reject("項目名稱必須出現在提示中。請逐一列出群組內名稱。")
        return re.sub(r"\s+", "", value)

    if pair := patch.pop("movePair", None):
        view = next(v for v in doc["views"] if key.startswith(f"node.{v['id']}."))
        patch["cardOrder"] = move(
            doc,
            view,
            target,
            literal(pair["first"]),
            literal(pair["second"]),
            pair["operation"] == "swap",
        )
    names = patch.pop("keepLabels", None)
    if names is not None:
        if not names:
            reject("請至少保留一個讀數。", "visibleReadings")
        patch["visibleReadings"] = [
            match_row(literal(n), st.members(target)) for n in names
        ]
    return patch
