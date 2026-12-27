# Phase74 — Textile/Automation/Rotating Equipment 15-Case Blind First-Action Reveal and Score

Date: 2026-12-25  
Repository: `jz1981-coder/1`  
Branch: `redesign/knife-diagnostic-strategy-v2`  
Frozen actions: `blind_tests/PHASE74_TEXTILE_AUTOMATION_ROTATING_15_CASES_FROZEN_ACTIONS_2026-12-25.md`

## 1. Integrity and scoring

The first actions were committed before answer rows were opened. This is one answer-hidden first-pass run, not repeated independent sessions or multi-round technician execution.

- **Strong:** directly tests the physical boundary containing the recorded mechanism and has useful result branches.
- **Partial:** direction is related but misses an important discriminator.
- **Unscorable exact root:** the source provides multiple possibilities or no confirmed unique root; first-action quality can still be assessed.

## 2. Reveal and first-action review

| Case | Recorded mechanism/result | Frozen first-action assessment |
|---|---|---|
| C959 | Glass-reactor agitator noise/speed/leakage may result from impeller eccentricity/deformation or material wrap, bearing wear/lubrication, magnetic-drive friction or seal wear. The source gives multiple mechanisms and repair directions, not one confirmed cause. | **Strong first split; exact root unscorable.** Comparing command, motor/shaft speed, vibration, bearing and seal state correctly separates drive/torque, support and sealing boundaries. |
| C960 | Rotary-vane pump vanes had worn/chipped and pump-cavity sealing deteriorated; the pump/oil-tank interface seal hardened and cracked, causing noise, vacuum loss and oil leakage. | **Strong.** Isolated oil/seal inspection plus inlet vacuum, discharge restriction, temperature and noise directly targets the pump's internal and external sealing boundaries. |
| C961 | Draw-frame end-drive toothed belt meshing failed, transmitting periodic irregularity into roving and yarn. | **Partial.** Wavelength-to-roller/drive-ratio analysis is useful, but the frozen action did not explicitly inspect toothed-belt tooth engagement, tension and pulley condition as a candidate transmission boundary. |
| C963 | PLC multi-speed calculation overflowed a 16-bit signed value; the analog output became negative when the requested speed exceeded the valid range. | **Strong.** Comparing PLC AO command/value at the terminal with the drive input, reference and scaling directly distinguishes program arithmetic/output from wiring and drive input. |
| C964 | Roving-frame tube motor belt was loose, causing multiple-axis pulse-following alarms. | **Strong.** First-alarm order plus drive temperature, feedback and mechanical-load comparison correctly avoids assuming the drive itself is defective and leaves belt/drive transmission open. |
| C965 | Back-zone drafting grip/rotation failure made the sliver unstable before the front drafting zone. | **Strong.** Comparing affected and normal spindle drafting rollers, apron, pressure/gap, draft ratio and feed tension directly tests the recorded drafting boundary. |
| C966 | Twist-plate travel-limit switch contact position was insufficient because its bearing was damaged. | **Partial.** Twist-to-speed ratio is relevant, but the first action omitted twist-plate travel, limit-switch contact position and bearing freedom, which were the actual failure boundary. |
| C967 | Internal short in a five-color indicator lamp tripped the 24V supply. | **Strong.** Isolating downstream 24V branches and separating PSU failure from branch load is a sound first action; the shorted indicator would be found by branch isolation. |
| C968 | 24V bulk filter capacitor lost capacity; slow solenoid supply voltage fell, causing intermittent loom alarms. | **Strong.** Comparing multiple permissives and common supply/reference in the first failed event targets the shared 24V supply before replacing boards or sensors. |
| C969 | Let-off motor non-operation can be caused by tension-control failure or VFD fault; the source does not provide one confirmed final mechanism. | **Strong first split; exact root unscorable.** Command/enable/output/motor/brake/shaft comparison separates control, drive, motor and mechanical transmission. |
| C970 | VFD keypad STOP key leaked electrically, momentarily pulling down the main control-board voltage and causing intermittent non-response. | **Partial.** Capturing button input and drive state is useful, but the frozen action should explicitly compare keypad/front-panel connection with external-terminal control and inspect STOP-key leakage. |
| C976 | Dyeing-machine encoder failed, causing an unexpected stop during a dye batch. | **Strong.** Preserving the process state and first trip while comparing drive and encoder feedback correctly targets the position/speed feedback chain without discarding the wet-process batch state. |
| C979 | Task-number assignment failed due database critical-file, password and hardware-information issues; the public report does not identify one exact initiating cause. | **Strong first split; exact root unscorable.** Comparing task generation, host response, queue, communication and occupancy/resource mapping is the right separation. |
| C980 | Winding shaft blockage may involve motor power, clutch engagement, shaft-end material/dust or sensor false triggering; the source is a generic method article without a unique confirmed cause. | **Strong first split; exact root unscorable.** Isolated shaft freedom plus drive/brake/coupling/material-wrap inspection is a realistic first action. |
| C985 | RF arcing/reflected-power alarms involved contaminated Collector/Keeper electrodes and degraded RF-supply high-voltage filter capacitors; cooling-water scale aggravated waveform distortion. | **Strong.** Preserving the alarm and checking vacuum, matching network, RF cable/ground and chamber contamination before controlled testing directly separates peripheral from source/RF-supply faults. |

### First-action tally

- Strong: **12/15**
- Partial: **3/15**
- Weak: **0/15**
- Exact-root unscorable: **4 cases** (C959, C969, C979, C980).

Unscorable exact-root cases remain in the first-action denominator; they are not counted as exact-root hits.

## 3. Gaps exposed

1. Periodic textile defects require explicit mapping from defect wavelength to toothed-belt/pulley and roller transmission geometry.
2. Twist-plate/twist-setting faults require a physical travel chain: bearing freedom → plate travel → limit-switch contact → control response.
3. Intermittent VFD start failures require checking keypad STOP-key leakage and front-panel/control-board voltage, not only external start-button input.

## 4. Acceptance decision

**Not accepted as production Knife.** The 12/15 strong first-action result is another promising single-run result, but four cases cannot support unique exact-root scoring. The three partials are concrete decision-protocol gaps. The next phase should add those reusable branches and test them structurally, then proceed to a fresh holdout and repeated multi-round replay.
