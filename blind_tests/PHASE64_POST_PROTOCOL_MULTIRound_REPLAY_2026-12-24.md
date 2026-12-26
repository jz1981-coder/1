# Phase64 — Post-Protocol Multi-Round Replay of Previously Exposed Cases

Date: 2026-12-24  
Repository: `jz1981-coder/1`  
Branch: `redesign/knife-diagnostic-strategy-v2`  
Type: Answer-aware retrospective replay. These cases are not counted as blind holdout.

## 1. Purpose

Replay earlier failures/partials after adding:
- coupled-motion and feedback signal-integrity gates;
- explicit energy-medium assessment;
- airflow/exhaust, pneumatic cylinder/tool-release and refrigeration protocols;
- NC/PLC boot, stuck-input, reference-recovery and software-version protocols;
- servo commissioning, supply-voltage, bearing/load and common-power protocols.

The answer rows were already exposed in earlier phases. This is a strategy-path audit, not a new blind accuracy result.

## 2. Multi-round replay records

| Case | Round 1 — highest-value action | Round 2 — branch and physical isolation | Round 3 — closure evidence | Replay result |
|---|---|---|---|---|
| C1413 | Mark motion-phase dependency; map every cable/hose/feedback path physically carried by Z before testing the alarmed hydraulic/C1 subsystem. | During an approved safe Z movement, monitor R-axis feedback in the natural fault window; static continuity alone is insufficient. If signal drops, isolate and inspect the R feedback connector/pin and flexing cable section. | Repair the open H-pin/contact and secure the moving cable path; verify feedback through the full Z travel and R-axis operation without recurrence. | **Strong after coupled-motion gate.** The original pressure-first action is rejected because it does not resolve the coupled path. |
| C1418 | Perform a C-axis feedback installation review covering connector contact, cable flex, moisture, shield termination, PE bonding, power/feedback separation and source/receiver signal state. | The recorded defects are preserved as concurrent causes: PE connected at the wrong point, scale shield not grounded, and power/feedback cables co-routed. Correct each documented installation defect under isolation. | Verify PE bond and shield continuity per machine requirements, confirm separated routing, then test servo feedback during normal motion and the original alarm window. | **Strong after full feedback matrix.** The earlier partial action omitted PE bonding; the new seven-dimension review prevents silent omission. |
| C1303 | Identify the actual control-air source and verify whether the takeoff is downstream of the dryer; sample/check moisture at the point of use. | Wet upstream air explains corrosion/sticking in the changeover valve actuator. Verify the solenoid command and actual valve-spool transition after restoring dry/clean air. | Confirm both vessels change over through repeated normal cycles and no actuator sticking recurs. | **Strong after energy-medium/pneumatic protocol.** |
| C1307 | For fan vibration/noise with dust backflow, observe flow direction and non-return valve closure at shutdown before focusing only on bearing vibration. | Isolate the fan, inspect the inlet check valve seal and dust path; the recorded failure is loss of check-valve sealing and reverse dust flow. | Repair/replace the sealing element and verify no reverse flow or dust accumulation during stop/start cycles. | **Strong after airflow/backflow protocol.** The original bearing-vibration-first action is rejected as incomplete. |
| C1375 | Compare unclamp command, cylinder stroke and the actual drawbar/collet release result in one tool-change event. | Cylinder pressure/stroke is present but the collet does not open; inspect the mechanical push rod/drawbar and spring-collet interface. | Repair the bent push rod/collet interface and verify actual tool release plus confirmation input over repeated tool changes. | **Strong after pneumatic/tool-release protocol.** Cylinder movement is not treated as proof of unclamping. |
| C1376 | Compare automatic sequence command with cylinder return time and exhaust behavior during the second tool change. | The recorded cylinder seal failure explains slow return; inspect the actuator and return chamber/exhaust rather than changing PLC timing first. | Replace the failed seal, confirm normal cylinder return time and repeated automatic double changes. | **Strong after pneumatic-cylinder protocol.** |
| C1377 | At the natural 60° pause, check cylinder command, actual travel and exhaust backpressure/silencer state. | The recorded muffler blockage creates exhaust backpressure and slows the cylinder; clear/replace the silencer under depressurization. | Verify the arm completes the full travel and the next-step input changes normally. | **Strong after pneumatic exhaust protocol.** |
| C1378 | Declare the energy medium as compressed air for the air-hydrostatic system; compare compressor/valve command with actual manifold pressure. Do not call it a hydraulic pump. | No pressure: trace the compressor suction/discharge path and valve 5 solenoid state; the recorded failure includes a failed valve-5 coil and insufficient compressor suction. | Restore the solenoid/compressor path and verify hydrostatic pressure at the approved point under the normal load. | **Strong after energy-medium gate.** The initial “pump” assumption is rejected. |
| C1343 | Compare drive input AC voltage and DC bus with PROFIBUS node diagnostics in the same fault state. | The recorded input voltage was 406V, above the equipment's intended range; the node alarm was a symptom of the supply condition, not proof of a bus cable defect. | Correct transformer output to the equipment's specified range and verify stable input/bus values with no recurring node/current-detection alarms. | **Strong after servo supply/load protocol.** |
| C1353 | Capture enable, torque/current, actual speed and following error; if current rises with speed lag, inspect motor mechanical load under isolation. | The recorded rear motor bearing had lost lubrication and was damaged; repair the bearing rather than replacing the amplifier or encoder first. | Reassemble, calibrate encoder zero as required, then verify current, speed and following error under controlled load. | **Strong after servo supply/load protocol.** |
| C1435 | Treat free X-axis movement as a feedback/holding safety concern; secure the axis, then verify encoder +5V at the CNCA1 interface and connector contact. | The recorded CNCA1 5V pin solder joint was open; inspect/repair the connector interface and confirm the encoder supply under load. | Verify encoder feedback, servo-ready/holding state and axis position through a controlled test. | **Strong after feedback-integrity protocol.** The earlier brake-only action is insufficient and would fail the full feedback review. |
| C1437 | When PLC remains alive but multiple drive modules are dark, measure the common E/R bus and compare module LED/ready states before inspecting the LCD. | E/R bus was 0V due the X/Y dual-axis power-amplifier module failure; isolate the branch under the documented discharge procedure. | Replace/repair the failed module, verify common bus recovery and all drive modules' ready state before normal machine operation. | **Strong after common-power protocol.** |
| C1427 | When all axes are disabled but DC bus and reported enable states appear normal, inspect the documented shared power-module bridge/jumper/interconnect under isolation. | The recorded bridge link between the power-module terminals was broken. | Restore the correct factory link and verify all axis enable/motion states with safety limits intact. | **Strong after common-power bridge-link rule.** |
| C1428 | Obtain a command/actual displacement pair and explicitly verify metric/imperial units and axis scale against the machine backup. | The recorded unit parameter had switched from metric to imperial. | Restore the correct machine-specific unit setting and verify a known displacement without changing unrelated compensation. | **Strong after positioning/scale protocol.** |
| C1429 / C1431 | After motor repair/commissioning, verify phase sequence and commanded-versus-actual rotation direction under an approved low-speed test before changing drive parameters. | The recorded motor armature phase sequence was reversed. | Correct the wiring under isolation, then verify direction, current and following error in controlled commissioning. | **Strong after commissioning protocol.** |

## 3. What this replay establishes — and what it does not

Established:
- The new generic contracts describe a physically coherent action sequence for the previously observed failure families.
- Several former partial/failed first actions are now explicitly blocked or redirected: alarm-axis anchoring, feedback-only checks without PE/shield review, filter-only assumptions, pump/hydraulic assumptions for compressed-air systems, display-only assumptions when the common drive bus is down, and parameter changes without version/backup identity.

Not established:
- The model has not yet generated all of these plans through an independently deployed Knife runtime on unseen cases.
- The replay uses known answers and therefore cannot count as blind accuracy.
- No technician execution receipts or Engine evidence-state transitions were produced in this replay.
- No repeated independent-session stability test or site trial was performed.

## 4. Acceptance

**Not accepted as production Knife.** This is an answer-aware multi-round strategy audit only. The next validation must be a new answer-hidden holdout set against the latest contract, followed by full multi-round execution-state replay and independent repeated-run stability verification.
