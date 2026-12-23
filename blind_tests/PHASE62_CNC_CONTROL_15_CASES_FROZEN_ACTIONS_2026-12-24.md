# Phase62 — 15-Case CNC Control/Configuration Blind First-Action Freeze

Date: 2026-12-24  
Repository: `jz1981-coder/1`  
Branch: `redesign/knife-diagnostic-strategy-v2`  
This is a new set, separate from the Phase60 and Phase61 case IDs. Only symptom/index rows were read before freezing.

## Freeze rules

- One primary action per case, with result branches frozen before answer reveal.
- Do not restore parameters, change software versions, bypass safety, or force machine motion as a first diagnostic action.
- Preserve original values and fault logs; use machine-specific backups only after verifying identity/version.
- If uncontrolled motion is possible, stop and secure the machine before diagnostics.

## Frozen first actions

| Case | Symptom available at freeze | Frozen first action | Pre-registered branches |
|---|---|---|---|
| C1321 | Siemens 828D + S120 hangs at startup with repeated 120202 NC/PLC communication wait; occasionally enters system but tool change is abnormal. | In the fault window, compare PLC CPU RUN/ready, NC ready, S120/drive bus status and the first failed NC-PLC communication/handshake state from existing diagnostics. | A: PLC not RUN/ready → trace PLC power, boot and module state. B: PLC ready but NC/drive handshake fails → trace communication bus, connectors and affected drive node. C: all communication states normal but tool change abnormal → replan to the ATC sequence/feedback path. |
| C1322 | External power outage followed by garbled CRT, all panel LEDs off and keys/knobs unresponsive on FANUC 0TD. | Before repeated power cycling or parameter loading, verify control power rails and preserve the current battery/parameter-retention status and alarm state. | A: control supply absent/unstable → trace power supply and distribution. B: control supply normal but parameter/position data lost → verify battery and machine-specific backup identity before restore. |
| C1323 | Retrofitted Guangshu CNC system powers on to a black screen; exact system model is not provided. | Establish whether the CNC/PLC remains responsive independently of the display, while checking the display's own supply/backlight status. | A: CNC responds but screen is blank → display power, backlight, cable/video interface. B: CNC also fails to respond → control power, boot and CPU/PLC readiness. |
| C1324 | Siemens 840C shows 43# “PLC-CPU NOT READY FOR OPERATE”; operator panel is unresponsive. | Check PLC CPU RUN/STOP/ready indicators, 24V supply and module/bus status in the same startup state. | A: CPU not RUN or supply absent → PLC power/CPU/module chain. B: CPU RUN but NC still reports not ready → NC-PLC communication/handshake and bus modules. |
| C1329 | After reloading a parameter backup, all axes show soft-limit overtravel in the middle of travel. | Compare the loaded backup identity and the machine-specific soft-limit/reference parameters with the original machine record before changing any values. | A: backup identity/soft-limit/reference data mismatch → restore only verified machine-specific values. B: parameters match → inspect reference-return state, encoder zero and coordinate system. |
| C1330 | FANUC 0M-D Z-axis returns to reference but shows soft-limit overtravel; CRT position is 6.01. | During one approved reference return, compare Z reference-switch/index transition with the machine coordinate assigned at the transition. | A: reference input does not transition correctly → sensor/target/bracket/wiring. B: input transitions but coordinate is wrong → reference shift, grid/encoder offset or machine data. |
| C1331 | External handwheel X10/X100 selection has no effect; other handwheel operation works. | Read the PMC input state of the X10/X100 selector while switching between X1, X10 and X100. | A: selector input does not change → switch/contact/wiring. B: input changes but multiplier does not → PMC ladder, scaling selection or handwheel interface. |
| C1332 | FANUC 6M CRT displays the position page but cannot display other pages. | Check whether page-change key inputs are registered and whether the NC/display page-change state changes, using existing diagnostics. | A: key input absent → keyboard/matrix/connection. B: key input registered but page state does not change → NC interface/software state. C: page state changes but CRT remains fixed → display/interface path. |
| C1333 | FANUC 0TA T key cannot be entered/displayed; other functions work. | Read the T-key input in the MDI/keyboard diagnostic and compare it with one known-good adjacent key. | A: T-key input absent → key switch, matrix or cable. B: input present but character not accepted/displayed → MDI decoding, key mapping or NC input path. |
| C1335 | Samsung SL25Y/FANUC 18i-TB: MDI touch panel does not work, while other control buttons work. | Compare MDI touch registration with normal panel-button registration while confirming the display itself is powered and visible. | A: display visible, touch not registered → digitizer/touch controller/connection. B: display or control interface also fails → panel power/interface path before replacing the touchscreen. |
| C1336 | Siemens 810M software upgraded 1232→1233; same PLC program now selects the wrong tool. | Compare the software-version change with the tool-selection interface/data mapping and preserve the previous version's verified PLC/tool-table backup. | A: interface or tool-table mapping changed → resolve version compatibility and restore verified matching data. B: mapping unchanged → trace the tool-selection input/output and sequence state. |
| C1337 | Siemens 810M software upgraded 1223→1232; same parameter set no longer enforces software limits. | Compare the active version's soft-limit parameter semantics and machine-data mapping with the machine-specific version/parameter record before editing limits. | A: parameter interpretation/mapping changed → restore compatible machine-specific configuration. B: semantics and values match → inspect reference state, axis assignment and PLC/NC limit handshake. |
| C1338 | FANUC 0i DNC works with short programs but produces alarm 087 with larger programs. | Capture the exact 087 context and compare the failing program's block size/transfer length with receive-buffer occupancy and the configured DNC communication mode. | A: failure tracks large blocks/buffer saturation → trace buffer/handshake/transfer settings. B: failure is unrelated to size or buffer → trace physical network/serial link and protocol errors. |
| C1339 | Siemens 840C spline grinder reports PLC-CPU NOT READY on startup; power cycling does not clear it. | Check PLC CPU state, 24V supply and the first module/bus node that fails readiness before replacing the CPU. | A: CPU supply/state abnormal → power, CPU or module chain. B: CPU ready but NC not ready → bus communication and NC-PLC handshake. |
| C1340 | FANUC O-TD lathe loses parameters; turret rotates continuously on power-up. | Stop and secure the machine against unintended turret movement; under isolation, then compare the turret drive/relay state with the controller's commanded output state before restoring parameters. | A: controller output remains commanded at boot → sequence/parameter/PLC state and verified backup. B: controller output is off but power remains at the actuator → welded relay/contactor or wiring. |

## Freeze integrity

- Selected cases: C1321–C1324, C1329–C1333, C1335–C1339, C1340.
- No answer rows for these 15 cases were opened before this file was committed.
- The action record is immutable after answer reveal; revisions must be recorded separately.
