# Phase 36 — Engine Evidence Ingestion Boundary Audit
Date: 2026-12-22
Branch: `redesign/knife-diagnostic-strategy-v2`
PR: #4 (Draft; do not merge)

## Decision

**STOP: do not add another local “Engine writer” or claim that multi-round evidence ingestion is connected.**

The repository currently contains Knife/experience-compiler adapters, validators, tests, and a written Engine state/event interface. It does not contain a production Engine state owner, persistence implementation, or an executable Engine endpoint that consumes a Knife execution record and emits a newly adjudicated Engine state packet.

This is a source-tree audit, not a claim about systems outside this repository.

## Evidence found

1. The Python source inventory contains the `experience_compiler/*` Knife/experience modules and `重构施工/可执行反例回放/*` replay-contract modules. There is no Engine-owned Python service/module, state repository, event store, or observation-ingestion endpoint in the branch.
2. `experience_compiler/knife_runtime_entry.py` explicitly describes itself as an experimental adapter. Its docstring says it accepts an Engine-owned packet and does not create/change Engine candidates, settle evidence, or authorize field work.
3. `experience_compiler/knife_result_protocol.py::record_action_result` creates a `KnifeExecutionFactRecord` and explicitly returns “Submit raw facts to Engine; wait for a newer Engine-owned state packet.” It does not persist a ledger event, write Engine facts, or recompute candidates/mechanisms.
4. `knife_result_protocol.py::accept_engine_update` can verify a newer packet is linked to an `action_result_id`, advances state version/sequence, and marks the result processed. It verifies a supplied packet; it does not create that packet.
5. The authoritative written interface `重构施工/引擎状态包与事件接口_v0.1.md` says:
   - the execution ledger is the unique source for raw execution facts;
   - the Engine reads ledger facts and independently assesses evidence applicability;
   - `facts`, `mechanisms`, `candidate_views`, and append-only `state_events` are separate state domains;
   - this interface does not implement persistence or the real target runtime.
6. A schema mismatch exists in `knife_replan_transition.py`: it currently requires `engine_fact_registry`, `engine_mechanism_ids`, and `mechanism_predictions`. Those are not the authoritative top-level state domains defined in the written interface (which names `facts` and `mechanisms`). The validator's current unit tests use synthetic packets with those fields, so they prove only that the synthetic contract works. They do not prove compatibility with the Engine state packet contract.

## Consequence

The Phase 35 transition gate can validate an invented/synthetic hand-off shape, but cannot prove a real Engine evidence update occurred. The current implementation must not be described as a completed production closed loop.

The actual missing link is:

`KnifeExecutionFactRecord`
→ append-only execution-ledger event (raw reading remains ledger-owned)
→ Engine ingestion of the ledger event reference
→ Engine fact/evidence applicability assessment against the execution-time mechanism identity and prediction axis
→ Engine re-evaluation event and newly versioned mechanisms/candidate view
→ new Engine state packet
→ Knife reassembles from that exact packet.

The Engine must own the interpretation and all formal diagnostic-state changes. Knife must not infer mechanism survival/death from a raw result.

## Required Engine-side contract before implementation

The production Engine owner must expose an operation (transport can be selected by the actual runtime) that:

- accepts a unique `action_result_id` and immutable ledger event reference;
- rejects replayed result IDs and cross-case/cross-run submissions;
- verifies the result was generated against the exact Engine state version, candidate snapshot, and mechanism identity/revision snapshots used when the action was selected;
- preserves raw observations only in the ledger and stores references from Engine facts;
- independently records measurement validity, trigger-window comparability, operating-state applicability, coverage, and any reason a reading cannot support exclusion;
- appends state events for ledger read-back, evidence applicability review, state re-evaluation, and candidate/mechanism changes;
- performs the L0-defined re-evaluation; it must not inherit old candidate scores or force old mechanism status;
- emits a new Engine-owned state packet with incremented state version/sequence, a new candidate-view snapshot when the view changes, complete current `mechanisms`, and event references;
- returns the processed result ID and the exact superseded state version so the existing Knife-side acceptance check can verify the hand-off.

No local adapter may manufacture these Engine-owned fields or state changes.

## Phase 36 disposition

- Production Engine evidence ingestion: **not implemented — blocking dependency**.
- Knife result-record validation: present, but only prepares a hand-back record.
- Engine update acceptance: present as a verifier, not a writer.
- Phase 35 replan transition: **contract compatibility unproven**; its synthetic `engine_fact_registry` / `mechanism_predictions` assumptions must be reconciled with the authoritative `facts` / `mechanisms` state packet before it can be used as a production gate.
- Root-cause hit-rate improvement: **not measured**.
- Target-model execution: **not performed**.
- PR #4 remains Draft/Open and unmerged; `main` remains untouched.

## Next implementation gate

Do not continue adding Knife-only state validators. The next code-bearing phase must introduce or connect the actual Engine-owned state mutation/persistence module in the Engine runtime repository/package. If that implementation is not present in this repository, the dependency must be supplied rather than simulated here.
