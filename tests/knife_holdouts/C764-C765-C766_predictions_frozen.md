# Knife holdout predictions — C764/C765/C766
Status: FROZEN BEFORE ANSWER LOOKUP
Source: case-library symptom table lines 714–716.
C764/C765 are from the same article and count as one source cluster; C766 is a separate DCS guidance article with an embedded event narrative.
Single-context ChatGPT simulation, not target runtime execution.

## C764 — PLC-controlled wire-drawing machine does not respond after start
Symptom: no machine response after start; no obvious abnormal noise or smell.
### Candidate mechanisms
M1 — control power absent/unstable or CPU stopped.
M2 — PLC in STOP/fault state or program execution blocked.
M3 — start request not received (button/input/wiring).
M4 — safety/interlock/permission chain not satisfied.
M5 — PLC output/drive enable not issued or downstream drive/power path failed.
M6 — mechanical load or motor fault prevents motion despite valid command.
All are unconfirmed; absence of noise/odor does not exclude electrical or mechanical failure.
### Selected first action
A — inspect the PLC CPU's actual RUN/STOP/fault indication and retained first diagnostic event before reset.
Boundary: PLC execution state.
Window: current no-response state, before power cycling/reset.
Core observation: CPU in RUN with no fault versus STOP/fault state.
Branches:
- A1: CPU STOP/fault → Engine raises M1/M2; next use the first diagnostic event and supply state to localize.
- A2: CPU RUN → Engine keeps input/interlock/output/downstream paths; next compare the actual start input and safety permission with the output/drive-enable state.
Safety: read-only; do not bypass interlocks or force outputs.

## C765 — PLC-controlled wire-drawing machine's traverse/laying motor does not operate
### Candidate mechanisms
M1 — PLC program logic or interlock does not issue the motor command.
M2 — output point/module or field wiring fails between PLC and drive/contactor.
M3 — drive/contactor power path or overload protection blocks the motor.
M4 — motor winding/cable fault.
M5 — mechanical jam or coupling/load obstruction.
### Selected first action
A — at the same attempted start, compare the PLC output command state with the actual electrical state at the corresponding drive/contactor input, using approved diagnostics and qualified personnel.
Boundary: PLC output interface → drive/contactor command input.
Window: exact attempted-start event; preserve PLC state and alarms.
Core observation: output command present and whether it reaches the receiving input.
Branches:
- A1: PLC output command absent → Engine raises M1; next inspect the specific permissive/sequence condition.
- A2: PLC output command present but absent at receiver → Engine raises M2; next localize output module/wiring/terminal.
- If command reaches receiver but no motor movement, this action does not settle M3–M5; Engine must route a separate downstream test.
Safety: do not probe live terminals without qualification and site procedure; read PLC status first if safe electrical access is unavailable.

## C766 — DCS partial parameter display abnormal and operator actions unavailable; automatic controls released
### Candidate mechanisms
M1 — controller/CPU fault or redundancy failover failure.
M2 — control network/communication interruption between controller, I/O stations and operator stations.
M3 — shared I/O/control power disturbance.
M4 — operator-station/HMI server or data service fault.
M5 — common configuration/database or control application fault.
### Selected first action
A — preserve the first-out event sequence and compare controller A/B health, I/O-station communication status and operator-station connectivity at the same timestamp; do not reset/fail over manually before capture.
Boundary: DCS controller ↔ I/O network ↔ operator station.
Window: current abnormal/unavailable condition and its first alarm timestamp.
Core observation: which layer first changes state (controller, I/O communication, or HMI/operator station).
Branches:
- A1: controller/CPU or redundancy state first fails → Engine raises M1.
- A2: controller healthy but I/O/network communication first fails → Engine raises M2/M3.
- A3: controller and I/O healthy but operator station/data service fails → Engine raises M4/M5.
This is read-only diagnosis; in a plant process upset, operating authority and approved fallback procedures take priority.

## Method-use audit
Reasoning principles used as proxies only: preserve first-out events, separate controller execution from input/permission/output and downstream power, distinguish physical link from application status, and compare layers at the same time. No production Engine snapshot or actual K/D/B/Q retrieval trace was supplied.
