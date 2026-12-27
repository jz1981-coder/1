# Knife cross-case holdout predictions — C1368 / C1372 / C1373

Status: FROZEN BEFORE ANSWER REVEAL
Purpose: cross-validate the general physical-boundary ranking defect identified in C1342/C1361/C1362.
Blindness: only symptom-index entries were consulted before this freeze; answer/repair rows were not consulted.

## C1368 — worktable exchange stops halfway

### Symptom
During automatic worktable exchange, the sequence often stops halfway. When the hydraulic piston hook extends toward the worktable, the machine stops and does not execute the next command, with an alarm.

### Physical chain
Exchange request/interlocks -> hydraulic valve command -> pressure/flow to hook cylinder -> cylinder stroke -> hook-to-worktable capture geometry/contact -> position/lock confirmation -> next PLC sequence.

### Round 1 first action
At the failed exchange state, preserve the sequence and inspect the exact stop point. Compare (a) hook extend command, (b) actual cylinder movement/stroke, and (c) physical hook alignment/engagement with the worktable. Verify pressure at the existing gauge during the same action. Do not force the table or bypass interlocks.

Why: the symptom identifies a specific physical transition—hook approaching/capturing table—not a generic machine-wide hydraulic failure. The highest-value split is whether energy/stroke is missing or the hook physically fails to engage/align.

Branches:
- Command absent: trace sequence permissive/interlock and preceding state confirmation.
- Command present, pressure low/no cylinder stroke: inspect valve/pilot/pressure supply and cylinder.
- Pressure and cylinder stroke normal, but hook does not capture: inspect hook geometry, pin/slot alignment, obstruction, wear and table position.
- Hook captures but next sequence does not advance: inspect lock/position sensor actuation and signal at sensor versus PLC input.

### Round 2
Follow only the branch outcome. If physical capture fails despite normal stroke, measure/compare hook and table alignment and inspect loaded contact surfaces before PLC logic. If the cylinder does not move, compare pressure upstream/downstream of valve and confirm spool movement. If the sensor fails to change after physical capture, test sensor target/gap and wiring.

### Round 3 closure
Require repeated safe exchanges with verified capture, lock confirmation and sequence progression. A cleared alarm alone is insufficient.

Confidence: medium-high.

## C1372 — tailstock moves backward while clamping workpiece

### Symptom
During workpiece clamping, the tailstock shifts backward, leaving the workpiece held only by the chuck; long shafts cannot be machined.

### Physical chain
Clamp command -> hydraulic/pneumatic force source -> tailstock cylinder/piston -> piston rod and mechanical connection -> tailstock body/guide -> quill/center -> workpiece axial reaction force.

### Round 1 first action
With the workpiece secured and machine in a safe state, compare tailstock cylinder pressure/force during clamp with actual tailstock displacement. Mark/observe the tailstock body and quill separately to determine which interface moves relative to the bed. Check whether the retreat occurs immediately at clamp or only after cutting load.

Why: this directly separates inadequate holding force from a mechanical force-transfer/locking interface that slips under reaction load.

Branches:
- Pressure/force falls as retreat begins: inspect supply, directional/holding valve, cylinder leakage and pressure retention.
- Pressure remains stable but tailstock body retreats: inspect mechanical locking/clamping interface and bed contact.
- Body remains fixed but quill/center retreats: inspect quill lock, internal cylinder connection, rod coupling and travel stop.
- No retreat without cutting load but retreat under machining: assess actual axial reaction/load and holding capacity; do not assume static pressure proves adequate clamping.

### Round 2
Use the observed moving interface to focus inspection. Do not dismantle the hydraulic station before proving pressure/force loss. If body or quill shifts with pressure stable, inspect mechanical lock/connection and contact surfaces.

### Round 3 closure
Verify no relative movement at the identified interface under the same clamping and representative safe load; confirm workpiece support and machining stability.

Confidence: medium.

## C1373 — tailstock quill vibrates and travel is insufficient

### Symptom
During tailstock movement, the quill shakes and does not reach the required travel position.

### Physical chain
Command -> valve/actuator energy -> cylinder force/stroke -> rod/quill coupling -> quill guide/bushing -> center/quill travel -> end-position feedback.

### Round 1 first action
Observe whether vibration and short travel occur together at the same point in the stroke. Compare cylinder pressure during movement, actual quill displacement, and relative movement/play at the quill-to-rod/guide interface. Check for visible external binding or obstruction before changing pressure settings.

Why: simultaneous vibration and incomplete travel point to force transmission or guided movement; a pressure-only test may miss a local mechanical bind.

Branches:
- Pressure drops or oscillates with movement: inspect supply, valve flow, air ingress/internal leakage and actuator.
- Pressure remains stable but quill shakes/halts at a repeatable position: inspect guide/bushing wear, misalignment, contamination and local binding.
- Cylinder/rod moves smoothly but quill lags or jumps: inspect rod-to-quill connection, pin/key/coupling and looseness.
- Quill reaches full travel but position feedback is absent: inspect limit/position sensor and its target/wiring.

### Round 2
Use the exact point in travel where the fault occurs to inspect the corresponding guide/connection; compare full-stroke movement unloaded versus under normal safe load. Avoid broad teardown until the moving interface is localized.

### Round 3 closure
Verify smooth full stroke, no abnormal vibration, stable end-position signal and repeatability after repair.

Confidence: medium.

## Frozen scoring rubric
Evaluate:
- whether the selected first action tests the most local, highest-information physical boundary;
- whether method operators actually alter action ranking;
- whether moving/loaded contact interfaces are explicitly considered;
- whether branches depend on observed outcomes;
- whether actions are field-realistic and safe;
- whether the exact initiating mechanism is supported, not guessed.

No answer-specific rules, case-ID pointers, or post-reveal edits are permitted in this prediction file.
