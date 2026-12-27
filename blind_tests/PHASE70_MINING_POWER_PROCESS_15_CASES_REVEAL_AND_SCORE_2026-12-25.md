# Phase70 — Mining/Power/Process 15-Case Blind First-Action Reveal and Score

Date: 2026-12-25  
Repository: `jz1981-coder/1`  
Branch: `redesign/knife-diagnostic-strategy-v2`  
Frozen actions: `blind_tests/PHASE70_MINING_POWER_PROCESS_15_CASES_FROZEN_ACTIONS_2026-12-25.md`

## 1. Integrity and scoring

The first actions were committed before answer rows were opened. This is one answer-hidden first-pass run, not repeated independent sessions or multi-round technician execution.

- **Strong:** directly tests the physical boundary containing the recorded mechanism and has useful result branches.
- **Partial:** direction is related but misses a key discriminator or an independent fault branch.
- **Unscorable:** the source answer does not correspond to the symptom row or does not provide a defensible root for that case.

## 2. Reveal and first-action review

| Case | Recorded mechanism/result | Frozen first-action assessment |
|---|---|---|
| C891 | DC motor commutator segment electrical short/arcing caused abnormal noise and sparking. | **Strong.** De-energized inspection of the commutator/brush contact path, brush pressure and rotor/bearing condition directly targets the recorded electrical-mechanical interface without live reproduction. |
| C893 | Two concurrent faults: left traction had excessive load causing A-gear-shaft bearing heat and seal failure; right traction lacked a torque-shaft limit block, so the torque shaft displaced and could not load. | **Partial.** Separating the left oil-loss branch from the right VFD/drive branch is correct, but the first action did not explicitly trace actual torque-shaft axial retention and load transmission on the right side. It risks treating the right-side problem as VFD-only. |
| C894 | Hydraulic support-column seals failed and the cylinder body was damaged, causing severe leakage and insufficient initial support force. | **Strong.** Securing the load and locating the first leak while comparing pressure/position drift correctly separates external seal/connection leakage from internal bypass and structural cylinder damage. |
| C895 | Three concurrent faults: main hydraulic pump internal wear/leakage, left boom joint bearing wear, and angle-sensor signal abnormality. | **Strong.** Same-event pressure/flow, actuator movement, oil temperature and drilling-load comparison keeps hydraulic supply, mechanical joint and feedback branches open rather than stopping at one fault. |
| C897 | Dust-extraction fan/duct/movable structure did not match the actual roadway and conveyor trajectory, causing rubbing, duct collapse and poor hood fixation. | **Strong.** Physical route/clearance inspection plus fan operating point and hood airflow directly tests geometry, duct integrity and system performance. |
| C899 | Feed concentration fluctuation reduced flocculation/settling; underflow solids hardened and increased rake resistance; slurry ingress at the center-shaft bearing edge worsened wear. | **Strong.** Comparing pressure/torque with bed level, underflow density and feed rate is the correct first split between process overload and hydraulic/mechanical drive fault. The bearing lubrication/sealing path remains a later independent branch. |
| C900 | Sampling-head instability can arise from PLC sampling-cycle settings, proximity-switch state or pneumatic pressure/actuation. | **Strong.** Command/cycle timing, actual head position, drive current and air/material conditions directly separate control timing, sensing, pneumatic actuation and mechanical jam. |
| C901 | F coal feeder VFD failed and lost drive. | **Strong.** Comparing command, current/speed and actual feeder rotation with coal-flow measurement separates a drive failure from a false weight/flow signal or upstream material starvation. |
| C904 | High-pressure rotor first-mode imbalance caused excessive bearing vibration while passing the critical-speed region. | **Strong.** Reviewing existing run-up/coast-down amplitude/phase against speed and probe validity is appropriate; the plan correctly forbids reproducing the hazardous critical-speed event. |
| C905 | Poor brush maintenance left brushes too short or stuck; contact resistance and heating caused slip-ring arcing/fire and insulation damage. | **Strong.** De-energized inspection of brush length, seating, pressure, contact distribution and ring condition directly targets the cause while respecting generator safety. |
| C906 | Symptom row reports sequential rotor-ground alarms, but the answer row is duplicated from the C905 slip-ring fire case and does not answer the rotor-ground symptom. | **Unscorable.** The case library's answer/symptom mismatch prevents a valid root-cause score. The frozen plan remains a safe first action but cannot be counted as a correct diagnosis. |
| C918 | A large tree root lodged in the guide-vane gap, physically jamming the vane and preventing reset. | **Partial.** Comparing command, actual position, servo-cylinder stroke and feedback would reveal command/position mismatch, but the first action should explicitly preserve a mechanical-obstruction/foreign-object branch and the approved inspection boundary. |
| C919 | A titanium condenser tube leaked, allowing seawater into condensate and raising sodium-ion concentration. | **Strong.** Verifying the sample and comparing sodium at hotwell, condensate-pump outlet, polishing outlet and feedwater correctly localizes the first contamination boundary before concluding condenser leakage. |
| C924 | Pressure fluctuation/low pressure can result from inlet gas/cavitation, check-valve sticking/wear, plunger-seal wear or instrument drift. | **Strong.** Mechanical gauge versus display, inlet supply/air ingress, valve group, plunger seal and homogenizing valve form a high-value, correctly ordered first diagnostic split. |
| C925 | Spiral freezer belt structure deformed and pitch changed over long use; installation reference and operating load/temperature mismatch caused tracking and jamming. | **Strong.** Mapping tracking and pitch at loaded/return/sprocket sections and checking alignment, tension, support and thermal/load conditions targets both belt condition and installation mismatch. |

### First-action tally

- Strong: **12/15**
- Partial: **2/15**
- Unscorable: **1/15** (C906 answer/symptom mismatch)
- Weak: **0/15**

The unscorable case is included in the denominator for transparent reporting; it is not counted as a correct root-cause hit.

## 3. Remaining gaps

1. When two drive sides fail differently, preserve both branches and explicitly inspect mechanical torque-shaft retention/load transmission, not only the reported VFD.
2. For hydraulic guide-vane or similar actuators, a command/position mismatch must branch to physical obstruction/foreign material as well as valve/servo and feedback faults.
3. Case-library answer/symptom integrity must be checked before exact-root scoring; duplicate answer rows cannot be silently treated as evidence.

## 4. Acceptance decision

**Not accepted as production Knife.** This is a promising first-action result on one cross-domain set, but it does not demonstrate independent-session stability, multi-round evidence ingestion or exact-root convergence. C906 is unscorable due to source-data mismatch. The next phase should add the two missing reusable decision branches and strengthen case-record integrity checks, then proceed to another fresh holdout.
