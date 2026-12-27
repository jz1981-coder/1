# Phase117 — structured physical connection evidence adapter

Date: 2026-12-27  
Repository: `jz1981-coder/1`  
Branch: `redesign/knife-diagnostic-strategy-v2`  
PR #4 remains Draft/Open/unmerged.

## Objective

Convert explicit, structured connection records into auditable proposed/verified edge receipts. This is the bridge between Phase116's text-only discovery and Phase115's graph validator, without treating a drawing as proof of current physical wiring.

## Implemented

Added `engine_runtime/physical_connection_evidence.py` and 11 deterministic tests.

Accepted source classes:
- wiring diagram and terminal schedule: proposed/drawing-only edges;
- field tracing: field-traced edges;
- continuity and voltage tests: measurement-verified edges (measurement ID required).

Every record must bind to the active case/run, a source artifact and matching revision, a stable source locator, explicit from/to device-terminal identities, evidence type, and observed epistemic status. Optional wire ID, relation, measurement ID, timestamp and operator are preserved.

The adapter rejects duplicate record IDs, missing terminal identifiers, case/run mismatches, stale revisions, absent artifacts, unsupported evidence classes, inferred/unknown records and measurement rows without measurement IDs. Opposite direction declarations for the same terminal pair are conflicts and are not promoted. Duplicate same-direction evidence retains each provenance record.

A supplied terminal inventory is reconciled against every referenced terminal. Untraced terminals and endpoints missing from the inventory remain explicit gaps. Inventory completeness is only true when completeness is declared and the inventory fully reconciles without conflicts or validation errors.

## Validation boundary

This adapter does not read CAD/PDF drawings or parse terminal schedules from images. It accepts normalized structured rows only. It does not infer electrical direction from continuity, voltage magnitude, wire color, component type or typical circuit practice. A field-traced connection is not automatically a source-to-load power-flow assertion. This phase does not yet automatically feed the graph validator or prove that the source documents exist in the case library.

## Test matrix

11 tests cover: field trace provenance; drawing-only proposal status; stale revision rejection; conflicting directions; untraced terminals; duplicate provenance; measurement ID requirement; case/run mismatch; missing terminal identity; terminals absent from inventory; and measurement receipt preservation.

## Source-data status

Phase94 blind Engine snapshots previously replayed in Phase116 contained no explicit topology relations. No wiring diagram, terminal schedule, field tracing log or instrument record was present in the inspected blind snapshot payload. Therefore no real case topology or root-cause performance claim is made.

## CI / release

CI results will be appended after the new branch head is tested. `main` remains unchanged; PR #4 stays Draft/Open/unmerged. No Yuanbao test, field action, production acceptance or upload-package refresh is claimed.

## First CI pass and correction

The first push regression exposed two test expectation mismatches: terminal inventory gap labels were normalized to lowercase even though the adapter preserves source-facing equipment/terminal labels elsewhere. The adapter now compares canonical lowercase keys internally while returning original source casing in unresolved-terminal reports. The missing-artifact-list path was also hardened to fail closed rather than raising a Python iteration error. A fresh full CI run is required on the corrected head.

## Corrected CI result

Validated on code/test commit `5cc384923457030536c57b184a6ea3b72d094486`:
- Knife / Experience Compiler regression: **631 passed**.
- Engine runtime regression: **252 passed**, including all 11 Phase117 tests.
- Combined deterministic regression: **883 passed**.
- EC structural validator: **252 passed**.
- GitHub Actions regression run: `52066017343` — success.
- GitHub Actions EC validator run: `52066021999` — success.

The initial run on `8fe5f183294c6827c190827030c23f0e1ab85216` failed two assertions because gap labels were returned in lowercase. The adapter was corrected to preserve original terminal labels; the full corrected runs above passed. The CI result is software-contract validation only, not a physical-case validation.
