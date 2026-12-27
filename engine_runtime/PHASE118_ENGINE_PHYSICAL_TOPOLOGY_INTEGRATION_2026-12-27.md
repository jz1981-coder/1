# Phase118 — Engine physical evidence to topology gate integration

Date: 2026-12-27  
Repository: `jz1981-coder/1`  
Branch: `redesign/knife-diagnostic-strategy-v2`  
PR #4 remains Draft/Open/unmerged.

## Objective

Connect Phase117's structured physical connection evidence adapter to Phase115's graph topology validator. The goal is to prevent a manually supplied graph from being accepted when a physical evidence bundle is present but does not support it.

## Implemented

1. Added `build_parallel_branch_topology_inventory()` to `physical_connection_evidence.py`.
   - Accepts only verified field-trace / measurement records from the normalized receipt.
   - Requires an explicit terminal-to-node manifest with node role, physical name, device/terminal identity and observed fact IDs.
   - Requires exactly one protected-device node matching the declared protected node.
   - Requires an explicitly complete, reconciled terminal inventory.
   - Projects graph edges only from verified records, preserving record ID, direction, relation, source artifact, revision, locator, verification level and observed fact IDs.
   - Drawing-only records, missing edge fact IDs, unmapped terminals, conflicting records and incomplete inventories cannot produce a complete graph.

2. Integrated `physical_connection_evidence_bundle` into `validate_structure_coverage_ledger()`.
   - Normalizes bundle records against the active case/run and current source revisions.
   - Derives terminal inventory from the explicit manifest and reconciles it against the observed records.
   - Builds the Phase115 graph from the verified evidence projection and passes that graph into `validate_parallel_branch_topology()`.
   - If projection fails, the ledger is blocked even if a separately supplied hand-authored graph looks complete.
   - Returns the full physical evidence receipt for audit.
   - Fact IDs in bundle records, inventory manifest, and nodes are checked against the active Engine fact registry by the existing Phase113 validator.

3. Added tests for successful graph projection, drawing-only non-promotion, missing observed fact bindings, incomplete inventory, successful Engine gate integration, and rejection of an invalid evidence bundle even when a hand-authored graph is present.

## Validation boundary

This is an integration contract, not a CAD/PDF reader or field data collector. The terminal-to-node manifest still requires explicit source-backed records. The graph validator checks structural reachability and one-to-one load reconciliation; it does not independently establish that a human-declared inventory scope includes every hidden physical load. Field tracing, electrical safety, source revision authenticity and measurement procedure remain external evidence obligations.

The graph relation is preserved exactly as declared in the observed record. The adapter does not infer power-flow direction from continuity, voltage, wire colour, equipment type, or typical circuit practice.

## Case-data status

No Phase94 blind case source payload was upgraded into a physical topology. The Phase94 snapshots previously inspected still lack the structured terminal-level field trace / measurement records required by this bundle. No case root-cause hit-rate improvement is claimed.

## CI / release

CI results will be appended after the Phase118 head is tested. `main` remains unchanged; PR #4 remains Draft/Open/unmerged. No Yuanbao test, live field action, production acceptance or upload-package refresh is claimed.

## CI result and fixture correction

The first Phase118 run exposed a test-fixture issue: the fixture reused `not_indicated` chain declarations while providing a live Engine fact registry. Phase114 correctly rejected this because a lexical miss is unresolved, not proof of absence. The integration fixture was corrected to retain all four segments of each chain as pending/unknown with falsifiable hold rows. No production validator rule was weakened.

Validated on corrected test commit `a1b828db8833a9c930b66c224915fff83698cb14`:
- Experience Compiler / Knife: **631 passed**.
- Engine Runtime: **258 passed**.
- Combined deterministic regression: **889 passed**.
- EC structural validator: **889 passed** across its EC and Engine suites.
- Regression run `52066869007`: success.
- EC structural validator run `52066868956`: success.

The first run on `1bca8ce95c7b45cef9e3e0053ed7f2ec5b44ea60` failed only the integration fixture's chain-screen disposition; the underlying physical evidence receipt showed one verified edge, but the fixture incorrectly marked all chains not_indicated. The corrected fixture retains unresolved chains and the full suites pass.

These are software contract tests with synthetic fixtures. They do not establish physical topology or root-cause hit rate in a real case.
