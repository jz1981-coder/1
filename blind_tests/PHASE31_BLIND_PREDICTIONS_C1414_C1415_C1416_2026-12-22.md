# Phase 31 — frozen blind predictions C1414–C1416

Date: 2026-12-22
Branch: redesign/knife-diagnostic-strategy-v2
Prediction freeze: committed before opening the answer table.

## C1414 — THK46100 horizontal machining center, FANUC 0-MC, alarm 339 at startup
### Input available
After installation checks, power-up produced an alarm on the CRT; the source record says troubleshooting focused on alarm 339. The symptom index does not provide the full alarm text, affected axis, diagnostic bits, or electrical measurements.

### Frozen hypotheses
1. **Controller/servo readiness or feedback initialization condition** (leading, low confidence): because the event is at startup, the first boundary is whether the controller sees the expected axis/feedback/drive-ready state. Prediction: diagnostic status identifies a specific missing/invalid ready, feedback or reference condition at initialization.
2. **Power/control supply or connection issue** (competing): a supply or connector issue may prevent one subsystem from initializing. Prediction: measured supply/ready status at the affected module differs from nominal during startup.
3. **Configuration/parameter mismatch** (competing): if electrical readiness and physical connections are valid, compare the configured machine/axis data with the installed hardware and approved backup.

### Best first action
Record the exact 339 alarm text and diagnostic/status page at power-up before resets; identify which ready/feedback/configuration condition is absent. Avoid changing parameters or replacing boards without the diagnostic boundary.

### Conditional paths
- If a specific ready or feedback input is absent: trace that signal's source, connector and supply under startup conditions.
- If all physical ready/feedback signals are present but controller interpretation is inconsistent: verify approved configuration/parameter backup and installed hardware match.
- If module supply/ready drops: compare upstream and module input during startup and trace the intervening feed/return.

## C1415 — TH42160C gantry machining center, spindle encoder zero-marker alarm during speed changes
### Input available
Initially intermittent during spindle gear/high-low speed changes and temporarily cleared after restart; later it became repeatable whenever spindle speed changed. Machine could no longer process normally.

### Frozen hypotheses
1. **Spindle encoder index/zero-marker signal integrity fault** (leading): speed/gear transitions change vibration, cable movement or signal conditions; a marginal index channel, connector or encoder can fail specifically during transition. Prediction: encoder zero-marker signal or diagnostic count becomes missing/noisy at speed change while other feedback may remain present.
2. **Encoder coupling/mechanical phase or mounting issue** (competing): speed/gear transition may alter mechanical loading or relative movement. Prediction: index timing/phase changes with spindle state, and inspection of coupling/mounting reveals movement or looseness.
3. **Encoder supply, cable or electrical interference** (competing): transition-related switching/noise or a marginal supply/cable may corrupt the signal. Prediction: supply or waveform quality changes with gear/speed switching; fault may correlate with cable routing/connector condition.

### Best first action
Capture spindle encoder diagnostic status at the exact gear/speed transition and compare before/during/after the change; determine whether the missing item is specifically the zero marker, all encoder feedback, or the encoder supply. Do not replace the encoder before separating signal, supply/cable and mechanical index paths.

### Conditional paths
- If only the zero-marker channel drops while other feedback remains: inspect index channel, encoder connector/cable and encoder/mounting alignment.
- If all feedback or encoder supply drops: trace supply/return and cable/connector path; test for transition-correlated interference.
- If electrical signals remain valid but index phase shifts: inspect encoder coupling, mounting and mechanical reference.

## C1416 — five-axis gantry machining center, multiple EMI-related alarms; SP1 encoder alarm after five-axis-head replacement
### Input available
The machine had recurring varied alarms attributed to electromagnetic interference. After replacing the five-axis head, SP1 encoder alarm occurred with high probability. No wiring, grounding, shielding, cable-routing, signal waveform or alarm chronology details are supplied.

### Frozen hypotheses
1. **Head/axis encoder signal path is susceptible to EMI or has a connection/shielding defect** (leading): the high correlation with head replacement raises the probability of a disturbed connector, shield termination, cable route or bonding path. Prediction: SP1 encoder signal quality or alarm frequency changes with head cable/connector/shield/bonding condition, and may correlate with nearby power switching or axis motion.
2. **Encoder or head-side feedback hardware fault** (competing): if supply, shielding and routing are verified, the head-side encoder or interface may be defective/incompatible. Prediction: fault follows the encoder/head assembly under an approved controlled substitution, while machine-side cabling remains stable.
3. **Shared grounding/bonding or common interference source** (competing): varied alarms across subsystems suggest a broader EMC/common-reference issue. Prediction: multiple signal channels show correlated disturbance during the same switching/motion event.

### Best first action
Compare the SP1 encoder alarm timing with head movement and power switching, then inspect the changed head-side feedback connector, cable routing, shield termination and bonding against the approved machine arrangement. Preserve the pre/post-replacement configuration for comparison; do not assume the encoder itself is bad.

### Conditional paths
- If disturbance is localized to SP1 and follows the head-side cable/connector: isolate that feedback segment and verify shield/connector integrity.
- If multiple unrelated channels disturb together: investigate common bonding/ground reference and shared interference source.
- If cable, supply and EMC checks are stable: verify encoder/head hardware and interface compatibility through an approved substitution test.

## Frozen test rules
- Do not claim an exact root cause from the symptom-only packet.
- Distinguish a first discriminator from a repair.
- Preserve competing causal chains until a test result separates them.
- No case-specific terminal numbers, parameter values, or answer-derived details are used.
- This is one reasoning pass, not a repeated-session stability test or target-model execution.
