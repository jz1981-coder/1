# PHASE 17 Knife blind predictions — C1444 / C1445 / C1450
Date: 2026-12-19
Branch: redesign/knife-diagnostic-strategy-v2

## Freeze declaration
Predictions below are frozen before consulting the answer/repair table. Only the symptom-table wording is used. These are development blind cases from a public-source corpus, not independent/private-field validation.

## C1444
**Input shown to Knife:** A DYNAPATH 20M-equipped used CNC milling machine intermittently has its X axis suddenly run uncontrollably in the positive direction during automatic machining, without a regular pattern; workpieces and tools have been damaged.

**Frozen prediction**
- Primary causal family: X-axis motion-control/feedback chain, with a fault in the motor-side speed/position sensing or its local connection more plausible than a general CNC command-generation fault.
- Concrete leading mechanism: intermittent loss/distortion of motor-speed feedback at the instant of motion initiation, causing the drive to overreact or lose regulation. A feedback-device internal mechanical/electrical intermittency is the leading component-level candidate; do not yet name a specific sensor part.
- Important competing branches: (a) motor/drive power-stage fault; (b) command/reference or axis-control output fault; (c) mechanical coupling/slip or load-side binding. No alarm does not eliminate a feedback or drive fault.
- First action: secure the machine and preserve the failure state; review only the available drive/CNC diagnostic indication and verify whether commanded direction/speed and actual feedback remain congruent during a controlled, guarded test by qualified personnel. Do not provoke uncontrolled motion. If safe test conditions cannot be established, stop and isolate.
- Branch discriminator: a command that remains normal while actual speed/feedback becomes implausible points toward feedback/sensing; abnormal drive output with credible feedback points toward drive/power; normal motor-side behavior but abnormal table motion points toward coupling/transmission.
- Confidence: moderate on the feedback/control family; low-to-moderate on any exact component.

## C1445
**Input shown to Knife:** On a Siemens 6SC-65020 spindle-control machine, with no rotation command the motor power meter swings and the motor drifts/rotates by itself; after normal operation, stopping takes too long. No machine alarm is reported.

**Frozen prediction**
- Primary causal model: potentially two coupled-but-distinct faults, not necessarily one component explaining every symptom. Separate (1) unintended torque/feedback or control-state causing motor drift, from (2) excess mechanical drag or braking/feedback fault causing prolonged stopping.
- Leading branches: spindle drive/control output or feedback fault; motor-side mechanical bearing/rotor problem; encoder/position/speed feedback fault; braking circuit/resistor or brake-command path. A mechanical transmission/gearbox issue remains possible depending on whether the motor is directly coupled during the symptom.
- First action: establish whether the motor is physically rotating and whether the drift occurs with the drive enabled but no speed command; record the drive's commanded reference, actual speed/feedback, and output state using existing diagnostics only. Then, under lockout and qualified procedures, separate motor from driven mechanics only if the machine design permits and the risk assessment allows. Never open energized power circuits or defeat interlocks.
- Branch discriminator: motor still drifts when mechanically decoupled -> motor/drive/feedback domain; drift disappears when drive is safely isolated/disabled -> control/drive enable or output domain; long stop with normal motor coast but abnormal load-side deceleration -> mechanical drag; abnormal coast/stop behavior with motor alone -> motor bearing or braking/drive circuit.
- Confidence: moderate that symptom set may contain more than one causal chain; exact parts unresolved.

## C1450
**Input shown to Knife:** A MAKINO machining center spindle sometimes stops for about one second while rotating, then resumes normal rotation.

**Frozen prediction**
- Primary causal family: intermittent interruption in the spindle run/enable/torque path, potentially vibration- or load-sensitive; distinguish a control-command interruption from power/feedback interruption and a mechanical stall.
- Leading branches: intermittent relay/contactor or connector contact in the run/enable chain; spindle drive protection/current-limit event; speed feedback dropout; mechanical overload or transient binding.
- First action: correlate the one-second stop with existing CNC/drive alarm history and status indications, spindle command, and actual-speed display at the event. Compare heavy-cut versus no-cut and vibration state without deliberately creating an unsafe overload. Inspect accessible, de-energized connectors/terminals only after lockout.
- Branch discriminator: command/enable drops first -> upstream control/relay chain; command remains but drive reports current/overload -> drive or mechanical load; command remains and feedback disappears while motor coasts -> feedback/wiring; only vibration/load-dependent event -> prioritize vibration-sensitive contact/connection while retaining mechanical overload as a competitor.
- Confidence: moderate on intermittent electrical/control-path fault; low on exact component.

## Cross-case strategy under test
This round tests whether Knife can keep distinct:
1. command/reference vs actual physical motion/feedback;
2. motor/drive vs load-side mechanics;
3. one initiating defect vs multiple independent faults;
4. static healthy readings vs event-window intermittent faults.

No case-specific pointer or rule is proposed by this freeze. Exact-root scoring will be strict; causal-family and first-action scores will be reported separately.
