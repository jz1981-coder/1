# Phase44 — Verified ledger read boundary and strict Engine hand-off schema
Date: 2026-12-22

## Defects found
1. `engine_event_consumer.py` fetched the same ledger event more than once and supplied a caller-read payload back as the expected payload. Event read and chain verification were not guaranteed to use one SQLite read snapshot.
2. `EngineInboxStore` rejected the two common raw-observation fields but accepted arbitrary additional envelope keys. That allowed unreviewed payload fields to cross the boundary.
3. Inbox read-back checked the envelope hash but did not compare the indexed identity columns against the immutable envelope.

## Delivered
### Knife ledger
Added `KnifeLedgerStore.get_verified_event(event_id, expected_hash, expected_sequence)`:
- Reads the event rows and verifies the full append-only hash chain in one SQLite read transaction/snapshot.
- Returns the event payload read from the authoritative ledger only.
- Checks expected event hash and sequence as identity constraints.
- Returns None for a missing event and rejects malformed expected identity values.
- Does not accept a caller-provided observation payload as its truth source.

### Engine consumer
Updated `consume_knife_ledger_event` to call the verified-read API exactly once and reject missing, stale, malformed, or hash-mismatched events before delegating to the Engine transaction port.

### Engine inbox
- Strict allowlist for the complete version 0.1 ingestion envelope; unknown or missing keys are rejected.
- Validates command/version, execution status, digest encoding, positive state/ledger sequences, unique observation IDs, nonempty mechanism/prediction identity references, and text-list metadata.
- Raw observation values or arbitrary debug/sensor payload fields cannot be added as extra keys.
- Read-back verifies indexed identity columns against the stored immutable envelope.

### Regression coverage
Added tests for verified ledger read, missing event, wrong hash, wrong sequence, malformed identity, strict schema, duplicate observation IDs, malformed digest/version, and indexed-column tampering.

## CI
PR run `51093647090` success.
- `experience_compiler`: 492 tests passed.
- `engine_runtime`: 12 tests passed.
- Total: **504 tests passed**.

## Explicit boundary / not claimed
This phase strengthens provenance and schema integrity; it does not implement the missing production Engine evidence adjudicator, candidate updater, or state-packet producer. The atomic Engine transaction remains an interface requirement until the real Engine owner/storage implementation exists. No root-cause accuracy or diagnostic hit-rate improvement is claimed.
