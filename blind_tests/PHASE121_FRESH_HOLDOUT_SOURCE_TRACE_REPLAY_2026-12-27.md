# Phase121 — Fresh Holdout Source-Trace Replay

Date: 2026-12-27
Branch: `redesign/knife-diagnostic-strategy-v2`
First-action freeze: `bc36b5a4455cbaffecc95e22cbd1c481b6ef5531`
Source: user Library file `工业设备维修案例集_全量1393例.md`

## Blind freeze and source trace

Three new cases were selected using symptom rows only. Their first actions were committed before the answer-table rows were opened. The frozen file is `blind_tests/PHASE121_FRESH_HOLDOUT_FIRST_ACTIONS_FROZEN_2026-12-27.json`.

After that commit, the original case-library investigation-process rows were opened. Unlike the Phase94 frozen prompt JSON, the Library answer table includes source narrative sequences with actions and observed results. Three useful cases yielded multi-step traces:

| Case | Source investigation sequence | Frozen first action |
|---|---|---|
| C1415 | Three substitution checks did not change the fault; independent 5V/0V + oscilloscope test then showed unstable encoder waveforms and slight disc vibration. | **Strong** — synchronized dynamic capture targets the actual feedback boundary earlier. |
| C1420 | 150°C displayed vs near-ambient physical temperature; motor/cable swap; drive swap; dual-axis shared-module review; T-axis inspection found coolant ingress and encoder corrosion. | **Partial** — initial action was too broad; direct displayed-vs-actual temperature cross-check and shared-axis topology should lead. |
| C1430 | Circular grating replacement and mechanical adjustment did not solve random zero-return error; grounding/shield inspection found disconnected feedback-cable shield and incorrectly installed drive shield. | **Partial** — initial action covered physical/feedback reference but omitted shield/ground integrity as a primary discriminator. |

## Round-by-round method review

- C1415: after cable substitution failed, stop repeating swaps and inspect dynamic encoder signals; after board substitution failed, isolate connector/sensor; after connector replacement failed, independently power and scope the encoder. The source's decisive observation supports the direct feedback test.
- C1420: a displayed 150°C reading inconsistent with actual motor temperature should first trigger sensor/feedback verification and shared dual-axis topology review. When motor/cable and drive swaps leave the alarm with the original machine, inspect the other axis sharing the module before replacing Z-axis parts.
- C1430: after grating replacement and mechanical adjustment fail, random intermittent positioning should move the investigation to signal integrity, grounding and shielding; after correcting shielding, repeat the same reference-return test.

## Honest scoring boundary

- Fresh first actions frozen before reveal: **3 cases**.
- Source-backed investigation traces reviewed: **3 cases**.
- Frozen first-action qualitative assessment: **1 strong / 2 partial / 0 weak**.
- Numeric per-round efficiency score: **not calculated**. The case library does not provide complete contemporaneous action pools, time/cost, safety authorization or feasibility metadata for every alternative. Qualitative judgments are explicitly not presented as mathematical proof of the globally highest-efficiency action.
- These are GPT-6 structured source-trace replays, not target Yuanbao execution, not a fully automated Engine→Knife runtime replay, and not independent multi-session holdout runs.

## Key finding

The major Knife weakness is now more specific than “method not used”: it can name a broad diagnostic boundary but still fail to choose the most discriminating *first observable*. C1420 shows why: a quick independent check of whether the reported temperature is physically real, combined with recognition of a shared dual-axis drive, is more valuable than a broad motor-load survey. C1430 shows the need to treat intermittent positioning as a signal-integrity/shielding problem after mechanical and encoder replacement evidence fails.

No Yuanbao test, merge, main-branch update or upload-package refresh was performed.

## Automated validation and repository state

- Experience Compiler / Knife suite: **651 passed**.
- Engine Runtime suite: **261 passed**.
- Combined: **912 passed**.
- Knife + Engine workflow `52127714414`: success.
- EC structural validator workflow `52127714511`: success.
- The 15 Phase121-specific source-replay/gate tests are included in the 651 Experience Compiler tests.
- Branch head: `4d03c7e8e5c1e8c9b13462ba42bff00b4ce56a27`.
- `main` remains `e72a903e8d5ddf4d4991938558b95ef297fc6ae2`.
- PR #4 remains Draft/Open/Unmerged, base `refactor/four-module-architecture`.
