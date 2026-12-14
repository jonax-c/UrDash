"""Compile bounded composition choices over existing, authorized cards."""

from .contract import record, require
from .dashboard_theme import PRESET_FLAGS
from .derived import binding_type

STATUS_FIELDS = {"condition", "state", "hvac_mode", "camera_state"}
FEATURES = ("chart", "seriesDay")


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


def apply_composition(view, theme, bindings, choice=None):
    if not composable(view, theme):
        return
    choice = choice or {}
    children = view["root"]["children"]
    eligible = candidates(children, bindings)
    hero = next((card["id"] for card in children if card.get("largeClock")), None)
    if hero is None:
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
    view["composition"] = {
        **({"heroId": hero} if hero else {}),
        **({"featureId": feature} if feature else {}),
        "statusIds": statuses,
    }


def validate_composition(view, theme, bindings, path):
    require(composable(view, theme), path, "Expected a plain themed view")
    composition = view["composition"]
    record(composition, path, ("statusIds",), ("heroId", "featureId"))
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
    require(len(selected) == len(set(selected)), path, "Assign each card once")
