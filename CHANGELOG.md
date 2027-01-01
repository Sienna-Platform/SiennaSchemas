# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
This project is pre-1.0; any release may change schemas incompatibly.

## [Unreleased]

### Added

- Inverter models: `RenewableEnergyConverterTypeC` (REGC_C); `ActiveRenewableControllerAD`,
  `ReactiveRenewableControllerAD` and `RECurrentControlD` (REEC_D); `ActiveOuterBESSController`
  and `ReactiveOuterBESSController` for batteries; `ActiveGridFormingControllerA`,
  `ReactiveGridFormingControllerA`, `GridFormingVoltageControllerA` and `GridFormingConverter`
  (REGFM_A1); `ActiveGridFormingControllerB`, `ReactiveGridFormingControllerB`,
  `GridFormingVoltageControllerB` and `LimitedPLL` (REGFM_B1).
- Synchronous machine models: the machines `GENTPJ` and `GENQEC`, the exciters `ESST3A`, `ESAC7C`,
  `ESST4C` and `REXS`, and the governors `GGOV3`, `HYG3`, `HYGOV4` and `HYGOVR`.
- `DynamicGenerator.R_comp` and `X_comp`, default 0: the voltage compensation of the exciter.
- `Plant_Flag` in the two `AB` renewable controls, default `true`. `false` is a unit without a
  plant control.
- `T_freq`, default 0.02 s, in `ActiveRenewableControllerAB`, `IEEEST`, `PSS2A`, `PSS2B` and
  `PSS2C`: the time constant of the measured bus frequency.
- `T_vlag`, default 0.001 s, in `RenewableEnergyConverterTypeA` and
  `AggregateDistributedGenerationA`: a lag of the voltage that sets the direction of the current.
- `RECurrentControlB.Ke`, default 0: the part of the current limit for the charge of a battery.

### Changed

- **Breaking:** `ActiveRenewableControllerAB.branch_id_control` is a string, as in
  `ReactiveRenewableControllerAB`.
- **Breaking:** `FixedFrequency.frequency` is in per unit of the system frequency, not in Hz, with
  default 1.0. A document with 60.0 must change to 1.0.
- **Breaking:** `DEGOV1.droop_flag`, `GeneralGovModel.R` and `ActiveRenewableControllerAB.T_pord`
  are required.
- The plant control fields of the two `AB` renewable controls are optional and have defaults.
- `P_ref` of `SteamTurbineGov1`, `TGTypeI` and `TGTypeII` has the default 1.0.

## [0.6.1] - 2026-12-18

0.6.1 adds units to the vocabulary. Documents written at 0.6.0 read at 0.6.1.

### Added

- Vocabulary: `GJ/MWh` on `HeatRate`, `m3/h` and `km3/h` on `VolumeFlowRate`, and the
  quantity kind `VolumePerEnergy` (`m3/MWh`, `L/MWh`, `km3/MWh`). An `EnergyInputCurve` can
  have any `energy_input_units`: `MMBtu`, `GJ`, `L`, `m3` or `km3`. With these units, each
  of its curve types has a vocabulary unit when its `power_units` is `NATURAL_UNITS`: a rate
  per hour for `INPUT_OUTPUT`, and an amount per MWh for `INCREMENTAL` and `AVERAGE_RATE`. A
  `COMPONENT_BASE` curve has an x axis in pu, and no vocabulary unit states its y axis.

## [0.6.0] - 2026-12-17

0.6.0 starts a new compatibility line. Documents written at 0.5.x do not read at 0.6.0;
regenerate them with a current producer, including cached test systems. The input schemas no
longer carry solved power flow state, setpoints are separate from solved outputs, `FuelCurve`
is now `EnergyInputCurve`, and `HybridPowerPlant` replaces `HybridSystem`.

### Added

- `HydroPowerPlant.unit_group_map`
- `EnergyInputType` (`FUEL`, `HEAT`) and the optional `EnergyInputCurve.energy_input_type`,
  default `FUEL`, which says what the curve's input is.
- `EnergyInputCurve.energy_input_cost_units`, required: the unit of `energy_input_cost` and
  its time series, a vocabulary unit of `CostPerEnergyInput` or `CostPerVolume`. It may differ
  from `energy_input_units`, such as a heat rate in `MMBtu` priced in `USD/GJ`.
- Vocabulary: `EnergyInput` (`MMBtu`, `GJ`), `EnergyInputRate` (`MMBtu/h`, `GJ/h`) and
  `CostPerEnergyInput` (`USD/MMBtu`, `USD/GJ`), and `L`, `L/h` and `USD/L` on `Volume`,
  `VolumeFlowRate` and `CostPerVolume`, for fuel counted by volume.
- Unit annotations for data that states its own unit: `x-unit-of` makes a string property a
  unit field whose values are the vocabulary units of its quantity kinds, with no `enum`,
  `x-unit-from` gives a number the unit of a sibling unit field, and an `x-curve-axes` axis
  can be `{"rate-of": <unit field>}`. `validate_units.py` checks them as rules 14, 15 and 8.
- `LogicalGenerationUnit`, a market-facing unit that the operator dispatches and commits as one
  resource, such as one configuration of a combined cycle plant. It carries the
  `ThermalMultiStart` fields without `dynamic_injector`.
- `DuctFiring` and the optional `CombinedCycleBlock.duct_firing`, default empty: per steam
  turbine of the block, the extra output from duct firing, in MW, and its fuel curve.
- `HeatLossCurve`: heat loss as a function of power output, the heat counterpart of
  `LossCurve`. The x axis follows `power_units`; the y axis is `energy_input_units` per hour.
- The optional `CombinedCycleBlock.hrsg_heat_loss`, a `HeatLossCurve`: the heat each HRSG
  loses as a function of the output of each committed CT that feeds it. Absent means no loss.
- `SynchronousCondenser.control_mode`, with the new `SynchronousCondenserControlMode` enum
  (`UNDEFINED`, `FIXED`, `VOLTAGE`, `REACTIVE_PLANT`, `REACTIVE_VSC`, `REACTIVE_FACTS`; default
  `UNDEFINED`), and `SynchronousCondenser.reactive_power_range_limits`. `FIXED` requires a
  non-null `reactive_power_setpoint`. The reactive modes require `reactive_power_range_limits`.
  `VOLTAGE` holds the `voltage_setpoint` of the regulated bus.
- `InterconnectingConverter.reactive_power_setpoint` (nullable), required when `ac_control` is
  `AC_REACTIVE_POWER`.

### Removed

- **Breaking:** `HybridSystem`. `HybridPowerPlant` replaces it; see Changed.
- **Breaking:** The solved power flow state. The input schemas no longer carry power flow
  results; the outputs carry them. A document that sets these fields no longer validates:
  - `ACBus.magnitude` and `angle`. `ACBus.voltage_setpoint` is the only bus voltage input.
  - `active_power_flow` and `reactive_power_flow` on `Line`, `TransformerCircuit`,
    `DiscreteControlledACBranch`, `GenericArcImpedance` and `SeriesCompensator`.
  - `active_power_flow` on `TwoTerminalLCCLine`, `TwoTerminalVSCLine` and `TModelHVDCLine`.
  - `TwoTerminalLCCLine.rectifier_delay_angle` and `inverter_extinction_angle`. The angle
    limits stay.
  - `dc_current` on `TwoTerminalVSCLine` and `InterconnectingConverter`, and
    `InterconnectingConverter.active_power`.
  - `FACTSControlDevice.reactive_power_required`.
- **Breaking:** `InterconnectingConverter.dc_voltage_setpoint`. The DC voltage target is the
  `voltage_setpoint` of the converter's `dc_bus`.

### Changed

- Descriptions state what a field holds, not how a model uses it. The `available`, investment
  unit size, `power_systems_type`, `LoadConformity` and `PowerLoad` descriptions lose their
  model usage text. Two dynamics descriptions are corrected: `HydroTurbineGov.q_nl` is the
  no-load water flow, and the `AggregateDistributedGenerationA` voltage reference names no
  package.
- **Breaking:** `FuelCurve` is now `EnergyInputCurve`, so one curve can describe fuel a device
  burns or heat it receives, such as a steam turbine fed by a heat recovery steam generator.
  Its `variable_cost_type` tag is `ENERGY_INPUT` (was `FUEL`), and its properties are
  `energy_input_cost`, `energy_input_units` and `startup_energy_input_offtake` (were
  `fuel_cost`, `fuel_units` and `startup_fuel_offtake`). `FuelUnit` is removed:
  `energy_input_units` is a unit string from the vocabulary, so `MMBTU` is now `MMBtu`.
- **Breaking:** `EnergyInputCurve.energy_input_cost` is required and holds the price either way:
  a number, or a `ScalarTimeSeriesReference` (`{"association_id": <id>}`) to a time series.
  `fuel_cost_time_series` is removed.
- Documented that each CT in a `CombinedCycleAssociation` feeds a single HRSG; a CA can
  still receive from several.
- Documented that numeric time-series feature values use JSON token spelling
  to distinguish integers from floats. Updated fixture validation to check
  the expected Python types of time-series feature values.
- **Breaking:** `HydroTurbine.efficiency` and both modes of `HydroPumpTurbine.efficiency` must be
  in (0, 1.0]. A zero efficiency or one above 1.0 no longer validates.
  `HydroPumpTurbine.efficiency` is now a `TurbinePumpEfficiency`, a new shared type that carries
  the bounds; other `TurbinePump` fields are unchanged.
- **Breaking:** `HybridPowerPlant` replaces `HybridSystem`. It is a plant supplemental
  attribute, like `RenewablePowerPlant`, and goes in `SystemDocument.supplemental_attributes`.
  Its members are full components on their own buses, each linked by a `PlantAssociation` row
  with `group_index` 1. The plant has one point of common coupling, at its required `bus`.
  It keeps `interconnection_rating`, the input, output and reactive power limits,
  `interconnection_efficiency`, and an optional `operation_cost`. These fields are in natural
  units only (MVA, MW, MVAr). The member fields (`thermal_unit`, `electric_load`, `storage`,
  `renewable_unit`), `available`, `status`, `active_power`, `reactive_power`,
  `remote_regulated_bus` and `dynamic_injector` are removed; each member carries its own.
  `base_power`, `power_units` and `interconnection_impedance` are also removed.
- **Breaking:** `active_power` and `reactive_power` are renamed `active_power_setpoint` and
  `reactive_power_setpoint` on `ThermalStandard`, `ThermalMultiStart`, `HydroDispatch`,
  `HydroTurbine`, `HydroPumpTurbine`, `RenewableDispatch`, `RenewableNonDispatch`,
  `EnergyReservoirStorage` and `Source`. `LogicalGenerationUnit` has the same two setpoints.
  `SynchronousCondenser.reactive_power` is renamed `reactive_power_setpoint`. The active and
  reactive power setpoints are required and nullable: `null` means that the source gives no
  setpoint. The `Source` setpoints have no `0.0` default.
  `HydroPumpTurbine.active_power_pump` is renamed `active_power_pump_setpoint`, an optional
  number with a `0.0` default.
- **Breaking:** Setpoint field changes:
  - `RenewableDispatch.power_factor` and `RenewableNonDispatch.power_factor` are
    `power_factor_setpoint`, now nullable like the other injection setpoints and limited to
    [0, 1].
  - `DCBus.magnitude` is `voltage_setpoint`, now nullable: `null` when no device regulates the
    DC voltage of the bus. `voltage_setpoint` and `voltage_limits` are in kV, not per unit,
    like the voltages of the other HVDC components.
  - `AreaInterchange.active_power_flow` is `scheduled_transfer`.
  - `TwoTerminalGenericHVDCLine.active_power_flow` is `active_power_setpoint`.
  - `TwoTerminalVSCLine.reactive_power_from`/`_to` are `reactive_power_setpoint_from`/`_to`, now
    nullable and required when the AC control mode of that side is `AC_REACTIVE_POWER`.
  - `SwitchedAdmittance.solved_admittance` is `admittance_setting`. It must be a number in
    `FIXED` mode, also when `control_mode` is omitted and defaults to `FIXED`.
- **Breaking:** `InterconnectingConverter.dc_control` and `ac_control`, and the four control
  modes of `TwoTerminalVSCLine`, are required. `VSCACControlModes` and `VSCDCControlModes` have
  a new `UNDEFINED` value, like the other control-mode enums: the input data gives no mode,
  and then no mode-selected setpoint is required.
- **Breaking:** `AC_REACTIVE_POWER` no longer means a fixed power factor. The new
  `AC_POWER_FACTOR` value of `VSCACControlModes` selects the power factor setpoints of
  `TwoTerminalVSCLine` and `InterconnectingConverter`. Under any other mode, these setpoints
  must be `null` or absent.
- **Breaking:** The mode-selected setpoints of `TwoTerminalLCCLine`, `TwoTerminalVSCLine` and
  `InterconnectingConverter` must be `null` or absent when the control mode does not select
  them. A document that sets a value for an unselected setpoint no longer validates.
- **Breaking:** The mode-selected bands follow the same rule as the setpoints. The
  `TransformerCircuit` bands (`tap_ratio_limits`, `phase_angle_limits`,
  `controlled_voltage_limits`, `controlled_reactive_power_flow_limits` and
  `controlled_active_power_flow_limits`), `SwitchedAdmittance.voltage_limits` and
  `reactive_power_range_limits`, and `SynchronousCondenser.reactive_power_range_limits` are
  nullable. Each band must be `null` or absent when the control mode does not select it.
- The descriptions of `ACBus.voltage_setpoint`, the load demands, and the transformer and LCC
  taps separate the input values from the solved outputs.
- **Breaking:** The `inflow`, `outflow` and `spillage_limits` of a `HEAD` `HydroReservoir` are in
  `m3/s`, not `m/s`, like the two volume types. The level fields stay in `m`.

## [0.5.0] - 2026-11-13

0.5.0 starts a new compatibility line. Documents written at 0.4.x do not read at 0.5.0;
regenerate them with a current producer, including cached test systems. Dynamics is now a
full model of the domain: every PowerSystems.jl dynamic injection type has a schema, and
`SystemDocument` carries dynamic injections.

### Added

- `SystemDocument` carries dynamic injections and their function blocks. `DynamicGenerator` and
  `DynamicInverter` name their function blocks by integer id, and a static injection device names
  its dynamic injection in `dynamic_injector`. A function block uses the base of its dynamic
  injection and has no `base_power`.
- The eight remaining dynamic injection types: `SingleCageInductionMachine`,
  `SimplifiedSingleCageInductionMachine`, `GenericDER`, `AggregateDistributedGenerationA`,
  `CSVGN1`, `ActiveConstantPowerLoad`, `DynamicExponentialLoad`, and `PeriodicVariableSource`.
- `scripts/dynamic_links.py` checks the links between dynamic injections, function blocks and
  static devices.
- `scripts/dynamic_links.py` treats `base_machine` on a saturation machine as an owner link. A base
  machine has exactly one owner: one saturation machine or one dynamic injection. `base_machine`
  names a `RoundRotorMachine` for `RoundRotor*` and a `SalientPoleMachine` for `SalientPole*`.
- `ACBus.voltage_setpoint` (nullable, pu on `base_voltage`): the target of every device that
  regulates the bus, at the bus or from a remote terminal.
- `remote_regulated_bus` (nullable bus ID, default `null` = the device's own bus) on
  `ThermalStandard`, `ThermalMultiStart`, `HydroDispatch`, `HydroTurbine`, `HydroPumpTurbine`,
  `RenewableDispatch`, `EnergyReservoirStorage`, `HybridSystem`, `Source`, and
  `SynchronousCondenser`.
- `TransformerCircuit.regulated_bus` (nullable bus ID) and `regulated_bus_orientation`, with the
  new `TransformerRegulationOrientation` enum (`UNDEFINED`, `FROM`, `TO`).
- Optional `rating_b` and `rating_c` on `DiscreteControlledACBranch`, matching `Line` and
  `TransformerCircuit`.
- Required `discount_rate`, `inflation_rate` and `interest_rate` on `TechnologyFinancialData`.
  Each technology carries the rates used to convert its costs to a net present value in the
  model base year. A portfolio with one common rate repeats it on every technology.
- Optional `per_unit_of` on the six time series types. It names the field on the owning
  component that the values are a fraction of when `unit_system` is `COMPONENT_BASE`.
- `km3` as a `Volume` unit in `Core/units.json`.

### Removed

- `PortfolioFinancialData` and `PortfolioDocument.financial_data`. Portfolio-wide financial
  parameters are modeling assumptions, not data: the rates move to `TechnologyFinancialData`
  and the base year belongs to the consuming model. Documents carrying `financial_data` no
  longer validate; regenerate them with a current producer.
- `monitored_components` on `PlannedOutage`. A planned outage is not a contingency; only
  `FixedForcedOutage` and `GeometricDistributionForcedOutage` carry monitored components.
- The device-level AC voltage setpoints: `FACTSControlDevice.voltage_setpoint` and
  `voltage_setpoint_units`, `InterconnectingConverter.ac_voltage_setpoint`, and
  `TwoTerminalVSCLine.ac_voltage_setpoint_from`/`_to`. A regulating device holds the
  `voltage_setpoint` of the bus it regulates.

### Changed

- `HydroTurbineGov.R`, the permanent droop, is renamed `R_BIG`. `HydroTurbineGov.r`, the
  temporary droop, is renamed `R_SMALL`. Both are in per unit. Generators that fold case
  gave `R` and `r` the same name. Documents that use `R` or `r` no longer validate.
- Dynamics directories and properties use the CGMES Dynamics names, for example `AVR/` is
  `ExcitationSystemDynamics/` and `avr` is `excitation_system_dynamics`. Inverter properties use
  IEC 61400-27-1 block names: `limiter` is `current_limitation` and `freq_estimator` is
  `reference_frame_rotation`. `OuterControl/` is split into `ActivePowerControl/` and
  `ReactivePowerControl/`.
- `frequency_ref` replaces `omega_ref` and is in Hz on `DynamicGenerator`, `DynamicInverter`,
  `AggregateDistributedGenerationA` and `ActiveConstantPowerLoad`. `FixedFrequency.frequency`
  is in Hz and has no default. The filter and PLL cutoff frequencies of the inverter function
  blocks are in Hz.
- All schemas and the strict bundles use JSON Schema 2020-12. A consumer that validates with a
  draft-07 validator must change to a 2020-12 validator.
- `Units:` sentences in descriptions always follow a full stop.
- `ACBus.bustype` is a classification only: a `PV` bus has in-service generation that
  regulates voltage, at this bus or at its `remote_regulated_bus`. The held voltage is the
  regulated bus's `voltage_setpoint`, and `magnitude` is the solved value.
- `FACTSControlDevice.regulated_bus_number` and `SwitchedAdmittance.regulated_bus_number` are
  replaced by `remote_regulated_bus`, a nullable bus ID instead of a bus number with 0 for local.
- `InterconnectingConverter.remote_bus_control` and
  `TwoTerminalVSCLine.remote_bus_control_from`/`_to` are renamed `remote_regulated_bus` and
  `remote_regulated_bus_from`/`_to`, and hold bus IDs instead of bus numbers.
- `TransformerCircuit.regulated_bus_number`, a signed bus number, is replaced by
  `regulated_bus` and `regulated_bus_orientation`. A null `regulated_bus` requires an
  `UNDEFINED` orientation.
- `rating_b` and `rating_c` on `Line`, `TransformerCircuit`, and `DiscreteControlledACBranch`
  are described as the short-term (PSS/E Rate B) and emergency (Rate C) thermal ratings.
- `GenericArcImpedance.r` and `x` are per-unit on `base_power` only, and `parameter_units` is removed.
  The component is an equivalent produced by network reduction, not equipment, and its arc may join buses at different voltage levels.
  Ohms on such an arc depend on which end's base voltage is chosen, and the two choices differ by the squared voltage ratio, so neither is correct.
  The schema now matches `DiscreteControlledACBranch`, whose `r` and `x` are also per-unit only.
  This is a breaking change: a document that sets `parameter_units` no longer validates.
- `StorageTechnology.storage_tech` is optional with a documented default of `OTHER_CHEM`,
  matching the consumer data model.
- `SeriesCompensator` is a fixed series capacitor or reactor (the CIM `SeriesCompensator`)
  with constant `r` and `x`. An optional `bypassed` flag (default `false`) shorts it into a
  zero-impedance tie. `control_mode`, `reactance_limits`, `active_power_flow_setpoint` and
  `SeriesCompensatorControlMode` are removed; documents that set them do not read.

## [0.4.0] - 2026-10-27

0.4.0 starts a new compatibility line. Timestamps follow the OpenAPI Format Registry: a
`date-time` always carries a time zone, and a time series timestamp without one is a
`date-time-local`. Documents written at 0.3.x do not read at 0.4.0; regenerate them with a
current producer.

### Changed

- `initial_timestamp` on `SingleTimeSeries`, `Deterministic`,
  `DeterministicSingleTimeSeries`, `Probabilistic` and `Scenarios` is one of two RFC 3339
  forms: `date-time`, with `Z` or a UTC offset, or `date-time-local`, with no offset (a wall
  clock that names no instant). Each form has a `pattern`, because JSON Schema treats
  `format` as an annotation. The patterns allow at most 3 fractional-second digits and
  uppercase `T` and `Z` only.
- `time_reference` now fixes the form of `initial_timestamp`: `zoneless` requires
  `date-time-local`; `utc` requires `Z` or `+00:00` (RFC 3339 gives `-00:00` the meaning
  "offset unknown"); a fixed offset or an IANA zone name requires `date-time`. With no
  `time_reference`, either form is accepted, and no zone is assumed.
- `DataSource.retrieved_at` and `published_at` stay `date-time` and gain the same offset
  `pattern`: a data source records an instant, so these fields always carry a time zone. A
  value without an offset, which 0.3.x validators accepted, is now rejected.

### Fixed

- `scripts/validate_fixtures.py` checks `pattern` with ECMA-262 semantics, as JSON Schema
  requires. Python's `re` let `$` match before a trailing newline and `\d` match any Unicode
  digit. The gate now depends on `regress`.

## [0.3.0] - 2026-10-26

0.3.0 starts a new compatibility line. Documents written at 0.2.x do not read at 0.3.0;
regenerate them with a current producer, including cached test systems.

### Added

- `SeriesCompensator`, a branch with one series reactance: a series capacitor or reactor, a
  thyristor-controlled or a static synchronous series compensator. Its `control_mode`
  (`SeriesCompensatorControlMode`) is `FIXED`, `BYPASSED`, `DISPATCHABLE` or
  `ACTIVE_POWER_FLOW`; the last two require `reactance_limits`, and `ACTIVE_POWER_FLOW` also
  `active_power_flow_setpoint`.
- `CurrentLossCurve`, a loss curve of active power against current (MW against kA in natural
  units).
- `IntervalAlignment` (`PERIOD_BEGINNING`, `PERIOD_MIDPOINT`, `PERIOD_ENDING`) and an optional
  `interval_alignment` (default `PERIOD_ENDING`) on `SingleTimeSeries`, `Deterministic`,
  `DeterministicSingleTimeSeries`, `Probabilistic`, and `Scenarios`. The value is record-only.
- `Area.scheduled_net_interchange` (nullable, follows `power_units`; positive means export) and
  `Area.out_of_area_load_ids`.
- `InterconnectingConverter.rated_dc_voltage` and `rated_ac_voltage` (kV, default 0.0 =
  unspecified).
- An optional `license` on `DataSource`: an SPDX identifier, a license name, or a URL.
- The release workflow also sends `schema-release` to SiennaGridDB.

### Changed

- `XY_Coords` is renamed to `TwoDimensionalFunctionPoint`. The old name was easy to confuse with
  geographic coordinates. Consumers that name the generated type must use the new name.
- `FuelCurve.fuel_units` is required. Its type is the new `FuelUnit` enum (`MMBTU`, `GJ`), and
  `fuel_cost` is priced per one `fuel_units`.
- `InterconnectingConverter.loss_function` is a `CurrentLossCurve`, not a `LossCurve`. The wire
  shape does not change, but natural-units coefficients now mean MW against kA.
- Seven DC current fields are in kA, not A: `InterconnectingConverter.dc_current` and
  `max_dc_current`, `TwoTerminalVSCLine.dc_current`, `max_dc_current_from` and
  `max_dc_current_to`, `TwoTerminalLCCLine.current_transfer_setpoint`, and
  `TModelHVDCLine.base_current`. An old value still validates but reads 1000 times too large.
  The "no limit" default of the three `max_dc_current*` fields changes from `1e8` to `9999.0`.
- `HydroTurbine.efficiency` and `HydroPumpTurbine.efficiency` are annotated as a `Fraction`
  (unit `1`).
- `interval_alignment` is a reserved time series feature name.

## [0.2.0] - 2026-10-05

### Added

- The full dynamic generator and dynamic inverter component families. The files are in one
  subfolder per role (`AVR/`, `Machine/`, `PSS/`, `Shaft/`, `TurbineGov/`, `Converter/`,
  `DCSource/`, `Filter/`, `FrequencyEstimator/`, `InnerControl/`, `OuterControl/`,
  `OutputCurrentLimiter/`).
- `OperationalFlowLimit` and an optional `operational_flow_limit` on `Line`,
  `DiscreteControlledACBranch`, `TransformerCircuit`, `GenericArcImpedance`, and the three
  two-terminal HVDC lines.
- `switching_times` on `ThermalStandard` and `ThermalMultiStart`.
- Shared voltage control: `VoltageControlAssociation`, `ReactivePowerSharing`, and
  `VoltageDroopControl`.
- Unit annotations for cost and loss curves (`x-curve-axes`, `x-curve-output`,
  `x-curve-dimension`).
- `check_refs.py` checks that each tagged `oneOf` variant pins its discriminator with `const`.
- The release workflow sends `schema-release` to the model-package repositories.
- `schema_version` on `SystemDocument` and `PortfolioDocument`, and `docs/VERSIONING.md`
  defining the compatibility line and the reader rule.

  A document had no record of the schema that wrote it, so a reader built from an older release
  either dropped the newer rows silently or failed at an unrelated place with `extra field`.
  The stamp lets a reader compare versions before decoding and refuse with a message naming
  both. `scripts/check_compat.py` classifies the schema diff since the last tag, so the version
  number reflects whether documents stay readable.

### Changed

- `schema_version` is required on both documents. Documents written before this change have no
  stamp and must be regenerated with a current producer.
- A field whose unit changed with a mode enum is now one field per physical quantity, each with
  a fixed unit. For example, `TransformerCircuit.control_limits` and
  `controlled_quantity_limits` become five `*_limits` bands.
- HVDC impedance, voltage, and voltage-droop fields are natural units only. `parameter_units`
  and `dc_voltage_units` are removed.
- The HVDC lines lose `active_power_limits_from`/`_to`. The generic and LCC lines gain
  `rating`, `rating_from`, and `rating_to`. `TransformerCircuit.rating` is required.
- Existing dynamics files moved into the role subfolders, so their `$ref` paths changed.

### Removed

- `Operations/Branch/MonitoredLine.json`. Use `Line.operational_flow_limit`.
- `GenericArcImpedance.max_flow`. Use `operational_flow_limit`.
- `scripts/check_psy_parity.py` and its CI step. The gate compared the schemas against a
  PowerSystems.jl branch, so each schema change needed a matching PowerSystems.jl branch. It
  did not show whether a release breaks PowerSystems.jl (issue #72).
- `Investments/SupplementalAttributes/TopologyMapping.json`, and its entry in the
  `openapi-investments` selector.

  It stored "the mapping between a zone and the associated buses in the base system" — and
  neither half of that is the portfolio's to record any more. A portfolio has no `Zone`: the
  schema never defined one, and `PowerSystemsInvestmentsPortfolios.jl` is removing its own
  `Node`/`Zone` in favour of using the base system's topology directly. The buses are in the
  base system, where each `ACBus` already names its `area`, so a `TopologyMapping` restated
  that membership in a second place nothing kept in sync.

  It was also the only supplemental attribute that would have had to describe a component in
  a *different* document. `PowerOpenAPIModels.jl`'s `add_supplemental_attribute!` rejects a
  component id that is not in the document it is adding to, so the attribute had no
  attachable target once `Zone` was gone.

  Nothing produced it: the RTS-GMLC tutorials emit none in either language, and the PSIP
  parity gate now reports `TopologyMapping` alongside `Node` and `Zone` as PSIP-side types
  pending removal.

### Fixed

- `validate_units.py --fix-descriptions` is idempotent on a `Units:` sentence with no final
  period. It appended a second sentence before.

## [0.1.0] - 2026-09-12

First release. Definitions for the power system data model, in six groups — grid topology and
equipment, costs and curves, investment planning, machine dynamics, time series, and the shared
basics — each generated as its own package for Python, Julia, and SQL.

### Added

- `NonSequentialTimeSeries.timestamps_uri` — a locator for the series' explicit time axis, the
  counterpart of `uri` for the values. Optional, so a producer that predates it stays valid, and
  present on no other type.

  It exists so an irregular series can be restored from a document. Without it the document says
  which values a row has but not which of the store's time axes they sit on, and the store cannot
  supply the answer: arrays are content-addressed, so two irregular series with byte-identical
  values on different axes share one stored array and only the store's own `timestamps_hash`
  distinguishes them. A locator rather than the vector itself because the axis is shared — a
  cohort names it once each, where inlining the timestamps would repeat the whole vector per row.

### How to consume it

The release tarball ships the schema tree as authored: the domain schemas, `Core/units.json`,
and the `openapi-<domain>.json` selectors. There is nothing to build first — both codegen
toolchains resolve the `$ref` graph across files themselves, selectors included. A consumer
records the tag it generated from in its own `.schema-version`.

Every numeric property carries its unit twice: as an `x-unit` annotation, and as a canonical
`Units:` sentence at the end of its description. The sentence exists because neither toolchain
renders vendor extensions, so it is the only channel that survives into generated code.

### Known limitations

- **Dynamics is a sample, not yet a model of the domain.** Seven component schemas: one
  machine, one turbine governor, one excitation system, and four renewable-inverter
  controllers. The rest of the family is deferred by design, and dynamics supertypes are
  excluded from the PowerSystems.jl parity gate.
- **Investments diverges from PowerSystemsInvestmentsPortfolios.jl.** `Node` and `Zone` have no
  schema; `RequirementAssociation` has no matching struct; several technology types differ in
  fields and units. The parity gate reports this and is deliberately non-blocking.
- **The unit-quantity pairing rule needs a SiennaGridDB checkout** and skips silently without
  one, so a green CI run is not evidence that it holds.

[Unreleased]: https://github.com/Sienna-Platform/SiennaSchemas/compare/v0.6.1...HEAD
[0.6.1]: https://github.com/Sienna-Platform/SiennaSchemas/releases/tag/v0.6.1
[0.6.0]: https://github.com/Sienna-Platform/SiennaSchemas/releases/tag/v0.6.0
[0.5.0]: https://github.com/Sienna-Platform/SiennaSchemas/releases/tag/v0.5.0
[0.4.0]: https://github.com/Sienna-Platform/SiennaSchemas/releases/tag/v0.4.0
[0.3.0]: https://github.com/Sienna-Platform/SiennaSchemas/releases/tag/v0.3.0
[0.2.0]: https://github.com/Sienna-Platform/SiennaSchemas/releases/tag/v0.2.0
[0.1.0]: https://github.com/Sienna-Platform/SiennaSchemas/releases/tag/v0.1.0
