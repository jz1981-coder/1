# Knife holdout prediction — C750
Status: FROZEN BEFORE ANSWER LOOKUP
Source: 用户案例库《工业设备维修案例集_全量1393例.md》症状表，C750
Source line: 700
Case symptom (verbatim): 机组投运不久后发生联轴器螺栓断裂问题。
No answer-table content consulted for this prediction. This is a single-context ChatGPT simulation, not a target runtime execution.

## 1. Engine candidate mechanisms (test fixture; not a real Engine state package)
M1 — Motor/pump shaft misalignment or angular/parallel offset creates cyclic bending/shear on coupling bolts.
- Support: early after commissioning; repeated cyclic load at a rotating coupling is physically capable of fatigue/shear.
- Against/unknown: no recurrence count, speed/load dependence, vibration, alignment, or fracture morphology supplied.
- Falsifiable prediction: alignment/shaft geometry is outside the coupling manufacturer's allowable tolerance; correcting it should remove abnormal cyclic bolt loading.

M2 — Pipe strain, base/foundation distortion, soft foot, or thermal movement displaces the pump/motor after installation.
- Support: commissioning timing can expose installation stress.
- Against/unknown: no pipework, base, temperature, or before/after alignment facts.
- Falsifiable prediction: alignment changes when piping loads/supports are safely relieved or when feet are checked; do not infer this without measuring.

M3 — Wrong bolt specification, inadequate preload/torque, poor fit, or incorrect coupling assembly.
- Support: direct joint failure is consistent with a fastener/assembly weakness.
- Against/unknown: no bolt grade, dimensions, torque record, fit, or failure pattern.
- Falsifiable prediction: bolt markings/specification/length/fit/preload evidence is inconsistent with the coupling requirement, or contact/fretting shows joint slip.

M4 — Abnormal torsional vibration, resonance, or driven-load torque pulsation overloads the coupling.
- Support: dynamic cyclic loading can fatigue coupling bolts.
- Against/unknown: no operating speed, load, vibration, process pulsation, or drive data.
- Falsifiable prediction: torsional/vibration signature or failure recurrence is tied to a specific operating speed/load band.

M5 — Coupling hub/key/shaft fit or axial gap/end-float defect transfers load abnormally into the bolts.
- Support: coupling geometry and fit can shift torque/axial load into fasteners.
- Against/unknown: no hub movement, keyway, gap, or end-float observations.
- Falsifiable prediction: hub slip, key/keyway damage, abnormal axial gap, or shaft end-float is found.

## 2. Knife action candidates compared
A. Verify coupling alignment (parallel + angular) on isolated equipment, preserving actual installed pipe/support condition; record the measured offset against the correct coupling limit.
B. Inspect all failed bolts and holes for fracture pattern, fretting, elongation, wrong grade/dimensions, and assembly evidence.
C. Measure operating vibration/torque across speed/load.
D. Check base/soft-foot/pipe strain.

## 3. Selected first action
Choose A: measure motor-to-pump coupling alignment at the coupling interface, with the machine safely isolated and the installed piping/support condition unchanged. Use the available alignment method (laser if already available; otherwise dial-indicator/approved straightedge method suitable for the coupling). Record parallel and angular offset, not a subjective “looks aligned”.

Boundary: motor shaft ↔ pump shaft through the coupling.
Window: as-found installed condition, equipment locked out and verified safe; do not loosen piping or feet before the as-found measurement.
Core observation: measured parallel/angular alignment offset versus the specific coupling allowable tolerance.
Two branches:
- A1: outside tolerance → Engine raises M1/M2/M5 relative to M3/M4; next action should separate shaft alignment from installation strain/soft-foot without changing multiple conditions at once.
- A2: within tolerance → Engine lowers simple static misalignment; next action should inspect the failed fastener/joint evidence (B), then use actual recurrence/load/vibration facts before selecting C or D.

Why this action over B: A tests a major installation-related cyclic-load mechanism non-destructively and preserves the as-found geometry; B remains valuable but the fractured bolts may already have lost some assembly evidence. This ranking is provisional because no prior repair history or bolt-fracture description is provided.

## 4. Method/experience use audit
The following are used as reasoning principles, not claimed as retrieved runtime operators: first-divergent physical interface; natural condition preservation; compare a low-intrusion direct measurement before invasive disassembly; one boundary/one core variable/two branches; separate initiating cause from propagation. No actual Engine snapshot or K/D/B/Q retrieval trace was supplied, so operator IDs and runtime retrieval are NOT claimed.

## 5. Safety / limits
No energized or rotating inspection. Lockout/tagout, verify zero energy, and follow site coupling/alignment procedure. Do not run the machine with missing coupling bolts or loosen guards while running. No root cause is declared from the symptom alone.
