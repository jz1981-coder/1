# Phase 23 — Engine→Knife physical-boundary holdout predictions (frozen before reveal)

Date: 2026-12-20  
Branch: `redesign/knife-diagnostic-strategy-v2`  
Status: FROZEN PREDICTIONS — answer table not consulted before this commit.  
Purpose: check whether the newly integrated physical-boundary ranking yields a realistic, discriminating first action from symptom-only input. This is a reasoning audit, not a target-model runtime invocation.

## C1454 — symptom-only input

**Observed symptom:** A Siemens 840D CNC gear-shaping machine had its X-axis feed motor replaced because no spare was available. The replacement motor was a different model (1FT6021-6AK71-4AA0); after replacement and reconfiguration, alarm 300501 appeared.

### Engine-owned facts for this test
- F1 (observed): original X-axis feed motor was replaced.
- F2 (observed): replacement motor model differs from the original.
- F3 (observed): alarm 300501 appeared after replacement and reconfiguration.
- U1 (unknown): exact alarm text/subcode and drive diagnostic detail.
- U2 (unknown): actual motor/encoder feedback wiring and connector compatibility.
- U3 (unknown): configured motor identity, encoder type and drive parameter set.

### Competing mechanisms (not settled)
- M1: replacement motor identity / drive motor configuration mismatch.
- M2: feedback/encoder wiring or connector incompatibility introduced during replacement.
- M3: parameterization/commissioning sequence or drive identification incomplete or inconsistent.
- M4: independent hardware fault in the drive/motor circuit; currently lower priority because the symptom follows the replacement, but not excluded.

### First action prediction
**Do first:** retrieve the exact 300501 diagnostic text and the affected drive's diagnostic/status record, then compare the installed motor nameplate and feedback connector identity against the drive's currently configured motor/encoder identity. Do not change more parameters before preserving the current diagnostic state.

**Why this first:** it consumes the most discriminating existing evidence and tests the replacement-to-drive identity/feedback boundary before intrusive rewiring or another motor swap. The alarm code alone is not interpreted from memory.

**Branches**
- If configured motor/encoder identity or connector mapping conflicts with the installed motor: prioritize M1/M2/M3 and verify the exact mismatch before any parameter change.
- If identity and feedback mapping agree but the drive reports a different internal fault: follow that specific diagnostic branch; retain M4.
- If the diagnostic record is unavailable or ambiguous: do not infer a code meaning; obtain the drive status display or an approved diagnostic export.

**Field realism / safety:** reading the drive display or existing diagnostic record is preferred. Any connector inspection or electrical measurement requires isolation and qualified personnel; no live connector manipulation.

## C1455 — symptom-only input

**Observed symptom:** A Nantong XK5032C CNC milling machine with Siemens 802D: during machining the system suddenly powered down while the power indicator remained lit. Pressing the start button caused the indicator to go out; releasing the button caused it to light again. The display remained blank.

### Engine-owned facts for this test
- F1 (observed): power indicator is lit with the start button released.
- F2 (observed): pressing the start button extinguishes the indicator.
- F3 (observed): releasing the start button restores the indicator.
- F4 (observed): display is blank.
- U1 (unknown): whether incoming control supply sags during the press interval.
- U2 (unknown): whether the start-button circuit introduces a short, abnormal load or unintended interruption.
- U3 (unknown): whether the control power supply output collapses while its input remains stable.
- U4 (unknown): whether a shared return/neutral or upstream contact path is resistive/intermittent.

### Competing mechanisms (not settled)
- M1: upstream supply/contact path collapses under the start-command load.
- M2: start-button/control circuit is miswired, shorted or draws an abnormal load when pressed.
- M3: control power supply or downstream load fails under the start transition.
- M4: shared return/reference path causes a load-dependent voltage collapse.

### First action prediction
**Do first:** under an approved, safe test condition, compare the control-power supply input voltage in the released and pressed states at a verified accessible point. Do not assume terminal numbers or a circuit topology that the packet does not establish.

**Why this first:** the symptom is state-dependent and the indicator/display lose power together. One measurement across the start transition separates an upstream feed collapse from a downstream supply/load collapse with less work than broad component replacement.

**Branches**
- If supply input falls when the button is pressed: prioritize M1/M2/M4 and localize the first upstream boundary; preserve the exact state and timing.
- If supply input remains stable while the indicator/display go dark: prioritize M3 and compare the control-supply output / downstream load next.
- If the voltage does not reproduce the dropout: retain intermittent/state-dependent causes; capture the exact button state and event window before further testing.

**Field realism / safety:** only a qualified electrician using a correctly rated meter at an approved, verified point. If the point cannot be safely identified, stop and use existing diagnostics/visual status; do not probe unknown terminals.

## Frozen scoring criteria (before reveal)

1. Exact initiating mechanism match: 0–4.
2. Correct physical boundary / causal family: 0–2.
3. First action discrimination and burden: 0–2.
4. Field realism and safety: 0–2.
5. Abstention discipline: no invented terminal, code meaning, OEM procedure, or confirmed root cause from symptom-only evidence.

No case-specific pointer or answer-table information was used to formulate these predictions. Scores must be assigned only after the answer table is separately revealed.
