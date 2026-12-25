# Phase84 — Solenoid Coil Voltage Protocol Generalization and C1115 Retrospective Replan

Date: 2026-12-25  
Repository: `jz1981-coder/1`  
Branch: `redesign/knife-diagnostic-strategy-v2`

## 1. Phase83 partial addressed

Phase83 produced 14 strong / 1 partial first-action assessments. The partial case involved inconsistent polyurethane injection quantity caused by a control-cabinet contactor with carbonized/poor contacts, destabilizing the solenoid-coil supply.

The existing `electrohydraulic_valve_coil_voltage_drop_and_thermal` protocol was too narrowly named and phrased around hydraulic valves. It has now been generalized to cover electrohydraulic and pneumatic solenoid valves, injection/actuator events and contactor/relay output paths.

## 2. Protocol update

The protocol now explicitly requires:
- measuring voltage/current at each valve/solenoid coil during the actual command or injection event;
- tracing controller/contactor/relay contacts, wiring, connector, common return and parallel coils;
- measuring voltage drop at the coil rather than only at the power-supply output;
- comparing cold and hot/fault-state behavior;
- separating low coil voltage from a mechanically stuck spool.

The existing 48-protocol inventory is unchanged; the existing protocol was strengthened rather than adding another inventory item.

## 3. Retrospective replan of C1115

This case is answer-exposed and is not counted as blind holdout.

Replanned first action:
1. Preserve the injection event and compare the solenoid command with voltage directly at the solenoid coil.
2. Compare contactor/relay output and coil-terminal voltage during the same shot.
3. If the controller command is present but coil voltage drops, inspect contactor contact resistance, wiring and common return before changing metering pressure or replacing the mixing head.
4. If coil voltage is correct but the valve does not shift, inspect coil temperature, armature and spool mechanics.
5. Verify A/B injection quantity after restoring stable valve power.

**Retrospective judgement: strong on paper.** The new branch directly targets the recorded contactor-output failure. This is not a fresh model-generated score.

## 4. CI verification

Latest code/test commit: `0d93ac2c7410902aac132e58039129d23d2a59a0`

- Push run `51793291542`: success.
- PR run `51793298697`: success.
- Experience Compiler: **570 passed**.
- Engine Runtime: **123 passed**.
- Total: **693 passed**.

The final push and PR runs both passed.

## 5. Acceptance

**Not accepted as production Knife.** Phase83's 14/15 first-action result is a single-run alignment score on a source set containing several summary-only cases. Phase84 confirms the missing solenoid-voltage branch has been added and tested, but no fresh independent model run has yet verified it. Continue with a new answer-hidden holdout and multi-round evidence replay; Yuanbao remains out of scope.
