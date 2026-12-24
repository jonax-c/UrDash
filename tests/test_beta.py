import json
import unittest
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from zoneinfo import ZoneInfo

from test_live_generation import ProviderStub

from custom_components.urdash.contract import Problem, validate
from custom_components.urdash.devices import (
    control_definitions,
    fields_for,
    service_call,
)
from custom_components.urdash.history import buckets, intervals

FIXTURE = Path(__file__).with_name("two_views.json")


def device(domain, **attributes):
    return SimpleNamespace(domain=domain, state="on", attributes=attributes)


class CapabilityTest(unittest.TestCase):
    def test_seek_requires_duration_permission_and_real_seconds(self):
        from homeassistant.components.media_player.const import (
            MediaPlayerEntityFeature as Media,
        )

        from custom_components.urdash.devices import playback

        state = device(
            "media_player",
            supported_features=Media.SEEK,
            media_content_id="local-track",
        )
        state.state = "playing"
        self.assertIn("media_position", fields_for(state, {}))
        self.assertNotIn("seek_media", control_definitions(state))
        state.attributes.update(
            media_duration=101.7,
            media_position=4,
            media_position_updated_at="2026-12-24T08:00:00+08:00",
        )
        limits = control_definitions(state)["seek_media"]
        self.assertEqual(limits, {"min": 0, "max": 101, "step": 1})
        info = playback(state)
        self.assertEqual(
            info["observed"], datetime(2026, 12, 24, tzinfo=UTC).timestamp() * 1000
        )
        self.assertEqual(info["rate"], 1)
        self.assertNotIn("local-track", repr(info))
        state.attributes.update(
            media_content_id="next", media_position_updated_at="invalid"
        )
        state.state = "paused"
        self.assertNotEqual(info["track"], playback(state)["track"])
        self.assertIsNone(playback(state)["observed"])
        self.assertEqual(playback(state)["rate"], 0)
        action = {"entityId": "media_player.demo", "operation": "seek_media"}
        for value in (False, -1, 102, 0.5, float("nan")):
            with self.assertRaises(Problem):
                service_call(action, value, limits)
        for value in (0, 101):
            self.assertEqual(
                service_call(action, value, limits),
                (
                    "media_seek",
                    {"entity_id": "media_player.demo", "seek_position": value},
                ),
            )
        state.attributes["supported_features"] = Media.PLAY
        self.assertNotIn("seek_media", control_definitions(state))

    def test_current_limits_and_runtime_service_mapping(self):
        climate = device(
            "climate",
            supported_features=1,
            min_temp=16,
            max_temp=30,
            target_temp_step=0.5,
            hvac_modes=["heat", "off"],
        )
        controls = control_definitions(climate)
        entity = "climate.hall"
        temp = {"entityId": entity, "operation": "set_temperature"}
        self.assertEqual(
            service_call(temp, 22.5, controls["set_temperature"]),
            ("set_temperature", {"entity_id": entity, "temperature": 22.5}),
        )
        for invalid in (22.25, 50, True, float("inf")):
            with self.assertRaises(Problem):
                service_call(temp, invalid, controls["set_temperature"])
        mode = {"entityId": entity, "operation": "set_hvac_mode"}
        self.assertEqual(
            service_call(mode, "off", controls["set_hvac_mode"])[0], "set_hvac_mode"
        )
        with self.assertRaises(Problem):
            service_call(mode, "cool", controls["set_hvac_mode"])
        self.assertIn("target_temperature", fields_for(climate, controls))

    def test_media_fan_scene_vacuum_coverage_and_cover_opt_in(self):
        from homeassistant.components.fan import FanEntityFeature
        from homeassistant.components.media_player.const import MediaPlayerEntityFeature
        from homeassistant.components.vacuum import VacuumEntityFeature

        cases = (
            (
                "fan",
                FanEntityFeature.SET_SPEED | FanEntityFeature.OSCILLATE,
                "set_speed",
                35,
                "set_percentage",
            ),
            (
                "media_player",
                MediaPlayerEntityFeature.VOLUME_SET,
                "set_volume",
                35,
                "volume_set",
            ),
            (
                "media_player",
                MediaPlayerEntityFeature.PAUSE,
                "pause_media",
                None,
                "media_pause",
            ),
            ("vacuum", VacuumEntityFeature.START, "start_vacuum", None, "start"),
            ("scene", 0, "activate_scene", None, "turn_on"),
        )
        for domain, flags, op, value, service in cases:
            with self.subTest(op=op):
                controls = control_definitions(device(domain, supported_features=flags))
                result, data = service_call(
                    {"entityId": f"{domain}.fixture", "operation": op},
                    value,
                    controls[op],
                )
                self.assertEqual(result, service)
                if op == "set_volume":
                    self.assertEqual(data["volume_level"], 0.35)
        for device_class in ("garage", "gate", "door", None):
            self.assertFalse(
                control_definitions(
                    device("cover", device_class=device_class, supported_features=15)
                )
            )
        self.assertIn(
            "set_cover_position",
            control_definitions(
                device("cover", device_class="shade", supported_features=15)
            ),
        )


class GraphicsContractTest(unittest.TestCase):
    def setUp(self):
        self.doc = json.loads(FIXTURE.read_text())
        self.catalog = {}
        for binding in self.doc["bindings"].values():
            self.catalog.setdefault(
                binding["entityId"], {"fields": [], "operations": []}
            )["fields"].append(binding["field"])
        for action in self.doc["actions"].values():
            self.catalog[action["entityId"]]["operations"].append(action["operation"])
        self.doc["bindings"]["weather"] = {
            "source": "entity",
            "entityId": "weather.local",
            "field": "condition",
        }
        self.catalog["weather.local"] = {"fields": ["condition"], "operations": []}
        self.doc["assets"] = {
            "rain": {
                "type": "vector",
                "width": 48,
                "height": 48,
                "layers": [
                    {
                        "id": "rain_layer",
                        "shapes": [
                            {
                                "kind": "path",
                                "commands": [
                                    {"op": "M", "points": [10, 10]},
                                    {"op": "L", "points": [14, 24]},
                                ],
                                "stroke": "accentColor",
                            }
                        ],
                    }
                ],
                "animations": [
                    {
                        "layerId": "rain_layer",
                        "property": "translate",
                        "from": [0, 0],
                        "to": [0, 4],
                        "durationMs": 1200,
                        "repeat": "loop",
                    }
                ],
            }
        }
        self.root = self.doc["views"][0]["root"]
        self.root["children"].append(
            {
                "id": "weather_icon",
                "type": "icon",
                "bindingId": "weather",
                "variants": [{"condition": "rainy", "assetId": "rain"}],
            }
        )

    def test_valid_vector_and_all_meter_shapes(self):
        sensor = next(
            key for key, val in self.doc["bindings"].items() if val["field"] == "value"
        )
        for shape in ("bar", "ring", "segments", "tank", "liquidCircle"):
            self.root["children"].append(
                {
                    "id": shape,
                    "type": "meter",
                    "label": "Test reading",
                    "bindingId": sensor,
                    "shape": shape,
                    "min": 0,
                    "max": 100,
                    **({"segments": 64} if shape == "segments" else {}),
                }
            )
        validate(self.doc, self.catalog)

    def test_invalid_vector_shape_and_animation(self):
        attempts = (
            (
                "path",
                lambda a: a["layers"][0]["shapes"][0]["commands"][1].update(
                    points=[-1, 24]
                ),
            ),
            ("layerId", lambda a: a["animations"][0].update(layerId="missing")),
            (
                "property",
                lambda a: a["animations"].append(
                    {**a["animations"][0], "property": "scale", "from": 1, "to": 2}
                ),
            ),
            (
                "shapes",
                lambda a: a["layers"][0]["shapes"].extend(
                    a["layers"][0]["shapes"] * 64
                ),
            ),
        )
        for label, edit in attempts:
            with self.subTest(label=label):
                doc = deepcopy(self.doc)
                edit(doc["assets"]["rain"])
                with self.assertRaises(Problem):
                    validate(doc, self.catalog)

    def test_duplicate_phase_rejected(self):
        variants = self.root["children"][-1]["variants"]
        variants.append(variants[0].copy())
        with self.assertRaisesRegex(Problem, "Duplicate condition and phase"):
            validate(self.doc, self.catalog)


class WeatherProposalTest(unittest.IsolatedAsyncioTestCase):
    async def test_model_uses_weather_slot_to_generate_animated_art(self):
        from hashlib import sha256

        from custom_components.urdash.live_generation import generate

        entity = "weather.local"
        key = "icon_b" + sha256(entity.encode()).hexdigest()[:16] + "_condition"
        plan = {
            "views": [
                {
                    "id": "weather",
                    "title": "Weather",
                    "priority": 1,
                    "readings": [key],
                    "controls": [],
                }
            ],
            "unresolved": [],
        }
        proposal = {
            "theme": {"accentColor": "#195e64", "density": "comfortable"},
            "views": [
                {
                    "id": "weather",
                    "columns": {"phone": 1, "tablet": 1, "desktop": 1},
                    "gap": "medium",
                    "order": [key],
                }
            ],
            "decorations": [],
            "artwork": [
                {
                    "slot": key,
                    "condition": "rainy",
                    "phase": "day",
                    "shapes": [
                        {
                            "x": 50,
                            "y": 35,
                            "rx": 24,
                            "ry": 14,
                            "color": "#669999",
                            "layer": "cloud",
                        },
                        {
                            "x": 55,
                            "y": 64,
                            "rx": 3,
                            "ry": 9,
                            "color": "accentColor",
                            "layer": "drops",
                        },
                    ],
                    "motion": {
                        "layer": "drops",
                        "verticalTravel": 8,
                        "durationMs": 1200,
                    },
                }
            ],
        }
        stub = ProviderStub(plan, proposal)
        catalog = {
            entity: {"label": "Weather", "fields": ["condition"], "operations": []}
        }
        doc, _, _, _ = await generate(
            stub, {"title": "Weather", "brief": "Animated teal rain"}, catalog, {}
        )
        icon = doc["views"][0]["root"]["children"][0]
        self.assertEqual(
            icon["variants"],
            [{"condition": "rainy", "phase": "day", "assetId": "weather_0"}],
        )
        self.assertEqual(
            doc["assets"]["weather_0"]["animations"][0]["layerId"], "drops"
        )
        self.assertEqual(doc["bindings"][icon["bindingId"]]["entityId"], entity)
        self.assertIn("artwork", stub.calls[-1][2]["properties"])
        validate(doc, catalog)
        warm = deepcopy(proposal)
        warm["artwork"][0]["shapes"][0]["color"] = "#ad732d"
        warm["artwork"][0]["shapes"][0]["rx"] = 30
        warm["artwork"].append({**warm["artwork"][0], "phase": "night"})
        changed, _, _, _ = await generate(
            ProviderStub(plan, warm),
            {"title": "Weather", "brief": "Rounded amber rain art for day and night"},
            catalog,
            {},
        )
        self.assertEqual(doc["bindings"], changed["bindings"])
        self.assertNotEqual(
            doc["assets"]["weather_0"]["layers"],
            changed["assets"]["weather_0"]["layers"],
        )
        self.assertEqual(
            [
                item["phase"]
                for item in changed["views"][0]["root"]["children"][0]["variants"]
            ],
            ["day", "night"],
        )


class RecorderBucketsTest(unittest.TestCase):
    def test_gap_and_occurrence_times_precede_aggregation(self):
        start = datetime(2025, 1, 1, tzinfo=UTC)
        samples = [
            (start + timedelta(minutes=m), v)
            for m, v in ((1, 10), (5, 50), (10, 50), (20, None), (31, 5))
        ]
        points, extrema = buckets(
            samples, start, start + timedelta(minutes=40), 10, "mean"
        )
        self.assertEqual([p["value"] for p in points], [30, 50, None, 5])
        self.assertEqual((points[0]["low"], points[0]["high"]), (10, 50))
        self.assertEqual(
            extrema["max"], {"value": 50, "time": samples[1][0].isoformat()}
        )

    def test_local_day_dst(self):
        zone = ZoneInfo("America/New_York")
        dates = (
            (datetime(2025, 3, 9, 12, tzinfo=UTC), 23),
            (datetime(2025, 11, 2, 12, tzinfo=UTC), 25),
        )
        for now, hours in dates:
            start, end = intervals({"window": "localDay"}, now, zone)
            self.assertEqual(end - start, timedelta(hours=hours))


class ForecastSeriesTest(unittest.TestCase):
    def test_hourly_forecast_sorted_gaps_and_period_metadata(self):
        from custom_components.urdash.weather_series import forecast_points

        result = forecast_points(
            [
                {
                    "datetime": "2025-01-01T03:00:00+00:00",
                    "temperature": 15,
                    "condition": "rainy",
                    "precipitation_probability": 92,
                    "is_daytime": False,
                },
                {
                    "datetime": "2025-01-01T01:00:00+00:00",
                    "temperature": 21,
                    "templow": 16,
                    "condition": "sunny",
                    "is_daytime": True,
                },
                {"datetime": "invalid"},
            ],
            "hourly",
            UTC,
        )
        self.assertEqual([row["value"] for row in result], [21, None, 15])
        self.assertEqual((result[0]["low"], result[0]["phase"]), (16, "day"))
        self.assertEqual(
            (
                result[2]["condition"],
                result[2]["phase"],
                result[2]["precipitationProbability"],
            ),
            ("rainy", "night", 92),
        )

    def test_local_daily_width_follows_dst(self):
        from custom_components.urdash.weather_series import forecast_points

        result = forecast_points(
            [
                {"datetime": "2025-03-09T00:00:00-05:00", "temperature": 10},
                {"datetime": "2025-03-10T00:00:00-04:00", "temperature": 11},
            ],
            "daily",
            ZoneInfo("America/New_York"),
        )
        self.assertEqual(len(result), 2)
        self.assertEqual(
            datetime.fromisoformat(result[0]["end"])
            - datetime.fromisoformat(result[0]["time"]),
            timedelta(hours=23),
        )


class DerivedTest(unittest.TestCase):
    def test_live_contact_changes_and_denied_input_removes_nested_summary(self):
        from custom_components.urdash.derived import add_summaries
        from custom_components.urdash.generation import compose

        docs, _ = compose(
            {"title": "Rooms", "brief": "Show an open window count for security"},
            {
                f"binary_sensor.{room}": {
                    "fields": ["active"],
                    "label": room,
                    "operations": [],
                    "openingSensor": True,
                }
                for room in ("kitchen", "bedroom")
            },
        )
        bindings = docs["bindings"]
        contacts = bindings["open_contacts"]["inputs"]
        bindings["nested"] = {
            "source": "derived",
            "unit": "",
            "operation": "sum",
            "inputs": ["open_contacts"],
        }
        readings = {
            key: {"status": "ready", "unit": "", "value": False} for key in contacts
        }
        add_summaries(bindings, readings)
        self.assertEqual(readings["nested"]["value"], 0)
        changed = {key: readings[key].copy() for key in contacts}
        changed[contacts[0]]["value"] = True
        add_summaries(bindings, changed)
        self.assertEqual(changed["open_contacts"]["value"], 1)
        self.assertEqual(changed["nested"]["value"], 1)
        denied = {contacts[1]: readings[contacts[1]]}
        add_summaries(bindings, denied)
        self.assertNotIn("open_contacts", denied)
        self.assertNotIn("nested", denied)
        underway = {contacts[0]: {"status": "unavailable"}, **denied}
        add_summaries(bindings, underway)
        self.assertEqual(underway["nested"], {"status": "unavailable"})

    def test_cycles_and_invalid_input_types_rejected(self):
        from custom_components.urdash.derived import validate_recipes

        one = {
            "source": "derived",
            "operation": "sum",
            "unit": "W",
            "inputs": ["other"],
        }
        with self.assertRaisesRegex(Problem, "cycle"):
            validate_recipes({"one": one, "other": {**one, "inputs": ["one"]}})
        with self.assertRaisesRegex(Problem, "numeric inputs"):
            validate_recipes(
                {"one": one, "other": {"source": "entity", "field": "power"}}
            )

    def test_unit_conversion_and_undefined_ratio(self):
        from custom_components.urdash.derived import evaluate

        def reading(value, unit):
            return {"status": "ready", "value": value, "unit": unit}

        result = evaluate({"operation": "convert", "unit": "m³"}, [reading(500, "L")])
        self.assertEqual(result, reading(0.5, "m³"))
        result = evaluate(
            {"operation": "percentage", "unit": "%"}, [reading(5, ""), reading(7, "")]
        )
        self.assertAlmostEqual(result["value"], 71.4285714)
        for args in (
            [reading(5, ""), reading(0, "")],
            [reading(5, "L"), reading(7, "W")],
        ):
            self.assertEqual(
                evaluate({"operation": "ratio", "unit": ""}, args),
                {"status": "unavailable"},
            )


class WatchTest(unittest.TestCase):
    def test_entitled_scope_shared_and_detached_after_last_consumer(self):
        from unittest.mock import Mock, patch

        from custom_components.urdash.websocket import StateWatches

        first, second, detach = Mock(), Mock(), Mock()
        with patch(
            "custom_components.urdash.websocket.async_track_state_change_event",
            return_value=detach,
        ) as track:
            watches = StateWatches(object())
            leave_first = watches.watch({"light.one", "light.two"}, first)
            leave_second = watches.watch({"light.two", "light.one"}, second)
            self.assertEqual(track.call_count, 1)
            event = object()
            notify = track.call_args.args[-1]
            notify(event)
            first.assert_called_once_with(event)
            second.assert_called_once_with(event)
            leave_first()
            detach.assert_not_called()
            notify(event)
            self.assertEqual(first.call_count, 1)
            self.assertEqual(second.call_count, 2)
            leave_second()
            detach.assert_called_once()
            self.assertFalse(watches.scopes)

    def test_subscription_limit_releases_capacity(self):
        from custom_components.urdash.websocket import StateWatches

        watches = StateWatches(object())
        client = object()
        for _ in range(8):
            watches.reserve(client)
        with self.assertRaisesRegex(Problem, "Close another dashboard"):
            watches.reserve(client)
        watches.release(client)
        watches.reserve(client)
        for _ in range(8):
            watches.release(client)
        self.assertFalse(watches.connections)


class CompoundGenerationTest(unittest.IsolatedAsyncioTestCase):
    async def test_live_layout_keeps_flow_binding_and_distinct_actions_in_fan_tabs(
        self,
    ):
        from custom_components.urdash.live_generation import generate

        catalog = {
            "sensor.grid": {
                "label": "Grid power",
                "fields": ["value"],
                "operations": [],
                "unit": "W",
            },
            **{
                f"fan.{room}": {
                    "label": f"{room} fan",
                    "fields": ["power", "speed"],
                    "operations": ["set_fan_power", "set_speed"],
                }
                for room in ("kitchen", "bedroom")
            },
        }
        plan = {
            "views": [
                {
                    "id": "kiosk",
                    "title": "Kiosk",
                    "priority": 1,
                    "readings": ["grid_power_flow"],
                    "controls": ["fan_controls"],
                }
            ],
            "unresolved": [],
        }
        props = {
            "theme": {"accentColor": "#224455", "density": "comfortable"},
            "views": [
                {
                    "id": "kiosk",
                    "columns": {"phone": 1, "tablet": 2, "desktop": 2},
                    "gap": "medium",
                    "order": ["grid_power_flow", "fan_controls"],
                },
            ],
        }
        doc, _, _, _ = await generate(
            ProviderStub(plan, props),
            {
                "title": "Kiosk",
                "brief": "Show tabbed fan controls and power flow, import is positive.",
            },
            catalog,
            {},
        )
        flow, tabs = doc["views"][0]["root"]["children"]
        self.assertEqual(
            doc["bindings"][flow["connections"][0]["bindingId"]]["entityId"],
            "sensor.grid",
        )
        for panel in tabs["panels"]:
            self.assertEqual(
                {
                    doc["actions"][item["actionId"]]["entityId"]
                    for item in panel["root"]["children"]
                },
                {"fan." + panel["label"].split()[0]},
            )


class ConfirmationTest(unittest.TestCase):
    def test_token_is_bound_to_actor_revision_operation_and_typed_input(self):
        from custom_components.urdash.confirmation import Confirmations

        confirmations = Confirmations()
        subject = ("owner", "project", "revision", "action", int, 5)
        token = confirmations.prepare(subject)
        for index, other in (
            (0, "viewer"),
            (1, "other"),
            (2, "new"),
            (3, "different"),
            (4, float),
            (5, 6),
        ):
            data = list(subject)
            data[index] = other
            with self.assertRaisesRegex(Problem, "Confirm this device action again"):
                confirmations.consume(token, tuple(data))
        confirmations.consume(token, subject)
        with self.assertRaises(Problem):
            confirmations.consume(token, subject)

    def test_expiration_and_replacing_pending_consent(self):
        from unittest.mock import patch

        from custom_components.urdash.confirmation import Confirmations

        confirmations = Confirmations()
        with patch(
            "custom_components.urdash.confirmation.monotonic",
            side_effect=[100, 101, 132],
        ):
            first = confirmations.prepare(("actor",))
            second = confirmations.prepare(("actor",))
            with self.assertRaises(Problem):
                confirmations.consume(first, ("actor",))
            with self.assertRaises(Problem):
                confirmations.consume(second, ("actor",))
