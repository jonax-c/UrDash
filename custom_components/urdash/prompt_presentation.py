"""Prepare localized presentation and required features before provider planning."""

import re

from .contract import iter_nodes
from .dashboard_composition import apply_composition, layout_hint
from .dashboard_theme import PRESET_FLAGS, apply_theme, chinese_locale, intent
from .icon_catalog import add_bundled_icons
from .weather_cards import WEATHER_CARD, select_weather, weather_card

CLOCK = re.compile(
    r"時鐘|时钟|大時計|目前時間|現在時間|current time|\b(?:large |big )?clock\b",
    re.IGNORECASE,
)
LARGE_CLOCK = re.compile(
    r"大時鐘|大时钟|大字.{0,8}目前時間|(?:large|big|prominent) clock", re.IGNORECASE
)
CHART = re.compile(
    r"長條圖|长条图|柱狀圖|柱状图|折線圖|折线图|趨勢圖|趋势图|圖表|图表|\b(?:bar|line|trend) chart\b",
    re.IGNORECASE,
)
BAR = re.compile(r"長條|长条|柱狀|柱状|\bbar chart\b", re.IGNORECASE)
FORECAST = re.compile(
    r"(?:逐時|逐时|分時|分时|每小時|每小时)(?:天氣|天气|預報|预报)|小時預報|每日預報|天氣預報|天气预报|(?:三|3)日預報|逐日預報|逐日预报|明日預報|\bforecast\b",
    re.IGNORECASE,
)
REQUIRED_IDS = ("prompt_clock", "prompt_history", "prompt_forecast", "prompt_hourly")

# Bare subjects get art direction, while catalog gates keep optional readings honest.
SCENES = (
    (r"客廳|客厅|起居室|living room", "科技風 深色藍紫漸層玻璃擬態 大時鐘", None),
    (r"廚房|厨房|kitchen", "北歐 淺色米白木質紙本", "用水量趨勢圖"),
    (r"能源|用電|用电|energy", "能源監控 綠色漸層", "用電長條圖"),
    (r"臥室|卧室|bedroom", "臥室睡眠 深藍夜色漸層 大時鐘", None),
    (r"浴室|bathroom", "水藍色漸層", "用水量趨勢圖"),
    (r"玄關|玄关|安防|entry|security", "玄關安防 深灰紅色警示", None),
    (r"兒童房|儿童房|kids room|playroom", "兒童房 粉彩貼紙拼貼", None),
    (r"辦公室|办公室|office", "辦公室專注 簡潔白灰 大時鐘", None),
    (r"花園|花园|garden", "花園灌溉 綠色自然風漸層", None),
    (r"全屋|全家|whole home", "全屋總覽 深色漸層玻璃擬態", None),
)

LABEL_TERMS = {
    "living room": "客廳",
    "bedside": "床頭",
    "bedroom": "臥室",
    "front door unlocked": "前門鎖",
    "front door": "前門",
    "side window": "側窗",
    "air conditioner": "冷氣",
    "water heater": "熱水器",
    "solar power": "太陽能發電",
    "grid import": "電網取電",
    "today energy": "今日用電",
    "electricity price": "電價",
    "color temperature": "色溫",
    "night light": "夜燈",
    "water leak": "漏水",
    "soil moisture": "土壤濕度",
    "tank level": "水箱液位",
    "all lights": "全屋燈光",
    "story player": "故事播放器",
    "living media": "客廳播放器",
    "play media": "播放",
    "pause media": "暫停",
    "open cover": "開窗簾",
    "close cover": "關窗簾",
    "oven running": "烤箱運作",
    "media position": "播放進度",
    "media duration": "總長",
    "media artist": "演出者",
    "media title": "曲目",
    "air quality": "空氣品質",
    "sleep mode": "睡眠模式",
    "focus mode": "專注模式",
    "guest mode": "訪客模式",
    "rainfall": "降雨量",
    "coffee machine": "咖啡機",
    "kitchen": "廚房",
    "fridge": "冰箱",
    "office": "辦公室",
    "living": "客廳",
    "kids": "兒童房",
    "bathroom": "浴室",
    "weather": "天氣",
    "exhaust": "排風扇",
    "humidity": "濕度",
    "temperature": "溫度",
    "current": "目前",
    "target": "目標",
    "level": "程度",
    "alarm": "鬧鐘",
    "security alarm": "警報",
    "curtain": "窗簾",
    "cover position": "位置",
    "irrigation": "灌溉",
    "window": "窗戶",
    "battery": "電池電量",
    "water": "用水量",
    "buy": "採買",
    "bread": "麵包",
    "eggs": "雞蛋",
    "milk": "牛奶",
    "speed": "速度",
    "light": "燈光",
    "brightness": "亮度",
    "media_position": "播放進度",
    "volume": "音量",
    "hvac mode": "運轉模式",
    "entry": "玄關",
    "camera": "攝影機",
    "calendar": "行事曆",
    "daily": "逐日",
    "sensor": "感測器",
    "greeting": "問候",
    "time": "時間",
    "overview": "總覽",
    "controls": "控制",
    "lighting": "照明",
    "readings": "讀值",
    "compact": "緊湊",
    "prompt": "測試",
    "fixture": "模擬",
    "switch": "開關",
    "meter": "儀表",
}
WORDS = re.compile(
    r"\b(?:"
    + "|".join(re.escape(key) for key in sorted(LABEL_TERMS, key=len, reverse=True))
    + r")\b",
    re.IGNORECASE,
)
BOOLEAN_FORMATS = {"door", "window", "lock", "moisture", "running"}
ENUM_FORMATS = {
    "condition": "condition",
    "hvac_mode": "hvac",
    "camera_state": "camera",
}


def local_label(label):
    translated = WORDS.sub(lambda m: LABEL_TERMS[m[0].lower()], label)
    return re.sub(r"(?<=[\u3400-\u9fff]) +(?=[\u3400-\u9fff])", "", translated)


def prepare_localization(doc, catalog):
    for view in doc["views"]:
        view["title"] = local_label(view["title"])
        for node in iter_nodes(view["root"]):
            for field in ("label", "text"):
                if field in node:
                    node[field] = local_label(node[field])
            if node["type"] not in ("value", "select", "details"):
                continue
            binding = doc["bindings"].get(node.get("bindingId"), {})
            if binding.get("source") != "entity":
                continue
            field, entity = binding["field"], binding["entityId"]
            domain = entity.split(".", 1)[0]
            classification = catalog[entity].get("deviceClass")
            semantic = ENUM_FORMATS.get(field)
            if field == "state" and domain in ("media_player", "cover"):
                semantic = "media" if domain == "media_player" else "cover"
            if field == "active" and classification in BOOLEAN_FORMATS:
                semantic = classification
            if semantic:
                node["stateFormat"] = semantic


def chart_sensor(brief, catalog, *, match_family=False):
    numeric = {
        entity: item
        for entity, item in catalog.items()
        if entity.startswith("sensor.") and "value" in item["fields"]
    }
    explicit = re.search(r"\bchart=(sensor\.[a-z0-9_]+)", brief, re.IGNORECASE)
    if explicit:
        entity = explicit[1].casefold()
        return entity if entity in numeric else None
    family = (
        "water"
        if re.search(r"用水|水量|water usage|water consumption", brief, re.IGNORECASE)
        else "energy"
        if re.search(
            r"用電|用电|耗電|耗电|energy usage|electricity consumption",
            brief,
            re.IGNORECASE,
        )
        else None
    )
    if family:
        units = ("L", "m³") if family == "water" else ("Wh", "kWh")
        matches = [
            key
            for key, cap in numeric.items()
            if cap.get("deviceClass") == family or cap.get("unit") in units
        ]
        if len(matches) == 1:
            return matches[0]
        if match_family:
            return None
    return next(iter(numeric)) if len(numeric) == 1 else None


def design_brief(brief, catalog):
    subject = brief.strip().rstrip("。.!！")
    for alias, direction, optional_chart in SCENES:
        if re.fullmatch(alias, subject, re.IGNORECASE):
            if optional_chart and chart_sensor(
                optional_chart, catalog, match_family=True
            ):
                direction += " " + optional_chart
            return f"{brief} — {direction}"
    return brief


def feature_cards(doc, brief, catalog, warnings, localized, *, content_fit=False):
    root = doc["views"][0]["root"]
    if "children" not in root:
        return
    children = root["children"]

    def label(chinese, english):
        return chinese if localized else english

    if CLOCK.search(brief):
        existing = next(
            (
                node
                for node in children
                if node["type"] == "clock" and node["display"] == "time"
            ),
            None,
        )
        if existing:
            children.remove(existing)
        children.insert(
            0,
            {
                "id": "prompt_clock",
                "type": "clock",
                "display": "time",
                "label": label("現在時間", "Local time"),
                **({"largeClock": True} if LARGE_CLOCK.search(brief) else {}),
            },
        )
    if CHART.search(brief):
        entity = chart_sensor(brief, catalog)
        if entity:
            today = bool(re.search(r"今日|今天|\btoday\b", brief, re.IGNORECASE))
            doc["bindings"]["prompt_chart_series"] = {
                "source": "history",
                "entityId": entity,
                "field": "value",
                "mode": "statistics",
                "window": "localDay" if today else "rolling",
                "hours": 24,
                "bucketMinutes": 60,
                "aggregation": "mean",
            }
            bars = bool(BAR.search(brief))
            axes = {} if content_fit else {"axisLabels": True}
            if re.search(
                r"(?:不要|不顯示|隱藏|去除|去(?=軸線)).{0,6}(?:軸線|座標軸|Y 軸|刻度)|\b(?:no|hide) (?:the )?(?:y-axis|axes)",
                brief,
                re.IGNORECASE,
            ):
                axes["axisLabels"] = False
            elif re.search(
                r"軸線|座標軸|Y 軸|刻度|\baxes\b|y-axis", brief, re.IGNORECASE
            ):
                axes["axisLabels"] = True
            suffix = label("長條圖", " bar chart") if bars else label("趨勢", " trend")
            title = catalog[entity]["label"].removeprefix("Prompt ")
            if localized:
                title = local_label(title)
            children.append(
                {
                    "id": "prompt_history",
                    "type": "chart",
                    "bindingId": "prompt_chart_series",
                    "shape": "bars" if bars else "line",
                    "label": title + suffix,
                    **axes,
                }
            )
        else:
            warnings.append(
                label(
                    "請核准並指定一個圖表用的數值感測器。",
                    "Choose an approved numeric sensor for the chart.",
                )
            )
    if FORECAST.search(brief) or WEATHER_CARD.search(brief):
        entity = select_weather(brief, catalog)
        if not entity:
            warnings.append(
                label(
                    "請核准或點名一個天氣實體。", "Approve or name one weather entity."
                )
            )
            return
        periods = catalog[entity].get("forecastPeriods", ())
        hourly = bool(
            re.search(
                r"逐時|逐时|分時|分时|每小時|每小时|小時預報|hourly",
                brief,
                re.IGNORECASE,
            )
        )
        daily = bool(re.search(r"每日|逐日|三日|3日|明日|daily", brief, re.IGNORECASE))
        if hourly and "hourly" not in periods or daily and "daily" not in periods:
            warnings.append(
                label(
                    "此實體未提供指定的預報週期。",
                    "Requested forecast interval unavailable.",
                )
            )
        if not periods and not (hourly or daily) and FORECAST.search(brief):
            warnings.append(label("此實體只提供目前天氣。", "Current conditions only."))
        if "daily" in periods and (daily or not hourly or "hourly" not in periods):
            doc["bindings"]["prompt_forecast_series"] = {
                "source": "forecast",
                "entityId": entity,
                "field": "condition",
                "period": "daily",
            }
            children.append(
                {
                    "id": "prompt_forecast",
                    "type": "seriesDay",
                    "label": label("每日天氣預報", "Daily forecast"),
                    "bindingId": "prompt_forecast_series",
                    "item": {
                        "anchor": "today",
                        "offset": 0,
                        "count": 3,
                        "field": "value",
                        "display": "weather",
                    },
                }
            )
        if "hourly" in periods and (hourly or "daily" not in periods):
            doc["bindings"]["prompt_hourly_series"] = {
                "source": "forecast",
                "entityId": entity,
                "field": "condition",
                "period": "hourly",
            }
            children.append(
                {
                    "id": "prompt_hourly",
                    "type": "chart",
                    "shape": "line",
                    "label": label("分時天氣預報", "Hourly forecast"),
                    "bindingId": "prompt_hourly_series",
                }
            )


def prepare_prompt_presentation(doc, brief, catalog, warnings, *, content_fit=False):
    if any(doc["theme"].get(flag) for flag in PRESET_FLAGS):
        return
    locale = chinese_locale(brief)
    brief = design_brief(brief, catalog)
    if not (
        locale
        or layout_hint(brief)
        or intent(brief)["requested"]
        or any(cue.search(brief) for cue in (CLOCK, CHART, FORECAST, WEATHER_CARD))
    ):
        return
    apply_theme(doc, brief)
    doc["theme"]["presentation"]["finish"] = "layered"
    if locale:
        doc["theme"]["locale"] = locale
    feature_cards(doc, brief, catalog, warnings, bool(locale), content_fit=content_fit)
    add_bundled_icons(doc, catalog)
    if locale:
        prepare_localization(doc, catalog)
    weather_card(doc, brief, warnings, catalog)
    for view in doc["views"]:
        if "children" in view["root"]:
            place_required(view["root"])
        apply_composition(
            view,
            doc["theme"],
            doc["bindings"],
            brief=brief if "weather" not in view else "",
            catalog=catalog,
        )


def required_slots(slots):
    return [key for key in REQUIRED_IDS if key in slots]


def place_required(root):
    children = root.get("children", [])
    clock = next((child for child in children if child.get("largeClock")), None)
    if clock:
        children.remove(clock)
        children.insert(0, clock)
    for child in children:
        if child["id"] in REQUIRED_IDS:
            widths = {
                name: root.get("responsive", {})
                .get(name, {})
                .get("columns", root.get("columns", 1))
                for name in ("phone", "tablet", "desktop")
            }
            child["responsive"] = {
                name: {"placement": {"columns": max(1, width)}}
                for name, width in widths.items()
            }
