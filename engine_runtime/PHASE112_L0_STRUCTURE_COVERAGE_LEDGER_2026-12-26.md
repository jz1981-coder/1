# Phase112 — L0 structural coverage ledger and candidate-release gate

Date: 2026-12-26
Repository: `jz1981-coder/1`
Branch: `redesign/knife-diagnostic-strategy-v2`
PR: #4 (Draft/Open/unmerged; base `refactor/four-module-architecture`)
Code/test commit: `f026299126fc5806cb26b0e0c0d168b673a14a5c`

## 1. Problem carried forward from Phase111

Phase111 closed the nine position-class names, the five L0 chain types and their four segment labels, and validated individual alpha structure coordinates. It did not require a case-bound ledger showing that every position was dispositioned, every triggered chain was expanded through all four segments, or the L0 parallel-branch STOP gate was run when triggered.

A structurally valid candidate could therefore coexist with an unaccounted position, an omitted chain segment or an unenumerated parallel load branch.

## 2. Implementation

Added `engine_runtime/structure_coverage_ledger.py`.

The versioned, Engine-owned, case/run-bound ledger now validates:

### Nine position classes
- Requires exactly the nine L0 position classes; missing or extra classes block.
- Each class must be `candidate`, `pending` or `not_applicable`.
- Candidate dispositions must reference real candidate claims whose alpha credential identifies that exact position class.
- Pending dispositions must link to explicit hold rows containing a reason, source reference, survival predicate, death predicate, chain effect and abandon predicate.
- Not-applicable dispositions require a physical exclusion reason and exclusion fact references.

### Five chains / four segments
- Requires an explicit trigger disposition for each of the five L0 chains.
- A triggered or unresolved chain must account for all four segments: source end, middle segment, receiving end and symptom terminal.
- Each segment must be a candidate or pending; an unknown segment cannot be skipped as not applicable.
- Candidate alpha chain coordinates must reconcile to the exact triggered chain/segment entry.
- A chain marked not indicated requires a reason and source references.

### Parallel-branch STOP gate
- Requires an explicit triggered/not-triggered decision.
- When triggered, the ledger requires the actual protected device, triggering action and branch list.
- Every branch records whether the action engages it and whether that branch alone can explain all symptoms.
- An engaged branch that explains all symptoms must map to a main-area candidate claim.
- Other branches require a specific exclusion reason.
- The `enumerated_count` and `reconciled_count` must both equal the actual branch count (the L0 n/n reconciliation).

## 3. Mandatory integration

The ledger validator is now called inside the existing G1-G8 candidate-generation audit.

Both production boundaries revalidate it:
1. `compile_engine_candidate_view()` before candidate-view compilation.
2. `publish_generated_engine_state()` before model invocation and Engine authority publication.

The validator is bound to the current Engine `case_id` and `run_id`. Existing G1-G8 checks remain in place; the structure ledger supplements them rather than replacing them.

## 4. Regression and CI

Added seven focused tests covering:
- complete nine-position accounting;
- missing position class;
- pending position without a falsifiable hold row;
- triggered chain missing one of four segments;
- candidate alpha coordinate absent from the ledger;
- qualifying parallel branch not promoted into the candidate area;
- incorrect parallel-branch n/n reconciliation.

The full regression passed on commit `f026299126fc5806cb26b0e0c0d168b673a14a5c`:

- Experience Compiler / Knife: **631 passed**
- Engine Runtime: **214 passed**
- Combined deterministic suites: **845 passed**
- EC structural validator workflow: success
- Knife and Engine deterministic regression workflow: success

Workflow runs:
- `51971964820` — Knife and Engine deterministic regression.
- `51971964826` — EC structural validator.

## 5. Limits — not overclaimed

This is a structural coverage and reconciliation gate, not proof of physical completeness or root-cause accuracy.

In particular:
- The validator checks that evidence/source references are present and linked; it does not yet prove that every referenced fact is an actual Engine-observed fact or that every library source is authoritative.
- It cannot independently infer from raw case facts whether a chain or parallel-branch trigger should have fired. The Engine producer's trigger classification still needs semantic/source-backed validation.
- Free-text survival/death/chain-effect/abandon predicates can be structurally complete while physically wrong.
- A position or segment may remain pending. This means it is explicitly retained rather than silently omitted; it does not mean it has been physically inspected.
- No live target-model invocation, seven-case Phase95 replay, Knife action selection, field action, root-cause hit-rate or production acceptance is claimed.

The seven Phase95 snapshots remain blocked as incomplete production Engine packets. No answer-key backfill, no Yuanbao call and no upload ZIP were made.

## 6. Repository safety

PR #4 remains Draft/Open and unmerged. `main` was not modified. No merge was performed.
