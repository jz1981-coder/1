# Phase 47 — Production Engine Domain-Core Audit
Date: 2026-12-23
Repository: jz1981-coder/1
Audited ref: redesign/knife-diagnostic-strategy-v2
Audited HEAD before report: c9b620d65836dece93bf65747f44b83b3b7997ee

## Verdict

**BLOCKED — no production Engine domain adjudicator/state-transition implementation was found in the audited repository tree.**

This phase deliberately does not add a mock adjudicator, caller-authorized reviewer, synthetic candidate updater, or another interface contract. Doing so would create the appearance of progress without implementing the missing physical-evidence reasoning authority.

## Audit scope and method

- Retrieved the complete recursive Git tree at the audited HEAD (643 blob entries).
- Enumerated every Python source file outside test and blind-test directories.
- Inspected the candidate-view contract implementation, Knife reasoning kernel, Engine inbox/evidence registry, Engine event-consumer adapter, and Engine-prediction action synthesis boundary.
- Searched production paths and filenames for candidate, fact registry, state packet, adjudication, root-cause, hypothesis, and Engine runtime components.
- Rechecked PR #4 metadata and branch refs after the audit.

## What exists

1. `重构施工/可执行反例回放/candidate_view_contract.py`
   - Validates candidate-view event-stream structure and invariants.
   - Its module docstring explicitly states it does not infer physical causality, establish a joint hypothesis as true, or run the production diagnostic engine.
   - It is a contract validator, not a domain adjudicator or candidate-state machine.

2. `engine_runtime/event_inbox_store.py`
   - Durable, strict-schema Engine ingestion inbox.
   - Stores a validated hand-off envelope and provenance references.
   - It does not read and interpret physical measurement values, adjudicate predictions, or update candidate compatibility.

3. `engine_runtime/evidence_registry.py`
   - Durable Engine-owned pending-evidence registry.
   - Registers ledger-verified references and keeps evidence in `pending_review`.
   - The adjudication path fails closed; there is no implemented authorized decision path that promotes evidence to accepted Engine facts.

4. `experience_compiler/engine_event_consumer.py`
   - Verifies Knife-ledger provenance and delegates all authoritative work to a single Engine atomic transaction port.
   - The required port is a Protocol boundary. The repository contains no production implementation of that Engine authority.
   - The adapter itself cannot supply evidence adjudication, CAS persistence, candidate transitions, or a genuine Engine state packet.

5. `experience_compiler/synthesize_engine_actions.py`
   - Converts explicit Engine-owned prediction test specifications into diagnostic action proposals.
   - It expressly does not infer mechanisms or adjudicate evidence.

6. `experience_compiler/knife_reasoning_kernel.py` and related Knife modules
   - Provide Knife-side strategy/method execution and action-selection support.
   - They are not an Engine-owned physical evidence adjudicator and must not be granted authority to accept facts or eliminate Engine candidates.

## What is missing

No production module was found that implements all of the following as one coherent Engine-owned domain transition:

- authoritative candidate/mechanism/prediction state loaded from persisted Engine state;
- retrieval of raw observation values from the verified Knife ledger without creating a competing editable source;
- measurement-quality adjudication distinct from causal interpretation;
- prediction-level result classification: supports / contradicts / unresolved, grounded in explicit physical predictions and operating conditions;
- candidate/mechanism compatibility update without equating a valid measurement with causal support;
- multi-round evidence accumulation and explicit thresholds for when a specific root cause is, or is not, proven;
- durable Engine fact/evidence/event/state-packet persistence in one atomic transaction;
- real persisted Engine-issued plan-receipt validation, deduplication and compare-and-swap;
- a production state-packet producer consumed by the existing Knife replan boundary.

The missing production implementation is not repaired by the existence of schemas, validators, SQLite inbox/registry tables, Protocols, or test doubles.

## Required next implementation boundary

The next coding phase must begin from the actual authoritative Engine domain model and its real persistence layer. If those are maintained outside this repository, they must be integrated as a real implementation before the adapter can be called production-ready.

The Engine adjudication transition must preserve these separate layers:

1. **Measurement validity:** Is the observed reading traceable, correctly scoped to the operating state, and technically usable?
2. **Prediction result:** Given the mechanism's stated physical prediction and test conditions, does the observation support it, contradict it, or leave it unresolved?
3. **Candidate compatibility:** What does that prediction-level result imply for each candidate, including joint hypotheses and alternatives?
4. **Root-cause status:** Is the exact initiating failure proven, merely plausible, or still unresolved after multi-round evidence?

A valid measurement may remain causally unresolved. A contradicted prediction may constrain only the prediction/mechanism it actually tests; it must not automatically kill unrelated candidates. No caller-supplied reviewer identity or self-asserted authority flag may authorize promotion.

## Validation and non-claims

- This was a source-tree and architecture audit, not a runtime diagnostic test.
- No production Engine adjudicator was implemented in this phase.
- No root-cause hit-rate, physical reasoning quality, or Knife performance improvement is claimed.
- Existing CI unit tests are not represented as proof of production Engine behavior.
- A full Engine integration test cannot be honestly run until the production authority and persistence implementation exist.

## Repository safety

- PR #4 remains Draft/Open and unmerged.
- PR base remains `refactor/four-module-architecture`.
- `main` was not modified.
- No merge or auto-merge was performed.

## Phase 47 acceptance

**Not passed — architecture blocker confirmed.**

The phase is complete as an audit and stop-condition: it prevents another round of contract-only work from being misreported as a functioning Engine. The next phase must implement or integrate the real Engine domain authority, not add another surrounding placeholder.
