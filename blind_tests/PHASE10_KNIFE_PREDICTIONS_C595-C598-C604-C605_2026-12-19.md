# Phase 10 Knife blind predictions — C595–C598, C604–C605
Date: 2026-12-19
Branch: redesign/knife-diagnostic-strategy-v2
Status: predictions frozen before reading the answer table for these case IDs.
Purpose: test whether Knife uses intervention/retest information conservatively, distinguishes multiple co-occurring failure paths, and converts the first divergent physical boundary into a discriminating action.
Input restriction: only the symptom-table rows were used. No answer-table rows or linked source narratives were used to generate these predictions.

## Scoring contract
- Strict exact-root hit: identify the specific initiating failed component/condition supported by the disclosed answer, not merely the subsystem or symptom family.
- Causal-family hit: identify the correct physical/functional causal family without asserting an unproven exact part.
- First-action quality: strong only if one feasible, safe, high-information action is selected and its outcomes change the next path; partial if relevant but broad/late; weak if it repeats known facts, assumes unavailable artifacts, or cannot discriminate.
- Unresolved/generic sources remain unscorable for strict exact root; abstention is scored separately from a missed confirmed incident.
- Linked records from one source are not treated as independent replications.

## C595 — Assembly line / pallet positioning, stopper jam, ESD damage
### Frozen facts
- After mass production, pallet positioning is offset.
- Stopper mechanism jams frequently.
- Static electricity occasionally damages automotive PCBs.
- Line takt misses the design target.
- The symptom row does not establish that these four phenomena have one common cause.

### Prediction
- Root-cause stance: do not force a single root cause. Treat at least two possible causal paths separately: (1) pallet guidance / datum / stop-position / stopper interaction, and (2) electrostatic charge generation, accumulation and discharge path. Takt loss may be a downstream consequence of mechanical stops, but this is unproven.
- Leading mechanical family: pallet datum/guide clearance or accumulated positioning error creates misalignment at the stopper interface; alternatively stopper actuation/retraction timing or mechanical freedom is inadequate. No exact part can be named.
- Leading ESD family: insufficient equipotential bonding/grounding or insulating contact surfaces allow charge accumulation; cannot infer grounding defect without proving charge path.
- Best first action: select one repeatable occurrence where pallet is off-position and capture the same cycle at the first affected station: pallet datum relative to station datum immediately before stopper engagement, plus whether the stopper reaches its commanded mechanical end state. Compare one normal and one failed cycle without bypassing guards or interlocks. Treat ESD as a separate investigation, not as a presumed cause of mechanical jam.
- Branches:
  - Pallet arrives already off-datum before stopper action → upstream conveyor/guide/pallet geometry path.
  - Pallet is aligned until stopper engages, then shifts/jams → stopper contact geometry, timing, stroke or load path.
  - Stopper reaches end position but pallet remains mispositioned → locating datum/fixture interface.
  - Mechanical position stable but ESD damage persists → separate charge/grounding path; inspect approved bonding and measure charge/ground continuity by qualified personnel.
- Exact component prediction: withheld.

## C596 — Lift-transfer unit, lift timeout
### Frozen facts
- A lift-transfer unit receives a raise/lower command.
- It fails to reach the commanded position or return within the allowed time.
- Controller reports lift timeout and stops the conveyor.
- No direction (up vs down), actual movement, pressure, output state or sensor status is supplied.

### Prediction
- Root-cause stance: not enough information to select a specific part. The fault belongs to the actuator-motion / position-confirmation chain.
- Leading mechanism family: either the commanded motion is not produced (supply, valve/output, actuator or mechanical load) or motion occurs but the expected end-position feedback is not received before timeout. Do not equate the timeout with a bad proximity switch.
- Best first action: during the next naturally occurring fault, before reset or manual recovery changes state, record the commanded direction, controller output/valve command, actual lift movement, and corresponding end-position input in the same time window. Do not force outputs or defeat safety circuits.
- Branches:
  - Command absent → upstream sequence/permission path.
  - Command present, no movement → energy supply, valve transition, actuator or mechanical obstruction.
  - Movement occurs but endpoint not reached → travel/load/stroke restriction.
  - Physical endpoint reached but PLC input absent/late → sensor target, mounting, wiring, input channel or signal filtering.
- Exact component prediction: withheld.

## C597 — Leak test exceeds threshold, retest after rework passes
### Frozen facts
- The air-tightness test frequently reports leakage above limit.
- After rework, retest passes.
- The symptom row does not state what “rework” changes, whether the same workpiece is retested, whether the fixture is disturbed, or whether test curves are repeatable.

### Prediction
- Root-cause stance: passing after rework proves only that the test outcome changed after an intervention. It does not, by itself, prove the original defect was repaired or identify whether the cause is in the product, seal/joint, fixture, clamping, test setup, stabilization or measurement chain.
- Leading mechanism families:
  1. Intermittent product sealing/interface condition altered by handling or reassembly.
  2. Test fixture seal/clamp/connector seating or test-system repeatability changes during rework.
  3. Product/test stabilization, pressure regulation or temperature/time variation.
- Best first action: preserve the failing test's raw pressure-versus-time trace and exact station state; log the exact rework operation; then compare the same workpiece before/after under the same validated fixture, clamp, pressure, stabilization and cycle conditions. Include a known-good reference part only if the process already has an approved reference standard. Do not label the rework operation as causal until the changed variable is isolated.
- Branches:
  - Same workpiece passes only after its seal/joint is physically changed, while fixture/reference checks remain stable → product sealing interface becomes leading.
  - Different workpieces fail at the same station or known-good reference also fails → test fixture/system path.
  - Result changes with clamp/connector reseating while workpiece is untouched → fixture interface.
  - Result follows stabilization/time/pressure conditions rather than part identity → test-condition/control path.
- Exact component prediction: withheld; intervention details are essential to narrow it.

## C598 — Identification/read rate falls from 99% to 60%
### Frozen facts
- A production line's reading/recognition rate fell from 99% to 60%.
- The modality (barcode, OCR, RFID, vision or other), affected stations, product mix and time of change are not stated.

### Prediction
- Root-cause stance: the aggregate rate drop is insufficient to identify a reader, camera or code as defective. First separate the failure population and the stage at which recognition is lost.
- Leading mechanism families: input-mark/label quality or position; optical/RF acquisition conditions; reader/camera focus, illumination, contamination or mounting; trigger/timing and part presentation; communications/decoder/configuration changes. Do not assume an optical camera.
- Best first action: obtain paired raw examples of successful and failed reads from the same station and time window, linked to product/code identity and the reader's raw acquisition/diagnostic output. Compare whether the identifier is physically present and presented consistently, whether acquisition occurs, and whether decoding/recognition or downstream transmission fails.
- Branches:
  - No acquisition event → trigger, sensor, timing or communications-to-reader path.
  - Acquisition exists but raw signal/image is degraded → presentation, mark/label, optics/RF environment or reader front end.
  - Raw acquisition is clear but decode fails → code/configuration/decoder or format path.
  - Decode succeeds locally but line system rejects/misses it → interface, network, database or PLC handshake.
  - Failures cluster by product/label batch → source marking or product presentation before a general reader failure.
- Exact component prediction: withheld.

## C604 — Roots blower motor, star-delta transition at 11 seconds
### Frozen facts
- Motor starts at reduced voltage and initially accelerates normally.
- At about 11 seconds it should transition to full-voltage/high-speed operation.
- Instead, the motor gradually slows.
- This temporal boundary makes the star-to-delta transition the key diagnostic window.

### Prediction
- Root-cause stance: primary suspicion is a failed or unstable transition to the delta/full-voltage state, but the timer setting, contactor operation, motor terminal wiring, supply and driven load remain unverified.
- Leading mechanisms: delta contactor not closing/holding; transition/interlock or control-voltage dropout; phase loss or high-resistance contact during transition; incorrect motor connection/lead configuration; abnormal load revealed at full-voltage transition.
- Best first action: qualified electrical personnel capture the transition event using approved instruments: star/delta/main contactor coil and auxiliary-state sequence synchronized with three-phase motor current (and supply voltage if supported). No live exposed probing by unqualified personnel; never bypass interlocks.
- Branches:
  - Delta command/coil absent → timer, control logic, permission or control-supply path.
  - Coil command present but contactor state does not change → coil/mechanical/contact mechanism.
  - Contactor state changes but phase current is missing/imbalanced → power contacts, wiring, fuse or motor connection.
  - Balanced electrical transition occurs but speed falls → driven load, motor capability/connection or process load.
- Exact component prediction: withheld.

## C605 — Boiler induced-draft fan motor, contactor chatter at 15 seconds
### Frozen facts
- Reduced-voltage star start occurs.
- At the 15-second transition point the control-cabinet contactors repeatedly pull in and drop out.
- Motor does not enter stable full-voltage operation and may repeat the star-start sequence.
- This is not the same symptom as C604, although both come from the same cited source article.

### Prediction
- Root-cause stance: treat this as an unstable transition/control-hold condition, not automatically as a motor defect. Because contactors chatter, the first split is whether the coil command/supply itself collapses or the contactor drops despite a stable command.
- Leading mechanisms: control-supply voltage sag or intermittent series contact; timer/auxiliary interlock sequence; contactor coil or mechanical hold failure; overload/thermal protection interruption; transition wiring/contact issue.
- Best first action: qualified electrical personnel capture coil voltage and the timer/auxiliary/interlock state across the chatter event, synchronized with the contactor state. Verify the correct coil rating and approved test arrangement; do not bridge the overload, interlock or safety chain.
- Branches:
  - Coil voltage falls before contactor drops → trace control supply and series contacts upstream.
  - Coil voltage stays within specification but contactor releases/chatter persists → coil, mechanical contactor mechanism or unsuitable coil.
  - Timer/interlock command toggles first → sequence logic, timer or auxiliary feedback path.
  - Overload/protection contact opens first → determine why protection operates; do not simply raise settings.
- Exact component prediction: withheld.

## Dependence / source clustering
- C604 and C605 cite the same article and are treated as a source cluster, not as two independent source replications.
- C595–C598 have separate source URLs in the symptom table; source independence and incident validity will be checked after answer lookup.
- No one-case rule or ID-specific pointer is permitted. Any future change must express a cross-case invariant and then be tested on a new holdout.
