# Knife self-test Phase 9 — frozen predictions C561, C562, C570, C584, C586
Date: 2026-12-19
Status: FROZEN BEFORE ANSWER LOOKUP
Branch: `redesign/knife-diagnostic-strategy-v2`
Base commit: `fa72ff545ab4e3955fe476c38fff181fbee34afe`
Source: symptom-table rows in `工业设备维修案例集_全量1393例.md`.

## Test objective
Test whether Knife can infer from an intervention/maintenance timeline what physical condition changed, without assuming that temporal sequence alone proves causation.

## Source clustering and validity pre-check
- C561: specific FANUC robot production event; source genre repair article; case type incident_partial pending source answer/repair closure.
- C562: controller power-off maintenance followed by servo alarm on power-up; specific temporal event but no cause yet; incident_partial pending answer.
- C570: ABB IRB 6640 axis-2 action-monitoring alarm/collision, with prior local vendor replacement of axis-2 motor and oil; incident_partial pending answer.
- C584 and C586: separate spray-line cases within the same ESTA atomizer case article URL. Treat as one source cluster; determine after reveal whether they are separate machine incidents or related stages. Do not count them as fully independent source confirmations.
- Each case receives one primary action. Exact cause, causal-family coverage, first-action value, and repair-causal closure are separate scores.

## C561 — FANUC 2000iB/210F spot-welding robot: weld points globally offset, no alarm
Symptom: a customer robot's weld points are collectively shifted; the first vehicle already showed it, it was initially overlooked, subsequent vehicles showed the same condition, and the robot had no alarm.
### Engine hypotheses
1. Robot mastering / axis reference calibration has shifted, changing the coordinate relationship while all drives remain alarm-free.
2. Tool Centre Point (TCP), gun centre or work-object/user-frame calibration changed or is wrong.
3. Fixture/body location or workpiece datum shifted, making all welds appear displaced.
4. Mechanical backlash, reducer/gearbox damage or base/fixture looseness produces a systematic or load-dependent path offset.
5. Program/frame version or job offset was changed.
### Timeline interpretation
- Repetition across consecutive bodies suggests a persistent systematic offset, not random single-cycle noise.
- No robot alarm does not exclude mastering, frame, fixture or mechanical calibration error.
- The first affected vehicle and all subsequent vehicles should be compared with the last known-good production event; do not infer the first vehicle caused the problem.
### Method eligibility
- K06 before/after and peer comparison eligible: compare last known-good body with first/next affected body.
- K04 coordinate/measurement boundary conditionally eligible after establishing which coordinate datum is trusted.
- K15 only if a calibration/program/fixture change is evidenced; not automatically triggered.
### One primary action
Compare one known reference weld point on the last known-good body (or verified master fixture) with the same point on the first affected body, using the line's approved robot/fixture datum, and record the offset vector. Do not run repeated production bodies merely to reproduce.
### Branches
- A: all reference points share nearly the same translational/rotational offset — prioritize coordinate frames, mastering/TCP/work-object and fixture datum changes.
- B: offset varies by robot pose/axis position — prioritize mechanical backlash, reducer or load-dependent axis geometry.
- C: master fixture/workpiece datum itself shifted — trace fixture location/locking and body positioning before changing robot mastering.
### Why this action
It identifies whether the offset is systematic in the robot/world coordinate relationship or tied to the fixture/workpiece. A generic robot calibration reset risks destroying a valid baseline.

## C562 — FANUC F-200iB spot-welding robot: SERVO-062 after controller power-off inspection
Symptom: after the controller was powered down for inspection/maintenance, power-up produced a servo fault SERVO-062.
### Engine hypotheses
1. Maintenance disturbed/reversed/left disconnected a servo power, feedback, brake or connector path.
2. A control/servo power supply or common reference did not return correctly after shutdown.
3. Battery-backed mastering/encoder reference or configuration state changed during prolonged power-off, if the specific controller/axis architecture supports it.
4. A pre-existing servo/motor/drive fault became visible after restart; temporal adjacency alone does not prove maintenance caused it.
### Timeline interpretation
- The failure appeared at the first power-up after a deliberate intervention (power-off inspection), so every touched/disconnected item and shutdown duration is high-value evidence.
- Do not presume a particular connector, battery or alarm semantics from the code alone.
### Method eligibility
- K15 change-baseline review eligible because a maintenance intervention immediately precedes the first reported alarm.
- K04 first-divergent-interface tracing conditional on exact alarm manual/drive detail being available.
- K06 before/after state comparison eligible.
### One primary action
Reconstruct the exact maintenance change boundary: compare the controller cabinet's before/after maintenance record and verify that every connector, power/feedback lead and grounding/shield connection actually touched for inspection was returned to its original identified position and fully seated. Do not reseat or swap live servo wiring.
### Branches
- A: a touched connection or configuration differs from the known-good pre-maintenance state — retain that change as the primary causal candidate and verify the corresponding drive/feedback/enable chain under the approved procedure.
- B: all touched items are demonstrably unchanged and correctly restored — do not blame the maintenance intervention; use the exact SERVO-062 drive-manual definition and captured axis/drive status to branch into motor, feedback, brake or drive conditions.
### Why this action
It tests the strongest temporal causal candidate without treating “after maintenance” as proof. It also avoids broad, blind connector reseating that could introduce new faults.

## C570 — ABB IRB 6640: axis-2 action-monitoring alarm/collision after prior motor and oil replacement
Symptom: axis 2 action-monitoring alarm and collision; local maintenance provider had previously replaced the axis-2 motor and oil.
### Engine hypotheses
1. Motor replacement changed encoder/motor identity, phase/feedback mapping, mastering or configuration; the new motor is not correctly matched/configured to the axis.
2. Motor replacement disturbed the reducer/coupling/brake or introduced misalignment, backlash or binding.
3. Lubrication work was incorrect (wrong oil, level, fill, leakage or lubrication condition), creating abnormal friction/thermal/load.
4. A real mechanical collision or payload/trajectory issue is independent of the prior maintenance.
5. Action-monitoring threshold/configuration was altered, producing a false or premature collision alarm; must not be disabled to test.
### Timeline interpretation
- “Motor and oil replaced previously” is an intervention-history fact, but the symptom row does not state whether the alarm started immediately afterward or whether the work was intended to correct the same fault.
- Do not assume the motor replacement caused the alarm merely because it preceded the current description.
### Method eligibility
- K15 maintenance-change baseline eligible.
- K06 pre/post intervention and same-path comparison eligible if records exist.
- K07 motor-to-reducer-to-axis load path eligible after motor/configuration matching is checked.
### One primary action
Establish the chronology: did the axis-2 action-monitoring/collision alarm first appear only after the motor-and-oil replacement, or was it already present beforehand? Use the repair record/operator history rather than reproducing a collision.
### Branches
- A: alarm began after replacement — prioritize the changed motor's exact type/encoder compatibility, axis mastering/configuration and the disturbed motor–reducer/brake coupling before adjusting collision thresholds.
- B: alarm predated replacement or is unchanged — do not treat replacement as the cause; examine the original collision/load path and whether the motor/oil replacement addressed the initiating mechanism at all.
### Why this action
The timeline establishes whether replacement is a plausible causal intervention or merely an unsuccessful prior repair. It is higher value than immediately repeating the same motor replacement or lowering collision sensitivity.

## C584 — ESTA RM32 atomizer: spray lag on first body after long cleaning; front hood partly unpainted
Symptom: after a long cleaning, the first vehicle body at ESTA PR station RM32 showed delayed atomization/spray, leaving part of the hood unpainted.
### Engine hypotheses
1. The long cleaning/colour-change/flush process leaves the fluid path unprimed or delays paint arrival at the atomizer on the first cycle.
2. Cleaning residue/solvent or air trapped in the paint path changes initial viscosity/atomization.
3. Atomizer readiness/speed/air or paint command is delayed relative to conveyor/body position.
4. The fault is tied to the first post-clean cycle only, then self-clears as the paint path refills; alternatively it persists due to a damaged or incorrectly reassembled component.
### Timeline interpretation
- “First body after long cleaning” is the key natural comparator; compare first-cycle behavior with the second body without assuming the second cycle is necessarily a valid repair.
- The unpainted area is a downstream quality consequence; it does not identify whether paint flow, atomizer readiness or timing was late.
### Method eligibility
- K06 natural comparator eligible: first body vs following body after cleaning.
- K04 command-to-physical-spray timing boundary conditionally eligible.
- K15 cleaning/reassembly change baseline eligible only if cleaning procedure included disassembly or adjustment.
### One primary action
Compare the first post-clean body with the immediately following body, aligning the paint/atomizer start command to the actual first visible spray at the atomizer for the same station cycle. Record whether the command is delayed or the physical paint arrival/spray is delayed.
### Branches
- A: command/start timing is late — prioritize sequence/readiness interlock and line timing, not paint supply hardware.
- B: command occurs on time but visible paint/spray arrives late — prioritize priming, residual cleaning medium, air entrainment and fluid-path refill/pressure recovery.
- C: both first and following bodies are delayed — do not attribute to cleaning transient alone; examine persistent atomizer/process path.
### Why this action
It uses the exact temporal comparator supplied by the case (first post-clean body vs subsequent cycle) and separates control timing from material/flow delay without requesting unavailable drawings.

## C586 — ESTA BC atomizer: previous colour appears on the next body after colour change
Symptom: after colour change, the next vehicle body's left-front hood region contains paint of the previous vehicle's colour.
### Engine hypotheses
1. Previous-colour paint remains trapped in a dead volume / cavity / valve/atomizer path and is expelled during the first post-change spray.
2. Colour-change sequence, solvent flush or purge volume/time is insufficient for the actual circuit hold-up volume.
3. One colour valve leaks/cross-connects after change, allowing old paint to enter the new-colour path.
4. The wrong colour recipe/vehicle-to-colour assignment is selected; the fluid circuit may be correct.
5. Residual paint is present in a shared applicator/atomizer head or recirculation loop, rather than the main feed.
### Timeline interpretation
- The appearance of the previous colour on the next body after colour change directly links the defect to the changeover boundary, but does not prove whether the source is trapped residual volume, valve leakage, purge adequacy or recipe selection.
- The affected left-front region may reflect spray timing/path exposure, not necessarily a leak at that physical panel location.
### Method eligibility
- K06 pre/post changeover comparator eligible.
- K04 colour command → valve state → purge/return → atomizer output path conditionally eligible.
- K15 only if the changeover sequence or hardware was modified; no such modification is stated.
### One primary action
At the next already-scheduled colour change (do not create unnecessary production waste), collect/observe the atomizer discharge during the normal purge/first-spray boundary and determine whether the previous colour is still physically present after the controller declares changeover complete. Follow the plant's paint-handling and waste procedures.
### Branches
- A: previous colour remains in the discharge after completion — prioritize retained dead volume, blocked/insufficient purge path or a leaking colour-selection valve.
- B: discharge is clean but the first body still receives the previous colour — prioritize recipe/body-to-colour assignment, line sequence or a downstream shared applicator path.
- C: previous colour appears only at one atomizer/head — keep the fault local to that head/branch rather than the entire colour supply.
### Why this action
It checks whether the wrong-colour material is already present at the applicator before it reaches the body. That distinguishes fluid-path carryover from recipe/sequence mapping.

## Scoring protocol
For each case, distinguish:
- intervention association vs demonstrated causation;
- exact failed component/mechanism vs broad causal family;
- first action's actual ability to distinguish answer paths;
- whether repair outcome proves symptom restoration only or genuine upstream causal closure;
- case validity and linked-source clustering.
A temporal “after X” is never, by itself, proof that X caused the failure.
