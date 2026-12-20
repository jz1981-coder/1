# Phase 22 — Four-case method execution scoring after reveal

Date: 2026-12-20  
Frozen prediction file: `PHASE22_FOUR_CASE_METHOD_EXECUTION_2026-12-20_FROZEN.md`  
Answer reveal occurred only after the frozen file was committed. The original frozen file is unchanged.

## Scoring summary

- Broad causal-family coverage: **4/4** — each provisional Engine set included the correct broad failure family.
- Exact component / initiating mechanism: **0/4** — no case named the specific confirmed defect.
- First action: **1 strong / 2 partial / 1 weak**.
- Multi-round execution: **not tested**; only first actions and pre-registered branches were frozen.
- Method contribution versus no-experience baseline: **not established**; this was one method-enabled session, not a matched independent experiment.

Broad family coverage is not root-cause accuracy.

## C967 — FA306A drawing frame

**Source answer:** a five-colour indicator lamp had an internal short and caused the 24 V supply to trip. The supply itself tested normal; disconnecting PLC/HMI loads did not restore it; disassembly found the shorted indicator. Replacement restored PLC/HMI power and machine operation.

**Prediction score**
- Broad family: hit — M1 included a downstream 24 V branch/load short or overload.
- Exact mechanism: miss — the five-colour indicator was not identified.
- First action: **partial**. K08 correctly treated protection as an outcome, but the selected question about which device tripped first was too weak because the symptom already named the 24 V supply trip. The action did not directly prioritize branch-load isolation or account for small ancillary loads such as indicator lamps.
- Method finding: B1/B2 were retrieved conceptually, but the method was applied too generically. “Identify the protection device” must not replace using the known trip boundary to select the next discriminating check.

## C1031 — NBC500 wire feeder

**Source answer:** the slow-wire-feed setpoint path's LM324 isolation follower failed. Upstream reference, potentiometer division and 4053 signal/control checks were normal; the LM324 output was abnormal. Replacing the LM324 restored slow feed.

**Prediction score**
- Broad family: hit — M1/M2 included trigger-command / signal-path failure.
- Exact mechanism: miss — the analog slow-feed setpoint chain and LM324 stage were not localized.
- First action: **partial**. Comparing the working jog path with the gun-trigger path is a useful contrast, but the request stayed at a generic controller input/output boundary. It did not explicitly invoke board-level functional reconstruction and analog setpoint tracing.
- Method finding: D4 was used, but the Q-lineage field-reconstruction method was not considered. This is a concrete example of the experience library not being fully converted into the best case-specific diagnostic strategy.

## C1180 — horizontal machining centre worktable exchange

**Source answer:** the T-shaped hook and T-shaped worktable slot were misaligned by 0.4 mm to the left. The hook contacted the table and could not enter the slot. Machining the left-offset side of the T-slot by 1.5 mm restored engagement and exchange operation.

**Prediction score**
- Broad family: hit — M2 included mechanical misalignment / wedging.
- Exact mechanism: miss — the T-hook/T-slot geometry and 0.4 mm offset were not identified.
- First action: **weak**. The chosen controller sequence/command/feedback capture was not the highest-value next action once the symptom already localized the failure to the physical hook extension toward the table. The strategy over-transferred the electrical signal-tracing method and underused the physical movement/load-path reasoning in the seven-stage method.
- Better general direction for future testing: observe the actual hook-to-slot engagement boundary in a prescribed safe state and compare physical travel/position with the expected engagement geometry. No drawing request or guessed OEM tolerance is needed to begin an external, non-invasive observation; any dimensional check must use a safe access condition and a valid datum.
- Method finding: this is the clearest failure in the batch. The Knife described the control sequence but did not convert the physical motion into the most informative field observation.

## C1279 — machine/robot handshake

**Source answer:** the “processing complete” signal was output before spindle and chuck operations had actually finished. The corrective logic added spindle-stopped, chuck-unclamped and door-position confirmations before robot entry.

**Prediction score**
- Broad family: hit — M1 included premature machine-side completion output; M3 included handshake mapping/edge/latency.
- Exact mechanism: miss — the required three safe-state confirmations were not named as the specific corrective interlock set.
- First action: **strong**. The synchronized review of machine-complete, spindle-zero-speed, chuck-unclamp and robot-entry signals directly targeted the temporal handshake boundary. The hard stop on automatic operation was appropriate; no hazardous replay was requested.
- Method finding: D4 path tracing plus B9 safety/permission discipline changed the action into a safe, high-value event-log review.

## Cross-case diagnosis of the method failure

The batch does **not** show that the three mentors have been fully internalized.

1. The method is strongest when the fault is explicitly a signal/protection/sequence boundary (C967, C1031, C1279).
2. The method can still default to a familiar electrical trace even when the physical movement itself is the decisive boundary (C1180).
3. The Q-lineage board-level reconstruction approach was not activated where it could have helped localize the slow-feed analog signal path (C1031).
4. The first action can be directionally correct but still miss the highest-information discriminator (C967 and C1031).
5. The seven-stage method's physical sequence / contact / movement reasoning did not sufficiently dominate the action selection in C1180.

## No code change from this batch

No case-specific rule or pointer is added. One four-case exploratory batch is insufficient evidence to promote a new universal operator or ranking weight. The findings are recorded as hypotheses for the next independent batch and atom-level ablation.

## Acceptance status

**Fail for stable specific-root-cause localization; partial for method execution.**

This batch is not a blind independent experiment and cannot establish method contribution. It does provide answer-revealed feedback against the already frozen first actions. Knife remains unaccepted and must not be moved to 元宝 testing.
