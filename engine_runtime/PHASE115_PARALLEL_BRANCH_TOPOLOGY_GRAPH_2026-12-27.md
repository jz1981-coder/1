# Phase115 — parallel-branch topology graph and downstream-load reconciliation

Date: 2026-12-27
Repository: `jz1981-coder/1`
Branch: `redesign/knife-diagnostic-strategy-v2`
PR: #4 (Draft/Open/unmerged)
Implementation head before this report: `e58cf3161ab997574097fb2f6aa203ef30a9c8fa`

## 1. Problem carried forward

Phase114 independently detects positive L0 §0.9.9 trigger patterns, but a triggered branch gate still accepted a flat list of branch labels. A ledger could therefore claim "all branches enumerated" without proving that the named branches formed a connected downstream topology from the protected device, or that every reachable load had a corresponding branch row.

The L0 §0.9.9 rule is not merely a checklist. It requires tracing the protected device's outgoing side, listing every parallel load, recording whether the action engages each branch, and determining whether each engaged branch alone can explain all symptoms.

## 2. Implementation

Added `engine_runtime/parallel_branch_topology.py` with `validate_parallel_branch_topology()`, integrated into the triggered parallel-branch gate in `structure_coverage_ledger.py`.

A triggered gate now requires a graph-based `topology_inventory`:
- inventory identity, source reference, physical scope, declared completeness basis and status;
- exactly one protected-device node;
- typed junction and load nodes;
- directed physical-feed edges with recognized relations (`feeds`, `branches_to`, `supplies`, `energizes`, `powers`, `connects_to`);
- observed Engine fact IDs attached to the inventory, every node and every edge;
- each branch row mapped to a real load node, with its exact node path and edge path from the protected device;
- observed fact IDs for the branch basis, action-engagement judgment and whole-symptom explanation judgment.

Graph reconciliation enforces:
1. The protected-device node matches the declared protected device.
2. Every edge endpoint exists and no edge self-loops.
3. Every declared topology node is reachable from the protected device; disconnected/orphan nodes block.
4. Every branch path starts at the protected device, ends at its named load node, and each listed edge connects the adjacent path nodes exactly.
5. Every reachable load node maps to exactly one branch row; missing, duplicate or extra branch mappings block.
6. An action-engaged branch that explains all symptoms must map to a main candidate claim (the existing candidate-generation rule remains in force).
7. Inventory must be explicitly marked complete. An incomplete inventory cannot pass candidate publication.

The Engine fact-reference validator now treats `inventory_fact_ids`, node/edge `observed_fact_ids`, `action_engagement_fact_ids` and `explanation_fact_ids` as observed-only references. Inferred or pending evidence cannot establish a physical topology, branch engagement or symptom coverage.

The resulting graph receipt is returned in the structure-coverage audit and is rechecked at candidate-view compilation and Engine-state publication through the existing integrated validation path.

## 3. Deterministic graph tests

Added `engine_runtime/test_parallel_branch_topology.py` with seven focused cases:
- a connected two-load graph reconciles one-to-one;
- omission of a reachable load branch is rejected;
- a path using the wrong edge is rejected;
- an incomplete inventory cannot release candidates;
- nodes and edges without observed fact references are rejected;
- an action-engaged whole-symptom branch without a main candidate is rejected;
- an orphan node disconnected from the protected device is rejected.

Added a fact-reference contract test confirming inventory, node, edge, branch, action and explanation receipts are all observed-only.

The existing triggered-branch acceptance fixture was upgraded from a flat list to a connected protected-device → load graph. Untriggered chain fixtures now retain unknown/four-segment holds where the independent screen has no positive match.

## 4. CI

Final implementation/test head: `e58cf3161ab997574097fb2f6aa203ef30a9c8fa`.

At the immediately preceding complete regression head `9a0c23c850ddb4bad877c9fcc85a8d015bf5c2df`:
- Experience Compiler / Knife: **631 passed**
- Engine Runtime: **233 passed**
- Combined deterministic suites: **864 passed**
- Knife and Engine deterministic regression: run `52061841687`, success.
- EC structural validator: runs `52061841703` and `52061845857`, success.

At the final implementation head `e58cf316`, the full deterministic regression also passed: run `52061874395` (Knife and Engine deterministic regression) succeeded, and runs `52061874390` / `52061879139` (EC structural validator) succeeded. Final-head counts remained 631 Experience Compiler / Knife tests and 233 Engine Runtime tests.

## 5. What this does not prove

This phase closes a graph-structure omission in the software gate. It does not prove that a self-declared inventory is physically complete or authoritative. The validator can establish graph connectivity and exact one-to-one mapping inside the supplied inventory, but it cannot independently inspect a cabinet, trace a conductor, identify an unrecorded downstream load, or authenticate a drawing/measurement source.

The seven Phase94 source snapshots contain Engine facts, signals, candidate views and functional-path summaries, but no complete protected-device-to-load graph. They therefore cannot honestly serve as real topology ground truth. No real case was marked as having a verified parallel-load inventory in this phase. The new graph tests use explicitly synthetic fixtures to test the software invariants, not to claim field topology accuracy.

Also not proven:
- complete physical coverage of every hidden or undocumented load;
- whether the action actually energizes each branch under the exact operating state;
- whether one branch alone explains the entire symptom set;
- optimal Knife next-action selection or root-cause hit-rate improvement.

No Yuanbao invocation, live target-model test, field action, production acceptance, upload ZIP refresh or PR merge is claimed.
