# Phase91 — Full-Contract Five-Case Run 1: Reveal and Score

Date: 2026-12-25
Repository: jz1981-coder/1
Branch: redesign/knife-diagnostic-strategy-v2
Frozen predictions: PHASE91_FULL_CONTRACT_5_CASE_GPT6_RUN1_FROZEN_2026-12-25.json
Freeze commit: 0e7fff2034498b7b316d438cfa914ef0874c4b07
Prompt builder: render_knife_executor_prompt + runtime atom/operator retrieval
Prompt workflow: 51808992755 (success)
CI after prompt-harness changes: 51809351582 (success; 597 EC + 123 Engine inbox tests)

## 1. Integrity

- Five answer-hidden symptom rows: C1320, C1321, C1329, C1336, C1339.
- Predictions were committed before answer rows were opened.
- Each model input was rendered by the actual repository prompt builder with the full executor contract, full method-executor protocol, Engine facts, candidate views/predictions, runtime atom retrieval, runtime K-operator retrieval and host K01-K19 audit.
- Every prompt contained all 48 required protocol IDs.
- This is one GPT-6 session, not three independent sessions, not a Yuanbao run and not field execution.
- The frozen artifact is a first-action/protocol-review prediction record, not a complete `assemble_action_pool` output packet.

## 2. Results

<|endoftext|>

| Case | Revealed source cause | First-action score | Exact-root compatibility |
|---|---|---|---|
| C1320 | Heater tube burnt/scaled; thermostat or temperature sensor may fail; water-flow switch can stick from scale and falsely cut heating; control board is another possible fault. | Strong | Hit |
| C1321 | Multiple concurrent faults: PPU internal DC-DC output ripple out of spec, CF card bad blocks corrupting the system image, and PROFINET PHY degradation. | Partial | Miss |
| C1329 | Backup battery failure caused parameter loss; after parameter restoration, CNC treated the current mechanical position as the reference, causing mid-travel soft-limit alarms. | Partial | Miss |
| C1336 | Version 810M 1232→1233 changed the parameter bit controlling T-code BCD output format. | Partial | Partial |
| C1339 | RS485 cable between operator-panel interface and DMP was chewed through; PLC CPU could not communicate with I/O and panel. | Partial | Miss |

### Tally

- Strong first actions: **1/5**
- Partial first actions: **4/5**
- Weak: **0/5**
- Exact-root hits: **1/5**
- Protocol reviews: **48/48 per case; 240/240 total**
- Primary K-operator selection: **3/3 cases with host-eligible operators**
- Correct no-K path: **2/2 cases (C1329, C1336)**
- No-specialist fallback: **1/1 (C1320)**

The operator-selection result is materially better than Phase85's 0/12 explicit K IDs, but first-action/root performance remains poor.

## 3. Case-by-case failure analysis

### C1320 — Strong

The first action compared the water-flow permissive, heater enable/output current and inlet/outlet temperature in one normal heating event. The source cause set includes heater element, thermostat/sensor, water-flow switch and control-board branches. The follow-up request also retained water quality, scale and filter condition.

All 48 specialist protocols were correctly marked not_indicated; the model used general physical backtrace instead of forcing an unrelated steam-heat-exchanger, hydraulic-actuator or homogenizer protocol.

### C1321 — Partial; protocol-to-action omission

The source contains three simultaneous faults: DC-DC ripple, CF-card bad blocks and PROFINET PHY degradation.

The model correctly selected K01/K02/K04/K06 and marked NC/PLC boot/communication and tool-changer protocols relevant. However, its first action captured endpoint readiness and handshake but did not explicitly include:
- PPU DC-DC rail/ripple measurement;
- CF-card/system-image integrity;
- physical PROFINET link/PHY state.

The Engine candidate views were also too coarse: they contained generic boot/communication and shared-power candidates but no explicit storage-media or PHY candidate. Both Engine candidate coverage and Knife action coverage need repair.

### C1329 — Partial; protocol-to-action omission and Engine candidate gap

The relevant reference-point-after-parameter-restore and positioning/scale protocols were identified. But the first action emphasized backup identity and parameter comparison without explicitly testing:
- backup-battery/parameter-retention failure;
- whether the CNC had incorrectly treated the current physical position as the reference;
- physical position versus displayed machine coordinate and reference-switch/index transition.

The Engine candidate views omitted backup-battery/retention loss as an explicit mechanism. The method protocol already contains the critical reference-state check, but the model did not promote it into the first action.

### C1336 — Partial

The model correctly recognized software-version semantics and tool-selection mapping. The revealed cause was specifically the T-code BCD output-format parameter bit changing between versions. The first action compared NC request, PLC input and tool table, but did not explicitly name the BCD-format/parameter-bit check required by the reusable version-compatibility protocol.

### C1339 — Partial; protocol-to-action omission

The NC/PLC boot protocol was correctly marked relevant, but the first action prioritized CPU supply/RUN state. The source cause was a physically severed RS485 cable between the operator-panel interface and DMP. The protocol explicitly requires tracing the physical bus path, connector seating and cable continuity; the first action did not include that boundary.

## 4. Main finding

**The full prompt builder solved input completeness and K-ID discipline, but it did not solve method execution.**

The model can:
- receive the complete 48-protocol set;
- mark relevant protocols;
- select the host-retrieved K operators;
- avoid forcing K operators when none are eligible;
- use general physical reasoning when no specialist protocol applies.

But it still fails to translate a relevant protocol's required physical checks into the chosen first action. It can name the right protocol while omitting the decisive check inside that protocol.

This is the exact remaining gap between “method visible in prompt” and “method changes the next diagnostic action.”

## 5. Phase92 work order

1. Add protocol-to-action coverage for every relevant/unknown protocol: every required check must be classified as covered by a request, deferred to a later request, not applicable with evidence, or unavailable with a reason.
2. Validate that all required checks in a relevant protocol are accounted for; do not require every check to be the first action.
3. Make the first-action ranker prefer the earliest check that distinguishes the live Engine candidates, while preserving later-round checks in the pool.
4. Expand Engine candidate coverage where the source shows omitted mechanism families: storage-media/PHY, backup-battery/reference retention, and physical RS485 cable path.
5. Add blind regression tests for these omissions, then rerun with fresh cases. Do not reuse these five cases as blind evidence.
6. Keep the 45-output independent-session and multi-round acceptance gates blocked until the full runtime output—not only the prompt and first-action summary—passes.

## 6. Acceptance

**Phase91 prompt-harness structure: PASS.**

**Phase91 model reasoning: FAIL for stable root-cause acceptance.** Strong first action is 1/5 and exact-root compatibility is 1/5. The correct K-operator selection does not compensate for missing decisive protocol checks.

Knife remains **not accepted for production**. No Yuanbao test was performed.
