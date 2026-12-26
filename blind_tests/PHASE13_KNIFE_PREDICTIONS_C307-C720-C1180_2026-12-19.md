# Phase 13 Knife Blind Predictions — C307 / C720 / C1180
Date: 2026-12-19
Branch: redesign/knife-diagnostic-strategy-v2
Parent: f30ed525a99325aefea205cd17108035e5667827

## Freeze declaration
Predictions are frozen before reading the answer-table rows for C307, C720, and C1180. Only symptom-table wording was consulted. The cases were selected to test whether Knife can separate the named failed function from the initiating physical interface, and whether it follows the full motion / measurement chain instead of stopping at the alarmed component.

## C307 — 218M machining center disc tool magazine cannot complete tool change
### Available facts
- Tool magazine cannot complete normal tool change.
- Tool-position numbers have become disordered.
- The magazine advances toward its in-position state, but the “magazine forward in-position” signal is not detected.

### Frozen diagnosis
**Top causal family:** tool-magazine indexing / positioning chain failure, with a mismatch between actual mechanical position and the control's in-position confirmation.

**Top physical-interface hypothesis (low-to-medium confidence):** mechanical indexing / locating interface (drive, coupling, cam, detent or magazine positioning stop) has developed lost motion or incomplete engagement, so the magazine does not reach the repeatable position needed to actuate the in-position switch.

**Alternatives:**
1. switch/actuator bracket shifted or switch damaged;
2. cable/connector/input-channel intermittency;
3. tool-pot numbering / reference synchronization lost independently of physical position;
4. pneumatic or hydraulic actuator stroke/pressure insufficient, if the design uses one.

### First diagnostic cut
Under the approved safe tool-change diagnostic mode, distinguish physical arrival from signal arrival:
- verify whether the magazine reaches the mechanical locating position repeatably;
- compare actual stop position with switch actuation point and inspect the actuator/cam/bracket interface under lockout;
- only if physical arrival is correct, trace switch output through connector and PLC input.

Do not force the magazine or bypass the in-position interlock.

### Prediction boundary
The symptom suggests a position-confirmation mismatch but does not identify whether the initiator is mechanical, switch mounting, wiring or reference synchronization.

---

## C720 — Furnace temperature display gradually rises to maximum although key nodes and signal-path checks are reported normal
### Available facts
- Furnace temperature is monitored through a detection circuit.
- Key detection nodes and signal-path checks are reported within normal range.
- The host display gradually moves toward maximum.

### Frozen diagnosis
**Top causal family:** measurement-chain integrity / reference problem causing an invalid high indication, rather than assuming the furnace itself is overheating.

**Top physical-interface hypothesis (low confidence):** intermittent insulation / leakage / reference disturbance in the thermocouple signal path, especially at a junction box, terminal or shield/reference interface that may pass static continuity checks but drift under operating temperature or moisture.

**Alternatives:**
1. thermocouple element or compensation lead defect;
2. input module / cold-junction compensation fault;
3. grounding or shield termination creating common-mode interference;
4. genuine furnace temperature rise, which must remain live until independently checked.

### First diagnostic cut
Use an independent, appropriately rated temperature reference or a calibrated simulator at the approved input boundary, and compare the indication at the instrument input with the field value during the reported drift window. If the input value itself drifts, split the loop at a safe accessible boundary to localize field cable / junction versus instrument input. Do not disconnect live hazardous circuits or assume the furnace is safe based on the display alone.

The key discriminator is **whether the drift is already present at the instrument input or is introduced by the instrument / display side**.

### Prediction boundary
A gradual climb to maximum is not sufficient to identify thermocouple, cable, grounding or module as the exact cause. The source's “normal checks” are not treated as conclusive without knowing their test method and time window.

---

## C1180 — Horizontal machining-center automatic pallet exchange stops during hook extension
### Available facts
- A Swiss-made horizontal machining center frequently stops midway through pallet exchange.
- Sensors and switches were checked and reported normal.
- Computer control was reported normal.
- Hydraulic valves, solenoid valves and relief valve were also reported normal.
- The exchange hydraulic piston extends its hook toward the worktable, then motion stops and the next command is not executed; an alarm appears.

### Frozen diagnosis
**Top causal family:** physical pallet-hook / worktable engagement chain fails to reach its required mechanical state, despite the reported normal electrical and hydraulic components.

**Top physical-interface hypothesis (medium confidence):** hook-to-pallet / pull-stud / locating interface is misaligned, obstructed, worn or mechanically binding during engagement, causing the actuator to stall or fail to reach the expected end condition.

**Alternatives:**
1. cylinder stroke / linkage geometry or end-stop adjustment prevents full travel;
2. pallet positioning / clamping state is not mechanically achieved;
3. hydraulic flow under load is inadequate even though static valve checks pass;
4. a limit switch is actuated at the wrong point or its state is not seen under the actual exchange condition.

### First diagnostic cut
Do not repeat automatic exchange cycles or bypass interlocks. Under lockout and the manufacturer's safe maintenance procedure, inspect the hook, pallet engagement features and guide/locating surfaces for contact marks, burrs, deformation, chips and alignment. If no mechanical interference is found, compare cylinder motion / pressure behavior under the actual engagement load using approved test points and qualified personnel.

The first discriminator is **whether the hook physically binds at the engagement interface or travels freely but fails to satisfy the expected end-state**.

### Prediction boundary
The stated normal checks reduce but do not eliminate electrical / hydraulic causes; the exact hook or locating component is not knowable from the symptom alone.

---

## Round-level test
The cases test:
- mechanical positioning versus position confirmation (C307);
- sensor/field loop versus instrument-side drift (C720);
- actual mechanical engagement versus reported-normal control and hydraulic components (C1180).

Scoring will separately record exact initiating root, causal-family coverage, first-action quality, and whether the source itself confirms a root. No single-case pointer will be added from this round.
