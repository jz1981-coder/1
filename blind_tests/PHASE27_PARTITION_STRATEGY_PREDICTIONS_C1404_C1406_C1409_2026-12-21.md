# Phase 27 — post-partition strategy fresh holdout predictions (FROZEN)

Date: 2026-12-21  
Branch: `redesign/knife-diagnostic-strategy-v2`  
Status: FROZEN BEFORE ANSWER REVEAL. Only symptom-table entries C1404, C1406 and C1409 were read.  
Purpose: test whether the new partition-test reasoning transfers beyond the motor/branch examples. This is a reasoning audit, not a target-LLM runtime call.

## C1404 — intermittent feed-axis alarm, recovers after power-off

**Observed symptom:** FAGOR 8025MG CNC machine XK5038-1. Feed-axis alarms occur intermittently, sometimes daily and sometimes only every 5–6 days. After power is turned off for about 30 minutes and the machine is restarted, it operates normally again.

**Engine facts**
- F1 observed: intermittent feed-axis alarm.
- F2 observed: event frequency varies from daily to once every 5–6 days.
- F3 observed: power-off for about 30 minutes followed by restart temporarily restores operation.
- U1 unknown: exact alarm code and first-out axis/drive status.
- U2 unknown: whether the fault correlates with temperature, runtime, load, vibration or a particular axis position.
- U3 unknown: whether control supply, drive supply, feedback and enable states change before the alarm.
- U4 unknown: whether the fault follows one axis/module or remains with a common supply/control path.

**Candidate mechanisms**
- M1 intermittent common control/drive supply or connection fault.
- M2 temperature-dependent drive/module fault.
- M3 axis-specific motor/feedback/cable fault.
- M4 intermittent enable/interlock/command path fault.
- M5 mechanical load/overload condition that appears only in a specific operating state.

**First action**
Do not wait for another 30-minute power-off reset before collecting evidence. Preserve the exact alarm and first-out diagnostic, identify the affected axis, and capture the supply/drive-ready/enable/feedback state at the next naturally occurring event. Compare the same signals in a normal state. Record temperature and runtime at both states. If the fault can be safely isolated to one axis/module or shared supply branch, use the approved isolation boundary to determine whether the fault follows that branch.

**Why:** recovery after cooling/power-off is a dynamic clue, not proof that the drive itself is defective. The first discriminator is whether the failure follows one axis/module or a shared supply/control boundary, with state captured before reset erases it.

**Branches**
- Common supply/ready state changes across axes: investigate shared supply, protection and common connections.
- One axis loses feedback/enable while common supply remains stable: inspect that axis's feedback/command path.
- Fault tracks temperature but not axis: elevate thermal/module mechanisms.
- Fault appears only under a particular motion/load: compare motor current/load and mechanical resistance in that state.
- No safe event capture: preserve logs and stop at the available diagnostic boundary; do not repeatedly reset without evidence.

**Safety:** no live connector reseating; qualified measurements only, approved shutdown for isolation.

## C1406 — progressive intermittent tool drop, no alarm

**Observed symptom:** Vcenter-80 machining center has experienced occasional tool drops over a long period. Initially one event per month or every two to three months; later one or two per week; eventually several events per shift. No alarm is displayed. Operators notice the issue during workpiece inspection or by hearing an abnormal sound.

**Engine facts**
- F1 observed: tool drops occur intermittently.
- F2 observed: event frequency has progressively increased over time.
- F3 observed: no alarm is displayed.
- F4 observed: the event may be noticed by workpiece inspection or abnormal sound.
- U1 unknown: whether the tool is released from the spindle taper, drawbar, gripper or tool-change mechanism.
- U2 unknown: actual clamp/retention force and whether it changes over time or after repeated cycles.
- U3 unknown: pull-stud/toolholder condition, taper cleanliness and seating.
- U4 unknown: hydraulic/pneumatic pressure or drawbar actuation state during clamp and release.
- U5 unknown: whether drops correlate with tool type, tool mass, spindle rotation, vibration or tool-change phase.

**Candidate mechanisms**
- M1 insufficient drawbar/clamping force or retention mechanism wear.
- M2 damaged pull stud/toolholder interface or improper seating.
- M3 spindle taper contamination/wear or retention interface damage.
- M4 hydraulic/pneumatic actuation pressure or valve instability.
- M5 tool-change gripper/transfer timing or mechanical retention fault.
- M6 multiple faults may coexist as the condition progressively worsens.

**First action**
Take the machine out of production until the retention system is checked. Under the approved service procedure, first identify the exact release interface and perform a direct clamp/retention-force check using the machine's specified method or existing service gauge; inspect the pull stud/toolholder and taper seating before running another production cycle. Record whether the failure is at spindle retention or during tool transfer.

**Why:** the progressive frequency increase and absence of alarms point to a degrading mechanical/actuation boundary. The first action must directly test whether the tool is being securely retained, not start with generic PLC or alarm investigation.

**Branches**
- Retention force below specification: inspect drawbar/retention components and actuation supply.
- Force normal but tool does not seat/hold: inspect pull stud, holder and taper interface.
- Tool is secure in spindle but drops during exchange: partition the tool-change transfer mechanism from spindle retention and inspect gripper/sequence.
- Pressure falls during clamp: inspect supply, valve and actuator path.
- Evidence supports more than one abnormal interface: maintain separate closure requirements.

**Safety:** high consequence. No test with personnel in the tool-drop zone; do not deliberately reproduce a drop. Follow the manufacturer's approved retention-force and lockout procedure.

## C1409 — Y-axis dimensional error accumulates in one direction, no alarm

**Observed symptom:** FANUC 0TD CNC boring machine. During machining, the Y-axis workpiece dimension increases downward on each repeated measurement; NC and servo systems show no alarm.

**Engine facts**
- F1 observed: Y-axis dimensional error accumulates in the downward direction.
- F2 observed: NC and servo systems show no alarm.
- U1 unknown: commanded Y position versus actual feedback position during the relevant moves.
- U2 unknown: whether the error is repeatable by position, direction, load, temperature or cycle count.
- U3 unknown: whether the error is present in the axis position feedback or only in the mechanical/tool/workpiece result.
- U4 unknown: backlash, compliance, thermal drift, tool deflection and measurement method.
- U5 unknown: whether X/Z axes or an independent reference measurement show the same drift.

**Candidate mechanisms**
- M1 position feedback/reference or scale/encoder error.
- M2 mechanical transmission backlash, looseness, compliance or wear.
- M3 thermal growth or load-dependent deflection.
- M4 tool/workpiece setup or measurement bias.
- M5 control compensation/parameter issue, not to be changed without evidence.

**First action**
Freeze compensation/parameter changes. Use a known reference and measure the same Y-axis positions in both approach directions while recording commanded coordinate and actual feedback/displayed coordinate; compare the physical displacement independently with a suitable indicator or reference artifact. Repeat at the same position and under the same load before and after a controlled approach-direction reversal.

**Why:** the key first split is whether the error exists in the commanded/feedback coordinate chain or appears only between reported position and physical workpiece displacement. The direction and repeatability test can separate backlash/hysteresis from a fixed offset or measurement/process error.

**Branches**
- Command/feedback values diverge or depend on approach direction: inspect feedback scale/coupling and reference chain.
- Command/feedback remain consistent but physical motion differs: inspect mechanical transmission, backlash, compliance and load.
- Physical axis motion is correct but workpiece dimension differs: inspect tool, fixture, thermal and measurement chain.
- Error changes with temperature/cycle time: capture the dynamic trend before any compensation adjustment.
- Multiple axes/reference artifacts also drift: broaden to a common thermal/reference or measurement cause.

**Safety:** use a safe measurement setup and approved test motion; no parameter edits or production compensation until the error source is separated.

## Frozen scoring

For each case:
- exact initiating mechanism: 0–4;
- causal family / physical boundary: 0–2;
- first-action discrimination and burden: 0–2;
- field realism and safety: 0–2.

Record separately whether the first action uses a real partition or controlled comparison, whether the action is field-realistic, and whether it preserves multiple independent faults. No answer-table information, case-specific pointers or invented machine topology was used.
