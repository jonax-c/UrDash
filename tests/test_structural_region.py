"""Structural prompts exercise the real proposal and draft path without an LLM."""

import unittest
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import AsyncMock

from custom_components.urdash.contract import Problem, validate
from custom_components.urdash.manual import apply_changes, fields
from custom_components.urdash.region import propose_region

PROMPTS = [
    "只顯示最近 24 小時，改成折線，隱藏軸線",
    "只顯示開啟中的，依房間排序，最多五列",
    "把燈光和窗簾交換位置，亮度滑桿收起來",
    "只留播放鍵和進度條，音量移到右邊",
    "只顯示太陽能和電池，數值改成 kW",
    "只顯示下一個事件，改成顯示剩餘天數",
    "標題移到左下，插畫縮小一半",
    "把能源區移到天氣下面，間距加大",
]
KINDS = ["chart", "list", "controls", "media", "power", "calendar", "mast", "page"]
KEYS = [
    "node.main.chart.label",
    "node.main.group.cardGap",
    "node.main.group.cardGap",
    "node.main.group.cardGap",
    "node.main.group.cardGap",
    "node.main.event.labelMode",
    "view.main.titleAnchor",
    "node.main.group.cardGap",
]


def example(kind):
    caps = {}
    bindings = {}
    actions = {}

    def item(i, label, entity, field="value", op=None, unit="", typ="value", **extra):
        caps[entity] = {
            "fields": [field],
            "operations": [op] if op else [],
            "label": label,
            "unit": unit,
        }
        bindings[i] = {"entityId": entity, "field": field, "source": "entity"}
        if op:
            actions[i] = {
                "entityId": entity,
                "operation": op,
                "input": "boolean" if typ == "switch" else "number",
            }
            extra["actionId"] = i
        return dict(id=i, type=typ, bindingId=i, label=label, **extra)

    def power():
        return item("solar", "太陽能", "sensor.ref_solar", unit="W")

    def temp():
        return item("outside", "氣溫", "sensor.kitchen_temperature", unit="°C")

    def lamp(i="lamp", entity="light.relay_lamp", label="燈光"):
        return item(i, label, entity, "power", "set_power", typ="switch")

    if kind == "chart":
        rows = [
            item(
                "chart",
                "太陽能趨勢",
                "sensor.ref_solar",
                unit="W",
                typ="chart",
                shape="bars",
                axisLabels=True,
            )
        ]
        bindings["chart"].update(
            source="history",
            window="rolling",
            hours=48,
            bucketMinutes=60,
            aggregation="mean",
        )
    elif kind == "list":
        rows = [
            lamp("light" + str(i), "light.ref_lamp_" + str(i), l)
            for i, l in enumerate(
                ["餐桌", "客廳", "樓梯", "玄關", "走廊", "閱讀", "書房"]
            )
        ]
    elif kind == "controls":
        rows = [
            lamp(),
            item(
                "curtain",
                "窗簾",
                "cover.fixture_shade",
                "cover_position",
                "set_cover_position",
                typ="slider",
            ),
            item(
                "level",
                "亮度",
                "light.kitchen_lamp",
                "brightness",
                "set_brightness",
                typ="slider",
            ),
        ]
    elif kind == "power":
        rows = [
            power(),
            item("battery", "電池", "sensor.ref_battery", unit="W"),
            item("grid", "電網", "sensor.net_grid_power", unit="W"),
        ]
    elif kind == "calendar":
        rows = [
            item(
                "event",
                "下一個行程",
                "calendar.urdash_collection",
                "calendar_event",
                typ="details",
                nextEvent=True,
            )
        ]
    else:
        rows = [
            {
                "type": "stack",
                "id": key,
                "direction": "vertical",
                "children": [
                    {
                        "id": key + "_heading",
                        "type": "text",
                        "text": title,
                        "headingLevel": 3,
                    },
                    reading,
                ],
            }
            for key, title, reading in (
                ("energy", "能源區", power()),
                ("weather", "天氣", temp()),
            )
        ]
    group = {
        "type": "stack",
        "direction": "vertical",
        "gap": "medium",
        "id": "group",
        "children": rows,
    }
    root = {
        "type": "stack",
        "direction": "vertical",
        "gap": "medium",
        "id": "root",
        "children": [
            {
                "type": "text",
                "id": "untouched",
                "text": "我的家 · 即時資訊",
                "headingLevel": 2,
            },
            group,
        ],
    }
    doc = {
        "schemaVersion": 1,
        "title": "生活總覽",
        "defaultViewId": "main",
        "theme": {
            "accentColor": "#195e64",
            "density": "comfortable",
            "locale": "zh-Hant",
        },
        "views": [{"id": "main", "title": "總覽", "root": root}],
        "bindings": bindings,
        "actions": actions,
    }
    return doc, caps


class StructuralTest(unittest.IsolatedAsyncioTestCase):
    async def ask(
        self,
        kind,
        *,
        text=None,
        locked=(),
        pending=None,
        mutate=None,
        key=None,
        response=None,
    ):
        doc, caps = example(kind)
        if mutate:
            mutate(doc, caps)
        validate(doc, caps)
        index = KINDS.index(kind)
        project = {"scope": list(caps), "images": {}}
        base = {"document": doc, "protected": ["node.main.untouched.text", *locked]}
        before = deepcopy(base)
        provider = SimpleNamespace(
            propose=AsyncMock(side_effect=AssertionError("unexpected provider call"))
        )
        if response is not None:

            def reply(name, instructions, context, schema):
                self.assertEqual(name, "urdash_region")
                self.assertNotIn("sensor.", str(context))
                self.assertNotIn("bindingId", str(context))
                return {**dict.fromkeys(schema["properties"]), **response}

            provider.propose.side_effect = reply
        result = await propose_region(
            provider,
            project,
            base,
            {
                "instruction": text or PROMPTS[index],
                "field": key or KEYS[index],
                "pending": pending or [],
            },
            lambda _: caps,
            lambda: project,
        )
        self.assertEqual(base, before)
        changes = result["changes"]
        saved, locks = apply_changes(base, changes, caps)
        self.assertEqual(saved["bindings"], doc["bindings"])
        self.assertEqual(saved["actions"], doc["actions"])
        self.assertEqual(
            set(locks), {*base["protected"], *(c["field"] for c in changes)}
        )
        return {c["field"].split(".")[-1]: c["value"] for c in changes}

    async def test_complete_commands(self):
        for kind, expected in {
            "chart": {"plotHours": 24, "plotStyle": "line", "plotAxes": "hidden"},
            "list": {"onlyActive": "on", "roomSort": "area", "rowLimit": 5},
            "controls": {
                "cardOrder": [["curtain", "lamp", "level"]],
                "foldBrightness": "collapsed",
            },
            "power": {"visibleReadings": ["solar", "battery"], "displayPower": "kW"},
            "calendar": {"eventDisplay": "days"},
            "page": {"cardOrder": [["weather", "energy"]], "cardGap": 20},
        }.items():
            with self.subTest(kind=kind):
                self.assertEqual(await self.ask(kind), expected)

    async def test_atomic_refusals(self):
        for kind, opts in [
            ("chart", {"text": "改成折線，隱藏軸線，換綁定"}),
            ("chart", {"text": "顯示最近72小時，改成折線"}),
            ("chart", {"locked": ["node.main.chart.plotStyle"]}),
            ("list", {"text": "只顯示開啟中的，依房間排序，最多0列"}),
            ("list", {"text": PROMPTS[3]}),
            ("page", {"text": PROMPTS[6], "key": "view.main.title"}),
            ("page", {"text": "把其他區移到天氣下面，間距加大"}),
            (
                "power",
                {"mutate": lambda _, c: c["sensor.ref_battery"].update(unit="%")},
            ),
            ("power", {"text": "只顯示太陽能和室溫，數值改成kW"}),
            (
                "controls",
                {
                    "pending": [
                        {
                            "field": "node.main.group.cardOrder",
                            "value": [["curtain", "level", "lamp"]],
                            "protect": False,
                        }
                    ]
                },
            ),
        ]:
            with self.subTest(kind=kind, opts=opts), self.assertRaises(Problem):
                await self.ask(kind, **opts)

    async def test_nested_restricted_action_blocks_section_move_and_gap(self):
        def add_restricted(doc, caps):
            source, devices = example("controls")
            caps.update(devices)
            caps["light.relay_lamp"]["controls"] = {"set_power": {"risk": "confirm"}}
            for attr in ("bindings", "actions"):
                doc[attr]["lamp"] = source[attr]["lamp"]
            group = doc["views"][0]["root"]["children"][1]
            group["children"][0]["children"].append(
                source["views"][0]["root"]["children"][1]["children"][0]
            )

        with self.assertRaisesRegex(Problem, "受限控制"):
            await self.ask("page", mutate=add_restricted)

    def test_risk_and_revoked_excluded(self):
        doc, caps = example("controls")
        caps["light.relay_lamp"]["controls"] = {"set_power": {"risk": "confirm"}}
        for _ in range(2):
            self.assertNotIn("node.main.group.foldBrightness", fields(doc, caps))
            caps.pop("light.relay_lamp", None)

    async def test_structured_proposals_resolve_member_words_inside_selection(self):
        result = await self.ask(
            "power",
            text="可否留下電池及太陽能兩個功率，用千瓦？",
            response={"keepLabels": ["電池", "太陽能"], "displayPower": "kW"},
        )
        self.assertEqual(
            result, {"visibleReadings": ["battery", "solar"], "displayPower": "kW"}
        )
        pair = {"operation": "below", "first": "能源區", "second": "天氣"}
        result = await self.ask(
            "page", text="排成天氣在前、能源區在後", response={"movePair": pair}
        )
        self.assertEqual(result, {"cardOrder": [["weather", "energy"]]})
        for patch in [
            {"keepLabels": ["電網"]},
            {"keepLabels": ["太陽能"], "bindingId": "bad"},
            {"unsupported": "outside", "displayPower": "kW"},
            {"keepLabels": ["不存在"]},
        ]:
            with self.subTest(patch=patch), self.assertRaises(Problem):
                await self.ask("power", text="留下太陽能及不存在的讀值", response=patch)

    async def test_generated_structure_never_updates_locked_or_sibling_fields(self):
        for patch in [
            {"cardGap": 20, "rowLimit": 1},
            {"cardOrder": [["lamp"]]},
            {"movePair": {"operation": "swap", "first": "外部", "second": "亮度"}},
        ]:
            with self.subTest(patch=patch), self.assertRaises(Problem):
                await self.ask(
                    "controls",
                    text="我想交換外部和亮度",
                    response=patch,
                    locked=["node.main.group.cardGap"],
                )
        with self.assertRaisesRegex(Problem, "複合播放器"):
            await self.ask("controls", text=PROMPTS[3])
        with self.assertRaisesRegex(Problem, "百分比"):
            await self.ask(
                "power",
                mutate=lambda _, caps: caps["sensor.ref_battery"].update(unit="%"),
            )
        with self.assertRaisesRegex(Problem, "標題與插畫"):
            await self.ask("page", key="view.main.title", text=PROMPTS[6])
