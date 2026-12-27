# BLIND-01 — Reveal and failure analysis (post-freeze)

## Blind-test integrity
- Frozen symptom prompt: `BLIND-01_C1406_frozen_prompt.md`
- Frozen pre-reveal Engine state: `BLIND-01_engine_state_R1_simulated.json`
- Frozen pre-reveal Knife output: `BLIND-01_knife_output_R1_frozen.md`
- The answer/repair section was accessed only after the above artifacts were frozen.
- This was a GPT-6 model self-test with a simulated Engine packet, not an independent run of the deployed production Engine.

## Answer revealed from the matching C1406 case record

The record describes three concurrent faults:

1. The spindle tool-clamping spring stack had broken, reducing tool retention/clamping force.
2. The spindle tool-clamp-complete travel/limit switch was damaged, corrupting the machine's confirmation of the clamped state.
3. The manipulator in-position magnetic sensor input X4.7 had a loose terminal. Vibration during manipulator movement caused an intermittent signal interruption/false state. The PLC treated the manipulator as in position and issued the spindle tool-release sequence before the manipulator had physically reached the tool, so the arm failed to capture the tool and the tool dropped.

The repair history is important: replacing the broken spring did not end the recurrence; replacing the clamp-confirmation switch did not end it either; the loose X4.7 connection was found later. The record is therefore a compound, sequentially exposed fault case, not a single-cause case.

## What the frozen Engine/Knife output missed

### Engine misses
- It included a broad spring-force-loss possibility, but did not explicitly identify the spindle clamp-complete feedback switch as a separate mechanism.
- It included generic release-actuation and ATC-position possibilities, but did not model a false-positive PLC in-position input caused by an intermittent wiring terminal.
- It did not model the three mechanisms as a jointly-required causal explanation.
- It treated mechanism predictions as a set of competing single-mechanism explanations rather than constructing a complete sequence-level explanation.

### Knife misses
- It generated only a retrospective event-phase reconstruction action.
- It did not propose synchronized comparison of physical manipulator position, PLC in-position input, spindle clamp-complete input, and spindle release command.
- It did not connect the mechanical retention failure with the control/feedback sequence that releases the tool prematurely.
- Its action did not isolate the key false-feedback condition: PLC says “in position” while the manipulator is physically not in position.

## Generalized engineering lesson (not a C1406-specific pointer)

For automatic sequences in which a machine releases, transfers, unclamps, advances or otherwise acts without an alarm:

1. Treat physical state, sensor output, PLC input, logic/permissive state, output command and actual actuator movement as distinct state layers.
2. When the observed physical action contradicts the PLC-reported state, prioritize a time-synchronized comparison of physical state versus feedback input and output command.
3. Intermittent faults that appear during movement/vibration require time-correlated monitoring at the relevant signal path; a static continuity check alone may miss them.
4. Mechanical state and confirmation feedback are independent failure surfaces. A normal signal does not prove the physical mechanism is healthy; a physical defect does not prove the feedback chain is accurate.
5. Multiple faults may coexist and form a sequence. Do not force all evidence into one mutually exclusive root-cause candidate.
6. A repair is not closure. After each repair, verify the original symptom and the full causal sequence under an approved safe validation plan. Recurrence means the explanation was incomplete or another fault remains.

## Architecture changes made after reveal

The subsequent trial-branch changes are general architecture improvements, not case-ID rules:
- Engine candidate views now support D1-qualified `jointly_required` AND explanations with explicit member necessity and connected causal links.
- Knife selector aggregates member predictions into complete candidate-hypothesis predictions; it does not create or kill candidates.
- Observable synthesis now supports synchronized multi-channel categorical patterns and compiles them into one atomic capture proposal.
- Candidate-view snapshot identity is preserved through Knife execution-result return.
- Missing physical/control architecture, signal sources, site safety and authorization remain explicit unknowns; the compiler does not invent PLC addresses, sensor IDs or test points.

## Final result

**BLIND-01 pre-reveal root-cause result: FAIL — root cause not found.**

The post-reveal code changes have passed structural and integration tests, but this case is now a revealed development case and cannot be counted again as an independent blind test. A new, unexposed case is required to test whether the generalized compound-sequence capability actually improves root-cause accuracy.
