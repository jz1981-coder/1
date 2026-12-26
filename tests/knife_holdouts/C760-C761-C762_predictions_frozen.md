# Knife holdout predictions — C760/C761/C762
Status: FROZEN BEFORE ANSWER LOOKUP
Source: 用户案例库《工业设备维修案例集_全量1393例.md》症状表 lines 710–712.
C759 excluded as a generic list of common crusher failures; C763 excluded because the quoted text is embedded in an unrelated broad application article and lacks a clear incident closure.
Single-context ChatGPT simulation, not target runtime execution.

## C760 — air-separation plant compressor base, 3 of 6 foot plates have excessive soft-foot gap
Symptom: after welding the base, measurement found 3 of 6 compressor base foot plates with excessive gap; maximum gap 20 thou.
### Engine candidate mechanisms (offline test fixture)
M1 — weld heat/input and sequence distorted the base frame/foot-plate plane.
- Support: measured after welding; several feet out of plane.
- Prediction: base geometry changes across the frame; gaps persist on a rigid reference plane independent of individual shims.
M2 — foot-plate fabrication/fit-up or machining error.
- Support: localized foot plates may be uneven.
- Prediction: individual plate surfaces are out of plane while the main base remains geometrically sound.
M3 — foundation/grout/installation surface unevenness or local support mismatch.
- Support: gap at feet can originate below the base.
- Unknown: whether measured before or after foundation placement.
- Prediction: gap changes with foundation contact/support condition.
M4 — measurement datum or procedure error.
- Support: no instrument, datum or measurement method supplied.
- Prediction: repeatable measurement with a verified datum does not reproduce the reported gap.

### Selected first action
A — repeat the as-found soft-foot/foot-plane measurement across all six foot plates using one verified common datum and record each gap without tightening or forcing the base.
Boundary: base frame ↔ six foot-plate support plane.
Window: after welding and before forced fit-up, anchor tightening or shimming changes the geometry.
Core observation: gap at each foot relative to the same verified datum.
Branches:
- A1: gaps reproduce at the same feet → Engine retains base distortion/fit-up mechanisms; next distinguish overall frame warp from local plate error.
- A2: gaps do not reproduce → Engine raises measurement/datum method and requires a validated reference before correction.
Do not pull the base down with anchor bolts to hide distortion. Do not prescribe machining/shimming until geometry and foundation state are distinguished.

## C761 — Siemens compressor PLC to main-control PLC communication suddenly interrupted
### Engine candidate mechanisms (offline test fixture)
M1 — physical communication path fault: cable, connector, fiber, switch/port or termination.
- Prediction: link/port diagnostics or physical-layer error at one endpoint; communication path continuity/status changes.
M2 — communication processor/interface module fault or reset.
- Prediction: module diagnostic buffer, LED or module state indicates failure while CPU may remain in RUN.
M3 — PLC CPU stop, power dip or restart at one endpoint.
- Prediction: CPU state or diagnostic buffer shows stop/restart/power event coincident with communication loss.
M4 — network configuration/addressing/connection resource issue.
- Prediction: physical link remains up but connection establishment, addressing or resource diagnostics fail.
M5 — EMC/grounding or transient disturbance.
- Prediction: event correlates with switching/noise/ground reference disturbance and may affect other nearby channels/devices.

### Selected first action
A — at the same event timestamp, read both PLCs' CPU state, communication-interface/port status and diagnostic buffer/event log; preserve raw timestamps and status before resetting or reseating anything.
Boundary: source PLC ↔ communication path ↔ main-control PLC.
Window: the actual interruption window or retained event history; do not power-cycle or reseat connectors before capturing evidence.
Core observation: whether each endpoint CPU remains in RUN and whether its interface reports physical-link loss, module fault, or protocol/connection error.
Branches:
- A1: one endpoint CPU stopped/restarted or its interface module faults → Engine raises M2/M3 on that endpoint.
- A2: both CPUs remain in RUN and interface shows link/connection fault → Engine retains M1/M4/M5; next compare port/link and physical path.
Safety/feasibility: read-only diagnostics first; no hot-plugging unless the hardware explicitly supports it.

## C762 — Siemens S7-315 CPU shows SF, CPU STOP, BF not lit
### Engine candidate mechanisms (offline test fixture)
M1 — CPU diagnostic/system fault from program/runtime, module/rack configuration, or I/O module failure.
- Prediction: diagnostic buffer identifies a specific module, configuration, access or program/runtime event.
M2 — power supply or backplane/rack supply disturbance causes CPU fault/stop.
- Prediction: supply/event record shows undervoltage, restart or rack power issue.
M3 — CPU hardware or memory fault.
- Prediction: diagnostic buffer reports internal CPU/memory fault, and external supply/rack checks remain normal.
M4 — EMC/grounding/transient disturbance.
- Prediction: fault time correlates with switching/noise and possibly other electronics; diagnostics may show transient or multiple module faults.
M5 — external field wiring short/overload or I/O fault propagates to CPU/system fault.
- Prediction: buffer identifies the affected I/O channel/module or bus condition.

### Selected first action
A — read and preserve the CPU diagnostic buffer and module diagnostic state before reset, download, memory reset or power cycling.
Boundary: CPU/rack diagnostic state at the stop event.
Window: current STOP/SF condition or retained first-out event history.
Core observation: first causal diagnostic event and its timestamp/module reference, not just the summary SF lamp.
Branches:
- A1: buffer identifies a module, access or program/runtime event → Engine narrows to that specific module/program path and checks matching evidence.
- A2: buffer reports internal CPU/power/reset or is unavailable → Engine retains CPU/power/rack/transient candidates; next action is a qualified supply/rack integrity check.
Do not immediately reset or download, because that can erase diagnostic evidence.

## Method-use audit
Applied as reasoning proxies only: preserve first-out/event evidence, compare both ends of a communication boundary, distinguish physical link from protocol/CPU state, use common measurement datum, avoid changing the system before evidence capture. No production Engine snapshot or actual K/D/B/Q retrieval trace was supplied.
