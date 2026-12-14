"""Select presentation for a live, single-source weather card."""

import re

from .contract import record, require

WEATHER_CARD = re.compile(r"天氣卡|天气卡|\bweather card\b", re.IGNORECASE)
LOOKS = {
    "nocturne": r"雨夜|深夜|nocturne|rainy night",
    "storybook": r"手繪|手绘|繪本|绘本|storybook|hand.drawn",
    "editorial": r"黑白|單色|单色|monochrome|editorial",
    "afterglow": r"黃昏|黄昏|暮光|暮色|dusk|afterglow",
    "alpine": r"高山|雪山|雪林|alpine|mountain",
}
EFFECTS = {
    "rain": r"雨滴|雨絲|雨丝|raindrop|rain streak",
    "sunHalo": r"日暈|日晕|陽光光暈|阳光光晕|sun halo",
    "snow": r"雪花|降雪動態|降雪动态|snowflake",
}
ROLES = {
    "conditionId": ("value", "entity", "condition"),
    "temperatureId": ("value", "entity", "current_temperature"),
    "humidityId": ("value", "entity", "humidity"),
    "forecastId": ("seriesDay", "forecast", "condition"),
}


def appearance(brief):
    look = next(
        (name for name, cues in LOOKS.items() if re.search(cues, brief, re.IGNORECASE)),
        None,
    )
    static = re.search(
        r"完全靜態|完全静态|靜態構圖|静态构图|靜態天氣卡|静态天气卡|不加動畫|不加动画|\bstatic weather card\b|no animation",
        brief,
        re.IGNORECASE,
    )
    effect = next(
        (
            name
            for name, cues in EFFECTS.items()
            if re.search(cues, brief, re.IGNORECASE)
        ),
        "none",
    )
    return look, "none" if static else effect


def weather_card(doc, brief, warnings):
    if not WEATHER_CARD.search(brief):
        return
    view = doc["views"][0]
    children = view["root"].get("children", [])
    bindings = doc["bindings"]
    forecast = next(
        (node for node in children if node["id"] == "prompt_forecast"), None
    )
    roles = {}
    if forecast:
        entity = bindings[forecast["bindingId"]]["entityId"]
        for role, expected in ROLES.items():
            match = next(
                (
                    node
                    for node in children
                    if role_matches(node, bindings, expected, entity)
                ),
                None,
            )
            if match:
                roles[role] = match["id"]
    if roles.keys() != ROLES.keys():
        warnings.append(
            "請核准一個同時有天氣狀態、溫度、濕度和逐日預報的實體。"
            if doc["theme"].get("locale") == "zh-Hant"
            else "Approve one weather entity providing condition, temperature, humidity and daily forecasts."
        )
        return
    view["weather"] = weather_style(roles, brief)
    # The integrated card draws its own current-condition art and consumes the daily series.
    children[:] = [
        node
        for node in children
        if node["id"] != "readings"
        and not (
            node["type"] in ("icon", "chart")
            and bindings.get(node.get("bindingId"), {}).get("entityId") == entity
            and (
                node["type"] == "icon"
                or bindings[node["bindingId"]]["source"] == "forecast"
            )
        )
    ]


def weather_style(roles, brief, proposal=None):
    look, effect = appearance(brief)
    proposed = (proposal or {}).get("look")
    return {
        **{key: roles[key] for key in ROLES},
        "look": look or (proposed if proposed in LOOKS else "editorial"),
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
            or binding.get("period") == "daily"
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
    record(card, path, ("look", "effect", *ROLES))
    require(
        isinstance(card["look"], str) and card["look"] in LOOKS,
        path + ".look",
        "Unknown weather look",
    )
    require(
        card["effect"] in ("none", *EFFECTS), path + ".effect", "Unknown weather effect"
    )
    children = {node["id"]: node for node in root["children"]}
    require(
        all(isinstance(card[role], str) and card[role] in children for role in ROLES),
        path,
        "Use four direct weather nodes",
    )
    forecast = children[card["forecastId"]]
    entity = bindings.get(forecast.get("bindingId"), {}).get("entityId")
    require(
        isinstance(entity, str)
        and entity.startswith("weather.")
        and all(
            role_matches(children[card[role]], bindings, expected, entity)
            for role, expected in ROLES.items()
        ),
        path,
        "Use one approved weather entity for condition, temperature, humidity and daily forecast",
    )
