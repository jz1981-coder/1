# Phase 30 — frozen predictions before answer lookup

Date: 2026-12-22
Branch: redesign/knife-diagnostic-strategy-v2
Status: predictions frozen; answer table not consulted for these cases before this commit.

## Test boundary
These are symptom-only predictions from the case index. They are not target-model execution, repeated independent sessions, or proof of stable root-cause accuracy. Case-source detail is limited; where the symptom does not identify a unique mechanism, competing chains are retained.

## C1410 — FANUC 0i Mate TD, intermittent 449 alarm
### Observed input
A slant-bed CNC lathe with FANUC 0i Mate TD reports an intermittent 449 alarm. No trigger window, affected axis, power state, alarm history, or measurements are supplied.

### Frozen causal hypotheses
1. **Shared 24 V control supply instability** (leading, low-to-moderate confidence): an intermittent supply or return disturbance may destabilize control/servo readiness and generate a system alarm. Prediction: during the event, 24 V at the supply output and at the loaded control/drive entry will sag or fluctuate, or the supply's status indication will change.
2. **Local axis/servo power or feedback fault** (competing): if the alarm is axis-specific and the shared 24 V rail remains stable through the event, a local drive/feedback branch becomes more plausible.
3. **External load/short on a switched 24 V branch** (competing): event correlation with a relay/contactor or switched load may reveal a branch-triggered disturbance.

### Best first action
Capture the exact alarm text/subcode and event timestamp, then observe the 24 V supply status and measure the 24 V rail at accessible supply and control-entry test points during the fault window, by qualified personnel. Do not replace the power supply based only on the alarm title.

### Conditional next paths
- If the 24 V rail dips at the source and downstream together: inspect supply loading, input feed and common return under the event; isolate only authorized branches.
- If source 24 V stays stable but a downstream entry dips: trace the intervening fuse, connector, relay contact and return path.
- If both remain stable: deprioritize the shared 24 V hypothesis and obtain axis/drive diagnostic details; test the implicated local servo/feedback path.

## C1411 — FANUC 0i-MF, fourth axis FSSB software configuration alarm after a period of normal use
### Observed input
A fourth axis had operated normally for some time, then SV1067 “FSSB: configuration error (software)” appeared. No recent parameter edits, hardware changes, cable disturbance, or exact FSSB topology are supplied.

### Frozen causal hypotheses
1. **Configured FSSB topology/axis assignment no longer matches the actual chain** (leading): a software configuration, axis assignment, or stored topology mismatch can prevent the controller from recognizing the fourth-axis chain. Prediction: the diagnostic/configuration view will show a missing, duplicated, misordered or inconsistent FSSB node/axis assignment.
2. **Intermittent physical FSSB link or node availability** (competing): a marginal optical link, connector or powered node may cause the controller to see a topology inconsistent with the configured chain. Prediction: node/link status changes with connector disturbance, power cycling or cable/connector substitution, while configuration data remains unchanged.
3. **Fourth-axis drive/option hardware or compatibility issue** (competing): if the configured topology and physical link are verified, inspect drive/option recognition and compatibility.

### Best first action
Read and record the controller's FSSB configuration/diagnostic screen and compare the configured node order, axis assignment and detected nodes with the machine's actually installed fourth-axis chain. Do not begin by replacing the fourth-axis drive or changing parameters blindly.

### Conditional next paths
- If configuration and detected topology disagree: verify the machine's approved axis/node configuration and recent backup/change history before correcting configuration.
- If configuration is consistent but a node/link is absent or intermittent: inspect the physical optical path, connectors and node power in the affected segment.
- If both topology and link are stable: verify fourth-axis drive/option recognition and supported configuration/version.

## C1412 — FANUC 0 system, simultaneous 400 overload and 414 X-axis servo alarm
### Observed input
A machining center reports a 400 overload alarm and a 414 X-axis servo-system abnormal alarm. No axis motion state, load history, servo diagnostic values, mechanical inspection, or alarm sequence is supplied.

### Frozen causal hypotheses
1. **X-axis mechanical load/binding causing servo overload** (leading, low confidence): increased friction or a jam can raise servo load and produce an overload-related alarm. Prediction: load/current or following error rises during X movement and may correlate with position/direction; safe decoupled inspection, if warranted, distinguishes mechanical resistance.
2. **X-axis motor/drive/feedback electrical fault** (competing): a motor winding/insulation, drive power stage, feedback cable or encoder fault may cause servo abnormality independent of mechanical load. Prediction: drive diagnostics or qualified electrical tests show an abnormality even when mechanical load is not the dominant factor.
3. **Shared supply/control disturbance** (competing): if other axes or control functions are also affected, shared power/ready status may be upstream.

### Best first action
Before resetting repeatedly, capture the exact alarm sequence and X-axis servo diagnostic values at the event (load meter, following error, drive status and any available motor/drive alarm detail). Establish whether the fault appears at standstill, on enable, or only during a particular movement. This separates static electrical/drive faults from motion/load-dependent faults at low intrusion.

### Conditional next paths
- If abnormality exists at enable/standstill: investigate drive, feedback and motor electrical path before mechanical disassembly.
- If values rise only during movement and vary by position/direction: check the corresponding mechanical transmission/guide load and verify with a safe, approved isolation test.
- If multiple axes/shared ready states fail together: trace common supply and control-enable conditions before treating X as an isolated fault.

## Frozen limitations
- Exact root cause is not claimed for any case from symptom-only input.
- Each first action is a discriminator, not a repair instruction.
- The conditional paths are hypotheses to be checked against Engine-owned facts and site safety/access constraints.
- No answer-specific pointer, terminal number, parameter value or presumed machine topology has been added.
