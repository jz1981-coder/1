# Phase58 — Transactional Audit and Multi-Process Persistence Hardening

Date: 2026-12-24  
Repository: `jz1981-coder/1`  
Branch: `redesign/knife-diagnostic-strategy-v2`  
PR: #4 (Draft/Open; do not merge)  
Phase57 starting head: `3918f9a46da780bad6d4a86194992415b6a39cbf`

## 1. Objective

Remove the single-process append assumption from model-provider invocation auditing and verify that the Knife ledger remains a single valid hash chain under concurrent writers. This phase hardens persistence only; it does not claim improved physical reasoning or root-cause accuracy.

## 2. Changes

### 2.1 Transactional model invocation audit

Added `engine_runtime/invocation_audit_store.py` with `SQLiteInvocationAudit`:

- Uses a persistent SQLite database in WAL mode.
- Every append obtains the SQLite writer lock with `BEGIN IMMEDIATE`; sequence assignment, previous-hash read, hash calculation and insert occur in one transaction.
- Concurrent processes therefore cannot independently read the same previous hash and fork the audit chain.
- Append-only UPDATE/DELETE triggers protect rows against ordinary application-level mutation.
- `verify_integrity()` validates the complete chain from one read snapshot.
- Audit stores metadata and SHA-256 digests only; it does not store API keys, prompts or raw model replies.
- Default path changes to `data/model_invocations.sqlite3`; `ENGINE_MODEL_AUDIT_PATH` still overrides it. Existing non-SQLite files (including legacy JSONL) are rejected before database initialization so they are not overwritten; no automatic JSONL migration is attempted.

Both `YuanbaoSearchAgentAdapter` and `TencentTokenHubAdapter` now use this transactional audit store. The old JSONL helper remains in the TokenHub module for compatibility with any external import, but the two configured provider adapters no longer use it.

### 2.2 Knife ledger concurrency and snapshot correctness

Updated `experience_compiler/knife_ledger_store.py`:

- The ledger append already used `BEGIN IMMEDIATE`; it now returns the inserted sequence from the same transaction rather than performing a second lookup after commit.
- `verify_chain()` now pins a read transaction while scanning the chain. A concurrent append cannot make the verifier combine different database snapshots.
- `verify_event()` now retrieves the target event and validates the complete chain through `get_verified_event()`, avoiding the former split-read race between event retrieval and chain verification.

### 2.3 Regression tests

Added `engine_runtime/test_invocation_audit_store.py`:

- Six independent processes append 72 audit records to one database.
- Asserts no process failure, no missing sequence, and a valid unbroken hash chain.
- Verifies immutable-row triggers and rejection of invalid/non-canonical records.

Extended `experience_compiler/test_knife_ledger_store.py`:

- Five independent processes append 40 ledger records to one database.
- Asserts all processes complete and the final ledger hash chain validates.

Updated Yuanbao and TokenHub adapter tests to read transactional audit records and verify credential/prompt non-disclosure and tamper detection.

## 3. Concurrency model and deployment boundary

SQLite WAL supports concurrent readers and serialized writers, but it permits only one writer at a time. WAL requires all participating processes to be on the same host and is not suitable for a shared network filesystem. The implementation therefore targets multiple worker processes on one host with a local persistent disk. A multi-host deployment requires a server database or dedicated audit service; it must not place this WAL database on NFS or an equivalent network filesystem.

SQLite triggers and a SHA-256 chain detect ordinary record tampering but are not a digital signature, hardware-backed attestation, or protection against an administrator who can rewrite the database and recompute the chain.

## 4. Validation status

### CI failure and correction

The first concurrent-writer run exposed a process-startup failure in the fork-based test harness: worker processes failed while opening/using the shared WAL database (initially `disk I/O error`, then `file is not a database`). The test was corrected to use the `spawn` multiprocessing context so workers do not inherit SQLite connection/file state from the parent. SQLite initialization was also changed to inspect the current journal mode and only request a WAL transition when the database is not already in WAL mode.

### Final CI result

Latest code/test head: `e759f4f4835156327ca9be4d7e50fda2be8234fb`

- Push run `51382861211`: **success**.
- PR run `51382872956`: **success**.
- Experience Compiler suite: **504 tests passed**.
- Engine Runtime suite: **123 tests passed**.
- Total: **627 tests passed**.
- Both concurrent-process stress tests passed: 40 Knife ledger events and 72 model invocation audit records were appended without a broken chain or missing sequence.

No real Yuanbao Agent or TokenHub API request was made; provider credentials are not available in this development context. No target-model physical-hypothesis generation run, case-library blind replay, multi-round Knife diagnostic evaluation, root-cause hit-rate measurement, or site trial was performed in Phase58.

## 5. Acceptance decision

**Single-host multi-process persistence: CI-verified.**  
**Production multi-host audit: not accepted.**  
**Engine/Knife diagnostic accuracy: not evaluated by this phase.**

PR #4 remains Draft/Open and unmerged. `main` remains unchanged at `e72a903e8d5ddf4d4991938558b95ef297fc6ae2`.
