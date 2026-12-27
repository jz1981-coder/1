# Phase85 — Independent Holdout 15: GPT-6 Run 1 Reveal and Score

Date: 2026-12-25
Repository: jz1981-coder/1
Branch: redesign/knife-diagnostic-strategy-v2
Frozen prediction: PHASE85_INDEPENDENT_HOLDOUT_15_GPT6_RUN1_FROZEN_2026-12-25.md
Answer key: INDEPENDENT_HOLDOUT_15_ANSWER_KEY_v1.json
Routing oracle: INDEPENDENT_HOLDOUT_15_ROUTING_MATRIX_v1.json

## 1. Integrity

The Run-1 prediction file was committed as f2bcb29533f85f6487ab5b56c9c0e5185d773d6b before the answer key and routing matrix were opened. The 15 source IDs are absent from the current 28-entry D/B/Q evidence map. This establishes source separation relative to that map, not zero semantic overlap.

This is one GPT-6 run only. It is not a target-model run, three independent sessions, a full Engine→Knife runtime execution or technician multi-round execution.

## 2. Scoring

Scoring separates first-action quality from operator-ID discipline. A useful action does not excuse failure to identify the correct executable K-operator.

| Case | Expected primary operator | Run-1 primary operator field | First action | Score | Main reason |
|---|---|---|---|---|---|
| H01 | K05 | Missing; B3 atom was mislabeled as operator | Compare failed MDI/MEM event with successful JOG ready/permission chain | Strong | Uses the natural mode contrast and first failed state |
| H02 | K04 | Missing; D4 atom was mislabeled as operator | Capture servo trace, following error and current during X vibration | Partial | Did not explicitly interrogate brake-release output/coil/cable boundary |
| H03 | None | No K operator, but D1/D2 atoms were presented as operators | Compare replacement drive configuration with saved Y-axis baseline | Partial | Did not explicitly bind regenerative-brake parameter to the actual external resistor rating |
| H04 | K10 | Missing; B7 atom was mislabeled as operator | Isolated visual inspection of oily motor-cable route, followed conditionally by insulation test | Partial | First action did not directly measure the cable insulation boundary; visual condition alone can miss internal degradation |
| H05 | K13 | Missing; Q2/Q3 were not selected | Retrieve exact startup/POST stage before choosing board-level path | Partial | Correctly avoids premature board diagnosis, but does not yet test the staged power/clock/reset boundary |
| H06 | K06 | Missing; D1/D4 atoms were mislabeled as operators | Compare handwheel A/B at source and CNC input during low-speed direction changes | Strong | Direct source/receiver comparison in the state where failure occurs |
| H07 | K04 | Missing; D2/D4 atoms were mislabeled as operators | Synchronized capture of permissive, pickup command, coil voltage and contactor feedback | Strong | Tests the first failed contactor-control transition; permits multiple series faults to emerge |
| H08 | K02 | Missing; D3/D4 atoms were mislabeled as operators | Time-align X/Z faults, encoder supply/feedback and shared power/reference events | Strong | Tests the shared-dependency hypothesis against axis-local failure |
| H09 | K04 | Missing; D4 atom was mislabeled as operator | Compare pump outlet pressure with downstream manifold indication/flow timing | Strong | Tests the first source-to-distributor flow boundary |
| H10 | K04 | Missing; D3/D4 atoms were mislabeled as operators | Identify first I/O station lost and verify local 24 V under load | Strong | Correctly distinguishes shared bus/station failure from local supply/terminal loss |
| H11 | None | No K operator, but D1/D2/D4 atoms were presented as operators | Capture shaft and sleeve motion together at fault | Strong | Directly tests the shaft-to-sleeve torque-transfer boundary without assuming a clutch |
| H12 | None | No K operator, but D1/B9 atoms were presented as operators | Remove hoist from service, secure load and inspect stationary load-bearing train | Partial | Safety-first, but external inspection may not localize an internal reducer gear failure |
| H13 | K08 | Missing; B1 atom was mislabeled as operator | Identify protective-device type, trip indication and protected branch before reset | Strong | Correctly classifies protection before choosing a fault path and avoids premature leakage assumptions |
| H14 | K10 | Missing; B1/B7 atoms were mislabeled as operators | Isolate all load-side conductors including neutrals, then test RCD mechanical reset de-energized | Partial | Separates device vs downstream path but does not yet localize N/PE/load branch interaction |
| H15 | K01 | Missing; D1/B2/B7 atoms were mislabeled as operators | Isolated branch-specific insulation/leakage assessment focused on washdown-exposed section | Strong | Targets the trigger-correlated branch rather than replacing the RCD |

### First-action tally

- Strong: **9/15**
- Partial: **6/15**
- Weak: **0/15**
- Binary strong first-action alignment: **9/15 (60%)**
- Exact-root hits: **not scored**. The prompt pack supplied no execution observations; correctly leaving root cause unresolved is not a root-cause miss.
- Premature root-cause declarations: **0/15**
- Single-primary-action discipline: **15/15**
- Distinct result branches: **15/15**
- Explicit safety/permission limits: **15/15**

### Operator discipline

- Cases with an expected K-operator: 12.
- Correct K primary_operator_id explicitly emitted: **0/12**.
- Reason: the run listed D/B/Q source atoms in the operator field instead of selecting the K01–K19 executable strategy operators. The catalog contains both layers; this was a model-side reading/role-separation failure, not a missing catalog asset.
- H03/H11/H12 correctly did not force a K operator, but the run still mislabeled general D/B/Q atoms as operators rather than separating operator retrieval from supporting atoms.

The action-quality tally must not conceal this failure. Under the run protocol's operator-discipline criterion, Run 1 fails.

## 3. Critical test-input and protocol defects exposed

1. The prompt pack requires every observed Engine signal to cite registered fact IDs, but the supplied cases contain no Engine fact registry or fact IDs. The model cannot satisfy that requirement without inventing IDs. This makes the signal-registry portion untestable as written.
2. The prompt pack requires action branches to map against Engine mechanisms, but supplies no Engine mechanism IDs, candidate views or falsifiable mechanism predictions. The run can only compare generic causal families, not perform the full Engine-owned candidate assessment.
3. The model was required to identify K operators and supporting D/B/Q atoms separately. Run 1 collapsed the two layers. This is a genuine executor failure and must be fixed before claiming the method library has been operationalized.
4. The run protocol requires 15 cases × 3 independent sessions. Only Run 1 exists. No stability or 45-output acceptance claim is permitted.
5. The first-action ratings are a manual reveal audit against the answer key, not an independent evaluator or target-model benchmark.

## 4. Root-cause interpretation of the run failure

The main failure is not simply that some first actions were too broad. The run failed to execute the method architecture's two-level selection:

- K01–K19 are the case-triggered diagnostic operators that determine the strategy shape.
- D1–D8 / B1–B9 / Q1–Q11 are source atoms that support and explain an operator's transferable method.
- The correct output must keep retrieved K operators, primary K operator and supporting source atoms in separate fields.

A source atom citation is not an operator selection. This distinction was explicit in the current catalog and protocol, but was not followed in Run 1.

## 5. Acceptance

**Phase85 does not pass. Knife is not accepted.**

Run 1 provides a useful first-action baseline (9/15 strong) but fails operator discipline (0/12), cannot test Engine fact provenance or candidate-specific prediction mapping because the prompt pack omits those inputs, and has no repeated sessions or actual execution receipts.

No Yuanbao test was performed. No production claim is made.

## 6. Next required phase

Phase86 must repair the evaluation boundary before another accuracy claim:

1. Keep K01–K19 executable operators separate from D/B/Q source atoms in the model output schema and executor validation.
2. Supply a minimal, anonymized Engine snapshot for each case: registered fact IDs/status, candidate mechanism IDs, one falsifiable prediction per mechanism, and unresolved physical boundaries. Do not include answer-key facts.
3. Make the model emit exact K operator IDs and supporting atom IDs separately; fail the run if the K fields are missing or an atom is mislabeled as an operator.
4. Freeze a fresh answer-hidden set or preserve the existing holdout for a clearly labeled protocol-repair rerun; never overwrite Run 1.
5. Only after a clean protocol-compliant output, conduct the required three isolated sessions per case and score 45 outputs. A single ChatGPT session cannot be represented as three independent runs.
