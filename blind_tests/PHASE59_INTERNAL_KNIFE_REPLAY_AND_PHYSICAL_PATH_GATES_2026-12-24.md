# Phase59 — Internal Knife Case Replay and Physical Path Gate Hardening

Date: 2026-12-24  
Repository: `jz1981-coder/1`  
Branch: `redesign/knife-diagnostic-strategy-v2`  
PR: #4 (Draft/Open; do not merge)  
Scope: Internal Knife/Engine validation only. No Yuanbao API or consumer Yuanbao app was used.

## 1. Purpose and acceptance boundary

The user explicitly deferred Yuanbao testing and required internal validation first. This phase therefore examined whether Knife turns the seven-stage method and the three practitioner lineages into concrete, safe, discriminating field actions.

This is a preliminary case-library replay, **not formal acceptance**:
- 15 distinct case IDs were reviewed once each.
- Five cases had their answer details withheld while the first action and branches were formed; ten were answer-aware retrospective replays because their answer rows had already been exposed during retrieval.
- The V1.0 Knife construction manual requires a 15-question regression, blind first, with raw outputs recorded; after a failure, the rules must be changed and the **entire** suite rerun rather than rerunning only the failed question. This phase does not meet that requirement: only five first actions were answer-hidden, while ten were answer-aware retrospective reviews.
- Independent repeated-run stability is a separate validation concern. This phase did not create independently authenticated model sessions or session-export evidence.
- The replay was performed by the current assistant reasoning process, not by a separately deployed model provider.
- Therefore no stable hit rate, independent reproducibility rate, or production readiness claim is made.

## 2. Case selection and replay results

### 2.1 Answer-hidden first-pass cases

| Case | First action frozen before answer reveal | Source result | Review |
|---|---|---|---|
| C1382 | Monitor the foot-pedal PMC input during press/release; pre-register input-present/input-absent branches. | PMC X4.4 changed to 1; PLC output Q2.0 drove a failed intermediate relay. | **Strong first split.** Correctly avoids rechecking the pedal after the input is present. Next step traces Q2.0/relay/solenoid. |
| C1390 | Compare the actual liquid level with the level-switch/PLC input state. | Physical level was above the alarm threshold; the liquid-level switch was damaged. | **Strong first split.** Tests the mismatch between physical state and reported state rather than assuming the displayed alarm is true. |
| C1400 | Ask whether the emergency stop recurs at the same Z coordinate. | The 495# X-negative travel-cable conductor was broken at the drag-chain minimum bend; X and Z cables shared the drag chain. | **Partial.** Position repeatability is useful, but it does not itself map which other axis' cable moves with Z. |
| C1413 | Initially compare hydraulic pressure with the pressure-switch input near the Z descent event. | Actual cause was an R-axis feedback cable H-pin open circuit; the R-axis motor/feedback cables moved with Z. Static continuity checks missed the intermittent fault. | **Failed first action.** Overweighted the hydraulic/C1 alarm text and missed coupled motion. This was the key failure that drove the new coupled-motion gate. |
| C1418 | Inspect the C-axis feedback cable shield termination and power/feedback cable routing. | Three installation faults coexisted: PE bonded at the wrong point, scale-cable shield not grounded, and power/feedback cables routed together. | **Partial.** The proposed inspection covered shield/routing but did not explicitly force review of the protective-earth bond. This drove the full feedback-integrity review matrix. |

First-pass qualitative tally: 2 strong, 2 partial, 1 failed. This is a five-case screening observation, **not an accuracy statistic**.

### 2.2 Answer-aware retrospective replays

| Case | Highest-value diagnostic direction | Recorded mechanism/result |
|---|---|---|
| C1380 | Monitor the worktable drop/position input SQ25 in the actual event window before adjusting mechanics. | Stopper/target loose; sensor gap too large, so SQ25 did not assert. |
| C1381 | Compare conveyor command input and controller output in the same command window before dismantling or independently powering the motor. | Conveyor motor was serviceable; a PLC conveyor I/O chip caused the control output to be absent. |
| C1383 | Verify the shared I/O 24V supply and output status before testing each affected device separately. | A damaged 24V+ conductor contacted the bed, pulling the I/O supply into protection; several unrelated-looking symptoms shared the supply failure. |
| C1392 | Monitor the pressure-permissive bit F21.1 during the exact Z-retract/fault window; do not follow the F97 spindle label blindly. | F21.1 momentarily dropped; unstable hydraulic tool-clamping pressure caused the false spindle-speed fault. |
| C1401 | Trace X1 servo-ready/enable signal from PLC input through the enable output and relay before replacing the motor or drive. | Relay K1 intermittently failed to pass the X1 enable signal. |
| C1419 | Inspect the X-axis encoder feedback connector/cable for coolant ingress before replacing the servo measurement module. | Water was present in the encoder connector and cable plug; drying and protection restored operation. |
| C1420 | Compare displayed Z motor temperature with actual motor condition, then verify shared dual-axis drive mapping and the other axis. | T-axis motor connector/back cover had coolant ingress and encoder corrosion; the shared Z/T drive caused a misleading Z-axis overtemperature indication. |
| C1421 | Check recent module/connector handling and verify CNA/CN2 connector positions against the board before further substitutions. | CNA and CN2 were interchanged on the same board, producing a false spindle overtemperature signal. |
| C1422 | Inspect the X-axis encoder plug/connector for moisture after confirming the reference-marker fault is on the feedback path; do not start with parameter changes. | Water ingress at the encoder plug disrupted the zero-reference marker. |
| C1423 | Capture the encoder speed feedback at the exact high-speed condition; do not assume the drive is at fault after the amplifier replacement fails. | Long-term impact damaged the motor encoder; actual speed stopped tracking above the high-speed threshold. |

These retrospective cases help identify action patterns and method transfer opportunities, but they cannot be counted as blind performance.

## 3. Main finding: alarm axis is not necessarily physical origin

C1413 and C1400 both show why the alarmed/displayed axis cannot be treated as the physical origin:
- Z motion can move another axis' cable or feedback path.
- A cable can pass static continuity checks and fail only at a specific bend/motion state.
- A hydraulic or C-axis alarm can be a priority/displayed alarm rather than the true physical source.
- The action must map components that physically move together and preserve the natural fault window.

C1418 exposed a second gap: feedback/encoder diagnosis must not stop at the signal cable. Grounding, shield termination, connector condition, moisture ingress and power/feedback cable separation can coexist.

## 4. Code changes

### 4.1 Mandatory coupled-motion assessment

Updated `experience_compiler/knife_reasoning_kernel.py`:
- Every physical backtrace scan must include `coupled_motion_assessment`.
- Position- or motion-phase dependencies cannot be dismissed as `not_indicated`.
- If coupled topology is unknown, the first mapped diagnostic action must resolve that topology.
- If coupled paths are relevant, the scan must name the moving entities, physical paths, affected Engine mechanisms and candidate action mapping.

Updated `experience_compiler/knife_executor_contract.py` with the corresponding model-side output contract. It explicitly prohibits assuming the alarmed axis is the physical origin and prohibits inventing cable/hose topology from another case.

### 4.2 Mandatory feedback signal-integrity assessment

Updated the physical backtrace validator and executor contract:
- Every scan must explicitly mark feedback signal integrity as relevant, not indicated or unknown.
- When relevant/unknown, it must cover all seven dimensions: connector contact, cable flex, moisture/contamination, shield termination, protective-earth bonding, power/feedback cable separation, and source/receiver signal state.
- Each dimension requires a case-grounded status, reason and Engine fact IDs.
- Relevant/unknown dimensions must bind to real requests and physical boundaries; the first mapped action must resolve at least one of them.
- The contract warns against replacing a servo drive, motor or encoder solely because the alarm label names it, and against probing connector pins in ways that spread contacts.

### 4.3 Regression tests

Added tests for:
- missing coupled-motion review;
- rejecting `not_indicated` when a motion-phase/position dependency exists;
- requiring an unknown coupled-motion path to be resolved by the first mapped action;
- requiring a feedback signal-integrity review;
- requiring all seven feedback integrity dimensions;
- binding the first action to a relevant/unknown feedback boundary.

## 5. CI validation

Latest code/test commit: `bcc42a7adeca202359e8690bf55ce2cba60daae3`

- Push run `51385787632`: success.
- PR run `51385801660`: success.
- Experience Compiler suite: **509 passed**.
- Engine Runtime suite: **123 passed**.
- Total: **632 passed**.

These are software contract/regression tests. They do not establish that the model will semantically generate the right scan or action on unseen equipment.

## 6. Acceptance decision

**Not accepted as production Knife.**

Reason:
1. The five answer-hidden first-pass replays included one clear first-action failure (C1413) and one partial miss (C1418).
2. The new code gates prevent omission of coupled-motion and feedback-integrity reviews at the structured contract level, but they cannot prove that natural-language physical reasoning is correct.
3. The full required test protocol has not been completed: the full 15-question blind regression has not been run, failed/partial cases have not yet been rerun through the complete suite, and independent repeated-run stability has not been verified.
4. No independent model-session replay, production Engine/Knife end-to-end execution, or field validation was performed.

The next internal phase must rerun C1413 and C1418 against the new contract, then execute the complete 15-question blind regression with frozen inputs, raw outputs, action plans and all required scoring dimensions. After the full-suite repair/replay loop, perform a separate independent-session stability audit before any Yuanbao testing is considered.

PR #4 remains Draft/Open and unmerged. `main` must remain unchanged.
