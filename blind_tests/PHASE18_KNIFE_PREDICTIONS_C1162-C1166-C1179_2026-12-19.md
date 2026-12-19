# PHASE 18 Knife blind predictions — C1162 / C1166 / C1179
Date: 2026-12-19
Branch: redesign/knife-diagnostic-strategy-v2

## Freeze declaration
These predictions are frozen using only symptom-table entries. The answer/repair table and source articles have not been consulted for these three cases. Source genre and evidence quality will be considered separately at scoring.

## C1162
**Input shown to Knife:** A Beijing DTM CNC lathe develops obvious waviness on the end face, especially during grooving or cut-off; the tool produces loud vibration noise and visible waviness at the groove bottom. During repeat testing, ordinary outside-diameter turning shows no waviness or vibration. Z-axis infeed is normal; the waviness/vibration appears during X-axis infeed.

**Frozen prediction**
- Primary causal family: X-axis/process-load-specific dynamic instability, not a general spindle fault or whole-machine vibration.
- Leading mechanism: the X-axis/tool-workpiece system loses dynamic stability under the radial/interrupted cutting load of grooving/cut-off. Candidate contributors include X-axis feed transmission/backlash or compliance, servo following/loop response under load, tool overhang/rigidity and cutting geometry. Do not assume the servo is faulty solely because the effect appears on X feed.
- Competing branches: (a) mechanical looseness/compliance in X slide, screw/support/coupling; (b) X servo drive/feedback instability; (c) cutting-tool/workholding/process resonance; (d) spindle speed/load fluctuation that is only excited by the cut.
- First action: compare the same tool/workpiece setup across a controlled no-cut X feed, light radial cut, and the problematic grooving/cut-off condition, while observing X following error/current or the closest existing CNC/drive status available. Change one variable at a time (cut depth/feed or tool overhang), not several. If no diagnostic values exist, use a safe low-load test and inspect for repeatable mechanical play/looseness under lockout.
- Branch discriminator: instability present in no-cut X movement -> axis drive/feedback or mechanical axis; appears only under cutting load and scales with tool/workholding/cut conditions -> process stiffness/resonance; follows X axis after safe axis/drive exchange -> axis-side cause; stays with cutting setup -> tool/workholding/process.
- Confidence: moderate on the load-specific X/process interaction; low on exact component.

## C1166
**Input shown to Knife:** A large CNC vertical lathe has a spindle that will not rotate and no alarm is displayed. The left tool post, which is a CNC axis, can still move; the right tool post, which is an ordinary digital-display axis, cannot move.

**Frozen prediction**
- Primary causal model: do not assume a single spindle failure. There are at least two affected functions (spindle rotation and right-hand non-CNC axis motion) while the CNC-controlled left axis remains available. This asymmetry may indicate a shared supply/enable/interlock/control boundary for the spindle and right-side axis, or two independent faults.
- Leading branches: (a) common electrical supply/control/enable or safety-permissive path feeding spindle and right-side axis; (b) separate spindle drive fault plus right-axis local drive/command fault; (c) machine-state/interlock or mode-selection condition affecting those two functions; (d) mechanical seizure in spindle plus independent right-axis binding.
- First action: establish the exact shared/non-shared architecture from visible cabinet labels and operator controls without assuming a wiring diagram is available. Check whether spindle and right axis share a power source, enable chain, mode selector, or permissive; compare their ready/power indications and whether the right-axis command is accepted. Do not jumper safety circuits or force outputs.
- Branch discriminator: both functions lose the same upstream ready/supply/permissive -> common boundary; spindle alone lacks drive-ready while right axis has its own distinct failure -> separate branches; right-axis command is accepted but no movement -> local drive/power/mechanical branch; command not accepted -> mode/enable/command path.
- Confidence: moderate that the symptom asymmetry is the key discriminator; low on whether the faults are common or independent.

## C1179
**Input shown to Knife:** A FANUC 0TC CNC lathe has unstable spindle speed during cutting, but when the spindle is started in MDI mode it rotates steadily and has no apparent problem.

**Frozen prediction**
- Primary causal family: load-/process-dependent spindle regulation or transmission issue. MDI stability argues against a continuously present gross spindle-drive failure but does not exclude a fault that appears under cutting torque.
- Leading branches: (a) spindle drive/current/torque regulation or feedback problem under load; (b) mechanical transmission/belt/gear/clutch slip or load-dependent drag; (c) cutting load variation due to tool/workpiece/process; (d) command/override or PLC state differing between automatic cutting and MDI.
- First action: compare MDI and cutting with the same commanded spindle speed and, as far as practical, comparable load. At the event, compare commanded speed with displayed actual speed and available spindle load/current indication; note whether the speed command itself changes or actual speed departs from it. Then compare a safe no-cut automatic cycle with cutting to isolate mode/program effects from torque load.
- Branch discriminator: command changes first -> program/override/PLC command path; command remains stable but actual speed droops with load/current rise -> torque capacity or mechanical load; speed oscillates with stable load and implausible feedback -> sensing/regulation; only a particular cut/tool condition triggers it -> process load.
- Confidence: moderate on load- or mode-dependent behavior; low-to-moderate on the specific spindle subsystem.

## Cross-case strategy under test
This round tests whether Knife selects a first action that separates branches rather than producing a plausible list:
1. load-induced process instability vs axis-intrinsic fault;
2. common upstream loss vs multiple independent failures;
3. command variation vs actual-speed regulation under cutting load.

No case-specific rule is proposed. Strict root, causal-family, first-action, and source-eligibility scores will be kept separate.
