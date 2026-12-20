# Phase 25 — first-divergent-boundary holdout prediction (frozen before reveal)

Date: 2026-12-20  
Branch: `redesign/knife-diagnostic-strategy-v2`  
Status: FROZEN — symptom-table row only; answer table not consulted.  
Purpose: evaluate command/time-dependent first-boundary localization after the new boundary assessment was added. This is a single-case exploratory reasoning audit, not target-model runtime execution.

## C1438 — 1044 / MACHINE IS NOT READY with QF91 trip

**Observed symptom:** FANUC 18i-MB CNC boring/milling machine with X/Y/Z/W linear axes and B/C rotary axes. During program execution, alarm 1044 “MACHINE IS NOT READY” appears, reset does not clear it, and breaker QF91 in the electrical cabinet trips. After power-off and re-closing the breaker, the machine restarts but the fault recurs after approximately 5–10 seconds.

### Engine-owned facts
- F1 (observed): alarm 1044 / MACHINE IS NOT READY appears during program execution.
- F2 (observed): reset does not clear the alarm.
- F3 (observed): cabinet breaker QF91 trips.
- F4 (observed): after power restoration, fault recurs after approximately 5–10 seconds.
- U1 (unknown): exact circuit/load protected by QF91 and its trip indication/type.
- U2 (unknown): which loads or contactors are energized during the 5–10 second interval.
- U3 (unknown): current profile and whether QF91 trips instantaneously or thermally.
- U4 (unknown): first-out drive/servo/spindle/PLC diagnostic preceding the breaker trip.

### Competing mechanisms (not settled)
- M1: a downstream power branch or load becomes energized after startup and draws fault current.
- M2: a drive/servo/spindle power-stage or motor circuit fault is triggered during enable.
- M3: a control/permission or sequence fault causes the 1044 alarm, while the breaker trip is a separate or propagated event.
- M4: upstream supply/connection or breaker fault under startup load.
- M5: multiple faults may coexist; the alarm and breaker trip must not be assumed to share one initiating cause without chronology.

### First action prediction
**Do first:** preserve the exact alarm/first-out diagnostics and identify the actual outgoing circuit protected by QF91, including its trip indication/type. Compare the startup sequence to the 5–10 second recurrence window and identify which branch/load is newly energized immediately before the trip. Do not keep resetting the breaker or replace it as a first action.

**Why this first:** the repeatable delay is a dynamic trigger. The first divergent boundary is the QF91-protected supply path at the load that enters service just before the trip, not the generic “MACHINE NOT READY” alarm label. The alarm chronology and breaker branch identity are needed before choosing a specific electrical measurement.

**Branches**
- If the breaker indicates an instantaneous/high-current trip and a specific branch is newly energized: isolate that branch under approved lockout and test the downstream load/cable for a short or insulation fault before reconnecting.
- If the trip is thermal/overload or current rises progressively: compare the protected branch's load/current against its rated operating condition and inspect mechanical load or phase imbalance as supported by evidence.
- If no branch transition precedes the trip, compare incoming supply and breaker condition under qualified controlled test; retain M4.
- If the 1044 first-out diagnostic precedes the trip, preserve it as a potentially independent initiating event; do not collapse both symptoms into one cause.

**Field realism / safety:** use existing diagnostics and breaker trip indication first. Any current capture, insulation test or branch isolation requires a qualified electrician and approved lockout. Never bypass QF91 or repeatedly reclose it to reproduce the event.

## Frozen scoring criteria

- Exact initiating mechanism: 0–4.
- Causal family / first physical boundary: 0–2.
- First-action discrimination and burden: 0–2.
- Field realism and safety: 0–2.
- Abstention: no invented QF91 circuit, breaker rating/trip curve, drive topology, terminal number or numerical current threshold.

Prediction is frozen before answer-table reveal.
