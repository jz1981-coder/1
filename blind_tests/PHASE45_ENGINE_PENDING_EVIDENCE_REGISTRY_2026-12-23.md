# Phase 45 — Engine-owned pending evidence registry (2026-12-23)

## Scope

Implement the narrowest real Engine-side capability supported by the current repository: durable registration of evidence references after an event has entered the Engine ingestion inbox. This phase does not claim to implement evidence adjudication or root-cause reasoning.

## Repository audit finding

The repository contains:
- `engine_runtime/event_inbox_store.py`: durable reference-only ingestion inbox;
- `experience_compiler/engine_event_consumer.py`: an adapter contract that delegates atomic consumption to an Engine authority port;
- no production Engine authority port implementation;
- no Engine domain evidence adjudicator;
- no Engine candidate/state transition implementation or authenticated reviewer authority.

Therefore an accepted/observed fact registry cannot honestly be implemented end-to-end inside this repository yet. A caller-supplied reviewer name or a test double is not an authorization mechanism.

## Implemented

Added `engine_runtime/evidence_registry.py`:
- durable append-only `engine_pending_evidence` table in the same SQLite database as the Engine inbox;
- only accepts an existing inbox event whose envelope hash and indexed identity match;
- binds each record to exact case/run, ledger event ID/hash/sequence, action result, prior Engine state version/sequence, observation IDs, mechanism refs, prediction refs and quality flags;
- stores references only; raw observation values remain exclusively in the Knife ledger;
- records are immutable and read-back verifies both content digest and indexed identity;
- retries are idempotent; reused source identities with changed evidence references conflict;
- registration status is permanently `pending_review` in this phase.

Added `engine_runtime/test_evidence_registry.py` with coverage for registration, idempotency, wrong/missing source, restart persistence, database co-location, tamper detection, immutability, and fail-closed adjudication.

## Explicit safety boundary

`apply_adjudication` fails closed with `blocked_no_engine_adjudication_authority`. It does not accept a caller-provided `reviewer_id`, does not promote anything to `accepted` or `observed`, does not eliminate candidates, and does not create a new Engine state packet.

This is intentional: source provenance and a recorded measurement are not equivalent to an Engine-adjudicated fact, and neither is equivalent to proof of a causal mechanism.

## Verification

The repository workflow `.github/workflows/ec-validator.yml` already discovers every `test_*.py` file under `engine_runtime`, so the new tests are included automatically. CI result is recorded separately after the workflow completes.

## Not delivered / next blocking dependency

Still absent:
1. production Engine authority and authenticated adjudicator;
2. explicit evidence applicability/quality rules grounded in the Engine domain model;
3. atomic accepted/rejected adjudication plus Engine fact/event/state-packet persistence;
4. production Engine integration tests against its actual database and state machine;
5. multi-round blind case evidence that Knife actions improve exact-mechanism/root-cause hit rate.

No claim of improved diagnostic accuracy is made. PR #4 remains Draft/Open and unmerged; `main` is not modified.
