# Phase116 — source-bound topology evidence discovery

Date: 2026-12-27
Repository: `jz1981-coder/1`
Branch: `redesign/knife-diagnostic-strategy-v2`
PR #4 remains Draft/Open/unmerged.

## 1. Objective

Phase115 added a graph validator but its input topology was still a declared inventory. Phase116 adds a conservative discovery layer so Engine audit output can distinguish:
- component mentions;
- explicit directed-connection statements in observed facts;
- unknown/unmeasured inspection gaps;
- a verified, complete physical topology (which this phase does not create).

The critical rule is that component co-mention never creates an edge, and even an explicit relation sentence is only surfaced for physical review. Discovery output cannot satisfy Phase115's complete-topology gate.

## 2. Implementation

Added `engine_runtime/topology_evidence_discovery.py`:
- scans only facts with `epistemic_status=observed` for asset mentions and explicit directed relation wording;
- supports conservative English and Chinese relation forms (feeds/supplies/powers/energizes/connects to; 供电给/供给/连接至/连接到/接入);
- records every supporting fact ID and source reference when multiple observed facts repeat the same relation;
- tags asset-name and equipment-ID hits as `mention_only_not_topology_node`;
- tags explicit connection wording as `explicit_relation_requires_physical_review`;
- explicitly sets `may_populate_verified_topology=false`;
- retains unknown/unmeasured facts as inspection gaps, never as graph edges;
- sets completeness to `not_assessed` and physical verification to `not_performed`.

Integrated the discovery receipt into Engine structure-coverage validation output, including blocked audit responses. This makes the evidence and gaps visible at the same Engine gate that validates candidate release.

## 3. Blind source-only replay

Replayed all seven cases from `blind_tests/phase94_inputs/phase94_engine_snapshots_v1.json`:
C1346, C1353, C1364, C1366, C1378, C1386 and C1391.

The snapshot declares `answer_rows_opened=false`. The test reads only each case's `engine_fact_registry`. It does not open reveal/scoring/root-cause answer rows or candidate predictions.

Results:
- zero explicit directed topology relations extracted from all seven source snapshots;
- no graph edges fabricated from component co-mention;
- unresolved/unmeasured statements remain inspection gaps;
- completeness remains `not_assessed` and physical verification remains `not_performed`.

This is an important negative result: the existing symptom-only case snapshots do not contain the physical connection records needed to build a real downstream topology. The correct Engine output is "not enough source evidence", not an invented graph.

## 4. Tests

Added `engine_runtime/test_topology_evidence_discovery.py`, covering:
1. component co-mention does not create an edge;
2. an explicit observed directed relation is only a review candidate;
3. equipment identifiers are mentions, not topology nodes;
4. unknown facts remain gaps, not edges;
5. inferred facts cannot create edges;
6. Chinese explicit relation wording is surfaced without verification;
7. repeated relation statements retain all supporting observed fact IDs;
8. all seven Phase94 snapshots produce zero fabricated topology relations.

## 5. CI status

At implementation/test head `b7cbf08cf5735211ca57e6b2ebd4e5e4f850469c`:
- Experience Compiler / Knife: 631 tests passed.
- Engine Runtime: 241 tests passed.
- Combined deterministic suites: 872 tests passed.
- EC structural validator run `52063587785`: success.
- Knife and Engine deterministic regression run `52063587788`: pending at report preparation; must be checked on the final report head before calling the phase fully CI-closed.

## 6. Boundaries

This is a conservative evidence-discovery layer, not an automatic wiring-diagram reader. It does not:
- prove a mentioned component is installed or currently present;
- infer a connection from co-occurrence, common machine architecture or typical wiring practice;
- identify hidden loads absent from the source material;
- prove an explicit text relation is physically correct, current or complete;
- produce a Phase115-compliant verified topology inventory;
- improve or claim root-cause hit rate or optimal Knife action selection.

The next engineering work must acquire/consume actual structured physical sources (field tracing, terminal schedules, wiring diagrams with traceable revision, measured continuity/voltage evidence) and bind their individual relations to case/run-bound observed facts. Until then, the parallel branch gate must remain blocked/unresolved when its physical topology is required.

No Yuanbao invocation, live target-model test, field action, production acceptance, upload ZIP refresh or PR merge is claimed.
