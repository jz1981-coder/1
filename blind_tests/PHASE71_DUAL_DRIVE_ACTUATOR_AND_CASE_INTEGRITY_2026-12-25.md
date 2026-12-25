# Phase71 — Dual-Drive/Actuator Obstruction Protocols and Case-Record Integrity Audit

Date: 2026-12-25  
Repository: `jz1981-coder/1`  
Branch: `redesign/knife-diagnostic-strategy-v2`

## 1. Phase70 gaps addressed

Phase70 exposed two partial first-action cases:
- two traction sides with different simultaneous failures, where the right-side VFD symptom could obscure a mechanical torque-shaft retention fault;
- a hydraulic guide-vane end-position mismatch caused by a physical foreign object, not merely a sensor or servo issue.

Added two reusable protocols:

1. `dual_drive_independent_branch_and_torque_shaft_retention`
   - Separate each side's command, supply, drive, motor, coupling, gearbox, load and feedback chain.
   - Compare actual speed/current/torque and process output under the same operating condition.
   - Explicitly inspect axial retention, limit blocks/stops, keys, pins, splines and gear engagement.
   - Preserve independent faults until a real shared dependency is evidenced.

2. `hydraulic_actuator_physical_obstruction`
   - Compare command, servo pressure, cylinder stroke, actual position and independent feedback.
   - Preserve a foreign-object/mechanical obstruction branch when commanded movement is blocked.
   - Require approved outage, dewatering, isolation and entry controls; prohibit forcing a jammed actuator.

The applicability matrix and deterministic kernel now require **29** reusable protocols.

## 2. Case-library structural integrity auditor

Added:
- `experience_compiler/case_record_integrity.py`
- `experience_compiler/test_case_record_integrity.py`

The auditor checks symptom/answer table headings, missing IDs, duplicate IDs and identical answer payloads across different case IDs. Identical answers are flagged for manual review rather than automatically assumed to be either an error or a shared root.

### Audit run against the 1,393-case library

- Symptom rows: **1,393**
- Answer rows: **1,393**
- Unique symptom IDs: **1,393**
- Unique answer IDs: **1,393**
- Missing answer IDs: **0**
- Missing symptom IDs: **0**
- Duplicate IDs within either table: **0**
- Identical answer-payload groups requiring review:
  - `C901/C902/C903`: same coal-feeder event represented by multiple symptom fragments.
  - `C905/C906`: same slip-ring fire answer duplicated against two different symptom rows.

The second group is a substantive source-integrity mismatch: C906's symptom is a rotor-ground alarm, while its answer is copied from the C905 slip-ring fire case. C906 is therefore **unscorable** for root-cause accuracy and is excluded from accuracy claims.

## 3. CI verification

Latest code/test commit: `360fc83661cb2f81f8678d63dd3a1cd384de0080`

- Push run `51790608768`: success.
- PR run `51790616562`: success.
- Experience Compiler: **551 passed**.
- Engine Runtime: **123 passed**.
- Total: **674 passed**.

These tests validate the protocol inventory, safety/action guidance and structural case-record auditor. The full-library audit was performed separately against the current 1,393-case Library file. It does not prove the model's physical reasoning accuracy.

## 4. Acceptance

**Not accepted as production Knife.** Phase70's first-action result remains 12 strong / 2 partial / 1 unscorable on one run. The new protocols address the two partials, and the case-library audit prevents one known answer-copy mismatch from being counted as a model error or success. Neither change proves multi-round convergence, repeated independent-session stability or field reliability. The next step remains a fresh answer-hidden holdout and then repeated multi-round replay; Yuanbao is not involved.
