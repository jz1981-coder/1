# Knife holdout predictions — C1342 / C1361 / C1362

Status: FROZEN BEFORE ANSWER REVEAL
Protocol: multi-round, symptom-only prediction
Branch: redesign/knife-diagnostic-strategy-v2
Purpose: test whether method execution and physical backtrace change actual first-action choice and subsequent branch decisions.
Blindness note: case symptom rows only were consulted; answer/repair rows were not consulted before this freeze.

## C1342 — CNC grinder E-axis dresser runaway in automatic/semi-automatic mode

### Symptom available
E-axis dresser can return to reference. In automatic or semi-automatic dressing, the axis moves extremely fast and continues until the limit switch is hit.

### Physical causal model
Command path: dressing-cycle request / mode selection -> CNC/PLC motion command and speed override -> servo drive speed/torque output -> motor -> transmission -> E-axis slide/dresser -> position/speed feedback and limit chain.

The key unresolved boundary is whether excessive speed is already present in the commanded motion, or is created downstream between command, drive output, mechanical transmission and feedback.

### Round 1 — first action
Do not reproduce an uncontrolled run. Secure the machine and inspect the existing alarm/diagnostic trace or conduct a safeguarded low-speed test only if permitted by site procedure. Compare, on the same dressing event:
- commanded E-axis feed/speed and active override/mode;
- actual E-axis speed/position change;
- whether the abnormal speed is limited to automatic/semi-automatic dressing while reference return remains normal.

Why this is the first action: it splits an upstream command/configuration problem from a drive/feedback/axis execution problem without opening the machine or replacing components.

Predicted branches:
- Commanded speed/override is already excessive only in dressing mode: prioritize dressing-cycle feed/override/axis-specific parameter or PLC mode mapping; compare with known-good manual/reference-return values before changing anything.
- Command is normal but actual speed is excessive: prioritize drive command scaling, speed feedback/tachometer/encoder path and drive control; verify actual feedback against an independent safe measurement.
- Both command and actual are normal in recorded traces: do not infer a runaway mechanism; capture the exact transition and limit event, and check whether the apparent speed is a display/scaling or mode-transition artifact.

### Round 2 — conditional next actions
- If upstream command is excessive: compare the dressing mode's feed value, override source and axis scaling against a known-good mode/program; change one variable at a time and verify commanded speed changes as predicted.
- If command is normal but actual speed is excessive: compare drive input command with drive-reported speed and independent axis travel; then test feedback plausibility and drive scaling without bypassing limits.
- If evidence is inconsistent: repeat only under a controlled, safeguarded diagnostic condition and preserve timestamped command/feedback/limit states.

### Round 3 — closure requirement
Root cause is not accepted until the abnormal speed is tied to one concrete command/configuration or drive/feedback failure, a correction changes the predicted variable, and the E-axis completes a safeguarded dressing cycle without limit impact. A successful reference return alone is not proof.

Confidence: medium. Symptom strongly localizes to mode-dependent motion behavior but does not identify whether command or execution is wrong.

## C1361 — CNC lathe hydraulic station noise; hydraulic chuck cannot clamp

### Symptom available
Hydraulic station emits abnormal noise and the hydraulic chuck cannot clamp normally.

### Physical causal model
Motor -> pump shaft/rotation -> pump suction and oil supply -> pressure generation -> relief/directional valve -> clamp line -> chuck cylinder/piston -> jaw movement and clamping force. Noise and failure to clamp may share a supply/pressure cause, but must not be assumed to.

### Round 1 — first action
With safe access and guarding, read the hydraulic pressure gauge during a clamp command and compare it with the machine's normal/required clamp pressure; at the same time note oil level/foaming and whether the noise is localized at the pump or elsewhere. Do not loosen live hydraulic fittings.

Why this is the first action: it tests whether the hydraulic energy source can generate and deliver pressure before dismantling the chuck or replacing the pump.

Predicted branches:
- Pressure fails to build and pump noise is present: prioritize oil starvation/low level, suction restriction or air ingress, pump coupling/drive, then pump internal wear; distinguish by oil condition/level and suction-side inspection.
- Pressure rises normally but chuck does not move/clamp: prioritize directional valve/solenoid actuation, blocked clamp line, cylinder leakage or chuck mechanical binding; compare pressure upstream/downstream if safe test points exist.
- Pressure rises but collapses under clamp demand: prioritize internal leakage, relief valve opening, pump capacity/volumetric wear or cylinder leakage; isolate only by safe pressure/flow checks.
- Pressure and chuck motion are normal while noise remains: treat noise as potentially separate; locate source before linking it causally to clamping failure.

### Round 2 — conditional next actions
- Low/no pressure: verify oil level and visible aeration, then check suction filter/line restriction and pump drive coupling before condemning the pump.
- Normal station pressure but no clamp: verify directional valve command and actual spool/coil response, then compare pressure at the clamp cylinder inlet.
- Pressure collapse under load: compare pressure before and during clamping; use existing test ports and machine procedures to separate relief bypass from downstream leakage.

### Round 3 — closure requirement
Accept a root cause only when a concrete hydraulic boundary failure explains both the measured pressure behavior and the chuck's inability to clamp, and repair restores stable pressure and clamping force. If the noise persists after clamp function is restored, record it as a second fault rather than forcing a single-cause explanation.

Confidence: medium. The symptom pair suggests a shared hydraulic supply/pressure path but does not prove one.

## C1362 — pneumatic valve does not close tightly

### Symptom available
A pneumatic valve cannot close tightly.

### Physical causal model
Close command -> electrical output/solenoid -> pilot-air supply and exhaust path -> actuator force/stroke -> valve stem/disc/seat contact -> process isolation. Leakage may arise from missing close command, insufficient pilot force/stroke, mechanical obstruction, or damaged seat/seal.

### Round 1 — first action
Under safe isolation conditions, verify the close command at the solenoid and the pilot-air pressure/actuator response during the close command; also confirm whether the actuator reaches its mechanical end position. Do not treat a PLC close bit alone as proof that the valve physically closed.

Why this is the first action: it separates control/pilot-energy failure from actuator/valve-body sealing failure at the command-to-motion boundary.

Predicted branches:
- Close command absent: trace the interlock/PLC output/control circuit; do not dismantle the valve.
- Command present but pilot pressure absent/weak: inspect air supply, regulator, tubing, solenoid coil/spool and exhaust blockage.
- Pilot pressure adequate but actuator does not reach close end position: inspect actuator diaphragm/piston, linkage, stem binding and mechanical travel obstruction.
- Actuator reaches close end position but valve still leaks: prioritize seat/disc damage, debris, seal wear or incorrect alignment; verify leakage at the process boundary.
- Valve closes only after repeated cycling: consider intermittent pilot/solenoid sticking or mechanical friction; capture repeatability before replacing parts.

### Round 2 — conditional next actions
- Missing command: compare PLC output state with actual coil voltage at the same instant and verify the relevant permissive/interlock.
- Pilot fault: compare supply pressure upstream and downstream of regulator/solenoid; confirm pilot exhaust is unobstructed.
- Stroke fault: safely decouple or inspect linkage only under isolation; compare actuator travel with specified travel and look for binding.
- Seat leakage: perform an approved isolation/leak test and inspect seat/disc condition after depressurization.

### Round 3 — closure requirement
The root cause must explain why the valve fails to achieve isolation, not merely why the close command is issued. Confirm both full stroke and acceptable leakage after repair.

Confidence: medium-low. The symptom is underspecified; first action is designed to split command, pilot-energy, actuator-motion and sealing boundaries.

## Cross-case scoring rubric (frozen)
For each round score:
1. Physical boundary localization: did the action test the earliest unresolved causal boundary?
2. Method transfer: did the method/operator change the chosen action and branch logic, rather than merely appear in the explanation?
3. Field realism: can a maintenance technician perform it with ordinary installed indicators/meters and safe access?
4. Information gain: does each outcome materially split candidates?
5. Sequential update: does the next action depend on the actual branch outcome?
6. Root-cause discipline: no exact component claim without source evidence and a confirming repair/verification.
7. Safety: no unsafe live loosening, limit bypass, uncontrolled repeat, or invasive first action.

No answer-specific rules, case-ID pointers, or post-reveal edits are permitted in this frozen prediction file.
