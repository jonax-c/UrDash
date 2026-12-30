"""Exercise HA's public forecast service and a legacy attribute-only station."""

from datetime import UTC, datetime, timedelta


async def generate_weather(owner, wait_job, entity, brief):
    caps = await owner.request(
        "urdash/capabilities/list", domain="weather", search=entity
    )
    assert entity in caps
    created = await owner.request(
        "urdash/projects/create", title="暮色觀測站", brief=brief, scope=[entity]
    )
    project = {"projectId": created["projectId"]}
    job = await wait_job(owner, project, expectedVersion=1)
    assert job["status"] == "completed", job.get("diagnostic")
    revision = {**project, "revisionId": job["revisionId"]}
    doc = (await owner.request("urdash/revisions/get", **revision))["document"]
    assert {b["entityId"] for b in doc["bindings"].values()} == {entity}
    assert doc["views"][0]["weather"]["details"]
    await owner.request(
        "urdash/publication/publish",
        **revision,
        expectedVersion=2,
        operationId="publish-weather",
    )
    return revision, doc


async def verify_weather(owner, session, url, headers, wait_job):
    entity = "weather.openweathermap"
    revision, doc = await generate_weather(
        owner, wait_job, entity, "暮色天氣卡，顯示每日與逐時預報、降水量和風速。"
    )
    assert {"hourlyId", "forecastId"} <= doc["views"][0]["weather"].keys()
    for period in ("daily", "hourly"):
        binding = next(
            k for k, b in doc["bindings"].items() if b.get("period") == period
        )
        result = await owner.request(
            "urdash/dashboard/history", **revision, bindingId=binding, preview=False
        )
        assert result["status"] == "ready" and result["unit"] == "°C", result
        points = result["points"]
        if period == "daily":
            assert points[0]["condition"] == "partlycloudy" and points[0]["low"] == 19
            assert (
                points[1]["precipitation"] == 12.5
                and points[1]["precipitationProbability"] == 80
            )
            assert points[2]["low"] is None and points[2]["precipitation"] == 0
        else:
            assert len(points) == 6 and points[-1]["condition"] == "clear-night"
    project = {"projectId": revision["projectId"]}
    title_key = "view." + doc["views"][0]["id"] + ".title"
    view = doc["views"][0]
    prefix = f"node.{view['id']}.{view['weather']['temperatureId']}."
    forecast = f"node.{view['id']}.{view['weather']['forecastId']}."
    hourly = f"node.{view['id']}.{view['weather']['hourlyId']}."
    edits = {
        forecast + "rainLabelMode": "icon",
        forecast + "windLabelMode": "both",
        hourly + "windLabelMode": "text",
        prefix + "labelMode": "both",
        title_key: "客廳窗外",
        prefix + "readingLabel": "窗外溫度",
        prefix + "readingIcon": "sun",
        prefix + "readingScale": 115,
        prefix + "readingOffset": {"x": 4, "y": -2},
    }
    edit = dict(
        **project,
        expectedVersion=3,
        baseRevisionId=revision["revisionId"],
        operationId="rename-weather",
        changes=[{"field": k, "value": v, "protect": True} for k, v in edits.items()],
    )
    saved = await owner.request("urdash/revisions/edit", **edit)
    assert saved == await owner.request("urdash/revisions/edit", **edit)
    assert (await owner.request("urdash/projects/get", **project))[
        "published"
    ] == revision["revisionId"]
    edited = await owner.request(
        "urdash/revisions/get", **project, revisionId=saved["revisionId"]
    )
    assert (
        sorted(edited["protected"]) == sorted(edits)
        and edited["parent"] == revision["revisionId"]
    )
    assert edited["document"]["views"][0]["title"] == "客廳窗外"
    assert edited["document"]["views"][0]["weather"] == doc["views"][0]["weather"]
    assert edited["document"]["bindings"] == doc["bindings"]
    await owner.request(
        "urdash/publication/publish",
        **project,
        revisionId=saved["revisionId"],
        expectedVersion=4,
        operationId="renamed-weather",
    )
    updated = await owner.request(
        "urdash/dashboard/history",
        **project,
        revisionId=saved["revisionId"],
        bindingId=binding,
        preview=False,
    )
    assert updated["status"] == "ready" and len(updated["points"]) == 6
    print(
        "PASS manual weather title, draft isolation, replay and live published forecast",
        flush=True,
    )
    legacy = "weather.legacy_station"
    start = datetime.now(UTC).replace(minute=0, second=0, microsecond=0)
    attrs = {
        "temperature": 68,
        "temperature_unit": "°F",
        "wind_speed": 10,
        "wind_speed_unit": "mph",
        "precipitation_unit": "in",
        "forecast": [
            {
                "datetime": (start + timedelta(hours=i * 3)).isoformat(),
                "temperature": 68,
                "wind_speed": 10,
                "precipitation": 0.5,
                "condition": "clear-night",
            }
            for i in range(3)
        ],
    }
    async with session.post(
        url + "/api/states/" + legacy,
        headers=headers,
        json={"state": "clear-night", "attributes": attrs},
    ) as response:
        assert response.status in (200, 201)
    legacy_revision, legacy_doc = await generate_weather(
        owner, wait_job, legacy, "高山天氣卡"
    )
    card = legacy_doc["views"][0]["weather"]
    assert "hourlyId" in card and "forecastId" not in card
    result = await owner.request(
        "urdash/dashboard/history",
        **legacy_revision,
        bindingId="prompt_hourly_series",
        preview=False,
    )
    first = result["points"][0]
    assert (
        len(result["points"]) == 3
        and first["value"] == 20
        and first["precipitation"] == 12.7
    )
    assert abs(first["windSpeed"] - 4.4704) < 0.001 and result["windUnit"] == "m/s"
    print(
        "PASS OpenWeatherMap simulation: approved, generated and published, daily + hourly HA service, 3-hour attributes, missing low and humidity, °F/mph/in → °C/m/s/mm"
    )
    return revision
