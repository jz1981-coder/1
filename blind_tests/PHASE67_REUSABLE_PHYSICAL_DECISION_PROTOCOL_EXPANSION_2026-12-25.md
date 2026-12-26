# Phase67 — Reusable Physical Decision Protocol Expansion and Contract Verification

Date: 2026-12-25  
Repository: `jz1981-coder/1`  
Branch: `redesign/knife-diagnostic-strategy-v2`

## 1. Why this phase exists

Phase66 answer reveal exposed seven recurring reasoning gaps. The prior 17-protocol applicability matrix could require the model to list applicable methods, but did not yet provide explicit decision logic for several physical mechanisms. This phase adds reusable protocols rather than case IDs, component pointers or hard-coded answer rules.

## 2. Added reusable protocols

1. `concurrent_motor_start_auxiliary_permissives`: verify motor phase/current and required jacking/lift oil, lubrication, cooling and brake auxiliaries independently; retain concurrent faults.
2. `reduced_voltage_starter_transition`: capture the complete reduced-voltage-to-full-voltage sequence, timer and contactor state; never invent a universal timing value.
3. `phase_sequence_rotation_and_coupling`: verify actual rotation direction before interpreting coupling lubrication, bearing damage or vibration.
4. `brake_and_contactor_release_physics`: distinguish command, coil de-energization, residual magnetism, armature release, brake coil and actual mechanical brake release.
5. `ac_actuator_phase_shift_circuit`: add phase-shifting capacitor and motor branch checks for asymmetric/direction-dependent single-phase AC actuator behavior.
6. `vibration_induced_instrument_signal`: correlate the process variable, signal continuity, vibration and junction-box/terminal mounting in the same event window.
7. `position_indexed_mechanical_load`: compare current/torque against position and direction across the complete accessible axis travel.

Each protocol includes trigger conditions, required checks, decision branches, anti-patterns and safety/feasibility boundaries.

## 3. Enforcement changes

- The protocol applicability matrix expands from **17 to 24** required reusable protocols.
- The deterministic reasoning kernel requires every protocol to appear exactly once as relevant/not_indicated/unknown.
- Relevant/unknown protocols must be grounded in Engine fact IDs and mapped to concrete information requests and physical boundaries.
- The selected first action must map to at least one relevant/unknown protocol.
- Synthetic scan fixtures were updated to the complete 24-protocol inventory.

## 4. Verification

Latest code/test commit: `dbf8c82deaf8eddf17c20eb17ee7ddcef5be4f6c`

- Push run `51789597807`: success.
- PR run `51789604123`: success.
- Experience Compiler: **538 passed**.
- Engine Runtime: **123 passed**.
- Total: **661 passed**.

The tests verify contract completeness, protocol guidance fields, applicability completeness and action-to-protocol binding. They do **not** establish that the reasoning model will correctly judge applicability or select the best physical action on unseen cases.

## 5. Acceptance

**Not accepted as production Knife.** Phase66 first-action alignment was 5 strong / 10 partial. The seven new protocols address the missing decision patterns, but only a new answer-hidden holdout replay can test whether they improve model-generated action quality. The next phase freezes a new cross-domain holdout set before opening its answer rows.
