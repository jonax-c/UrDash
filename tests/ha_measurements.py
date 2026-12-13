"""Exercise the Phase 2 measurement contracts using the disposable HA test fixture."""

import asyncio
from datetime import UTC, datetime, time, timedelta
from zoneinfo import ZoneInfo


async def verify_measurements(
    owner, viewer, viewer_id, session, url, headers, wait_job
):
    async def state(entity, value, unit, **attributes):
        async with session.post(
            url + "/api/states/" + entity,
            headers=headers,
            json={
                "state": str(value),
                "attributes": {"unit_of_measurement": unit, **attributes},
            },
        ) as response:
            response.raise_for_status()

    counter = "sensor.ref_measurement_counter"
    tariff = "sensor.ref_measurement_tariff"
    level = "sensor.ref_measurement_level"
    scale = "sensor.ref_measurement_scale"
    other = "sensor.ref_measurement_other_tank"
    total = "sensor.ref_measurement_total"
    weather = "weather.fixture_weather"

    await state(counter, 200, "m³", state_class="total_increasing")
    await state(level, 60, "cm")
    await state(scale, 1, "m")
    await state(other, 500, "mm")
    await state(total, 1.2, "m³")

    hour = timedelta(hours=1)
    zone = ZoneInfo("Asia/Taipei")
    now = datetime.now(UTC)
    midnight = datetime.combine(now.astimezone(zone).date(), time.min, tzinfo=zone)
    previous = midnight - timedelta(days=1)
    await owner.request(
        "recorder/import_statistics",
        metadata={
            "has_sum": True,
            "has_mean": False,
            "name": None,
            "source": "recorder",
            "statistic_id": counter,
            "unit_of_measurement": "m³",
        },
        stats=[
            {
                "start": (previous + (index - 1) * hour).isoformat(),
                "state": 100 + index / 100,
                "sum": index / 100,
            }
            for index in range(25)
        ],
    )

    def rows(value):
        return [
            {
                "start": (midnight + offset * hour).isoformat(),
                "end": (midnight + (offset + 1) * hour).isoformat(),
                "value": price,
            }
            for offset, price in ((0, -0.12), (23, value))
        ]

    await state(tariff, 0, "EUR/kWh", raw_today=rows(0.35))
    created = await owner.request(
        "urdash/projects/create",
        title="Phase 2 measurement fixture",
        scope=[counter, tariff, level, scale, other, total, weather],
        brief=f"gauge={level} gauge_scale={scale} usage={counter},previousLocalDay,L,statistics "
        f"tariff={tariff},raw_today daily_series={weather},1,1,value,weather "
        f"tank={level},0:0;600:300;1000:500 tank={other},0:0;1000:1000 "
        f"tank_total={total} annotation_chart={tariff} annotation_at={midnight.isoformat()}",
    )
    project = {"projectId": created["projectId"]}
    job = await wait_job(owner, project, expectedVersion=1)
    assert job["status"] == "completed", job.get("diagnostic")
    rev = {**project, "revisionId": job["revisionId"]}
    async with asyncio.timeout(12):
        while True:
            draft_usage = await owner.request(
                "urdash/dashboard/history",
                **rev,
                preview=True,
                bindingId="period_use_0",
            )
            if draft_usage["status"] == "ready":
                break
            await asyncio.sleep(0.1)

    await owner.request(
        "urdash/publication/publish",
        **rev,
        expectedVersion=2,
        operationId="phase2-measurements",
    )
    usage = await owner.request(
        "urdash/dashboard/history", **rev, preview=False, bindingId="period_use_0"
    )
    assert (
        usage == draft_usage and usage["status"] == "ready" and usage["unit"] == "L"
    ), usage
    assert abs(usage["value"] - 240) < 1e-6 and usage["partial"] is False, usage
    forecast = await owner.request(
        "urdash/dashboard/history", **rev, preview=False, bindingId="daily_items"
    )
    assert forecast["status"] == "ready" and len(forecast["points"]) >= 2

    owner.events.clear()
    await owner.request("urdash/dashboard/subscribe", **project, preview=False)
    subscription = owner.mid
    first = await owner.event("snapshot")
    assert first["values"]["calibrated_volume"]["value"] == 1200
    assert not first["controls"]

    document = (await owner.request("urdash/revisions/get", **rev))["document"]
    scale_ref = next(
        key
        for key, binding in document["bindings"].items()
        if binding.get("entityId") == scale
    )
    assert first["values"][scale_ref]["value"] == 1

    async def verify_update(key, expected=None):
        async with asyncio.timeout(10):
            while True:
                changed = (await owner.event("update"))["values"]
                if key in changed and (
                    expected is None or changed[key].get("value") == expected
                ):
                    return

    await state(scale, 125, "cm")
    await verify_update(scale_ref, 125)
    await state(total, "unavailable", "m³")
    await verify_update("calibrated_volume", 800)

    price = await owner.request(
        "urdash/dashboard/history", **rev, preview=False, bindingId="published_tariff"
    )
    assert price["status"] == "ready" and price["published"], price
    assert price["points"][0]["value"] == -0.12 and price["points"][-1]["value"] == 0.35
    assert price["points"][1]["value"] is None
    await state(tariff, 0, "EUR/kWh", raw_today=rows(0.42))
    await verify_update("published_tariff")
    revised = await owner.request(
        "urdash/dashboard/history", **rev, preview=False, bindingId="published_tariff"
    )
    assert revised["points"][-1]["value"] == 0.42
    await owner.request("unsubscribe_events", subscription=subscription)

    await owner.request(
        "urdash/projects/share", **project, expectedVersion=3, viewers=[viewer_id]
    )
    await owner.request(
        "urdash/projects/share", **project, expectedVersion=4, viewers=[]
    )
    for key in ("period_use_0", "published_tariff", "daily_items"):
        await viewer.request(
            "urdash/dashboard/history",
            **rev,
            preview=False,
            bindingId=key,
            error="not_found",
        )
    print(
        "PASS Phase 2 measurements: Recorder 240 L, tariff edit and gap, daily forecast, live scale and tank fallback, viewer revocation",
        flush=True,
    )
