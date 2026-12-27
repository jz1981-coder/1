# Phase100 — Knife target-model response handoff into runtime

Date: 2026-12-26

## Objective

Close the execution gap between obtaining a target-model `strategy_reasoning` response and the existing Knife action-pool runtime. A successful provider response must not be reported as Knife execution unless the response is passed into `assemble_action_pool`.

## Changes

- Extended `experience_compiler/knife_strategy_invocation.py` with `execute_knife_strategy`.
- The handoff parses the rendered prompt's embedded `engine_snapshot` and binds its `snapshot_id` and `case_id` to the current Engine packet before making a model call.
- Rejects stale prompt snapshots and caller-preinjected `strategy_reasoning`; only the validated response from the invoked model is inserted into a copied Engine packet.
- Passes the response to `knife_runtime_entry.assemble_action_pool`; returns the actual assembly result and preserves the assembler's own blocked/rejected/assembled status.
- Adds `execute_configured_knife_strategy`, using the existing explicit Engine provider factory. No provider fallback is introduced.
- The result explicitly states that handoff/assembly is not field-action selection, authorization, physical correctness or root-cause proof.

## Regression coverage

Added tests for:
1. Matching snapshot and case binding, model response handoff to the actual assembler entry point, and non-mutation of the caller's Engine packet.
2. Rejection of stale snapshots and caller-supplied strategy content.
3. Rejection of malformed model envelopes before the assembler can be called.

## CI

PR workflow run: `51821871453` — completed / success.

- Experience Compiler / Knife: 624 passed.
- Engine Runtime: 123 passed.
- Total: **747 passed**.

## Validation boundary

The new tests use an injected fake adapter and a patched assembler at the handoff boundary. They prove call ordering, response validation, snapshot binding and handoff wiring. They do not constitute a live provider call, do not prove that the target model obeys the method-execution protocol, and do not establish first-action quality, field safety, physical mechanism correctness or root-cause hit rate.

No Yuanbao call was made. No credentials or secrets were read. No blind-case model responses were fabricated.

## Repository state

- Branch: `redesign/knife-diagnostic-strategy-v2`
- Code/test HEAD: `a1a3eb40ccf7eb2d5375af89ae6147fd29a0b05d`
- PR #4: Draft / Open / unmerged; base `refactor/four-module-architecture`.
- `main` remains at `e72a903e8d5ddf4d4991938558b95ef297fc6ae2` (development branch is ahead/diverged; no merge performed).

## Next required acceptance

The next meaningful test is a real target-model response for each answer-blind Phase95 prompt, passed through `execute_configured_knife_strategy`, with the resulting unselected action pool and method/physical audit captured. This environment still lacks the configured target-provider credentials/model selection needed to run those live calls. The consumer Yuanbao app is not being tested in this phase.
