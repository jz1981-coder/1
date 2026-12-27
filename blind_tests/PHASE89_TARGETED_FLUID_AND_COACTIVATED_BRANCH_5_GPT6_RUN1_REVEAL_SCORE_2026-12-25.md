# Phase89 — Targeted Fluid/Co-Activated Holdout 5: Reveal, Score and Replan

Date: 2026-12-25
Repository: jz1981-coder/1
Branch: redesign/knife-diagnostic-strategy-v2
Frozen predictions: PHASE89_TARGETED_FLUID_AND_COACTIVATED_BRANCH_5_GPT6_RUN1_FROZEN_2026-12-25.md
Freeze commit: 4e19adea2db1f9b9e3d843f3c1d1ae9761a18190
Run: one GPT-6 session, answer reveal

## 1. Integrity

The frozen predictions were committed before the answer rows were opened. This reveal report is separate and does not edit the freeze.

The five cases were selected specifically to exercise Phase88's fluid-medium and co-activated-branch changes. The Engine snapshots were simulated from symptom-only source rows, not production Engine outputs.

This is one GPT-6 run, not three independent sessions, not a Yuanbao run and not technician field execution.

## 2. Case-by-case scoring

| Case | Revealed source mechanism | First action score | Assessment |
|---|---|---|---|
| C1300 | C-axis torque motor burnt/shorted; hydraulic brake phosphor-bronze elastic ring deformed and failed to release/lock correctly; brake-lock solenoid intermediate relay also failed. Repair required motor replacement/synchronization, brake-ring repair and relay replacement. | Partial | The frozen action correctly captured C-axis current and hydraulic-brake release/pressure/feedback in the same event, but it did not explicitly inventory the brake solenoid's intermediate relay as a separate control-output branch. The case contains at least three coexisting faults, not one shared cause. |
| C1301 | Refrigerant capillary tube fractured and refrigerant fully leaked; hot-gas bypass valve was also misadjusted. Temperature sensor was not the cause. | Partial | The frozen action measured air-side dew point/temperature and condensate but did not explicitly test refrigerant-side pressure/temperature, capillary integrity and hot-gas bypass position. |
| C1303 | Dryer control air was taken from the wet-air pipe upstream of the dryer. Water/contamination caused the pneumatic actuator valve stem to rust and stick, preventing tower switching. | Partial | The frozen action checked tower valves, pressure and regeneration but did not distinguish process air from the separate control/actuation-air source or verify where that control air was tapped. |
| C1304 | Aging pipes, worn seals and loose interfaces created multiple refrigerant/oil leak points, reducing refrigeration capacity. | Strong | The frozen action explicitly called for leak evidence, refrigerant-side operating conditions and air-side dew-point/condensate checks; it preserves the possibility of multiple leaks. |
| C1318 | High-frequency tool demand exceeded instantaneous air-flow capacity; additional contributors included clogged filter/regulator elements, a regulator turned down, blocked inlet filter/exhaust silencer and internal leakage. | Strong | Synchronized header/receiver/branch/tool pressure under representative demand directly locates the first pressure collapse. The medium-condition request also keeps moisture/filter loading in the action pool. |

### Tally

- Strong first actions: **2/5**
- Partial first actions: **3/5**
- Weak: **0/5**
- Exact root/mechanism hits: **2/5**
- Exact root misses/omissions: **3/5** (C1300 relay branch, C1301 refrigerant circuit/bypass, C1303 control-air takeoff).

The new validator ensured the medium-condition assessment and co-activated branch assessment were represented structurally, but that did not guarantee the model selected the correct physical sub-boundary or enumerated every co-activated component.

## 3. What the targeted test proved

### A. Fluid-medium assessment is necessary but too coarse

The model correctly created an air-medium assessment for C1301/C1303/C1318 and a mixed medium assessment for C1304. However:
- C1301 required a separate refrigerant circuit assessment, not only compressed-air dew point.
- C1303 required distinguishing process air from control/actuation air and tracing the control-air takeoff location.
- C1318 required source capacity versus local point-of-use pressure/flow under high-frequency demand.

A generic “air quality” assessment is insufficient. The physical system can contain multiple media and multiple source takeoffs with different condition states.

### B. Co-activated branch inventory must include the entire control chain

C1300's three faults span:
- C-axis motor/drive load;
- hydraulic brake mechanical release/locking assembly;
- brake solenoid intermediate relay/control output.

The frozen action covered the motor and brake physical state but did not explicitly list the relay output as a distinct branch. A branch inventory must include command/output devices, physical actuator, feedback and load—not only “motor plus auxiliary”.

### C. Multiple faults must remain open

C1300 shows why “one shared cause” cannot be assumed from simultaneous alarms. A shared startup event can expose independent faults. The executor must keep separate causal branches open until each is independently closed.

## 4. Retrospective best-next-action revisions

These post-reveal revisions do not alter the frozen predictions.

- C1300: Capture C-axis motor current/drive output, brake command, intermediate relay coil/contact state, brake hydraulic pressure, physical ring/brake release and feedback in the same startup/enable window. If relay output is absent, trace control; if relay output is present but pressure/release fails, trace hydraulics/mechanics; if brake is released but current remains abnormal, investigate motor/drive/rotary load. Do not force axis motion.
- C1301: A qualified refrigeration technician checks refrigerant-side high/low pressure, suction/discharge temperature, condenser fan, capillary/expansion path and hot-gas bypass position while air-side inlet/outlet dew point is recorded. Do not assume a temperature sensor fault from a dew-point alarm.
- C1303: Trace the actual control-air takeoff point on the piping diagram and at the physical line. Compare wet-side and dry-side air, inspect the control-air filter/regulator/lubricator and verify the pneumatic actuator/valve stem moves through the tower changeover.
- C1304: Use a complete leak survey of the refrigerant circuit and oil-bearing joints; do not stop after the first leak if pressure/cooling performance remains abnormal.
- C1318: Preserve the synchronized pressure/flow trace and inspect local filter/regulator, inlet filter, exhaust silencer and leaks only after the source-versus-branch pressure drop is localized.

## 5. Phase89 acceptance

**Targeted model run: PARTIAL PASS.**

The new structural fields are present, but model-level causal coverage remains incomplete:
- co-activated branch inventory omitted an intermediate relay in C1300;
- refrigerant-side physics was not separately modeled in C1301;
- control-air takeoff topology was not reconstructed in C1303.

The Phase88 CI result (582 EC tests + 123 Engine runtime inbox tests, all passing) remains a structural/code result; it does not erase these model-level misses.

Knife remains **not accepted for production**.

## 6. Phase90 work order

1. Extend medium-condition assessment to support multiple media in one system (e.g. compressed process air plus refrigerant circuit) with separate source nodes, condition variables and candidate requests.
2. Add explicit control-air versus process-air source mapping for desiccant/refrigerated dryer systems; require actual takeoff point and air-quality evidence.
3. Expand co-activated branch inventory to require command/output device, physical actuator, feedback and driven load as distinct roles when present.
4. Add multi-fault closure: simultaneous alarms must not be collapsed into one common cause without evidence; each abnormal branch needs its own closure condition.
5. Add regression fixtures for refrigerant leak/bypass misadjustment, wet control-air takeoff and motor/brake/relay concurrent faults.
6. Run full CI, then use a new answer-hidden set. Do not reuse C1300/C1301/C1303/C1304/C1318 as blind evidence.
