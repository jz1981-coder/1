# Phase 6 Knife self-test — answer review C521–C525
Date: 2026-12-19
Prediction artifact: `blind_tests/PHASE6_KNIFE_PREDICTIONS_C521-C525_2026-12-19.md`
Prediction commit: `dd159795c9aff1d4d9967144bd1e92fc1dabcb52`
Predictions were committed before answer lookup.

## Case-by-case scoring

### C521 — WC67Y-63/2500 press brake intermittently will not descend
**Answer:** Valve 11 spool sticks, so pilot-operated check valve 15 sometimes fails to open and sometimes opens. Inspection identified valve sticking and system contamination. The hydraulic system was modified, the valve group simplified, filtration improved, and operation restored.

- Case type: **incident_confirmed** (specific model, observed intermittent fault, teardown finding, corrective intervention and restoration).
- Exact root cause: **no**. The prediction did not name spool sticking or hydraulic contamination as the specific cause.
- Causal family: **partial**. It included valve actuation/spool failure and downstream hydraulic movement, but the primary action stopped at confirming coil energization.
- First action: **partial**. The coil boundary can split control-command absence from downstream failure, but if energized it must immediately test whether the valve actually shifts / pilot pressure is passed. The selected action did not localize the first hydraulic divergence.
- Method execution: **unverified**. K04 boundary logic was applied generically; no retrieved mentor atom and independent action delta were shown.
- Main miss: treating electrical energization as sufficient coverage of a hydraulic directional valve. Coil voltage does not prove spool movement or pilot check opening.

### C522 — press-brake cylinder/slide connection looseness
**Answer:** The cylinder-to-slide connection nut is loose, destabilizing position reference and angle repeatability; retightening the connection nut resolved the stated problem.

- Case type: **incident_confirmed** (specific mechanical fault and repair action recorded).
- Exact root cause: **partial, not an exact hit**. The prediction identified the correct cylinder/slide connection interface and asked to inspect its play, but did not name the specific loose connection nut.
- Causal family: **hit**.
- First action: **strong**. It targeted the explicitly stated mechanical force/motion interface rather than changing compensation or parameters.
- Method execution: **partially evidenced** as mechanical force-transfer reasoning, but no real retrieved source atom/action-ablation evidence. Do not claim verified mentor-method contribution.

### C523 — EP300 press-brake backgauge X-axis cannot home, servo error
**Answer:** Incorrect machine parameter settings cause the “X-axis servo error”; contactor 6K1 does not close and the servo brake cannot release. The source checks 24V first, then 6K1/contact/brake, motor, encoder and drive parameters; correcting the machine parameters restored movement. No parameter number is provided.

- Case type: **incident_confirmed** (specific controller/axis symptom, diagnostic path, corrective parameter handling and restoration).
- Exact root cause: **miss**. The prediction did not elevate configuration/parameter mismatch as a competitive mechanism.
- Causal family: **partial**. It included servo enable/drive permission, but not the configuration condition that prevents 6K1 closure and brake release.
- First action: **partial-to-weak**. Manual-JOG contrast is a useful mode discriminator, but it can only reveal that the common motion chain is blocked; it does not distinguish parameter-driven contactor permission from a physical drive/feedback fault. A better first boundary is the 6K1 coil command/actual contactor state with 24V supply validity, then parameter/PMC permission if command is absent.
- Main miss: failure to include configuration/parameter state in the servo readiness chain; the alarm label was treated too narrowly as a drive/axis fault.

### C524 — bending angle inaccurate
**Answer:** The source gives a list of possible investigation items: programming, slide connection looseness, grating-scale fault, material changes, etc.; it gives no single confirmed incident cause or closed repair outcome.

- Case type: **generic_troubleshooting**.
- Prediction: **correctly abstained** from claiming one root cause.
- Exact-root-cause score: **unscorable**.
- Note: this is not an incident-level failure of Knife.

### C525 — center of a press-brake bend opens more than the ends
**Answer:** The source explicitly describes an analysis method and says the actual cause must be distinguished by measurement: possible hydraulic air, cylinder seal leakage, encoder offset, bed wear or non-levelness. It proposes measuring the two ends and center with dial indicators under 80% target tonnage, then examining wave-shaped deviation and stroke variation. No final single cause is provided.

- Case type: **diagnostic_case_unresolved** (concrete spatial fault pattern and a proposed measurement protocol, but no measured outcome or confirmed root cause).
- Prediction: **partial**. It correctly withheld a unique root cause and identified center-to-end geometry / deflection as the discriminating dimension, but omitted the specific loaded measurement protocol and 80% target-tonnage condition.
- Exact-root-cause score: **unscorable**; diagnostic-plan quality is scoreable.
- Required distinction: this is neither a confirmed incident nor merely generic explanatory prose. It is an unresolved diagnostic case/method.

## Summary
| Measure | Result |
|---|---:|
| Entries reviewed | 5 |
| Confirmed incidents | 3 (C521–C523) |
| Diagnostic case unresolved | 1 (C525) |
| Generic troubleshooting | 1 (C524) |
| Strict exact root-cause hits | 0/3 confirmed incidents |
| Causal-family / interface coverage | 1 full (C522 interface), 2 partial |
| First-action quality | 1 strong, 3 partial/weak across incident/diagnostic entries, 1 correct abstention |
| Diagnostic-plan quality C525 | partial |

This small set is not a stable performance estimate. It confirms that choosing a plausible first boundary is not enough; the named interface match in C522 is not a strict exact-cause hit because the failed fastening element was not named: Knife must test the physical action of the element, not infer action from its electrical command, and must include parameters/configuration as a cause of permission/sequence state.

## Generalizable corrections required
1. For hydraulic/pneumatic solenoid valves, distinguish coil energization from actual spool shift and downstream pilot/working-port pressure; select a same-event discriminator at the first accessible boundary.
2. For servo-axis alarms and homing failures, include machine/drive parameters, PMC permission, 24V control power, contactor closure, brake release, drive-ready, feedback and mechanical load as a serial readiness chain. Do not stop at the “servo error” label.
3. Add `diagnostic_case_unresolved` as a source/case validity type: it can be scored for diagnostic-plan quality and mechanism coverage but not for exact-root-cause hits.
4. Keep incident source genre distinct from incident evidence and link/cluster duplicate rows where the answer says “same as” another case.

No claim of stable Knife capability is made.
