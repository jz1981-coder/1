# Phase110 — Mandatory G1-G8 candidate-generation gate and exclusive G1 seats

Date: 2026-12-26
Branch: redesign/knife-diagnostic-strategy-v2

## 1. Mandatory audit integration

The Phase109 standalone audit validator is now mandatory in both production boundaries:

1. `compile_engine_candidate_view()` requires a case-bound G1-G8 audit receipt and blocks candidate-view compilation unless the receipt is structurally complete.
2. `publish_generated_engine_state()` revalidates the stored receipt against the actual compiled candidate rows before model invocation and persistence.
3. Publication also cross-checks the G6 capacity value and decision identity against the exact capacity declaration stored on the candidate view.

The compiled candidate view retains the audit receipt and its structural status, so the publication gate can independently recheck it.

## 2. G1 corrected to require three distinct seats

A further source-level review of L0 §12.1 found that merely requiring three non-empty G1 lists allowed one candidate claim to be copied into all three layers. That is not three-layer coverage.

The validator and candidate compiler now require:
- each main-area candidate row to declare exactly one `l0_g1_layer`;
- the allowed values are `unit_self_driven`, `external_sustained_source`, and `display_measurement_distortion`;
- each of the three G1 layers must have at least one actual candidate row;
- each audit reference must point to a candidate whose own layer declaration matches that G1 layer;
- a candidate claim cannot occupy multiple G1 layers;
- every candidate row must be assigned to exactly one G1 layer; unassigned rows block.

The layer identity is preserved through confidence sorting into the compiled view row, and the publication gate revalidates it.

## 3. Strengthened cross-checks

- G3 filled slots must point to the exact structure source credential on the referenced candidate row; otherwise only an explicit zero-hit receipt is accepted.
- G4 must enumerate every actual candidate claim exactly once, not merely set a boolean.
- G6 audit capacity and decision ID must exactly match the compiler and publication declaration.
- G7 requires replayable self-check and release event references plus a self-check sequence strictly earlier than candidate release.
- G8 requires exactly one credential per candidate, no extras or duplicates, exact credential-kind mapping, and exact source-reference matching. A gamma field-fact credential remains unable to create a new candidate row.

## 4. Regression tests and CI

Final code/test commit: `97edbf2cd238d01dc236a54667383fbcb365eee9`

GitHub Actions passed:
- Experience Compiler / Knife: **631/631**
- Engine Runtime: **197/197**
- Total: **828/828**

Successful runs:
- `51969585667` — unit-tests.
- `51969579303` — unit-tests.
- `51969579310` — Engine Runtime and Experience Compiler / Knife.

Coverage includes:
- missing G1 layer blocks;
- one candidate cannot occupy multiple G1 layers;
- candidate rows cannot remain unassigned;
- G3 source-reference tampering blocks;
- G4 incomplete row accounting blocks;
- G6 overflow blocks without truncation;
- G7 event ordering blocks;
- G8 missing, duplicate, wrong-type or altered-source credentials block;
- mandatory audit removal blocks publication before model invocation;
- complete Engine publication still reaches the real Knife assembler;
- six distinct candidates are preserved when capacity and S6 permit, while the undefined S6 combination remains blocked.

## 5. Remaining limits

This phase makes the structural gates mandatory; it does not prove that the candidate text is physically true or that the three layer assignments are semantically correct. A model or upstream producer could still misclassify a physical hypothesis while supplying structurally consistent fields.

The Engine still does not automatically enumerate the complete nine-position taxonomy, position subclasses, five-chain/four-segment structure, parallel branches, G3 permanent structural slots, or every eligible candidate from the actual structure library. Candidate discovery and semantic validation remain the next major engineering task. The seven Phase95 blind snapshots remain blocked as incomplete production Engine packets.

No live target-model invocation, Yuanbao test, seven-case replay, field-action efficiency or root-cause hit-rate claim is made.

## Repository safety

PR #4 remains Draft/Open and unmerged, base `refactor/four-module-architecture`. `main` remains unchanged at `e72a903e8d5ddf4d4991938558b95ef297fc6ae2`. No upload ZIP was produced.
