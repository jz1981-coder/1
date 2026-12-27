# Phase89 — Targeted Holdout 5: Fluid-Medium and Co-Activated Branch GPT-6 Run 1 Frozen

Date: 2026-12-25
Repository: jz1981-coder/1
Branch: redesign/knife-diagnostic-strategy-v2
Protocol revision: Phase88 fluid-medium and co-activated branch repair
Source: 工业设备维修案例集_全量1393例.md (symptom table only)
Cases: C1300, C1301, C1303, C1304, C1318
Run: one GPT-6 session, answer-hidden targeted regression

## 1. Freeze and integrity

- The selected symptom rows were read from the source symptom table only. Corresponding answer rows have not been opened before this freeze.
- These IDs are separate from Phase87 C1241–C1259 and Phase88 C1260–C1279.
- Engine snapshots and candidate mechanisms are simulated from symptom-only rows; they are not claimed to be actual production Engine outputs.
- This is one GPT-6 session, not three independent sessions, not a Yuanbao run and not technician field execution.
- This set specifically targets the two Phase87 misses: medium-condition omission and a pump/motor start exposing a separate auxiliary/sensor branch.
- This file is frozen before reveal and must not be edited after scoring.

## 2. Required Phase88 behaviors

For each known fluid/air medium:
- include medium-condition assessment (identity/compatibility where applicable, viscosity/consistency, contamination, moisture/condensate, foaming/air, temperature and filterability as relevant);
- if condition is not verified, include a medium-condition request in the action pool;
- do not automatically select that request first if a more discriminating boundary exists.

For pump/motor/actuator start events:
- inventory the main load branch and all fact-supported co-activated auxiliary/sensor branches;
- compare the branches in the same event window;
- do not infer motor failure merely because the alarm coincides with motor start.

## 3. Frozen predictions

### P89-01 — C1300: C-axis motor overcurrent/overload with A/C hydraulic brake alarm during power-up
Engine snapshot P89-C1300-R0.
- F01: C-axis motor repeatedly reports overload/overcurrent during operation.
- F02: A/C hydraulic brake alarm also appears during machine power-up.
- Unknown: whether brake release pressure/flow is established, brake feedback is valid, C-axis current rises before/after brake release, axis is mechanically free, and both symptoms share a common supply/permissive.
- Candidate mechanisms:
  - M01: brake fails to release or releases late, leaving mechanical drag and elevating C-axis motor load.
  - M02: C-axis motor/drive/phase or mechanical rotary-table load fault independent of brake.
  - M03: hydraulic supply, pressure switch or brake permissive signal is abnormal, causing a coupled start/enable failure.
- Registered signals: multiple_symptoms_or_branches, shared_dependency_candidate, motor_overload_or_imbalance, path_boundary_unknown, signal_or_energy_chain.
- K selection: K02 and K07; K02 primary; supporting atoms D3, B5, D6.
- Co-activated branch assessment: relevant. Branch 1 = C-axis motor/drive load; branch 2 = A/C hydraulic brake supply/release and pressure/position confirmation. Same event window must capture motor current, brake pressure/release state and control permissive.
- First action: At the next naturally occurring safe startup/enable, capture C-axis current/drive state and the A/C brake command, physical release pressure/state and feedback together; establish which branch changes first. Do not command axis rotation against an unverified brake.
- A: brake release/pressure/feedback is not established before C-axis torque demand → trace hydraulic source, valve, brake actuator and confirmation switch.
- B: brake release is physically confirmed before current rises → investigate C-axis drive, motor phases, rotary-table mechanical load and coupling.
- Safety: keep axis disabled until brake release is verified; no forced motion or brake bypass; qualified personnel only.

### P89-02 — C1301: refrigerated air dryer dew-point alarm is high; panel indicates 12.5°C
Engine snapshot P89-C1301-R0.
- F01: dryer reports high dew point.
- F02: indicated dew point is 12.5°C.
- Unknown: inlet air moisture/load, outlet dew point, inlet/outlet temperature and pressure, refrigeration capacity, condensate drainage and sensor accuracy.
- Candidate mechanisms:
  - M01: refrigeration capacity is insufficient; predicts poor cooling/condensation and elevated outlet dew point.
  - M02: condensate drain/separator or heat-exchanger path is ineffective; predicts liquid carryover or inadequate moisture removal.
  - M03: dew-point sensor or measurement chain is inaccurate; predicts disagreement with an independent approved dew-point measurement.
- Registered signals: path_boundary_unknown, signal_or_energy_chain, input_output_comparison_available.
- K selection: K04 primary; supporting atom D4.
- Medium condition: pneumatic_air, status unknown; include moisture/condensate, temperature and contamination assessment request in the action pool.
- First action: Compare inlet and outlet pressure dew point and temperature under the same stable air load, while checking condensate discharge and the displayed sensor against an approved independent measurement.
- A: inlet dew point is already high or load is excessive → inspect upstream air source, aftercooling, receiver and demand.
- B: inlet is acceptable but outlet remains high → trace dryer refrigeration, heat exchanger, separator, drain and sensor chain.
- Safety: do not open refrigerant circuit or pressure vessel; refrigerant work and pressure-side maintenance require qualified personnel.

### P89-03 — C1303: two desiccant dryers are installed but only one drying tower remains in service
Engine snapshot P89-C1303-R0.
- F01: the system has two drying towers.
- F02: only one tower is reported to be working continuously.
- Unknown: switching sequence, tower pressure equalization, inlet/outlet valve state, purge flow, regeneration heater/blower, dew-point trend and PLC command/feedback.
- Candidate mechanisms:
  - M01: switching valve/actuator or feedback fails, preventing tower alternation.
  - M02: regeneration/purge path fails, so the standby tower cannot regenerate.
  - M03: PLC sequence, timer or permissive prevents the normal tower-switch cycle.
- Registered signals: path_boundary_unknown, signal_or_energy_chain, input_output_comparison_available, thermal_or_time_dependent_fault.
- K selection: K04 and K06; K04 primary; supporting atoms D4, D1.
- Medium condition: pneumatic_air, status unknown; include dew-point/condensate and outlet-quality request in the action pool.
- First action: During one scheduled tower changeover, compare PLC command, actual inlet/outlet valve position, tower pressure response, purge/regeneration state and outlet dew point; identify the first commanded transition that does not occur.
- A: command is present but valve/pressure transition is absent → inspect valve actuator, pilot air, valve body and position feedback.
- B: valve transition occurs but standby tower does not regenerate or outlet quality degrades → inspect purge/regeneration flow, heater/blower and sequence timing.
- Safety: isolate and depressurize before valve/adsorbent service; do not bypass dryer sequencing or deliver off-spec air to sensitive equipment.

### P89-04 — C1304: refrigerated dryer leaks refrigerant/oil, cooling capacity falls and plant air no longer meets specification
Engine snapshot P89-C1304-R0.
- F01: refrigerant and oil leakage are reported.
- F02: refrigeration capacity has declined.
- F03: compressed-air quality is below the required plant standard.
- Unknown: leak location/rate, refrigerant charge, compressor condition, evaporator/condenser temperatures, condensate drainage and measured outlet dew point.
- Candidate mechanisms:
  - M01: refrigerant circuit leakage reduces cooling capacity and moisture removal.
  - M02: refrigeration compressor/heat exchanger/airflow fault causes inadequate cooling without a primary leak.
  - M03: condensate separator/drain or dew-point measurement path fails independently or concurrently.
- Registered signals: multiple_symptoms_or_branches, path_boundary_unknown, signal_or_energy_chain.
- K selection: K04 primary; supporting atom D4.
- Medium condition: mixed pneumatic_air/refrigerant system, status suspect; include air moisture and refrigerant-circuit condition as separate evidence requests.
- First action: A qualified refrigeration technician records refrigerant-side leak evidence and operating pressures/temperatures while the air side is measured for inlet/outlet dew point and condensate discharge; identify whether cooling loss follows refrigerant loss or another heat-transfer/drain boundary.
- A: confirmed refrigerant leak/charge loss with weak cooling → repair leak and restore charge under approved procedure, then verify outlet dew point.
- B: no material refrigerant loss but cooling or condensate removal remains abnormal → inspect compressor, heat exchanger, airflow, separator and drain.
- Safety: refrigerant recovery/charging and pressure-side work only by licensed/qualified personnel; no venting or improvised topping-up.

### P89-05 — C1318: pneumatic tools lose force during high-frequency use; central supply pressure falls below 0.4 MPa
Engine snapshot P89-C1318-R0.
- F01: pneumatic tools have insufficient force.
- F02: repeated high-frequency operation causes supply pressure to fall below 0.4 MPa.
- Unknown: plant header pressure/flow, receiver storage, dryer/filter pressure drop, regulator capacity, pipe size/length, concurrent consumers and point-of-use pressure.
- Candidate mechanisms:
  - M01: compressor/header/receiver capacity is insufficient for peak concurrent demand.
  - M02: local filter/regulator/pipe restriction causes pressure drop at the tool branch.
  - M03: leakage or excessive tool consumption creates abnormal demand.
- Registered signals: path_boundary_unknown, signal_or_energy_chain, input_output_comparison_available, thermal_or_time_dependent_fault.
- K selection: K04 primary; supporting atom D4. K06 is not selected unless the Engine records an intermittent/time-window signal beyond the known demand-correlated pressure drop.
- Medium condition: pneumatic_air, status unknown; include moisture, oil carryover, filter loading and pressure-quality assessment in the action pool.
- First action: Under a representative approved high-frequency tool cycle, synchronously record header, receiver outlet, branch regulator outlet and point-of-use pressure/flow; compare the pressure drop and recovery at each boundary while logging concurrent demand.
- A: header/receiver pressure falls first → assess compressor capacity, receiver volume, control staging and concurrent demand.
- B: header remains stable but branch/tool pressure falls → inspect local filter, regulator, pipe sizing, leaks and fittings.
- Safety: do not raise pressure beyond tool/plant ratings; isolate and depressurize before changing pneumatic lines.

## 4. Frozen discipline tally (before reveal)

- Cases: 5.
- Explicit primary K operator: 5/5.
- Co-activated branch assessment explicitly relevant: 1/5 (C1300); the other four do not establish a motor-start/sensor-branch trigger.
- Fluid/air medium-condition assessment included: 4/5 (C1301, C1303, C1304, C1318).
- Exactly one first action per case: 5/5.
- Distinct result branches: 5/5.
- Safety constraints: 5/5.

This is a frozen GPT-6 run, not a score against hidden answers or proof of production Engine output.

## 5. Post-freeze reveal procedure

Only after this file is committed, open the answer rows for these five IDs. Score:
- whether the fluid/air condition branch was represented in the action pool;
- whether the first action tested the earliest source/inlet/conditioning/outlet boundary;
- whether the C1300 action inspected both the C-axis load and co-activated hydraulic brake/sensor branch;
- exact mechanism/root compatibility where source evidence is sufficiently specific;
- field realism and safety.

Do not overwrite this file after reveal.
