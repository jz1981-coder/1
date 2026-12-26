# Phase43 — Durable Engine ingestion inbox and real-ledger hand-off integration
Date: 2026-12-22

## Repository audit finding
The branch contains no production Engine service, Engine fact registry implementation, Engine state database, or state-packet producer. Python production code is concentrated in `experience_compiler/`; the Engine-facing pieces there are request/adapter contracts. Therefore a full Engine adjudication transaction cannot honestly be implemented here without inventing the missing Engine domain and authority.

## Delivered
Created a separate `engine_runtime/` package containing:
- `event_inbox_store.py`: SQLite-backed durable inbox for reference-only Engine ingestion envelopes.
- Explicit disk path required; WAL + synchronous FULL.
- Atomic insert transaction; unique ledger_event_id and action_result_id; exact identical retries return idempotent replay; key reuse with changed envelope returns conflict.
- Immutable inbox rows protected by update/delete triggers.
- Canonical envelope SHA-256 integrity verification and reopen persistence.
- Strict Engine-only authority, ready-status and Knife-ledger-only raw observation source checks.
- Rejects inline raw observation payloads. Only observation IDs, ledger event ID/hash/sequence, Engine state identity, action-plan receipt ID, candidate snapshot, mechanism/prediction identity refs and quality/provenance metadata are stored.
- Inbox status remains `pending_adjudication`. No API in this component can mark facts observed or mutate Engine candidates/state.

Added cross-boundary integration tests in `experience_compiler/test_engine_inbox_integration.py`:
1. Real KnifeLedgerStore append -> existing Engine hand-off builder -> durable Engine inbox.
2. Confirms raw observations are not duplicated into the inbox.
3. Confirms reopen/retry idempotency.
4. Confirms same event with changed expected state is rejected as a conflict.

Updated `.github/workflows/ec-validator.yml` to run both the existing EC suite and the new Engine inbox suite, and to trigger on both directories.

## Authority boundary
This is a durable Engine-side *inbox*, not the production Engine consumer. It records pending requests only. The actual Engine service still must:
- validate persisted Engine action-plan receipt against authoritative state;
- load raw observation values from the Knife ledger through a verified read interface;
- adjudicate observation quality/applicability and evidence semantics;
- atomically append Engine facts/state events, update candidate views, increment state version/sequence, and issue the next packet;
- enforce event/action-result idempotency and expected-state CAS in the same transaction.

No production adjudicator, candidate updater, or packet producer is present in this repository. No diagnostic accuracy improvement is claimed.

## Verification
CI is running against the latest branch head. Final test totals and PR/main status will be recorded after completion.
