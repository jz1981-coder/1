# Phase 32 — Knife repeated-run stability gate

Date: 2026-12-22  
Status: **validator implemented; real independent model runs not executed**

## 1. Why this phase exists

Phase 31 was a three-case, single-pass reasoning audit. It did not include raw exports from separate model sessions, so it cannot establish whether the same frozen input produces the same Knife decision on repeated runs.

The existing \`method_contribution_evaluator.py\` requires three replicates per experimental arm and checks that run IDs are unique. However, its input contract did not require a distinct session ID, a session export digest, or an isolation attestation. Its output also did not quantify within-arm agreement for the selected action, conditional branches, mechanism ranking, or retrieved/applied method operators. Three records alone therefore did not prove three isolated first-run sessions or stable decisions.

## 2. Important architecture clarification

The legacy \`MENTOR_OPERATORS\` mapping in \`knife_reasoning_kernel.py\` is used only in the legacy compatibility branch. The public \`evaluate_strategy\` entry point rejects packets that do not declare \`method_execution_v2\`. The v2 path uses the Engine-snapshot retrieved atoms/operators and validates their method trace. This phase does **not** misclassify that legacy block as the active v2 executor.

The unresolved validation issue is different: independent-session provenance and repeated decision consistency were not represented by a dedicated audit gate.

## 3. New audit implementation

Added:

- \`experience_compiler/replay_stability_audit.py\`
- \`experience_compiler/test_replay_stability_audit.py\`

The evaluator requires, for each repeated run:

- frozen case, Engine snapshot, condition prompt, experiment configuration and tool-policy SHA-256 digests;
- model/runtime identity, token budget, stopping rule and condition;
- a unique run ID and a unique session ID;
- session-export and raw-output SHA-256 digests;
- an explicit isolation attestation that the run began in a fresh session, did not see prior run outputs, and did not see the answer key;
- the selected request and its observable result branches;
- the Engine mechanism ranking;
- the retrieved and applied operator IDs.

It rejects changed frozen inputs within a condition, duplicate run/session IDs, invalid isolation attestations, changed candidate sets, and applied operators that were not retrieved.

## 4. What gets measured

For every case and experimental condition, the audit reports:

1. **Primary action consistency** — same target unknown, physical boundary, measurement/question, source, state window and trigger window.
2. **Conditional branch consistency** — same observable outcomes, Engine mechanism effects and next diagnostic paths.
3. **Mechanism ranking stability** — top-ranked agreement and mean pairwise Kendall rank agreement.
4. **Method retrieval consistency** — whether the same operators are retrieved on repeated runs.
5. **Method application consistency** — whether the same retrieved operators are actually applied.

The strict stability flag requires all five dimensions to be identical across runs. Component agreement is also reported, so a partial drift is visible instead of being hidden inside one aggregate score.

This is a *repeatability* gate only. It does not establish that a stable action is the correct action, that the Engine mechanisms are true, or that the answer/root cause was found. Those remain separately blind-scored.

## 5. Session isolation limitation

The paired contribution evaluator and the stability evaluator both detect duplicate session IDs and require export digests and isolation attestations. Neither can cryptographically authenticate a model provider's session boundary or verify the bytes behind a supplied digest. Those fields must be produced and retained by the actual execution/export environment. Until provider-side session provenance is available, the report must describe isolation as metadata-attested, not independently authenticated.

A repeated call inside one continuing conversation is **not** an independent session. Rewording the same prompt or asking the same model to “think again” is not a valid replicate.

## 6. Current evidence and disposition

- Phase 31 remains three single-pass cases with a mean score of 7.67/10; that score is not a repeatability result.
- No Phase 31 raw session exports or three-run independent replication set were present in the current evidence. Therefore no real repeated-run stability score is reported.
- The new unit tests use synthetic records only. They verify that the audit rejects reused session IDs, non-isolated attestations, changed frozen snapshots, invalid branches and ungrounded operator applications, and detects drift in actions, branches, mechanism rankings and method choices.
- A successful CI run will validate this audit code and its schema behavior only. It will not count as a Knife model-level stability pass.

## 7. Acceptance rule for a real run

For a valid stability batch, use the exact same frozen Engine snapshot and condition configuration, with at least three fresh first-run sessions per condition. Preserve each complete session export and raw output before scoring. Do not expose one run's output to another run. Report all five stability dimensions per case/condition; do not average away any case-specific instability.

No changes are made to the root-cause hit-rate history, and no already-revealed case is relabeled as a blind holdout.
