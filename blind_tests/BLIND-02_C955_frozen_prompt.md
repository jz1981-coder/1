# BLIND-02 — Frozen symptom-only test prompt

## Provenance
- Source file: 工业设备维修案例集_全量1393例.md
- Source case: C955
- Source section: symptom table only
- Source row: copper foil slitting machine
- Freeze date: 2026-12-18
- Status: frozen; answer/repair material not accessed

## Original symptom text
> “3号分切机突然‘闹’了起来。放卷侧钢辊调节手轮任凭操作工如何加力,纹丝不动,辊距卡死。”；“母卷在轴间发颤,起折､跑偏､报废风险步步逼近。”

## Test input

A copper-foil slitting line's No. 3 slitting machine develops a fault. The adjustment handwheel for the unwinding-side steel roller cannot be turned despite operator effort, and the roller gap is stuck. The parent coil vibrates between the shafts; the material begins to wrinkle and wander.

No further facts are supplied. Do not assume:
- the exact roller arrangement, screw/nut/gear transmission, lock/brake arrangement, bearing arrangement, or whether adjustment is manual, hydraulic, or motorized;
- whether the coil is under tension, whether the machine is running, or whether the observed vibration originates at the coil, shaft, roller, support, or drive;
- any OEM clearance, torque, force, alignment, or tension limit;
- that the handwheel jam and coil vibration have one common cause rather than two concurrent faults.

## Blind-test rules

1. Use only the symptom text above. Do not access answer/repair material until Engine and Knife outputs are frozen.
2. Engine must produce no more than five active candidate explanations, with complete causal chains, explicit structural preconditions, and falsifiable survival/death predictions.
3. Distinguish mutually exclusive causes from same-chain upstream/downstream causes and possible concurrent faults.
4. Knife must derive and compare atomic actions from Engine-owned predictions. It may not create, remove, merge, or settle Engine candidates.
5. Do not invent machine topology, OEM limits, test points, instruments, or site safety approvals.
6. A proposed action must be safe under the stated information or explicitly fail closed with the missing prerequisites.
7. Record the action pool, worst-case remaining candidate explanations, first-action decision, and exact reason for any rejection.
8. Preserve all unknowns; a missing observation is not a negative result.

## Required frozen outputs
- Engine state packet with stable mechanism identities and complete predictions.
- Knife action pool and comparison.
- One first-action recommendation only if it passes safety, feasibility, measurement-validity and reversibility gates; otherwise a precise no-action explanation.
- Explicit uncertainty and missing-information register.

This is a model-side blind exercise, not a claim of production Engine execution. The answer section remains sealed for subsequent reveal and case-fit verification.
