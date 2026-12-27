# Phase 28 — Blind multi-round diagnostic strategy predictions

Date: 2026-12-21  
Status: predictions frozen before answer-table lookup  
Cases: C1417, C1420, C1423  
Source used for case selection: symptom index only. No root-cause, diagnostic, or repair-record rows were consulted before this file was committed.

## Scoring discipline

- Exact initiating mechanism is scored separately from broad fault family.
- A plausible family is not an exact root-cause hit.
- A first action is strong only if it is safe, field-realistic, captures the fault window, and separates the leading causal paths with minimal burden.
- Each round specifies what result changes the next action. No Engine candidate is eliminated until its own evidence adjudication.
- Unknown source details remain unknown; no manufacturer-only documents or unavailable drawings are assumed.

---

## C1417 — K197 five-axis vertical machining centre; A-axis position drifts 4–5 degrees, no alarm

### Initial physical model
The symptom is a mismatch between the A-axis commanded/retained position and the physical angular position. No alarm means the control may still consider its feedback/servo state acceptable; it does not prove that the table is physically stationary or that the feedback chain is correct.

### Leading mechanism families (not a forced single answer)
1. Physical axis/table movement despite command hold: brake/clamp/holding torque or mechanical retention weakness.
2. Feedback representation changes without equivalent physical movement: encoder/resolver, coupling, feedback cable, reference/grounding or signal integrity.
3. Transmission interface slips or loses angular correspondence: coupling, reducer, worm/gear, backlash or mechanical fixation.
4. Command/reference or servo loop state changes: offset/parameter/command source; lower priority unless commanded position itself changes.

### Round 1 — highest-value first observation
During the next naturally occurring drift window, synchronously record:
- commanded A position,
- CNC-reported actual A position,
- independent physical table angle (existing index/scale or safe external angular reference),
- whether the axis is commanded to hold, moving, or clamped,
- whether the drift is stepwise, gradual, or load/temperature dependent.

This is one synchronized state comparison, not a broad parameter hunt. Do not loosen or bypass a brake/clamp.

**Branching**
- Command remains fixed; CNC actual changes; independent physical angle follows CNC actual: feedback/servo representation or actual motion remains open; next compare encoder-side feedback and physical movement at the accessible boundary.
- Command remains fixed; CNC actual remains fixed; physical angle changes: holding/retention/transmission path becomes primary; next inspect brake/clamp engagement and mechanical coupling under safe isolation.
- CNC actual changes but physical angle does not: feedback chain / encoder coupling / signal integrity becomes primary; next compare feedback at the encoder/drive boundary using approved diagnostics.
- Command itself changes: trace the command/reference source before disturbing mechanical parts.

### Round 2 — conditional discrimination
Only follow the branch supported by Round 1:
- If physical movement is real: verify hold/clamp state and torque path under approved safe procedure; inspect for looseness/slip at the first mechanical interface that can explain angular displacement.
- If feedback-only: compare encoder feedback and drive/CNC actual value across the same event; inspect connector/cable movement and shielding/grounding only where the event correlation supports it.
- If command changes: capture the command source and mode transition around the drift.

### Round 3 — closure
After a specific repair, repeat the same hold/load/temperature condition and compare command, feedback, and independent angle. Do not close on “alarm absent” alone.

### Predicted diagnostic emphasis
The decisive split is **physical table motion vs feedback-only drift vs command change**. A broad “check encoder” first action is weaker because it does not establish which representation is drifting.

---

## C1420 — TH42160 gantry machining centre, Siemens 840D; Z-axis motor overtemperature alarm and drive red alarm

### Initial physical model
A motor-temperature alarm may be a real thermal rise, a sensor/feedback fault, or a consequence of excessive current/load. The first task is to distinguish thermal production from thermal removal and sensor representation.

### Leading mechanism families
1. Excess mechanical load / binding / imbalance / brake drag causing elevated motor current and heating.
2. Motor cooling failure or restricted heat dissipation.
3. Motor temperature sensor, wiring, or drive input falsely reporting overtemperature.
4. Drive/motor electrical fault causing abnormal current or loss.

### Round 1 — highest-value first observation
At the next safe occurrence, capture together:
- drive alarm detail and motor temperature value/trend,
- Z-axis motor current or torque load before/during the alarm,
- whether the alarm occurs at standstill, during upward/downward travel, or under cutting/load,
- cooling fan/airflow status and obvious obstruction,
- whether the alarm appears immediately after cold start or only after sustained operation.

Do not keep resetting and running a hot motor. Stop if the drive indicates unsafe thermal/electrical condition.

**Branching**
- Temperature rises with high current/torque, especially in one direction or region: mechanical load/brake/guide/screw path is primary; next compare current in equivalent up/down motion and inspect the correlated mechanical load path under isolation.
- Temperature rises while current remains normal and airflow is weak/absent: cooling path is primary; next verify fan supply, fan operation, and airflow/blocked passages.
- Temperature signal jumps implausibly or alarms cold with no corresponding thermal/current change: sensor/wiring/drive input path is primary; next compare sensor resistance/value at the motor and drive end using the approved sensor specification.
- Current is abnormal in both directions with normal mechanics/cooling: motor/drive electrical path remains primary; next compare phase currents and drive diagnostics under qualified procedure.

### Round 2 — conditional discrimination
- Load-correlated: compare the same Z travel at matched speed with and without process load, and compare directions/positions. If current rises only in a region/direction, localize binding, counterbalance, brake release, or transmission resistance there.
- Cooling-correlated: verify fan supply and actual airflow rather than relying on a fan status bit alone.
- Sensor-correlated: compare sensor reading at the motor connector and drive input; a difference localizes cable/connector, matching values with implausible temperature points toward sensor/drive input.

### Round 3 — closure
After repair, repeat the same duty cycle long enough to reproduce the prior thermal condition; verify temperature trend, current/torque, cooling, and alarm state. A short successful reset is not closure.

### Predicted diagnostic emphasis
The decisive split is **high heat generation vs poor heat removal vs false temperature indication**. “Replace motor” or “increase cooling” without this split is not an efficient first move.

---

## C1423 — TK42200 gantry boring/milling machine, Siemens 840D; spindle command above 1000 rpm but actual speed plateaus around 700 rpm

### Initial physical model
The spindle-speed shortfall can arise before or after the motor-to-spindle transmission. The key is to compare actual motor speed, spindle speed, drive output frequency/current, and load under the same command.

### Leading mechanism families
1. Motor reaches commanded speed but transmission between motor and spindle slips or has incorrect ratio/state.
2. Motor itself cannot accelerate to command due to drive limit, supply/voltage/current limitation, motor fault, or incorrect motor configuration.
3. Spindle mechanical load/binding is excessive.
4. Speed feedback/measurement is wrong.

### Round 1 — highest-value first observation
With a safe, no-cut speed test within approved limits, compare:
- commanded spindle rpm,
- independent spindle rpm (tachometer or approved measurement),
- motor-side speed feedback if available,
- drive output frequency and current/torque/load,
- selected gear/range and any speed-limit status.

Do not assume the CNC display is independent confirmation of actual speed.

**Branching**
- Motor-side speed tracks command but spindle-side rpm plateaus: transmission/gear/belt/coupling slip or range engagement is primary; next inspect the motor-to-spindle transfer path and verify selected ratio.
- Motor-side and spindle-side speeds both plateau, drive frequency also plateaus: drive command/limit/configuration or supply path is primary; next inspect active speed limit, drive status, and input/output electrical values.
- Motor-side and spindle-side speeds both plateau while drive frequency continues to rise and current/load is high: motor torque capability or excessive mechanical load is primary; next compare unloaded vs loaded acceleration and inspect mechanical drag.
- Independent rpm disagrees with CNC actual rpm while drive behavior is otherwise normal: speed feedback/scaling path is primary; next compare sensor pulses/feedback and parameter scaling.

### Round 2 — conditional discrimination
Use a controlled unloaded speed sweep and compare two measurement points (motor side and spindle side) where safely accessible. The change in ratio across the sweep is more informative than another alarm reset or a general parameter review.

### Round 3 — closure
After repair, repeat the same speed sweep at the same gear/range and load state. Confirm command-to-motor and motor-to-spindle ratios across the full tested range.

### Predicted diagnostic emphasis
The decisive split is **motor speed shortfall vs transmission speed loss vs false speed feedback**, with no-cut comparison used first to avoid confusing process load with a mechanical/drive ceiling.

---

## Cross-case test criteria
1. The first action must distinguish causal paths, not merely name a broad component family.
2. The first observation must preserve the triggering state (drift/hold, thermal duty cycle, or high-speed plateau).
3. Later actions must be conditional on the observed branch and must not repeat the same information.
4. Safety, accessibility, and field feasibility are part of action quality.
5. Exact cause remains unscored until the answer table is opened after this prediction commit.
