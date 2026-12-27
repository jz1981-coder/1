# Phase76 — Precision Manufacturing/Automation/Process 15-Case Blind First-Action Reveal and Score

Date: 2026-12-25  
Repository: `jz1981-coder/1`  
Branch: `redesign/knife-diagnostic-strategy-v2`  
Frozen actions: `blind_tests/PHASE76_PRECISION_MANUFACTURING_AUTOMATION_15_CASES_FROZEN_ACTIONS_2026-12-25.md`

## 1. Integrity and scoring

The first actions were committed before answer rows were opened. This is one answer-hidden first-pass run, not repeated independent sessions or multi-round technician execution.

- **Strong:** directly tests the physical boundary containing the recorded mechanism and has useful result branches.
- **Partial:** direction is related but misses a key discriminator or candidate branch.
- **Unscorable exact root:** source does not provide one confirmed final mechanism; first-action quality can still be assessed.

## 2. Reveal and first-action review

| Case | Recorded mechanism/result | Frozen first-action assessment |
|---|---|---|
| C988 | Wax-like material on bolt threads, excess adhesive in the mating thread hole and a pre-existing microcrack in the thread plate caused cracking under normal tightening load and a sharp torque drop. | **Strong.** Torque-angle curve, actual angle, joint stack-up and calibration directly expose the abnormal joint boundary; a later round should explicitly inspect wax/adhesive contamination and thread-plate defects. |
| C989 | Grinding-wheel dynamic imbalance, coupling lock/drive clearance, spindle-bearing wear and insufficient preload combined to create chatter. | **Strong.** Chatter spacing plus wheel/workpiece speed, vibration, balance, dressing and spindle/support inspection targets the recorded rotating-system causes. |
| C990 | Hardening-liquid level was actually adequate; the level-detection switch itself had failed. | **Strong.** Independent actual-level versus indicated-level/switch comparison directly separates process shortage from sensor failure. |
| C991 | Arc-voltage sensor connector was loose and an arc-voltage limiting diode was damaged, corrupting torch-height feedback. | **Strong.** Same-cut arc voltage/current, torch-height feedback and gas/ground comparison directly targets the feedback signal chain. |
| C992 | The source does not disclose one final root. Mechanical condition and PNS program were checked; restoring controller backup/cold-start and reteaching removed the shift. | **Strong first split; exact root unscorable.** Reference frame/TCP/fixture/encoder comparison is the correct first separation for a common shift without alarms, but the source does not prove which configuration state caused it. |
| C993 | Rigid square-tooth aluminum fixture had a small, corner-contact area against the workpiece; high contact voltage/current density caused local electrochemical dissolution and loss of oxide film. | **Strong.** Mapping the bright/thinned region against fixture contacts and local film thickness directly tests current-density/contact geometry. |
| C994 | PLC input module failed: X111 input indicator did not light despite valid wiring; the output point and intermediate relay were separately checked. | **Strong.** Manual/auto command, PLC input/output, relay/contactor and motor-supply chain correctly isolates a common input/control boundary. |
| C995 | Repeated press faults were ultimately associated with cracked base sealing compound and moisture ingress under the base; earlier pump/valve/level repairs only gave temporary relief. The source is a low-authority repair story. | **Partial.** Failure-history review is useful, but the first action should explicitly include external moisture ingress, base perimeter sealing and environmental/installation conditions after repeated hydraulic repairs fail. |
| C996 | The source provides a hydraulic-versus-electrical decision tree for sluggish/sticky forging-hammer movement, but does not disclose the actual machine's confirmed root. | **Strong first split; exact root unscorable.** Supply/return pressure, accumulator, valve response and actual hammer motion correctly separate electrical command, hydraulic response and mechanical friction. |
| C997 | A power outage was followed by detachment of three rows of suspended-wall refractory bricks and movement of the wall structure. | **Strong.** Safe shutdown inspection of anchors/supports, shell hot spots and refractory condition is appropriate; no hazardous hot-zone entry or forced operation was proposed. |
| C998 | Pressure loss may result from a clogged hydraulic filter or an unlevel/tilted mold/table; the source does not establish which cause applied to this machine. | **Partial.** Pump-outlet versus platen pressure and leakage/valve checks are useful, but the first action should explicitly include filter differential/condition and platen/table level as parallel candidates. |
| C999 | Haul-off was not enabled because the NPS unit remained in single-action rather than linked mode; an RS485 communication connection was intermittent, and line-speed display was unsynchronized. | **Partial.** Command, permissive, synchronization and drive state are relevant, but the first action should explicitly verify upstream machine mode and RS485 communication/terminal integrity before examining haul-off mechanics. |
| C1000 | The source does not identify the actual cause of the reported power-network opens; it provides a general path for hidden PCB open circuits and warns that AOI/visual checks cannot rule them out. | **Strong first split; exact root unscorable.** Fixture/probe verification followed by independent continuity and board-path tracing correctly separates test-contact error from a real PCB open. |
| C1001 | Periodic axial turning waves can arise from feed-transmission periodic error, gear/rack engagement, lead screw/light-bar transmission, support coaxiality or carriage guide condition; the source is a diagnostic tree, not one root. | **Strong first split; exact root unscorable.** Wave pitch versus feed/screw/gear ratios is the correct first discriminator before replacing spindle or tool parts. |
| C1002 | Two distinct faults: tailstock screw/taper wear and poor taper contact; carriage feed-handle disengagement involved the worm detent spring/control plate/positioning spring. | **Strong.** Separating the two symptoms and inspecting taper contact/ejection versus handle detent/retention avoids forcing a false common cause. |

### First-action tally

- Strong: **12/15**
- Partial: **3/15**
- Weak: **0/15**
- Exact-root unscorable: **4 cases** (C992, C996, C998, C1000).

Unscorable exact-root cases remain in the first-action denominator; they are not counted as exact-root hits.

## 3. Gaps exposed

1. Repeated press faults after multiple component repairs need a stronger external environment/base-sealing/moisture-ingress review.
2. Hydraulic press pressure decay needs filter differential and table/mold level as explicit parallel branches.
3. Line-synchronized equipment that will not start needs explicit upstream single/linked mode and fieldbus terminal/communication verification.

## 4. Acceptance decision

**Not accepted as production Knife.** The 12/15 strong first-action result is a single-run alignment score. Four sources do not support a unique exact-root score. The three partials are concrete reusable decision gaps and should be added before the next holdout. No Yuanbao testing has been performed.
