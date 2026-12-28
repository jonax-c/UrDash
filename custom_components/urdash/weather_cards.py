"""Select presentation for a live, single-source weather card."""

import re

from .contract import record, require

WEATHER_CARD = re.compile(
    r"天氣卡|天气卡|天[氣气](?:狀態|状态)?(?:的)?(?:動[畫態]|动[画态])|(?:動[畫態]|动[画态])天[氣气]|animated weather\b|\bweather card\b|^\s*(?:天氣|天气|weather)(?:[。.!！])?\s*$",
    re.IGNORECASE,
)
LOOKS = {
    "coast": r"海邊|海边|海岸|海景|海面|ocean|seaside|coast",
    "storm": r"雷雨天[氣气]卡|雷暴|thunderstorm|stormy sky",
    "nocturne": r"雨夜|深夜|nocturne|rainy night",
    "storybook": r"手繪|手绘|繪本|绘本|storybook|hand.drawn",
    "editorial": r"黑白|單色|单色|monochrome|editorial",
    "afterglow": r"黃昏|黄昏|暮光|暮色|dusk|afterglow",
    "alpine": r"高山|雪山|雪林|alpine|mountain",
}
WEATHER_LAYOUTS = {
    "cinematic": "full-bleed atmospheric scene, masthead and instrument rail",
    "collage": "oversized illustrated sticker, separate metric notes and forecast stickers",
    "ledger": "print masthead, labeled observation facts and forecast table",
    "panorama": "edge-to-edge scenic art with foreground readings and a forecast band",
    "fieldnotes": "textured field journal, illustrated plate and vertical forecast log",
}
LAYOUT_CUES = {
    "cinematic": r"全幅雨幕|底部資訊列|全幅雨景|instrument rail|cinematic layout",
    "collage": r"貼紙拼貼|貼紙感拼貼|贴纸拼贴|拼貼構圖|sticker collage|collage layout",
    "ledger": r"報紙欄格|报纸栏格|表格構圖|表格排版|newsprint columns|ledger layout",
    "panorama": r"全幅晚霞|全幅暮色|全景構圖|晚霞場景|panorama layout|full.bleed sunset",
    "fieldnotes": r"手帳紙紋|手帐纸纹|手帳版面|觀測手帳|field journal layout|fieldnotes layout",
}
DEFAULT_LAYOUT = {
    "coast": "panorama",
    "storm": "cinematic",
    "nocturne": "cinematic",
    "storybook": "collage",
    "editorial": "ledger",
    "afterglow": "panorama",
    "alpine": "fieldnotes",
}
EFFECTS = {
    "rain": r"雨滴|雨絲|雨丝|raindrop|rain streak",
    "sunHalo": r"日暈|日晕|陽光光暈|阳光光晕|sun halo",
    "snow": r"雪花|降雪動態|降雪动态|snowflake",
}
# These policies select effects at display time, never from a forecast or
# the station state at generation time. Keep the legacy single-effect values.
LIVE_EFFECTS = ("live", "precipitation")
MOTION = re.compile(
    r"動[畫態]|动[画态]|漂移|飄移|飘移|緩推|波光粼粼|隨天氣|跟著天氣|跟[著随隨].{0,8}天氣|"
    r"\b(?:animat(?:e|ed|ion|ions)|moving|motion|drifting|pulsing)\b",
    re.IGNORECASE,
)
ROLES = {
    "conditionId": ("value", "entity", "condition"),
    "temperatureId": ("value", "entity", "current_temperature"),
    "humidityId": ("value", "entity", "humidity"),
    "forecastId": ("seriesDay", "forecast", "condition"),
    "hourlyId": ("chart", "forecast", "condition"),
}


def weather_motion(brief):
    """None means no motion instruction (particularly important for edits)."""
    intent = re.sub(
        r"(?:減少動態|减少动态|reduced.motion)(?:時|时)?[^，。,.]{0,12}(?:靜態|静态|static)|減少動態|减少动态|reduced.motion",
        "",
        brief,
        flags=re.IGNORECASE,
    )
    static = re.search(
        r"(?:完全|保持)?[靜静][態态]|(?:不(?:要|加|用|需|需要)?|無|无|關閉|关闭|停用|取消|移除|關掉|去掉)(?:所有|全部|任何|加上|有)?(?:動[畫態]|动[画态])|(?:動[畫態]|动[画态])(?:效果)?(?:關掉|關閉|停用|取消|移除)|"
        r"\bstatic\b|\b(?:no|without|disable|turn off) (?:(?:any|all|the) )?(?:animations?|motion)\b",
        intent,
        re.IGNORECASE,
    )
    if static:
        return "none"
    effects = [
        name for name, cue in EFFECTS.items() if re.search(cue, intent, re.IGNORECASE)
    ]
    if MOTION.search(intent) or len(effects) > 1 or (not effects and "呼吸" in intent):
        stop = re.search(
            r"雨停.{0,8}停|只在下雨|only when raining|stop when (?:the )?rain stops",
            intent,
            re.IGNORECASE,
        )
        return "precipitation" if stop else "live"
    return effects[0] if effects else None


def appearance(brief):
    look = next(
        (name for name, cues in LOOKS.items() if re.search(cues, brief, re.IGNORECASE)),
        None,
    )
    effect = weather_motion(brief) or "none"
    if not look and effect in LIVE_EFFECTS:
        look = "nocturne"
    return look, effect


def select_weather(brief, catalog):
    stations = {key for key in catalog if key.startswith("weather.")}
    named = set(re.findall(r"weather[.][a-z0-9_]+", brief.lower()))
    if named:
        stations &= named
    return next(iter(stations)) if len(stations) == 1 else None


def weather_card(doc, brief, warnings, catalog):
    if not WEATHER_CARD.search(brief):
        return
    entity = select_weather(brief, catalog)
    if not entity:
        return
    view = doc["views"][0]
    children = view["root"].get("children", [])
    bindings = doc["bindings"]
    roles = {}
    for role, expected in ROLES.items():
        match = next(
            (
                node
                for node in children
                if role_matches(node, bindings, expected, entity)
                and (
                    expected[1] != "forecast"
                    or node["id"] in ("prompt_forecast", "prompt_hourly")
                )
            ),
            None,
        )
        if match:
            roles[role] = match["id"]
    if not {"conditionId", "temperatureId", "humidityId"} <= roles.keys():
        warnings.append(
            "請核准一個天氣實體。"
            if doc["theme"].get("locale") == "zh-Hant"
            else "Approve one weather entity."
        )
        return
    if view["title"] in ("Overview", "總覽"):
        view["title"] = doc["title"]
    view["weather"] = weather_style({**roles, "details": True}, brief)
    # Remove duplicate stock art and charts only for the selected station.
    children[:] = [
        node
        for node in children
        if node["id"] != "readings"
        and not (
            node["id"] not in roles.values()
            and node["type"] in ("icon", "chart")
            and bindings.get(node.get("bindingId"), {}).get("entityId") == entity
            and (
                node["type"] == "icon"
                or bindings[node["bindingId"]]["source"] == "forecast"
            )
        )
    ]


def weather_style(roles, brief, proposal=None):
    look, effect = appearance(brief)
    proposal = proposal or {}
    palette = proposal.get("look")
    palette = look or (palette if palette in LOOKS else "editorial")
    explicit = next(
        (
            name
            for name, cues in LAYOUT_CUES.items()
            if re.search(cues, brief, re.IGNORECASE)
        ),
        None,
    )
    proposed = proposal.get("layout")
    layout = explicit or (
        proposed
        if not look and proposed in WEATHER_LAYOUTS
        else DEFAULT_LAYOUT[palette]
    )
    return {
        **{key: roles[key] for key in (*ROLES, "details") if key in roles},
        **(
            {"compactLedger": True}
            if layout == "ledger" and not look and not explicit
            else {}
        ),
        "look": palette,
        "layout": layout,
        "effect": effect,
    }


def role_matches(node, bindings, expected, entity):
    kind, source, field = expected
    binding = bindings.get(node.get("bindingId"), {})
    return (
        node["type"] == kind
        and binding.get("source") == source
        and binding.get("field") == field
        and binding.get("entityId") == entity
        and (
            source != "forecast"
            or kind == "chart"
            and binding.get("period") == "hourly"
            or kind == "seriesDay"
            and binding.get("period") == "daily"
            and node["item"]["display"] == "weather"
        )
    )


def validate_weather_card(view, theme, bindings, path):
    root = view["root"]
    require(
        "presentation" in theme and root["type"] in ("grid", "stack"),
        path,
        "Expected a themed grid or stack",
    )
    card = view["weather"]
    record(
        card,
        path,
        ("look", "effect", "conditionId", "temperatureId", "humidityId"),
        ("layout", "compactLedger", "forecastId", "hourlyId", "details"),
    )
    if "details" in card:
        require(card["details"] is True, path, "Expected detailed readings")
    if "compactLedger" in card:
        require(
            card["compactLedger"] is True and card.get("layout") == "ledger",
            path,
            "Expected compact ledger",
        )
    if "layout" in card:
        require(
            isinstance(card["layout"], str) and card["layout"] in WEATHER_LAYOUTS,
            path + ".layout",
            "Unknown weather composition",
        )
    require(
        isinstance(card["look"], str) and card["look"] in LOOKS,
        path + ".look",
        "Unknown weather look",
    )
    require(
        card["effect"] in ("none", *EFFECTS, *LIVE_EFFECTS),
        path + ".effect",
        "Unknown weather effect",
    )
    children = {node["id"]: node for node in root["children"]}
    require(
        all(
            isinstance(card[role], str) and card[role] in children
            for role in ROLES
            if role in card
        ),
        path,
        "Use direct weather nodes",
    )
    current = children[card["conditionId"]]
    entity = bindings.get(current.get("bindingId"), {}).get("entityId")
    require(
        isinstance(entity, str)
        and entity.startswith("weather.")
        and all(
            role_matches(children[card[role]], bindings, expected, entity)
            for role, expected in ROLES.items()
            if role in card
        ),
        path,
        "Use one approved weather entity for condition, temperature, humidity and available forecasts",
    )
