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
