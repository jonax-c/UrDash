"""Scoped forecast presentation. Never rewrite item, binding or live measurements."""

import re

from .contract import Problem
from .tuning import FORECAST_DENSITIES, FORECAST_FIELDS, FORECAST_LENGTHS, valid

INSTRUCTIONS = (
    " This region is ONE forecast, not the current weather or the other forecast. "
    "forecastDays is a number of daily entries, forecastSlots a number of subdaily samples. "
    "五天 means 5 days. Never change a heading to simulate a count change. "
    "forecastFields is the entire remaining list of visible measurements; add or remove relative to current. "
    "The date/time is always present. condition=天氣, temperature=高溫 (hourly:氣溫), low=低溫, "
    "rain=降水量 or 降雨量 in mm, probability=降雨機率 in %, wind=風速. "
    "Only weather, high/low and rain means [condition,temperature,low,rain], not probability or wind. "
    "精簡 means forecastDensity compact; 詳細 means detailed. Density alone does not change fields. "
    "Set limitation only if part cannot be fulfilled: length, period, measurement, protected, scope. "
    "Never approximate unsupported requests. Leave unchanged fields null."
)
ISSUES = ("length", "period", "measurement", "protected", "scope")


def maximum(target):
    return (
        FORECAST_LENGTHS["forecastDays"] - target["item"]["offset"]
        if target["type"] == "seriesDay"
        else FORECAST_LENGTHS["forecastSlots"]
    )


def forecast_error(target, reason, detail=""):
    daily = target["type"] == "seriesDay"
    unit = "每日預報" if daily else "分時預報"
    limit = maximum(target)
    available = (
        "天氣、高溫、低溫、降水量、降雨機率、風速"
        if daily
        else "天氣、氣溫、降水量、降雨機率、風速"
    )
    example = (
        "改為 5 天，只顯示天氣、高低溫和降雨量"
        if daily
        else "顯示 6 筆，只留天氣、氣溫和降雨機率"
    )
    reasons = {
        "length": f"{unit}只支援 1 至 {limit} {'天' if daily else '筆'}。",
        "period": f"選取的是{unit}，不能在這裡變更另一個預報的期間。請先切換選取區。",
        "measurement": f"{unit}不支援該欄位。可選{available}。",
        "protected": "這項預報設定已受保護或有未存修改。請先存草稿，再到「預報內容」解除對應保護。",
        "scope": "不能從這裡修改資料來源、即時數值或其他區塊。請改選目標區塊或修訂整份草稿。",
        "same": f"要求的{unit}設定與目前相同。",
        "unknown": f"未辨識出可調整的預報設定。可選{available}，或指定精簡、詳細。",
    }
    return Problem(
        "forecast_instruction", detail + reasons[reason] + f"例如「{example}」。"
    )


def forecast_options(target, allowed, details):
    daily = target["type"] == "seriesDay"
    length = "forecastDays" if daily else "forecastSlots"
    fields = [f for f in FORECAST_FIELDS if daily or f != "low"]
    defaults = {
        length: target["item"]["count"] if daily else 6,
        "forecastDensity": "detailed",
        "forecastFields": [
            f
            for f in fields
            if f != "probability"
            and (details or f not in ("wind", "rain") or (not daily and f == "rain"))
        ],
    }
    schemas = {
        length: {
            "type": "integer",
            "enum": list(range(1, maximum(target) + 1)),
        },
        "forecastFields": {
            "type": "array",
            "items": {"type": "string", "enum": fields},
        },
        "forecastDensity": {"type": "string", "enum": list(FORECAST_DENSITIES)},
        "limitation": {"type": "string", "enum": list(ISSUES)},
    }
    return {
        k: v for k, v in schemas.items() if k in allowed or k == "limitation"
    }, defaults


# Resolve unambiguous Traditional Chinese constraints independently of model
# omissions. Never broaden the writable set or silently discard invalid output.
def explicit_requirements(text, target):
    daily = target["type"] == "seriesDay"
    changes = {}
    unsupported = re.search(
        r"紫外線|UV指數|濕度|氣壓|露點|能見度|空氣品質|體感溫度|風向|日出|日落", text
    )
    if (
        unsupported
        and re.search("增加|新增|加上|顯示|只要|只留|保留|加入", text)
        and not re.search("移除|不要|刪除|隱藏|不顯示", text)
    ):
        raise forecast_error(target, "measurement", f"無法加入「{unsupported[0]}」。")
    match = re.search(
        r"(?<![\d.])(\d+|[一二兩三四五六七八九]?十[一二三四五六七八九]?|[一二兩三四五六七八九])\s*(天|日(?!期)|筆|小時)",
        text,
    )
    if match and not re.search(r"不要|不改|維持|改成.+改成|改為.+改為|至|到|從", text):
        raw, unit = match.groups()
        digits = "零一二三四五六七八九"
        if raw.isdecimal():
            count = int(raw)
        else:
            tens, ten, ones = raw.replace("兩", "二").partition("十")
            count = (
                (digits.index(tens or "一") * 10 + digits.index(ones or "零"))
                if ten
                else digits.index(tens)
            )
        if (daily and unit == "小時") or (not daily and unit in ("天", "日")):
            raise forecast_error(target, "period")
        key = "forecastDays" if daily else "forecastSlots"
        if not valid(key, count, node=target):
            raise forecast_error(target, "length")
        changes[key] = count
    if not re.search(r"不要|不改|維持", text):
        if "精簡" in text and "詳細" not in text:
            changes["forecastDensity"] = "compact"
        if "詳細" in text and "精簡" not in text:
            changes["forecastDensity"] = "detailed"
    only = re.search(r"只(?:需(?:要)?|保留|留|顯示|要)(?:顯示)?(.+)", text)
    if only:
        fields = only.group(1).replace("高低溫", "高溫低溫")
        # Apply a literal list only when every term is recognized.
        requested = set()
        for name, pattern in (
            ("probability", r"降(?:雨|水)(?:機率|概率)"),
            ("condition", r"(?:預報)?天氣(?:狀態)?"),
            ("temperature", r"最高溫(?:度)?|高溫|氣溫"),
            ("low", r"最低溫(?:度)?|低溫"),
            ("rain", r"降[雨水]量|雨量"),
            ("wind", r"風速"),
        ):
            if re.search(pattern, fields):
                requested.add(name)
                fields = re.sub(pattern, "", fields)
        if requested and not re.sub(r"[\s、,，。與和及+／/：:]", "", fields):
            if not daily and "low" in requested:
                raise forecast_error(target, "measurement", "分時預報沒有每日低溫。")
            changes["forecastFields"] = [f for f in FORECAST_FIELDS if f in requested]
    return changes


def resolve_forecast(target, allowed, instruction, raw, defaults):
    patch = dict(raw)
    explicit = explicit_requirements(instruction, target)
    reason = patch.pop("limitation")
    if reason is not None:
        raise forecast_error(target, reason if reason in ISSUES else "unknown")
    for key in defaults:
        if patch.get(key) is not None and not valid(key, patch[key], node=target):
            raise forecast_error(
                target,
                "length"
                if key in FORECAST_LENGTHS
                else "measurement"
                if key == "forecastFields"
                else "unknown",
            )
    for key, value in explicit.items():
        if key not in allowed:
            if target.get(key, defaults[key]) != value:
                raise forecast_error(target, "protected")
        else:
            patch[key] = value
    return patch
