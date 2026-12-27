# Phase65 — Hydraulic/Pneumatic/ATC 15-Case Blind First-Action Reveal and Score

Date: 2026-12-24  
Repository: `jz1981-coder/1`  
Branch: `redesign/knife-diagnostic-strategy-v2`  
Frozen actions: `blind_tests/PHASE65_HYDRAULIC_PNEUMATIC_ATC_15_CASES_FROZEN_ACTIONS_2026-12-24.md`

## 1. Integrity

The first actions were frozen before the answer rows were opened. This is one answer-hidden first-pass run, not independent-session stability or multi-round execution.

C1360 is not a valid root-cause score for the original random-threading fault: the answer row documents a fault introduced during the repair test (power-off axis signal-cable swapping caused absolute reference loss), but does not establish the original thread-cutting root. It is retained as a diagnostic-intervention safety lesson and marked unscorable for the original symptom.

## 2. Reveal and first-action review

| Case | Recorded mechanism/result | Frozen first-action assessment |
|---|---|---|
| C1357 | Z-axis brake-coil 90V DC supply was intermittent; the rectifier bridge and its supply path failed intermittently. | **Partial.** Reading the drive detail/trigger stage was reasonable, but the first action did not explicitly measure brake-coil supply and rectifier output when the servo alarm occurred. |
| C1358 | Y-axis motor-to-screw coupling key/keyway fit was loose; clearance accumulated over repeated movement. | **Strong.** Commanded displacement, physical movement and encoder feedback comparison separates feedback from mechanical transmission loss. |
| C1360 | The answer records a fault introduced during X/Y amplifier swapping: power-off signal-cable removal lost absolute reference and produced 300/301 homing alarms. The original random-threading root is not provided. | **Unscorable for original root.** The frozen action correctly avoids blind axis swapping and asks for spindle encoder synchronization evidence; the source only scores the intervention-induced secondary fault. |
| C1363 | Missing check valves ahead of directional valves allowed cross-flow; turret movement caused a transient chuck-pressure drop. | **Strong.** Same-window pressure and pressure-switch comparison exposes the transient shared hydraulic path. |
| C1364 | Chuck cylinder-to-chuck tie-rod adjustment nut was loose; hydraulic pressure was normal but force was not transmitted effectively. | **Strong.** Actual clamping-force measurement with hydraulic pressure distinguishes pressure generation from mechanical force transmission. |
| C1365 | Compressed air contained water; air blow carried rust/water into the spindle taper and toolholder interface. | **Partial.** Surface inspection was relevant, but the first action did not explicitly test air-source moisture/dryer and point-of-use air quality. |
| C1366 | Hydraulic cylinder steel sealing ring leaked internally; oil crossed between chambers and residual upper-chamber oil caused return. | **Strong.** Comparing command, pressure, cylinder stroke and final drawbar/collet state identifies internal leakage when the cylinder retracts despite a sustained command. |
| C1367 | Pilot/directional valve contamination caused internal oil cross-leak and an extra transverse feed after reversal. | **Strong.** Comparing PLC feed command with actual physical feed separates repeated control command from valve cross-leak. |
| C1369 | Multiple concurrent causes: table clamp cylinder wear/seal damage, hydraulic valve leakage, accumulator pressure loss and ATC component damage. | **Strong first split.** Pressure-decay and first-loss-boundary testing is the right start; later rounds must preserve all concurrent causes rather than force one root. |
| C1370 | Spindle unclamp cylinder seal ring broke and cylinder wall was scored, causing internal air leakage. | **Strong.** Supply pressure, valve state, cylinder stroke and exhaust comparison correctly leads to actuator internal leakage. |
| C1371 | Pneumatic directional-valve spool was stuck by contamination; coil energized but valve did not shift. | **Strong.** Command, air supply and cylinder movement comparison isolates the valve when the actuator itself is sound. |
| C1379 | Rotary-table return solenoid valve YS06 was energized but its spool did not shift. | **Strong.** Command, pressure, physical movement and lower-position input correctly identify a command-present/no-motion valve boundary. |
| C1398 | ATC proximity switch was contaminated by chips/oil and signal became intermittent; arm-cylinder buffer wear also shifted position. | **Partial.** Capturing the first divergent ATC state is useful, but the first action should explicitly include sensor face/target gap contamination and cylinder-buffer behavior. |
| C1399 | PLC output Q2.0 was present but its intermediate relay failed, so solenoid Y2.0 was not energized and the load door did not close. | **Partial.** Command-versus-door movement is useful, but the first action did not explicitly trace PLC output → relay contact → solenoid coil voltage. |
| C1405 | Intermittent common drive power input caused all axes to report drive alarm 3; loose incoming components and a failing upstream AC contactor were found. The source does not state a fully confirmed long-term closure. | **Partial.** The first pass stayed on the Y-axis clamp path and missed the cross-axis common supply/drive input. The source itself ends with an open question about the final cause, so exact closure is not fully established. |

### First-action tally

- Strong: **9/15**
- Partial: **5/15**
- Unscorable for original root: **1/15**
- No unsafe live swapping or forced actuator operation was proposed.

## 3. Gaps exposed

1. Servo alarms can originate in the brake-release supply/rectifier, not only the drive/motor/encoder.
2. Pneumatic blow-off contamination requires checking the air source/dryer and point-of-use moisture, not only cleaning the spindle taper.
3. ATC diagnosis must include sensor contamination/target gap and actuator buffer/return behavior, not only sequence state.
4. A PLC output present with no actuator response requires tracing the intermediate relay contact and coil voltage.
5. An axis-specific alarm can be caused by common drive input power; the first action must compare cross-axis module states and shared supply when symptoms support it.
6. Repair tests such as axis/amplifier swaps can introduce new reference loss and must not be used before baseline state is preserved.

## 4. Generic protocol/applicability hardening after the freeze

Added three reusable protocols:
- **Servo brake supply/release:** compare brake command, documented coil voltage, transformer/rectifier/fuse/relay and actual physical release.
- **Door safety interlock/actuator:** trace PLC output → intermediate relay contact → solenoid coil → door movement → interlock input.
- **Tool-changer sequence/position:** preserve the first failed ATC step, inspect sensor contamination/target gap, cylinder buffer and actual tool/drawbar release.

Also added a mandatory **protocol applicability matrix** to every physical backtrace scan. It requires the model to review 17 reusable protocols exactly once as relevant/not_indicated/unknown, cite Engine facts, bind relevant/unknown protocols to concrete action requests, and ensure the selected first action maps to at least one applicable protocol. This is intended to prevent method protocols from remaining passive background text.

### CI validation

Latest code/test head: `2f47121e6be6eead0b75f9579dd56a27df3d9517`

- Push run `51390771812`: success.
- PR run `51390789556`: success.
- Experience Compiler: **531 passed**.
- Engine Runtime: **123 passed**.
- Total: **654 passed**.

These tests validate schema/contract enforcement. They do not yet prove semantic applicability judgments by the reasoning model.

## 5. Acceptance

**Not accepted.** The first-action screen still contains five partials. The next code change must make domain-protocol applicability explicit in the physical backtrace scan, then add generic brake-supply, ATC sensor/buffer and door relay-output tracing rules. The current 15-case set is now answer-exposed and cannot be reused as a blind holdout.
