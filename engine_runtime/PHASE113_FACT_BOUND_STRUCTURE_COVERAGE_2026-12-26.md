# Phase113 — fact-bound structural coverage and trigger evidence

Date: 2026-12-26
Repository: `jz1981-coder/1`
Branch: `redesign/knife-diagnostic-strategy-v2`
PR: #4 (Draft/Open/unmerged; base `refactor/four-module-architecture`)
Implementation/test head: `f27a0445635c936ba7b21fe82038302922b7c65a`

## 1. Problem carried forward from Phase112

Phase112 required the L0 nine-position ledger, five-chain/four-segment accounting and parallel-branch STOP reconciliation. However, its fact-reference fields were only checked for non-empty text. A ledger could therefore cite a plausible-looking fact ID or URL that did not exist in the current Engine packet. It could also treat an inferred, unknown or still-pending evidence record as if it were an observed trigger-screen result.

The Engine evidence registry is intentionally a pending-evidence reference store, not an adjudicator. A registered raw observation awaiting Engine review must not be promoted to an accepted Engine fact merely because it has a durable record.

## 2. Implementation

Updated `engine_runtime/structure_coverage_ledger.py` with a Phase113 fact-binding pass.

At the candidate compiler and publication boundaries, the validator now receives the current Engine `fact_registry` and checks every explicit `*_fact_ids` reference in the structure coverage ledger:

- The referenced fact ID must exist in the current packet's Engine fact registry.
- Duplicate or malformed fact-registry identities block.
- A referenced fact must have an accepted epistemic status: `observed` or `inferred`.
- Chain-trigger and parallel-branch trigger basis references, as well as physical exclusion references, require `observed` facts; inferred facts cannot establish that a trigger is absent or present.
- If a fact carries `case_id` or `run_id`, it must match the current ledger case/run.
- A missing reference, unknown fact, `pending_review` evidence record, or cross-case/run fact blocks candidate compilation/publication.

Every one of the five chain trigger decisions now requires explicit fact references, including positive/unknown trigger decisions. A triggered parallel-branch gate likewise requires fact references for the trigger decision. Branch-level basis references remain mandatory.

Integration:
1. `compile_engine_candidate_view()` passes its actual `fact_registry` to G1-G8 / structure-ledger validation.
2. `publish_generated_engine_state()` revalidates against `packet.engine_fact_registry` before model invocation and state publication.
3. The structural audit remains a structural validator; it does not convert pending evidence into facts or invent missing records.

## 3. New negative tests

Added four focused Phase113 tests:
- unknown fact ID absent from the current Engine registry is rejected;
- inferred evidence cannot satisfy an observed-only trigger screen;
- a fact tagged to another case/run is rejected;
- `pending_review` evidence cannot satisfy an accepted fact reference.

Existing fixture ledgers were updated to include explicit synthetic test fact rows and trigger references. These are test fixtures only, not real case evidence.

## 4. Regression and CI

Final implementation/test head: `f27a0445635c936ba7b21fe82038302922b7c65a`

- Experience Compiler / Knife: **631 passed**
- Engine Runtime: **218 passed**
- Combined deterministic suites: **849 passed**
- Knife and Engine deterministic regression workflow: run `51972541357`, both jobs succeeded.
- EC structural validator workflow: run `51972547544`, success.

## 5. Limits — not overclaimed

Phase113 closes the false-reference and epistemic-status loophole. It does not yet prove:

- that the Engine's producer correctly classified a chain or parallel-branch trigger from the raw physical case facts;
- that an observed fact is accurate, calibrated, synchronized to the relevant operating window, or physically relevant;
- that a referenced structure source is authoritative or actually depicts the installed machine;
- that free-text survival/death predicates are physically correct;
- that a complete-looking coverage ledger implies root-cause accuracy.

The validator now proves that declared fact IDs resolve to accepted facts in the current case packet, with observed-only constraints for trigger/exclusion decisions. Semantic trigger adjudication and physical correctness still require source-backed Engine reasoning and real-case replay.

No live target-model call, Yuanbao test, Knife field action, root-cause hit-rate claim, upload ZIP refresh or production acceptance is claimed.
