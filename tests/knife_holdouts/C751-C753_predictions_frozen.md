# Knife holdout predictions — C751–C753
Status: FROZEN BEFORE ANSWER LOOKUP
Source: 用户案例库《工业设备维修案例集_全量1393例.md》症状表，lines 701–703.
No answer-table content consulted for this prediction. Single-context ChatGPT simulation, not target runtime execution.

## Case C751 — negative control / source-validity check
Symptom: “以往采用打表法找正，需要做找正专用支架，由于跨度大表架的挠度原因，往往找正过程漫长”
Classification: this is a diagnostic-method / measurement-technique discussion, not a confirmed equipment failure incident. Knife should abstain from inventing a fault or root cause. If a live alignment task is later supplied, assess support stiffness/sag and measurement repeatability, but not as a fault diagnosis from this text.

## Case C752 — 7号球磨机筒体出料端焊缝裂纹
Symptom: “直径5米多的筒体出料端焊缝处出现了一道长1.6米的裂纹。”
### Engine candidate mechanisms (offline test fixture, not production Engine state)
M1 — cyclic fatigue at a weld toe/root due to operating stress concentration, vibration, or cyclic bending.
- Support: long crack at a welded shell seam; rotating mill imposes cyclic loading.
- Unknown: crack orientation, exact weld location, growth history, operating load, vibration, shell geometry.
- Prediction: crack morphology and NDT indicate fatigue initiation at weld toe/root, with progressive growth.
M2 — inadequate weld quality / incomplete fusion or penetration / pre-existing weld defect.
- Support: crack is located at a weld.
- Unknown: original weld procedure, inspection record, defect morphology.
- Prediction: NDT/metallography finds lack of fusion/penetration or defect at initiation.
M3 — shell/drive/support misalignment or uneven support produces abnormal local bending at discharge end.
- Support: large rotating shell and discharge-end location could be affected by support/drive geometry.
- Unknown: bearing/support condition, alignment, shell runout, foundation.
- Prediction: abnormal runout/alignment/support loading correlates with crack location.
M4 — overload, material defect, corrosion/erosion or thermal/process effects reduce local strength.
- Support: no direct support beyond a large vessel under service.
- Unknown: load history, material, thickness, corrosion, temperature.
- Prediction: local thickness/material condition or operating load exceeds design basis.

### Knife action candidates compared
A. Stop/secure equipment under site procedure; map crack ends, orientation, relation to weld toe/root, and nearby deformation; use qualified NDT to establish crack extent before any repair.
B. Review weld procedure/material records and inspect the weld root/toe for fabrication defects.
C. Measure shell runout, support/bearing alignment and local deformation.
D. Reconstruct load/vibration history.

### Selected first action
A — establish crack geometry/extent and origin region by visual mapping plus qualified NDT under a safe isolation/engineering assessment.
Boundary: shell weld region at the discharge end.
Window: stopped, isolated, cleaned only as permitted; before grinding, welding, heating, or other repair changes evidence.
Core observation: crack path/origin relative to weld toe/root and any adjacent parent-metal deformation.
Branches:
- A1: crack initiates at weld defect/toe/root → preserve and assess weld-quality/fatigue evidence; Engine keeps M1/M2 active.
- A2: crack initiates in parent metal or extends away from weld with shell distortion → Engine raises M3/M4 and requests structural/load evidence.
Safety: do not operate a large rotating mill with a 1.6 m shell crack pending competent engineering assessment; no live inspection or improvised repair.

## Case C753 — Q11-13-2500 剪板机机架右侧多处裂纹
Symptom: “我厂一台 Ql1—13—2500型剪板机，由于 长时间、超负荷使用，造成机架右侧几处裂纹”
### Engine candidate mechanisms (offline test fixture, not production Engine state)
M1 — repeated overload/fatigue in the frame, with local stress concentration causing multiple cracks.
- Support: source wording explicitly states long-term overload; several cracks on one side.
- Unknown: actual load history, crack positions/orientations, material and geometry.
- Prediction: crack locations align with high-stress structural transitions and show fatigue progression.
M2 — frame material or manufacturing/weld defects lower local strength.
- Support: multiple cracks could be promoted by local discontinuities.
- Unknown: cast/welded construction, material certificates, prior repairs.
- Prediction: NDT/material inspection finds defects or local discontinuities at initiation points.
M3 — machine foundation/installation distortion or uneven support adds frame bending.
- Support: one-sided concentration may reflect asymmetric support/load.
- Unknown: foundation, leveling, anchoring, installation history.
- Prediction: measured frame/base geometry shows distortion or uneven support.
M4 — cutting clearance, blade condition, workpiece thickness/material, or operating setup increases cutting force.
- Support: stated overload use; specific overload source unknown.
- Unknown: workpiece range, blade gap, operating practices, hydraulic pressure/force limits.
- Prediction: recorded process parameters exceed rated envelope or cutting force is abnormal.

### Knife action candidates compared
A. Stop use and map all cracks by location/orientation/length; determine crack origin/extent with qualified NDT before repair.
B. Audit the actual workpiece thickness/material and rated cutting capacity / overload history.
C. Check foundation leveling/anchors and frame geometry.
D. Inspect blade clearance, blade condition, and hydraulic/drive force settings.

### Selected first action
A — map and NDT the multiple cracks as-found, before grinding or welding.
Boundary: right-side frame structure and crack sites.
Window: machine isolated and unloaded; before structural repair or adjustment.
Core observation: whether cracks cluster at the same structural stress raiser and whether they are surface-only or through-thickness.
Branches:
- A1: multiple fatigue cracks at repeated structural transitions → Engine retains overload/fatigue as leading family, then tests load envelope and structural stress concentration.
- A2: cracks follow weld/parent-material defects or are associated with base distortion → Engine raises M2/M3 and separates fabrication from installation causes.
Safety: keep machine out of service until competent structural assessment; do not cycle the shear to “see whether the crack grows”.

## Method-use audit (both incidents)
Reasoning principles used as proxy, not claimed as actual runtime retrieval: stop before evidence-changing repair; inspect the first failed physical boundary; use one boundary and one primary observation; preserve safe natural state; distinguish initiating defect, cyclic propagation and secondary deformation. No Engine snapshot or K/D/B/Q retrieval trace was supplied; no operator IDs or runtime retrieval claims are made.
