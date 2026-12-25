#!/usr/bin/env python3
"""Validate example time series associations and component instances against their schemas.

The other gates check annotations and $ref structure; none of them validates an
instance. This one does, which is what catches a oneOf matching two branches, a
wrong `required` list, or a discriminator mapping that names the wrong schema.

It also builds the current strict bundles (scripts/build_bundles.py) and checks
the stamped System and Portfolio documents against them, so a bundle regression
fails on the PR instead of at release.

Known limit, recorded rather than papered over: none of the six time series schemas sets
`additionalProperties: false`, because no schema in this repo does. So a property
that a type should not carry -- a `resolution` on a NonSequentialTimeSeries -- is
accepted as an unconstrained extra. `invalid_nonsequential_with_resolution.json`
documents exactly that, and is expected to validate. Closing it would mean
`additionalProperties: false` on all six.
"""

import copy
import functools
import json
import pathlib
import sys
import tempfile
import warnings

import regress

from build_bundles import build, current_version
from dynamic_links import link_errors, standard_models, static_injectors
from schema_version import classify, message

# `RefResolver` is deprecated in favor of the `referencing` library, but that
# library resolves relative (un-$id'd) refs per-document rather than against a
# directory base URI the way this script needs, so replacing it here would be
# a large rewrite for a test script. Kept deliberately, warning silenced.
with warnings.catch_warnings():
    warnings.simplefilter("ignore", DeprecationWarning)
    from jsonschema import Draft7Validator, Draft202012Validator, RefResolver, validators
    from jsonschema.exceptions import ValidationError



@functools.cache
def _ecma_regex(pattern):
    return regress.Regex(pattern, "u")


def _ecma_pattern(validator, pattern, instance, schema):
    """`pattern` with ECMA-262 semantics, as JSON Schema requires. Python's `re` differs:
    `$` also matches before a trailing newline, and `\\d` matches any Unicode digit."""
    if validator.is_type(instance, "string") and _ecma_regex(pattern).find(instance) is None:
        yield ValidationError(f"{instance!r} does not match {pattern!r}")


# Registered for each dialect URI, so a `$ref` into a file that declares its own `$schema`
# keeps the ECMA-262 `pattern` instead of falling back to the stock class.
Draft7Validator = validators.validates("http://json-schema.org/draft-07/schema")(
    validators.extend(Draft7Validator, {"pattern": _ecma_pattern})
)
Draft202012Validator = validators.validates("https://json-schema.org/draft/2020-12/schema")(
    validators.extend(Draft202012Validator, {"pattern": _ecma_pattern})
)

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
TS_DIR = REPO_ROOT / "TimeSeries"
FIXTURE_DIR = REPO_ROOT / "tests" / "fixtures"
BASE_URI = TS_DIR.as_uri() + "/"

# fixture stem -> the schema title it must validate against, and match uniquely
POSITIVE = {
    "single_time_series": "SingleTimeSeries",
    "non_sequential_time_series": "NonSequentialTimeSeries",
    "deterministic": "Deterministic",
    "deterministic_single_time_series": "DeterministicSingleTimeSeries",
    "probabilistic": "Probabilistic",
    "scenarios": "Scenarios",
}
# Expected Python types of values in each time-series fixture's features map.
# These expectations are independent of the parsed JSON values.
EXPECTED_FEATURE_KINDS = {
    "single_time_series": {
        "model_year": int,
        "temperature": float,
    },
    "non_sequential_time_series": {},
    "deterministic": {
        "scenario": str,
    },
    "deterministic_single_time_series": {
        "scenario": str,
    },
    "probabilistic": {
        "scenario": str,
    },
    "scenarios": {
        "scenario": str,
    },
}

# fixture stem -> whether the wrapper is expected to accept it
NEGATIVE = {
    "invalid_single_missing_resolution": False,
    "invalid_reserved_feature_name": False,
    # See the module docstring: accepted, because additionalProperties is open.
    "invalid_nonsequential_with_resolution": True,
    # `initial_timestamp` against `time_reference`, and the RFC 3339 forms the
    # patterns allow. Checked with ECMA-262 `pattern` semantics (`_ecma_pattern`).
    "timestamp_zoneless_local": True,
    "timestamp_utc_plus_zero": True,
    "timestamp_unspecified_local": True,
    "timestamp_unspecified_offset": True,
    "invalid_timestamp_zoneless_with_offset": False,
    "invalid_timestamp_utc_nonzero_offset": False,
    "invalid_timestamp_utc_unknown_offset": False,
    "invalid_timestamp_zone_without_offset": False,
    "invalid_timestamp_trailing_newline": False,
    "invalid_timestamp_microseconds": False,
    "invalid_timestamp_lowercase_separator": False,
    "invalid_timestamp_space_separator": False,
}

# Component fixtures, in tests/fixtures/components: fixture stem ->
# (schema file relative to the repo root, JSON pointer within it or None,
# expected acceptance)
COMPONENT = {
    "ofl_valid": ("Core/common.json", "/$defs/OperationalFlowLimit", True),
    "ofl_negative": ("Core/common.json", "/$defs/OperationalFlowLimit", False),
    "ofl_half": ("Core/common.json", "/$defs/OperationalFlowLimit", False),
    "line_with_ofl": ("Operations/Branch/Line.json", None, True),
    "line_without_ofl": ("Operations/Branch/Line.json", None, True),
    "area_with_interchange": ("Core/Topology/Area.json", None, True),
    "area_null_interchange": ("Core/Topology/Area.json", None, True),
    "series_compensator_fixed": ("Operations/Branch/SeriesCompensator.json", None, True),
    "series_compensator_bypassed": ("Operations/Branch/SeriesCompensator.json", None, True),
    "data_source_offset": ("Core/SupplementalAttributes/DataSource.json", None, True),
    "data_source_published_null": ("Core/SupplementalAttributes/DataSource.json", None, True),
    "data_source_zoneless": ("Core/SupplementalAttributes/DataSource.json", None, False),
    "data_source_published_zoneless": ("Core/SupplementalAttributes/DataSource.json", None, False),
    "acbus_pq_with_setpoint": ("Core/Topology/ACBus.json", None, True),
    "acbus_null_setpoint": ("Core/Topology/ACBus.json", None, True),
    "synchronous_condenser_remote_regulated": (
        "Operations/StaticInjection/SynchronousCondenser.json", None, True,
    ),
    "synchronous_condenser_local_regulated": (
        "Operations/StaticInjection/SynchronousCondenser.json", None, True,
    ),
    "synchronous_condenser_regulated_bus_name": (
        "Operations/StaticInjection/SynchronousCondenser.json", None, False,
    ),
    "synchronous_condenser_fixed_null_setpoint": (
        "Operations/StaticInjection/SynchronousCondenser.json", None, False,
    ),
    "synchronous_condenser_reactive_plant": (
        "Operations/StaticInjection/SynchronousCondenser.json", None, True,
    ),
    "switched_shunt_fixed": (
        "Operations/StaticInjection/SwitchedAdmittance.json", None, True,
    ),
    "switched_shunt_fixed_null_setting": (
        "Operations/StaticInjection/SwitchedAdmittance.json", None, False,
    ),
    "switched_shunt_default_mode_null_setting": (
        "Operations/StaticInjection/SwitchedAdmittance.json", None, False,
    ),
    "transformer_circuit_remote_regulated": (
        "Operations/Branch/TransformerCircuit.json", None, True,
    ),
    "transformer_circuit_unselected_band": (
        "Operations/Branch/TransformerCircuit.json", None, False,
    ),
    "transformer_circuit_null_unselected_bands": (
        "Operations/Branch/TransformerCircuit.json", None, True,
    ),
    "transformer_circuit_active_flow": (
        "Operations/Branch/TransformerCircuit.json", None, True,
    ),
    "transformer_circuit_active_flow_with_tap_band": (
        "Operations/Branch/TransformerCircuit.json", None, False,
    ),
    "switched_shunt_fixed_with_voltage_band": (
        "Operations/StaticInjection/SwitchedAdmittance.json", None, False,
    ),
    "synchronous_condenser_voltage_with_reactive_band": (
        "Operations/StaticInjection/SynchronousCondenser.json", None, False,
    ),
    "transformer_circuit_unknown_orientation": (
        "Operations/Branch/TransformerCircuit.json", None, False,
    ),
    "transformer_circuit_orientation_without_bus": (
        "Operations/Branch/TransformerCircuit.json", None, False,
    ),
    "hydro_power_plant_with_unit_group": (
        "Operations/SupplementalAttributes/HydroPowerPlant.json", None, True,
    ),
    "hydro_power_plant_bad_unit_group": (
        "Operations/SupplementalAttributes/HydroPowerPlant.json", None, False,
    ),
    "hydro_power_plant_bad_unit_group_key": (
        "Operations/SupplementalAttributes/HydroPowerPlant.json", None, False,
    ),
    "energy_input_curve_fuel_default": (
        "Core/common.json", "/$defs/ProductionVariableCostCurve", True,
    ),
    "energy_input_curve_cost_time_series": (
        "Core/common.json", "/$defs/ProductionVariableCostCurve", True,
    ),
    "logical_generation_unit": ("Operations/StaticInjection/LogicalGenerationUnit.json", None, True),
    "combined_cycle_block_duct_firing": (
        "Operations/SupplementalAttributes/CombinedCycleBlock.json", None, True,
    ),
    "impedance_correction_tap_ratio": (
        "Operations/SupplementalAttributes/ImpedanceCorrectionData.json", None, True,
    ),
    "impedance_correction_phase_shift": (
        "Operations/SupplementalAttributes/ImpedanceCorrectionData.json", None, True,
    ),
    "impedance_correction_tap_ratio_both_curves": (
        "Operations/SupplementalAttributes/ImpedanceCorrectionData.json", None, False,
    ),
    "impedance_correction_phase_shift_both_curves": (
        "Operations/SupplementalAttributes/ImpedanceCorrectionData.json", None, False,
    ),
}


def load(path):
    with open(path) as fh:
        return json.load(fh)


def validator_for(schema):
    return Draft202012Validator(schema, resolver=RefResolver(BASE_URI, schema))

def check_feature_kinds(stem, instance, failures):
    """Check that feature values use their expected Python types."""
    expected = EXPECTED_FEATURE_KINDS[stem]
    features = instance.get("features", {})

    for name, expected_type in expected.items():
        if name not in features:
            failures.append(
                f"{stem}: missing expected feature {name!r}"
            )
            continue

        value = features[name]

        if type(value) is not expected_type:
            failures.append(
                f"{stem}: feature {name!r} has type "
                f"{type(value).__name__}, expected "
                f"{expected_type.__name__}"
            )



def check_bundles(failures):
    """Build the current strict bundles and check pass and fail documents."""
    docs = {
        "SystemDocument": ("system_document", "ACBus", "supplemental_attributes"),
        "PortfolioDocument": ("portfolio_document", "Area", "supplemental_attributes"),
    }
    count = 0
    with tempfile.TemporaryDirectory() as tmp:
        version = current_version(REPO_ROOT)
        build(REPO_ROOT, version, tmp)
        for name, (stem, component, attrs) in docs.items():
            validator = Draft202012Validator(load(pathlib.Path(tmp) / version / f"{name}.json"))
            base = load(FIXTURE_DIR / "versioning" / f"{stem}.json")

            def mutated(edit):
                doc = copy.deepcopy(base)
                edit(doc)
                return doc

            cases = {
                "stamped document": (lambda d: None, True),
                "ext stays open": (lambda d: d["ext"].update(new_key={"a": 1}), True),
                "unknown row property": (
                    lambda d: d["components"][component][0].update(from_the_future=1),
                    False,
                ),
                "unknown component type": (
                    lambda d: d["components"].update(FutureType=[{"id": 99}]),
                    False,
                ),
                "unknown attribute property": (
                    lambda d: d[attrs][0].update(from_the_future=1),
                    False,
                ),
                "unknown top-level property": (lambda d: d.update(from_the_future=1), False),
            }
            for label, (edit, should_pass) in cases.items():
                count += 1
                accepted = validator.is_valid(mutated(edit))
                if accepted != should_pass:
                    verb = "accepted" if accepted else "rejected"
                    want = "accept" if should_pass else "reject"
                    failures.append(f"{name} bundle, {label}: was {verb}, expected to {want}")
        count += check_dynamics(
            Draft202012Validator(load(pathlib.Path(tmp) / version / "SystemDocument.json")), failures
        )
    return count


def sample(node, base, path):
    """A minimal instance of a schema node, built from its types alone."""
    if "$ref" in node:
        file, _, pointer = node["$ref"].partition("#")
        target = (base / file).resolve() if file else path
        sub = load(target)
        for part in pointer.strip("/").split("/"):
            if part:
                sub = sub[part]
        return sample(sub, target.parent, target)
    kind = node["type"]
    if kind == "object":
        return {k: sample(node["properties"][k], base, path) for k in node.get("required", node["properties"])}
    if kind == "array":
        return [sample(node["items"], base, path) for _ in range(node.get("minItems", 1))]
    if kind == "boolean":
        return False
    if kind == "integer":
        return node.get("minimum", 0)
    if kind == "string":
        return "x"
    return 1.0


def check_dynamics(validator, failures):
    """A dynamics-bearing document against the strict bundle and the link rule."""
    base = load(FIXTURE_DIR / "dynamics" / "system_document.json")

    def edit(fn):
        doc = copy.deepcopy(base)
        fn(doc)
        return doc

    def gen(doc):
        return doc["components"]["DynamicGenerator"][0]

    def static(doc):
        return doc["components"]["ThermalStandard"][0]

    def static_row(doc):
        return {"available": True, "bus": 1, "active_power_setpoint": 50.0, "reactive_power_setpoint": 0.0, "rating": 60.0,
                "prime_mover_type": "PVe", "power_factor_setpoint": 1.0,
                "operation_cost": {"cost_type": "RENEWABLE", "variable_operation_cost": static(doc)[
                    "operation_cost"]["variable_operation_cost"]},
                "base_power": 100.0, "power_units": "NATURAL_UNITS"}

    def inv(doc):
        return doc["components"]["DynamicInverter"][0]

    def rows(doc, kind):
        return doc["components"].setdefault(kind, [])

    def add_inverter(doc, active="ActivePowerPI", reactive="ReactivePowerPI"):
        params = {
            "AverageConverter": {"rated_voltage": 0.69, "rated_current": 100.0},
            "ActivePowerPI": {"Kp_p": 0.0, "Ki_p": 4.69, "active_power_filter_frequency": 159.155},
            "ReactivePowerPI": {"Kp_q": 0.0, "Ki_q": 4.69, "reactive_power_filter_frequency": 159.155},
            "VoltageModeControl": {
                "kpv": 0.59, "kiv": 736.0, "kffv": 0.0, "rv": 0.0, "lv": 0.2,
                "kpc": 1.27, "kic": 14.3, "kffi": 0.0, "active_damping_filter_frequency": 7.958, "kad": 0.2,
            },
            "FixedDCSource": {"voltage": 600.0},
            "FixedFrequency": {"frequency": 60.0},
            "RLFilter": {"rf": 0.01, "lf": 0.08},
        }
        models = {
            "converter": (21, "AverageConverter"),
            "active_power_control": (22, active),
            "reactive_power_control": (23, reactive),
            "inner_control": (24, "VoltageModeControl"),
            "dc_source": (25, "FixedDCSource"),
            "reference_frame_rotation": (26, "FixedFrequency"),
            "filter": (27, "RLFilter"),
        }
        for ident, kind in models.values():
            rows(doc, kind).append({"id": ident, **params[kind]})
        rows(doc, "DynamicInverter").append(
            {"id": 20, "name": "ibr1", "frequency_ref": 60.0, "base_power": 100.0, "current_limitation": None,
             **{prop: ident for prop, (ident, _) in models.items()}})
        rows(doc, "RenewableDispatch").append({**static_row(doc), "id": 19, "name": "ibr1", "dynamic_injector": 20})

    def add_saturated(doc, saturated="RoundRotorQuadratic", base_kind="RoundRotorMachine"):
        # Replaces the generator's machine (id 4) with a saturation machine (id 30) over base machine 31.
        round_rotor = {"R": 0.0, "Td0_p": 8.0, "Td0_pp": 0.03, "Tq0_p": 0.4, "Tq0_pp": 0.05, "Xd": 1.8,
                       "Xq": 1.7, "Xd_p": 0.3, "Xq_p": 0.5, "Xd_pp": 0.2, "Xl": 0.15, "Se": [0.1, 0.5]}
        salient = {k: v for k, v in round_rotor.items() if k not in ("Tq0_p", "Xq_p")}
        base = {"id": 31, **(round_rotor if base_kind == "RoundRotorMachine" else salient)}
        rows(doc, "BaseMachine").clear()
        rows(doc, base_kind).append(base)
        rows(doc, saturated).append({"id": 30, "base_machine": 31, "saturation_coeffs": [1.0, 2.0]})
        gen(doc).update(synchronous_machine_dynamics=30)

    def add_second_saturated(doc):
        add_saturated(doc)
        rows(doc, "RoundRotorExponential").append({"id": 32, "base_machine": 31, "saturation_coeffs": [1.0, 2.0]})

    shape = {
        "dynamic generator": (lambda d: None, True),
        "model embedded instead of referenced": (lambda d: gen(d).update(excitation_system_dynamics={"Vf": 1.05}), False),
        "model row with an unknown property": (lambda d: rows(d, "AVRFixed")[0].update(Ka=1.0), False),
        "required model reference absent": (lambda d: gen(d).pop("power_system_stabilizer_dynamics"), False),
        "name absent": (lambda d: gen(d).pop("name"), False),
        "model with a base_power": (lambda d: rows(d, "AVRFixed")[0].update(base_power=100.0), False),
        "wrapper with an unknown property": (lambda d: gen(d).update(Ka=1.0), False),
        "frequency_ref absent": (lambda d: gen(d).pop("frequency_ref"), False),
        "round rotor saturation machine": (add_saturated, True),
        "salient pole saturation machine": (
            lambda d: add_saturated(d, "SalientPoleExponential", "SalientPoleMachine"), True),
        "dynamic inverter": (add_inverter, True),
        "inverter with a current_limitation reference": (
            lambda d: (add_inverter(d), inv(d).update(current_limitation=28),
                       rows(d, "MagnitudeOutputCurrentLimiter").append({"id": 28, "I_max": 1.0})), True),
        "inverter required reference absent": (lambda d: (add_inverter(d), inv(d).pop("filter")), False),
    }
    links = {
        "linked": (lambda d: None, 0),
        "dangling dynamic_injector": (lambda d: static(d).update(dynamic_injector=99), 2),
        "dynamic_injector names a model": (lambda d: static(d).update(dynamic_injector=4), 2),
        "orphan dynamic injection": (lambda d: static(d).update(dynamic_injector=None), 1),
        "name differs from the static device": (lambda d: gen(d).update(name="other"), 1),
        "shared dynamic injection": (
            lambda d: rows(d, "ThermalStandard").append({**static(d), "id": 9, "name": "unit2"}), 1),
        "function block reference names another class": (lambda d: gen(d).update(excitation_system_dynamics=4), 3),
        "dangling model reference": (lambda d: gen(d).update(excitation_system_dynamics=99), 2),
        "orphan model": (lambda d: rows(d, "AVRFixed").append({"id": 10, "Vf": 1.0}), 1),
        "dynamic inverter": (add_inverter, 0),
        "round rotor saturation machine": (add_saturated, 0),
        "salient pole saturation machine": (
            lambda d: add_saturated(d, "SalientPoleExponential", "SalientPoleMachine"), 0),
        "base machine named by two saturation machines": (add_second_saturated, 2),
        "base machine named by a saturation machine and an injection": (
            lambda d: (add_saturated(d), rows(d, "DynamicGenerator").append(
                {**gen(d), "id": 11, "name": "unit2", "synchronous_machine_dynamics": 31,
                 "shaft": 5, "excitation_system_dynamics": 6, "turbine_governor_dynamics": 7,
                 "power_system_stabilizer_dynamics": 8}),
                rows(d, "ThermalStandard").append({**static(d), "id": 12, "name": "unit2", "dynamic_injector": 11})),
            5),
        "orphan base machine": (
            lambda d: (add_saturated(d), rows(d, "SalientPoleMachine").append(
                {**rows(d, "RoundRotorMachine")[0], "id": 33})), 1),
        "base_machine names the wrong type": (
            lambda d: (add_saturated(d, "SalientPoleQuadratic", "RoundRotorMachine")), 1),
        "dangling base_machine": (
            lambda d: (add_saturated(d), rows(d, "RoundRotorQuadratic")[0].update(base_machine=99)), 2),
        "active and reactive controls swapped": (
            lambda d: add_inverter(d, active="ReactivePowerPI", reactive="ActivePowerPI"), 2),
        "bus carries a dynamic_injector": (lambda d: rows(d, "ACBus")[0].update(dynamic_injector=3), 2),
        "duplicate id": (lambda d: rows(d, "AVRFixed").append({"id": 4, "Vf": 1.0}), 1),
        "dynamic injection name absent": (lambda d: gen(d).pop("name"), 1),
        "static device name absent": (lambda d: static(d).pop("name"), 1),
        "inverter name differs": (lambda d: (add_inverter(d), inv(d).update(name="other")), 1),
        "dangling current_limitation": (lambda d: (add_inverter(d), inv(d).update(current_limitation=99)), 1),
        "current_limitation names another class": (lambda d: (add_inverter(d), inv(d).update(current_limitation=4)), 2),
        "shared models": (
            lambda d: (
                rows(d, "DynamicGenerator").append({**gen(d), "id": 11, "name": "unit2"}),
                rows(d, "ThermalStandard").append(
                    {**static(d), "id": 12, "name": "unit2", "dynamic_injector": 11}),
            ),
            5,
        ),
    }
    for label, (fn, should_pass) in shape.items():
        if validator.is_valid(edit(fn)) != should_pass:
            failures.append(f"dynamics bundle, {label}: expected valid={should_pass}")
    models_by_class, static_kinds = standard_models(), static_injectors()
    for label, (fn, want) in links.items():
        got = link_errors(edit(fn), models_by_class, static_kinds)
        if len(got) != want:
            failures.append(f"dynamic links, {label}: {len(got)} error(s), expected {want}: {got}")
    leaf_dir = REPO_ROOT / "Dynamics" / "DynamicInjection"
    leaves = sorted(p for p in leaf_dir.glob("*.json") if p.stem not in ("DynamicGenerator", "DynamicInverter"))
    for path in leaves:
        schema = load(path)
        kind = schema["title"]

        def add_leaf(d, kind=kind, row=sample(schema, leaf_dir, path)):
            row.update(id=40, name="leaf")
            rows(d, kind).append(row)
            rows(d, "RenewableDispatch").append(
                {**static_row(d), "id": 41, "name": "leaf", "dynamic_injector": 40})

        if not validator.is_valid(edit(add_leaf)):
            failures.append(f"dynamics bundle, {kind} sample row: expected valid")
        got = link_errors(edit(add_leaf), models_by_class, static_kinds)
        if got:
            failures.append(f"dynamic links, {kind} sample row: {got}")
    return len(shape) + len(links) + 2 * len(leaves)


def main():
    wrapper = load(TS_DIR / "TimeSeriesAssociation.json")
    wrapper_validator = validator_for(wrapper)

    branches = []
    resolver = RefResolver(BASE_URI, wrapper)
    for entry in wrapper["oneOf"]:
        _, sub = resolver.resolve(entry["$ref"])
        branches.append((sub["title"], validator_for(sub)))

    failures = []

    # A schema added to the oneOf with no matching POSITIVE fixture would
    # otherwise pass silently -- every existing fixture still validates, and
    # nothing checks that the wrapper's branch count and the fixture count
    # actually agree.
    if len(wrapper["oneOf"]) != len(POSITIVE):
        failures.append(
            f"TimeSeriesAssociation.json's oneOf has {len(wrapper['oneOf'])} branch(es), "
            f"but POSITIVE lists {len(POSITIVE)} fixture(s) -- add a fixture (and a POSITIVE "
            "entry) for every new branch, or remove the stale one"
        )

    for stem, expected_title in POSITIVE.items():
        instance = load(FIXTURE_DIR / f"{stem}.json")

        check_feature_kinds(stem, instance, failures)

        hits = [title for title, v in branches if v.is_valid(instance)]
        if hits != [expected_title]:
            failures.append(
                f"{stem}: expected to match exactly [{expected_title}], matched {hits}"
            )

        errors = [e.message for e in wrapper_validator.iter_errors(instance)]
        if errors:
            failures.append(
                f"{stem}: rejected by TimeSeriesAssociation: {errors[0]}"
            )

    for stem, should_pass in NEGATIVE.items():
        instance = load(FIXTURE_DIR / f"{stem}.json")
        accepted = wrapper_validator.is_valid(instance)
        if accepted != should_pass:
            verb = "accepted" if accepted else "rejected"
            want = "accept" if should_pass else "reject"
            failures.append(f"{stem}: was {verb}, expected the schema to {want} it")

    for stem, (schema_rel, pointer, should_pass) in COMPONENT.items():
        schema_path = REPO_ROOT / schema_rel
        schema = load(schema_path)
        node = schema
        if pointer:
            for part in pointer.split("/"):
                if part:
                    node = node[part]
        v = Draft202012Validator(node, resolver=RefResolver(schema_path.parent.as_uri() + "/", schema))
        accepted = v.is_valid(load(FIXTURE_DIR / "components" / f"{stem}.json"))
        if accepted != should_pass:
            verb = "accepted" if accepted else "rejected"
            want = "accept" if should_pass else "reject"
            failures.append(f"{stem}: was {verb}, expected the schema to {want} it")

    cases = load(FIXTURE_DIR / "versioning" / "cases.json")["cases"]
    texts = {}
    for i, case in enumerate(cases):
        label = f"versioning case {i} (reader {case['reader']}, document {case['document']})"
        if not isinstance(case["document"], dict):
            failures.append(f"{label}: document is not a JSON object")
            continue
        try:
            got = classify(case["reader"], case["document"])
        except (ValueError, TypeError) as e:
            failures.append(f"{label}: classify raised {type(e).__name__}: {e}")
            continue
        if got != case["outcome"]:
            failures.append(f"{label}: classify gave {got}, expected {case['outcome']}")
            continue
        if got in ("upgradable", "current"):
            continue
        d = case["document"].get("schema_version")
        text = message(got, case["reader"], d)
        if "expected_message" in case and text != case["expected_message"]:
            failures.append(f"{label}: message differs from expected_message: {text}")
        encoded = json.dumps(d, separators=(",", ":"), ensure_ascii=False)
        named = {"missing": [], "malformed": [encoded]}.get(got, [d, case["reader"]])
        for value in named:
            if value not in text:
                failures.append(f"{label}: message does not name {value}: {text}")
        if got == "incompatible":
            cause = "dev builds" if "dev builds" in text else "line"
            # first-match order: a prerelease on either side wins over a line crossing
            want = "dev builds" if "-" in d or "-" in case["reader"] else "line"
            if cause != want:
                failures.append(f"{label}: message is the {cause!r} text, expected {want!r}")
            if cause == "line" and "(line " not in text:
                failures.append(f"{label}: line message names no lines: {text}")
            texts[cause] = text
    for cause in ("dev builds", "line"):
        if cause not in texts:
            failures.append(f"no incompatible vector exercises the {cause!r} message")

    bundle_checks = check_bundles(failures)

    if failures:
        print(f"FAIL: {len(failures)} fixture check(s) failed:", file=sys.stderr)
        for line in failures:
            print(f"  - {line}", file=sys.stderr)
        return 1

    total = len(POSITIVE) + len(NEGATIVE) + len(COMPONENT)
    print(
        f"OK: {total} fixture(s) validate as expected; {len(cases)} versioning case(s) match; "
        f"{bundle_checks} strict-bundle check(s) pass."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
