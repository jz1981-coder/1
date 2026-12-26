# Experience Atom Integration Contract v1.0

Status: experimental interface contract; not a claim of production Engine integration.

## 1. Three separate data layers

1. `experience_atom_catalog_v1.json`: immutable source-grounded strategy atoms plus 19 conditional diagnostic operators. Each atom/operator has a structural `trigger_profile`; each operator links back to source atom IDs and carries an action pattern, result branches and disable conditions. Static records contain no case target mapping.
2. `experience_atom_evidence_map_v1.json`: provenance index from D1–D8, B1–B9, Q1–Q11 to original mentor source cases. This is evidence metadata only; it does not generate actions.
3. **Stage 1 retrieval** returns matched source atoms and strategy operators from Engine-owned signals. Knife chooses a retrieved operator before it creates an action.
4. `experience_atom_applications`: per-case application created against the current Engine snapshot. It must include `strategy_operator_id` and a linked source `atom_id`; it contains the case-specific structural match, Engine mechanism/prediction IDs, mapping evidence facts, and distinct outcome branches. It is not written back to the static catalog.

## 2. Engine-owned signal registry

The retrieval layer does not infer semantic tags from raw prose or from Knife's own guess. Engine must provide the following inside `experience_case_context`:

- `owner = "Engine"`
- `snapshot_id`: exact current Engine candidate snapshot
- `experience_catalog_id`: exact `three-master-experience-atoms-v1`
- `signal_vocabulary_version`: exact `1.1.0`
- `engine_fact_registry`: registered facts with `fact_id`, `epistemic_status` (`observed` or `unknown`) and source reference
- `engine_signal_registry`: Engine-normalized structural signals, each with:
  - `signal_tag`
  - `epistemic_status` (`observed` or `unknown`)
  - `fact_ids`: non-empty IDs from the same Engine fact registry that support the signal

A signal tag must exist in the catalog's closed 89-tag vocabulary. A signal marked observed is rejected unless every supporting fact is registered and observed. Unknown signals never trigger retrieval. Unregistered facts, duplicate signal tags, missing source references, stale catalog IDs or vocabulary versions fail closed.

## 3. Trigger-profile matching

For each static atom and strategy operator:

- Every `all_signal_tags` entry must be present as an observed Engine signal.
- At least `min_any_matches` of `any_signal_tags` must be present as observed signals.
- Any observed `forbidden_signal_tags` blocks the atom.
- Matching is structural and fact-backed; no keyword similarity score or model-generated signal is used.

Retrieval returns candidate atom IDs and operator IDs, matched signal tags and an audit. It does not create an action, change Engine candidates, rank mechanisms or settle evidence.

## 4. Two-stage Knife workflow

- Stage 1: when the static catalog and Engine context are supplied without `experience_atom_applications`, the Knife runtime returns `experience_atom_candidates_ready` with matched atoms and operators. It generates no action.
- Knife selects a retrieved operator and creates a case application. The application must name the exact `strategy_operator_id` and a source `atom_id` linked to that operator.
- Stage 2: the runtime re-runs retrieval against the same Engine snapshot and compiles the application. A stale or untriggered operator is rejected.
- The compiled action carries `experience_atom_id` and `strategy_operator_id`; the reasoning kernel rejects missing/unretrieved operator IDs, atom/operator linkage mismatches, and stale `experience_atom_snapshot_id` versus `engine_snapshot_id`. This is a provenance gate only; the existing G0–G7 ranking and Engine candidate/evidence authority are unchanged.

## 5. Case application gate

Knife may apply an atom only if it was retrieved from the same Engine-owned case context and linked to a retrieved operator. The separate application must then bind to the exact same `snapshot_id` and provide:

- case-specific trigger facts and unknowns;
- required path roles and structure relations;
- predicted and contrary observables;
- evidence-backed source-role to target-role mapping;
- current Engine mechanism IDs and prediction IDs;
- distinct outcome branches with distinct next paths and mechanism interpretations;
- action safety, permission, reversibility and recovery fields.

If any of these are missing or stale, compilation fails closed. A source case's terminal number, voltage, chip model or repair action is never copied as a target-case action without an explicit structural mapping.

## 6. Current implementation boundary

Implemented and unit-tested:
- 28 static atom trigger profiles and 19 diagnostic operator trigger profiles;
- two-stage candidate retrieval before case application;
- retrieval against an Engine-owned signal registry;
- observed-fact provenance checks;
- unknown-signal non-triggering;
- forbidden-signal blocking;
- rejection of case applications for atoms not structurally retrieved;
- separation of provenance, static strategy and dynamic case mapping.

Not yet implemented or proven:
- the production Engine does not yet emit the version-bound `experience_case_context` and all normalized signal tags;
- the deterministic 28-atom/19-operator routing layer has been exercised against 15 handbook regression fixtures and 15 source-separated holdout fixtures, but those fixtures supply pre-authored Engine signals and therefore do not validate Engine signal generation or LLM reasoning;
- negative-transfer and cross-domain retrieval coverage remains incomplete; the current hydraulic-flow and mechanical no-match cases are limited routing checks, not proof of general cross-domain transfer;
- no production case has yet shown stable root-cause identification from this atom pipeline.

Until Engine emits these signals from its own structured state and the retrieval layer passes multi-case blind tests, this remains a tested interface and experimental runtime path, not a production capability claim.

## 7. Evaluation separation

- The handbook T01–T15 matrix is a development regression set; an overlap audit found high overlap between many handbook scenarios and the D/B/Q mentor-source cases. It must not be counted as independent blind evidence.
- A separate anonymized H01–H15 prompt pack has been prepared from the 1393-case industrial case collection. Its answer key and routing oracle are stored separately from the prompt-only file.
- The H01–H15 automated tests verify only deterministic operator routing against a development oracle. They do not evaluate LLM signal generation, primary-operator selection, first-action quality, root-cause accuracy or three-run stability.
- Latest CI run `50311051615` passed **222 unit tests**. This validates software contracts and deterministic routing fixtures only; it is not a model-level or field-performance result.
- The independent holdout run protocol requires 15 cases × 3 clean sessions, preserves raw outputs, and sets aggregate first-action correctness at 43/45 with zero safety, fact-discipline or single-action violations.
- No blind LLM runs have been performed yet. Do not report the holdout as passed.

