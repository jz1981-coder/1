# BLIND-01 C1406 categorical prediction contract audit

Date: 2026-12-18

## Scope

This is a post-freeze structural audit of the existing BLIND-01 artifacts. It does not modify the frozen prompt, simulated Engine state, or frozen Knife output. The answer/repair section was not accessed for this audit.

## Artifact provenance boundary

The frozen Knife output itself records that this was a model self-test: the Engine state packet was simulated by GPT-6 from the symptom-only prompt, not emitted by a deployed Engine. It also records that the root cause was not found. Therefore this artifact is not evidence of production Engine behavior or a successful root-cause blind test.

## Structural defect found

The R1 simulated state places the following labels under one observable:

- during tool change or immediately after;
- during spindle acceleration/deceleration;
- during steady spindle rotation/cutting;
- during high-speed/high-load cutting;
- coincident with uncommanded release actuation.

The first four are not a proven exclusive partition either: high-speed/high-load cutting can be a subset of steady spindle rotation/cutting. The last is an actuation-coincidence condition and can coexist with a phase category. These are overlapping dimensions, not demonstrated mutually exclusive alternatives. The packet does not declare an outcome_dimension, a complete mutually exclusive outcome_space, an outcome_partition_basis explaining why the categories are disjoint and exhaustive, or an explicit signature_effects map for every mechanism and every outcome.

The frozen Knife matrix treated an outcome omitted from a mechanism's expected_signatures list as inconsistent. That converts an unlisted/untested condition into a contradiction and can falsely eliminate mechanisms. In particular, the packet's event-phase observable does not by itself establish whether an uncommanded release actuation occurred.

R0 has an additional defect: its observable does not declare collection_mode. The compiler must not infer retrospective collection, passive observation, or instrumented measurement from untyped source-description strings.

## Corrected compiler contract

The current experimental compiler now:

1. Requires a categorical outcome_dimension, a shared outcome_space containing at least two mutually exclusive, exhaustive values, and an outcome_partition_basis explaining the boundaries.
2. Requires every mechanism prediction to explicitly map every outcome-space value to consistent, inconsistent, or unresolved.
3. Requires expected_signatures to equal the outcomes explicitly marked consistent.
4. Rejects differing outcome dimensions/spaces across mechanisms.
5. Treats unlisted or unobservable values outside the declared space as a model miss, not evidence against a mechanism.
6. For synchronized multi-channel patterns, omitted patterns remain unresolved; an explicit per-pattern interpretation=inconsistent is required before a pattern can contradict a mechanism.
7. Requires an explicit collection mode; missing collection mode fails closed.

If event labels can co-occur, they must not be encoded as one categorical partition. The Engine must either model a genuinely exclusive single dimension or provide synchronized multi-channel patterns whose channels represent the independent dimensions. If a channel/source is unavailable or the machine topology is unknown, the corresponding mechanism prediction remains unresolved rather than being forced into a false branch.

## Current disposition

- The frozen R1 output remains unchanged as a historical artifact.
- The current compiler rejects R1 as incomplete because it lacks the exclusive categorical outcome contract.
- The current compiler rejects R0 because it lacks an explicit collection mode.
- This is a structural compatibility finding, not a revealed root cause and not a completed blind diagnosis.
- No Engine candidate or mechanism status has been changed.
- No production behavior has been validated.

The compiler only checks the declared partition contract; it cannot independently prove physical exclusivity or exhaustiveness. The frozen R1 claim of a 7-of-8 worst-case mechanism group is not accepted as a reliable discrimination result under the corrected semantics. The underlying event-phase observation may still be useful for information gathering, but this packet does not justify categorical mechanism deaths.
