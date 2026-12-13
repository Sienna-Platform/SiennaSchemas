# Unit annotations (the `x-unit` family)

Sienna schemas carry units as JSON Schema extension keywords (the `x-` prefix
keeps them outside the validated vocabulary so JSON Schema tooling ignores them).
This document specifies the family and the rules `scripts/validate_units.py`
enforces on every schema in `Core/`, `Operations/`, `Investments/`, and
`Dynamics/`.

## The vocabulary lives in `Core/units.json`

`Core/units.json` is the single source of truth for the unit vocabulary. It
lists the `quantity_kinds` (name, dimension, default unit) and `allowed_units`
(the exact `(quantity_kind, unit)` pairs and their conversion factor to the
default unit).

**Every unit string an annotation names must be a `unit` from
`Core/units.json` `allowed_units`, or the literal `"pu"`.** No other spellings
are allowed.

## The annotation keywords

### `x-unit`

A single unit string for a numeric property. The value is either:

- a unit from the `Core/units.json` vocabulary (e.g. `"MW"`, `"kV"`, `"ohm"`,
  `"MMBtu/MWh"`), or
- the literal `"pu"` (per-unit).

A bare `"pu"` with no `x-unit-base` means the value is per-unit on the component's
own recorded base (`base_power`); there is no
system-base option — components whose per-unit data was historically on the system base
record that base in `base_power`. For the four branch-impedance quantities (Resistance,
Reactance, Susceptance, Conductance) and for the power-family quantities (ActivePower,
ReactivePower, ApparentPower, and `pu/min` for ActivePowerChangeRate), `pu` **is a
registered vocabulary unit** (`to_default: null`, since the pu→natural conversion depends
on the recorded base rather than a fixed factor). Branch impedance is one of two
discriminated storage options in the downstream registry: GridDB stores each branch
parameter in either per-unit or natural units and records which per row via
`transmission_lines.parameter_units` (`COMPONENT_BASE` → `pu`; `NATURAL_UNITS` → `ohm`/`S`).
HVDC components (`TModelHVDCLine`, `TwoTerminalLCCLine`, `TwoTerminalVSCLine`,
`InterconnectingConverter`) are excluded: their impedance, voltage, and voltage-droop
fields are natural units only, because no conventional DC base voltage exists to
per-unitize them against.
The power-family quantities are discriminated the same way at the schema layer, via each
component's own `power_units`.
Elsewhere, `"pu"` remains purely an annotation channel; no other quantity registers `pu`.

```json
"rating": { "type": "number", "x-unit": "MVA" }
"g":      { "type": "number", "x-unit": "pu" }
```

### `x-unit-base`

Names a **sibling property** that holds the natural-unit base for a per-unit
value. Use it when `"pu"` is on a device/local base rather than the system
base — for example a bus voltage in per-unit of its own `base_voltage`.

```json
"magnitude":    { "type": "number", "x-unit": "pu", "x-unit-base": "base_voltage" },
"base_voltage": { "type": "number", "x-unit": "kV" }
```

The named property must exist in the same object's `properties`.

### `x-unit-discriminator` + `x-units`

For a property whose unit of measure depends on a sibling **unit-basis tag**,
`x-unit-discriminator` names that sibling and `x-units` maps each of its values
to a unit.

The most common discriminator is `power_units`: every component with a power-family field
(active/reactive/apparent power, ratings, limits, ramp rates) carries a `power_units`
property of type `UnitSystem`, and every such field is annotated against it. Unlike
`parameter_units` and the other per-family discriminators, which typically default to
`COMPONENT_BASE` or `NATURAL_UNITS`, **`power_units` carries no default** — a producer must
always set it explicitly. A new component with power-family fields needs both: the
`power_units` property itself, and an `x-unit-discriminator`/`x-units` pair on every field it
governs.

```json
"setpoint_voltage_units": { "$ref": "../../Operations/common.json#/$defs/VoltageUnitBasis" },
"dc_voltage_setpoint_from": {
  "type": ["number", "null"],
  "x-unit-discriminator": "setpoint_voltage_units",
  "x-units": {
    "NATURAL_UNITS":  "kV",
    "COMPONENT_BASE": "pu"
  },
  "x-quantity": "Voltage"
}
```

Rules:

- `x-unit-discriminator` must name an existing sibling property.
- The discriminator must be one of the **unit-basis tags** the validator lists in
  `UNIT_BASIS_DISCRIMINATORS`: `power_units`, `parameter_units`, `admittance_units`,
  `voltage_units`, `dc_voltage_units`, `setpoint_voltage_units`,
  `energy_units`, `mass_unit`. Each selects the unit of measure of a quantity that is
  fixed for the property's lifetime.
- The `x-units` **key set must exactly equal the discriminator's enum**, whether the
  enum is inline or a `$ref` to a definition (resolved into the `common.json` files).
- Every value in `x-units` must be in the vocabulary (or `"pu"`). Values are unit
  strings only; `x-units` maps do not nest.

#### Why a modeling enum may not discriminate a unit

A control mode or data-type enum that switches a field between MW and A, or between
a tap ratio and radians, makes the field's *quantity* depend on a sibling. The
explicit-units engine attaches a conversion to a field, not to a field-plus-mode
pair, so such a field can never be converted consistently, and changing the mode
silently reinterprets the stored number. The remedy is structural: one field per
quantity, each nullable, with the mode selecting which one is populated (see the
`if`/`then` blocks on `TransformerCircuit`, `TwoTerminalLCCLine`, `TwoTerminalVSCLine`,
`InterconnectingConverter` and `ImpedanceCorrectionData`). The validator rejects any
`x-unit-discriminator` outside the unit-basis list so the pattern cannot return one
field at a time. `HydroReservoir.level_data_type` is the one remaining exception,
carried in `DEFERRED_DISCRIMINATORS` until that component is reworked.

### Unit fields: `x-unit-of` and `x-unit-from`

Some data states its own unit, chosen from more than one quantity. An energy input
curve can count fuel by heat content (`MMBtu`, `GJ`) or by volume (`L`, for diesel).
A unit-basis tag cannot express this, because the quantity itself changes, and a
modeling enum may not switch a field's quantity. The data then carries the unit
itself, as a vocabulary unit string.

- `x-unit-of` makes a string property a **unit field**. Its value is a list of
  quantity kinds, and every value of the property's `enum` must be a vocabulary unit
  of one of those kinds. The enum is not a separate list of names: each value is a
  unit from `Core/units.json`, spelled as the vocabulary spells it.
- `x-unit-from` on a numeric property names a sibling unit field. The number is in
  the unit that the field holds.
- When two unit fields must agree (a price per the same quantity as the input),
  an `if`/`then` block pairs them, so a document that mixes quantities does not
  validate.

```json
"energy_input_units": {
  "type": "string",
  "enum": ["MMBtu", "GJ", "L"],
  "x-unit-of": ["EnergyInput", "Volume"]
},
"energy_input_cost_units": {
  "type": "string",
  "enum": ["USD/MMBtu", "USD/GJ", "USD/L"],
  "x-unit-of": ["CostPerEnergyInput", "CostPerVolume"]
},
"energy_input_cost": {
  "oneOf": [{"type": "number"}, {"$ref": "#/$defs/ScalarTimeSeriesReference"}],
  "x-unit-from": "energy_input_cost_units"
}
```

The y axis of a curve can also take its unit from a unit field. In `x-curve-axes`, a
y value `{"rate-of": "<unit field>"}` means "the unit that field holds, per hour".
The x axis cannot: `power_units` gives the x-axis basis, so x is always a quantity
kind name.
Every unit of the field must then have a per-hour unit in the vocabulary
(`MMBtu/h`, `GJ/h`, `L/h`).

```json
"x-curve-axes": {"x": "ActivePower", "y": {"rate-of": "energy_input_units"}}
```

### `x-quantity`

A unit does not always say what the number *is*. Five units in the vocabulary
name more than one quantity type:

| Unit | Quantity types |
|---|---|
| `pu` | ActivePower, ApparentPower, Conductance, Reactance, ReactivePower, Resistance, Susceptance, Voltage |
| `1` | Dimensionless, Fraction, PowerFactor |
| `ohm` | Impedance, Reactance, Resistance |
| `S` | Conductance, Susceptance |
| `m` | Elevation, Length |

`x-quantity` names the intended one. It is either a **quantity-type string** —
every ambiguous unit on the property means that quantity — or a **unit ->
quantity object**, for a property whose branches genuinely disagree:

```json
"magnitude":   { "type": "number", "x-unit": "pu", "x-quantity": "Voltage" },

"active_power": {
  "type": "number",
  "x-unit-discriminator": "power_units",
  "x-units": { "NATURAL_UNITS": "MW", "COMPONENT_BASE": "pu" },
  "x-quantity": "ActivePower"
},

"ac_setpoint": {
  "x-unit-discriminator": "ac_control",
  "x-units": { "AC_POWER_FACTOR": "1", "AC_VOLTAGE": "pu" },
  "x-quantity": { "1": "PowerFactor", "pu": "Voltage" }
}
```

#### When it is required

Only where **sibling inference** cannot settle the unit. Within a single
`x-units` map, a branch whose unit names exactly one quantity pins that quantity
for the map, and an ambiguous branch beside it means the same thing. So
`{ NATURAL_UNITS: MW, COMPONENT_BASE: pu }` needs no declaration — `MW` is
unambiguously ActivePower, therefore so is the `pu` branch. That covers the
power-family pattern every component with power fields uses.

Inference is deliberately conservative: the pin must also be a candidate for
every ambiguous branch in the same map, or nothing is inferred. This is what
keeps the `COMPONENT_MVAR` shunt bases honest. A magnetizing shunt's
`{ NATURAL_UNITS: S, COMPONENT_MVAR: MVAr, COMPONENT_BASE: pu }` would otherwise
pin ReactivePower off the `MVAr` branch, but the property is a **Susceptance** —
`COMPONENT_MVAR` stores a power at unity voltage, not the property's own
quantity. `S` is not a ReactivePower unit, so inference refuses and the schema
declares `"x-quantity": "Susceptance"`.

Declaration therefore beats inference; inference beats failure. A declaration
may resolve what inference cannot, but it may not **contradict** it — `pu`
legally names Voltage, so nothing but the sibling `MW` branch makes
`"x-quantity": "Voltage"` wrong on an `active_power`, and rule 7 rejects it.

`x-quantity` is rejected on a property whose units are already unambiguous:
`MVA` names ApparentPower and nothing else, so declaring it there is noise.

Consumers read this instead of maintaining their own lookup table. The Julia
model generator's `declared_quantity` accessors come from `x-quantity` plus
inference; it carries no quantity table of its own.

## `$ref` siblings: where annotations sit, and who reads them

Most `x-unit*` annotations in this repo sit beside a `$ref` (a property that is a
`MinMax`, say) rather than inside the referenced definition. Under OpenAPI 3.1 a
keyword beside `$ref` applies, and both code generators honor it: `description`
and `default` reach the generated code, and the `Units:` sentence in the
description is what carries the unit. `scripts/validate_units.py` reads the raw
files, so it sees the annotations wherever they sit.

One consequence to know about: the Julia generator treats an `x-` key beside a
`$ref` as a constraint and emits a per-site copy of the referenced type
(`ACBusVoltageLimits` for a `MinMax`). That is generator behavior, not a schema
error; the Julia package's own dedup pass collapses the copies.

## Selectors: one document, many files

Each `openapi-<domain>.json` selector maps a component name onto a bare `$ref`
into the schema tree, and both codegen toolchains read it directly — OpenAPI.jl
resolves cross-file `$ref` and `discriminator.mapping` values alike, each
relative to the file that carries it. A mapping inside `Core/common.json` reads
`#/$defs/X`; one inside a component file reads `../../Core/common.json#/$defs/X`;
one naming a whole sibling file reads `SingleTimeSeries.json#`. Every mapping
value carries a `#`, so it reads as a reference rather than a bare schema name.

A selector must declare **every** schema its domain reaches, including shared
types a package it depends on already owns. The generators name their output
after `components.schemas` keys; a schema that is reached but not declared has
no name to generate under, so each toolchain invents one per reference site and
a shared type silently becomes several. `scripts/check_refs.py` is that gate,
and it prints the exact entry to add.

Declaring a base package's type does not put it in this package: the Julia
generator's dedup pass replaces it with a `using` of the owning package, and the
docs generator documents it on the owner's page only.

## The description channel (`--fix-descriptions` / `--check-descriptions`)

Descriptions are the only annotation channel that reaches generated Julia/Python
code today, so **every property carrying `x-unit` or `x-units` must have a
description ending with a canonical `Units:` sentence.**

Format:

- **Plain `x-unit`:** the description ends with `Units: <x-unit>.` — e.g.
  `... Units: MVA.`
- **Discriminated (`x-units` map):** `Units: per <discriminator> — <VAL>: <unit>, ... .`
  The `<VAL>: <unit>` pairs are the `x-units` entries in map (insertion) order,
  comma-separated, joined to the discriminator name with an em dash (`—`), and
  the sentence terminates with a space + period. Example:

  ```
  Units: per level_data_type — USABLE_VOLUME: m3/s, TOTAL_VOLUME: m3/s, HEAD: m/s, ENERGY: MW .
  ```

`scripts/validate_units.py --fix-descriptions` applies this **idempotently**: it
strips any trailing `Units: ...` sentence and re-appends the current one, so
running it twice changes nothing (a stale sentence is replaced, never
duplicated); a property with no description gets one consisting solely of the
sentence. `--check-descriptions` is the CI mode and exits non-zero if any
annotated property's description is not exactly the canonical form.

## Conventions this vocabulary encodes

- **Interchange carries natural units by default, with two deliberate per-unit
  exceptions.** Branch electrical parameters (`r`/`x`/`b`/`g`) may be stored in
  per-unit *or* natural units (HVDC components excepted — natural units only), and the
  storage layer records which per row
  (GridDB `transmission_lines.parameter_units`: `COMPONENT_BASE` → `pu`,
  `NATURAL_UNITS` → `ohm`/`S`). Every component's power-family fields
  (active/reactive/apparent power, ratings, limits, ramp rates) carry the same
  option: the component's own `power_units` — required, no default — selects
  `pu` (`COMPONENT_BASE`, against that component's `base_power`) or the
  physical unit (`NATURAL_UNITS`) for every power-family field it has.
  `Core/units.json` carries the `pu` rows for `ActivePower`, `ReactivePower`,
  `ApparentPower`, and `pu/min` for `ActivePowerChangeRate` that back this. For
  every other quantity, natural units only, and `"pu"` is a model-layer
  annotation, not a stored unit.
- **Percent is banned.** Fractions and dimensionless quantities use the unit
  `"1"` and are stored as fractions (`0.95`, not `95`). There is no `"%"` unit.
- **`unit` / `units` string properties.** Any property literally named `unit`
  or `units` and typed `string` (e.g. `TimeSeries/SingleTimeSeries.json`'s
  `units`) must have a description pointing at `Core/units.json` — its value
  is a free-text unit string that must come from the vocabulary. This is
  enforced as rule 6. (`TimeSeries/TimeSeriesAssociation.json` is the `oneOf`
  wrapper over the six per-type schemas and carries no `units` property of
  its own, so it is not this rule's example.)

## Maintaining the vocabulary

To add or change a unit:

1. **Edit `Core/units.json`** — add the `quantity_kind` and/or the
   `allowed_units` `(quantity_kind, unit, to_default)` row. This is the only
   place the vocabulary is defined.
2. **Regenerate the SiennaGridDB unit registry** from the updated
   `Core/units.json` (GridDB's `scripts/generate_unit_registry.py`) so the
   database's `quantity_kinds` / `allowed_units` tables stay in sync.

Never introduce a unit spelling in a schema annotation without first adding it
to `Core/units.json`; `scripts/validate_units.py` will reject it.

## What the validator checks

`scripts/validate_units.py` (stdlib + `jsonschema` only) enforces, over every
schema JSON under `Core/`, `Operations/`, `Investments/`, `Dynamics/`
(excluding `Core/units.json` and the `openapi-*.json` specs):

1. Each schema validates against the **JSON Schema 2020-12 meta-schema**.
2. Every `x-unit` / `x-units` value is in `Core/units.json` `allowed_units`, or
   `"pu"`.
3. Every `x-unit-base` and `x-unit-discriminator` names an existing sibling
   property, and every `x-unit-discriminator` is a unit-basis tag from
   `UNIT_BASIS_DISCRIMINATORS`.
4. Every `x-units` key set exactly equals the discriminator's enum (resolving a
   `$ref` discriminator into the `common.json` files), and every value is a
   unit string; maps do not nest.
5. No `"descriptor"` keys and no `"type": null` anywhere.
6. Every `unit` / `units` string property has a description mentioning
   `Core/units.json` or the vocabulary.
7. Every property whose unit is ambiguous resolves to one quantity type:
   `x-quantity` is present where sibling inference cannot settle it, names a
   quantity registered for that unit, does not contradict what the sibling
   branches imply, and is absent where the units are already unambiguous.

The unit-field annotations add three checks, numbered as in the script:

- **Rule 8:** every `x-curve-axes` x axis names a registered quantity kind. The y
  axis names one too, or is `{"rate-of": ...}` with a unit field whose units all have
  a per-hour unit in the vocabulary.
- **Rule 14:** every `x-unit-of` names registered quantity kinds, on a string property
  whose `enum` values are all vocabulary units of those kinds.
- **Rule 15:** every `x-unit-from` names a sibling unit field, a property with
  `x-unit-of`.

It runs in CI (`.github/workflows/validate-schemas.yml`) on every push and pull
request and exits non-zero on any failure.
