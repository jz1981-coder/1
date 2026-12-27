# Knife holdout predictions frozen — C815 / C817 / C822

- Round: Phase 30
- Status: predictions frozen before answer-table reveal
- Branch: redesign/knife-diagnostic-strategy-v2
- PR: #4 (Draft/Open; not merged)
- Evidence boundary: only symptom-index descriptions were available at prediction time. No answer-table rows, repair conclusions, or root-cause fields were consulted.
- Evaluation mode: same-context exploratory holdout, not an independent blind test and not field verification.

## C815 — coiler expansion/retraction / unloading failure

### Symptom available
Coiler expansion/retraction function fails during unloading.

### Physical causal model
The function requires an actuator/control command to produce motion through a mechanical transmission (sliding/expansion elements and drum internals). A failure can occur before motion generation (command, interlock, hydraulic supply/valve/actuator) or after actuator force is produced (binding, galling, seizure, damaged transmission). A generic “check hydraulics” action is weak unless it separates force-generation failure from downstream mechanical resistance.

### Candidate families (not ranked as confirmed causes)
1. Hydraulic/control command or interlock prevents actuator force.
2. Cylinder/actuator produces inadequate force or stroke.
3. Expansion slide / wedge / guide surfaces bind under load.
4. Drum internal mechanism or transmission is mechanically seized or damaged.
5. Position feedback falsely reports failure despite physical movement.

### First action
With the machine safely isolated and the relevant mechanism made safe for inspection, perform one controlled functional observation using the normal approved maintenance test: record actuator pressure (or available force proxy) and actual actuator/expansion-element travel over the same command cycle. Do not dismantle first.

### Branch interpretation
- No command or no pressure rise: remain in command, interlock, valve, or supply branch; do not infer internal seizure.
- Pressure rises normally but travel is absent/short: prioritize mechanical binding, seizure, or a blocked transmission downstream of the actuator.
- Full physical travel occurs but control reports failure: prioritize feedback, limit, or position-detection branch.
- Pressure and travel both degrade intermittently: retain both supply/control instability and load-dependent binding until a repeatable correlation separates them.

### Predicted best next discriminator
Pressure/force present with little or no physical travel is the key split for downstream mechanical resistance. This prediction does not yet localize a specific worn component.

### Action-quality risks
Do not request manufacturer-only drawings or undocumented procedures. Use accessible pressure indication and visible/measurable travel already available to maintenance staff. If safe test conditions or a valid pressure point are unavailable, stop and report the missing prerequisite rather than inventing a test.

## C817 — grinder Z-axis contour-monitoring alarm during hand movement

### Symptom available
Pomini grinder Z-axis reports contour-monitoring alarm (25050); alarm occurs when the axis is moved by handwheel/manual movement.

### Physical causal model
A contour-monitoring alarm generally indicates disagreement between expected motion and measured/actual motion, or excessive following error. The initiating source may be mechanical resistance/preload/guideway condition, drive/servo response, encoder/feedback integrity, or parameter/monitoring configuration. The handwheel trigger is a condition, not proof of a mechanical fault.

### Candidate families
1. Localized mechanical resistance, guideway binding, preload, or interference.
2. Servo motor/drive torque or control response abnormality.
3. Position feedback/encoder signal discontinuity or scale coupling issue.
4. Incorrect contour-monitoring parameters or axis compensation.
5. Cable/connector intermittency activated by movement.

### First action
Use the machine's existing diagnostic display during a low-speed, approved manual jog: capture commanded position, actual position, following error/contour deviation, and motor load/current at the moment the alarm develops. Repeat only enough to establish whether the deviation is position-feedback-led or load/resistance-led; do not change parameters.

### Branch interpretation
- Motor load rises before following error grows: prioritize mechanical resistance/interference or load-side binding.
- Following error/actual-position signal jumps while motor load remains ordinary: prioritize feedback chain, encoder/scale coupling, or signal integrity.
- Commanded position itself changes unexpectedly: inspect handwheel/control input and command path.
- Smooth tracking with alarm at a repeatable threshold: retain monitoring parameter/compensation branch; do not adjust thresholds before evidence is preserved.
- No diagnostic trace or reliable load signal available: mark the action unscorable in execution and use the closest existing servo trace; do not request specialist instruments by default.

### Predicted best next discriminator
Temporal order between load rise and feedback/following-error divergence. This is a mechanism discriminator, not a claim that the case has a proven root cause.

### Action-quality risks
Do not treat “handwheel triggers alarm” as proof of guideway binding. Do not alter servo gains, contour thresholds, or compensation before saving the baseline trace.

## C822 — pulper severe leakage with high vibration

### Symptom available
Pulper has severe leakage and high vibration.

### Physical causal model
Leakage and vibration may share a common rotating-assembly fault (shaft movement, bearing damage, rotor imbalance, misalignment, looseness) or be separate faults (seal/leak path plus an independent vibration source). The first action should locate the vibration source and leakage path without assuming they share one cause.

### Candidate families
1. Shaft/bearing damage or excessive clearance causing rotor movement and seal disturbance.
2. Rotor imbalance, fouling, or material buildup causing vibration, with a separate seal leak.
3. Coupling misalignment or looseness transmitting vibration to the seal area.
4. Mechanical seal / packing / seal housing failure as the leak source, with vibration secondary or independent.
5. Casing, base, anchor, or connected-piping looseness amplifying vibration.
6. Process upset or abnormal internal loading.

### First action
Before disassembly, perform one safe, standardized condition check at the same operating state: take comparative vibration readings at the drive-end and non-drive-end bearing housings (horizontal/vertical/axial if those points are already accessible), while visually identifying the exact leakage origin (shaft seal, casing joint, or connected pipe). Treat leakage location as an observation recorded alongside the vibration map, not as a second diagnostic intervention.

### Branch interpretation
- Strongest vibration localized at one bearing housing, especially with axial/radial asymmetry: prioritize bearing, shaft, alignment, and local support.
- Vibration strongest at the casing or process body rather than bearings: retain rotor/process excitation and casing/support looseness.
- Leakage originates at shaft seal and vibration is strongest at adjacent bearing: increase priority of shaft movement, bearing clearance, alignment, or seal support damage.
- Leakage originates at casing/pipe joint while bearing vibration is independently high: do not force a single-cause explanation; retain concurrent faults.
- No safe operating measurement possible because leakage/vibration severity is unsafe: stop and use shutdown/LOTO inspection; no live test.

### Predicted best next discriminator
Spatial vibration distribution combined with the directly observed leak origin. It can distinguish a rotating-support/seal-linked fault from a casing/process or independent-leak scenario, but may not identify the exact failed part.

### Action-quality risks
Do not run equipment merely to obtain readings if leakage or vibration creates an unsafe condition. Do not assume “mechanical seal” from leakage alone, or “bearing” from vibration alone.

## Cross-case strategy assertions to evaluate after reveal

1. Did the first action split causal branches rather than merely collect generic condition data?
2. Did it use measurable physical quantities available in ordinary plant maintenance?
3. Did it avoid unsupported assumptions, specialist-only documents, premature dismantling, and parameter changes?
4. Did the predicted mechanism identify the answer's actual physical failure chain, not just the broad equipment family?
5. If the source case lacks a proven initiating cause, mark it unscorable rather than converting a plausible hypothesis into a hit.

## Freeze integrity
This file is committed before consulting the corresponding answer-table rows. Any later correction belongs only in the post-reveal scoring file; this prediction file must remain unchanged.
