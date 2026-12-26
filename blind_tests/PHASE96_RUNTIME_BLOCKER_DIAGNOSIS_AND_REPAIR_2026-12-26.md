# Phase96 — Runtime blocker diagnosis and evidence-preserving repair

Date: 2026-12-26
Repository: jz1981-coder/1
Branch: redesign/knife-diagnostic-strategy-v2

## Finding

The branch head before this repair was `3eae97f55e998d5124208fae7ab7b5d62eee00aa`.
Its latest Push workflow run `51813523655` failed in the Phase95 prompt-render job, before any prompt could be generated.

The failing case was C1383. The exact error was:

```
C1383: atom retrieval failed:
['signal_registry[4] observed signal is not backed only by observed facts']
```

The C1383 Engine snapshot marks F04 as `unknown`, but the `path_boundary_unknown` signal that cites F01 and F04 was marked `observed`. This violates the retrieval contract: an observed signal may only cite observed facts.

A programmatic audit of all seven Phase95 snapshots found exactly one such mismatch, in C1383.

## Repair

Changed only the epistemic status of the C1383 `path_boundary_unknown` signal from `observed` to `unknown`. The cited fact IDs and all symptom facts, candidate mechanisms, predictions, and answers were left unchanged.

This is an epistemic-label correction, not a diagnostic-rule change and not an answer-informed optimization.

## Verification boundary

The repair is not accepted until the Phase95 prompt-render workflow succeeds on the corrected branch head and all seven prompts plus their manifest are generated. Successful prompt rendering would establish input/retrieval/prompt integration only.

It would not establish a complete Knife runtime pass. The next required step remains to obtain genuine full `strategy_reasoning` responses for the seven frozen prompts, combine each with its matching host Engine packet, and run `assemble_action_pool`, `evaluate_strategy`, method-execution audit, full physical-backtrace/protocol checks, and first-action selection before opening any answer rows.

No model output has been fabricated. No root-cause hit-rate gain is claimed. No Yuanbao call, merge, or main-branch change is authorized or performed.
