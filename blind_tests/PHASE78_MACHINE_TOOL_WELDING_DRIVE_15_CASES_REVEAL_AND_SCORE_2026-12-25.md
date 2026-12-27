# Phase78 — Machine Tool/Welding/Drive 15-Case Blind First-Action Reveal and Score

Date: 2026-12-25  
Repository: `jz1981-coder/1`  
Branch: `redesign/knife-diagnostic-strategy-v2`  
Frozen actions: `blind_tests/PHASE78_MACHINE_TOOL_WELDING_DRIVE_15_CASES_FROZEN_ACTIONS_2026-12-25.md`

## 1. Integrity and scoring

The first actions were committed before answer rows were opened. This is one answer-hidden first-pass run, not repeated independent sessions or multi-round technician execution.

- **Strong:** directly tests the physical boundary containing the recorded mechanism and has useful result branches.
- **Partial:** direction is related but misses an important discriminating condition.
- **Unscorable exact root:** the source does not confirm one unique final mechanism; first-action quality can still be assessed.

## 2. Reveal and first-action review

| Case | Recorded mechanism/result | Frozen first-action assessment |
|---|---|---|
| C1004 | One main contactor pole was burned/deformed and its spring lost tension, producing single-phasing. | **Strong.** Phase supply, contactor pole continuity, winding and shaft freedom directly target the motor-hum/no-rotation boundary. |
| C1006 | Right-side crossbeam lift gearbox key was worn/deformed; the gear slipped, the right side did not follow, and the beam tilted and fractured at the column interface. | **Strong.** Securing the beam and comparing lift synchronization/support condition directs the first check to asymmetric lifting and the right-side transmission path. |
| C1008 | Z-axis gib clearance was too large and lubrication pump had failed, allowing spindle-box movement; Y-axis backlash also contributed to bore ovality. | **Partial.** Vibration versus spindle speed/contact and structural support checks are useful, but the first action should explicitly include Z-axis gib condition and automatic lubrication delivery before adjusting cutting parameters. |
| C1009 | A wire clip retaining the VI-axis detent ball broke; the ball no longer held the gear in mesh at 1600 r/min forward. | **Strong.** Selector-state, gear engagement and contactor/drive comparison correctly separates electrical control from a speed-specific mechanical gear-retention failure. |
| C1011 | A spring retaining the III-axis sliding gear's detent ball broke; the gear slowly disengaged under vibration/gravity at eight speed settings. | **Strong.** Comparing affected/unaffected speeds, current and gearbox engagement targets the speed-specific mechanical transmission rather than replacing the motor or drive. |
| C1014 | Newly ground guideways were in a run-in state; high static friction and difficulty forming an oil film made the handwheel heavy. | **Strong.** Comparing movement force along travel with lubrication delivery and guideway condition directly targets the friction/lubrication boundary. |
| C1015 | Spindle-bearing waterproofing was inadequate; coolant entered and damaged the spindle bearing and sleeve, producing surging, vibration and crawling. | **Partial.** The repair-history and system comparison is useful, but the first action should explicitly inspect coolant ingress and spindle-seal/waterproofing condition rather than treating the spindle as only a drive/geometry branch. |
| C1016 | Divider constant 24 was used for a 36-tooth, module-2 gear where 48 was required; other indexing components still needed exclusion. The forum reply did not provide a confirmed closure. | **Strong first calculation; exact root unscorable.** Reconstructing the kinematic chain and verifying the divider setting is the right first move; the source does not prove the final correction was validated. |
| C1018 | Uneven shaper feed/surface quality can arise from slide/rocker non-parallelism, gib/pressure-plate clearance, screw/nut backlash or ratchet-feed wear. | **Strong first split; exact root unscorable.** Comparing feed per stroke with actual table displacement and checking ratchet/screw/guideway branches correctly separates the feed mechanism from geometry. |
| C1020 | Reverse circuit KM3 normally-closed contact had poor connection, preventing KM4 from energizing; another case had welded KM3 main contacts causing automatic forward start at power-up. | **Strong.** Preserving power-up state and tracing button → contactor coil → interlock → main contacts directly tests both reverse failure and unintended start without random rewiring. |
| C1021 | Two push-stage MOSFETs failed and the 2.2Ω current-limiting resistor burned, preventing drive signals from reaching the main inverter devices. | **Strong.** Comparing auxiliary/control supply, enable, open-circuit output and protection state correctly narrows the fault from a running fan to the drive/gate stage. |
| C1022 | TIG high-frequency circuit's DC-blocking capacitor had very low capacitance, so no HF voltage was generated; manual welding still worked. | **Strong.** Comparing the common inverter path with TIG-specific gas, torch, HF and output paths directly isolates the feature-specific HF circuit. |
| C1024 | The 10kΩ current-setting potentiometer's high-resistance carbon track was worn, causing intermittent open circuit at high-current settings. | **Strong.** Comparing command reference and output across the full knob range correctly identifies a high-range-only control-reference fault. |
| C1028 | Cooling-water temperature rose during operation because no effective cooling tower/cooling capacity was provided; weld heat decreased and leakage defects accumulated. | **Strong.** Comparing good versus leaking welds over time with wheel temperature, cooling flow, current, force and overlap directly tests the time-dependent thermal boundary. |
| C1030 | Wire-feed motor driver MOSFET failed short/open in the drive path, leaving the feeder motor without controlled output. | **Strong.** Separating torch trigger/gas command from wire-feed enable, motor supply and motor freedom correctly isolates the wire-feed driver rather than the motor itself. |

### First-action tally

- Strong: **13/15**
- Partial: **2/15**
- Weak: **0/15**
- Exact-root unscorable: **2 cases** (C1016 closure not confirmed; C1018 generic multi-cause source).

Unscorable exact-root cases remain in the first-action denominator; they are not counted as exact-root hits.

## 3. Gaps exposed

1. Machining-center vibration/chatter diagnosis must include gib clearance and automatic lubrication delivery alongside spindle/tool vibration.
2. Recurrent machine-tool surging/crawling after repeated repairs must explicitly check coolant ingress and spindle waterproofing/seal design, not only drive and geometry.

## 4. Acceptance decision

**Not accepted as production Knife.** The 13/15 strong first-action result is a single-run alignment score, not exact-root hit rate or repeated-run stability. The two partials are actionable protocol gaps; the next phase should add those reusable branches and then continue fresh answer-hidden holdout and multi-round replay.
