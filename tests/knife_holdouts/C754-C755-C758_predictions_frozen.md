# Knife holdout predictions — C754/C755/C758
Status: FROZEN BEFORE ANSWER LOOKUP
Source: 用户案例库《工业设备维修案例集_全量1393例.md》症状表 lines 704–708. C756/C757 are excluded as source-unclear generic statements.
Single-context ChatGPT simulation; not target runtime execution.

## C754 — CK1436 CNC lathe cross-slide (feed transmission) moves with difficulty or cannot move
### Engine candidate mechanisms (offline test fixture)
M1 — guideway/gib mechanical binding from inadequate lubrication, contamination, wear, or excessive gib preload.
- Support: slide movement itself is difficult/blocked.
- Unknown: whether resistance is uniform or position-specific; lube delivery; gib adjustment; contamination.
- Prediction: high mechanical resistance remains even when drive torque is removed or the screw is disengaged; guideway/lube evidence abnormal.
M2 — ball screw/nut, coupling, bearing or transmission seizure/misalignment.
- Support: the symptom is in the feed transmission.
- Unknown: screw condition, backlash, support bearing, coupling.
- Prediction: resistance localizes to screw rotation or a stroke region; guideway may move freely when decoupled.
M3 — servo/drive/brake/control-permission fault prevents commanded motion or applies holding torque.
- Support: CNC axis motion can be inhibited electrically.
- Against/unknown: “moves with difficulty” suggests possible mechanical resistance but no drive alarm or current data.
- Prediction: abnormal current/torque, position error, brake release or drive status while mechanical path itself is free.
M4 — chip/foreign object or damaged wiper/cover obstructs travel.
- Support: direct physical obstruction can prevent slide movement.
- Unknown: visual condition and stroke location.
- Prediction: obstruction visible at the affected travel zone.

### Candidate actions compared
A. Review existing servo alarm/current/torque and position-error trace during the fault window; identify whether command is present and where motion stalls.
B. Inspect accessible guideway/wiper/cover for chips or physical obstruction with machine isolated.
C. Verify lubrication delivery at the slide's actual metering point during a normal lubrication cycle.
D. Mechanically decouple the feed screw/servo and separately test slide and screw resistance (intrusive).

### Selected first action
B — with machine safely isolated, inspect the accessible slide travel path, wipers and covers for a direct obstruction at the position where motion becomes difficult. This is the lowest-burden first discriminator before dismantling or commanding a potentially binding axis.
Boundary: slide/guideway travel path.
Window: machine stopped, isolated and secured; do not force the slide.
Core observation: presence/absence of a physical obstruction at the binding travel zone.
Branches:
- B1: obstruction found → preserve its location and determine whether it is the initiating cause or secondary debris; remove only under site procedure, then retest under controlled conditions.
- B2: no obstruction → next use existing drive trace if available; otherwise check lube delivery before any mechanical decoupling.
Limitation: if there is no safe access without removing guards/covers, stop and use the existing drive trace first.

## C755 — gantry machining center spindle tool-clamping looseness
### Engine candidate mechanisms (offline test fixture)
M1 — insufficient drawbar force from fatigued/broken disc springs, drawbar wear or incorrect adjustment.
- Support: tool is loose at spindle retention.
- Unknown: measured retention force, spring stack condition, drawbar travel.
- Prediction: clamp force below machine specification or inconsistent drawbar stroke.
M2 — hydraulic/pneumatic clamp supply or pressure-control fault.
- Support: some spindle clamp systems depend on fluid/air pressure; architecture is unknown.
- Unknown: actual clamp architecture and pressure during clamp.
- Prediction: pressure/actuation at the relevant cylinder is below specification or unstable during clamp.
M3 — worn/damaged gripper segments, pull stud/retention knob, or mismatch of toolholder/pull stud.
- Support: direct retention interface can loosen despite normal actuation.
- Unknown: toolholder standard, pull-stud type, wear and compatibility.
- Prediction: abnormal contact/wear or incorrect pull-stud geometry at the spindle/tool interface.
M4 — spindle taper contamination/damage or toolholder seating problem.
- Support: poor seating may present as unstable clamping.
- Unknown: taper cleanliness, contact pattern, holder condition.
- Prediction: contact pattern or seating inspection reveals contamination/damage.

### Selected first action
A — confirm actual clamp force against the machine's specified acceptance range using the approved retention-force test method, with the correct toolholder/pull-stud type and qualified personnel.
Boundary: spindle drawbar/gripper to pull-stud retention interface.
Window: spindle stopped and secured; use the manufacturer's/site-approved clamp-force test procedure.
Core observation: measured retention force versus the correct machine specification.
Branches:
- A1: force below spec → Engine raises M1/M2; next distinguish spring/drawbar mechanics from supply/actuation using actual architecture and pressure data.
- A2: force within spec → Engine raises M3/M4; next inspect pull-stud/gripper compatibility and taper seating.
Feasibility caveat: if the approved test gauge/procedure is not available, do not demand it as a prerequisite; first verify clamp architecture and available pressure/stroke indicators, or stop at the measurement boundary. Never improvise a force test.

## C758 — 4# stacker-reclaimer tail-carriage lower roller abnormal vibration data
### Engine candidate mechanisms (offline test fixture)
M1 — roller bearing damage, lubrication failure or internal clearance.
- Support: rotating roller vibration abnormal.
- Unknown: frequency spectrum, temperature, noise, lubrication and bearing condition.
- Prediction: characteristic bearing-frequency components, local temperature/noise or roughness.
M2 — roller imbalance, eccentricity, shaft bend or buildup on rotating surface.
- Support: rotating roller can generate 1× rotational vibration.
- Unknown: speed, runout, buildup and phase.
- Prediction: vibration dominated by 1× with corresponding runout/imbalance evidence.
M3 — mounting/base/shaft alignment looseness or structural resonance.
- Support: tail-carriage roller support structure may transmit or amplify vibration.
- Unknown: fastener condition, base stiffness, alignment, natural frequency.
- Prediction: directional/structural response, looseness or resonance behavior.
M4 — sensor, mounting, cable, acquisition channel or data-processing fault.
- Support: only abnormal “vibration data” is stated; actual physical vibration is not independently confirmed.
- Prediction: independent portable measurement disagrees with installed channel or signal changes with sensor/cable mounting.

### Selected first action
A — validate the reported abnormality with an independent, suitable portable vibration measurement at the same bearing housing, direction, speed and load as the installed sensor's fault-window reading; compare the two values.
Boundary: installed vibration sensor/channel ↔ actual bearing-housing vibration.
Window: same stable operating condition and safe access; if safe access cannot be established, use existing data only and stop.
Core observation: agreement/disagreement between installed channel and independent measurement under matched conditions.
Branches:
- A1: independent reading agrees → Engine retains M1/M2/M3 and should use spectrum/phase/location next to localize mechanical source.
- A2: independent reading is normal or materially disagrees → Engine raises M4; next inspect sensor mounting, cable and acquisition channel before mechanical repair.
No live contact with rotating parts; measurement must be performed by qualified personnel at a safe approved point.

## Method-use audit
Principles used as reasoning proxy only: distinguish physical fault from measurement-chain fault; consume existing evidence first; prefer accessible low-intrusion inspection; verify the exact physical quantity under matched conditions; do not assume architecture or special tools. No actual Engine snapshot or K/D/B/Q retrieval trace was supplied.
