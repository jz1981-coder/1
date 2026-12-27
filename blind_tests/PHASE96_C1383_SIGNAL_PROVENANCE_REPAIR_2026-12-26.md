# Phase96 — C1383 signal provenance correction

Date: 2026-12-26
Branch: redesign/knife-diagnostic-strategy-v2

The first Phase96 repair changed the `path_boundary_unknown` signal status to `unknown`, but the rerun exposed a second provenance violation: an unknown signal may cite only Engine-registered unknown facts. The signal still cited F01 (observed) alongside F04 (unknown).

Corrected the signal's fact references to `[F04]` only. This accurately represents the unknown path boundary without mixing epistemic classes. No symptom text, candidate mechanism, prediction, or answer was changed.

CI run `51813950861` failed on this second validation rule. The next run must confirm all seven Phase95 prompt inputs render successfully. Until then Phase96 remains blocked before model execution; no full Knife runtime, root-cause hit-rate, or Yuanbao pass is claimed.

The audit rule for future inputs is explicit: every signal's epistemic status and cited fact IDs must agree; observed signals cite only observed facts, and unknown signals cite only unknown facts. The renderer/retrieval path must validate the whole dataset before any blind prompt is treated as runnable.
