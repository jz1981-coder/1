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

## Knife selector integration

Updated `experience_compiler/select_next_action.py` with a hard gate for actions declaring `requires_verified_shared_resource`.

A cross-member follow-up is rejected unless the current Engine plan contains `engine_shared_resource_scope_registry` with an exact case/run-bound entry that:
- is marked `shared_resource_scope_verified` and `epistemic_status=observed`;
- matches the requested resource and alarm display member;
- lists at least two verified members, including the alarm display member;
- leaves the actual fault owner unresolved within the shared resource.

This means an action such as “inspect the other axis on this dual-axis drive” cannot become eligible merely because the language model guessed a shared drive. It becomes eligible only after Engine evidence has verified the shared resource relationship. This is an eligibility gate, not an assumption that the other member is faulty.

Selector contract tests cover missing registry, exact valid same-run scope, cross-run scope and a one-member non-exclusive record.

## C1420 review against the new rule

The source narrative says the Z-axis alarm remained with the original machine after the Z/Y motor-and-cable exchange; a drive exchange also left the fault with the original machine. The later investigation found Z and T shared a dual-axis drive, and the T-axis motor connector/rear cover contained coolant with encoder corrosion.

The best next diagnostic direction after the fault stayed with the original machine is therefore to inspect shared drive membership/axis mapping and the other member's status—not continue replacing the displayed Z-axis motor or drive. Phase121's first action was only partial because it prioritized a broad motor load/temperature survey rather than first cross-checking whether the 150°C reading was physically real and whether the drive resource was shared.

The case-library narrative itself does not prove the topology evidence is currently present in an Engine run. The new gate deliberately requires an observed, source-bound mapping before a T-axis-specific follow-up can be selected.

## CI validation

- Experience Compiler / Knife: **662 passed**.
- Engine Runtime: **261 passed**.
- Combined deterministic regression: **923 passed**.
- Knife + Engine workflow `52130312575`: success.
- EC structural validator `52130312659`: success.
- These tests validate the new attribution contract and selector gate; they are not a field diagnosis or a claim that Engine currently emits a populated shared-resource registry from a live machine.
