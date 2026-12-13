import unittest
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from custom_components.urdash.contract import Problem, iter_nodes, validate
from custom_components.urdash.derived import add_summaries
from custom_components.urdash.generation import compose
from custom_components.urdash.interval_data import (
    raw_increase,
    sum_increase,
    tariff_day,
    usage_bounds,
)
from custom_components.urdash.live_generation import generate
from custom_components.urdash.measurement import (
    convert_units,
    evaluate_tanks,
    validate_measurement_node,
)
from custom_components.urdash.weather_series import forecast_points


def sensor(label, unit, **extra):
    return dict(label=label, unit=unit, fields=["value"], operations=[], **extra)


CATALOG = {
    "sensor.level": sensor("Level", "cm"),
    "sensor.limit": sensor("Limit", "m"),
    "sensor.oil_b": sensor("Tank B", "mm"),
    "sensor.oil_total": sensor("Oil total", "m³"),
    "sensor.water": sensor("Meter", "m³", stateClass="total_increasing"),
    "sensor.price": sensor(
        "Electricity price", "EUR/kWh", tariffAttributes=["raw_today"]
    ),
    "weather.home": {
        "label": "Forecast",
        "fields": ["condition"],
        "operations": [],
        "forecastPeriods": ["daily"],
    },
}
PROJECT = {
    "title": "Equipment and prices",
    "brief": (
        "gauge=sensor.level gauge_scale=sensor.limit "
        "usage=sensor.water,localDay,L,states usage=sensor.water,localYear,m³,statistics "
        "tariff=sensor.price,raw_today daily_series=weather.home,1,1,value,weather "
        "tank=sensor.level,0:0;600:300;1000:500 tank=sensor.oil_b,0:0;1000:1000 "
        "tank_total=sensor.oil_total annotation_chart=sensor.price "
        "annotation_at=2026-12-13T12:00:00+08:00 "
        "annotation_between=2026-12-13T10:00:00+08:00,2026-12-13T14:00:00+08:00"
    ),
}


def component_nodes(doc):
    return {
        node["id"]: node for view in doc["views"] for node in iter_nodes(view["root"])
    }


class MeasurementsTest(unittest.IsolatedAsyncioTestCase):
    def test_scoped_generation_and_invalid_data_contracts(self):
        doc, notes = compose(PROJECT, CATALOG)
        self.assertEqual(notes, [])
        nodes = component_nodes(doc)
        self.assertEqual(
            nodes["measured_liquid"]["fullScale"]["bindingId"],
            next(
                key
                for key, link in doc["bindings"].items()
                if link.get("entityId") == "sensor.limit"
            ),
        )
        self.assertEqual(doc["bindings"]["period_use_0"]["unit"], "L")
        self.assertEqual(doc["bindings"]["period_use_1"]["method"], "statistics")
        self.assertEqual(nodes["daily_items"]["item"]["offset"], 1)
        self.assertEqual(
            [rule["select"] for rule in nodes["published_tariff"]["annotations"]],
            ["timestamp", "interval"],
        )
        self.assertFalse(doc["actions"])

        modified = deepcopy(doc)
        modified["bindings"]["period_use_1"]["method"] = "states"
        with self.assertRaises(Problem):
            validate(modified, CATALOG)
        modified = deepcopy(doc)
        component_nodes(modified)["published_tariff"]["annotations"][0]["timestamp"] = (
            "2026-12-13T12:00:00"
        )
        with self.assertRaises(Problem):
            validate(modified, CATALOG)
        modified = deepcopy(doc)
        modified["bindings"]["calibrated_percent"]["calibration"]["tanks"][0]["points"][
            1
        ][0] = 0
        with self.assertRaises(Problem):
            validate(modified, CATALOG)
        with self.assertRaises(Problem):
            bad = {
                **nodes["daily_items"],
                "item": {**nodes["daily_items"]["item"], "count": 14},
            }
            validate_measurement_node(bad, "$", doc["bindings"])

    async def test_live_planner_keeps_hidden_measurement_dependencies(self):
        class Provider:
            provenance = "openai:test"

            async def propose(self, name, instructions, context, schema):
                candidates = [
                    slot["id"]
                    for slot in context["slots"]
                    if slot["kind"] in ("meter", "periodUsage", "seriesDay", "chart")
                ]
                if name == "urdash_plan":
                    return {
                        "views": [
                            {
                                "id": "data",
                                "title": "Data",
                                "priority": 1,
                                "readings": candidates,
                                "controls": [],
                            }
                        ],
                        "unresolved": [],
                    }
                return {
                    "views": [
                        {
                            "id": "data",
                            "columns": {"phone": 1, "tablet": 2, "desktop": 3},
                            "gap": "medium",
                            "order": candidates,
                        }
                    ],
                    "theme": {"accentColor": "#225577", "density": "comfortable"},
                    "decorations": [],
                    "artwork": [],
                }

        doc, _, _, _ = await generate(Provider(), PROJECT, CATALOG, {})
        nodes = component_nodes(doc)
        ref = nodes["measured_liquid"]["fullScale"]["bindingId"]
        self.assertEqual(doc["bindings"][ref]["entityId"], "sensor.limit")
        self.assertEqual(len(doc["bindings"]["calibrated_percent"]["inputs"]), 3)
        self.assertEqual(
            nodes["published_tariff"]["annotations"][0]["select"], "timestamp"
        )
        self.assertEqual(nodes["daily_items"]["item"]["display"], "weather")

    def test_daily_reset_annual_sum_gaps_and_units(self):
        zone = ZoneInfo("America/New_York")
        now = datetime(2026, 3, 9, 4, 0, tzinfo=UTC)
        start, end = usage_bounds("previousLocalDay", now, zone)
        self.assertEqual(end - start, timedelta(hours=23))
        samples = [
            (start - timedelta(minutes=5), "0.8", "m³"),
            (start + timedelta(hours=1), "1.1", "m³"),
            (start + timedelta(hours=2), "0.04", "m³"),
            (end - timedelta(minutes=20), "0.1", "m³"),
        ]
        gap = timedelta(minutes=120)
        change = raw_increase(samples, start, end, "m³", gap)
        self.assertAlmostEqual(convert_units(change, "m³", "L"), 400)
        self.assertIsNone(raw_increase(samples[1:], start, end, "m³", gap))
        self.assertIsNone(raw_increase(samples[:-1], start, end, "m³", gap))
        self.assertIsNone(
            raw_increase([*samples, (end, "unknown", "m³")], start, end, "m³", gap)
        )

        year_start, year_end = usage_bounds("previousLocalYear", now, zone)
        self.assertEqual(year_start.astimezone(zone).date().isoformat(), "2025-01-01")
        hour = timedelta(hours=1)
        rows = [
            {"start": (year_start - hour + index * hour).timestamp(), "sum": index * 3}
            for index in range(1 + (year_end - year_start) // hour)
        ]
        change, observed = sum_increase(rows, year_start, year_end, True)
        self.assertEqual(observed, year_end)
        self.assertAlmostEqual(convert_units(change, "L", "m³"), 26.28)
        self.assertIsNone(sum_increase(rows[:-1], year_start, year_end, True))
        self.assertIsNone(
            sum_increase(rows[0:3] + rows[4:], year_start, year_end, False)
        )
        self.assertIsNone(sum_increase(rows[1:], year_start, year_end, False))

    def test_daily_forecast_data_survives_a_provider_using_fixed_utc_hours(self):
        zone = ZoneInfo("America/New_York")
        points = forecast_points(
            [
                {"datetime": "2026-03-07T12:00:00Z", "temperature": 6},
                {"datetime": "2026-03-08T12:00:00Z", "temperature": 9},
                {"datetime": "2026-03-10T12:00:00Z", "temperature": 0},
            ],
            "daily",
            zone,
        )
        self.assertEqual([point["value"] for point in points], [6, 9, None, 0])

    def test_published_tariffs_keep_dst_folds_negative_zero_and_gaps(self):
        zone = ZoneInfo("America/New_York")
        now = datetime(2026, 11, 1, 5, 30, tzinfo=UTC)
        rows = [
            {
                "start": "2026-11-01T01:00:00-04:00",
                "end": "2026-11-01T01:00:00-05:00",
                "value": -0.08,
            },
            {
                "start": "2026-11-01T01:00:00-05:00",
                "end": "2026-11-01T02:00:00-05:00",
                "value": 0,
            },
            {
                "start": "2026-11-01T02:00:00-05:00",
                "end": "2026-11-01T03:00:00-05:00",
                "value": 0.2,
            },
            {
                "start": "2026-11-01T02:00:00-05:00",
                "end": "2026-11-01T03:00:00-05:00",
                "value": 0.3,
            },
        ]
        points = tariff_day(rows, now, zone)
        self.assertEqual(len(points), 25)
        self.assertEqual(
            [point["value"] for point in points[:5]], [None, -0.08, 0, None, None]
        )
        self.assertEqual(
            [point["tariffPhase"] for point in points[:4]],
            ["elapsed", "current", "upcoming", "upcoming"],
        )
        spring = datetime(2026, 3, 8, 9, tzinfo=UTC)
        self.assertEqual(len(tariff_day([], spring, zone)), 23)

    def test_weighted_tank_volume_preference_calibration_and_revocation(self):
        doc, _ = compose(PROJECT, CATALOG)
        bindings = doc["bindings"]
        refs = {
            value.get("entityId"): key
            for key, value in bindings.items()
            if value["source"] == "entity"
        }

        def ready(value, unit):
            return {"status": "ready", "value": value, "unit": unit}

        first, second, total = (
            refs[key] for key in ("sensor.level", "sensor.oil_b", "sensor.oil_total")
        )
        values = {
            first: ready(80, "cm"),
            second: ready(500, "mm"),
            total: ready(1.3, "m³"),
        }
        add_summaries(bindings, values)
        self.assertEqual(values["calibrated_volume"]["value"], 1300)
        self.assertAlmostEqual(values["calibrated_percent"]["value"], 1300 / 1500 * 100)
        values = {first: ready(80, "cm"), second: ready(500, "mm")}
        add_summaries(bindings, values)
        self.assertEqual(values["calibrated_volume"]["value"], 900)
        self.assertEqual(values["calibrated_percent"]["value"], 60)
        values = {first: ready(60, "cm")}
        add_summaries(bindings, values)
        self.assertEqual(values["calibrated_volume"], {"status": "unavailable"})
        recipe = {**bindings["calibrated_volume"], "unit": "m³"}
        self.assertEqual(
            evaluate_tanks(recipe, {first: ready(60, "cm"), second: ready(500, "mm")})[
                "value"
            ],
            0.8,
        )
