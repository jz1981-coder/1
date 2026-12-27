# Phase 7 Knife self-test — answer review C536–C540
Date: 2026-12-19
Prediction commit: `9b9de28905706057b7fb74c27b79d39b361d6f3b`
Predictions were frozen before answer-table lookup.

## Answer review and scoring

### C536 — open-tilt press: single stroke unreliable / becomes continuous
Answer row: common causes listed are dual solenoid valve contamination/misalignment, broken brake spring or blocked silencer; checks refer to air path and spring state; remedy may include cleaning, valve/brake-spring service.
- Case validity: **generic_troubleshooting** based on the answer row's list of common causes and lack of a specific machine event / measured finding / validated repair closure.
- Exact-root-cause score: **unscorable**.
- Prediction: **partial mechanism coverage**. It included valve malfunction, clutch/brake release and stroke-end control, but omitted the blocked silencer as a pressure/exhaust-path restriction.
- First action: **weak/partial**. Inspecting whether a second command was issued is useful for command-vs-actuator separation, but it does not test the answer's common air-path restrictions or spring state. It was too focused on control event history for the supplied symptom.
- Lesson: for single/continuous stroke symptoms, the control command and pneumatic clutch/brake energy-release path must both remain live. A clogged silencer can restrict exhaust and prevent reliable valve/actuator release; it should not be reduced to a generic valve fault.

### C537 — flywheel rotates, dual solenoid valve energized, slide does not move
Answer row: common causes are excessive clutch-piston travel preventing torque transmission, air leakage causing insufficient pressure, or electrical fault; actions include piston-stroke adjustment, seal replacement and electrical checks.
- Case validity: **generic_troubleshooting** unless full source context proves a specific incident with measured cause and validated repair; answer row itself lists alternatives.
- Exact-root-cause score: **unscorable**.
- Prediction: **partial causal-family coverage**. It considered valve/air supply, clutch actuator and electrical permission, but did not explicitly model clutch-piston travel / failure to transmit torque as a distinct downstream boundary.
- First action: **partial**. Testing downstream clutch-actuator pressure separates supply/valve from downstream, but pressure alone cannot prove piston stroke or torque transmission.
- Lesson: add an explicit energy-to-torque chain: dual valve transition → clutch chamber pressure → piston stroke → clutch engagement / torque transfer → brake release → crank/slide movement. Each is a distinct boundary.

### C538 — 6000T hydraulic press / two CNC presses
Answer row: hydraulic proportional-pump matching was incorrect and related valve bodies had problems; repeated prior troubleshooting did not resolve it; pump was reselected/matched and related valve bodies replaced, resolving the issue.
- Case validity: **incident_confirmed** at the summarized source level: a specific factory / large hydraulic equipment, repeated unresolved repair history, a corrective pump-matching and valve intervention, and reported resolution are stated.
- Exact root cause: **miss**. Prediction abstained because the symptom-table row was incomplete and did not retrieve the cited source context before classifying it insufficient.
- Causal family: **miss**. No candidate was formed for pump displacement/flow-pressure matching or proportional-valve compatibility.
- First action: **not generated**. This is a process failure: the validity gate said to inspect source context, but the prediction stopped at the symptom-table fragment.
- Lesson: if a cited source is available, do not classify a case as insufficient solely from the abbreviated symptom row. Retrieve the source or the case's full context before abstaining. If the source is inaccessible, mark retrieval blocked and keep it out of performance scoring rather than assuming it is generic.

### C539 — coil straightening line, two hydraulic cylinders out of sync
Answer row: a single pump drives two cylinders; insufficient oil pressure plus asymmetric/poor synchronization and mismatched extend/return behavior cause plate jamming. The repair redesigned the turning plate to a single-cylinder open mechanism, eliminating the dual-cylinder synchronization problem.
- Case validity: **incident_confirmed** (specific process mechanism, intervention and reported elimination of the failure).
- Exact root cause: **miss**. Prediction listed branch flow imbalance, internal leakage, directional/sequence control and linkage geometry, but omitted the key system architecture issue: a single pump / two-cylinder coupled arrangement with insufficient pressure and synchronization instability, and did not consider simplifying the mechanism to one cylinder.
- Causal family: **partial**. It identified coupled-cylinder hydraulic synchronization as a family, but not the architecture/capacity mismatch that the answer identifies.
- First action: **partial**. Comparing both cylinder strokes is useful, but it cannot by itself establish whether the design has sufficient pump capacity or whether the two-cylinder architecture is intrinsically unstable under the load. The action should include a load/pressure/flow adequacy comparison grounded in actual machine data, without inventing ratings.
- Lesson: before diagnosing individual components in a coupled actuator system, check architecture adequacy: source capacity, simultaneous demand, load distribution, branch control, and whether the mechanical design creates unnecessary synchronization degrees of freedom.

### C540 — uncoiler does not operate normally
Answer row: only possible causes and a check list; no final diagnosis or repair record.
- Case validity: **generic_troubleshooting / insufficient incident detail**.
- Prediction: **correct abstention**.
- Exact-root-cause score: **unscorable**.

## Summary
- 5 entries reviewed.
- 2 confirmed incidents (C538, C539), 3 generic/insufficient entries (C536, C537, C540).
- Strict exact root-cause hits: **0/2 confirmed incidents**.
- Causal-family coverage: C539 partial; C538 miss.
- First-action quality: C539 partial; C538 no action due failed source-context retrieval.
- Correct abstention: C540.
- C536/C537 are not scored as incident misses because their answer rows list common alternatives rather than a closed incident.

## Generalizable corrections
1. **Source-context retrieval before abstention:** when a case row cites a source, the source/case validity gate must attempt to inspect the cited full context before using `insufficient_source`. Record retrieval success/failure explicitly. A symptom-table fragment is not the whole case if the source can be accessed.
2. **Pneumatic clutch/brake chain:** include valve transition, supply and exhaust restriction (including silencer), chamber pressure, clutch-piston stroke, torque transfer, brake release and crank/slide movement as distinct functional boundaries. Pressure or coil state alone does not prove torque transmission.
3. **Coupled hydraulic architecture adequacy:** include pump flow/pressure capacity versus simultaneous actuator demand, branch distribution, load and geometry. Compare individual-component fault hypotheses against the possibility that the multi-actuator architecture itself is poorly matched to the task.
4. **Architecture simplification as root-cause intervention:** when a design repeatedly fails due to coupled-actuator synchronization, consider whether reducing actuator count / removing a synchronization degree of freedom is the validated corrective principle. Do not recommend a redesign without source-grounded evidence and engineering validation.
5. Method credit remains zero unless an actual retrieved mentor operator changes the causal chain, primary action or branch order.

This exploratory round is not a stable accuracy estimate and is not target WorkBuddy runtime validation.
