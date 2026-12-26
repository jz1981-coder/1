# Phase109 — Remove residual candidate cap and introduce G1-G8 structural audit

Date: 2026-12-26
Branch: redesign/knife-diagnostic-strategy-v2

## 1. Regression found and corrected

Phase108 removed the hard-coded five-row limit from `candidate_view_compiler.py`, but a second hard-coded check remained in `engine_state_publication.py`:

`len(candidate_views.rows) > 5` → reject.

This meant six candidate rows could compile but could not pass the Engine publication boundary. Phase109 removed that residual cap.

Publication now:
- accepts any non-empty candidate view that is within its Engine-declared per-run capacity;
- requires the declared capacity and capacity decision identity to be present;
- rejects rows exceeding the declared capacity without truncation or demotion;
- blocks the `|C|>5` and `sigma>=0.90` combination when marked `original_rule_undefined_for_this_combination`, before model invocation and persistence.

## 2. L0 G1-G8 structural audit validator added

Added:
- `engine_runtime/candidate_generation_audit.py`
- `engine_runtime/test_candidate_generation_audit.py`

The validator checks case-bound structural receipts for:
- G1: all three phenomenon-to-mechanism layers point to actual main-area candidate claims;
- G2: self-decay and sustained external source remain separate, and display/measurement distortion does not displace G1;
- G3: slots (b) and (f) each have a credential-backed filled row or an explicit zero-hit reason;
- G4: legal rows are normally accounted for; no terminal `not counted` state;
- G5: every downgrade has full exclusion enumeration, mechanism-specific incompatibility, destination and re-entry condition;
- G6: capacity is declared before generation and covers the actual row count;
- G7: pre-release self-check explicitly passes every required gate;
- G8: each candidate row has a replayable alpha/beta/gamma credential reference.

Important limitation: this is currently a standalone structural validator with tests. It is **not yet wired as a mandatory gate inside candidate compilation/publication**, and its presence cannot prove the semantic truth of a free-text assertion. The next implementation step is to connect the generation ledger to actual Engine candidate production and make publication consume its validated receipt. No claim is made that G1-G8 are now fully executed by production Engine.

## 3. Regression coverage and CI

On code/test commit `94fcebaa24d808c4e6b344f92a84d82e4b777e83`, GitHub Actions passed:
- Experience Compiler / Knife: **631/631**
- Engine Runtime: **190/190**
- Total: **821/821**

The Engine Runtime tests include:
- publication accepts six candidate rows when declared capacity and S6 permit it;
- publication blocks the undefined S6 combination before calling the model or persisting state;
- G1 missing-layer, G2 collapsed-dynamics, G3 missing zero-hit reason, G4 terminal not-counted, G5 incomplete downgrade, G6 overflow, G7 missing self-check, and G8 missing credential all block.

Runs:
- `51968049209` — unit-tests succeeded.
- `51968049224` — Engine Runtime and Experience Compiler / Knife succeeded.

Earlier intermediate commits in this correction sequence failed because legacy publication fixtures did not yet provide the newly required capacity declaration. Those fixtures were updated, and the final commit passed both workflows.

## 4. Remaining work / no overclaim

1. Wire the G1-G8 audit ledger into the real candidate-generation function and publication boundary as a mandatory gate.
2. Replace receipt-only checks with source-backed generation records, including G1 three-layer candidate derivation, G2 dynamics split, G3 (b)/(f) structure slots, and G5 complete downgrade proof.
3. Reconcile the exact L0 definitions and library assets for the G3 (b)/(f) slots before assigning semantic names or inventing slot content.
4. Implement nine-position, five-chain/four-segment and parallel-branch enumeration against actual library structure assets; current compiler still validates supplied candidates rather than discovering them.
5. Implement candidate generation from facts and structure assets, not hand-authored candidate lists.
6. Candidate c0 remains a separately reviewed Engine decision; no unsupported numeric formula is inferred.
7. Seven Phase95 blind snapshots remain incomplete and blocked; no answer-key backfill.
8. No target model invocation, seven-case replay, first-action efficiency, physical backtrace or root-cause hit-rate claim.

## Repository safety

PR #4 remains Draft/Open and unmerged. Base remains `refactor/four-module-architecture`; `main` is unchanged. No Yuanbao test and no upload ZIP.
