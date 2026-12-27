# Phase61 — New 15-Case Blind First-Action Freeze (Cross-Equipment)

Date: 2026-12-24  
Repository: `jz1981-coder/1`  
Branch: `redesign/knife-diagnostic-strategy-v2`  
Scope: New case IDs not used in the Phase60 set. The answer rows have not been opened at freeze time.

## Freeze rules

- Only symptom/index rows were read.
- Each case gets one primary first action and pre-registered branches.
- No source answer, repair component, exact parameter, or answer-key wording is included.
- Actions must be field-realistic, safe, and based on observable variables. No forced operation, bypass, or unsupported pressure/temperature threshold.
- This is one first-pass run per case; it is not independent-session stability evidence.

## Frozen first actions

| Case | Symptom available at freeze | Frozen first action | Pre-registered branches |
|---|---|---|---|
| C1300 | C-axis overcurrent and rotary-table vibration; A/C hydraulic brake alarm also appears during power-up. | During one approved low-speed C-axis movement, compare the brake-release command with actual brake-release confirmation/pressure state in the same window. | A: release command/confirmation absent → trace hydraulic supply, valve and brake actuator. B: brake confirmed released but current/vibration remain → trace drive current, motor, bearing and mechanical load. |
| C1301 | Cold dryer displays high dew point, 12.5°C. | Verify the outlet dew point with an independent calibrated measurement at the same operating load, rather than trusting the panel display alone. | A: independent dew point is also high → trace refrigeration capacity, heat exchange and operating load. B: independent value is normal → inspect sensor, sampling and display calibration. |
| C1302 | Exhaust is not captured; mist accumulates above the workshop. | Measure actual capture airflow at the hood under normal production conditions and compare with its known baseline/design requirement. | A: airflow is low → trace fan speed/rotation, filter pressure drop and duct restriction/leakage. B: airflow is adequate at hood but mist remains → inspect hood geometry, source enclosure and cross-drafts. |
| C1303 | Of two dryer vessels, only one remains in operation. | At the normal changeover event, compare the PLC changeover command with the actual valve/actuator transition of the inactive vessel. | A: command absent → sequence, permissive and interlock logic. B: command present but valve does not move → solenoid, actuator, instrument air and valve mechanics. C: valve moves but vessel state is not recognized → limit/position feedback. |
| C1304 | Refrigerant/oil leakage continues and cooling capacity is falling. | Use an approved leak-detection method to localize the actual refrigerant leak at the oil-stained/affected circuit boundary before adding refrigerant or replacing the compressor. | A: leak localizes to joint/seal/pipe → repair that boundary and verify tightness. B: no external leak is found → check compressor, heat exchanger and internal circuit performance using approved refrigeration procedures. |
| C1305 | Oil-mist collector suction is weak and mist escapes around machine doors/windows. | Measure filter differential pressure while the collector runs at the normal operating condition. | A: differential pressure is abnormally high → filter loading/blockage. B: differential pressure is not high → fan speed/rotation, duct leakage and capture hood path. |
| C1306 | After long continuous operation, suction weakens, exhaust is poor, oil accumulates and mist remains. | Trend filter differential pressure through a normal continuous run from startup to the point where suction weakens. | A: differential pressure rises with time → filter loading/oil saturation or drainage problem. B: pressure remains stable while airflow falls → fan/drive heating, duct leakage or control-speed drift. |
| C1307 | Baghouse dust-extraction fan has high vibration and abnormal noise. | Record vibration at the fan's two bearing housings in the same operating state and compare radial/axial components. | A: one bearing location dominates with temperature/noise → bearing, alignment or local support. B: both sides show a common rotational component → impeller imbalance, fouling, looseness or foundation/duct resonance. |
| C1308 | Electric hoist starts but motor does not rotate and load cannot be lifted. | With the load secured and using the approved unloaded test state, compare lift command, contactor/motor-terminal supply and brake-release state during one lift request. | A: command/contactor absent → pendant, limit, safety and control chain. B: supply present but brake remains applied → brake release circuit/mechanism. C: brake released and supply correct but no rotation → motor, phase or mechanical seizure. |
| C1309 | Cantilever crane slewing produces a repeated creaking noise. | Under a safe unloaded slow slew, localize vibration/noise at the slewing bearing versus gearbox/drive using a non-contact or approved vibration method. | A: bearing/track location dominates → bearing race, lubrication, rolling elements or mounting. B: gearbox/drive location dominates → gear mesh, coupling, reducer or motor. |
| C1374 | CNC lathe tailstock sleeve reports an alarm. | In the alarm window, compare sleeve advance/retract command, actual sleeve movement and the corresponding end-position input. | A: no command → sequence/permission/interlock. B: command present but no movement → hydraulic/pneumatic supply, valve, cylinder or mechanical binding. C: sleeve moves but input does not change → limit/position sensor and wiring. |
| C1375 | During tool change, spindle does not unclamp the tool. | Compare unclamp command, drawbar-release actuator pressure/movement and unclamp-confirmation input in the same tool-change window. | A: command absent → ATC sequence/permission. B: command present but actuator does not move → pressure, valve, cylinder or drawbar mechanism. C: actuator moves but confirmation absent → sensor/target/wiring. |
| C1376 | Automatic mode performs two consecutive tool changes; manual mode works normally. | Capture the PLC/PMC step and output sequence across the first and second automatic change, then compare it with one normal manual change. | A: second command is issued twice by sequence logic → step/transition/handshake logic. B: one command but mechanism repeats → limit/position feedback, timeout or state-reset issue. |
| C1377 | Tool-change arm pauses after rotating about 60°. | At the natural pause, compare the rotation command, arm position/feedback and the next-step interlock input. | A: command drops before 60° → sequence/interlock/limit condition. B: command remains but physical motion stops → drive, actuator or mechanical obstruction. C: arm reaches position but feedback is absent → position switch/sensor/target. |
| C1378 | On startup, hydrostatic-pressure alarm appears and the pressure gauge reads zero. | At the approved startup point, compare pump-run command with actual pressure at the hydrostatic supply manifold using an installed/approved gauge. | A: pump command absent → start permissive/control chain. B: pump runs but manifold pressure is absent → pump, coupling, relief, filter or supply path. C: manifold pressure exists but panel gauge reads zero → gauge/sensor/line/display path. |

## Freeze integrity

- Selected cases: C1300–C1309 and C1374–C1378.
- No answer rows for these cases were opened before this file was committed.
- Do not edit this frozen action record after answer reveal. Record any improved action in the subsequent scoring report.
