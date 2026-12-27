# Phase68 — Cross-Domain Process/Drive/Mechanical 15-Case Blind First-Action Reveal and Score

Date: 2026-12-25  
Repository: `jz1981-coder/1`  
Branch: `redesign/knife-diagnostic-strategy-v2`  
Frozen actions: `blind_tests/PHASE68_CROSS_DOMAIN_15_CASES_FROZEN_ACTIONS_2026-12-25.md`

## 1. Integrity and scoring

The 15 first actions were committed before the answer rows were opened. The cases were not used in the previously recorded Phase32–67 test sets. This is one answer-hidden first-pass run, not repeated independent sessions or multi-round technician execution.

- **Strong:** directly tests the physical boundary containing the recorded failure and has useful result branches.
- **Partial:** direction is related but omits an important discriminating check or branch.
- **Unscorable exact root:** source does not establish one unique final initiating mechanism. This does not automatically invalidate first-action quality.

## 2. Reveal and first-action review

| Case | Recorded mechanism/result | Frozen first-action assessment |
|---|---|---|
| C823 | Active shaft-head/weld interface cracked and the hot-fit between shaft head and shaft tube loosened; drive could not transmit torque to the drum. | **Strong.** Comparing rotation across reducer, gears, shaft head and drum directly locates the first lost transmission interface. The next round must inspect weld/fit/locking details, not assume a key failure. |
| C824 | Vacuum-line flange, hose or gasket leakage, and/or suction-box panel blockage/wear; the vacuum pump itself was not the primary issue. | **Strong.** Same-condition pump/header versus couch-roll branch vacuum separates pump capacity from downstream leakage/restriction and roll sealing. |
| C825 | After a 20-day shutdown, sediment/fiber/silica scale remained in the black-liquor tank; large-flow startup accelerated multi-effect fouling, while a torn drum-filter screen allowed fibers into the system. | **Partial.** Time-ordered trend reconstruction is the right first move, but the frozen action should explicitly inspect tank-bottom sediment, startup feed rate and filter-screen integrity as a linked solids-ingress path. The source is multi-factor and does not justify a single-component root. |
| C828 | The legacy low-pressure shower's pneumatic/electrical actuation or oscillating mechanism failed, leaving felt cleaning uneven. | **Partial.** Header/branch pressure and nozzle flow are useful, but the first action omitted direct comparison of oscillation command, actual traverse/oscillation and the pneumatic-electrical linkage. |
| C832 | The No. 51 dryer-cylinder rotary siphon pipe was fatigued/worn and broken; No. 49 was only suspected and was actually intact. | **Strong.** Comparing two affected cylinders with adjacent cylinders using impact/vibration and inlet/return evidence avoids replacing a merely suspected siphon and correctly separates the true failed cylinder. |
| C833 | Internal drainage siphon tubes in several dryer cylinders were worn through; condensate accumulated and reduced heat-transfer efficiency. | **Strong.** Mapping cold cylinders and comparing steam/condensate branches correctly targets the shared and individual siphon/return paths. |
| C834 | Upper-calender-roll universal-joint crosshead bearing clearance had increased, causing load fluctuation and abnormal noise. | **Strong.** Same-event drive load/speed and roll comparison leads to a mechanical transmission/bearing branch without changing nip/tension settings blindly. |
| C837 | A mechanical key/pin in the return-paper roll transmission failed; after tensioning, the shaft moved slightly in reverse and generated negative-speed feedback, tripping the drive during crawl-to-run transition. | **Partial.** Transition capture is useful, but the frozen action omitted direct comparison of motor rotation with the driven roll's actual direction/movement and the negative-feedback sign. |
| C838 | The VFD itself had an internal output/stability fault; motor and mechanical checks were normal. The source does not disclose a confirmed component-level repair diagnosis. | **Strong for drive-vs-reference isolation; exact internal component unscorable.** Command/reference versus actual output frequency and DC-bus/input comparison directly distinguishes upstream reference instability from drive output instability. |
| C840 | Cross-web coating streaks were associated with backing-roll bearing clearance/axial runout, loose blade mounting or coupling wear, changing the coating gap periodically. | **Strong.** Fixed-position streak mapping plus backing-roll runout, blade mounting and wet-coat distribution directly tests the mechanical geometry/flow split. |
| C843 | Unstable kiln hydraulic thrust-roller motion could arise from relief valve, pump, piping/cylinder leakage, directional/flow-control valve contamination or abnormal roller arrangement/downhill force. The source does not disclose one confirmed final component. | **Strong first split; exact root unscorable.** Same-cycle command, hydraulic pressure, movement and position feedback correctly separate control, supply, actuator and external mechanical load. |
| C852 | The upper slewing support lacked sealing; dust entered the bearing from above, increasing rotational resistance. | **Strong.** Noise/current/temperature plus inspection of the bearing's upper dust ingress and lubrication targets the actual support boundary. |
| C857 | Cement adhered to the rotary-bin lower-limit tuning-fork level switch, leaving a false “material present” signal and withholding the feeder start permission. | **Strong.** Actual outlet material/flow compared with level indication and feeder command directly distinguishes false level confirmation from bridging and feeder failure. |
| C858 | The bulk-loader pressure-controller nozzle was blocked by dust/debris, causing an immediate startup alarm. | **Strong.** Comparing actual pressure at the process connection with displayed value and checking the pressure takeoff/nozzle directly tests the recorded blockage mechanism. |
| C862 | The agitator shaft-bearing connection suffered mechanical fatigue fracture. | **Partial.** Motor current, shaft speed and gas-flow correlation is useful, but the first action should explicitly compare motor-shaft rotation with agitator shaft/impeller rotation and inspect the coupling/shaft connection for loss of torque transmission. |

### First-action tally

- Strong: **11/15**
- Partial: **4/15**
- Weak: **0/15**
- Exact root unscorable: **2 cases** (C838 component-level internal cause; C843 unique final cause).

The two unscorable exact-root cases are still included in the first-action alignment tally because their symptom-to-boundary diagnostic actions can be assessed. C825 is a multi-factor source and is scored only for first-action quality.

## 3. What improved and what remains

The first-action plan is materially better than the Phase66 result (5 strong / 10 partial), especially on:
- source-versus-branch vacuum and process delivery;
- cylinder steam/condensate comparison;
- same-event drive load versus mechanical transmission;
- distinguishing false level indication from actual material-flow failure;
- pressure-process connection versus controller indication.

Four partials remain:
1. solids/fiber ingress and startup fouling in a process system;
2. pneumatic/electrical oscillating mechanism actuation;
3. actual driven-roll direction versus motor/drive feedback during crawl-to-run;
4. torque transmission from motor shaft to agitator shaft/impeller.

## 4. Acceptance decision

**Not accepted as production Knife.** The 11/15 strong first-action result is a useful improvement signal on this one cross-domain set, but it does not prove repeated-run stability, multi-round root-cause convergence or field execution quality. Two cases lack a unique exact root in the source. The next phase must address the four partials with reusable protocols, then use a fresh answer-hidden holdout set and repeated independent sessions.
