# Phase 29 — blind causal-graph and multi-round action predictions

Date: 2026-12-21  
Status: frozen before consulting answer-table rows.  
Selection source: symptom index only. Cases C1432, C1434, C1438.

## Evaluation rule
For each case, distinguish:
1. observed symptom from inferred physical state;
2. causal chain (initiating fault → affected interface/resource → observed symptom);
3. alternative mechanisms and discriminating predictions;
4. first field-realistic action;
5. conditional follow-up based on the result.
No case-specific answer pointers are permitted. Do not invent component locations, terminal numbers, thresholds, or undocumented machine topology.

---

## C1432 — FANUC 0i; automatic cycle intermittently pauses, more often after Z-axis movement; no alarm; resumes after tens of seconds or remains stalled

### Observed facts
- Automatic machining sequence intermittently stops advancing.
- It is more frequent after Z-axis movement.
- No alarm is displayed.
- It may resume after a delay of tens of seconds, but not reliably.
- The symptom is correlated with a preceding Z-axis movement, but that does not prove Z-axis hardware is faulty.

### Causal graph hypotheses
A. **Sequence interlock/ready condition is intermittently absent**
Z movement completes or is commanded → a completion/ready/interlock input or internal sequence condition fails to become valid → CNC waits without issuing an alarm → sequence resumes when the signal/state recovers.
Predictions: at the stall, identify the exact active program block and waiting condition; one or more expected completion/ready signals remain absent or unstable.

B. **Z-axis completion/position feedback intermittently fails**
Z reaches/appears to reach a position → encoder/feedback/drive-ready or in-position signal is intermittent → sequence waits for Z completion → signal recovers after a delay.
Predictions: stall is consistently associated with Z completion; actual/commanded position, in-position, servo-ready or feedback status is abnormal at the event.

C. **PLC/PMC sequence input/output or communication state is delayed**
Z movement triggers a ladder/PMC handshake → input/output or communication condition does not transition → CNC waits → handshake eventually completes.
Predictions: CNC axis state may be normal while PMC/PLC sequence state remains at one step; a specific handshake bit or device-ready state is pending.

D. **Shared resource or external machine condition**
Z motion triggers a shared hydraulic, lubrication, tool, guarding, or peripheral condition; shared status is intermittently absent.
Predictions: other machine-ready conditions change at the same time; the issue may also occur after another action that uses the same resource.

### Round 1 — best first action
At the next naturally occurring stall, do not reset immediately. Record:
- exact active program block/sequence step;
- CNC display of Z commanded position, actual position, in-position and servo/drive ready status;
- machine/PMC/PLC ready/interlock or wait status available on the normal diagnostics screen;
- whether the Z move itself completed physically;
- elapsed time until automatic continuation, and what state changed immediately before it resumed.

This is the highest-value first observation because it locates the waiting boundary before power cycling or clearing the transient state.

### Round 1 branches
- **Z not in position / servo not ready / feedback abnormal:** follow Z motion-completion path; compare command vs actual position and the Z ready/in-position signal during the event.
- **Z is complete and stable, but sequence wait/interlock remains:** follow the active sequence handshake; identify the exact pending ready condition and trace only its source input/output.
- **PMC/PLC state is stuck while CNC axis status is normal:** inspect the specific sequence transition, I/O state and communication/response timing around that transition; do not broadly replace PLC or CNC.
- **A shared peripheral-ready condition is absent:** identify which resource it belongs to and compare its status with other actions that use that resource.

### Round 2
Choose only the branch indicated by Round 1. Compare the same state before, during and after the pause. Do not request full ladder printouts or OEM drawings as the default first step; use accessible diagnostic state and the precise pending condition.

### Round 3 / closure
After repair, reproduce the same Z move and automatic sequence repeatedly under the original operating conditions. Confirm the pending condition no longer stalls and that no bypassed interlock was used.

**Predicted strongest first action:** capture the active block and exact wait/ready condition during the stall. A generic Z-axis inspection is weaker.

---

## C1434 — XH716 machining centre; simultaneous alarms on multiple axes for overtravel, phase loss/undervoltage, spindle unclamp/pull-stud error and electrical cabinet overtemperature during reference return

### Observed facts
- Multiple apparently unrelated alarms occur together during reference return.
- Alarm groups include multi-axis overtravel, power phase/undervoltage, spindle unclamp/pull-stud, and cabinet overtemperature.
- The simultaneous alarm set is more consistent initially with a common power/control/ready disturbance or a cascading state loss than with several independent mechanical failures.
- Exact causal origin is unknown.

### Causal graph hypotheses
A. **Common incoming/control power disturbance**
Supply instability/phase loss → multiple drives/control supplies lose valid state → axes report overtravel/drive faults; spindle and cabinet monitoring also report secondary errors.
Predictions: incoming or common control voltage/phase state changes at the event; multiple modules show simultaneous supply/ready loss.

B. **Common cabinet thermal/airflow problem**
Cabinet cooling/airflow failure or excessive heat → drives/power modules enter abnormal state → multiple axis and spindle alarms appear.
Predictions: temperature/airflow abnormality precedes or coincides with drive faults; alarms may occur after warm-up and affect multiple modules.

C. **Reference-return sequence causes multiple axis faults, with secondary alarms**
One axis/reference sensor or limit condition fails → reference sequence continues or reports multiple overtravel states; other alarms may be independent or secondary.
Predictions: alarm order is sequential and tied to one axis/limit transition; common supply readings remain stable.

D. **Shared common DC bus, drive enable, or safety chain drops**
A common enable/safety/drive-power condition changes → several axes and spindle lose ready state; displayed axis alarms are secondary.
Predictions: common enable/ready state drops before individual alarm bits; cabinet thermal and supply alarm may or may not be causal.

### Round 1 — best first action
Before repeated reset or component replacement, preserve the event:
- capture the complete alarm list and alarm order/timestamps if available;
- identify whether the cabinet overtemperature and phase/undervoltage alarms are active first, simultaneous, or later;
- inspect normal cabinet display/status for common input power, control power, drive-ready/common enable, and cooling/fan status;
- note whether the event occurs only during reference return or also at power-up/idle.

No live electrical probing by unqualified personnel. Do not open energized cabinets.

### Round 1 branches
- **Power/phase/undervoltage or common enable changes first:** prioritize common supply/enable path; qualified electrician checks at approved safe test points and compares incoming vs downstream supply under the event.
- **Cabinet temperature/cooling abnormal before drive alarms:** prioritize airflow, fan operation, filters and thermal condition; determine whether the thermal indication is real before assuming a sensor fault.
- **One axis/limit transition occurs first while common supply remains stable:** isolate the first axis/reference/limit boundary and test its sensor/state transition.
- **No reliable event order and no accessible status:** do not guess. Arrange safe capture of the next occurrence or review drive/control diagnostic history before invasive work.

### Round 2
Follow the first confirmed divergence. If common supply is implicated, compare supply at the source and at the affected module under the same event; if one axis is first, compare commanded motion, reference switch and limit state only for that axis. Do not chase all alarms independently.

### Round 3 / closure
After correcting the initiating fault, repeat reference return and verify that the common supply/ready state remains stable and secondary alarms do not recur. Re-check each alarm group; do not close solely because a reset cleared the display.

**Predicted strongest first action:** reconstruct the alarm chronology and common ready/power/cooling state, because the cross-subsystem alarm cluster is the key clue.

---

## C1438 — FANUC 18i-MB boring/milling machine; QF91 trips about 5–10 seconds after restart; machine-not-ready alarm; resetting breaker temporarily allows restart

### Observed facts
- QF91 trips repeatedly after restart, after a short delay.
- Machine-not-ready alarm appears.
- Switching off/on and resetting QF91 allows a brief restart, but fault recurs.
- The delay suggests a load or sequence-dependent event, not necessarily an instantaneous dead short.
- The protected circuit and downstream loads are not identified by the symptom alone.

### Causal graph hypotheses
A. **Downstream branch develops overload/short when a delayed load is energized**
Power-up sequence reaches a specific actuator/drive/contactor → current rises or insulation fault appears → QF91 trips → machine-not-ready follows.
Predictions: trip timing correlates with a particular load/sequence transition; isolating the affected branch safely changes or removes the trip.

B. **Contactor/coil or control circuit fault**
A delayed control output energizes a coil or circuit with short/overcurrent → QF91 trips.
Predictions: trip follows a repeatable control transition; coil/circuit resistance or current is abnormal when de-energized/qualified testing is performed.

C. **Drive/DC bus/precharge or power module fault**
A drive or power module begins charging/enabling after delay → abnormal inrush or internal fault → breaker trips.
Predictions: trip aligns with a drive's enable/precharge state; module fault history or branch isolation points to that unit.

D. **Breaker degradation or unsuitable protection characteristic**
Breaker trips under normal or transient load due to deterioration/mismatch.
Predictions: downstream load current and insulation are within expected values, while breaker behavior is inconsistent; do not replace breaker until circuit/load evidence supports it.

### Round 1 — best first action
Use the electrical schematic/circuit label if available to identify exactly what QF91 protects. Before resetting again:
- record the exact delay from power-on to trip;
- record the last device/status/sequence transition before trip;
- inspect available alarm/drive history;
- with power safely isolated and verified, inspect for obvious damage, moisture, loose conductors or overheated components in the QF91 downstream circuit.

Do not repeatedly reset a breaker that trips. Do not bridge or upsize it.

### Round 1 branches
- **A specific load energizes just before trip:** isolate that branch only under approved lockout and test its wiring/load; do not disconnect unrelated branches.
- **Drive precharge/enable immediately precedes trip:** follow the identified drive's input, DC bus/precharge and fault history using qualified procedures.
- **No device transition but current rises progressively:** qualified electrician measures branch current/insulation under safe controlled conditions and compares against circuit rating.
- **No downstream fault found and load current is normal:** only then investigate breaker health/type/coordination.

### Round 2
Perform a controlled branch isolation sequence based on the schematic and observed event timing. Re-energize only after the isolated branch is confirmed safe. The split must identify which branch changes the trip behavior; random unplugging is not acceptable.

### Round 3 / closure
After repair, run the exact power-up/reference-return sequence that previously caused the delayed trip. Confirm QF91 holds, current is appropriate, and machine-ready state remains stable. Never treat a temporary successful reset as a repair.

**Predicted strongest first action:** correlate the trip with the delayed power-up sequence and identify the protected branch before testing components.

---

## Cross-case falsifiable checks
- The first action must locate a causal boundary, not merely repeat the symptom.
- At least one alternative must predict a different observable result.
- Preserve event chronology and trigger state.
- Never infer a specific PLC bit, terminal, supply voltage, breaker load or module mapping without Engine evidence.
- The next action must change when the first observation changes.
