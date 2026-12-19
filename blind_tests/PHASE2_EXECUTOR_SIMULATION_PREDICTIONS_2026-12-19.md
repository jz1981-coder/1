# Phase 2 — executor-guided model reasoning simulation (predictions sealed before answer lookup)

Date: 2026-12-19
Branch: redesign/knife-diagnostic-strategy-v2
Base architecture: refactor/four-module-architecture
Cases: C1446–C1450
Status: prediction artifact only; not an independent LLM runtime/ablation test.

## Test discipline and limitations
- Only the symptom-table text for these five cases was used to form the predictions below.
- The answer-table rows were not consulted when forming these predictions.
- The reasoning was performed in one ChatGPT model context using the newly added executor contract as a reasoning procedure. The repository's target WorkBuddy/LLM runtime was not invoked; therefore this is not proof that the runtime consumes or follows the contract.
- This is not a fully independent blind holdout: the same conversation has discussed other cases from the same case collection, and there is no baseline paired run. Treat the result as exploratory transfer evidence only.
- No unseen facts are assumed. Each action is a proposed first diagnostic action, not a claim that it was executed.

## C1446 — FANUC 6 horizontal machining center
Symptom: In automatic machining, after the M03 S**** block the spindle starts and reaches the correct speed, but the program does not advance; no CNC or drive alarm.

**Causal model**
The spindle rotation and speed command path appears to function at least partially. Program continuation may be waiting on a separate completion/permission condition: spindle-at-speed, spindle-ready, orientation/gear feedback, auxiliary function completion, or a PMC interlock. A mechanically rotating spindle does not prove that the CNC/PMC has received the required confirmation. Do not assume the spindle motor or drive is defective.

**One primary action**
At the exact stopped block, inspect the CNC/PMC status and ladder rung that gates completion of M03, recording the commanded spindle state and each actual completion/ready/interlock input at that moment. Do not force the rung or bypass an interlock.

**Discriminating outcomes**
- M03 completion wait is active and spindle-at-speed/ready input is absent: follow that specific feedback path to its sensor, wiring, interface, or drive output.
- All spindle completion inputs are true but sequence remains blocked: follow the next unmet PMC/auxiliary interlock or M-code completion condition.
- The sequence is waiting on a different auxiliary function: investigate that function, not the spindle power stage.

## C1447 — XHK716 vertical machining center
Symptom: X axis surges at one fixed machine position, without an alarm.

**Causal model**
Position-localized recurrence raises a spatially dependent fault before a generic servo failure: moving cable/connector flex, feedback interruption/noise, a local mechanical tight spot, guide/ballscrew damage, or a position-specific interference. The lack of an alarm does not exclude a short transient.

**One primary action**
Under a guarded, low-speed, no-cut test by qualified personnel, capture commanded position, actual position, following error, and servo load while crossing the same coordinate in both directions; preserve the exact coordinate and event trace. Do not repeatedly traverse at production speed.

**Discriminating outcomes**
- Command remains smooth but actual position/following error jumps: prioritize feedback cable/encoder/connector and signal integrity at that travel position.
- Servo load/current rises sharply at the same coordinate, especially in both directions: prioritize local mechanical resistance, alignment, lubrication, or interference.
- Command itself jumps while feedback follows: trace CNC/PLC command generation and position-dependent logic.
- Event is direction- or cable-motion-dependent: inspect moving cable chain and connectors before replacing the drive.

## C1448 — machining center Y-axis
Symptom: Obvious mechanical crawling during Y-axis table movement, no system alarm.

**Causal model**
Crawling can arise from stick-slip in the guide/ballscrew/load path, lubrication failure or contamination, excessive preload/misalignment, or a servo/feedback loop problem. The adjective “mechanical” is an observation, not proof of a mechanical root cause.

**One primary action**
At a controlled low feed over the affected travel, record Y-axis drive load/current and actual velocity against position while observing whether the table motion sticks and releases; compare the same operating condition with an unaffected axis only if its structure and load are genuinely comparable.

**Discriminating outcomes**
- Load rises during sticking then releases with a velocity jump: prioritize guide/ballscrew friction, lubrication, contamination, preload, or local interference.
- Load stays relatively stable while actual velocity oscillates: prioritize servo tuning, feedback quality, or drive command/feedback loop.
- The fault follows load or direction rather than a fixed coordinate: examine load distribution, backlash/preload, and lubrication delivery under that condition.

## C1449 — DIXI DHP50 machining center
Symptom: Display black; 24 V DC overcurrent breaker trips repeatedly. It stays on when the 24 V output is disconnected.

**Causal model**
The source supply/breaker is less likely to be the sole cause because it holds with the downstream output disconnected. The fault is in a connected 24 V load, branch, cable, or connector; possible mechanisms include a short to 0 V/ground, reversed connection, damaged insulation, or a failed load. A black display may be a consequence of the shared 24 V loss, not an independent monitor failure.

**One primary action**
With power isolated and absence of voltage verified, use the machine wiring diagram to divide the 24 V downstream circuit at its documented branch connectors; reconnect one branch at a time under the approved procedure while monitoring current-limited/appropriately protected behavior. Do not repeatedly reset the breaker or bypass it.

**Discriminating outcomes**
- One branch reproducibly causes overcurrent: localize within that branch by separating cable from load at its approved connector.
- Multiple branches cause overcurrent: verify common return/0 V wiring, polarity, and shared harness damage before assuming multiple failed devices.
- No branch causes overcurrent alone but the combined load does: assess aggregate load, shared wiring, and supply/breaker sizing against specifications.

## C1450 — MAKINO machining center
Symptom: Spindle intermittently stops for about one second, then resumes normal rotation.

**Causal model**
A short interruption with automatic recovery may reflect a momentary loss of run/enable command, a transient drive inhibit or power event, speed-feedback dropout, or a load-related protection/recovery. The symptom alone cannot distinguish these paths.

**One primary action**
Capture the spindle drive's event/fault history and time-correlated command speed, actual speed, run/enable, ready/inhibit state, and load at the instant of a naturally occurring stop. Do not deliberately provoke a damaging stop.

**Discriminating outcomes**
- Run/enable command drops first: trace CNC/PMC logic, interlocks, and upstream command wiring.
- Command remains present but drive ready/inhibit changes: follow the drive's recorded protection or DC-bus/power event.
- Command and drive state remain stable while speed feedback drops: inspect encoder/tacho signal, connector, and feedback wiring.
- Load spikes before speed collapses: examine cutting/load transients and spindle mechanical resistance.

## Cross-case method application record
- Timeline and state transition: C1446, C1450.
- Functional path and confirmation-vs-action distinction: C1446.
- Position-dependent fault and cable/feedback vs mechanical branch: C1447.
- Physical load vs servo-loop separation: C1448.
- Shared 24 V supply and branch isolation: C1449.
- Natural event capture and command/feedback/power separation: C1450.
- Mentor methods are treated as conditional reasoning operations; no source-case terminal numbers, thresholds, or device topology are copied into these target cases.

## Scoring rule (to apply only after predictions are committed)
Score exact root cause separately from mechanism-family and first-action quality. A correct broad category is not an exact root-cause hit. An action is credited only if it is safe, executable from the stated context, and its result branches distinguish competing causal explanations. Missing case evidence is scored as unresolved, not guessed.
