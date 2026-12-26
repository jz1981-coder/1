# Phase98 — Path-boundary signal semantics and retrieval repair

Date: 2026-12-26
Branch: `redesign/knife-diagnostic-strategy-v2`

## Defect found

A seven-case audit found that all seven Engine snapshots contained a `path_boundary_unknown` signal, but its epistemic provenance was inconsistent:

- Six cases marked the signal observed while citing only symptom facts. Those facts establish the symptoms, but do not explicitly establish that the supplied case record lacks a measurement localizing the first failed boundary.
- C1383 marked the signal unknown and cited F04. That treated the unknown physical measurements as if the *record-scope signal itself* were unknown. The renderer consequently excluded D4, even though D4 is the path-tracing method intended for an unresolved boundary.

The defect mixed two different statements:
1. The actual physical value / first failed boundary is unknown (case fact F04 or equivalent).
2. The supplied symptom-only record does not contain a measurement locating that boundary (a known property of the input record).

## Repair

Each of the seven snapshots now contains F05 as an observed, record-scope fact. Its wording explicitly says that it describes the supplied case record and does not claim that no additional site measurements exist.

The `path_boundary_unknown` signal is now observed and cites F05 only. The physical measurements remain unknown under their original F04/F03 fact IDs; no unknown physical value was promoted to observed.

This restores consistent retrieval semantics: D4 is retrievable for all seven cases where the functional path is known enough to trace but the first failed boundary is not localized.

## Verification

- Phase95 renderer completed successfully and regenerated all 7 prompts and the manifest.
- Manifest confirms D4 is included in supporting source atoms for all 7 cases.
- New provenance regression tests verify the record-scope fact and D4 retrieval for all seven snapshots.
- Experience Compiler / Knife suite: 614 tests passed.
- Engine Runtime suite: 123 tests passed.
- No case-library answer rows were opened; no root-cause answer was added to the snapshots or prompts.
- PR #4 remains Draft/Open and unmerged. `main` was not modified.

## Remaining boundary

These results prove deterministic provenance, retrieval, prompt-rendering and unit-test behavior only. They do not prove that a language model completed the 7 full `strategy_reasoning` responses, that the runtime accepted them, or that the first action / final root cause was correct. Those remain separate acceptance gates.
