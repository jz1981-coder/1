# C809 / C812 / C813 — Knife predictions frozen before answer reveal

This file freezes symptom-only hypotheses and one first action per case before consulting the diagnosis/repair rows. No case-specific answer has been read for this batch.

## C809 — Converter primary dedusting fluctuates; smoke escapes from furnace mouth
**Known facts:** Dedusting effect fluctuates during blowing; visible fumes escape at the furnace mouth. No fan speed, pressure, flow, damper position, differential pressure or leakage location is provided.

**Engine candidate set**
1. Unstable induced-draft source: fan speed/load, drive, impeller or inlet condition.
2. Leakage or bypass in the gas path downstream/upstream of the fan, including duct, expansion joint, isolation or inspection-door sealing.
3. Flow-resistance/geometry issue: deposits, blockage, damper or annular-gap condition.
4. Scrubber/spray or water-side condition reducing capture performance.
5. Instrumentation/control feedback mismatch causing an apparent or actual unstable draft setpoint.

**Knife first action — one boundary**
During a representative blowing interval, trend and compare the existing furnace-mouth negative pressure (or nearest reliable draft point) with fan operating speed/current at the same timestamp. Preserve the fluctuation waveform; do not immediately change damper or fan setpoints.

- Draft collapses while fan speed/current remains steady: prioritize gas-path leakage, bypass or resistance changes between fan and measurement point.
- Draft and fan speed/current move together: prioritize fan/drive/control stability and its command/feedback chain.
- Draft remains stable despite visible smoke: prioritize local capture geometry, hood/duct leakage and process-side smoke load.

Safety: do not enter ducts or open hot gas-path equipment online; use installed instruments and site procedures.

## C812 — Shear line sudden failure; upper shear blade fractured and liner damaged
**Known facts:** Shear and double-side-shear equipment failed suddenly; upper shear blade fractured and liner was damaged. No fracture surface, clearance, material, load or maintenance history is given.

**Engine candidate set**
1. Mechanical overload or impact from abnormal workpiece entry/positioning.
2. Blade-to-counterblade clearance, parallelism or alignment error causing edge impact/bending.
3. Blade material, heat treatment, fatigue crack or pre-existing damage.
4. Guide/liner or blade retention failure allowing abnormal movement and secondary collision.
5. Drive/actuation force or timing fault causing an abnormal cutting cycle.

**Knife first action — one boundary**
With the shear safely isolated and stored energy released, preserve the fracture surfaces and inspect the blade/liner contact geometry and retention points before cleaning, grinding or replacing parts. Record whether there are fresh matching impact marks, abnormal clearance/contact on one side, or evidence of progressive cracking.

- Fresh localized impact/contact marks with abnormal clearance or loose retention: prioritize alignment, retention and collision path.
- No abnormal contact but fracture shows progressive crack/fatigue features: prioritize blade material/heat-treatment/history and fatigue origin.
- Evidence of abnormal workpiece position or drive timing: retain process/actuation overload candidates and correlate with the last cycle record.

Do not restart merely after replacing the blade until clearance, alignment and retention are checked.

## C813 — Strip steering deviation in pickling section prevents normal speed increase at maximum strip width
**Known facts:** At the 1250 mm maximum strip width, strip deviation is too large to permit normal speed increase. No measured deviation direction, roll configuration, tension, tracking sensor state or line-speed dependence is supplied.

**Engine candidate set**
1. Geometric misalignment/non-parallelism of pinch, wringer or steering rolls.
2. Unequal roll surface condition, contamination, wear or crown causing lateral force.
3. Steering actuator/position feedback or control-loop bias.
4. Unequal strip tension or process load across the width.
5. Sensor mounting/measurement reference error.

**Knife first action — one boundary**
At a stable, low-risk line condition and within operating procedure, compare the strip's lateral position immediately before and after the relevant steering/wringer-roll group against the group's actual roll/actuator centerline and commanded steering position. Use existing tracking marks/sensors; do not adjust multiple roll stands at once.

- Strip enters centered but exits with a consistent lateral shift across the group: prioritize that group's roll geometry, surface condition and actuator response.
- Strip is already off-center on entry: move the diagnostic boundary upstream; do not attribute it to the local group.
- Actual actuator position disagrees with command or sensor indication: prioritize actuator/feedback calibration and linkage.

## Freeze constraints
- Engine maintains candidates and status; Knife proposes only the next discriminating action.
- One boundary, one observation window, one core comparison and explicit branches per case.
- No field result is assumed; every branch is pending until measured.
- These are symptom-only predictions, not claims of confirmed root cause.
