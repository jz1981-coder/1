# Phase83 — Polymer/Rubber/Packaging Process 15-Case Blind First-Action Reveal and Score

Date: 2026-12-25  
Repository: `jz1981-coder/1`  
Branch: `redesign/knife-diagnostic-strategy-v2`  
Frozen actions: `blind_tests/PHASE83_POLYMER_RUBBER_PACKAGING_15_CASES_FROZEN_ACTIONS_2026-12-25.md`

## 1. Integrity and scoring

The first actions were committed before answer rows were opened. This is one answer-hidden first-pass run, not repeated independent sessions or multi-round technician execution.

- **Strong:** directly tests the physical boundary containing the recorded mechanism and has useful result branches.
- **Partial:** direction is related but misses a key discriminator.
- **Unscorable exact root:** the source is generic, summary-only, unverified or does not establish a unique confirmed cause; first-action quality can still be assessed.

## 2. Reveal and first-action review

| Case | Recorded mechanism/result | Frozen first-action assessment |
|---|---|---|
| C1102 | Stretch-wheel driven-end bearings were damaged, creating abnormal resistance during loaded stretching; another similar symptom may involve a locating pin or exhaust valve. | **Strong.** Same-cycle air supply, rod command/stroke, current and preform comparison directly separates actuator/mechanical binding from blow-air/process issues. |
| C1103 | Discharge-door structure was prone to blockage, door opening angle was unsuitable and the discharge program did not match the material flow. | **Strong.** Command/position/pressure, door clearance and rubber-temperature comparison directly targets the door geometry and discharge sequence. |
| C1104 | Rotor bearing clearance/runout and lubrication can cause noise/vibration; heater, cooling-water, thermocouple and PID drift can cause temperature variation. The source does not provide one confirmed repair list. | **Strong first split; exact root unscorable.** Rotor speed/current/vibration plus actual-versus-displayed material temperature and cooling flow separate rotating, sensing and thermal branches. |
| C1105 | Hydraulic faults can include filter blockage, suction air, stuck valve spool, pump wear, piston-seal leakage and rod misalignment; source gives a generic diagnostic sequence. | **Strong first split; exact root unscorable.** Pump-to-cylinder pressure, valve response, oil temperature and actuator motion follow the source/valve/cylinder boundary in a useful order. |
| C1106 | Thickness variation can arise from unequal roll gap, failed deflection compensation, roll-surface damage, gear-position error or uneven plasticization. | **Strong.** Measuring both ends/center gap with roll parallelism, runout and load directly distinguishes geometry/compensation from material/feed variation. |
| C1108 | Thermoforming vacuum loss was caused by a high-temperature-aged mold-bottom sealing strip losing elasticity and leaking. The source is an unverified search excerpt. | **Strong.** Pump-inlet versus forming-chamber vacuum and explicit mold-seal/valve/connection inspection directly tests the leak boundary. |
| C1109 | Vacuum-pump inlet filter was clogged with plastic dust, reducing pumping speed. The source is an unverified search excerpt. | **Strong.** Independent vacuum readings at pump inlet, receiver and chamber plus filter inspection directly separate pump restriction from system leakage and gauge error. |
| C1110 | Bottle-feed in/out fault was associated with a poorly positioned or failed cylinder magnetic switch. The source is an unverified summary. | **Strong.** Command, actual position, limit input and mechanical travel comparison directly tests the magnetic-switch/actuator boundary. |
| C1111 | Local heater element failure or PID drift caused uneven heater-plate temperature. The source is an unverified summary. | **Strong.** Independent zone temperature, heater current, SSR/contactor output and sensor PV correctly separate heater branch from feedback/control. |
| C1112 | Open-mill sliding bearing damage, inadequate lubrication or shaft/bush fit caused temperature rise and severe friction. The source is an unverified summary. | **Strong.** Bearing temperature, lubrication, coupling freedom and shaft load inspection directly targets the rotating support boundary. |
| C1114 | High-pressure PU mixing-head fault followed disassembly/reassembly; possible causes included reversed material inlet/return lines, altered installation dimension, damaged proximity switch or cylinder. | **Strong first split; exact root unscorable.** Comparing A/B pressure/flow, valve state, stroke and post-repair assembly orientation correctly tests the changed mixing-head boundary. |
| C1115 | A control-cabinet contactor had carbonized/poor contacts, destabilizing solenoid power and injection quantity. The source is an unverified summary. | **Partial.** A/B pressure, pump delivery and valve command are useful, but the first action should explicitly compare contactor output and voltage at the solenoid coil during injection. |
| C1116 | Hot-runner heating faults can involve open heater circuits, controller output, thermocouple wiring, heater rods or solid-state switching; no single repair event is provided. | **Strong first split; exact root unscorable.** Supply → controller output → sensor → heater continuity is the right ordered electrical path. |
| C1117 | Black spots may be caused by cracked/sticking check ring or carbon accumulation in a hot-runner/nozzle dead zone; source is an unverified summary. | **Strong first split; exact root unscorable.** Defect timing versus residence time, material lot and stop/start, plus screw/check-ring/nozzle/dead-zone inspection, separates material degradation from localized deposits. |
| C1118 | High dew point can arise from elevated return-air temperature, blocked rotor/filter, regeneration-temperature problems, duct leakage or sensor error; source is an unverified summary. | **Strong first split; exact root unscorable.** Independent dew-point measurement plus regeneration, airflow, filter and sensor checks directly tests desiccant capacity versus measurement error. |

### First-action tally

- Strong: **14/15**
- Partial: **1/15**
- Weak: **0/15**
- Exact-root unscorable due to generic/summary-only sources: **7 cases** (C1104, C1105, C1114, C1116, C1117, C1118, plus the unverified cases C1108–C1112 are not treated as independently confirmed repairs).

The first-action tally is not an exact-root hit rate. Several entries in this group are generic troubleshooting summaries or unverified excerpts; they cannot support strong exact-root claims.

## 3. Gap exposed

The one partial is specific: when injection quantity varies, the first action must measure contactor output and solenoid-coil voltage at the actual injection event, not only A/B pressure and pump delivery.

## 4. Acceptance decision

**Not accepted as production Knife.** The 14/15 strong first-action result is a single-run alignment result on a set containing several low-confidence summary sources. It does not establish exact-root accuracy, independent-session stability or multi-round convergence. The next phase should add the solenoid-coil/contact-voltage branch, then continue fresh holdout testing.
