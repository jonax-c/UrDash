"""Run the eight reference briefs on one packaged HA installation."""

import asyncio
import json
from contextlib import closing
from datetime import UTC, datetime, time, timedelta
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from sqlite3 import connect
from statistics import median
from time import perf_counter
from zoneinfo import ZoneInfo

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
REFERENCE_WIDTH = {
    "001": 1280,
    "002": 1024,
    "003": 720,
    "004": 575,
    "005": 1280,
    "006": 1280,
    "007": 1280,
    "008": 1280,
}
TABLET_SAMPLE = {"003", "005", "006", "008"}
TEMP, LAMP, RELAY = (
    "sensor.kitchen_temperature",
    "light.kitchen_lamp",
    "light.relay_lamp",
)
WEATHER, MEDIA = "weather.fixture_weather", "media_player.fixture_player"
APPROVED_PHOTOS = {
    "Cloud backdrop": "005-weather-background.jpg",
    "Room photo": "006-room-photo.jpg",
}

WIDE_PHOTOS = {
    "Kitchen photo": "005-kitchen.png",
    "Bedroom photo": "005-bedroom.png",
}
KIOSK_PHOTOS = {
    "Kiosk TV": "006-tv.png",
    "Kiosk vacuum": "006-vacuum.png",
    "Kiosk cars": "006-ev.png",
    "Kiosk bulb": "006-bulb.png",
    "Kiosk fan": "006-fan.png",
    "Kiosk camera": "006-camera.png",
}
PHOTO_FILES = {**APPROVED_PHOTOS, **WIDE_PHOTOS, **KIOSK_PHOTOS}


class Reference:
    def __init__(self, owner, session, url, headers, wait_job, approved_photos):
        self.owner, self.session, self.url, self.headers = owner, session, url, headers
        self.wait_job = wait_job
        self.approved_photos = approved_photos

    async def post(self, path, **kwargs):
        async with self.session.post(
            self.url + path, headers=self.headers, **kwargs
        ) as response:
            response.raise_for_status()
            return await response.json()

    async def state(self, entity, value, name, unit=None):
        result = await self.post(
            "/api/states/" + entity,
            json={
                "state": str(value),
                "attributes": {
                    "friendly_name": name,
                    **({"unit_of_measurement": unit} if unit else {}),
                },
            },
        )
        return datetime.fromisoformat(result["last_updated"])

    async def service(self, domain, service, entity, **data):
        return await self.post(
            f"/api/services/{domain}/{service}", json={"entity_id": entity, **data}
        )

    async def stats(self, entity, unit, points):
        await self.owner.request(
            "recorder/import_statistics",
            metadata={
                "has_mean": True,
                "has_sum": False,
                "name": None,
                "source": "recorder",
                "statistic_id": entity,
                "unit_of_measurement": unit,
            },
            stats=[
                {
                    "start": time.isoformat(),
                    "mean": value,
                    "min": value - 1,
                    "max": value + 1,
                }
                for time, value in points
                if value is not None
            ],
        )

    async def create(self, case, brief, scope, photos=()):
        async with asyncio.timeout(20):
            while (
                not set(scope)
                <= (await self.owner.request("urdash/capabilities/list")).keys()
            ):
                await asyncio.sleep(0.1)
        created = await self.owner.request(
            "urdash/projects/create",
            title=f"Reference {case}",
            brief=brief,
            scope=scope,
        )
        self.project = {"projectId": created["projectId"]}
        version = created["version"]
        self.photos = []
        photo_sources = []
        for index, label in enumerate(photos):
            if label in self.approved_photos:
                data = self.approved_photos[label]
            else:
                buffer = BytesIO()
                Image.new("RGB", (32, 20), (35 + index * 32, 85, 110)).save(
                    buffer, "PNG"
                )
                data = buffer.getvalue()
            approved = await self.post(
                "/api/urdash/images/" + created["projectId"],
                params={"label": label},
                data=data,
            )
            version += 1
            self.photos.append(approved["id"])
            if label in self.approved_photos:
                photo_sources.append(
                    {
                        "file": PHOTO_FILES[label],
                        "sha256": sha256(data).hexdigest(),
                        "assetId": approved["id"],
                        "width": approved["width"],
                        "height": approved["height"],
                    }
                )
        start = perf_counter()
        job = await self.wait_job(self.owner, self.project, expectedVersion=version)
        self.generation_ms = (perf_counter() - start) * 1000
        assert job["status"] == "completed", job.get("diagnostic")
        self.context = {**self.project, "revisionId": job["revisionId"]}
        self.doc = (await self.owner.request("urdash/revisions/get", **self.context))[
            "document"
        ]
        self.owner.events.clear()
        await self.owner.request(
            "urdash/dashboard/subscribe", **self.project, preview=True
        )
        preview_id = self.owner.mid
        preview = await self.owner.event("snapshot")
        await self.owner.request("unsubscribe_events", subscription=preview_id)
        assert preview["revisionId"] == job["revisionId"]
        await self.owner.request(
            "urdash/publication/publish",
            **self.context,
            expectedVersion=version + 1,
            operationId="ref-" + case,
        )
        await self.owner.request(
            "urdash/dashboard/subscribe", **self.project, preview=False
        )
        self.subscription = self.owner.mid
        self.snapshot = await self.owner.event("snapshot")
        assert self.snapshot["revisionId"] == preview["revisionId"]
        assert self.snapshot["document"] == preview["document"]
        for asset in self.photos:
            for mode in ("1", "0"):
                async with self.session.get(
                    f"{self.url}/api/urdash/images/{created['projectId']}/{asset}",
                    params={"preview": mode, "revision": job["revisionId"]},
                    headers=self.headers,
                ) as response:
                    assert (
                        response.status == 200 and response.content_type == "image/webp"
                    )
                    data = await response.read()
                    assert asset == "img_" + sha256(data).hexdigest()
                    with Image.open(BytesIO(data)) as image:
                        image.verify()
        self.evidence = {
            "case": case,
            "brief": brief,
            "scope": scope,
            "photos": self.photos,
            "snapshot": self.snapshot,
            "series": {},
            "updates": [],
            "widths": [
                REFERENCE_WIDTH[case],
                390,
                *([768] if case in TABLET_SAMPLE else []),
            ],
            "projectId": created["projectId"],
            "generationMs": round(self.generation_ms, 3),
            "checks": [],
        }
        if photo_sources:
            self.evidence["photoSources"] = photo_sources

    def binding(self, entity, source="entity", field="value", period=None):
        return next(
            key
            for key, binding in self.doc["bindings"].items()
            if binding.get("entityId") == entity
            and binding["source"] == source
            and binding["field"] == field
            and binding.get("period") == period
        )

    async def invoke(self, entity, operation, value, error=None, **kwargs):
        key = next(
            key
            for key, action in self.doc["actions"].items()
            if action["entityId"] == entity and action["operation"] == operation
        )
        return await self.owner.request(
            "urdash/actions/invoke",
            **self.context,
            actionId=key,
            input=value,
            error=error,
            **kwargs,
        )

    async def history(self, key, predicate):
        async with asyncio.timeout(12):
            while True:
                result = await self.owner.request(
                    "urdash/dashboard/history",
                    **self.context,
                    preview=False,
                    bindingId=key,
                )
                if predicate(result):
                    self.evidence["series"][key] = result
                    return result
                await asyncio.sleep(0.1)

    async def update(self, key, value):
        start = perf_counter()
        async with asyncio.timeout(10):
            while True:
                event = await self.owner.event(None)
                if (
                    event.get("revisionId") == self.context["revisionId"]
                    and event.get("values", {}).get(key, {}).get("value") == value
                ):
                    self.evidence["updates"].append(event)
                    self.evidence.setdefault("updateWaitMs", []).append(
                        round((perf_counter() - start) * 1000, 3)
                    )
                    return event["values"]

    async def finish(self, *checks):
        self.evidence["checks"] = list(checks)
        await self.owner.request("unsubscribe_events", subscription=self.subscription)
        self.owner.events.clear()
        return self.evidence


def backdate_fixture_states(database, histories):
    """Position freshly recorded synthetic states in separate hourly buckets."""
    with closing(connect(database, timeout=1)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        for entity, readings, recorded, current in histories:
            rows = conn.execute(
                """
                SELECT s.state_id, s.state
                FROM states s JOIN states_meta m ON s.metadata_id = m.metadata_id
                WHERE m.entity_id = ?
                ORDER BY s.state_id
                """,
                (entity,),
            ).fetchall()
            if len(rows) < len(readings) + 1:
                conn.rollback()
                return False
            assert [value for _, value in rows] == [
                str(value) for value in (*readings, current)
            ]
            conn.executemany(
                """
                UPDATE states
                SET last_updated_ts = ?, last_changed_ts = NULL, last_reported_ts = NULL
                WHERE state_id = ?
                """,
                zip(
                    (point.timestamp() for point in recorded),
                    (row[0] for row in rows[:-1]),
                    strict=True,
                ),
            )
    return True


def times(days, *, daily):
    zone = ZoneInfo("Asia/Taipei")
    now = datetime.now(zone)
    if daily:
        start = datetime.combine(now.date() - timedelta(days=days), time(), zone)
        return [start + timedelta(days=index) for index in range(days)]
    hour = datetime.now(UTC).replace(minute=0, second=0, microsecond=0)
    return [hour - timedelta(hours=days - index) for index in range(days)]


async def verify_references(
    owner,
    viewer,
    session,
    url,
    headers,
    wait_job,
    database,
    approved_photos,
    evidence_dir,
):
    qa = Reference(owner, session, url, headers, wait_job, approved_photos)
    cases = []

    power = "sensor.net_grid_power"
    await qa.service("input_number", "set_value", "input_number.grid_power", value=1000)
    trace = "sensor.board_usage"
    await qa.state(trace, 0.2, "Verbruik", "kWh")
    hours = times(24, daily=False)
    values = [
        0.13,
        0.12,
        0.11,
        0.12,
        0.19,
        0.28,
        0.22,
        0.14,
        0.16,
        0.41,
        0.30,
        0.24,
        0.20,
        0.18,
        0.19,
        0.21,
        0.26,
        0.27,
        0.25,
        0.22,
        0.19,
        0.18,
        0.16,
        0.17,
    ]
    await qa.stats(trace, "kWh", zip(hours, values, strict=True))

    readings = {
        "outdoor": ("sensor.reference_outdoor", 0, "Outdoor temperature", "°C"),
        "humidity": ("sensor.reference_humidity", 52, "Indoor humidity", "%"),
        "indoor": ("sensor.reference_indoor", 20.7, "Indoor temperature", "°C"),
        "dog_minutes": ("sensor.reference_dog_minutes", 52, "Dog minutes", "min"),
        "graduation_minutes": (
            "sensor.reference_study_minutes",
            32,
            "Study minutes",
            "min",
        ),
        "import_kwh": ("sensor.board_import", 20.55, "Afname", "kWh"),
        "export_kwh": ("sensor.board_export", 0.02, "Teruglevering", "kWh"),
        "solar_kwh": ("sensor.board_solar_energy", 2.35, "Zon", "kWh"),
        "ev_kwh": ("sensor.board_ev_energy", 0.01, "Laadpaal", "kWh"),
        "solar": ("sensor.board_solar", 0, "Zon", "W"),
        "car": ("sensor.board_ev", 0, "EV", "W"),
        "battery": ("sensor.board_battery", 500, "Batterij", "W"),
        "house": ("sensor.board_house", 600, "Thuis", "W"),
        "peak": ("sensor.board_peak", 9400, "Piekverbruik", "W"),
        "average": ("sensor.board_average", 616, "Gemiddeld verbruik", "W"),
    }
    for entity, value, label, unit in readings.values():
        await qa.state(entity, value, label, unit)
    toggles = {
        name: f"input_boolean.reference_{name}"
        for name in ("cake", "dog", "graduation", "shield", "washer", "ev")
    }
    lamps = {f"light{i}": f"input_boolean.energy_light_{i}" for i in range(1, 7)}
    doors = {f"door{i}": f"binary_sensor.board_door_{i}" for i in range(1, 4)}
    for entity, label in zip(
        doors.values(), ("Voordeur", "Zijdeur", "Terras"), strict=True
    ):
        await qa.state(entity, "off", label)

    today = datetime.now(ZoneInfo("Asia/Taipei")).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    first_agenda_day = today.replace(month=1, day=25)
    if first_agenda_day < today:
        first_agenda_day = first_agenda_day.replace(year=today.year + 1)
    agenda_offset = (first_agenda_day - today).days
    appointments = {
        "gft": (6, 7, "GFT"),
        "pmd": (13, 7, "PMD"),
        "rest": (13, 7, "Huisvuil"),
        "paper": (28, 7, "Papier & Karton"),
        "event1": (agenda_offset + 0, 15, "Boodschappen"),
        "event2": (agenda_offset + 0, 8, "School"),
        "event3": (agenda_offset + 0, 18, "Eten met familie"),
        "event4": (agenda_offset + 1, 9, "Afspraak"),
        "event5": (agenda_offset + 1, 13, "Bezoek"),
    }

    async def event(role, message):
        days, hour, _ = appointments[role]
        await qa.post(
            "/api/states/calendar.board_" + role,
            json={
                "state": "off",
                "attributes": {
                    "friendly_name": "Agenda " + role,
                    "message": message,
                    "start_time": (
                        today + timedelta(days=days, hours=hour)
                    ).isoformat(),
                },
            },
        )

    for role, (_, _, message) in appointments.items():
        await event(role, message)
    slots = {
        **{key: value[0] for key, value in readings.items()},
        **toggles,
        **lamps,
        **doors,
        **{role: "calendar.board_" + role for role in appointments},
        "grid": power,
        "trace": trace,
        "home1": "input_boolean.energy_presence_one",
        "home2": "input_boolean.energy_presence_two",
    }
    await qa.create(
        "001",
        "Dutch energy dashboard with a Dutch weather readout and status tiles. Include Recorder history bars. "
        + " ".join(f"{key}={value}" for key, value in slots.items()),
        list(slots.values()),
    )
    qa.evidence["captureAt"] = today.replace(hour=13, minute=59).isoformat()
    key = qa.binding(power)
    assert qa.snapshot["values"][key]["value"] == 1000
    for watts in (-700, 0, 1000):
        await qa.service(
            "input_number", "set_value", "input_number.grid_power", value=watts
        )
        changes = await qa.update(key, watts)
        assert qa.binding(readings["house"][0]) not in changes
    await qa.history(
        qa.binding(trace, "history"),
        lambda result: (
            sum(point["value"] is not None for point in result.get("points", [])) >= 20
        ),
    )
    for role in (
        "outdoor",
        "humidity",
        "indoor",
        "dog_minutes",
        "graduation_minutes",
        "battery",
    ):
        entity, value, label, unit = readings[role]
        binding = qa.binding(entity)
        assert qa.snapshot["values"][binding]["value"] == value
        for reading in (value + 1, value):
            await qa.state(entity, reading, label, unit)
            await qa.update(binding, reading)

    protected = {
        qa.binding(entity, field="active")
        for entity in (*toggles.values(), *lamps.values())
    }
    for name, entity in {**toggles, **lamps}.items():
        binding = qa.binding(entity, field="active")
        initial = name in ("cake", "shield", "light4")
        assert qa.snapshot["values"][binding]["value"] is initial
        for desired in (not initial, initial):
            await qa.invoke(entity, "set_switch_power", desired)
            changes = await qa.update(binding, desired)
            assert changes.keys() & protected == {binding}
            async with session.get(
                url + "/api/states/" + entity, headers=headers
            ) as response:
                assert response.status == 200
                assert (await response.json())["state"] == ("on" if desired else "off")
    for state in ("on", "off"):
        await qa.state(doors["door1"], state, "Voordeur")
        await qa.update(qa.binding(doors["door1"], field="active"), state == "on")
    for message in ("Boodschappen gewijzigd", "Boodschappen"):
        await event("event1", message)
        await qa.update(
            qa.binding("calendar.board_event1", field="calendar_event"), message
        )
    cases.append(
        await qa.finish(
            "Dutch complete energy board with live banner and calendar",
            "Recorder axis and independent flow readings",
            "Six status switches and six lamps, isolated targets",
            "Three door contacts stay read-only",
        )
    )

    metrics = {
        "activity": (64, "Activity", "%"),
        "active_days": (4, "Active days", None),
        "active_goal": (7, "Active goal", None),
        "average_steps": (8240, "Average steps", None),
        "battery": (78, "Battery", "%"),
        "storage": (56, "Storage", "GB"),
        "cpu": (18, "CPU", "%"),
        "focus": (72, "Focus", "%"),
        "water_goal": (7, "Water goal", None),
        "move": (4, "Move completed", None),
        "move_goal": (7, "Move goal", None),
        "read": (6, "Read completed", None),
        "read_goal": (7, "Read goal", None),
        "selfcare": (3, "Self Care completed", None),
        "selfcare_goal": (7, "Self Care goal", None),
    }
    slots = {key: "sensor.ref_widget_" + key for key in metrics}
    slots.update(
        water="sensor.ref_widget_water",
        water_toggle="input_boolean.widget_water_logged",
        online="binary_sensor.widget_online",
        wifi="binary_sensor.widget_wifi",
    )
    for key, (value, label, unit) in metrics.items():
        await qa.state(slots[key], value, label, unit)
    for key in ("online", "wifi"):
        await qa.state(slots[key], "on", key)
    today = datetime.now(ZoneInfo("Asia/Taipei")).date()
    monday = today - timedelta(days=today.weekday() + 7)
    days = [
        datetime.combine(monday + timedelta(days=i), time(), ZoneInfo("Asia/Taipei"))
        for i in range(7)
    ]
    activity_values = [68, 34, 46, 78, 32, 56, 47]
    await qa.stats(slots["activity"], "%", zip(days, activity_values, strict=True))
    focus_hours = times(8, daily=False)
    focus_values = [30, 45, 59, 50, 64, 76, 69, 90]
    await qa.stats(slots["focus"], "%", zip(focus_hours, focus_values, strict=True))
    await qa.create(
        "002",
        "Minimal activity widgets. "
        + " ".join(f"{role}={entity}" for role, entity in slots.items()),
        list(slots.values()),
    )
    qa.evidence["captureHeight"] = 1280
    water = "widget_ratio_water"
    assert qa.snapshot["values"][water]["parts"] == [5, 7]
    for checked, completed in ((True, 6), (False, 5)):
        await qa.invoke(slots["water_toggle"], "set_switch_power", checked)
        updated = await qa.update(water, completed / 7 * 100)
        assert updated[water]["parts"] == [completed, 7]
        assert len([value for value in updated.values() if "parts" in value]) == 1
        async with session.get(
            url + "/api/states/" + slots["water_toggle"], headers=headers
        ) as response:
            assert response.status == 200 and (await response.json())["state"] == (
                "on" if checked else "off"
            )
    values = lambda series: [point["value"] for point in series.get("points", [])]
    activity_key, focus_key = (
        qa.binding(slots["activity"], "history"),
        qa.binding(slots["focus"], "history"),
    )
    series = await qa.history(
        activity_key, lambda result: values(result) == activity_values
    )
    assert [
        datetime.fromisoformat(point["time"])
        .astimezone(ZoneInfo("Asia/Taipei"))
        .weekday()
        for point in series["points"]
    ] == list(range(7))
    await qa.stats(slots["activity"], "%", [(days[2], 52)])
    await qa.history(activity_key, lambda result: values(result)[2:3] == [52])
    await qa.stats(slots["activity"], "%", [(days[2], activity_values[2])])
    await qa.history(activity_key, lambda result: values(result) == activity_values)
    await qa.history(focus_key, lambda result: values(result) == focus_values)
    await owner.request("recorder/clear_statistics", statistic_ids=[slots["focus"]])
    with_gap = [*focus_values[:3], None, *focus_values[4:]]
    await qa.stats(slots["focus"], "%", zip(focus_hours, with_gap, strict=True))
    qa.evidence["focusGap"] = await qa.history(
        focus_key, lambda result: values(result) == with_gap
    )
    await qa.stats(slots["focus"], "%", [(focus_hours[3], focus_values[3])])
    await qa.history(focus_key, lambda result: values(result) == focus_values)
    for key, alternate in (("battery", 82), ("cpu", 24), ("focus", 68)):
        original, label, unit = metrics[key]
        for value in (alternate, original):
            await qa.state(slots[key], value, label, unit)
            await qa.update(qa.binding(slots[key]), value)
    cases.append(
        await qa.finish(
            "Seven Monday–Sunday Recorder bins and a live single-day change",
            "Four habit ratios and Water 5/7 → 6/7 → 5/7 through its approved HA switch",
            "Eight-segment battery, visible System readings and live Focus score",
            "Focus curve preserves missing buckets",
        )
    )

    player, lamp, weather, temperature = (
        "media_player.sculpted_player",
        "light.sculpted_dimmer",
        "weather.sculpted_weather",
        "sensor.ref_sculpted_temperature",
    )
    wifi = "input_boolean.sculpted_wifi"
    await qa.state(temperature, 24, "Sculpted outdoor temperature", "°C")
    await qa.create(
        "003",
        "Sculpted mobile controls. "
        f"weather={weather} temperature={temperature} player={player} level={lamp} "
        f"wifi={wifi} alarm=input_boolean.sculpted_alarm "
        'notifications=input_boolean.sculpted_notifications credit="instagram.com/ygzuxrs"',
        [
            weather,
            temperature,
            player,
            lamp,
            wifi,
            "input_boolean.sculpted_alarm",
            "input_boolean.sculpted_notifications",
        ],
    )
    qa.evidence["captureAt"] = "2027-04-20T07:30:00+08:00"
    qa.evidence["captureHeight"] = 1280
    daily = qa.binding(weather, "forecast", "condition", "daily")
    await qa.history(
        daily, lambda series: series["points"][1]["condition"] == "lightning-rainy"
    )
    await qa.service("input_boolean", "turn_off", "input_boolean.sculpted_tomorrow")
    qa.evidence["missingTomorrow"] = await qa.history(
        daily, lambda series: series["points"][1]["condition"] is None
    )
    await qa.service("input_boolean", "turn_on", "input_boolean.sculpted_tomorrow")
    await qa.history(
        daily, lambda series: series["points"][1]["condition"] == "lightning-rainy"
    )
    assert qa.snapshot["values"]["sculpted_media_progress"]["value"] == 112 / 240 * 100
    state = qa.binding(player, field="state")
    await qa.invoke(player, "pause_media", None)
    await qa.update(state, "paused")
    await qa.invoke(player, "set_volume", 35)
    changes = await qa.update(qa.binding(player, field="volume"), 35)
    assert qa.binding(lamp, field="brightness") not in changes
    await qa.invoke(player, "next_track", None)
    await qa.update(qa.binding(player, field="media_title"), "Track two")
    await qa.invoke(player, "previous_track", None)
    await qa.update(qa.binding(player, field="media_title"), "Number one for me")
    await qa.service(
        "input_number", "set_value", "input_number.sculpted_position", value=144
    )
    await qa.update("sculpted_media_progress", 60)
    await qa.service(
        "input_number", "set_value", "input_number.sculpted_position", value=112
    )
    await qa.update("sculpted_media_progress", 112 / 240 * 100)
    await qa.invoke(lamp, "set_brightness", 45)
    changes = await qa.update(qa.binding(lamp, field="brightness"), 45)
    assert qa.binding(player, field="volume") not in changes
    await qa.invoke(lamp, "set_brightness", 35)
    await qa.update(qa.binding(lamp, field="brightness"), 35)
    for enabled in (False, True):
        await qa.invoke(wifi, "set_switch_power", enabled)
        await qa.update(qa.binding(wifi, field="active"), enabled)
    await qa.state(temperature, 25, "Sculpted outdoor temperature", "°C")
    await qa.update(qa.binding(temperature), 25)
    await qa.state(temperature, 24, "Sculpted outdoor temperature", "°C")
    await qa.update(qa.binding(temperature), 24)
    await qa.invoke(player, "set_volume", 69)
    await qa.update(qa.binding(player, field="volume"), 69)
    await qa.invoke(player, "play_media", None)
    await qa.update(state, "playing")
    cases.append(
        await qa.finish(
            "Reference clock and recessed controls with approved fixture states",
            "Pause/play and previous/next track, read-only live progress and volume",
            "Brightness and volume operation isolated, approved Wi-Fi switch",
            "Live temperature and daily forecast including tomorrow's missing record",
        )
    )

    humidity, temperature = "sensor.ref_humidity", "sensor.ref_temperature"
    sky = "weather.mobile_history_sky"
    dimmer, sconce = "light.living_room_light_switch", "light.living_room_sconce_switch"
    anchor = datetime.now(ZoneInfo("Asia/Taipei"))

    def occurrence(hour, minute):
        stamp = anchor.replace(hour=hour, minute=minute, second=0, microsecond=0)
        return stamp if stamp < anchor else stamp - timedelta(days=1)

    histories = (
        (
            temperature,
            "Backyard",
            "°F",
            72.1,
            (63.1, occurrence(4, 10)),
            (82.2, occurrence(12, 43)),
            (72.5, 80.5, 77.5, 72.4, 72.0, 66.0, 66.3, 72.0),
        ),
        (
            humidity,
            "Humidity",
            "%",
            88,
            (58, occurrence(11, 29)),
            (94, occurrence(20, 23)),
            (73, 61, 66, 73, 87, 89, 89, 87),
        ),
    )
    changes = []
    for entity, label, unit, current, low, high, shape in histories:
        # Two samples per hour keep the capture's rolling buckets populated.
        # Separately timestamped extrema retain their exact occurrence times.
        samples = []
        for index in range(48):
            stamp = anchor - timedelta(minutes=1435 - index * 30)
            segment, fraction = divmod(index * (len(shape) - 1), 48)
            start, end = shape[segment : segment + 2]
            value = start + (end - start) * fraction / 48
            # Distinguish repeats on plateaus so HA records each sample.
            samples.append((round(value, 2) + (index + 1) / 10000, stamp))
        recorded = sorted([*samples, low, high], key=lambda sample: sample[1])
        for value, _ in recorded:
            await qa.state(entity, value, label, unit)
        await qa.state(entity, current, label, unit)
        changes.append(
            (
                entity,
                [value for value, _ in recorded],
                [stamp for _, stamp in recorded],
                current,
            )
        )
    async with asyncio.timeout(10):
        while not await asyncio.to_thread(backdate_fixture_states, database, changes):
            await asyncio.sleep(0.15)
    await qa.create(
        "004",
        'Mobile sensor history. name="Jeremy" room="Living Room" '
        f"temperature={temperature} humidity={humidity} weather={sky} dimmer={dimmer} sconce={sconce}",
        [humidity, temperature, sky, dimmer, sconce],
    )
    qa.evidence["captureAt"] = "2026-08-31T08:51:00+08:00"
    qa.evidence["captureHeight"] = 1280
    for entity, _, unit, current, low, high, _ in histories:
        assert qa.snapshot["values"][qa.binding(entity)]["value"] == current
        result = await qa.history(
            qa.binding(entity, "history"),
            lambda result, low=low, high=high: (
                result["extrema"].get("min", {}).get("value") == low[0]
                and result["extrema"].get("max", {}).get("value") == high[0]
            ),
        )
        assert result["unit"] == unit
        for key, (_, stamp) in (("min", low), ("max", high)):
            assert datetime.fromisoformat(result["extrema"][key]["time"]) == stamp
        assert len(result["points"]) == 24
        assert all(point["value"] is not None for point in result["points"])
    assert qa.snapshot["values"][qa.binding(sconce, field="power")]["value"] is False
    await qa.invoke(dimmer, "set_brightness", 18)
    await qa.update(qa.binding(dimmer, field="brightness"), 18)
    await qa.invoke(dimmer, "set_power", False)
    await qa.update(qa.binding(dimmer, field="power"), False)
    await qa.invoke(dimmer, "set_brightness", 10)
    updates = await qa.update(qa.binding(dimmer, field="brightness"), 10)
    assert qa.binding(sconce, field="power") not in updates
    await qa.invoke(dimmer, "set_brightness", 0)
    changes = await qa.update(qa.binding(dimmer, field="power"), False)
    assert qa.binding(sconce, field="power") not in changes
    await qa.invoke(dimmer, "set_brightness", 10)
    await qa.update(qa.binding(dimmer, field="brightness"), 10)
    await qa.invoke(sconce, "set_power", True)
    updates = await qa.update(qa.binding(sconce, field="power"), True)
    assert qa.binding(dimmer, field="brightness") not in updates
    await qa.invoke(sconce, "set_power", False)
    await qa.update(qa.binding(sconce, field="power"), False)
    for current in (73.2, 72.1):
        await qa.state(temperature, current, "Backyard", "°F")
        updated = await qa.update(qa.binding(temperature), current)
        assert qa.binding(humidity) not in updated
    cases.append(
        await qa.finish(
            "Backyard 72.1°F and humidity 88% from independent live bindings",
            "Two 24-bucket continuous Recorder histories with exact reference extrema and occurrence times",
            "Brightness resumes at 10% from off without changing the adjacent sconce",
        )
    )

    weather, player = "weather.wide_weather_outlook", "media_player.wide_player"
    hallway, garden, scene = (
        "input_boolean.wide_hallway",
        "input_boolean.wide_garden",
        "scene.good_morning",
    )
    readings = {
        "temperature": (16, "°C"),
        "bathroom": (51, "%"),
        "living_temp": (20, "°C"),
        "living_humidity": (47, "%"),
        "kitchen_temp": (19.8, "°C"),
        "kitchen_humidity": (48, "%"),
        "bedroom_temp": (19.9, "°C"),
        "bedroom_humidity": (45, "%"),
    }
    slots = {key: "sensor.ref_wide_" + key for key in readings}
    for key, (number, unit) in readings.items():
        await qa.state(slots[key], number, key, unit)
    scope = [weather, player, hallway, garden, scene, *slots.values()]
    await qa.create(
        "005",
        'Wide weather and rooms. intro=true name="Alex" weather_photo="Cloud backdrop" '
        'living_photo="Room photo" kitchen_photo="Kitchen photo" bedroom_photo="Bedroom photo" '
        f"weather={weather} player={player} hallway={hallway} garden={garden} scene={scene} "
        + " ".join(f"{role}={entity}" for role, entity in slots.items()),
        scope,
        ["Cloud backdrop", "Room photo", "Kitchen photo", "Bedroom photo"],
    )
    qa.evidence["captureAt"] = "2026-08-27T10:00:00+08:00"
    qa.evidence["captureHeight"] = 1280
    for period, entity, field, index in (
        ("hourly", "input_number.wide_hour_four", "value", 4),
        ("daily", "input_number.wide_daily_low", "low", 0),
    ):
        key = qa.binding(weather, "forecast", "condition", period)
        result = await qa.history(key, lambda series: series["status"] == "ready")
        assert result["timeZone"] == "Asia/Taipei"
        before = result["points"]
        initial = before[index][field]
        for target in (initial + 1, initial):
            await qa.service("input_number", "set_value", entity, value=target)
            result = await qa.history(
                key,
                lambda series, target=target, index=index, field=field: (
                    series["points"][index][field] == target
                ),
            )
            after = result["points"]
            assert [point["time"] for point in after] == [
                point["time"] for point in before
            ]
            assert [
                i
                for i, (old, new) in enumerate(zip(before, after, strict=True))
                if old != new
            ] == ([] if target == initial else [index])
    await qa.invoke(hallway, "set_switch_power", True)
    changes = await qa.update(qa.binding(hallway, field="active"), True)
    assert qa.binding(garden, field="active") not in changes
    await qa.invoke(hallway, "set_switch_power", False)
    await qa.update(qa.binding(hallway, field="active"), False)
    await qa.invoke(scene, "activate_scene", None)
    await qa.update(qa.binding(hallway, field="active"), True)
    await qa.invoke(hallway, "set_switch_power", False)
    await qa.update(qa.binding(hallway, field="active"), False)
    await qa.invoke(player, "play_media", None)
    await qa.update(qa.binding(player, field="state"), "playing")
    await qa.invoke(player, "set_volume", 53)
    await qa.update(qa.binding(player, field="volume"), 53)
    await qa.invoke(player, "set_volume", 40)
    await qa.update(qa.binding(player, field="volume"), 40)
    await qa.invoke(player, "pause_media", None)
    await qa.update(qa.binding(player, field="state"), "paused")
    for value in (21.4, 19.8):
        await qa.state(slots["kitchen_temp"], value, "kitchen_temp", "°C")
        changes = await qa.update(qa.binding(slots["kitchen_temp"]), value)
        assert qa.binding(slots["living_temp"]) not in changes
    cases.append(
        await qa.finish(
            "Four revision-scoped photos and three independent room readout pairs",
            "Nine hourly positions and four local daily ranges change independently",
            "Approved scene, Hallway light and media controls update their intended HA devices",
        )
    )

    kitchen, bedroom, charge = "fan.kitchen_fan", "fan.bedroom_fan", "sensor.ev_charge"
    roles = {
        "weather": "weather.kiosk_sky",
        "resident1": "input_boolean.kiosk_resident1",
        "resident2": "input_boolean.kiosk_resident2",
        "light1": "input_boolean.kiosk_lamp1",
        "ambient": "input_boolean.kiosk_ambient",
        "window": "binary_sensor.kiosk_window",
        "balcony": "binary_sensor.kiosk_balcony",
        "player": "media_player.sculpted_player",
        "vacuum": "vacuum.fixture_vacuum",
        "charge": charge,
        "entry": "binary_sensor.kiosk_entry",
        "night": "input_boolean.kiosk_night",
        "guest": "input_boolean.kiosk_guest",
        "camera": "camera.kiosk",
        "calendar": "calendar.kiosk",
        "bath": "input_boolean.kiosk_bath",
        "other_light": "input_boolean.kiosk_other_light",
        "fan1": kitchen,
        "fan2": bedroom,
        **{
            "place_" + role: "input_boolean.kiosk_" + role
            for role in ("sleep", "children", "wc", "hall", "storage", "kitchen")
        },
    }
    for role, amount, unit in (
        ("outside", 24.8, "°C"),
        ("room_temp", 26.18, "°C"),
        ("room_lights", 4, None),
        ("room_power", 4, None),
        ("room_music", 0, None),
        ("other_temp", 26.7, "°C"),
        ("living_temp", 26.18, "°C"),
        ("bath_temp", 25.6, "°C"),
        ("wallbox", 5.10, "kW"),
        ("remaining", 9, "min"),
        ("secondary_charge", 78.6, "%"),
    ):
        roles[role] = "sensor.ref_kiosk_" + role
        await qa.state(roles[role], amount, role, unit)
    for role, label in (
        ("window", "Küchenfenster"),
        ("balcony", "Balkon"),
        ("entry", "Eingangstür"),
    ):
        await qa.state(roles[role], "off", label)
    await qa.post(
        "/api/states/calendar.kiosk",
        json={
            "state": "off",
            "attributes": {
                "friendly_name": "Kalender",
                "message": "Kalender anzeigen",
                "start_time": "2026-09-01T00:00:00+08:00",
                "all_day": True,
            },
        },
    )
    await qa.service("input_boolean", "turn_on", "input_boolean.fan_available")
    await qa.service(
        "input_number", "set_value", "input_number.kitchen_speed", value=10
    )
    await qa.service("input_number", "set_value", "input_number.ev_charge", value=61)
    photos = {
        "room_photo": "Room photo",
        "media_photo": "Kiosk TV",
        "vacuum_photo": "Kiosk vacuum",
        "ev_photo": "Kiosk cars",
        "lamp_photo": "Kiosk bulb",
        "fan_photo": "Kiosk fan",
        "camera_photo": "Kiosk camera",
    }
    await qa.create(
        "006",
        "Room and EV kiosk with weather, Wallbox and German room controls. charge_time=21:11 "
        + " ".join(f"{role}={entity}" for role, entity in roles.items())
        + " "
        + " ".join(f'{role}="{label}"' for role, label in photos.items()),
        list(roles.values()),
        list(photos.values()),
    )
    qa.evidence["captureAt"] = "2026-09-01T21:02:42+08:00"
    qa.evidence["captureHeight"] = 800
    for fan, other, requested, original in (
        (kitchen, bedroom, 42, 10),
        (bedroom, kitchen, 32, 30),
    ):
        for speed in (requested, original):
            await qa.invoke(fan, "set_speed", speed)
            changes = await qa.update(qa.binding(fan, field="speed"), speed)
            assert qa.binding(other, field="speed") not in changes
    aid = next(
        key
        for key, action in qa.doc["actions"].items()
        if action["entityId"] == kitchen and action["operation"] == "set_speed"
    )
    step = {**qa.context, "actionId": aid}
    await viewer.request(
        "urdash/actions/step", **step, direction="up", error="not_found"
    )
    ref = qa.binding(kitchen, field="speed")
    for direction, percent in (("up", 11), ("up", 12), ("down", 11), ("down", 10)):
        assert await owner.request(
            "urdash/actions/step", **step, direction=direction
        ) == {
            "status": "accepted",
            "value": percent,
        }
        changes = await qa.update(ref, percent)
        assert qa.binding(bedroom, field="speed") not in changes
    lamp, bath = roles["other_light"], roles["bath"]
    for desired in (True, False):
        await qa.invoke(lamp, "set_switch_power", desired)
        changes = await qa.update(qa.binding(lamp, field="active"), desired)
        assert qa.binding(bath, field="active") not in changes
    for desired in (True, False):
        sleeping = roles["place_sleep"]
        await qa.invoke(sleeping, "set_switch_power", desired)
        changes = await qa.update(qa.binding(sleeping, field="active"), desired)
        assert qa.binding(lamp, field="active") not in changes
    await qa.service("input_number", "set_value", "input_number.ev_charge", value=76)
    await qa.update(qa.binding(charge), 76)
    for role, field in (("camera", "camera_state"), ("calendar", "calendar_event")):
        ref = qa.binding(roles[role], field=field)
        assert await owner.request(
            "urdash/dashboard/details", **qa.context, preview=False, bindingId=ref
        ) == {"entityId": roles[role]}
        await viewer.request(
            "urdash/dashboard/details",
            **qa.context,
            preview=False,
            bindingId=ref,
            error="not_found",
        )
    cases.append(
        await qa.finish(
            "Two separately updated fan targets and isolated room-light action",
            "Live Wallbox 61% → 76% and independent German room readings",
            "Authorized camera and calendar details, both forbidden for restricted viewer",
            "Seven revision-scoped still images available to preview and publication",
        )
    )

    envelope = ZoneInfo("Asia/Taipei")
    archive = datetime.now(envelope).date() - timedelta(days=1)
    slots = {
        "weather": "weather.overview_sky",
        "home": "input_boolean.overview_home",
        "all_lights": "scene.overview_all_lights",
        "good_night": "scene.overview_good_night",
        "home_mode": "input_boolean.overview_mode",
        "guest": "input_boolean.overview_guest",
        "movie": "input_boolean.overview_movie",
        "night": "input_boolean.overview_night",
        "heating": "input_boolean.overview_heating",
        "washer": "input_boolean.overview_washer",
        "price_mode": "input_boolean.overview_price_mode",
        "presence": "input_boolean.overview_presence",
        "contact": "binary_sensor.overview_kitchen_window",
        "player": "media_player.overview_music",
        "bedroom_note": "input_boolean.overview_bedroom_lights",
        "guest_room_note": "input_boolean.overview_guest_tv",
        **{f"lights{i}": f"input_boolean.overview_light{i}" for i in range(1, 8)},
    }
    for role, amount, unit in (
        ("outside", 22, "°C"),
        ("high", 23, "°C"),
        ("low", 15, "°C"),
        ("price", 1.63, "NOK/kWh"),
        ("living_lights", 5, None),
        ("hallway_lights", 2, None),
        ("living_temp", 22.3, "°C"),
        ("living_humidity", 55.0, "%"),
        ("kitchen_temp", 22.8, "°C"),
        ("kitchen_humidity", 49.2, "%"),
        ("bedroom_temp", 21.5, "°C"),
        ("bedroom_humidity", 54.7, "%"),
        ("hallway_temp", 22.3, "°C"),
        ("hallway_humidity", 54.2, "%"),
        ("bath_temp", 24.3, "°C"),
        ("bath_humidity", 46.7, "%"),
        ("guest_room_temp", 21.6, "°C"),
        ("guest_room_humidity", 56.3, "%"),
    ):
        slots[role] = "sensor.ref_dark_" + role
        await qa.state(slots[role], amount, role, unit)
    await qa.post(
        "/api/states/media_player.overview_music",
        json={
            "state": "playing",
            "attributes": {
                "friendly_name": "Bathroom speaker",
                "media_title": "Ex-Factor",
                "media_artist": "Lauryn Hill",
            },
        },
    )
    price = slots["price"]
    hours = [datetime.combine(archive, time(hour), envelope) for hour in range(24)]
    prices = [
        1.35,
        1.05,
        0.83,
        0.76,
        0.85,
        1.05,
        1.8,
        2.33,
        2.62,
        1.47,
        0.85,
        0.55,
        0.45,
        0.52,
        0.55,
        0.62,
        0.9,
        1.31,
        1.6,
        1.83,
        1.84,
        1.76,
        1.45,
        1.35,
    ]
    await qa.stats(price, "NOK/kWh", zip(hours, prices, strict=True))
    await qa.create(
        "007",
        'Dark home overview. name="Jayday" price_previous_day=true price_title="Today\'s Electricity" '
        + " ".join(f"{role}={entity}" for role, entity in slots.items()),
        list(slots.values()),
    )
    qa.evidence["captureAt"] = datetime.combine(archive, time(15), envelope).isoformat()
    qa.evidence["captureHeight"] = 800
    qa.evidence["captureHeightTolerance"] = 20
    price_key = qa.binding(price, "history")
    qa.evidence["beforeThreshold"] = await qa.history(
        price_key, lambda result: values(result) == prices
    )
    await qa.stats(price, "NOK/kWh", [(hours[9], 2.24)])
    changed = prices.copy()
    changed[9] = 2.24
    qa.evidence["afterThreshold"] = await qa.history(
        price_key, lambda result: values(result) == changed
    )
    await qa.stats(price, "NOK/kWh", [(hours[9], prices[9])])
    await qa.history(price_key, lambda result: values(result) == prices)
    away = qa.binding(slots["guest_room_temp"])
    for operation, opened in (("turn_off", False), ("turn_on", True)):
        await qa.service("input_boolean", operation, "input_boolean.overview_window")
        changes = await qa.update(qa.binding(slots["contact"], field="active"), opened)
        assert away not in changes and changes["dark_open"]["value"] == int(opened)
    for mode in (True, False):
        await qa.invoke(slots["guest"], "set_switch_power", mode)
        await qa.update(qa.binding(slots["guest"], field="active"), mode)
    cases.append(
        await qa.finish(
            "24 archived local-day hourly points; 1.47 → 2.24 changes one bar and peak color",
            "Kitchen tile and Security follow the same contact; other rooms retain readings",
            "Guest Mode writes to its own fixture and live music and climate remain scoped",
        )
    )

    slots = {}
    for role, value, label, unit in (
        ("supply", 33.2, "Vorlauf", "°C"),
        ("return_temp", 30.7, "Rücklauf", "°C"),
        ("hot_water", 39.9, "Warmwasser", "°C"),
        ("oil_percent", 36, "Ölfüllstand", "%"),
        ("oil_liters", 2182, "Ölvolumen", "L"),
        ("oil_level", 547, "Tankniveau", "mm"),
        ("oil_tank1", 532, "Tank 1", "mm"),
        ("oil_tank2", 559, "Tank 2", "mm"),
        ("oil_tank3", 550, "Tank 3", "mm"),
        ("oil_price", 123.3, "Heizölpreis", "ct/l"),
        ("oil_year", 593, "Heizölverbrauch", "L"),
        ("humidity", 64, "Luftfeuchte", "%"),
        ("power", 2, "Momentanleistung", "W"),
        ("heating_energy", 93.16, "Heizung", "kWh"),
        ("light_energy", 0.81, "Licht", "kWh"),
        ("battery_burner", 86, "Brenner Batterie", "%"),
        ("battery_pump", 72, "Pumpenstand Batterie", "%"),
        ("battery_circuit", 85, "Heizkreis Batterie", "%"),
        ("battery_hot_water", 89, "Warmwasser Batterie", "%"),
        ("battery_water", 84, "Wassersensor Batterie", "%"),
        ("battery_thermostat", 94, "Thermostat Batterie", "%"),
        ("water_percent", 64, "Wasserfüllstand", "%"),
        ("water_year", 34008, "Jahresverbrauch", "m³"),
        ("water_day", 18, "Tagesverbrauch", "L"),
        ("water_temp", 25.1, "Kaltwasser", "°C"),
        ("ignitions", 0, "Zündungen", None),
        ("device_battery", 88, "Geräteakku", "%"),
    ):
        slots[role] = entity = "sensor.ref_util_" + role
        await qa.state(entity, value, label, unit)
    for role, value, label in (
        ("heating_active", "off", "Zentralheizung"),
        ("oil_normal", "on", "Ölstand"),
        ("warm", "on", "Tankraum"),
        ("burner", "off", "Brenner"),
        ("water_sensor", "off", "Wassersensor"),
        ("resident_one", "on", "Frank"),
        ("resident_two", "off", "Nicole"),
    ):
        slots[role] = entity = "binary_sensor.ref_util_" + role
        await qa.state(entity, value, label)

    vacuum = "vacuum.fixture_vacuum"
    emergency = "light.fixture_emergency_switch"
    pump = "input_boolean.utilities_pump"
    slots.update(
        pump=pump,
        light=LAMP,
        circuit="input_boolean.utilities_circuit",
        emergency=emergency,
        vacuum=vacuum,
        hall_light=RELAY,
    )
    await qa.service("light", "turn_off", LAMP)
    await qa.create(
        "008",
        'Heating and utilities board. meter_year=2026 resident_one_name="Frank" resident_two_name="Nicole" '
        + " ".join(f"{role}={entity}" for role, entity in slots.items()),
        list(slots.values()),
    )
    qa.evidence["captureAt"] = datetime(
        2026, 5, 30, 7, 56, tzinfo=ZoneInfo("Asia/Taipei")
    ).isoformat()
    qa.evidence["captureHeight"] = 889
    oil = slots["oil_percent"]
    for level in (60, 36):
        await qa.state(oil, level, "Ölfüllstand", "%")
        await qa.update(qa.binding(oil), level)
    annual = qa.snapshot["values"][qa.binding(slots["water_year"])]
    daily = qa.snapshot["values"][qa.binding(slots["water_day"])]
    assert (annual["value"], annual["unit"]) == (34008, "m³")
    assert (daily["value"], daily["unit"]) == (18, "L")
    qa.evidence["oilBinding"] = qa.binding(oil)
    qa.evidence["batteryBinding"] = qa.binding(slots["battery_burner"])
    qa.evidence["pumpBinding"] = qa.binding(pump, field="active")
    for mode in (True, False):
        await qa.invoke(LAMP, "set_power", mode)
        changes = await qa.update(qa.binding(LAMP, field="power"), mode)
        assert qa.evidence["pumpBinding"] not in changes
        await qa.invoke(pump, "set_switch_power", mode)
        changes = await qa.update(qa.evidence["pumpBinding"], mode)
        assert qa.binding(LAMP, field="power") not in changes
    emergency_key = qa.binding(emergency, field="power")
    qa.evidence["emergencyBinding"] = emergency_key
    assert qa.snapshot["values"][emergency_key]["value"] is True
    for mode in (False, True):
        await qa.invoke(emergency, "set_power", mode)
        await qa.update(emergency_key, mode)
    await qa.invoke(vacuum, "start_vacuum", None, error="confirmation_required")
    command = {
        **qa.context,
        "input": None,
        "actionId": next(
            key
            for key, action in qa.doc["actions"].items()
            if action["operation"] == "start_vacuum"
        ),
    }
    ticket = (await owner.request("urdash/actions/prepare", **command))["confirmation"]
    await qa.service("input_boolean", "turn_on", "input_boolean.vacuum_fault")
    await qa.invoke(vacuum, "start_vacuum", None, confirmation=ticket)
    # TemplateVacuum can acknowledge its service while its configured motor script fails.
    async with session.get(
        url + "/api/states/input_boolean.vacuum_running", headers=headers
    ) as response:
        assert (await response.json())["state"] == "off"
    await qa.invoke(
        vacuum, "start_vacuum", None, confirmation=ticket, error="confirmation_required"
    )
    ticket = (await owner.request("urdash/actions/prepare", **command))["confirmation"]
    await qa.service("input_boolean", "turn_off", "input_boolean.vacuum_available")
    async with asyncio.timeout(8):
        while True:
            event = await owner.event(None)
            if (
                event["values"].get(qa.binding(vacuum, field="state"), {}).get("status")
                == "unavailable"
            ):
                break
    await qa.invoke(
        vacuum,
        "start_vacuum",
        None,
        confirmation=ticket,
        error="capability_unavailable",
    )
    await qa.service("input_boolean", "turn_off", "input_boolean.vacuum_fault")
    await qa.service("input_boolean", "turn_on", "input_boolean.vacuum_available")
    await qa.update(qa.binding(vacuum, field="state"), "docked")
    ticket = (await owner.request("urdash/actions/prepare", **command))["confirmation"]
    await qa.invoke(vacuum, "start_vacuum", None, confirmation=ticket)
    await qa.update(qa.binding(vacuum, field="state"), "cleaning")
    await qa.invoke(vacuum, "pause_vacuum", None)
    await qa.invoke(vacuum, "dock_vacuum", None)
    cases.append(
        await qa.finish(
            "German clock rail, three independently bound heating temperatures and six battery rows",
            "Oil 36→60→36 updates both fills, separate 34.008 m³ and 18 L water readings",
            "Light and pump commands update their own targets, emergency has independent off state",
            "Confirmation required, failure, single-use and successful vacuum",
        )
    )

    active = []
    for _ in range(8):
        await owner.request("urdash/dashboard/subscribe", **qa.project, preview=False)
        active.append(owner.mid)
        await owner.event("snapshot")
    await owner.request(
        "urdash/dashboard/subscribe",
        **qa.project,
        preview=False,
        error="subscription_limit",
    )
    for subscription in active:
        await owner.request("unsubscribe_events", subscription=subscription)
    await owner.request("urdash/dashboard/subscribe", **qa.project, preview=False)
    await owner.request("unsubscribe_events", subscription=owner.mid)
    update_wait = [wait for item in cases for wait in item.get("updateWaitMs", [])]
    out = evidence_dir or ROOT / ".cache/m3-references"
    fixture_hash = sha256((ROOT / "tests/ha/configuration.yaml").read_bytes())
    if approved_photos:
        if evidence_dir is None:
            out /= "approved-photo-capture"
        for label, data in approved_photos.items():
            fixture_hash.update(PHOTO_FILES[label].encode())
            fixture_hash.update(sha256(data).digest())
    out.mkdir(parents=True, exist_ok=True)
    package_hash = sha256((ROOT / "dist/urdash.zip").read_bytes()).hexdigest()
    report = {
        "package": package_hash,
        "fixture": fixture_hash.hexdigest(),
        "adapter": "deterministic",
        "successful": len(cases),
        "attempts": 8,
        "repairs": 0,
        "activeSubscriptionsVerified": len(active),
        "updateSamples": len(update_wait),
        "medianUpdateWaitMs": round(median(update_wait), 3),
        "maxUpdateWaitMs": max(update_wait),
        "medianGenerationMs": round(median(item["generationMs"] for item in cases), 1),
        "maxGenerationMs": max(item["generationMs"] for item in cases),
        "cases": cases,
    }
    evidence = out / "evidence.json"
    evidence.write_text(json.dumps(report, ensure_ascii=False, indent=2))
    dom = await asyncio.create_subprocess_exec(
        "node", str(ROOT / "tests/ha_reference_dom.js"), str(evidence), cwd=ROOT
    )
    assert await dom.wait() == 0
    for item in cases:
        print(
            "M3 reference", item["case"], "PASS", "; ".join(item["checks"]), flush=True
        )
    print(
        "M3 performance",
        json.dumps({key: value for key, value in report.items() if key != "cases"}),
        flush=True,
    )
    return evidence
