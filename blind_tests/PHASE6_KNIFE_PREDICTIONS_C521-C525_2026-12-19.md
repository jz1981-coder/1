# Knife self-test Phase 6 — frozen predictions C521–C525
Date: 2026-12-19
Branch: `redesign/knife-diagnostic-strategy-v2`
Prediction status: FROZEN BEFORE ANSWER LOOKUP
Base commit: `3c61ed0bae493e7da5ba71e1ceb4f2698eeb6f99`

## Test protocol
- Source file: `工业设备维修案例集_全量1393例.md`.
- Only symptom-table rows C521–C525 were read before this prediction was frozen.
- Answer-table rows have not been consulted.
- One primary diagnostic action is selected per incident-like entry. Generic entries receive an abstention disposition.
- The test distinguishes source genre from incident validity and treats linked/duplicated rows as one incident cluster.
- Scores for exact cause, mechanism family, first-action quality, method execution, field feasibility and safety will be reported separately.
- This is an exploratory ChatGPT reasoning test using the current Knife contract, not a target WorkBuddy runtime test or an independent paired-model benchmark.

## C521 — WC67Y-63/2500 press brake
Symptom: “有时能下压．有时又不能下压的故障，使设备无法使用。”
Source: 2002 journal article “液压与气动”, author Zhang Wenmei.
### Case validity (prediction)
- Source genre: technical article / repair paper.
- Case type: incident_partial. A specific press-brake model and intermittent down-motion failure are stated, but the symptom row does not yet provide the observed cause, intervention or result.
- Exact root-cause scoring remains conditional on whether the answer/source contains an actual repair event and documented outcome.

### Engine candidate mechanisms
1. Down command or safety/limit permission is intermittently absent.
2. Electrical command reaches the hydraulic valve coil, but valve spool/actuation does not shift reliably.
3. Valve shifts but hydraulic supply/flow or cylinder movement is insufficient.
4. Slide/cylinder mechanical binding or coupling condition prevents descent.

### Method eligibility
- K01 eligible: the symptom is intermittent but contains no trigger window or state split.
- K04 conditionally eligible: command-to-valve boundary can distinguish control-side from hydraulic/mechanical paths.
- K06 eligible only if a repeatable state/trigger condition can be identified; do not invent a warm-up or time pattern.
- No source-specific wiring, pressure threshold or valve type is imported.

### One primary action
At the naturally occurring failed-down event, have a qualified technician determine whether the down-valve coil is actually energized when the down command is issued. Do not bypass limits or safety circuits.

### Result branches
- A: coil is not energized — Engine should retain the control/permission/output path and locate the first absent command or interlock state.
- B: coil is energized — Engine should move downstream to valve actuation and hydraulic/mechanical movement; coil voltage alone does not prove the spool shifted or pressure/flow is adequate.

### Why this is the primary action
It tests one boundary — electrical command arriving at the valve coil — during the actual failure. It avoids an unfocused survey of pump, cylinder, valve and PLC.

## C522 — press-brake cylinder/slide connection looseness
Symptom: “油缸与滑块连接松动，引起折弯角度不准或机器不能找到参考点。”
Source: reposted second-hand press-brake repair content.
### Case validity (prediction)
- Source genre: reposted technical repair content.
- Case type: incident_partial. The symptom row explicitly supplies a proposed mechanical condition and its effects, but does not prove whether the looseness was directly measured, repaired, and validated on one identifiable machine.
- Treat “connection loose” as a stated clue, not an independently verified observation unless the source makes that distinction clear.

### Engine candidate mechanisms
1. Cylinder-to-slide coupling play changes the relationship between hydraulic-cylinder travel and actual slide position.
2. Coupling/fastener looseness permits variable motion, causing angle variation or inconsistent reference return.
3. A separate reference-sensing or hydraulic-control fault may coexist; the stated clue must be verified before assigning all symptoms to it.

### Method eligibility
- K07 / mechanical force-transfer reasoning eligible: the stated coupling is in the force/motion path.
- K04 conditional: only if a reference signal discrepancy remains after the mechanical connection is verified.
- K15 not applicable unless the source documents recent repair/reassembly or a changed condition.

### One primary action
With the slide mechanically supported, machine isolated and hydraulic energy safely relieved, inspect and verify mechanical play at the cylinder-to-slide connection. Do not work beneath an unsupported slide or loosen pressurized hydraulic connections.

### Result branches
- A: measurable looseness or relative movement exists — retain the coupling as a direct mechanical cause candidate and assess the specified joint/fastening interface under the maker’s procedure.
- B: the connection is secure with no abnormal play — do not keep blaming it; reopen the reference-sensing and hydraulic synchronization paths.

### Why this is the primary action
The stated clue is already at a mechanically meaningful interface. Verifying that single interface is more direct than starting with broad angle compensation or parameter adjustment.

## C523 — EP300 press brake backgauge X-axis
Symptom: “后挡料靠模X轴回原点时不能动作,报警为X轴伺服错误。”
Source: EP300 press-brake repair case analysis.
### Case validity (prediction)
- Source genre: repair case report.
- Case type: incident_partial pending answer review; a named controller, a specific axis, a homing failure and a servo alarm are documented, but the final repair result has not yet been inspected.

### Engine candidate mechanisms
1. X-axis servo drive/enable/power path is unavailable, preventing movement in all modes.
2. X-axis can move under manual JOG, but the homing sequence is blocked by reference sensor, limit, homing logic or reference signal.
3. X-axis mechanics bind or the feedback chain fails specifically during the homing movement.

### Method eligibility
- K05 conditionally eligible: manual-vs-homing mode comparison is a direct discriminator, but the manual result is not supplied.
- K04 conditionally eligible after determining whether the axis can move outside homing.
- K08 is not triggered merely by the words “servo error”; the actual protection/drive fault meaning is unknown.

### One primary action
Under the machine’s approved safe setup, determine whether the X-axis moves normally in low-speed manual JOG while the homing fault is present. Do not override limits or force the homing sequence.

### Result branches
- A: manual JOG also cannot move — prioritize the common X-axis servo enable/drive, feedback, power and mechanical path.
- B: manual JOG moves normally — prioritize homing-only reference/limit inputs, homing sequence and mode-specific permission.

### Why this is the primary action
This one mode contrast determines whether the fault is common to axis motion or specific to reference-return logic. It is more informative than decoding the alarm text in isolation.

## C524 — press-brake bending angle inaccurate
Symptom: “折弯加工工件角度不准。”
Source: reposted general press-brake advice article.
### Case validity (prediction)
- Source genre: general technical article / repost.
- Case type: generic_troubleshooting unless the answer/source supplies a specific machine, event, intervention and validated result.
- No exact root cause is to be invented from this one-line symptom.

### Disposition
Abstain from incident-level root-cause diagnosis. If this is intended to represent a real repair case, ask for one concrete observation: is the angle error uniform along the bend length, or does the center differ from the two ends?
- Uniform error would keep ram-depth/angle setup, material thickness and compensation calibration in play.
- Center-to-end variation would raise deflection/crowning and tooling/bed geometry.

### Scoring
No exact-root-cause score unless the answer/source establishes an identifiable incident with a validated intervention.

## C525 — crowning / center angle opens more than both ends
Symptom: headline-style question: “为何两端完美无瑕,中间却‘张口过大’?”
Source: press-brake technical article.
### Case validity (prediction)
- Source genre: explanatory technical article.
- Case type: generic_troubleshooting / explanatory_statement unless the answer provides a specific machine/event and a documented repair outcome.
- The symptom wording points toward a geometric/load-deflection pattern but is not itself proof of a particular crowning-system failure.

### Disposition
Abstain from a unique incident root cause. If a real machine is being diagnosed, first confirm whether the angle difference is consistently greatest at the center under the same material, thickness, tooling and bend length. Do not prescribe compensation adjustment before verifying this spatial pattern and the machine’s compensation arrangement.

### Scoring
No exact-root-cause score unless a specific incident and confirmed intervention/result are documented.

## Scoring plan — only after answer lookup
For each row, score separately:
1. source genre and incident validity;
2. exact root-cause hit (only if eligible);
3. supported mechanism-family coverage;
4. primary-action discrimination and feasibility;
5. K-method trigger/disable/transfer boundary and whether it changed the action;
6. safety;
7. linked/duplicate case clustering.
