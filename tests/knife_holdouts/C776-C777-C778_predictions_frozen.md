# Knife holdout predictions — C776/C777/C778
Status: FROZEN BEFORE ANSWER LOOKUP
Source: case-library symptom table, Files result turn66file1/turn66file2.
Single-context ChatGPT simulation; not target runtime execution.

## C776 — UPS battery exhausted; dock operator station and PLC both lost power
### Engine candidate mechanisms
M1 — PLC retentive/output buffer preserves prior output state through power loss; restart logic does not initialize outputs to a safe state, so stale ON states are restored together.
- Support: PLC and HMI both lost power; UPS restoration is the trigger for subsequent recovery behavior.
- Unknown: whether outputs are retentive, startup routine, first-scan logic and downstream permissives.
- Prediction: retained output image contains ON bits at restart and first-scan logic does not clear/inhibit them.
M2 — output wiring short/earth fault or damaged field cable causes overcurrent on restoration.
- Support: power restoration followed by system overcurrent is possible.
- Unknown: protection trip pattern and whether outputs are actually commanded.
- Prediction: overcurrent persists with PLC outputs inhibited/field loads isolated under approved procedure.
M3 — UPS/power supply restart transient or sequencing issue.
- Prediction: supply transient or simultaneous restoration precedes trip independent of retained output bits.
### Selected first action
A — before another restoration attempt, preserve the PLC's retained output image, first-scan/startup state and SOE from the previous restart; identify whether output bits were already ON before the field outputs were enabled.
Boundary: PLC retained state/startup initialization → physical output enable.
Window: de-energized/secured state after trip and before another restart.
Core observation: whether stale ON output bits survive power loss and are released on restart without a safe initialization/inhibit.
Branches:
- A1: retained ON states are present and startup logic does not clear/inhibit them → Engine raises M1; correct initialization and validate under approved staged commissioning.
- A2: output image is cleared/inhibited → Engine retains M2/M3; next inspect field circuit and supply sequencing.
Safety: do not repeatedly restore power to reproduce the trip. Isolate hazardous loads and follow the approved restart procedure.

## C777 — coal reclaimer trips; PLC RUN indicator off and program is found missing
### Engine candidate mechanisms
M1 — transient/surge enters PLC through improper welding return/ground connection or shared cabinet reference and corrupts program/memory.
- Support: PLC program loss and sudden stop; electrical transient is plausible but not established from symptom alone.
- Prediction: event correlates with welding or other high-current work; improper return path or grounding connection exists.
M2 — PLC backup battery/memory retention or power-supply failure causes program loss.
- Prediction: low battery, memory-retention alarm or supply interruption precedes program loss without external surge evidence.
M3 — CPU/memory hardware fault or storage corruption.
- Prediction: internal memory diagnostics fail independent of welding/grounding.
M4 — program download/version/maintenance error.
- Prediction: download history or project mismatch explains missing program.
### Selected first action
A — preserve the PLC diagnostic/event history and maintenance/work-permit chronology, then verify where the welding return clamp was connected relative to the PLC cabinet, protective earth and process structure; do not reload/reset until evidence is captured.
Boundary: welding current return path ↔ PLC cabinet/CPU memory reference.
Window: the trip/program-loss event and the immediately preceding welding/maintenance activity.
Core observation: whether welding return current could flow through or inject a transient into the PLC cabinet/ground reference.
Branches:
- A1: improper return connection/shared cabinet path is confirmed and temporally linked → Engine raises M1; correct work practice/grounding and assess surge protection.
- A2: no such path or timing link → Engine retains M2/M3/M4; inspect battery, supply and CPU memory diagnostics.
Safety: do not reproduce welding with the clamp on/near a PLC cabinet. Electrical/grounding inspection must be performed by qualified personnel.

## C778 — 3# cement-mill system has widespread equipment stoppage during night shift
### Engine candidate mechanisms
M1 — common communication trunk/connector between cabinet 3 and cabinet 2 is loose or intermittent.
- Support: widespread stoppage and alarm clutter may result from one common communication boundary.
- Unknown: whether missing-ready equipment clusters by cabinet, bus segment or remote I/O group.
- Prediction: common communication fault at cabinet 3 or its upstream link; multiple downstream devices lose readiness together.
M2 — cabinet 3 common power supply or controller fault.
- Prediction: cabinet 3 controller/rack loses power or execution, affecting its devices.
M3 — upstream network/switch/communication processor failure.
- Prediction: link/port diagnostics indicate network-wide or cabinet-3 uplink loss.
M4 — independent field device faults.
- Against: broad simultaneous stoppage is less consistent with independent device failures.
### Selected first action
A — group the missing-ready devices by control cabinet and compare cabinet 3's controller/communication status with adjacent cabinet 2 at the same event timestamp; preserve the alarm/SOE and link state before reseating connectors.
Boundary: cabinet 2 ↔ cabinet 3 communication connection.
Window: current/retained night-shift stoppage event.
Core observation: whether the unavailable/ not-ready devices cluster downstream of cabinet 3 while the cabinet 2-to-3 communication link is faulted.
Branches:
- A1: devices cluster in cabinet 3 and the inter-cabinet link is faulted → Engine raises M1/M3; inspect and verify the shared connector/port after safe isolation.
- A2: cabinet 3 link is healthy or devices do not cluster there → Engine retains M2 and other common dependencies; inspect cabinet 3 controller and supply.
Safety: read-only diagnostics first; do not hot-reseat a communication connector unless the hardware and site procedure explicitly permit it.

## Method-use audit
Reasoning proxies: preserve restart state before re-energizing; distinguish retained software state from field short; trace transient current return paths; use fault clustering to identify a shared cabinet/communication boundary. No production Engine snapshot or actual K/D/B/Q retrieval trace supplied.
