"""Compile bounded composition choices over existing, authorized cards."""

import re

from .contract import CONTRACT, record, require
from .dashboard_theme import PRESET_FLAGS
from .derived import binding_type

STATUS_FIELDS = {"condition", "state", "hvac_mode", "camera_state"}
FEATURES = ("chart", "seriesDay")

MEDIA_FIELDS = ("media_title", "media_position", "media_duration", "state", "volume")
MEDIA_ACTIONS = (
    "play_media",
    "pause_media",
    "previous_track",
    "next_track",
    "set_volume",
)


def media_groups(children, bindings, actions):
    """Return node roles for one player at a time, without publishing entity IDs."""
    groups = {}
    for node in children:
        binding = bindings.get(node.get("bindingId"), {})
        action = actions.get(node.get("actionId"), {})
        target = action or binding
        entity = target.get("entityId", "")
        if not entity.startswith("media_player."):
            continue
        role = (
            action.get("operation")
            if action
            else binding.get("field")
            if binding.get("source") == "entity"
            else None
        )
        if role == "seek_media":
            role = "media_position"
        if role in (*MEDIA_FIELDS, *MEDIA_ACTIONS):
            groups.setdefault(entity, {}).setdefault(role, node["id"])
    return [
        roles
        for roles in groups.values()
        if len(roles) > 1
        and any(role in roles for role in ("media_title", *MEDIA_ACTIONS))
    ]


def control_groups(children, actions):
    groups = {}
    for node in children:
        action = actions.get(node.get("actionId"))
        if action and not action["entityId"].startswith("media_player."):
            groups.setdefault(action["entityId"], []).append(node["id"])
    return [members for members in groups.values() if len(members) > 1]


LAYOUTS = {
    "console": (
        "科技風|科技感|command deck|tech dashboard",
        "clock stage and control deck",
    ),
    "counter": (
        "北歐|北欧|scandinavian|nordic kitchen",
        "worktop metrics, checklist and history",
    ),
    "trends": (
        "能源監控|能源监控|energy monitor|analytics report",
        "chart report and KPI strip",
    ),
    "rest": (
        "臥室睡眠|卧室睡眠|深藍夜色|bedtime dashboard|sleep dashboard",
        "centered nighttime controls",
    ),
    "waterline": (
        "水藍色|水蓝色|aqua bathroom|bathroom dashboard",
        "water readings and side controls",
    ),
    "watch": (
        "玄關安防|玄关安防|深灰紅色警示|entry security|security console",
        "incident list and response controls",
    ),
    "mosaic": ("兒童房|儿童房|貼紙拼貼|kids room|playroom", "playful staggered mosaic"),
    "desk": (
        "辦公室專注|办公室专注|簡潔白灰|focus workspace|office dashboard",
        "compact agenda desk",
    ),
    "garden": (
        "花園灌溉|花园灌溉|綠色自然風|garden irrigation|garden dashboard",
        "irrigation summary and full forecast",
    ),
    "rooms": ("全屋總覽|全屋总览|whole.home|house overview", "glass home overview"),
}
SCENE_PROTOTYPES = {
    "console": ("instrument-deck", "living-ribbon"),
    "counter": ("paper-worktop", "pantry-index"),
    "trends": ("energy-report", "meter-wall"),
    "rest": ("night-retreat", "night-retreat"),
    "waterline": ("water-stations", "water-stations"),
    "watch": ("security-wall", "security-wall"),
    "mosaic": ("sticker-collage", "storybook"),
    "desk": ("agenda-desk", "agenda-desk"),
    "garden": ("garden-journal", "garden-journal"),
    "rooms": ("room-atlas", "room-atlas"),
}
PROTOTYPES = {name for variants in SCENE_PROTOTYPES.values() for name in variants}


def composition_prototype(brief, layout, presentation):
    if presentation.get("defaults") != "content-fit" or presentation.get("reference"):
        return None
    explicit = re.search(r"dashboard_prototype=([a-z-]+)", brief, re.IGNORECASE)
    if explicit and explicit[1].casefold() in PROTOTYPES:
        return explicit[1].casefold()
    variants = SCENE_PROTOTYPES.get(layout, SCENE_PROTOTYPES["console"])
    return variants[presentation.get("rhythm") == "summary"]


VISUAL_DIRECTIONS = CONTRACT["visualDirections"]
VISUAL_FIELDS = ("motif", "shape", "type", "surface")


def visual_direction(brief, prototype):
    choice = re.search(r"dashboard_art=([a-z-]+)", brief, re.IGNORECASE)
    preset = choice[1].casefold() if choice else prototype
    return VISUAL_DIRECTIONS.get(preset, VISUAL_DIRECTIONS[prototype]).copy()


def validate_visual(art, path):
    record(art, path, VISUAL_FIELDS, ("motion", "anchor", "intensity"))
    for key, options in (
        ("anchor", ("lead", "section")),
        ("intensity", ("expressive", "restrained")),
    ):
        if key in art:
            require(
                art[key] in options,
                f"{path}.{key}",
                "Expected a supported visual option",
            )
    for name in VISUAL_FIELDS:
        require(
            isinstance(art[name], str)
            and any(art[name] == preset[name] for preset in VISUAL_DIRECTIONS.values()),
            f"{path}.{name}",
            "Expected a registered visual option",
        )
    require(
        "motion" not in art
        or isinstance(art["motion"], bool)
        and (not art["motion"] or art["motif"] == "soundwave"),
        f"{path}.motion",
        "Motion is supported only by the soundwave motif",
    )


OPEN_LIST = re.compile(
    r"門窗開啟清單|门窗开启清单|開啟的門窗清單|open (?:door and window|contact)s? list",
    re.IGNORECASE,
)
SEPARATE_VIEWS = re.compile(
    r"分頁|分开|分開|雙視圖|双视图|多頁|\btwo views\b|\bseparate views\b", re.IGNORECASE
)


def layout_hint(brief):
    named = re.search(r"\bdashboard_layout=([a-z]+)", brief, re.IGNORECASE)
    if named and named[1].casefold() in LAYOUTS:
        return named[1].casefold()
    # A whole-house dashboard may mention security, energy, or other subareas.
    if re.search(LAYOUTS["rooms"][0], brief, re.IGNORECASE):
        return "rooms"
    return next(
        (
            name
            for name, (cue, _) in LAYOUTS.items()
            if re.search(cue, brief, re.IGNORECASE)
        ),
        None,
    )


def opening_candidates(children, bindings, catalog):
    openings = []
    for node in children:
        binding = bindings.get(node.get("bindingId"), {})
        entity = binding.get("entityId")
        if (
            node["type"] == "value"
            and binding.get("source") == "entity"
            and binding.get("field") == "active"
            and catalog.get(entity, {}).get("openingSensor")
        ):
            openings.append(node["id"])
    return openings


def composable(view, theme):
    root = view["root"]
    return (
        "presentation" in theme
        and not any(theme.get(flag) for flag in PRESET_FLAGS)
        and root["type"] in ("grid", "stack")
        and not root.get("appearance")
        and not root.get("backdrop")
    )


def candidates(children, bindings):
    eligible = {"heroId": [], "featureId": [], "statusIds": []}
    for card in children:
        card_id, kind = card["id"], card["type"]
        binding = bindings.get(card.get("bindingId"))
        scalar = binding_type(binding) if kind == "value" and binding else None
        if (
            kind in ("meter", "periodUsage")
            or scalar == "number"
            or (kind == "clock" and card["display"] in ("time", "greeting"))
        ):
            eligible["heroId"].append(card_id)
        if kind in FEATURES:
            eligible["featureId"].append(card_id)
        if scalar in ("number", "boolean") or (
            kind == "value" and binding and binding.get("field") in STATUS_FIELDS
        ):
            eligible["statusIds"].append(card_id)
    return eligible


def weather_readings(children, bindings):
    groups = {}
    fields = ("condition", "current_temperature")
    for node in children:
        if node["type"] != "value":
            continue
        binding = bindings[node["bindingId"]]
        entity = binding.get("entityId", "")
        field = binding.get("field")
        if (
            binding.get("source") == "entity"
            and entity.startswith("weather.")
            and field in fields
        ):
            groups.setdefault(entity, {}).setdefault(field, node["id"])
    if not groups:
        return []
    group = groups[min(groups, key=lambda entity: (-len(groups[entity]), entity))]
    return [group[field] for field in fields if field in group]


def room_readings(children, bindings, catalog):
    rooms = []
    for node in children:
        if node["type"] != "value":
            continue
        binding = bindings[node["bindingId"]]
        capability = catalog.get(binding.get("entityId"), {})
        if capability.get("area") or (
            binding.get("field") in ("value", "current_temperature", "humidity")
            and (
                capability.get("deviceClass") in ("temperature", "humidity")
                or capability.get("unit") in ("°C", "°F")
                or binding.get("field") in ("current_temperature", "humidity")
            )
        ):
            rooms.append(node["id"])
    return rooms


def apply_composition(
    view, theme, bindings, choice=None, *, brief="", catalog=None, design=None
):
    if not composable(view, theme):
        return
    choice = choice or {}
    children = view["root"]["children"]
    eligible = candidates(children, bindings)
    presentation = theme["presentation"]
    reference = presentation.get("reference", {})
    layout = layout_hint(brief) or choice.get("layout")
    prototype = (
        None
        if view.get("weather")
        else composition_prototype(brief, layout, presentation)
    )
    if design:
        prototype = design["prototype"]
    bands = reference.get("arrangement") == "bands"
    weather = (
        weather_readings(children, bindings)
        if bands and reference.get("leadContent") == "live"
        else []
    )
    rooms = (
        room_readings(children, bindings, catalog or {})
        if bands or prototype == "room-atlas"
        else []
    )
    if prototype == "room-atlas":
        weather_keys = set(weather_readings(children, bindings))
        rooms = [key for key in rooms if key not in weather_keys]
    rooms = [key for key in rooms if key not in weather]
    if rooms or weather:
        for role in ("heroId", "statusIds"):
            eligible[role] = [
                key for key in eligible[role] if key not in rooms and key not in weather
            ]
    openings = (
        opening_candidates(children, bindings, catalog or {})
        if OPEN_LIST.search(brief)
        else []
    )
    if openings and len(openings) <= 16:
        eligible["statusIds"] = [
            card for card in eligible["statusIds"] if card not in openings
        ]
        rooms = [card for card in rooms if card not in openings]
        layout = layout or "watch"
    else:
        openings = []
    hero = next((card["id"] for card in children if card.get("largeClock")), None)
    if bands and hero is None:
        hero = next(
            (card["id"] for card in children if card.get("display") == "greeting"), None
        )
    elif hero is None:
        options = eligible["heroId"]
        hero = (
            choice.get("heroId")
            if choice.get("heroId") in options
            else next(iter(options), None)
        )
    features = eligible["featureId"]
    feature = next(
        (key for key in ("prompt_history", "prompt_forecast") if key in features), None
    )
    if feature is None:
        feature = (
            choice.get("featureId")
            if choice.get("featureId") in features
            else next(iter(features), None)
        )
    statuses = list(
        dict.fromkeys(
            key
            for key in (*choice.get("statusIds", ()), *eligible["statusIds"])
            if key in eligible["statusIds"] and key != hero
        )
    )[:3]
    if (
        not bands
        and layout == "trends"
        and theme["presentation"].get("finish") == "layered"
    ):
        # The report's comparison metrics belong next to the graph at readable size.
        statuses = []
    visual = (
        {
            name: design[name]
            for name in (*VISUAL_FIELDS, "motion", "anchor", "intensity")
        }
        if design
        else visual_direction(brief, prototype)
        if prototype
        else None
    )
    view["composition"] = {
        **({"layout": layout} if layout in LAYOUTS else {}),
        **({"prototype": prototype, "visual": visual} if prototype else {}),
        **({"openingIds": openings} if openings else {}),
        **({"roomIds": rooms} if rooms else {}),
        **({"leadWeatherIds": weather} if weather else {}),
        **({"heroId": hero} if hero else {}),
        **({"featureId": feature} if feature else {}),
        "statusIds": statuses,
    }


def validate_composition(view, theme, bindings, path, catalog):
    require(composable(view, theme), path, "Expected a plain themed view")
    composition = view["composition"]
    record(
        composition,
        path,
        ("statusIds",),
        (
            "heroId",
            "featureId",
            "layout",
            "prototype",
            "visual",
            "openingIds",
            "roomIds",
            "leadWeatherIds",
            "edition",
        ),
    )
    if "edition" in composition:
        from .page_design import validate_page

        require(
            set(composition) <= {"statusIds", "openingIds", "edition"}
            and not composition["statusIds"],
            path,
            "Conflicting page layouts",
        )
        validate_page(composition["edition"], view, path + ".edition")
    if "layout" in composition:
        require(
            isinstance(composition["layout"], str) and composition["layout"] in LAYOUTS,
            path + ".layout",
            "Unknown dashboard layout",
        )
    if "prototype" in composition:
        require(
            isinstance(composition["prototype"], str)
            and composition["prototype"] in PROTOTYPES
            and theme["presentation"].get("defaults") == "content-fit"
            and not theme["presentation"].get("reference")
            and not view.get("weather"),
            path + ".prototype",
            "Expected a supported generic composition prototype",
        )
    if "visual" in composition:
        require(
            "prototype" in composition,
            path + ".visual",
            "Expected a composition prototype",
        )
        validate_visual(composition["visual"], path + ".visual")
    eligible = candidates(view["root"]["children"], bindings)
    selected = []
    for role in ("heroId", "featureId"):
        if role in composition:
            key = composition[role]
            require(
                key in eligible[role],
                path + "." + role,
                "Expected an eligible card in this view",
            )
            selected.append(key)
    statuses = composition["statusIds"]
    require(
        isinstance(statuses, list)
        and len(statuses) <= 3
        and all(key in eligible["statusIds"] for key in statuses),
        path + ".statusIds",
        "Use up to three eligible status cards in this view",
    )
    selected.extend(statuses)
    if "openingIds" in composition:
        openings = composition["openingIds"]
        allowed = opening_candidates(view["root"]["children"], bindings, catalog)
        require(
            isinstance(openings, list)
            and 0 < len(openings) <= 16
            and all(card in allowed for card in openings),
            path + ".openingIds",
            "Expected approved opening sensor cards",
        )
        selected.extend(openings)
    if "roomIds" in composition:
        rooms = composition["roomIds"]
        readings = {
            node["id"] for node in view["root"]["children"] if node["type"] == "value"
        }
        require(
            (
                theme["presentation"].get("reference", {}).get("arrangement") == "bands"
                or composition.get("prototype") == "room-atlas"
            )
            and isinstance(rooms, list)
            and 0 < len(rooms) <= len(readings)
            and all(isinstance(key, str) and key in readings for key in rooms),
            path + ".roomIds",
            "Expected room readings in a compact composition",
        )
        selected.extend(rooms)
    if "leadWeatherIds" in composition:
        weather = composition["leadWeatherIds"]
        reference = theme["presentation"].get("reference", {})
        require(
            reference.get("arrangement") == "bands"
            and reference.get("leadContent") == "live"
            and isinstance(weather, list)
            and bool(weather)
            and weather == weather_readings(view["root"]["children"], bindings),
            path + ".leadWeatherIds",
            "Expected approved live weather readings",
        )
        selected.extend(weather)
    require(len(selected) == len(set(selected)), path, "Assign each card once")
