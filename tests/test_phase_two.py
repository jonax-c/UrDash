import unittest
from datetime import date, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from zoneinfo import ZoneInfo

from custom_components.urdash.contract import Problem, iter_nodes, validate
from custom_components.urdash.derived import add_summaries
from custom_components.urdash.generation import compose
from custom_components.urdash.icon_catalog import ICONS
from custom_components.urdash.live_generation import generate
from custom_components.urdash.phase_two_runtime import (
    calendar_result,
    next_event,
    step_target,
)


def cap(label, fields, operations=(), **metadata):
    return dict(label=label, fields=fields, operations=operations, **metadata)


class PhaseTwoTest(unittest.IsolatedAsyncioTestCase):
    def test_opt_in_generator_and_contract_preserve_exact_capabilities(self):
        catalog = {
            "light.hall": cap(
                "Hall light", ["power", "brightness"], ["set_power", "set_brightness"]
            ),
            "light.side": cap("Side light", ["power"], ["set_power"]),
            "fan.room": cap("Room fan", ["speed"], ["set_speed"]),
            "calendar.collection": cap("Collection", ["calendar_event"]),
            "binary_sensor.front": cap("Front door", ["active"], openingSensor=True),
            "binary_sensor.side": cap("Side window", ["active"], openingSensor=True),
        }
        doc, notices = compose(
            {
                "title": "House",
                "brief": (
                    "Add a signed-in viewer greeting and dimmer row, relative step buttons, "
                    'calendar_contains="GFT", matching summary of open contacts prefer=binary_sensor.side.'
                ),
            },
            catalog,
        )
        self.assertFalse(notices)
        nodes = [node for view in doc["views"] for node in iter_nodes(view["root"])]
        self.assertEqual(
            [node["type"] for node in nodes if node.get("viewerName")], ["clock"]
        )
        self.assertEqual(
            [node["label"] for node in nodes if node.get("stepButtons")],
            ["Room fan speed"],
        )
        dimmer = next(node for node in nodes if "dimmerPowerId" in node)
        self.assertEqual(
            doc["actions"][dimmer["dimmerToggleId"]]["entityId"], "light.hall"
        )
        self.assertEqual(
            doc["bindings"]["filtered_event"]["eventFilter"], {"contains": "GFT"}
        )
        inputs = doc["bindings"]["named_contact"]["inputs"]
        self.assertEqual(
            [doc["bindings"][ref]["entityId"] for ref in inputs],
            [
                "binary_sensor.side",
                "binary_sensor.front",
            ],
        )
        dimmer["dimmerPowerId"] = next(
            key
            for key, binding in doc["bindings"].items()
            if binding.get("entityId") == "light.side"
            and binding.get("field") == "power"
        )
        with self.assertRaises(Problem):
            validate(doc, catalog)

    async def test_live_plan_carries_power_toggle_and_other_prepared_slots(self):
        class Provider:
            provenance = "openai:test"

            async def propose(self, name, instructions, context, schema):
                slots = context["slots"]
                if name == "urdash_plan":
                    return {
                        "views": [
                            {
                                "id": "home",
                                "title": "Home",
                                "priority": 1,
                                "readings": [
                                    slot["id"]
                                    for slot in slots
                                    if "operation" not in slot
                                ],
                                "controls": [
                                    slot["id"] for slot in slots if "operation" in slot
                                ],
                            }
                        ],
                        "unresolved": [],
                    }
                return {
                    "theme": {"accentColor": "#335577", "density": "comfortable"},
                    "views": [
                        {
                            "id": "home",
                            "columns": {"phone": 1, "tablet": 2, "desktop": 3},
                            "gap": "medium",
                            "order": [slot["id"] for slot in slots],
                        }
                    ],
                }

        project = {
            "title": "Home",
            "brief": (
                'Signed-in viewer greeting, dimmer row, calendar_contains="GFT", and '
                "matching summary match_field=hvac_mode match_value=cool."
            ),
        }
        catalog = {
            "light.hall": cap(
                "Hall light", ["power", "brightness"], ["set_power", "set_brightness"]
            ),
            "calendar.collection": cap("Collection", ["calendar_event"]),
            "climate.room": cap("Room AC", ["hvac_mode"]),
        }
        doc, _, _, _ = await generate(Provider(), project, catalog, {})
        nodes = list(iter_nodes(doc["views"][0]["root"]))
        dimmer = next(node for node in nodes if "dimmerToggleId" in node)
        self.assertEqual(doc["bindings"][dimmer["dimmerPowerId"]]["field"], "power")
        self.assertEqual(
            doc["actions"][dimmer["dimmerToggleId"]]["operation"], "set_power"
        )
        self.assertEqual(doc["bindings"]["named_contact"]["match"], "cool")
        self.assertEqual(
            doc["bindings"]["filtered_event"]["eventFilter"], {"contains": "GFT"}
        )
        self.assertTrue(any(node.get("viewerName") for node in nodes))

    def test_calendar_ongoing_future_ties_and_spring_dst(self):
        zone = ZoneInfo("America/New_York")
        now = datetime(2026, 3, 7, 23, 30, tzinfo=zone)
        until = now + timedelta(days=4)

        def event(summary, start, end):
            return SimpleNamespace(summary=summary, start=start, end=end)

        matching = event("  GfT B  ", date(2026, 3, 8), date(2026, 3, 9))
        entries = [
            event("Paper collection", date(2026, 3, 7), date(2026, 3, 9)),
            event("GFT ended", date(2026, 3, 6), date(2026, 3, 7)),
            matching,
            event("GFT A", date(2026, 3, 8), date(2026, 3, 9)),
        ]
        self.assertEqual(
            next_event(entries, " gft ", now, until, zone),
            {
                "status": "ready",
                "title": "GFT A",
                "startsAt": "2026-03-08T00:00:00-05:00",
                "days": 1,
            },
        )
        now += timedelta(days=1)
        self.assertEqual(next_event([matching], "gft", now, until, zone)["days"], 0)
        self.assertEqual(
            next_event(entries, "Glass", now, until, zone), {"status": "empty"}
        )
        fall = datetime(2026, 10, 31, 23, 30, tzinfo=zone)
        all_day = event("Fête GFT", date(2026, 11, 2), date(2026, 11, 3))
        self.assertEqual(
            next_event([all_day], "Fe\u0302te", fall, fall + timedelta(days=3), zone)[
                "days"
            ],
            2,
        )

    def test_upcoming_event_excludes_ongoing_and_just_started(self):
        zone = ZoneInfo("Asia/Taipei")
        now = datetime(2026, 12, 23, 10, tzinfo=zone)
        ongoing = SimpleNamespace(
            summary="Standup",
            start=now - timedelta(minutes=5),
            end=now + timedelta(minutes=5),
        )
        started = SimpleNamespace(
            summary="Started", start=now, end=now + timedelta(hours=1)
        )
        future = SimpleNamespace(
            summary="Review",
            start=now + timedelta(hours=1),
            end=now + timedelta(hours=2),
        )
        horizon = now + timedelta(days=7)
        self.assertEqual(
            next_event([ongoing, started], "", now, horizon, zone, upcoming=True),
            {"status": "empty"},
        )
        result = next_event(
            [ongoing, started, future], "", now, horizon, zone, upcoming=True
        )
        self.assertEqual(
            (result["title"], result["allDay"], result["days"]), ("Review", False, 0)
        )

    async def test_upcoming_calendar_requires_opt_in_and_current_access(self):
        entity = "calendar.private"
        user = SimpleNamespace(id="owner", is_active=True)
        node = {"type": "details", "bindingId": "event", "nextEvent": True}
        document = {
            "bindings": {
                "event": {
                    "source": "entity",
                    "entityId": entity,
                    "field": "calendar_event",
                }
            },
            "views": [{"root": node}],
        }
        project = {
            "owner": "owner",
            "published": "rev",
            "viewers": [],
            "scope": [entity],
            "revisions": {"rev": {"document": document}},
        }
        request = {
            "projectId": "p",
            "revisionId": "rev",
            "preview": False,
            "bindingId": "event",
        }
        with (
            patch(
                "custom_components.urdash.phase_two_runtime.permitted",
                return_value=True,
            ) as permitted,
            patch(
                "custom_components.urdash.phase_two_runtime.read_countdown",
                new_callable=AsyncMock,
            ) as read,
        ):
            read.return_value = {"status": "empty"}
            self.assertEqual(
                await calendar_result(None, {"p": project}, user, request),
                {"status": "empty"},
            )
            self.assertEqual(permitted.call_count, 2)
            read.assert_awaited_once_with(None, entity, {"contains": ""}, upcoming=True)
            node.pop("nextEvent")
            with self.assertRaises(Problem):
                await calendar_result(None, {"p": project}, user, request)

    async def test_calendar_rechecks_read_access_after_await(self):
        entity = "calendar.private"
        user = SimpleNamespace(id="owner", is_active=True)
        project = {
            "owner": "owner",
            "draft": "rev",
            "published": "rev",
            "viewers": [],
            "scope": [entity],
            "revisions": {
                "rev": {
                    "document": {
                        "bindings": {
                            "event": {
                                "entityId": entity,
                                "eventFilter": {"contains": "Work"},
                            },
                        }
                    }
                }
            },
        }
        request = {
            "projectId": "p",
            "revisionId": "rev",
            "preview": False,
            "bindingId": "event",
        }
        with (
            patch(
                "custom_components.urdash.phase_two_runtime.permitted",
                side_effect=[True, False],
            ),
            patch(
                "custom_components.urdash.phase_two_runtime.read_countdown",
                new_callable=AsyncMock,
            ) as read,
            self.assertRaises(Problem) as denied,
        ):
            read.return_value = {"status": "ready", "title": "Private meeting"}
            await calendar_result(None, {"p": project}, user, request)
        self.assertEqual(denied.exception.code, "not_found")
        self.assertNotIn("Private meeting", str(denied.exception))

    def test_relative_decimal_range_discrete_fan_and_enum_boundaries(self):
        self.assertEqual(
            step_target(12.1, "up", {"min": 10, "max": 20, "step": 0.5}), 12.5
        )
        self.assertEqual(step_target(15, "down", {"min": 10, "max": 20, "step": 2}), 14)
        self.assertEqual(
            round(step_target(33, "up", {"min": 0, "max": 100, "step": 100 / 3}, True)),
            67,
        )
        self.assertEqual(
            step_target(90, "up", {"min": 0, "max": 100, "step": 30}, True), 100
        )
        self.assertIsNone(
            step_target(100, "up", {"min": 0, "max": 100, "step": 30}, True)
        )
        presets = {"options": ["off", "cool", "dry", "fan_only"]}
        self.assertEqual(step_target("cool", "up", presets), "dry")
        self.assertIsNone(step_target("off", "down", presets))
        self.assertIsNone(step_target("unknown", "up", presets))

    def test_named_summary_omits_denied_unknown_and_unselected_metadata(self):
        bindings = {
            "a": {"source": "entity", "entityId": "binary_sensor.a", "field": "active"},
            "b": {"source": "entity", "entityId": "binary_sensor.b", "field": "active"},
            "c": {"source": "entity", "entityId": "binary_sensor.c", "field": "active"},
            "matched": {
                "source": "derived",
                "operation": "selectMatching",
                "inputs": ["a", "b", "c"],
                "match": True,
                "unit": "",
            },
        }
        capabilities = {
            "binary_sensor.b": {"label": "Back window", "area": "Kitchen"},
            "binary_sensor.c": {"label": "Side window", "area": "Hall"},
        }
        ready = {"status": "ready", "value": True, "unit": ""}
        readings = {"a": ready, "b": ready, "c": ready}
        add_summaries(bindings, readings, capabilities)
        self.assertEqual(
            readings["matched"],
            {
                "status": "ready",
                "value": "Back window",
                "area": "Kitchen",
                "unit": "",
                "matches": 2,
            },
        )
        readings = {"c": ready}
        add_summaries(
            bindings, readings, {"binary_sensor.c": capabilities["binary_sensor.c"]}
        )
        self.assertEqual(readings["matched"]["value"], "Side window")
        self.assertEqual(readings["matched"]["matches"], 1)
        readings = {"c": {**ready, "value": False}}
        add_summaries(bindings, readings, capabilities)
        self.assertEqual(readings["matched"]["matches"], 0)
        readings = {}
        add_summaries(bindings, readings, capabilities)
        self.assertEqual(readings["matched"], {"status": "unavailable"})

    def test_spec_lists_all_registered_icons_once_in_ten_categories(self):
        root = Path(__file__).resolve().parents[1]
        spec = (
            (root / "docs/urdash-v3-spec.md")
            .read_text()
            .split("#### Bundled icon registry", 1)[1]
        )
        rows = [
            row
            for row in spec.split("### Generated vector icons", 1)[0].splitlines()
            if row.startswith("| ") and " " + chr(96) in row
        ]
        names = [part for row in rows for part in row.split(chr(96))[1::2]]
        self.assertEqual(len(rows), 10)
        self.assertEqual(len(names), 246)
        self.assertEqual(set(names), {*ICONS, "media_playing", "media_paused"})
