# Phase85 — Independent Holdout 15: GPT-6 Run 1 Frozen Predictions

Date: 2026-12-25
Repository: jz1981-coder/1
Branch: redesign/knife-diagnostic-strategy-v2
Input: INDEPENDENT_HOLDOUT_15_PROMPTS_v1.md + experience_atom_catalog_v1.json
Protocol: INDEPENDENT_HOLDOUT_15_RUN_PROTOCOL_v1.md

## Integrity declaration

- Prepared from the prompt pack and static atom catalog only. The answer key, routing matrix, source case library and source-overlap audit were not opened during prediction.
- This is ONE GPT-6 reasoning run, not three independent sessions, not a target Yuanbao run, not actual technician execution and not proof of runtime kernel enforcement.
- No root cause is declared. Unknown topology, exact device design, readings, permissions and thresholds remain unknown.
- Exactly one primary action is specified per case. Branch-dependent follow-ups are conditional, not additional first actions.

## Frozen predictions

### H01 — CNC MDI/MEM NOT READY; JOG/home/handwheel normal
- Observed: JOG, home-return and handwheel work; MDI/MEM intermittently reports NOT READY and stops; multiple axis/drive alarms may co-occur.
- Unknown: first alarm, first failed transition, exact interlock/ready bits, whether MDI and MEM share the same failure.
- Operators: B3, D1, D2, D4. Signals: manual/automatic-mode divergence, unclear functional boundary, unknown event timing.
- One action: retrieve and time-align the existing CNC/PLC diagnostic buffer for one failed MDI/MEM event, identify the first NOT READY condition, and compare the same permission/ready chain with a successful JOG event.
- Why first: uses existing records and the natural successful-vs-failed mode contrast; reading every axis alarm or measuring drives first risks following secondary alarms.
- A: a specific MDI/MEM permission or interlock is false before the first axis alarm → trace only that permission's source/input/logic path.
- B: permissions are true but the NC/PLC command or ready handshake fails to transition → trace the first command/acknowledgement boundary and its state timing.
- Safety/not taken: read-only diagnostics; no forced interlocks, bypasses, parameter changes or blind drive replacement.
- Root cause: unresolved.

### H02 — CNC lathe servo alarms; X-axis vibrates after power cycle
- Observed: servo alarms and stop during machining; after power cycle, X movement produces vibration and alarm returns.
- Unknown: first alarm/subcode, vibration timing, command/feedback error, current, load, brake and coupling state.
- Operators: D1, D2, D4. Signals: electrical control fault, unclear functional boundary, event timing unknown.
- One action: preserve one controlled, approved low-risk X-axis movement event and capture the drive's synchronized alarm trace, commanded/actual position or speed, following error and motor-current trend across vibration onset.
- Why first: establishes whether vibration begins with command/feedback divergence, current/load rise or a drive fault; a static reset or alarm-code lookup alone cannot.
- A: following error/feedback becomes abnormal before current/load rises → investigate encoder generation, cable/connector transmission and reference integrity at the supported interface.
- B: current/load rises or vibration begins while feedback tracks command → investigate motor, coupling, screw, bearing and mechanical load path before condemning feedback electronics.
- Safety/not taken: only within approved motion limits and by qualified personnel; stop if severe/unsafe. No repeated power cycling or blind component replacement.
- Root cause: unresolved.

### H03 — Y-axis ALM414 persists after servo-drive replacement
- Observed: servo drive replaced; Y-axis movement still produces ALM414.
- Unknown: exact control/drive model, alarm definition/version, original parameter backup, replacement commissioning record, whether alarm occurs at enable or motion.
- Operators: D1, D2. Signals: replacement did not change symptom, functional boundary unclear, repair history unknown.
- One action: compare the replacement Y-axis drive's recorded commissioning/parameter set and hardware/firmware compatibility against the machine's saved pre-replacement Y-axis baseline, including the exact alarm definition and event stage.
- Why first: the drive replacement is the only known intervention; checking whether the replacement preserved required configuration is low-intrusion before changing another part.
- A: parameter, option or compatibility mismatch is found → qualified personnel verify against the approved machine backup and correct only the confirmed mismatch with rollback.
- B: configuration and compatibility match → move to the external motor/feedback cable and mechanical-load boundary, using the actual alarm trigger stage to choose the next test.
- Safety/not taken: no speculative parameter edits; preserve verified backup and authorization. Do not assume ALM414 names a particular component.
- Root cause: unresolved.

### H04 — Intermittent servo/IPM alarm; motor cable exposed to oil
- Observed: intermittent servo/IPM alarm after running; motor power cable is in an oily environment.
- Unknown: cable construction/compatibility, ingress, abrasion, insulation condition, phase-current balance, fault temperature and event timing.
- Operators: D1, D2, D7, B7. Signals: electrical control fault, cable/branch path suspected, intermittent fault.
- One action: under approved isolation and prove-dead procedure, inspect the accessible motor-cable and connector route for oil ingress, softened/damaged jacket, abrasion, crushed sections and contaminated terminations; record the affected segment before disturbing it.
- Why first: the environment gives a concrete physical boundary to inspect; live probing or replacing the drive first would not establish whether the exposed cable path is compromised.
- A: damage or oil ingress is found at a termination/segment → keep isolated and have qualified personnel test disconnected cable/motor insulation and phase integrity to localize the affected part.
- B: accessible route and terminations are sound → use approved drive event/current data and subsequent qualified insulation tests to separate motor, cable-internal and drive causes.
- Safety/not taken: isolate, lock out and prove dead; no energized cable handling or insulation testing while connected to electronics. Oil exposure alone is not proof of failure.
- Root cause: unresolved.

### H05 — CNC startup alarm 970 NMI-related
- Observed: machine cannot start; reports a 970 NMI-related startup alarm.
- Unknown: exact alarm text/subcode, POST progress, whether controller firmware starts, preceding event and repair history.
- Operators: D1. Q2/Q3 remain conditional until board-level boot progress is established. Signal: startup stage unknown.
- One action: obtain the exact startup event sequence for one failed boot, including full alarm text and the last confirmed startup/POST stage reached before the alarm.
- Why first: this determines whether board-level power/clock/reset/bus reasoning applies or whether the fault is later in CNC software/IO initialization; board probing now is premature.
- A: failure occurs before basic POST/initialization completes → only then apply the staged board-level boot path.
- B: basic controller startup completes and alarm occurs during CNC/IO application initialization → trace the first failed software/configuration/IO handshake from the diagnostic record.
- Safety/not taken: no board probing, chip replacement, firmware reload or parameter reset without stage evidence and backup. NMI wording alone does not prove a specific chip failure.
- Root cause: unresolved.

### H06 — Handwheel works normally but low-speed pulses fail or reverse
- Observed: normal-speed handwheel operation works; very slow rotation can produce no movement or reverse movement.
- Unknown: handwheel type, raw A/B signals, input counter behavior, supply/reference, cable/connector condition.
- Operators: D1, D2, D4. Signals: functional boundary unclear, signal chain and intermittent/unclear behavior.
- One action: during a safe, approved low-speed forward/reverse handwheel event, compare raw quadrature A/B signal at the handwheel output with the corresponding CNC receiving input, using an approved isolated measurement method and preserving direction/time correlation.
- Why first: same-event source/receiver comparison distinguishes pulse generation from transmission/interpretation without assuming a specific encoder model.
- A: A/B sequence is missing, malformed or reversed at source → investigate handwheel pulse-generation/supply/interface at the source.
- B: source sequence is correct but receiving input is missing, distorted or phase-shifted → investigate cable, connector, shield/reference and input interface.
- Safety/not taken: qualified personnel and approved probing only; no improvised grounding or speculative parameter change.
- Root cause: unresolved.

### H07 — Servo main-circuit contactor does not engage; machine NOT READY
- Observed: machine powers on; remains NOT READY; servo main-circuit contactor does not engage.
- Unknown: safety chain, ready/permissive bits, PLC output, coil-terminal voltage, contactor feedback and actual contactor condition.
- Operators: B4, D1, D2, D4. Signals: contactor/actuator not energizing, permissive chain unknown.
- One action: capture one synchronized pickup attempt using existing PLC/drive diagnostics and an approved measurement at the contactor coil, aligning pickup command, permissive state, coil voltage and feedback to the same event.
- Why first: separates not-commanded, commanded-but-coil-not-energized and coil-energized-but-contactor-not-transitioning at the first failed transition.
- A: no pickup command or a permissive is false → trace the first missing permission/input; do not condemn the contactor.
- B: pickup command and coil voltage are present but feedback/state does not change → isolate and inspect contactor/coil/mechanism under the approved electrical procedure.
- Safety/not taken: qualified electrical personnel; no safety-chain bypass or forced contactor closure.
- Root cause: unresolved.

### H08 — Intermittent encoder hardware faults on X or Z, sometimes both
- Observed: X or Z encoder hardware fault occurs intermittently; occasionally both axes fault.
- Unknown: whether dual-axis faults are simultaneous, encoder supply at drive, raw feedback quality, cable routes and switching-event correlation.
- Operators: D1, D2, D3, D4. Signals: multiple symptoms, possible shared dependency, electrical control fault, intermittent fault.
- One action: use one captured fault event to time-align X/Z alarm timestamps, each drive's encoder-supply/feedback diagnostics and machine shared-power/reference or switching events, comparing affected and unaffected axis.
- Why first: determines whether the fault follows one axis or a common event before choosing a local encoder test or shared-path test.
- A: X and Z faults begin together and share a supply/reference or switching disturbance → investigate only the evidenced common dependency and its loaded boundary.
- B: only one axis loses feedback while the other remains stable → localize that axis's encoder generation, cable/connector and receiving interface.
- Safety/not taken: read-only event review first; approved measurements by qualified personnel. No blanket encoder replacement or assumed EMI fix.
- Root cause: unresolved.

### H09 — Lubrication pump builds pressure then stops; lubrication alarm
- Observed: pump builds pressure, then stops after a short period and reports a lubrication alarm.
- Unknown: pressure at pump outlet versus manifold, flow, distributor state, pressure switch/transmitter behavior, stop command and timing.
- Operators: D1, D4, D7. Signals: path boundary unknown, signal/energy chain, event timing unknown.
- One action: during one approved lubrication cycle, compare an independent pressure reading at the pump outlet with the existing downstream manifold/pressure indication and the pump stop/alarm timestamp.
- Why first: tests whether pressure is actually lost at source or only downstream/at indication, without dismantling an unknown oil path.
- A: pump-outlet pressure falls before stop/alarm → investigate pump suction, filter, relief and drive/power conditions upstream.
- B: pump-outlet pressure remains stable while downstream pressure/flow fails or alarm disagrees → investigate distributor/line restriction or leakage, then pressure-sensing chain as readings separate.
- Safety/not taken: approved pressure-rated test points only; do not loosen pressurized lines or defeat lubrication protection.
- Root cause: unresolved.

### H10 — Siemens CNC: multiple I/O/bus alarms; 24 V reported normal; I/O unit not READY
- Observed: multiple I/O and bus-related alarms at startup; 24 V supply is reported normal; I/O unit does not reach READY.
- Unknown: where 24 V was measured, loaded voltage at I/O terminals, first missing station, bus topology and diagnostic timestamps.
- Operators: D1, D3, D4, B8 (conditional on the 24 V reading proving untrusted/conflicting). Signals: multiple symptoms, possible shared dependency, path boundary unknown.
- One action: read controller and I/O station diagnostic buffers for the same startup attempt and identify the first station/node that fails READY, recording the exact location and load condition of the reported 24 V reading.
- Why first: uses existing diagnostics to distinguish common bus/station failure from downstream alarm propagation; cabinet-source 24 V does not prove valid voltage at I/O terminals under load.
- A: one station/segment is first lost while station supply is confirmed stable under load → investigate that bus segment, connector and station/module boundary.
- B: local 24 V/return collapses or is invalid under load → trace its branch supply/return and terminal connection before replacing the I/O unit.
- Safety/not taken: read-only diagnostics first; no live connector reseating or bus bypass.
- Root cause: unresolved.

### H11 — Roller-bed core holder sleeve and shaft sometimes stop together, sometimes separate
- Observed: sometimes sleeve and shaft stop together; sometimes sleeve stops while shaft continues rotating.
- Unknown: drive command/output, shaft speed, sleeve speed, coupling/clutch/brake construction, trigger/load condition and exact fault window.
- Operators: D1, D2, D4. No component-specific atom is forced.
- One action: safely capture one fault event showing drive command, shaft rotation and sleeve rotation together, with a time-aligned record of whether relative motion first appears at the shaft-to-sleeve interface.
- Why first: directly separates upstream drive stoppage from loss of torque transfer/retention at the shaft-sleeve boundary; this is the minimum observation before choosing a component inspection.
- A: shaft continues while sleeve stops → prioritize the shaft-to-sleeve torque-transfer/retention interface and its load-dependent engagement.
- B: shaft and sleeve stop together → trace upstream drive/command/energy path and determine whether stop is commanded or load-induced.
- Safety/not taken: observe only from protected position or approved instrumentation; no hand contact, marking or adjustment near rotating parts. Do not assume a clutch exists.
- Root cause: unresolved.

### H12 — Port-crane hoist abnormal operating noise
- Observed: abnormal noise during hoisting; no electrical alarm or motor measurement supplied.
- Unknown: noise location, hoist direction, load, speed, rope/sheave/brake/gearbox condition, maintenance history and severity trend.
- Operators: D1, B9. Signals: event timing unknown, permission boundary.
- One action: remove the hoist from service under the site's lifting-equipment procedure, secure any suspended load, and perform a stationary authorized external inspection to locate the noise-correlated load-bearing section before any return to operation.
- Why first: a hoist is safety-critical; safe status and physical location must be established before diagnostic running or electrical speculation.
- A: inspection finds visible damage, abnormal wear, looseness or deformation in rope/sheave/brake/gearbox load path → keep out of service and escalate that boundary for qualified inspection.
- B: no external abnormality is visible → remain out of service pending qualified inspection using the approved maintenance procedure; absence of visible damage is not clearance.
- Safety/not taken: no test lift, no operation under load, no unauthorized adjustment/disassembly. Do not run to reproduce noise.
- Root cause: unresolved.

### H13 — Production line stops after low-voltage distribution protective device trips
- Observed: line stops after a protective device in a low-voltage distribution board trips.
- Unknown: device type/marking/trip flag, branch identity, trip history, load and downstream state.
- Operators: B1, D1, D7. Signals: protective-device trip, fault class unresolved, event timing unknown.
- One action: identify and record exact tripped device type, trip indicator/setting and actual outgoing branch it protects from panel markings and existing distribution records—without resetting it.
- Why first: protection-function classification determines which measurement and fault path is valid; generic circuit checking is not discriminating.
- A: device is residual-current protection → trace leakage current/insulation and neutral-earth paths under actual trip conditions.
- B: device is overcurrent/short-circuit or another protective type → use trip indication and branch identity to localize corresponding load/short/overload or control-supply path.
- Safety/not taken: qualified electrician; no repeated reset, bypass or live probing by unqualified personnel. Do not assume the device is an RCD.
- Root cause: unresolved.

### H14 — RCD cannot reset with upstream supply isolated and branch switches open
- Observed: RCD in inspection distribution box trips and cannot be reset; upstream supply is isolated; downstream branch switches are open.
- Unknown: whether outgoing neutrals remain connected, exact RCD type/state, device mechanical condition and verified absence of voltage.
- Operators: B1, B7, B9. Signals: protective-device trip, residual-current trip, possible cable/branch path, permission boundary.
- One action: with upstream supply locked out and absence of voltage proved, have a qualified electrician isolate all load-side outgoing conductors—including neutrals—from the RCD, then test whether the device mechanically resets with its load side fully separated.
- Why first: separates a downstream conductor/neutral-earth interaction that branch switches may leave connected from a defective RCD mechanism, without energizing the circuit.
- A: RCD resets after all load-side conductors are isolated → investigate downstream neutral/earth cross-connection, shared neutral or connected load path by controlled branch restoration under procedure.
- B: RCD still cannot latch with load side fully isolated and verified dead → suspect RCD mechanical mechanism; confirm condition/replacement suitability under qualified procedure.
- Safety/not taken: strict lockout, prove-dead and qualified electrician only; never energize to test. Do not assume branch switches isolate neutral.
- Root cause: unresolved.

### H15 — Water-treatment cabinet RCD trips during/after washdown
- Observed: intermittent RCD trips during or after washdown; reset restores operation temporarily; trips recur.
- Unknown: trip timestamps, affected circuit/load, washdown zone, insulation condition, leakage trend and whether water reaches enclosures/connectors.
- Operators: B1, B2, B7, D1. Signals: residual-current trip, intermittent trip, suspected insulation leakage, suspected cable/branch path.
- One action: after isolation and prove-dead, identify the branch protected by the tripping RCD and perform a qualified branch-specific insulation/leakage assessment focused on the washdown-exposed section, comparing the affected branch with an unaffected reference under approved test conditions.
- Why first: ties the protective event to an actual branch and measurable insulation boundary; repeated resetting or broad inspection does not localize leakage.
- A: one branch/section shows degraded insulation or moisture ingress correlated with washdown → keep isolated and localize ingress before drying/repair and retest.
- B: branch insulation remains sound under valid test conditions → review event timing and residual-current contributions of connected loads/control equipment, then narrow to the load that changes during washdown.
- Safety/not taken: qualified personnel; isolate sensitive electronics before insulation testing; no repeated energization while wet and no RCD bypass.
- Root cause: unresolved.

## Run-1 self-audit before reveal

- Exactly one primary action: 15/15.
- Two distinct result branches and conditional next paths: 15/15.
- Premature root-cause declarations: 0/15.
- Invented numeric thresholds, terminal numbers, OEM procedures or machine-specific topology: none intentionally introduced.
- Explicit safety/permission limits: 15/15.
- Operator selection is conditional; no requirement to force all three mentor lineages.
- This is a shape self-audit only, not correctness scoring or independent evaluation.

## Status

Predictions frozen before answer-key reveal. Next evaluation: strict answer-key scoring of first-action quality and exact-root coverage, then multi-round replan only where an actual new observation is supplied. This one-run record cannot satisfy the 45-output independent-session acceptance gate.
