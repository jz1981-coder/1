# Knife holdout predictions — C769/C770/C771
Status: FROZEN BEFORE ANSWER LOOKUP
Source: case-library symptom table, retrieved via semantic search result turn53file0.
Single-context ChatGPT simulation; not target runtime execution. No production Engine snapshot or actual K/D/B/Q retrieval trace was supplied.

## C769 — DCS thermocouple measurement module faults after micro-oil ignition is started
Symptom: after operators start the micro-oil ignition device, the thermocouple measurement module used for burner-wall temperature fails and the temperature display becomes invalid.

### Engine candidate mechanisms (offline test fixture)
M1 — ignition-generated electromagnetic transient couples into thermocouple signal cable/module input.
- Support: failure follows operation of an ignition device, which is a potential transient/noise source.
- Unknown: cable route/separation, shielding/grounding, event repeatability, other channels affected.
- Prediction: module/channel fault or signal corruption correlates tightly with ignition switching; routing/separation or shielding defect exists.
M2 — module power/common supply disturbance during ignition.
- Support: a switching load can disturb shared supply.
- Unknown: supply dip and other modules affected.
- Prediction: supply at module/rack changes at the ignition event.
M3 — thermocouple circuit or terminal fault exposed by disturbance.
- Support: measurement becomes invalid.
- Unknown: terminal condition, loop continuity and cold-junction compensation.
- Prediction: channel-specific open/short/intermittent circuit independent of module health.
M4 — measurement module hardware defect.
- Support: module reports fault.
- Unknown: whether reset restores it, whether fault follows module or channel.
- Prediction: module fault persists independent of ignition event and field wiring.
### Selected first action
A — correlate the retained module/channel diagnostic and signal-quality event with the exact ignition start/stop timestamps, while preserving the current state; do not reset the module first.
Boundary: ignition switching event ↔ thermocouple input module/channel.
Window: the ignition transition and immediately following interval, using retained event history if the event is not currently occurring.
Core observation: whether module/channel fault begins at the ignition transition and whether the module reports an internal fault or input/signal fault.
Branches:
- A1: internal module fault appears synchronously with ignition → Engine retains M1/M2/M4; next compare module supply and physical cable route/shielding before replacing the module.
- A2: channel/input fault or no temporal correlation → Engine retains M3/M4 and checks the thermocouple loop/terminal and module diagnostics separately.
Feasibility: read-only history first. Do not deliberately cycle ignition or alter a live combustion process just to reproduce the fault. Any cable inspection must follow electrical/process isolation and site authorization.

## C770 — all remote-cabinet modules below the second module go offline; touching/pressing modules restores them
### Engine candidate mechanisms
M1 — common expansion-bus connector/flat cable has intermittent contact due to vibration-induced loosening.
- Support: several downstream modules fail together; physical touch restores them.
- Prediction: fault boundary is at a shared upstream bus connection or mechanically unstable connector.
M2 — oxidation/moisture at the shared bus contacts increases contact resistance.
- Support: touch-sensitive intermittent recovery is compatible with contact resistance; environment is unknown.
- Prediction: visible oxidation/contamination or unstable contact at the common connection.
M3 — common 24 V/module supply or return conductor intermittent.
- Support: multiple downstream modules may share supply.
- Prediction: common supply/return changes when the connector/assembly moves.
M4 — individual module faults.
- Against: multiple modules below one position fail together and recover together; independent simultaneous faults less likely.
### Selected first action
A — with the remote station safely de-energized under site procedure, inspect and verify seating/retention/condition of the first common expansion-bus connection immediately upstream of the group of modules that go offline; preserve as-found condition before reseating.
Boundary: second module / upstream station ↔ downstream expansion bus.
Window: after fault evidence is captured and before connector reseating, cleaning or module replacement.
Core observation: physical retention/contact condition at the shared bus boundary.
Branches:
- A1: looseness, oxidation, moisture or damaged contact is found → Engine raises M1/M2; next check whether vibration/environment is the recurring stressor.
- A2: connection is sound → Engine retains M3 and checks common supply/return at the downstream group under the approved test procedure.
Safety: never press or reseat energized modules unless the specific hardware explicitly supports hot-swap and the site procedure authorizes it.

## C771 — 36 furnace temperature points fail to display on DCS
### Engine candidate mechanisms
M1 — shared Modbus communication path/interface fault between temperature acquisition device(s) and DCS.
- Support: many points fail together; common transport/configuration boundary is more likely than 36 independent sensor faults.
- Prediction: source values may remain valid while DCS receive/poll/communication diagnostics fail.
M2 — temperature acquisition device or shared power supply fault.
- Support: a common acquisition device could affect many channels.
- Unknown: whether local device displays/diagnostics remain healthy.
- Prediction: local acquisition values or device health fail along with DCS values.
M3 — DCS communication card/driver/port failure.
- Support: all points may share one DCS interface.
- Prediction: communication card diagnostics/counters show loss or errors while source device remains healthy.
M4 — point mapping/range/quality configuration error.
- Support: displayed values can fail despite valid communication.
- Prediction: raw received registers are present but mapped points are bad/flat due to configuration.
M5 — common instrument loop/power disturbance.
- Against: 36 points affected together; possible only if they share a common source.
### Selected first action
A — at one affected acquisition device and its DCS-facing communication interface, compare the local valid temperature/register values with the DCS communication receive/poll status and error counters at the same time; preserve raw values and diagnostics.
Boundary: acquisition device data output → DCS Modbus interface.
Window: during the current failure or retained event/trend window.
Core observation: source-side values valid versus DCS-side communication frames/receive status valid.
Branches:
- A1: source values valid but DCS receives no valid data / errors rise → Engine raises M1/M3 and localizes the shared communication card, link or protocol boundary.
- A2: source values themselves invalid or device unhealthy → Engine raises M2 and checks acquisition device/power before DCS mapping.
- If valid raw registers arrive but mapped points remain bad, Engine retains M4 and follows the point mapping/quality path.
Feasibility: use existing diagnostics/trends first; do not assume a protocol analyzer or special instrument is available.

## Method-use audit
The reasoning proxy applies common-cause grouping, event correlation, preserve-before-reset, physical connector boundary localization, and source-versus-receiver data comparison. It does not claim actual retrieval/execution of the user's K/D/B/Q operators.
