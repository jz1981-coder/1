# Knife self-test Phase 7 — frozen predictions C536–C540
Date: 2026-12-19
Prediction status: FROZEN BEFORE ANSWER LOOKUP
Base commit: `4083c6ddbf8f745795cbd86d41597aa39102aebc`
Source: `工业设备维修案例集_全量1393例.md`, symptom table only.

## Protocol
- Predictions below use only symptom-table text for C536–C540.
- No answer-table rows for these IDs were consulted before this artifact was committed.
- Cases are scored separately for exact cause, causal family, first-action value, safety, and evidence/closure status.
- A mechanism family match is not an exact root-cause hit.
- Do not treat generic symptom rows as confirmed incidents without a source-backed intervention and outcome.
- Select one first action that discriminates the largest plausible causal split; no unsafe bypass or adjustment.

## C536 — open-tilt mechanical press
Symptom: “单次行程不可靠或变成连续行程”
### Validity prediction
Specific machine class and a dangerous intermittent operating symptom are given, but no specific machine event, fault observation, repair or outcome. Classify as `incident_partial` pending answer review; do not count as confirmed root cause unless the source supplies a closed event.

### Candidate mechanisms
1. Single-stroke / continuous-stroke selector or mode input is intermittent or mis-set.
2. Clutch/brake control valve or pneumatic/electrical actuation does not reliably transition between engage and release.
3. Stop-position / cam / rotary limit / crank-angle signal is intermittent, so the control fails to terminate the stroke.
4. Clutch or brake mechanical release/engagement is sticking or has excessive clearance; a control fault and mechanical fault must not be conflated.

### Method selection
- K05 mode/state contrast: compare the same press in single-stroke and inch/jog modes only under the approved safe test procedure; do not reproduce a continuous-stroke hazard.
- K04 first-divergent-interface localization: distinguish whether a second stroke is commanded or whether the clutch remains mechanically engaged after the command should end.
- K08 protection/stop chain only if the source gives a concrete stop/angle or safety input clue.

### One primary action
Do not run production cycles to reproduce the fault. Under lockout and qualified maintenance procedure, inspect the recorded control state / event history for whether a second stroke command is issued after the first stroke, versus the output remaining active despite no second command. If no event history exists, use the machine's approved low-risk diagnostic mode and observe the command/output boundary without defeating guards.

### Branches
- A: a second stroke command is present — trace selector, foot/control input, anti-repeat logic and stroke-end signal.
- B: no second stroke command, but clutch output remains active or clutch does not release — trace output relay/valve, energy dump/release path and clutch/brake mechanics.
- C: command/output terminates normally but the ram continues — prioritize clutch/brake mechanical separation and stop-position mechanics.

### Reason
This separates “control asked for another stroke” from “actuator failed to disengage.” It is more discriminating than starting by adjusting the clutch spring or brake.

## C537 — open-tilt mechanical press
Symptom: “飞轮旋转，双联电磁阀接通后，滑块不运动”
### Validity prediction
A concrete state sequence is provided (flywheel rotating; dual solenoid valve energized; slide does not move), but no machine-specific repair closure is present in the symptom row. Classify as `incident_partial`.

### Candidate mechanisms
1. Valve coil energizes but the dual valve spool/valve elements do not shift or do not establish the required pressure/flow.
2. Required clutch/brake air pressure or hydraulic/pneumatic supply is absent/low; flywheel rotation alone proves only motor/flywheel motion.
3. Valve shifts, but clutch engagement actuator, linkage or mechanical clutch does not engage.
4. A safety/anti-repeat/position permission downstream prevents engagement or the slide is mechanically blocked.

### Method selection
- Solenoid valve transition protocol: command/coil state is not proof of spool transition or downstream pressure.
- K04 boundary test: find first divergence from valve output to clutch actuator movement.
- K07 force-transfer chain only after supply and valve state are established.

### One primary action
At a naturally occurring non-motion condition, have a qualified technician verify the dual-valve output pressure/flow or the specified downstream clutch-actuator pressure at an approved test point, while confirming the valve command state. Do not manually force the valve, bypass guards, or open a pressurized circuit.

### Branches
- A: valve is commanded but downstream pressure is absent — trace supply, valve spool/contamination, exhaust, pilot and valve transition.
- B: downstream pressure is present but clutch actuator does not move/engage — trace actuator seal, linkage, adjustment and mechanical clutch.
- C: actuator engages but slide does not move — trace clutch-to-crank force transmission, brake release and mechanical binding.

### Reason
This tests the physical output of the dual valve, not merely its coil energization. The exact pressure test point must be confirmed from the actual machine circuit; do not invent a pressure value.

## C538 — 6000T hydraulic press / two CNC presses
Symptom: “两台数控冲床6000T液压机在维修人员多次分析均未彻底解决问题的情况下”
### Validity prediction
The row is incomplete and grammatically ambiguous; it does not state the actual symptom, operating condition or intervention. Classify as `insufficient_source` pending full source text. Do not manufacture candidate mechanisms or count it as a root-cause test. If source details are retrievable, reclassify before diagnosis.

### Disposition
Abstain from diagnosis. One useful clarification is required: what exact abnormal behavior did the two machines exhibit, and under what operation?

## C539 — coil straightening line hydraulic turning-plate device
Symptom: “两个液压缸的同步性不好、回程慢，进程快导致翻钢板频繁夹钢”
### Validity prediction
A specific process and coupled hydraulic motion pattern are described, but symptom table alone does not show a closed repair result. Classify as `incident_partial` pending answer review.

### Candidate mechanisms
1. Two cylinders receive unequal effective flow because of divider/combiner, throttle or branch resistance differences.
2. Cylinder internal leakage / unequal load causes differential speed and position drift, especially on return.
3. Directional/sequence/pressure control causes asymmetric extend/retract timing.
4. Mechanical linkage geometry, pivot friction or load imbalance makes equal cylinder flow produce unequal plate motion.
5. Air or compliance in one branch may create transient mismatch, but do not elevate it without a compressibility/bleeding clue.

### Method selection
- K07 coupled-actuator force/motion chain: compare cylinder displacement and linkage output, not just valve commands.
- K04 first-divergence localization: determine whether mismatch begins at hydraulic branch flow/pressure or after cylinder motion reaches the linkage.
- Q-style discriminating observation: compare both cylinder stroke trajectories during the same extend and return cycle; do not ask for drawings or OEM procedures as a prerequisite.

### One primary action
With the machine in an approved safe test state and pinch/crush zone excluded, record the two cylinder positions (or matched reference marks) through one controlled extend-and-return cycle, noting where the speed/position difference first appears and whether it reverses between extend and return. Do not put personnel near the turning plate or use hands as references.

### Branches
- A: cylinder strokes diverge before linkage motion — prioritize branch flow balance, valve/throttle, internal leakage and unequal loading.
- B: cylinder strokes track together but plate motion diverges — prioritize linkage geometry, pivots, binding and structural deformation.
- C: mismatch is mainly return-side — compare return-path restriction, backpressure, counterbalance/sequence elements and cylinder leakage rather than assuming the extend circuit is the cause.
- D: mismatch varies with load/position — investigate load distribution and changing linkage mechanical advantage.

### Reason
This is a coupled-motion problem. One static pressure reading or a generic “adjust synchronization” instruction cannot distinguish hydraulic imbalance from mechanical geometry or return-path restriction.

## C540 — unbranded uncoiler
Symptom: “开卷机不能正常运转”
### Validity prediction
Generic symptom with no operating mode, observable behavior, machine details or repair closure. Classify as `generic_troubleshooting` / insufficient incident detail. Do not invent a root cause.

### Disposition
Abstain from root-cause diagnosis. Ask for one highest-value fact: does the uncoiler fail to rotate at all, rotate but fail to feed/unwind, or rotate intermittently/under load only? These states select fundamentally different causal paths.

## Precommitted scoring
For C536, C537 and C539, after answer lookup:
1. exact root cause: exact named failed part/condition, not merely broad family;
2. causal family: full / partial / miss;
3. first action: strong / partial / weak based on separation of actual answer path and field feasibility;
4. method contribution: only credit if the named method changes the selected action or branch; method labels alone earn no credit;
5. case validity: confirmed incident / partial incident / unresolved diagnostic case / generic / insufficient source.
C538 and C540 are not exact-root-cause scored unless further source evidence changes their validity.
