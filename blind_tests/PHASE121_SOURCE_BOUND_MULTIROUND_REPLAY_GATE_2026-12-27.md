# Phase121 — Source-Bound Multi-Round Blind Replay Gate

Date: 2026-12-27
Branch: `redesign/knife-diagnostic-strategy-v2`
Status: **gate implemented; Phase94 multi-round replay blocked by source-data insufficiency**

## What was verified

The Phase94 frozen JSON was inspected directly. Its seven cases contain first-action requests (three per case, four for C1386), protocol reviews, mechanism candidates and first-action priority. The records contain no `rounds`, no chronological post-action observations, no source references for per-round results, and no regenerated action pools after observed outcomes.

The Phase94 reveal report supplies final root-cause summaries and first-action scores, not the intermediate evidence sequence. Therefore it cannot support a genuine multi-round blind replay or per-round action-efficiency score.

## Implementation

Added `experience_compiler/blind_multiround_replay.py`:

- fail-closed source audit requiring at least two chronological rounds;
- each round must contain facts available before action selection, the contemporaneous action pool, selected action, actual observed result and source references;
- action-efficiency ranking applies safety/feasibility hard gates, then minimizes worst-case compatible candidates, maximizes measurement reliability, minimizes time and intrusion;
- later rounds must retain prior revealed facts;
- blind projection excludes answer-key fields and rejects answer leakage;
- scoring reports the selected action's rank per round and does not silently replace a suboptimal selection.

Added `experience_compiler/test_blind_multiround_replay.py` with 15 tests, including Phase94-like first-action-only data rejection, missing outcome source, chronology, fact carry-forward, safety/feasibility gates, answer leakage and per-round efficiency ranking.

## Validation boundary

The new tests are deterministic contract tests with a clearly marked synthetic two-round fixture. They validate the gate and scoring logic only. They are **not** counted as real case replays, do not prove target-model action selection, and do not create field observations.

Phase94 case replay result: **0/7 eligible for multi-round scoring** (all seven frozen records are directly loaded by a regression test and fail the multi-round gate because no round timeline exists) because the required chronological outcome records are absent. Existing first-action findings remain: 3/7 strong, 4/7 partial; exact root mechanisms 3/7 per the reveal report.

## Source-library follow-up

The Library case set was subsequently inspected. Although the Phase94 frozen JSON itself still has no round outcomes (0/7 eligible from that JSON alone), the original case-library answer table contains narrative investigation sequences for some cases. Three fresh cases (C1415, C1420, C1430) had their symptom-only first actions frozen before opening their answer rows; the source process sequences were then reviewed separately. See `PHASE121_FRESH_HOLDOUT_FIRST_ACTIONS_FROZEN_2026-12-27.json`, `PHASE121_SOURCE_TRACE_STEPS_3_CASES_2026-12-27.json` and `PHASE121_FRESH_HOLDOUT_SOURCE_TRACE_REPLAY_2026-12-27.md`.

The new `audit_source_trace_steps` and `build_source_trace_blind_view` functions validate narrative step order and exclude the separate reveal field. They deliberately set `numeric_efficiency_scoreable=false`: source narratives do not contain complete contemporaneous action pools or action-cost/safety metadata.

## Next required source data

A real multi-round case record must preserve, for each chronological round:
1. facts visible before the action;
2. candidate action pool and each action's safety, feasibility, discrimination, reliability, time and intrusion;
3. the action actually selected;
4. the real post-action observation and source reference;
5. the next-round fact state and regenerated action pool;
6. a separately held final answer key revealed only after all round decisions are frozen.

No Yuanbao test, merge, main-branch update or upload-package refresh was performed.
