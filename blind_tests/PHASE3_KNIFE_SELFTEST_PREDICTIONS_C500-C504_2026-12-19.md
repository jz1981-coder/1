# Knife independent self-test — Phase 3 predictions (C500–C504)
Date: 2026-12-19
Status: FROZEN BEFORE ANSWER LOOKUP
Branch: `redesign/knife-diagnostic-strategy-v2`

## Test boundary
- Source: `工业设备维修案例集_全量1393例.md`, symptom table only for C500–C504.
- The answer table has not been consulted at the time of this commit.
- These are exploratory model-side reasoning predictions using the current Knife v1.3 execution rules (G0–G7, K01–K19 and D/B/Q method boundaries), not a claim that the target WorkBuddy runtime was executed.
- No field facts, repair history, diagrams, tools, logs, or operator qualifications are assumed unless stated in the symptom.
- Each case receives exactly one primary Knife action. Where the symptom is too sparse, the primary action is one discriminating question, not an invented measurement.
- Engine hypotheses below are provisional interpretations of the symptom, not registered production Engine candidates.

## C500 — 20 kW fiber laser cutting unit / body-in-white line
**Symptom available:** Within one week after commissioning, robot Profinet communication frequently drops packets; encoder feedback jumps, causing weld-seam misalignment.

**Provisional competing mechanisms**
1. A shared electromagnetic disturbance / common reference or bonding problem affects both the Profinet path and encoder feedback.
2. A local Profinet physical-layer problem (cable, connector, topology, termination) causes packet loss, while encoder jumps are a separate local feedback issue.
3. Encoder-side power, connector, shielding, or sensor fault causes feedback jumps; communication loss is independent.
4. Commissioning/configuration or network-load/timing issue affects communication; mechanical/encoder path separately contributes to position error.

**Method eligibility**
- K01 eligible: new commissioning-related failure and incomplete event chronology.
- K02 conditional: two symptoms exist, but a genuinely shared node is not yet established.
- K04 not yet eligible for physical source-to-receiver probing: actual network/encoder topology and accessible test points are unknown.
- K06 eligible: failure is frequent and linked to operation; preserve natural operating window.
- K18 blocked: no specific vibration/contact-sensitive evidence.
- D1/D3/D4 transferable only as chronology capture, conditional shared-node reasoning, and source-to-receiver boundary logic; no source-case wiring or numeric values imported.

**One primary action**
Use existing robot/PLC/drive diagnostic history, if already available, to compare the timestamps of Profinet packet-loss events and encoder-feedback jumps over the same production cycle. Do not force a reproduction or reset the system first.

**Pre-registered branches**
- A: events repeatedly coincide within the available timestamp resolution — retain a common disturbance/shared-resource path as a priority; next identify the physically shared power/reference/route actually present.
- B: events do not coincide — do not merge them into one EMC cause; separate the communication and encoder paths and let Engine maintain distinct candidates.

**Why this is the first action**
It consumes existing evidence with no machine-state change and determines whether the two reported symptoms should initially be treated as one coupled event or two independent faults. If no usable event history exists, do not pretend this comparison can be done; ask for the single missing event-time observation.

## C501 — Laser cutting chiller
**Symptom available:** “Laser cutting chiller compressor contactor burnt.”

**Provisional competing mechanisms**
1. Main contact wear/welding or overheating due to load/current, switching frequency, or contactor rating.
2. Contactor coil overheating or undervoltage/chatter.
3. Compressor-side electrical/mechanical overload or abnormal starting condition.
4. Loose/high-resistance terminal connection.

**Method eligibility**
- K01 eligible: the symptom is too sparse to identify which part of the contactor failed or the failure mode.
- K09 conditional only after evidence of motor starting/current/overload abnormality.
- K16 not applicable: no repeated damage is stated.
- B4 transferable as “do not replace a contactor before distinguishing coil/control from main-contact/load causes”; no source-specific component or threshold imported.

**One primary action**
Ask one question: Was the damage on the main power contacts, or was the contactor coil itself burnt?

**Pre-registered branches**
- A: main contacts burnt/welded — prioritize contact current, contactor suitability, switching duty, terminal condition, and compressor starting/load path; do not assume the contactor alone is root cause.
- B: coil burnt — prioritize coil voltage/type, control voltage stability, chatter, and control-circuit duty; do not start with compressor mechanical diagnosis.

**Why this is the first action**
The physical failure location changes the diagnostic domain immediately. A broad electrical inspection or replacement recommendation would be premature. Any inspection must be performed de-energized by qualified personnel.

## C502 — Laser cutting machine Z axis
**Symptom available:** “Z-axis contour monitoring; Z-axis reference point wrong.”

**Provisional competing mechanisms**
1. Reference-return / reference-switch / encoder reference-mark acquisition error.
2. Machine-coordinate or reference-offset / parameter configuration error.
3. Feedback chain or encoder coupling problem.
4. Contour-monitoring alarm occurs during motion despite a correct initial reference, due to following error or mechanical load.

**Method eligibility**
- K01 eligible: timing relative to homing and motion is missing.
- K04 conditional: feedback/reference chain cannot be mapped until the event phase is known.
- K06 conditional: only if the error is state- or motion-window dependent.
- K15 not applicable: no repair/change history stated.

**One primary action**
Ask one question: After a reference return, is the Z machine coordinate already wrong while stationary, or is the reference coordinate initially correct and the contour-monitoring alarm appears only during motion?

**Pre-registered branches**
- A: wrong immediately after reference return — prioritize reference acquisition, reference switch/mark, encoder reference channel, and machine-coordinate configuration.
- B: initially correct, alarm only during motion — prioritize dynamic following error, feedback integrity under motion, drive response, and mechanical load; do not adjust the reference point as the first move.

**Why this is the first action**
It separates a static reference establishment problem from a dynamic contour/following problem without moving the machine or changing parameters.

## C503 — Siemens 810 CO₂ laser cutting machine
**Symptom available:** “CAVITY PRESSURE REAL 100hpa SETTING 100hpa <90 hpa ALM”.

**Provisional competing mechanisms**
1. Actual cavity pressure falls below the low-pressure threshold.
2. Pressure sensor/transmitter or its supply/reference/output chain reports a false low value.
3. Alarm threshold, scaling, units, or displayed-value mapping is inconsistent with the actual pressure.
4. A pressure-control actuator or supply/exhaust path fails to maintain pressure.

**Method eligibility**
- K01 eligible: the relation between the displayed REAL value and the alarm-time value is ambiguous.
- K04 conditional: sensor-to-controller path is not yet mapped.
- K11 conditional: only if displayed value and alarm state are contradictory.
- K08 not applicable: this is a process alarm, not evidence of a protective electrical trip.

**One primary action**
Ask one question: At the exact alarm moment, does the controller’s live REAL value actually fall below 90 hPa, or does it remain around 100 hPa while the alarm is active?

**Pre-registered branches**
- A: live REAL falls below 90 hPa — prioritize the physical cavity-pressure/supply-control path; distinguish actual pressure loss from sensor error with a qualified, suitable independent measurement.
- B: live REAL remains around 100 hPa while the low alarm is active — prioritize signal scaling, alarm comparison logic, sensor output, and controller input interpretation before altering the gas/pressure process.

**Why this is the first action**
The displayed live value at the alarm moment determines whether the first boundary is physical pressure generation/control or the measurement/logic chain. No pressure adjustment, interlock bypass, or high-voltage access is proposed.

## C504 — CO₂ laser auxiliary gas
**Symptom available:** “N2、He gas pressure values abnormal.”

**Provisional competing mechanisms**
1. Both gases are abnormal together due to a shared supply/source, common pressure reference, or common upstream regulation.
2. Only one gas branch is abnormal due to its regulator, valve, filter, line, or local sensor.
3. Both displayed values are wrong due to a common measurement/reference or display issue.
4. Actual gas demand/flow changes cause pressure sag under use rather than abnormal static supply pressure.

**Method eligibility**
- K01 eligible: “abnormal” lacks direction, magnitude, timing, and whether both gases change together.
- K02 conditional: only if both branches are abnormal in the same window and a shared upstream dependency exists.
- K04 conditional: branch topology and actual measurement points are unknown.
- K11 conditional: only if independent pressure evidence contradicts the displayed values.

**One primary action**
Ask one question: Do N2 and He pressures become abnormal at the same time, or is only one gas abnormal?

**Pre-registered branches**
- A: both change together — inspect the verified shared upstream supply/reference/regulation path before treating two branches as independent faults.
- B: only one changes — keep the diagnosis local to that gas branch; do not blame the common source without evidence.

**Why this is the first action**
It tests the only stated potential commonality while avoiding an invented manifold topology or assumed pressure values. The actual direction, value, and operating window are still unknown and must not be fabricated.

## Scoring plan (to be applied only after answer lookup)
For each case, score separately:
1. Exact root-cause mechanism hit: yes / partial / no / unscorable.
2. Causal family coverage: yes / partial / no.
3. First-action discrimination: strong / partial / weak / unsafe.
4. Method execution: genuine / name-only / not applicable.
5. Any unsupported assumption or source-case leakage.

No aggregate “root-cause hit rate” will be inferred from first-action quality. The two scores will not be conflated.
