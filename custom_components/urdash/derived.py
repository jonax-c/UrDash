"""Evaluate bounded summary recipes after checking each input's visibility."""

from operator import itemgetter
from statistics import fmean

from .contract import CONTRACT, finite, record, require
from .measurement import TANK_RECIPES, evaluate_tanks, validate_tank_recipe

CONVERSIONS = (
    {"°C": (1, 0), "°F": (5 / 9, -32 * 5 / 9), "K": (1, -273.15)},
    {"W": (1, 0), "kW": (1000, 0)},
    {"Wh": (1, 0), "kWh": (1000, 0)},
    {"L": (1, 0), "m³": (1000, 0)},
)
REDUCERS = {"sum": sum, "mean": fmean, "min": min, "max": max}
MATCHING = ("countMatching", "anyMatching", "selectMatching")
RATIOS = ("ratio", "percentage")
OPERATIONS = (*REDUCERS, *MATCHING, *RATIOS, *TANK_RECIPES, "convert")


def binding_type(binding):
    if binding["source"] == "derived":
        return {"anyMatching": "boolean", "selectMatching": "text"}.get(
            binding["operation"], "number"
        )
    return CONTRACT["fieldTypes"].get(binding["field"])


def validate_recipes(bindings):
    visiting, checked = set(), set()

    def walk(key):
        binding = bindings[key]
        if binding["source"] != "derived" or key in checked:
            return
        path = "$.bindings." + key
        require(key not in visiting, path, "Derived binding cycle")
        visiting.add(key)
        record(
            binding,
            path,
            ("source", "operation", "inputs", "unit"),
            ("match", "calibration"),
        )
        operation, inputs, unit = itemgetter("operation", "inputs", "unit")(binding)
        require(
            operation in OPERATIONS, path + ".operation", "Unknown derived operation"
        )
        require(
            isinstance(unit, str)
            and len(unit) <= 24
            and (not unit or unit.isprintable()),
            path + ".unit",
            "Expected bounded output unit",
        )
        require(
            isinstance(inputs, list) and 1 <= len(inputs) <= 16,
            path + ".inputs",
            "Expected one through 16 inputs",
        )
        require(
            all(
                isinstance(ref, str)
                and ref in bindings
                and bindings[ref]["source"] in ("entity", "derived")
                for ref in inputs
            ),
            path + ".inputs",
            "Expected known live or derived inputs",
        )
        require(len(set(inputs)) == len(inputs), path + ".inputs", "Repeated input")
        for ref in inputs:
            walk(ref)
        types = {binding_type(bindings[ref]) for ref in inputs}
        require(
            ("calibration" in binding) == (operation in TANK_RECIPES),
            path + ".calibration",
            "Only tank recipes have calibration",
        )
        if operation in TANK_RECIPES:
            validate_tank_recipe(binding, path, bindings)
        if operation == "selectMatching":
            require(
                all(bindings[ref]["source"] == "entity" for ref in inputs)
                and len({bindings[ref]["entityId"] for ref in inputs}) == len(inputs),
                path + ".inputs",
                "Select from distinct live entities",
            )
        if operation in MATCHING:
            match = binding.get("match")
            require(unit == "", path + ".unit", "Expected a unitless result")
            require(
                types == {"boolean"}
                and type(match) is bool
                or types == {"enum"}
                and isinstance(match, str)
                and 0 < len(match) <= 64,
                path + ".match",
                "Expected a Boolean or enum matching all input types",
            )
        else:
            require(
                types == {"number"} and "match" not in binding,
                path + ".inputs",
                "Expected numeric inputs",
            )
            if operation in RATIOS:
                require(
                    len(inputs) == 2
                    and unit == ("%" if operation == "percentage" else ""),
                    path,
                    "Expected two inputs and the appropriate unit",
                )
            if operation == "convert":
                require(
                    len(inputs) == 1 and any(unit in group for group in CONVERSIONS),
                    path,
                    "Unsupported conversion",
                )
        visiting.remove(key)
        checked.add(key)

    for key in bindings:
        walk(key)


def evaluate(binding, inputs):
    if not all(item["status"] == "ready" for item in inputs):
        return {"status": "unavailable"}
    operation, unit = itemgetter("operation", "unit")(binding)
    sources = {entry["unit"] for entry in inputs}
    values = [entry["value"] for entry in inputs]
    if operation not in MATCHING and not all(finite(value) for value in values):
        return {"status": "unavailable"}
    value = None
    if operation in MATCHING:
        matches = (val == binding["match"] for val in values)
        value = sum(matches) if operation == "countMatching" else any(matches)
    elif operation in REDUCERS and sources == {unit}:
        value = REDUCERS[operation](values)
    elif operation in RATIOS and len(sources) == 1 and values[1] != 0:
        value = values[0] / values[1] * (100 if operation == "percentage" else 1)
    elif operation == "convert":
        source = inputs[0]["unit"]
        for group in CONVERSIONS:
            if source in group and unit in group:
                scale, offset = group[source]
                out_scale, out_offset = group[unit]
                value = (values[0] * scale + offset - out_offset) / out_scale
                break
    if type(value) is bool or finite(value):
        result = {"status": "ready", "value": value, "unit": unit}
        if operation in RATIOS:
            result["parts"] = values
        return result
    return {"status": "unavailable"}


def select_matching(binding, bindings, values, capabilities):
    ready = [
        ref
        for ref in binding["inputs"]
        if values.get(ref, {}).get("status") == "ready"
        and bindings[ref]["entityId"] in capabilities
    ]
    if not ready:
        return {"status": "unavailable"}
    matches = [ref for ref in ready if values[ref]["value"] == binding["match"]]
    result = {"status": "ready", "value": "", "unit": "", "matches": len(matches)}
    if matches:
        entity = bindings[matches[0]]["entityId"]
        cap = capabilities[entity]
        result["value"] = (cap.get("label", "").strip() or entity)[:160]
        if area := cap.get("area"):
            result["area"] = area[:80]
    return result


def add_summaries(bindings, values, capabilities=None):
    inspected = set()

    def resolve(key):
        if (
            key not in values
            and key not in inspected
            and bindings[key]["source"] == "derived"
        ):
            inspected.add(key)
            binding = bindings[key]
            if binding["operation"] in TANK_RECIPES:
                values[key] = evaluate_tanks(binding, values)
            elif binding["operation"] == "selectMatching":
                values[key] = select_matching(
                    binding, bindings, values, capabilities or {}
                )
            else:
                inputs = [resolve(ref) for ref in binding["inputs"]]
                if all(item is not None for item in inputs):
                    values[key] = evaluate(binding, inputs)
        return values.get(key)

    for key, binding in bindings.items():
        if binding["source"] == "derived":
            resolve(key)
