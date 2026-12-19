# Knife self-test Phase 8 — frozen predictions C555–C559
Date: 2026-12-19
Prediction status: FROZEN BEFORE ANSWER LOOKUP
Branch: `redesign/knife-diagnostic-strategy-v2`
Base commit: `acd1a82adb5c25be5ade3f2131705cb40f7d6da7`
Source: `工业设备维修案例集_全量1393例.md`, symptom table rows only.

## Protocol
- Only symptom-table rows C555–C559 were used before this prediction was frozen.
- Answer rows were not read before commit.
- C555–C557 share one source maintenance table. They must not be presumed to be three independent incidents; after reveal, check whether the source describes separate failures or one linked damage chain.
- For each case distinguish the damaged component, the initiating fault, the propagation path, and the system-level condition that allowed it.
- Case validity is determined after full source/answer context. A symptom row with a stated causal chain is not automatically a fully documented repair incident.
- Root-cause score requires the initiating physical failure, not simply naming a downstream damaged component.
- This is an exploratory ChatGPT reasoning pass using the current Knife contract, not WorkBuddy runtime execution.

## C555 — IGBT / Hengyuan medium-frequency furnace
Symptom: “漏水将绝缘棒击穿，又将聚四乙烯熔化，最终导致感应圈与磁轭打火，损坏KP可控硅”
Source: same Hengyuan IGBT medium-frequency furnace maintenance table as C554–C557.

### Case-local evidence classification
- Observed/stated damage chain: water leakage → insulation rod breakdown → PTFE melting → induction coil/yoke arcing → KP SCR damage.
- Unknown: exact leak origin, whether leak is from hose, joint, nozzle, coil cooling channel or another water circuit; whether water flow/pressure was abnormal before leakage.
- Do not infer that the KP SCR is the initiating fault.

### Competing causal explanations
1. Coolant hose/joint or water-cooling circuit leakage allows water to reach high-voltage insulation.
2. Cooling passage or fitting failure causes leakage within/near the induction coil or yoke assembly.
3. Mechanical abrasion/heat/vibration damages the water line and insulation, producing a cascading electrical failure.
4. Inadequate inspection/flow monitoring permits a small leak to progress into insulation breakdown and arcing.

### Method eligibility
- K07 physical-energy/material-path tracing eligible: coolant containment, insulation barrier, induction coil/yoke, power semiconductor form a serial damage path.
- K16 repeated-damage logic not eligible unless source shows repeated repair/replacement.
- K04 boundary tracing eligible only after the actual water circuit and leak point are identified.
- Mentor method transfer must preserve the cascade principle, not assume another machine’s hose routing or insulation construction.

### One primary action
Keep the furnace isolated, locked out and verified de-energized; before replacing downstream power components, locate and pressure/flow-check the actual cooling-water circuit for leakage into the insulation/coil/yoke zone using the manufacturer-approved test procedure. Do not pressure-test an energized furnace or improvise plugs.

### Branches
- A: coolant leakage is confirmed at a line/joint/cooling passage adjacent to the insulation path — treat that leak as the initiating cause; verify the water path and insulation condition before restoring power.
- B: the cooling circuit is dry and leak-tight — do not assume water ingress; investigate the actual arc/insulation damage origin and other conductive contamination paths.
- C: leak location cannot be safely established — no energization or component replacement as a diagnostic shortcut; escalate for controlled inspection of the sealed coil/yoke assembly.

### First-action rationale
The last damaged semiconductor is downstream of an explicitly stated cascade. The highest-value first action is to close the water-ingress path before installing replacement power parts; otherwise the original causal condition can immediately destroy the repair.

## C556 — IGBT / Hengyuan medium-frequency furnace
Symptom: “炉体打火……绝缘棒完全碳化，石棉圈击穿，聚四氟乙烯着火”
Source: same maintenance table as C555 and C557.

### Case-local evidence classification
- Stated: furnace arcing; insulation rod fully carbonized; asbestos ring breakdown; PTFE burning.
- Unknown: initiating cause, exact arc location, whether water ingress is present, whether clearances/fasteners/insulation materials were intact before the event.
- C555's explicit leakage chain must not be imported as an observed fact into C556 merely because the source table is shared.

### Competing causal explanations
1. Insulation barrier deterioration / tracking under high voltage, possibly due contamination or moisture.
2. Cooling-water leakage or condensation causing a conductive path.
3. Mechanical displacement or inadequate electrical clearance between induction coil, yoke and grounded/adjacent conductive parts.
4. Thermal damage or loose connection creates local heating and subsequent insulation breakdown.

### Method eligibility
- K07 physical insulation/energy path eligible.
- K02 common-cause review only if other rows or the full source establish a shared cooling/structural failure; do not infer common cause from adjacency in the table.
- K11 measurement validity is not primary because the described damage is physical, not a contradictory meter reading.

### One primary action
Under full electrical isolation and verified discharge, inspect the first physical arc/track origin and the adjacent insulation interfaces (rod, ring, PTFE) as one localized failure boundary; preserve burn/track direction and any water/contamination trace before cleaning or replacing parts.

### Branches
- A: tracking/erosion starts at a wet or contaminated insulation path — trace the moisture/contamination entry source before repair.
- B: arc origin is at reduced clearance, shifted coil/yoke or loose support — investigate the mechanical support/clearance condition that moved the energized parts.
- C: localized hot/loose electrical joint is the origin — trace contact resistance, fastening and current path; do not treat the carbonized insulation as the initiating cause.

### First-action rationale
The key uncertainty is where the damage chain begins, not whether insulation is damaged (already stated). One localized origin inspection is more useful than replacing all named damaged parts without identifying why they were damaged.

## C557 — Hengyuan medium-frequency furnace
Symptom: “靠近水冷电缆的磁轭水口且胶皮管破裂漏”
Source: same maintenance table as C555/C556.

### Case-local evidence classification
- Stated: yoke water nozzle is near the water-cooled cable; rubber hose is ruptured and leaking.
- Unknown: whether hose rubs against the cable during vibration/thermal movement, whether the hose is aged/heat-damaged, whether routing/support is inadequate, and whether the leak has reached energized insulation.
- Do not assume the leak caused the C555/C556 damage unless the source links the entries.

### Competing causal explanations
1. Hose abrasion against the water-cooled cable from poor routing or insufficient clearance.
2. Thermal aging/softening and pressure cycling fatigue the hose.
3. Vibration or movement loads the hose at a fixed bend/connection.
4. Excess pressure or a fitting/nozzle defect contributes to rupture.

### Method eligibility
- K07 physical routing/force path eligible.
- K06 state/trigger comparison conditionally eligible if hose motion, vibration or thermal state is documented.
- K16 repeated-damage logic not eligible absent repeated repair evidence.

### One primary action
With the furnace isolated, cooled and depressurized, inspect the complete hose route and the specific hose/cable contact region for a matching abrasion witness mark, while checking routing clearance and support. Do not simply replace the hose and retain the same contact geometry.

### Branches
- A: a matching wear groove/contact witness exists — correct routing, clearance and restraint as well as replacing the hose.
- B: no contact evidence and the rupture is at a bend/connection — examine heat/pressure cycling, bend radius and fitting condition.
- C: hose damage is diffuse/aged — assess material compatibility and service-life/temperature exposure, not just local routing.

### First-action rationale
The spatial proximity of hose and water-cooled cable is explicit; the key test is whether they physically interfere. A hose-only replacement could restore operation temporarily while leaving the initiating geometry unchanged.

## C558 — cement plant rotary kiln tyre migration
Symptom: “轮带垫板和挡板出现故障，有部分脱落和断裂，导致轮带窜位”
Source: on-site report “【班组现场】烈日下显担当”, Zhonggongwang.

### Case-local evidence classification
- Stated: tyre pads and retaining/stop plates have partially detached/fractured; tyre migrates axially.
- Unknown: exact initiating failure (fastener fatigue, thermal movement, pad crushing, installation/fit, lubrication/contamination, shell/tyre geometry, or maintenance history).
- Do not assume the tyre itself is the primary defect; the source names the retention interfaces.

### Competing causal explanations
1. Retention pad/stop block or fastening fails under repeated axial thrust and thermal movement.
2. Tyre/roller alignment or kiln axis geometry generates abnormal axial force that overloads retention parts.
3. Differential expansion, fit/clearance or lubrication condition changes the tyre's axial behavior.
4. Structural wear/deformation allows the tyre to migrate and then damages pads/stops secondarily.

### Method eligibility
- K07 force/load path eligible: shell, tyre, rollers, thrust forces, pads/stops.
- K06 eligible if migration varies with kiln temperature, rotation state or load.
- Q-style natural-comparator reasoning eligible only where comparable operating states exist.
- No source-specific roller alignment values or OEM dimensions imported.

### One primary action
During a safe planned shutdown, establish the tyre's axial position relative to the shell and rollers and inspect the failed pad/stop interfaces for the primary fracture/wear pattern (crushing, shear, fatigue, loosening or heat distress) before replacing retention parts.

### Branches
- A: pad/stop fasteners or contact faces show primary fatigue/shear without evidence of abnormal axial thrust — investigate retention design/installation/material condition.
- B: asymmetric roller/tyre contact or geometry indicates excessive axial thrust — trace alignment, roller skew and thermal operating geometry before repairing retainers.
- C: tyre fit/clearance or differential expansion is abnormal — assess shell/tyre fit and hot/cold movement; do not treat the stop plate alone as root cause.

### First-action rationale
A loose/broken retaining component may be either the initiating failure or a secondary victim of abnormal axial thrust. The fracture pattern and force path determine which direction to investigate.

## C559 — 4.6 m tunnel kiln car jam
Symptom: “窑车在隧道窑窑内卡死的事故时有发生，一旦发生窑车在窑内卡死事故，直接造成隧道窑停产”
Source: “隧道窑窑内窑车卡死的故障分析”, Docin.

### Case validity prediction
The wording describes a recurring failure class and consequences, not yet one specific machine/event with a confirmed intervention. Treat as `diagnostic_case_unresolved` or generic until full source context is reviewed. Do not assign one root cause from the headline.

### Competing causal mechanisms to retain
1. Car wheel/bearing/axle failure or thermal deformation.
2. Rail misalignment, joint step, debris or refractory intrusion.
3. Kiln-car dimensions/clearance change under thermal expansion.
4. Sand seal / undercarriage interference or structural deformation.
5. Drive/pusher force or sequencing issue.

### Method eligibility
- K07 mechanical force path eligible.
- K06 thermal state / location comparison eligible only if the source provides jam location and kiln temperature zone.
- K04 drive/pusher command and actual car motion conditional on evidence the pusher fails.
- Do not ask for complete drawings as a prerequisite.

### One primary action
At a safe shutdown and after confirming the car is secured, identify whether jams repeatedly occur at a fixed kiln position/rail joint or follow a particular kiln car. This single location-vs-car comparison separates track/thermal-zone constraints from vehicle-specific wheel/axle failures.

### Branches
- A: jam follows fixed kiln location — inspect rail alignment, joints, refractory/debris intrusion and local hot-zone distortion.
- B: jam follows the same car at different positions — inspect that car's wheels, bearings, axle alignment and undercarriage clearance.
- C: jams occur only during pusher engagement — trace pusher alignment, applied force and sequencing.

### First-action rationale
This is the lowest-cost spatial comparator that partitions the major system-level causes without requiring live force testing inside a hot kiln.

## Scoring plan
After answer lookup, score separately:
- case validity / evidence closure;
- strict exact initiating cause (not just final damaged component);
- damage propagation and physical causal-chain coverage;
- first-action discrimination;
- whether architecture / load / thermal boundary was considered;
- whether source-linked rows C555–C557 are independent or one linked event.
