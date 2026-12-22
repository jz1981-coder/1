# Phase42 — Atomic Engine event-consumption contract
Date: 2026-12-22

## Defect found in Phase41
Phase41 exposed separate Engine port calls for receipt verification and event application. In a concurrent runtime, Engine state or receipt validity could change between those calls. The adapter could therefore authorize a state transition using a receipt checked outside the state-update transaction.

## Change
Refactored `experience_compiler/engine_event_consumer.py` to require one method:
`EngineAuthorityPort.consume_knife_execution_event_atomically(request, ledger_event)`.

That single Engine-owned transaction is contractually responsible for:
- verifying the persisted Engine receipt against case/run/expected state/snapshot;
- deduplicating both ledger_event_id and action_result_id;
- compare-and-swap on expected Engine state_version and state_sequence;
- adjudicating evidence and persisting fact references, state events and the new state packet in one commit;
- returning the original committed result for an identical replay, while rejecting key reuse with a different event.

The adapter independently verifies Knife ledger hash-chain provenance and exact event identity, observation IDs, mechanism/prediction identity references, and quality flags before delegation. It then requires a transaction receipt bound to the exact event/hash/action result/prior state, and a newer Engine-owned packet linked to both action_result_id and ledger_event_id.

Split verify/apply ports are rejected. Idempotent replay is surfaced as `idempotent_replay`, not mislabeled as a fresh state advancement.

## Tests
Twelve contract tests cover atomic-port requirement, exact commit binding, idempotent replay, forged hash, payload identity mismatch, observation/ref/quality mismatch, uncommitted transaction, wrong transaction identity, stale/unlinked packet and invalid expected-state type.

## What this phase does NOT deliver
There is still no production EngineAuthorityPort implementation or Engine database in this repository. The test double only tests the contract. The adapter cannot itself make an external Engine transaction atomic, enforce its database uniqueness constraints, or prove a port's attestation is truthful. Those guarantees must be implemented and integration-tested inside the real Engine owner/service. No Engine persistence, live ingestion, field-loop closure, or diagnostic accuracy improvement is claimed.

## Verification
CI results are pending at commit time; update this report/comment after workflows finish.
