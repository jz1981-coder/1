# Phase66 — Electrical/Process/Drive 15-Case Blind First-Action Reveal and Score

Date: 2026-12-25  
Repository: `jz1981-coder/1`  
Branch: `redesign/knife-diagnostic-strategy-v2`  
Frozen actions: `blind_tests/PHASE66_ELECTRICAL_PROCESS_DRIVE_15_CASES_FROZEN_ACTIONS_2026-12-24.md`

## 1. Integrity and scoring

The first-action plans were committed before answer rows were opened. This is one answer-hidden first-pass run, not repeated independent sessions or multi-round execution.

Scoring:
- **Strong:** first action directly measures or separates the physical boundary that contains the recorded cause, with a useful branch.
- **Partial:** direction is related, but a key discriminating measurement, process condition or failure branch is missing.
- **Weak:** action does not meaningfully test the recorded mechanism.
- **Unscorable:** source does not provide a stable, unique root cause for the presented symptom.

## 2. Reveal and first-action review

| Case | Recorded mechanism/result | Frozen first-action assessment |
|---|---|---|
| C783 | Two concurrent faults: contactor phase loss caused motor phase-loss damage; the jacking-oil pump did not start, leaving excessive turning-gear load. | **Partial.** The action checks contactor/motor supply and turning-gear engagement, but does not explicitly verify jacking-oil pump operation and oil-pressure permissive before interpreting high motor current. |
| C784 | Reduced-voltage starter transition timing to full voltage was set incorrectly. | **Partial.** Startup permissives and motor-ready state are useful, but the action omits direct observation of the reduced-voltage → full-voltage transition command, timer value and contactor sequence. |
| C785 | Motor phase sequence was wrong, reversing rotation so the fluid-coupling oil pump could not supply oil; bearing dry-running damage followed. Coupling shaft alignment was also abnormal. | **Partial.** Input/output speed comparison could expose direction or slip, but the frozen action does not explicitly verify motor phase sequence and actual rotation direction before evaluating coupling/bearing condition. |
| C786 | Two concurrent faults: #2 slewing motor had a B-phase ground fault; #1 hydraulic brake motor coil was open, preventing brake release. | **Partial.** Brake-release state and motor supply are included, but the action lacks an explicit insulation-to-ground check on each motor branch and could miss the second independent fault. |
| C787 | Contactor electromagnetic residual magnetism prevented the armature from fully releasing after coil power was removed. | **Partial.** Command/coil voltage/main-contact state identifies delayed release, but the branch plan assumes input persistence, self-hold or welded contacts and omits residual magnetism/armature-release behavior as a distinct mechanism. |
| C789 | Brake failure mechanically locked the actuator motor; prolonged stall overheated and damaged motor phase-to-phase insulation. | **Partial.** Isolated cable/motor/control-branch testing can reveal winding damage, but it does not explicitly test brake release/mechanical lock as the initiating cause before treating the motor as the primary fault. |
| C790 | One leg of the phase-shifting capacitor was open, causing abnormal actuator closing behavior. | **Partial.** Command/feedback/physical-position capture can localize a control/actuation discrepancy, but it does not include the phase-shifting capacitor and motor phase-shift circuit as a targeted branch. |
| C791 | Compressor-body vibration resonated with the RTD junction-box installation, loosening terminals and intermittently opening the temperature signal. | **Partial.** Independent temperature plus vibration comparison is useful, but the first action should directly inspect/monitor the RTD terminal/junction-box mounting and signal continuity in the vibration window. |
| C792 | Vibration and dust damaged cable insulation; exposed copper contacted the tower body and caused ground leakage; terminal connections were also loose. | **Strong.** Trip timing/current trend followed by isolated cable insulation and segmented wiring inspection directly targets the leakage/ground-fault boundary. |
| C793 | Loose wiring at a contactor auxiliary contact caused local control to work while remote operation failed. | **Strong.** Tracing remote command → PLC input → selector/permissive → output → contactor coil is appropriate; the next branch should inspect the auxiliary-contact terminal when local/remote behavior diverges. |
| C794 | Three process switches (temperature, pressure and level) were wired in series; vibration, operator contact or level fluctuation intermittently opened one node. | **Strong.** Preserving the trip and identifying the first interlock input that changes, while refusing to bypass the loop, directly targets the series permissive chain. |
| C795 | Z-axis screw or moving components were too tight, causing mechanical overload and servo overload alarm. | **Strong.** Current/torque and following-error capture in the alarm window correctly directs a rising-load branch to mechanical drag; a subsequent isolated motor-versus-axis test can localize the tight transmission. |
| C796 | Z-axis ram/gib fit was too tight, causing servo motor overload. | **Strong.** Independent temperature, motor current and vibration comparison captures the overload signature; next round should quantify travel/load and inspect gib clearance rather than replacing the servo. |
| C797 | Z-axis screw transmission had progressive mechanical overload across travel; torque increased toward the upper tool-change position. | **Partial.** Capturing ATC sequence and command/actual position is useful, but the action omits a position-indexed motor-current/torque trace across the full Z travel, which is the key discriminator for progressive mechanical binding. |
| C799 | Encoder cable inline connector was loosened by contact with the dust-collection corrugated hose, causing position-detection alarm. | **Strong.** Encoder feedback/reference/physical-position comparison is the right first split; if feedback is intermittent, inspect the entire moving cable route and connector retention, not only the encoder body. |

### First-action tally

- Strong: **5/15**
- Partial: **10/15**
- Weak: **0/15**
- Unscorable: **0/15**

This result is **not accepted**. No case was scored strong merely because its broad equipment family matched. Several partials expose missing mechanism-specific branches, especially concurrent faults, starter transition timing, motor brake/phase sequence, contactor release physics, actuator phase-shift circuits and position-indexed mechanical load.

## 3. Engineering gaps to address

1. **Concurrent-fault discipline:** startup diagnosis must separately verify all enabling auxiliaries (e.g. jacking oil) and all motor branches; one confirmed fault must not terminate the search.
2. **Starter sequence physics:** reduced-voltage starters need direct timing/state capture across transition, not generic permissive checks.
3. **Rotation and coupling chain:** explicitly verify phase sequence and actual rotation direction before interpreting coupling lubrication, bearing temperature or vibration.
4. **Brake/contactor release physics:** distinguish command withdrawal, coil de-energization, residual magnetism, armature release, brake coil integrity and actual mechanical brake release.
5. **Actuator capacitor/motor circuit:** phase-shifting capacitor and motor winding branches must be explicit when AC actuator travel is asymmetric or direction-dependent.
6. **Vibration-induced instrumentation faults:** correlate signal continuity with vibration at the actual terminal/junction box and its mounting, not only compare process temperature.
7. **Travel-indexed mechanical load:** when overload depends on axis position, compare current/torque against position over the complete travel; a single-point load reading is inadequate.

## 4. Acceptance decision

**Knife is not yet accepted for internal diagnostic validation.** Phase66 demonstrates that the protocol-applicability matrix and generic physical scan do not yet force sufficiently discriminating action branches. The 17-protocol applicability gate is a structural safeguard, not evidence that the model has selected the right physical test.

The next phase must convert the seven gaps above into reusable decision protocols and validators, then run a new answer-hidden holdout set. The Phase66 cases are now answer-exposed and must not be reused as blind holdout.
