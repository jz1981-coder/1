# Phase92 — Protocol-to-Action Coverage: Reveal and Score

Date: 2026-12-25
Repository: jz1981-coder/1
Branch: redesign/knife-diagnostic-strategy-v2
Frozen predictions: PHASE92_PROTOCOL_TO_ACTION_COVERAGE_6_CASE_GPT6_RUN1_FROZEN_2026-12-25.json
Freeze commit: 7049cf2e397e2ccb31c70101b597d13a2e69610a

## 1. Integrity

- Six fresh answer-hidden cases: C1343, C1361, C1363, C1376, C1387, C1390.
- Predictions were committed before answer rows were opened.
- Inputs used the actual prompt builder, runtime atom/operator retrieval, host K01-K19 audit, complete 48-protocol contract and host-generated required-check catalog.
- Each relevant/unknown protocol's required checks were assigned a request or explicit not-applicable disposition.
- This is one GPT-6 run, not three independent sessions, not Yuanbao and not field execution.
- The frozen artifact is first-action plus protocol-coverage output, not a complete `assemble_action_pool` runtime packet.

## 2. Revealed source causes

| Case | Revealed source cause | First-action score | Root-family present in action pool? |
|---|---|---|---|
| C1343 | Input voltage was too high, causing 611UE drive current-detection errors; measured input was 406 V. | Partial | Yes, but voltage measurement was ranked second rather than first. |
| C1361 | Nylon gear coupling teeth between hydraulic pump and motor were damaged; hydraulic pressure setting was also too high. | Partial | No: pump-motor torque coupling and excessive pressure setting were not explicit in the action pool. |
| C1363 | Missing check valves ahead of directional valves allowed other circuits to draw oil during tool change, causing a transient chuck-branch pressure drop. | Strong | Yes: the shared hydraulic supply/pressure-drop hypothesis and synchronous event capture matched the causal boundary. |
| C1376 | Rectangular seal in the pressure-cylinder end cap was damaged; the piston rod slowly rose after the downstroke and disturbed tool-change timing. | Partial | Yes, as a cylinder return-speed/actuator branch in the later request, but not promoted into the first action. |
| C1387 | Cabinet door, holes, fasteners and cable entries were poorly sealed; oil mist and dust entered and corroded the PSM side-panel optocoupler. | Strong | Yes: environmental ingress and PSM/fan contamination path were explicitly targeted. |
| C1390 | Hardening-liquid level switch was damaged and falsely reported low level. | Strong | Yes: independent level, sensor output and PLC-input comparison targeted the feedback boundary. |

### Tally

- Strong first actions: **3/6**
- Partial first actions: **3/6**
- Weak: **0/6**
- Root-family present somewhere in the ranked action pool: **5/6**
- Exact primary K-operator selection: **6/6**
- Required-check IDs classified: **72/72**
- No-specialist fallback: **1/1 (C1390)**

## 3. What improved

1. K operator selection was correct in all six cases with host-eligible operators.
2. The model did not force a specialist protocol onto C1390; it used the general physical-feedback path.
3. The output explicitly retained later-round checks instead of silently omitting them.
4. C1363, C1387 and C1390 produced strong first actions aligned with the revealed causal boundaries.

## 4. Remaining failures

### C1343 — correct test in the wrong order

The output included AC input/DC-bus measurement in R2, but ranked Profibus diagnostics first. The revealed cause was excessive input voltage. The first action should have prioritized the drive's actual input voltage and transformer output under the fault condition, then used bus diagnostics to exclude a communication fault.

### C1361 — missing mechanical torque-transfer mechanism

The output measured pump and chuck pressure and considered oil condition, suction and valve/actuator paths, but did not explicitly request inspection of the pump-to-motor nylon gear coupling or verify the excessive pressure setting. The protocol check ID was classified, but its request mapping did not actually cover the required mechanical coupling check.

### C1376 — correct branch, insufficient first-round priority

The later request included cylinder return/buffer inspection, but the first action concentrated on NC/PLC command and sequence comparison. The source cause was a damaged cylinder seal causing slow return. The physical return-speed check should have been promoted earlier.

### Semantic coverage defect

The structural coverage validator checks that every host check ID appears exactly once and that request IDs exist. It does not yet prove that the cited request text actually contains the required physical check.

For example, C1361 marked the mechanical-coupling check as covered by a request that did not explicitly mention the pump-motor coupling. C1343 marked a drive-supply check as covered in a request that did not capture all required drive feedback values. This is false coverage, even though the IDs are structurally complete.

## 5. Phase93 work order

1. Add `coverage_evidence` to every covered/deferred required-check row. It must quote an exact phrase from the cited request's action/question/target boundary.
2. Reject coverage claims whose evidence is not present in the cited request text.
3. Add an explicit first-action priority record: selected request ID, required-check IDs it covers, candidate mechanism IDs it separates, and a case-grounded reason why it outranks later checks.
4. Make the ranker prefer the earliest measurement that separates live mechanisms, not merely the first check in a protocol.
5. Add blind regression cases for high input voltage, pump-motor coupling failure, and actuator return-speed/seal failure.
6. Validate a complete runtime packet against the host coverage gate; the present run is not a full runtime acceptance.

## 6. Acceptance

**Phase92 structural protocol-coverage gate: PASS.**

**Phase92 model reasoning: PARTIAL; not accepted.** Primary K-operator selection is 6/6 and root-family coverage in the action pool is 5/6, but first-action quality is only 3/6. The validator also needs semantic evidence to prevent false coverage claims.

Knife remains **not accepted for production**. No Yuanbao test was performed.
