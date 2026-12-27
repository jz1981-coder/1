# Phase122 — Shared-resource alarm attribution

Date: 2026-12-27
Branch: `redesign/knife-diagnostic-strategy-v2`

## Target failure

Phase121 C1420 exposed that a Z-axis alarm can originate in another axis (T) when both share a dual-axis drive. The display label is an observation about the controller's alarm presentation, not proof of physical fault ownership.

## Implementation

Added `experience_compiler/shared_resource_fault_attribution.py`.

- Recognizes resource membership only from case/run-bound, observed Engine facts tied to a source artifact, revision and locator.
- Supports explicit field tracing, axis-assignment checks and drive-mapping checks.
- Reports `shared_resource_scope_verified` only when at least two members of the same resource are independently evidenced and the alarm display member is one of them.
- Does not choose a fault owner within a shared resource.
- One member record is reported as `membership_only_not_exclusive`; absence of other members never proves exclusivity.
- Alarm labels without verified membership return `scope_unverified`.
- Cross-case/run, inferred, unbound, unsupported and stale-source records are rejected.

Added eight unit tests covering shared membership, alarm-label non-proof, non-exclusivity, case/run isolation, Engine observed-fact binding, source revision and source case checks.

## Validation boundary

All fixtures are synthetic contract tests. They do not claim that C1420's original case narrative contains a verified axis-assignment artifact, and they do not assert that any actual device's drive topology has been loaded. This phase provides a safe attribution rule and a testable integration contract.

No Yuanbao test, merge, main update or upload package refresh was performed.
