# Phase63 — Servo/Feedback 15-Case Blind First-Action Reveal and Score

Date: 2026-12-24  
Repository: `jz1981-coder/1`  
Branch: `redesign/knife-diagnostic-strategy-v2`  
Frozen actions: `blind_tests/PHASE63_SERVO_FEEDBACK_15_CASES_FROZEN_ACTIONS_2026-12-24.md`

## 1. Integrity

The 15 first actions were frozen before answer rows were opened. This is one answer-hidden first-pass run. It does not establish independent-session stability or multi-round root-cause convergence.

C1352 is a multi-example troubleshooting source rather than one uniquely described incident; its first-action alignment can be reviewed, but it is excluded from unique exact-root scoring. C1356 lacks the original symptom/trigger details and is unscorable for diagnostic action quality, even though the answer row contains a later repair clue.

## 2. Reveal and first-action review

| Case | Recorded mechanism/result | Frozen first-action assessment |
|---|---|---|
| C1341 | E-axis following error was caused by a faulty SN75115 receiver chip; feedback values jumped abnormally. | **Strong.** Command/actual/following-error capture directly separates command, feedback and physical-motion paths. |
| C1343 | Drive-node/current-detection errors were caused by excessive incoming supply voltage (measured 406V), not a PROFIBUS cable fault. | **Partial.** Bus-node comparison was useful, but the first action did not explicitly measure drive input voltage. This drove the new servo supply/load protocol. |
| C1344 | Intermittent NC alarm 104 came from an X-axis feedback cable that failed in a moving/flexing section. | **Strong.** Capturing the first detector/feedback state in the fault window targets the actual boundary. |
| C1345 | Reference instability came from encoder zero-pulse interference after the shield connection was detached. | **Strong.** Physical mark, reference transition and coordinate comparison exposes the feedback/index path. |
| C1346 | Tachogenerator rotor had detached from the motor shaft, causing speed feedback instability and failure to settle. | **Strong.** Command/actual speed, feedback and current through deceleration exposes the speed-feedback discrepancy. |
| C1347 | X-axis optical scale zero mark was contaminated; the zero pulse was not reliably recognized. | **Strong.** Reference/index input compared with actual coordinate is the correct first boundary. |
| C1348 | Tachogenerator winding fault caused speed-related vibration/feedback instability. | **Strong.** Comparing feedback oscillation with motor current/vibration separates signal feedback from mechanical vibration. |
| C1349 | Tachogenerator rotor was loose on the motor shaft, producing speed variation and post-stop oscillation. | **Strong.** Command/actual velocity and feedback comparison targets the actual speed loop. |
| C1350 | Encoder internal screw loosened and shorted the +5V supply, causing speed runaway. | **Strong.** Securing the machine and comparing command with retained feedback trace targets the encoder/feedback path without unsafe retest. |
| C1351 | Optical scale reference mark was obscured by oil mist; zero pulse was lost and the axis hit the hard limit. | **Strong.** Comparing deceleration input, scale value and homing sequence in the original event avoids repeating a hard-stop collision. |
| C1352 | Source gives multiple examples of RC90 faults: encoder cable, encoder and drive CN2 receiver faults. | **Strong action pattern; not a unique case.** Inspecting the encoder communication path and distinguishing power-up from motion-dependent failure covers the example family, but this source must not count as a unique root-cause case. |
| C1353 | X-axis overload/servo faults were caused by a dry/damaged rear motor bearing; the encoder then required calibration after repair. | **Partial.** Signal-order capture was useful, but the first action did not explicitly separate motor mechanical drag/bearing condition from feedback and drive faults. This drove the servo supply/load protocol's bearing/load check. |
| C1354 | X-axis size error was caused by abnormal encoder A-phase feedback. | **Strong.** A known command/actual displacement pair with feedback comparison directly tests scale/feedback. |
| C1355 | Drive speed-amplifier saturation followed a loose encoder coupling, so speed feedback was low. | **Strong.** Torque/current, actual speed and following-error capture targets the feedback/drive boundary. |
| C1356 | Original symptom and trigger window are absent from the index row; the answer row later mentions dust entering an encoder through a cover gap. | **Unscorable.** The frozen action correctly requested the missing original symptom before pretending to diagnose. |

### First-action tally

- Strong action alignment: **12/15**
- Partial: **2/15**
- Source-incomplete/unscorable: **1/15**
- No unsafe forced retest was proposed for runaway or hard-limit cases.

This is a first-action alignment result only, not an exact-root hit rate. The source for C1352 is not a unique incident and C1356 is not a valid blind diagnostic case.

## 3. Generic rule addition prompted by partial cases

Added `servo_drive_supply_and_load_protocol` to the Knife executor contract:
- capture command, actual feedback, following error and current in the same event;
- measure actual drive input voltage and DC bus rather than assuming a fieldbus cable fault from a drive-node alarm;
- distinguish high supply voltage, physical bus/PHY failure, motor bearing/mechanical drag, motor/drive power-stage faults and encoder/tachogenerator feedback;
- inspect motor bearings, lubrication and free rotation under isolation.

This is a reusable mechanism-family protocol, not a case-specific pointer.

## 4. Software validation

Latest code/test head: `0471583c41bc985ab325f64c0f9a5194b765d83f`

- Push run `51389765160`: success.
- PR run `51389779242`: success.
- Experience Compiler: **524 passed**.
- Engine Runtime: **123 passed**.
- Total: **647 passed**.

The tests validate the executor contract and structural gates. They do not validate model reasoning accuracy or multi-round root-cause convergence.

## 5. Acceptance decision

**Not accepted as production Knife.**

The first-action result is promising for servo/feedback faults, but:
1. it is one run per case, not repeated independent sessions;
2. it is not a multi-round replay with technician observations and Engine state transitions;
3. one partial case remains around distinguishing supply voltage from fieldbus faults, and another around motor bearing load versus feedback;
4. the latest servo supply/load protocol still requires CI verification at report time.

The next internal phase must verify the new protocol, replay C1343 and C1353 through multiple rounds, and continue the full holdout regression before any Yuanbao test.
