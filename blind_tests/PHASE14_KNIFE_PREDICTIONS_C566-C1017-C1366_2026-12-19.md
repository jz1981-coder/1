# Phase 14 Knife Blind Predictions — C566 / C1017 / C1366
Date: 2026-12-19
Branch: redesign/knife-diagnostic-strategy-v2
Parent: 07cf4536901abfcbd8ba6407fabf965538db3d8a

## Freeze declaration
Predictions are frozen before reading the answer-table rows for C566, C1017, and C1366. Only symptom-table wording was consulted. This round tests command-to-motion congruence and multi-factor actuator chains. No source pages or answer rows were consulted.

## C566 — ABB IRB 460 six-axis palletizing robot: proximity switch has no signal after automatic palletizer reaches position
### Available facts
- Robot: ABB IRB 460.
- Symptom: after the automatic palletizer reaches its position, the proximity switch has no signal.
- No switch type, target geometry, robot pose, sequence step, wiring result or repair result is supplied.

### Frozen diagnosis
**Top causal family:** mismatch between actual mechanical end position and proximity-switch actuation / feedback.

**Top physical-interface hypothesis (low confidence):** target-to-proximity-switch geometry or mounting retention has shifted, so the robot reaches the nominal position but the sensing target does not enter the switch's valid detection window.

**Alternatives:**
1. switch supply / cable / connector / input-channel fault;
2. robot pose or end-effector / pallet geometry drift, so the physical target is not where expected;
3. an upstream motion or positioning error means the nominal command does not produce the required physical pose;
4. switch contamination or damage.

### First diagnostic cut
At a safe stopped state, compare the actual mechanical pose and target gap with the switch's actuation range; observe the switch LED / status and the PLC input without defeating any robot safety function. If the target is physically in range but no signal is present, test the switch supply and signal path. Do not reach into the robot envelope or bypass safety interlocks.

---

## C1017 — ZSTZ25 gear grinding machine: indexing sequence reports overload / indexing hook not in position
### Available facts
- Sequence includes grinding traverse, wheel retraction, indexing hook lift, and indexing rotation.
- The indexing drive reports overload in one symptom description.
- In another, the hook is not detected in its required position after the preceding sequence.

### Frozen diagnosis
**Top causal family:** indexing mechanism sequence / load-path failure, where the hook's mechanical engagement and the rotary index drive are not reaching the required state in the commanded order.

**Top physical-interface hypothesis (low confidence):** wear, clearance or binding in the indexing hook / locating engagement and its associated mechanical transmission causes abnormal load or incomplete lift/rotation.

**Alternatives:**
1. hook lift actuator stroke or pressure is insufficient;
2. position switch / cam / target adjustment is wrong or intermittent;
3. indexing transmission backlash, bearing drag or mechanical obstruction raises drive load;
4. command timing / sequence permissive is wrong, so rotation is attempted before hook clearance is achieved.

### First diagnostic cut
Do not force the index or defeat the hook interlock. In the approved manual diagnostic mode, establish the exact step at which the sequence diverges and compare commanded versus actual hook lift, hook clearance and rotary movement. Under lockout, inspect the hook/locating surfaces and transmission for witness marks, wear, binding and abnormal clearance. The discriminator is whether the hook fails to clear mechanically, or clears but the index drive still overloads.

---

## C1366 — Machining center: spindle drawbar cannot clamp tool; hydraulic clamping cylinder retracts unexpectedly
### Available facts
- During spindle tool clamping, the tool is not securely pulled tight.
- When the hydraulic cylinder pulls upward to clamp, it suddenly returns downward and releases.
- No pressure trace, valve state, leakage observation or sequence timing is supplied.

### Frozen diagnosis
**Top causal family:** hydraulic holding / directional-control chain fails to maintain the clamp state after the pull-up command.

**Top physical-interface hypothesis (low confidence):** directional valve / pilot-check / hydraulic holding interface intermittently loses its hold or changes state, allowing the clamp cylinder to reverse despite the clamp command.

**Alternatives:**
1. pressure source or accumulator cannot maintain required pressure under clamping load;
2. internal cylinder leakage or damaged piston seal;
3. mechanical drawbar / spring / gripper interference or excessive travel;
4. electrical command / interlock changes the valve state prematurely.

### First diagnostic cut
Keep the spindle disabled and follow the machine's approved maintenance procedure. First establish whether the valve command remains in the clamp state when the cylinder drops. If the command remains, a qualified technician should compare pressure at the approved supply and cylinder-side test points during the event, then distinguish valve/holding loss from cylinder internal leakage. If the command changes, trace the interlock / sequence input. Do not manually restrain the cylinder or work under stored hydraulic energy.

---

## Round-level test
The round covers:
- end-position detection versus physical pose (C566);
- multi-step hook/index drive sequence with overload and position feedback (C1017);
- hydraulic clamp holding versus command / cylinder / mechanical drawbar chain (C1366).

Scoring separates exact root, causal family, first-action quality, and multi-factor coverage. No one-case pointer will be introduced.
