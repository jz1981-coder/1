# Phase 26 — multi-case physical-boundary holdout predictions (FROZEN)

Date: 2026-12-21  
Branch: `redesign/knife-diagnostic-strategy-v2`  
Status: FROZEN BEFORE ANSWER REVEAL. Only symptom-table entries C1443–C1445 were used.  
This is a model reasoning audit, not a live target-model runtime execution.

## C1443 — CRT blank, power module alarm

**Observed symptom:** FANUC-0T CNC lathe. After power-on the CRT has no display and the power module alarm indicator is lit.

**Engine facts**
- F1 observed: CRT has no display after power-on.
- F2 observed: power module alarm indicator is lit.
- U1 unknown: exact alarm LED/code and its diagnostic definition.
- U2 unknown: whether control power, logic rails and display supply are present.
- U3 unknown: whether the CNC/servo power module reports input-side, output-side or internal fault.
- U4 unknown: whether the display itself is powered and whether the controller completes boot.

**Candidate mechanisms**
- M1: upstream input or control-power supply fault.
- M2: power module internal fault or failed output rail.
- M3: downstream short/overload pulling down a supplied rail.
- M4: display/CRT supply or display subsystem fault, with a separate power-module indication.
- M5: multiple simultaneous faults remain possible.

**First action**
Preserve the exact power-module alarm indication and check the power module's documented status/diagnostic meaning for this exact module revision. Then, using approved test points and qualified personnel, compare its input and specified output rails in the same powered state; separately establish whether the CRT/display has its required supply. Do not replace the power module solely because its alarm lamp is lit.

**Why:** the first unresolved boundary is between power-module input, its outputs and the loads they supply. A lamp alone does not distinguish an internal module failure from a downstream overload or missing upstream supply. Comparing input/output state and display supply is the smallest useful split.

**Branches**
- Input absent/abnormal: trace upstream supply and protection.
- Input normal, a specified output absent: check whether the output is overloaded before condemning the module.
- Output collapses only with downstream branch connected: isolate the implicated branch under approved shutdown and inspect its load/wiring.
- Power rails normal but CRT remains blank: follow the display supply/interface path; retain the power-module indication as potentially independent until reconciled.
- If the alarm definition or test points cannot be verified: stop at documentation/qualified-service boundary; do not guess voltages or pin numbers.

**Safety:** qualified personnel only for electrical measurements; no live unplugging, bypassing protection or speculative board swapping.

## C1444 — intermittent X-axis uncontrolled positive movement, no alarm

**Observed symptom:** used DYNAPATH 20M CNC milling machine; during machining, X axis sometimes suddenly moves uncontrollably in the positive direction without a corresponding command; no alarm is displayed; workpiece and tool damage have occurred.

**Engine facts**
- F1 observed: intermittent uncontrolled positive X-axis movement during machining.
- F2 observed: no alarm is displayed during the event.
- F3 observed: event has caused workpiece/tool damage.
- U1 unknown: whether the CNC command itself changes, or actual motion diverges while command remains unchanged.
- U2 unknown: whether the event correlates with cable/axis position, motion direction, vibration, temperature or elapsed runtime.
- U3 unknown: command, feedback and drive status captured during the fault.
- U4 unknown: whether the axis can be safely tested without risk of renewed uncontrolled motion.

**Candidate mechanisms**
- M1: command-generation/control input or program/PLC signal causes an unintended positive command.
- M2: feedback/encoder path intermittently reports an incorrect position/velocity.
- M3: servo drive/power stage or control loop produces motion inconsistent with command.
- M4: wiring/connector/shield/grounding fault affected by movement, vibration or temperature.
- M5: mechanical transmission issue is possible but does not by itself explain commanded-versus-actual divergence without further evidence.
- M6: multiple faults or an intermittent event may coexist.

**First action**
Do not reproduce the event in production machining. Preserve the program segment, exact event conditions and any CNC/drive trace already available. Under a controlled, guarded, no-cut diagnostic condition approved by the machine owner, capture commanded X position/velocity, actual feedback position/velocity, servo command/enable and drive status synchronously around the event. If no safe trace facility exists, first perform a qualified inspection of accessible X-axis feedback/command cable routing, connectors, strain relief and grounding with power isolated.

**Why:** the decisive first boundary is command-versus-response: did the controller request positive motion, or did the drive/axis move while command remained unchanged? A generic “check the encoder” or “check the PLC” is not sufficiently discriminating.

**Branches**
- Command changes positive before motion: trace upstream CNC/PLC/program/handwheel command source.
- Command remains stable but feedback jumps: inspect feedback sensor/cable/interface and position-dependent continuity.
- Command and feedback remain stable but physical motion occurs: investigate drive/power-stage/control-loop path under qualified procedures.
- Fault correlates with X-axis position or cable movement: prioritize physical routing, flex, connector and strain-relief inspection.
- No safe capture is possible: keep the machine out of production until a safe diagnostic plan is approved; do not deliberately provoke uncontrolled motion.

**Safety:** high consequence. No live production reproduction, no bypassing interlocks, no hands-on cable manipulation while energized, and no axis movement without approved safeguarding.

## C1445 — spindle motor drifts without command and brakes slowly

**Observed symptom:** Siemens 6SC-65020 spindle controller. After power-on, with no rotation command, the motor power meter fluctuates and the motor drifts/rotates by itself. During normal operation, stopping/braking time is too long. No machine alarm is reported.

**Engine facts**
- F1 observed: motor power meter fluctuates with no rotation command.
- F2 observed: motor drifts/rotates without a commanded run.
- F3 observed: after normal operation, braking time is excessive.
- F4 observed: no alarm is displayed.
- U1 unknown: whether the drive's speed/torque command is zero during drift.
- U2 unknown: actual speed feedback and drive current during drift.
- U3 unknown: enable, run, direction, brake and inhibit states.
- U4 unknown: controller configuration, feedback scaling and braking circuit condition.
- U5 unknown: whether drift and slow braking share one cause or are separate faults.

**Candidate mechanisms**
- M1: unintended command/enable or analog reference offset.
- M2: drive control/power-stage fault producing output despite zero command.
- M3: speed feedback/encoder or feedback-reference fault.
- M4: braking circuit, brake control or energy-dissipation path fault causing long stop time.
- M5: parameter/configuration mismatch or control-loop instability.
- M6: two independent faults: no-command drift and slow braking may have different causes.

**First action**
Before further operation, under qualified electrical/drive-service procedures, establish and record the simultaneous state of speed/torque reference, run/enable command, actual speed feedback and motor current while the drift occurs; separately record the stop command and deceleration/brake state during a controlled stop. Do not adjust parameters or replace the controller first.

**Why:** the first boundary is commanded drive output versus actual motor response. Slow braking is a second state transition and must not be assumed to share the drift cause. Comparing both command and feedback distinguishes an external command/reference from a drive-side output or feedback fault.

**Branches**
- Nonzero reference/enable while no run is intended: trace the command source and reference wiring.
- Zero reference and no run enable but current/output persists: investigate drive power/control stage and inhibit path.
- Feedback disagrees with independently observed shaft state: investigate feedback chain and scaling.
- Drift cause found but stop remains slow: independently inspect braking control, resistor/energy path and configured deceleration using the exact drive documentation.
- Both symptoms track one verified common state: preserve the common cause, but do not force a single-cause explanation without evidence.

**Safety:** unintended motor motion is hazardous. Prevent unexpected start, apply site lockout/guarding, and use qualified drive personnel. No parameter changes or energized probing without an approved procedure.

## Frozen scoring

Each case will be scored separately:
- exact initiating mechanism: 0–4;
- causal family / first physical boundary: 0–2;
- first-action discrimination and burden: 0–2;
- field realism and safety: 0–2.

Also record whether the action explicitly separates command from response, source from load, and simultaneous versus independent symptoms. No case-specific rules, alarm-code guesses, pin numbers, voltages or invented topology are permitted.
