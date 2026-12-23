# Phase63 — 15-Case Servo/Feedback Blind First-Action Freeze

Date: 2026-12-24  
Repository: `jz1981-coder/1`  
Branch: `redesign/knife-diagnostic-strategy-v2`  
This set uses new case IDs not included in the Phase60–62 replay sets. Only symptom/index rows were read before freezing.

## Freeze rules

- One primary first action and explicit result branches per case.
- Preserve the fault window; do not repeatedly power-cycle, force homing or reproduce runaway motion.
- Servo/encoder checks must compare command, actual feedback and physical motion; no alarm-label-only component replacement.
- Any uncontrolled motion requires stop/isolation and securing the machine before diagnostics.
- Incomplete source records are not scored as exact-root cases.

## Frozen first actions

| Case | Symptom available at freeze | Frozen first action | Pre-registered branches |
|---|---|---|---|
| C1341 | DC-servo E-axis produces “EAXIS EXCESS FOLLOWING ERROR” during movement. | Capture commanded position/velocity, actual feedback and following error in the same fault window. | A: command remains but actual lags → drive/motor/feedback/mechanical load. B: command itself drops or oscillates → NC/PLC command/enable path. C: feedback jumps while physical motion is smooth → encoder/tachogenerator/feedback chain. |
| C1343 | Siemens 802D intermittently reports PROFIBUS-DP drive-node error; sometimes the affected node varies among A1/X/Y/Z; power cycling temporarily restores operation. | Capture the PROFIBUS diagnostic node and bus state at the fault before restart; compare whether one node or the shared bus fails. | A: same node fails → that node's power, connector, termination and interface. B: varying nodes/shared bus faults → common bus cable, shield/termination, power and master interface. |
| C1344 | Siemens 8M machine stops after tens of minutes with NC alarm 104; restart temporarily restores operation. | Preserve the alarm and capture the first detector/feedback signal or NC state that changes at the instant of the stop; do not use restart as the diagnostic action. | A: one detector/feedback signal drops first → trace that sensor, cable and receiver. B: all detector states remain valid but NC stops → trace shared control power, bus or NC state. |
| C1345 | FAGOR 8030 X-axis reference position is unstable. | During one approved homing event, compare the physical reference mark, reference/index input transition and recorded machine coordinate. | A: input transition varies → sensor/target/bracket/wiring. B: input repeats but coordinate differs → encoder index, scale, coupling or reference parameter. |
| C1346 | FANUC 6ME X-axis speed is unstable; after stopping it oscillates around the target and sometimes cannot settle. | Record commanded speed, actual speed/position feedback and servo current through the deceleration/settling window. | A: command stable but actual feedback oscillates → feedback/servo loop or drive. B: command oscillates → NC command/loop settings. C: feedback stable but physical vibration remains → mechanical transmission/load. |
| C1347 | FANUC 11M X-axis reference return reports PS200. | Compare the X-axis reference/limit input sequence with actual machine coordinate during the failed return. | A: reference/limit transition absent or out of order → switch/target/wiring. B: transition correct but coordinate/PS200 remains wrong → reference offset, encoder index or parameter. |
| C1348 | X-axis vibration/noise occurs only during movement; vibration frequency varies with movement speed and is absent at rest. | Compare encoder feedback/actual velocity with motor-side vibration/current during a controlled, safe motion window. | A: feedback oscillation tracks the vibration → encoder/cable/feedback mounting. B: feedback is stable but vibration tracks speed → motor, coupling, screw, bearing or mechanical resonance. |
| C1349 | FANUC 6ME X-axis speed varies; after stop it oscillates around the commanded position, sometimes requiring power-off to recover. | Capture command versus actual velocity/position and following-error trend through the stop/settling event. | A: command steady, actual oscillates → servo feedback/drive/mechanical loop. B: command oscillates → NC control/command state. C: actual position jumps without matching physical motion → feedback signal integrity. |
| C1350 | Siemens 6SC610/1FT5 X-axis accelerates from low speed to uncontrolled high speed and reports speed runaway. | Stop and secure the machine; from the retained trace, compare commanded speed with actual encoder/drive feedback before any powered retest. | A: command remains low but actual feedback/runaway rises → encoder/feedback/drive commutation path. B: command rises unexpectedly → NC/PLC command or control-state corruption. |
| C1351 | Siemens 840C X-axis decelerates during homing but does not stop, hits hard limit and position value jumps. | Compare the deceleration-switch input, encoder/scale position and NC homing sequence in the original event window; do not repeat homing into the hard stop. | A: decel input absent/late → switch/target/wiring. B: input occurs but axis continues → sequence/drive/parameter. C: encoder/scale value jumps → feedback cable/scale/interface. |
| C1352 | Yaskawa Σ7/Σ8 RC90 alarm: either immediate at power-up or intermittent during operation, sometimes temporarily clearing after power-off. | Preserve whether RC90 is present immediately at power-up or appears only during motion, then inspect the encoder communication path and connector state under isolation. | A: immediate at power-up → open circuit, connector or encoder hardware. B: intermittent during motion → cable flex, loose contact, shield/ground or EMI path. |
| C1353 | Siemens 802D X-axis reports 380500 overload, 025201 servo fault, 021612 servo-enable signal and 003000 emergency stop during cutting. | Capture the order of X-axis enable, overload and emergency-stop signals in the same event; identify which state changes first. | A: enable drops first → interlock/PLC/enable chain. B: enable remains but current/lag rises → motor, drive, feedback or mechanical load. C: feedback drops before overload → encoder/cable/connector path. |
| C1354 | CNC 862 X-axis machining size error reaches 0.32 mm over 250 mm, with no alarm. | Measure one known commanded displacement against actual physical displacement over the same 250 mm travel and compare the feedback scale. | A: proportional error → unit/scale/encoder ratio. B: fixed offset → coordinate/compensation. C: direction/reversal-dependent error → backlash, coupling or transmission. |
| C1355 | CNC lathe reports X-axis “mechanical fault”; drive alarm 15 indicates speed-amplifier output saturation for too long. | Capture torque/current command, actual current, actual speed and following error during the saturation event. | A: high current with motion lag → mechanical resistance/load or motor fault. B: command saturates with little actual current → drive/motor power path. C: feedback signal is invalid/jumps → encoder/feedback chain. |
| C1356 | Source only states that screw-side bearings and amplifier were checked/replaced, the fault persisted, and replacing the motor cleared it; original symptom and trigger window are missing. | Do not guess a first physical check; retrieve the original symptom, axis, alarm, trigger state and measurements before scoring the case. | A: source details recovered → freeze a new first action before reading any additional answer/repair details. B: source details unavailable → classify as unscorable for action efficiency and exact root cause. |

## Freeze integrity

- Selected IDs: C1341, C1343–C1349, C1350–C1356.
- No answer rows for these 15 cases were opened before this file was committed.
- C1356 is explicitly marked as a source-completeness gate, not a scored root-cause case.
- The frozen action text must not be edited after answer reveal; any improvement belongs in the reveal/scoring report.
