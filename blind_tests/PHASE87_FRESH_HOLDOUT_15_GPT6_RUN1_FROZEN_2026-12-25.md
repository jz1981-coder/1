# Phase87 — Fresh Holdout 15: GPT-6 Run 1 Frozen Engine→Knife Predictions

Date: 2026-12-25
Repository: jz1981-coder/1
Branch: redesign/knife-diagnostic-strategy-v2
Source: 工业设备维修案例集_全量1393例.md (Library source; symptom table only)
Cases: C1241, C1242, C1244, C1245, C1246, C1247, C1248, C1250, C1251, C1253, C1254, C1256, C1257, C1258, C1259
Protocol: Knife Method Executor Protocol v2.0
Run: one GPT-6 session, answer-hidden first-action run

## 1. Freeze and integrity

- These IDs do not appear in the 14 Phase60–Phase83 frozen action files scanned for overlap.
- Only symptom-table rows were read before this freeze. The corresponding answer rows have not been opened.
- The set is separate from the Phase83 C1102–C1118 set and Phase85 C403-based holdout.
- The Engine snapshots below are simulated test snapshots constructed from symptom-only source rows. They are not claimed to be actual production Engine outputs.
- Source quality and exact-root scorability must be assessed separately after reveal.
- This is one GPT-6 run only, not three independent sessions, a Yuanbao run or technician execution.
- This file is frozen before reveal. Scoring and corrections must go in a separate report.

## 2. Executor output contract

For every case: separate observed facts/inference/unknowns; read fact IDs, mechanism IDs and falsifiable predictions; keep K operator IDs separate from D/B/Q supporting atom IDs; allow zero operators without force-fit; choose exactly one first action at the earliest unresolved physical boundary; provide at least two physically distinct result branches and different next paths; do not invent terminals, thresholds, OEM procedures, permissions or topology; state safety and restoration constraints.

## 3. Frozen predictions

### P87-01 — C1241: M08 pump hums but coolant flow at the tool tip is unstable
Engine snapshot P87-C1241-R0.
- F01: M08 is executed and the coolant pump makes a humming sound.
- F02: Stable coolant flow is absent at the tool tip/nozzle.
- Unknown: pump outlet delivery, suction condition, tank level, filter differential pressure, downstream valve/line state, actual pump rotation.
- Candidate mechanisms: M01 pump/impeller/drive failure (predicts low outlet delivery); M02 suction starvation/air ingress (predicts unstable or aerated inlet and outlet); M03 downstream filter/valve/pipe/nozzle restriction (predicts normal pump outlet but poor nozzle flow).
- Registered signals: path_boundary_unknown, signal_or_energy_chain, input_output_comparison_available.
- K selection: K04 primary; supporting atom D4.
- First action: During one normal M08 command, compare actual pressure/flow immediately at pump outlet with flow at the downstream nozzle, recording tank level and filter condition. Do not infer pump failure from sound alone.
- A: pump outlet delivery is absent/unstable → inspect suction, rotation, impeller and pump drive.
- B: pump outlet is stable but nozzle delivery is weak/absent → inspect downstream filter, valve, hose and nozzle.
- Safety: isolate before opening filters/lines; contain coolant and prevent unexpected pump start.

### P87-02 — C1242: coolant briefly returns after refill/cleaning/pump replacement, then becomes intermittent
Engine snapshot P87-C1242-R0.
- F01: coolant flow appears only briefly after refill.
- F02: nozzle cleaning does not restore stable flow.
- F03: pump replacement does not prevent recurrence after some machining time.
- Unknown: suction starvation, rising filter differential pressure, air ingress/foaming, downstream restriction or valve-state change.
- Candidate mechanisms: M01 progressive suction/filter restriction (predicts inlet condition degrades with runtime); M02 air ingress/foaming (predicts bubbles and fluctuating inlet delivery); M03 downstream restriction (predicts stable pump outlet but intermittent nozzle flow).
- Registered signals: path_boundary_unknown, signal_or_energy_chain, thermal_or_time_dependent_fault, intermittent_or_unclear.
- K selection: K04 and K06; K06 primary; supporting atoms D1, D4, D8.
- First action: Capture a continuous trend from startup through first flow loss, synchronizing pump inlet condition, outlet pressure/flow, filter differential pressure and nozzle flow; identify which variable changes first.
- A: inlet delivery/filter differential changes first → inspect tank return, suction path, filter loading and air ingress.
- B: pump inlet/outlet remain stable but nozzle flow collapses → inspect downstream valve/line/nozzle state.
- Safety: no repeated pump swaps or operation without adequate coolant; isolate before opening circuit.

### P87-03 — C1244: grinder spindle will not start; spindle-cooling-system interlock alarm
Engine snapshot P87-C1244-R0.
- F01: spindle start is inhibited.
- F02: control reports cooling-system-not-OK.
- Unknown: actual coolant flow/pressure/temperature, pump/chiller state, flow/pressure switch state and permissive input.
- Candidate mechanisms: M01 insufficient physical cooling (predicts a real flow/pressure/temperature deficit); M02 false sensor/input (predicts normal physical cooling but inconsistent permissive input); M03 upstream chiller/common-supply fault (predicts cooling-unit state abnormality).
- Registered signals: path_boundary_unknown, signal_or_energy_chain, input_output_comparison_available.
- K selection: K04 primary; supporting atom D4.
- First action: In the approved diagnostic mode, compare cooling-unit outlet condition with spindle-circuit inlet condition and the corresponding flow/pressure permissive input at the same time. Do not bypass the interlock.
- A: physical cooling is below machine requirement → trace pump, filter, valve, heat exchanger and circuit restriction.
- B: physical condition is adequate but permissive input disagrees → inspect sensor, wiring, input channel and OEM criteria.
- Safety: no interlock bypass and no spindle operation without verified cooling.

### P87-04 — C1245: chip conveyor stops after several minutes and later restarts by itself
Engine snapshot P87-C1245-R0.
- F01: conveyor initially runs.
- F02: it stops after several minutes.
- F03: it restarts after a waiting period without a reported manual reset.
- Unknown: first stop cause, thermal state, overload status, mechanical load, run-command continuity and automatic reset logic.
- Candidate mechanisms: M01 thermal/drive protection (predicts protection or temperature changes before stop); M02 chip packing/mechanical drag (predicts rising load/current before stop); M03 intermittent control/permissive interruption (predicts command loss while load/thermal state remains normal).
- Registered signals: thermal_or_time_dependent_fault, intermittent_or_unclear, path_boundary_unknown, signal_or_energy_chain.
- K selection: K04 and K06; K06 primary; supporting atoms D1, D8.
- First action: Capture a synchronized trend from normal running through first stop: run command, drive/overload status, motor current, motor/drive temperature if available, and conveyor load state; identify which variable changes first.
- A: current/load or thermal protection rises first → isolate and inspect chip packing, chain/sprocket, bearings and drive loading.
- B: command/permissive disappears while load and thermal state remain normal → trace control/sensor/command boundary.
- Safety: never reach into a moving conveyor; lockout/tagout before mechanical inspection.

### P87-05 — C1246: chip-conveyor chain has jerky motion and fluctuating noise
Engine snapshot P87-C1246-R0.
- F01: chain movement is jerky.
- F02: noise intensity fluctuates during operation.
- Unknown: chain tension/alignment, sprocket condition, chip accumulation, bearing condition and drive load.
- Candidate mechanisms: M01 uneven chain tension/worn sprocket/misalignment (predicts position-related tight/loose points); M02 localized bearing/shaft damage (predicts drag tied to one rotating support); M03 chip packing/foreign matter (predicts obstruction at one conveyor section).
- Registered signals: no K01–K19 trigger is established.
- K selection: none; no supporting atom.
- No-applicable-operator reason: the supplied facts establish a mechanical motion/load problem but do not establish an electrical, signal-chain, intermittent-contact, protection or motor-overload trigger. Do not force-fit a K operator.
- First action: After lockout/tagout and stored-energy verification, inspect the accessible chain path for chip packing, tension/alignment changes, sprocket damage and localized bearing drag; mark the chain position where resistance is found before disassembly.
- A: resistance repeats at one chain position/section → inspect chain link, sprocket and local obstruction.
- B: resistance/noise follows a shaft or bearing independent of chain position → inspect that shaft support/bearing.
- Safety: no hand contact or probing while energized; secure components against movement.

### P87-06 — C1247: CAK lathe lubrication does not arrive even after adding oil
Engine snapshot P87-C1247-R0.
- F01: lubrication is not reaching the required point.
- F02: adding oil does not restore delivery.
- Unknown: pump command/rotation, reservoir suction, outlet pressure, filter/relief/check valve, manifold and metering-point delivery.
- Candidate mechanisms: M01 pump not driven/unable to generate pressure (predicts low outlet pressure); M02 outlet pressure exists but distribution is blocked/leaking (predicts downstream loss); M03 lubrication control/metering cycle not actuating (predicts missing command/pulse).
- Registered signals: path_boundary_unknown, signal_or_energy_chain, input_output_comparison_available.
- K selection: K04 primary; supporting atom D4.
- First action: During one commanded lubrication cycle, compare pump command/rotation and outlet pressure with delivery at the first accessible distribution point; identify whether failure begins at pump or downstream.
- A: command exists but outlet pressure is absent/low → inspect pump drive, suction, filter and relief.
- B: outlet pressure is normal but downstream delivery is absent → trace manifold, metering units, check valves and branch leakage.
- Safety: isolate before opening pressure lines; use only machine-specified lubricant and pressure limits.

### P87-07 — C1248: fine filter blocks in less than half a day and stops the machining center
Engine snapshot P87-C1248-R0.
- F01: fine filter repeatedly blocks in a short operating period.
- F02: blockage causes alarm and machine stop.
- Unknown: contamination load, chip/fines source, filter grade/capacity, upstream separation performance and differential-pressure trend.
- Candidate mechanisms: M01 abnormal solids/fines load (predicts high upstream particle burden); M02 upstream separator/chip-removal failure (predicts fines bypass); M03 filter grade/capacity mismatch (predicts rapid loading despite normal contamination).
- Registered signals: thermal_or_time_dependent_fault, path_boundary_unknown, signal_or_energy_chain.
- K selection: K04 and K06; K06 primary; supporting atoms D1, D4.
- First action: Trend differential pressure across the filter from clean/serviced state through first blockage while inspecting coolant immediately upstream and downstream; record machine duty and chip-material context.
- A: upstream solids/fines are abnormal → trace separation, return flow and contamination source.
- B: upstream condition is normal but differential pressure rises rapidly → review filter grade/area, flow demand and bypass/seal installation.
- Safety: depressurize/isolate before filter service; handle contaminated coolant per site procedure.

### P87-08 — C1250: Siemens System 3 grinder reports spindle-coolant-circuit alarm
Engine snapshot P87-C1250-R0.
- F01: spindle coolant circuit alarm is active.
- F02: spindle operation is affected.
- Unknown: actual flow/pressure/temperature, pump/chiller state, sensor/permissive input and circuit restriction.
- Candidate mechanisms: M01 insufficient physical circulation (predicts low flow/pressure or abnormal temperature); M02 false monitoring switch/sensor (predicts physical condition normal but input inconsistent); M03 chiller/common supply fault (predicts upstream cooling-unit abnormality).
- Registered signals: path_boundary_unknown, signal_or_energy_chain, input_output_comparison_available.
- K selection: K04 primary; supporting atom D4.
- First action: Compare actual cooling-unit outlet and spindle-circuit inlet flow/pressure/temperature with the alarm/permissive input at the same state; do not reset repeatedly or bypass alarm.
- A: physical circulation/temperature is abnormal → trace cooling source, filter, pump, valve and spindle branch.
- B: physical circulation is normal but alarm input is not → inspect sensor, wiring, input channel and machine-specific alarm criteria.
- Safety: no spindle run with unverified cooling and no protective-interlock bypass.

### P87-09 — C1251: VP2012 lubrication-pump motor output at 220 V triggers an alarm
Engine snapshot P87-C1251-R0.
- F01: commanding/applying 220 V to the lubrication-pump motor is associated with a fault alarm.
- Unknown: exact alarm source, voltage at motor under load, motor current, insulation/continuity, output device state and pump mechanical freedom.
- Candidate mechanisms: M01 motor/cable electrical fault (predicts abnormal branch current/insulation); M02 pump seizure/excessive load (predicts high current/low speed with mechanical resistance); M03 output relay/contactor/control-channel fault (predicts source/load-side command or voltage inconsistency).
- Registered signals: functional_boundary_unclear, electrical_control_fault, path_boundary_unknown, signal_or_energy_chain, input_output_comparison_available.
- K selection: K03 and K04; K04 primary; supporting atoms D2, D4.
- First action: A qualified electrician identifies the exact alarm and captures command, voltage at output device and motor terminals, and motor current during one approved lubrication cycle; compare source and load sides at the instant of alarm.
- A: source output is correct but motor-terminal voltage/current is abnormal → inspect cable, connections, motor and pump load.
- B: command/source output is absent or unstable before motor branch → trace controller output, relay/contactor and control supply.
- Safety: live electrical measurement only by qualified personnel under approved procedures; isolate before continuity/insulation/mechanical checks; never bypass protection.

### P87-10 — C1253: centralized lubrication consumes excessive oil and coolant contains lubricant
Engine snapshot P87-C1253-R0.
- F01: lubricant reservoir consumption is unusually high.
- F02: coolant visibly contains substantial lubricating oil.
- Unknown: external leakage, metering quantity/cycle frequency, return path, seal/interface between lubrication and coolant circuits, and whether symptoms share one cause.
- Candidate mechanisms: M01 external leak/damaged lube branch (predicts visible loss without necessarily explaining coolant contamination); M02 over-delivery/metering fault (predicts excessive pump strokes/delivery); M03 internal cross-leak/interface failure (predicts oil ingress at a specific shared boundary).
- Registered signals: multiple_symptoms_or_branches, path_boundary_unknown, signal_or_energy_chain; no shared node is asserted.
- K selection: K04 primary; supporting atom D4. K02 is not selected because a common dependency is not established.
- First action: Quantify reservoir loss over a known runtime and inspect/map actual lubrication delivery points and coolant contamination entry area; trace the first physical boundary where oil leaves the lubrication system or enters coolant.
- A: external leak/over-delivery localized, with no matching coolant ingress boundary → repair that branch and separately trace coolant oil source.
- B: oil ingress localized at a shared interface/return path → inspect that interface and verify whether both symptoms share the same route.
- Safety: isolate/depressurize before opening; handle contaminated coolant appropriately; do not run production with uncontrolled lubrication loss.

### P87-11 — C1254: chip removal is difficult and conveyor motor overloads
Engine snapshot P87-C1254-R0.
- F01: chip removal is difficult.
- F02: conveyor motor overload alarm occurs.
- Unknown: chip packing/bridging, mechanical drag, motor current/phase balance, gearbox/chain condition and drive state.
- Candidate mechanisms: M01 chip accumulation/foreign matter obstructs conveyor (predicts localized resistance and elevated load); M02 chain/gearbox/bearing damage (predicts drag even after chip path cleared); M03 motor/drive/supply fault (predicts abnormal electrical input independent of obstruction).
- Registered signals: motor_overload_or_imbalance, path_boundary_unknown, signal_or_energy_chain, electrical_mechanical_coexistence.
- K selection: K04 and K07; K07 primary; supporting atoms B5, D6, D4.
- First action: After lockout/tagout, inspect trough/conveyor for packed chips or foreign matter and verify mechanical freedom; preserve the first overload record and compare it with motor-current trend from the fault event.
- A: obstruction/localized drag aligns with overload timing → clear/repair that section, then verify load/current under approved conditions.
- B: conveyor path is free but current/phase/drive state remains abnormal → qualified electrician checks motor, supply, drive and protection.
- Safety: lockout/tagout and stored-energy verification before clearing chips; do not repeatedly reset overload or raise protection settings.

### P87-12 — C1256: oil-mist extractor suction is weak and mist escapes enclosure gaps
Engine snapshot P87-C1256-R0.
- F01: extraction suction is weak during machine operation.
- F02: oil mist escapes through door/observation-window gaps.
- Unknown: capture flow, duct leakage, filter differential pressure, fan speed/rotation, impeller condition and enclosure sealing.
- Candidate mechanisms: M01 filter/collector restriction (predicts high filter differential pressure and low downstream airflow); M02 fan/drive/impeller performance loss (predicts low speed or pressure rise); M03 duct leakage/poor capture geometry (predicts normal collector performance but weak enclosure capture).
- Registered signals: path_boundary_unknown, signal_or_energy_chain, input_output_comparison_available.
- K selection: K04 primary; supporting atom D4.
- First action: Measure airflow/negative pressure at enclosure capture point and collector inlet in the same state, while recording filter differential pressure and fan speed/current; locate where suction is first lost.
- A: collector inlet/fan suction is weak with high filter differential pressure → inspect filter loading and collector internals.
- B: collector performance is adequate but enclosure capture is weak → inspect duct leakage, hood geometry, door seals and air-entry paths.
- Safety: isolate fan before opening collector; use appropriate respiratory protection.

### P87-13 — C1257: telescopic/accordion machine cover catches chips and moves with difficulty
Engine snapshot P87-C1257-R0.
- F01: protective-cover travel is obstructed or jerky.
- F02: reported possible contributors include chips, coolant exposure, wear and assembly offset; none is confirmed.
- Unknown: interference location, guide alignment, chip accumulation, wiper/seal condition, panel deformation and mounting geometry.
- Candidate mechanisms: M01 chip intrusion between panels/guides (predicts localized debris and position-specific interference); M02 rail/cover misalignment/deformation (predicts repeatable geometric binding); M03 wiper/seal wear or coolant degradation (predicts friction distributed along travel).
- Registered signals: no K01–K19 trigger is established.
- K selection: none; no supporting atom.
- No-applicable-operator reason: this is a mechanical protective-cover travel problem. No trigger for electrical layering, signal/energy transfer, intermittent electrical contact, motor load or protection action is established.
- First action: With machine stopped, isolated and secured against axis movement, inspect the accessible cover travel path for localized chip intrusion, panel damage, guide alignment and wiper/seal condition; identify exact position where resistance begins.
- A: debris is localized and geometry otherwise aligned → clean and inspect for secondary scoring.
- B: resistance persists with path clean or is distributed along travel → inspect alignment, panel deformation, guide and wiper/seal wear.
- Safety: do not push/pull cover while axes can move; follow isolation and guarding procedure.

### P87-14 — C1258: rust-colored moisture exits spindle taper air during tool change
Engine snapshot P87-C1258-R0.
- F01: air is discharged through spindle taper during tool change.
- F02: rust-colored moisture is observed in discharged air/on taper and tool holder.
- Unknown: compressed-air quality at machine inlet, dryer/drain state, local branch condensate, pipe corrosion, possible coolant ingress or valve leakage.
- Candidate mechanisms: M01 central air-drying/condensate-removal failure (predicts moisture at machine inlet); M02 local branch/low-point condensate or corrosion (predicts dry inlet but wet spindle branch); M03 local valve/seal or coolant-air interface leak (predicts moisture only during spindle blow or correlation with coolant state).
- Registered signals: path_boundary_unknown, signal_or_energy_chain, input_output_comparison_available.
- K selection: K04 primary; supporting atom D4.
- First action: During an approved tool-change diagnostic cycle, compare condensate/air-quality at machine inlet with the spindle-blow branch; determine whether moisture is present upstream or first appears locally.
- A: moisture is already present at inlet → inspect dryer, filters, drains, receiver and plant air quality.
- B: inlet air is dry but spindle branch is wet → inspect local piping low points, valve, seals and possible coolant ingress.
- Safety: isolate/depressurize before opening pneumatic lines; protect spindle taper/tools; no unregulated air or filtration bypass.

### P87-15 — C1259: air pressure falls from 0.6 MPa to 0.25 MPa during spindle blow/tool release
Engine snapshot P87-C1259-R0.
- F01: indicated pressure is about 0.6 MPa before the event.
- F02: pressure falls to about 0.25 MPa when spindle blow air operates during tool release.
- Unknown: measurement point/instrument validity, plant header pressure, machine inlet pressure, local regulator/filter, blow-valve flow, branch leakage and concurrent demand.
- Candidate mechanisms: M01 upstream supply/common-header capacity collapse (predicts pressure drop upstream of machine); M02 local regulator/filter/pipe restriction (predicts stable upstream pressure but downstream collapse); M03 excessive local blow flow or branch leak (predicts large pressure/flow event confined to blow branch).
- Registered signals: path_boundary_unknown, signal_or_energy_chain, input_output_comparison_available, measurement_context_incomplete.
- K selection: K04 primary; supporting atom D4. K11 is not selected: an unspecified measurement point is a context gap, not proof of instrument fault.
- First action: Verify measurement point/instrument, then synchronously record pressure at plant/header, machine inlet, downstream of local regulator and spindle-blow branch during one approved tool-release event; identify the first point where pressure falls.
- A: pressure falls at plant/header first → investigate supply capacity, common header, dryer/filter and concurrent demand.
- B: header remains stable but pressure falls after local regulator or only at blow branch → investigate local restriction, regulator capacity/setting, valve flow and branch leakage.
- Safety: do not exceed OEM pressure limits or bypass regulators; isolate/depressurize before line changes.

## 4. Frozen run-1 discipline tally (before reveal)

- Cases: 15.
- Exactly one primary action: 15/15.
- Explicit K primary operator selected: 13 cases.
- Explicit no-applicable-operator path: 2 cases (C1246, C1257).
- Supporting source atoms kept separate from K operator IDs: 15/15.
- Premature root-cause declarations: 0/15.
- Candidate mechanisms with falsifiable predictions: 15/15.
- At least two result branches with distinct next paths: 15/15.
- Safety/permission constraints stated: 15/15.

This is a frozen model-output discipline tally, not a score against the hidden answer key and not evidence of production Engine output.

## 5. Post-freeze reveal procedure

Only after this file is committed:
1. Open source answer rows for the 15 IDs.
2. Audit source quality and whether each case has a unique confirmed root cause.
3. Score first-action alignment, exact mechanism/root compatibility, operator choice, method contribution, field realism and safety separately.
4. Keep this frozen file unchanged; record reveal in a separate report.
5. Do not claim independent-session stability from this one run.
