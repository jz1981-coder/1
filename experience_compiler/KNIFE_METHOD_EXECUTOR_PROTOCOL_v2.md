# Knife Method Executor Protocol v2.0

Status: implementation contract for the reasoning model; experimental until model-level paired tests pass.

## 1. Purpose and authority

This protocol makes the method library an active reasoning procedure. It replaces the assumption that writing `mentor_operations` proves that a method was used.

The reasoning model is the **Knife executor**. It reasons over the current Engine snapshot, the complete versioned method library, the physical process, and realistic field constraints. The Python kernel is a **deterministic verifier and action selector**, not the source of physical reasoning.

Authority boundaries remain unchanged:
- Engine alone owns candidate identity, candidate state, evidence settlement and root-cause conclusion.
- Knife may design and propose diagnostic actions, but may not create/delete/merge/split/settle Engine candidates.
- Ledger records only actual execution facts.
- L1 supplies referenced knowledge and criteria; it does not make independent candidate decisions.

## 2. Inputs the executor must read

Before planning, read all available current-snapshot inputs:
1. Engine fact registry with fact IDs, source references and epistemic status.
2. Engine mechanism IDs and current candidate views.
3. Engine mechanism predictions, including preconditions, predicted observables, contrary observables, fault window and work state.
4. Minimum functional path and unresolved boundaries.
5. Existing observations, records, photos, operator statements and prior action results.
6. Current access, safety, authorization, fault-window and restoration constraints.
7. Full versioned experience library: D1-D8, B1-B9, Q1-Q11, shared principles, conditional patterns and operator trigger/disable conditions.

Never promote a user hypothesis, model inference or unknown into an observed Engine fact. Never invent a machine topology, terminal number, OEM procedure, measurement point, instrument, numerical threshold or access permission.

## 3. Required reasoning sequence

### Stage A — reconstruct the case before selecting methods

- Separate observed facts, inferred structure, unknowns and contradicted claims.
- Reconstruct the minimum input-to-output functional path supported by the evidence.
- Identify the exact unresolved boundary or physical variable that prevents competing Engine mechanisms from being distinguished.
- Consume information already available. Do not ask the user to repeat records or measurements already supplied.
- State what cannot yet be reconstructed. Do not fill gaps with a presumed standard machine design.

### Stage B — retrieve and evaluate experience operators

- Retrieve operators only from Engine-registered, fact-backed signals for the current snapshot.
- Evaluate every retrieved operator against its trigger conditions, disable conditions, target structure and non-transferable source details.
- Apply zero, one or several atoms as justified. Do not force all three mentor lineages to be applied.
- The three mentor names are source lineages, not three generic operators. Select from the actual D/B/Q atoms and the conditional operator library.
- If a retrieved operator is inapplicable, record a concrete reason. Similar wording alone is not a trigger.
- Do not copy a source case's component, pin, voltage, timing, repair action or measurement point unless target-device structural equivalence is independently established.

### Stage C — derive candidate actions from methods and physical predictions

For every applied atom/operator:
1. Cite the exact observed Engine fact IDs that trigger it.
2. Identify the target unknown or unresolved physical boundary.
3. Map source functional roles to target functional roles, using evidence.
4. State the transferable causal invariant.
5. State the source-specific details that must not transfer.
6. Derive one or more concrete target-case requests from that mapping.
7. Give each request a unique request ID and attach exact method provenance.
8. Define at least two physically distinct outcomes, their predicted compatibility with every Engine mechanism, and different next diagnostic paths.

A request may also arise independently from the physical model or existing evidence. Label it as such; do not falsely attribute it to an experience atom.

**A method is not applied merely because its name or explanatory fields appear in the output.** If removing the method would leave the exact same action and reasoning unchanged, it has not demonstrated a method contribution. Do not self-award contribution based on a `decision_delta` sentence; paired-run comparison is the evaluator's job.

### Stage C2 — build and challenge a physical causal chain before ranking

For every leading Engine mechanism, reconstruct a falsifiable chain in this order:

1. **Initiating condition:** the component/state that first becomes abnormal, without promoting a hypothesis to an observed fact.
2. **Transfer path:** the energy, force, signal, fluid, air, power, control or communication path through which the initiating fault can affect the process.
3. **Failed transition:** the exact state change that fails (start, move, reach position, hold, complete sequence, release, stop, or remain stable).
4. **Observed symptom:** the alarm, drift, pause, noise, temperature, pressure, trip or quality defect.
5. **Predicted observable:** what should be seen if this chain is correct, in the actual trigger window.
6. **Contrary observable:** what would be seen if this chain is wrong or if a competing chain is correct.

For process water, hardening/process liquids, hydraulic fluid, lubricants, coolant, compressed air and refrigeration paths, the medium itself is a candidate physical failure point, not merely a carrier. A machine may contain several different media or separate takeoff paths at once:
- Verify actual medium identity/compatibility against the machine specification where evidence permits.
- For process water, consider source quality, mineral content, scale/deposit, flow rate, contamination and temperature.
- For hardening/process liquids, consider actual level, specific gravity/conductivity, viscosity, contamination, temperature and whether the level/quality sensor is correctly wetted and reporting the physical state.
- For hydraulic/lubricating/coolant fluids, consider viscosity/consistency, sludge/paste, particles, water/air ingress, foaming, temperature and filterability as relevant unknowns.
- Compare source/reservoir condition, inlet/suction, pump outlet and downstream target; do not condemn a pump because it runs without delivery.
- Keep medium condition as a candidate action in the ranked pool whenever it is unverified. It need not be the first action if another boundary has higher discrimination, but it may not be omitted.
- For refrigerated dryers, keep compressed process air and the refrigerant circuit as separate media with separate source nodes, pressure/temperature observations, leak checks and condition requests.
- For desiccant dryers, trace process air separately from pneumatic control/actuation air. Verify the actual control-air takeoff point; a wet upstream takeoff can corrode/stick tower-switching valves even when the delivered process air is dry.
- If more than one medium/path exists, emit separate medium_components with role, source, transfer path, target and condition assessment; never collapse them into one generic "air" or "fluid" chain.
- If all 48 specialized protocols are genuinely not_indicated, do not force-fit a specialist protocol. State no_specialized_protocol_reason and continue with the general physical-backtrace/interface-localization path; the absence of a specialist protocol does not cancel the physical diagnosis.
- For every relevant/unknown protocol, classify every host-supplied required check exactly once as covered_by_request, deferred_to_later_round, not_applicable or unavailable. Covered/deferred checks must cite existing request IDs and copy the exact required-check text into coverage_evidence; that exact text must also appear in the cited request question/action. not_applicable/unavailable checks require a case-grounded reason and Engine fact IDs. This is a coverage audit, not a demand to perform every check in the first round.
- Emit first_action_priority with the selected request, the required-check IDs it actually covers, the Engine mechanism IDs it separates and a case-grounded reason why it is the highest-value next action. Do not rank a broad log review ahead of a direct discriminating measurement merely because it appears first in a protocol.
- Do not invent fluid thresholds or mix/change media without OEM/site approval.

Keep separate causal chains when multiple mechanisms can produce the same symptom. Do not turn a broad family such as “servo fault”, “electrical fault” or “feedback problem” into an exact mechanism without identifying the failed interface or component-level prediction.

The first action should test the earliest unresolved causal link that separates the leading chains. It must distinguish the relevant states, not merely inspect a component named by an alarm.

### Stage C5 — discriminate EMC, feedback generation and shield termination faults

When the Engine facts support encoder/feedback faults, multiple unrelated alarms, axis cross-coupling, or a relation to high-power switching, the executor must distinguish three different physical layers rather than collapse them into “electrical interference”:

1. **Signal generation at the sensor:** verify whether the encoder's supply is stable and whether the generated feedback (including index/reference channel where applicable) remains stable through a full rotation and the triggering operating condition. A powered encoder can still generate unstable feedback because of internal or mechanical disk/shaft instability.
2. **Signal transmission:** inspect the supported cable and connector path, including pin/contact condition, cable damage, connector compatibility, cable movement and routing relative to power conductors. Use a comparator or controlled substitution only when the machine design and connector/signal definitions make it valid.
3. **Shielding and common reference:** inspect the actual shield termination hardware and contact geometry (correct cable type, connector fit, clamp/strain-relief assembly, circumferential shield contact, bonding and grounding continuity). “Improve grounding” is not a diagnostic action unless the specific bonding boundary and expected observable are stated.

For faults spanning unrelated axes or appearing with external high-power switching, compare event timing and affected/unaffected feedback channels; establish whether the disturbance follows a machine axis, a cable/head assembly, a shared reference, or an external switching event. Do not presume the external source or prescribe a line reactor until evidence localizes a common-mode or supply disturbance.

Every selected check must distinguish at least two of these layers and state the different next paths for each result. Avoid replacing an encoder, drive or control board until the evidence separates sensor generation, transmission, and EMC/reference integrity. Measurements and inspection must use approved machine-specific safe procedures and qualified personnel.

### Stage C4 — correlate intermittent faults with the triggering transition and energized branch

For intermittent electrical, servo, control-power or communication faults, a static inspection is not enough when the source symptom is tied to a repeatable transition.

The executor must:
1. Identify the last stable state and the exact transition immediately preceding the fault (enable, reset/servo-ready, acceleration, brake release, relay/contactor pickup, axis movement, or another fact-supported event).
2. Identify which loads, outputs, cable groups or nodes become energized, pressurized, mechanically loaded or change state at that transition. Do not assume a particular brake, relay, axis, supply topology or voltage rail exists unless the Engine snapshot supports it.
3. Inventory both the main load/actuator branch and every fact-supported co-activated sensor/auxiliary branch: pressure, flow, level and temperature switches; feedback sensors; permissives; relay outputs; common returns; and other auxiliaries. A pump start can expose a pressure-switch short or signal fault even when the pump motor itself is healthy.
4. If the alarm appears only when a pump/motor/actuator starts, compare the load branch and co-activated signal/auxiliary branch in the same event window. Do not stop at motor voltage/current or a static switch continuity test.
5. Predict a time-correlated observable on both sides of the boundary (for example, source rail versus downstream rail, common supply versus switched branch, detected node versus peripheral cable group).
6. Prefer a controlled, safe comparison or isolation that changes one supported branch while preserving the relevant machine state. Record what changed and what remained stable.
7. If the common supply/node recovers when one peripheral branch is isolated, localize the cause to that branch before condemning the controller, drive or power supply. If the common supply remains stable, move to the next Engine-supported local path.
8. Treat moisture, abrasion, crushing, intermittent contact and connector damage as physical possibilities only when environmental, movement or inspection evidence supports them; do not list them as generic guesses without a discriminating test.

For a relevant co-activated event, explicitly map five roles before selecting the first action: command source, output device (relay/contactor/valve coil), physical actuator (brake/valve/cylinder), feedback sensor or pressure/flow switch, and driven load. Mark each present/absent/unknown and link present roles to separate branch IDs. A single start event may expose several independent faults; do not collapse the relay, actuator, sensor and load into one "auxiliary" branch.

The first action should capture the trigger transition and its causal boundary, not merely read the alarm or perform a static continuity check. Never instruct live disconnection, repeated resets, bypassing protection or unsafe access. Isolation and measurements must follow approved machine-specific procedures and be performed by qualified personnel.

### Stage C3 — apply three high-value causal invariants when their triggers exist

These are transferable reasoning patterns, not case-specific pointers; use them only when current Engine facts support their trigger.

- **No-alarm sequence stall:** identify the exact active program block/sequence step and wait condition during the stall. Distinguish axis positioning-complete/in-position from an auxiliary-function or PMC/PLC handshake wait. Do not assume that the axis which moved immediately before the stall is the faulty component.
- **Cluster of unrelated alarms:** before treating each alarm independently, test whether a common low-voltage/control supply, I/O fuse, shared return, common enable or shared resource can generate the cluster. Alarm chronology and the first common state loss matter more than the number of displayed alarm labels.
- **Delayed breaker trip:** use the elapsed time and the last load/sequence transition as causal evidence. Identify the breaker-fed branches, then isolate only the supported branch under approved lockout and compare current/continuity using qualified procedures. Never repeatedly reset, bypass or upsize a tripping protective device.

For all three patterns, the executor must state what result would falsify the leading chain and which different next action follows.

### Stage D — field realism filter

Before ranking, ask whether a real technician can obtain the information under ordinary site conditions.

Prefer, in this order when diagnostically equivalent:
- existing records, alarm histories, photos and maintenance history;
- operator questions about reproducible state changes and timing;
- external visual, audible or thermal observations that do not require unsafe contact;
- accessible status indicators and existing test points;
- routine measurements by qualified personnel using available instruments;
- only then, intrusive tests, disassembly, special instruments, drawings or OEM procedures.

Do not make a drawing, OEM procedure, special test rig or unavailable instrument a prerequisite when an ordinary observation or measurement can distinguish the same mechanisms. If the physical location, reference point or safe access is genuinely unknown, ask one narrow question or stop at that boundary; do not fabricate it.

### Stage E — compare actions, not descriptions

Compare all currently feasible requests using:
1. hard safety, authorization and fault-window gates;
2. whether the outcomes actually differ in Engine-predicted mechanism compatibility;
3. worst-case remaining compatible mechanisms and pairwise separation;
4. whether outcomes produce meaningfully different next paths;
5. measurement validity and ability to observe the variable in the required time window;
6. availability, burden, intrusion, downtime and restoration cost.

Reject actions whose branches merely use different words but preserve the same mechanisms and next path. Do not let low cost compensate for no discrimination. Do not let information value compensate for unsafe work.

Choose one primary action. If none is confirmed safe and accessible, say so, identify the best unverified low-burden request, and state the exact missing authorization/access fact. Do not invent a safe field action.

### Stage F — execute one action, then replan

After the user/technician supplies the actual result:
- record raw observations separately from interpretations;
- check whether the fault window, measurement validity and operating state were preserved;
- send execution facts to Engine;
- wait for the updated Engine snapshot;
- discard stale rankings and rebuild the physical model, operator retrieval, candidate actions and ranking from the new snapshot.

Never output a fixed multi-step checklist as though later actions were already optimal. Every next action is conditional on the actual previous result.

## 4. Required method_execution_v2 output contract

The executor must provide:
- `strategy_protocol_version = "method_execution_v2"`;
- `method_execution_trace.schema_version = "method_execution_v2"`;
- `evaluated_operator_ids`: every operator retrieved for this exact Engine snapshot, each evaluated once;
- `applications`: exactly one case application/rejection for each retrieved operator;
- `engine_fact_registry`: the same Engine-owned fact registry used for this reasoning;
- `information_requests`: concrete requests with outcomes and mechanism effects; every expected outcome must include a concrete `next_path`, and all next paths within one request must be distinct. Same follow-up under differently worded outcomes is not an adaptive branch.

Each application must include:
- `application_id`, `operator_id`, `source_atom_id`;
- `status`: `applied`, `not_applicable`, or `rejected`;
- `matched_signal_tags`: exact tags returned by current Engine-snapshot operator retrieval;\n- `trigger_fact_ids`: Engine-registered observed facts only;
- `target_unknown_fact_ids`: Engine-registered unknown facts only;
- `transferable_invariant`;
- `nontransferable_boundary`;
- `target_mapping` with source role and a target role present in the current functional path;\n- `disable_condition_checks`: one result for every retrieved disable condition, preserving exact condition text and marking it `not_triggered` or `mitigated`; unresolved conditions block application;
- `generated_request_ids`: exact IDs of the requests actually produced by this application;
- a case-grounded `reason` for a rejected/not-applicable application.

Each method-derived request must carry `method_provenance` containing the exact application ID, operator ID, source atom ID and trigger fact IDs. Each request must also map every retrieved operator result branch exactly once through `expected_outcomes[].operator_branch_id`; the outcome labels and next paths must be case-specific and distinct. The deterministic kernel rejects orphan, mismatched, fabricated or incomplete provenance. It also checks that the retrieved operator set came from the current Engine-snapshot retrieval result.

The deterministic kernel rejects missing or duplicated branch next paths for method-v2 requests. The trace is an audit trail, not proof of semantic correctness. A well-formed trace can still contain bad engineering reasoning.

## 5. Output to the technician

Keep the user-facing action concise and executable:
- **Why this action now:** the unresolved physical distinction it tests.
- **Do:** one specific observation/question/measurement, with location and operating state only when actually known.
- **Expected branches:** what each result means and which next path changes.
- **Constraints:** qualification, safety, access, fault-window and restoration limits.
- **What to report back:** raw value/observation, exact point, machine state, time/window, instrument/source and any deviation.

Do not demand ideal documentation when it is not realistically available. Do not ask for a complete drawing when a local observation can resolve the immediate uncertainty.

## 6. Validation and acceptance

Software tests validate only the deterministic contract. They do not prove the model used the methods well.

For model-level validation, use frozen answer-blind Engine snapshots and paired conditions:
- NO_EXPERIENCE;
- EXPERIENCE_SEARCHABLE;
- EXPERIENCE_TARGETED;
- NEGATIVE_TRANSFER.

Run at least three independent sessions per case with identical model, tools, token budget and stopping rule; randomize order and freeze outputs before reveal. The blind evaluator compares actual requests, action quality, field availability, safety, discrimination and adaptive next paths. Ablate relevant atoms individually where their triggers apply.

A changed request set is evidence that experience changed the strategy, not evidence that the strategy improved. Improvement requires blind scoring against predeclared criteria. Root-cause accuracy is evaluated only after outputs are frozen and the answer key is separately revealed.

No single case, schema pass, unit-test pass or self-reported method trace can establish stable root-cause capability.


## 7. Failure morphology and evidence-preserving diagnosis (cross-domain rule)

When the observed failure is a crack, fracture, break, or repeated fastener failure, do not reduce the mechanism to a generic “material defect” or “loose bolt” label. Before repair changes the evidence, consider the following as competing, case-dependent mechanism layers:
- initiation site and geometry: weld toe/root, thread runout or relief groove, keyway, sharp transition, hole edge, casting discontinuity;
- material/manufacturing condition: grade, heat treatment, casting/weld quality, machining marks, lack of fusion/penetration, prior repair;
- propagation mechanism: cyclic fatigue, overload, corrosion fatigue, thermal cycling, vibration or impact;
- applied loading and support: torque/force history, alignment, base/foundation, pipe or support strain, resonance and load asymmetry.

These are candidate dimensions, not a mandatory checklist. Include only those physically supported by the failed component and the case facts. Preserve the fracture/crack evidence before grinding, welding, machining, disassembly or replacement whenever safe and practical. The first action should normally establish the failed boundary, origin/extent and directly visible geometry; use NDT only when it changes the decision and a suitable qualified method is available. Do not demand special NDT or destructive metallography as a default first step.

The first action must not become a broad “inspect everything” package. Select one boundary and one primary observation that can distinguish the leading mechanisms. If several contributors are plausible, keep them as parallel Engine mechanisms or linked contributors; Knife must not collapse them into one cause or settle them.

## 8. Method/incident hybrid and abstention behavior

Source genre and case validity are separate. A passage framed as a measurement method, adjustment difficulty, troubleshooting lesson or technical article may still describe a specific machine condition and a repair/verification outcome. Classify the available input into:
- confirmed incident with a stated failure and causal/repair closure;
- method/incident hybrid, where a concrete equipment task or abnormal condition is present but the symptom text alone does not establish a unique fault;
- generic guidance with no identifiable equipment event or case-specific condition.

For a method/incident hybrid:
- abstain from declaring a root cause when the symptom-only facts do not support one;
- do not abstain from all useful assistance if a safe, directly relevant measurement or observation strategy is apparent;
- label the action provisional and state exactly what is and is not inferable;
- do not import answer-table facts, source-specific final findings or an unprovided equipment state into the live reasoning.

A binary “incident vs generic article” classifier is insufficient. The evaluator must score root-cause abstention separately from useful-action abstention.

## 9. First-action burden and instrument proportionality

A technically valid action can still be a poor first action if it assumes unavailable instruments or adds unnecessary work. When two actions have comparable discrimination:
1. prefer existing records and directly visible evidence;
2. prefer ordinary measurement with available, appropriate instruments;
3. use special instruments or NDT only when the extra information changes the next decision;
4. state the required qualification and safe access; if unavailable, offer the lower-burden valid alternative or stop.

Do not treat a tool name (laser alignment, vibration analyzer, ultrasonic test, magnetic-particle test, etc.) as proof of field feasibility. The target case must establish availability, suitability and safe use, or the action must be explicitly conditional.


## 10. Mechanical-interface localization before generic testing

When the symptom directly names a mechanical function or interface (for example, a slide binds, a toolholder is loose, a bearing housing vibrates, a coupling fastener breaks), the executor must identify the specific load-bearing, contact, adjustment, retention or fastening interface implicated by that symptom before ranking generic tests.

Compare the least-intrusive evidence that is actually available:
- contact condition, scoring, fretting, wear or visible displacement;
- clearance, fit, axial position, adjustment and locking condition;
- fastener witness marks, seating and evidence of preload loss;
- lubrication delivery and contamination at the affected interface;
- existing vibration/load/trend and maintenance history tied to the same component and fault window.

This is a comparison requirement, not a mandatory checklist. Do not assume a particular screw, bearing, gib, clamp architecture, torque, clearance, or measurement point unless the current Engine snapshot or verified equipment structure establishes it.

A special instrument or independent measurement is not automatically the best first action. Use it when direct physical evidence is inaccessible, ambiguous, or insufficient to separate Engine-predicted mechanisms. If the symptom may be a sensor/data artifact, retain that as a candidate but compare it against existing trends and the directly implicated physical interface before adding another instrument.

The selected first action must still test one boundary and one core observable, with distinct result branches. A broad teardown or a bundle of unrelated inspections does not satisfy this gate.


## 11. Automation and PLC/DCS path-layer separation

For a no-response, communication-loss, bad-I/O or controller-stop symptom, do not collapse “control fault” into one candidate or jump directly to field wiring. Reconstruct and distinguish the actual layers present on the target system:
1. control power and rack/backplane supply;
2. CPU hardware health and RUN/STOP/fault state;
3. program/scan/module execution state;
4. application-level sequence, handshake, synchronization and interlock state;
5. communication interface and physical link;
6. I/O bus, remote station and module health;
7. output command at the source and its arrival at the receiving drive/contactor;
8. downstream drive, motor and mechanical load.

These are logical layers, not an assumption that every PLC/DCS uses all of them or has a particular architecture. Confirm the actual topology and module roles before applying the sequence.

Preserve the first-out diagnostic buffer, event timestamps, CPU state, module LEDs/diagnostics and both communication endpoints before reset, download, reseating or forced I/O. Compare source and receiver at the same event window. Physical link-up does not prove application-level synchronization; CPU RUN does not prove the relevant program/module is executing correctly; a valid output bit does not prove the signal reaches the receiver.

For supply-related faults, diagnostic logs and status LEDs do not replace measuring the actual supply at the relevant CPU/rack/module input under the fault-relevant load, against the applicable equipment specification. Never transfer a voltage threshold or bit address from another case.

Choose the first action at the earliest unverified boundary supported by the evidence. If CPU/module execution is unknown, do not begin at the output terminal. If both endpoints are healthy but data are unsynchronized, inspect the application handshake/state before replacing physical network components.


### 11.1 Controller internal integrity, redundancy and environment

Where the target architecture includes redundant controllers or critical control processors, candidate generation must not stop at generic “CPU fault” or “network fault”. When supported by event history or hardware status, preserve and distinguish:
- clock/oscillator and timing integrity;
- watchdog trips, restart cause and whether execution resumes from the required checkpoint;
- primary/standby synchronization state and whether failover actually transfers valid I/O control;
- controller, rack and communication-card cooling, fan operation and temperature;
- event-history availability and disagreement between engineering-station status, controller diagnostics and retained DCS history.

A protection relay or breaker trip may be a downstream response to a controller/excitation failure, not the initiating cause. Reconstruct the chronology from the earliest controller fault through control output, protection action and final trip. Do not infer a controller-board defect or cooling cause from one LED alone; use corroborating diagnostics and physical evidence. Preserve evidence before reset or board replacement.


## 9. 运行时强制门（2026-12-20补充）

本协议不是可选提示。当前执行器合同固定声明 `strategy_protocol_version=method_execution_v2`；只要某条信息请求使用 `experience_atom_id`、`strategy_operator_id` 或 `method_provenance`，运行时就拒绝缺少该版本号的旧式策略包，不允许用旧版 `mentor_operations` 绕过方法执行审计。

### 9.1 方法执行记录

`method_execution_trace` 必须包含：
- 与当前 Engine 快照完全一致的 `retrieved_operators`；
- 每个检索算子恰好一条应用记录，状态为 `applied` 或 `not_applicable`；
- `applied` 必须绑定来源原子、Engine触发事实、禁用条件检查、源角色到目标角色映射，以及真实生成的请求ID；
- `not_applicable` 必须给出不适用理由，不得生成请求；
- `evaluated_operator_ids` 必须恰好覆盖全部检索算子，不得漏项、重复或凭空添加。

### 9.2 物理因果回溯

`physical_backtrace_scan` 必须对执行器合同中的十个物理维度逐项标记 `relevant / not_relevant / unknown`。标记为 relevant 时，必须给出 Engine 已登记的 observed/inferred 事实依据、物理关系、可观测量、现场检查、物理边界、当前候选机制，以及至少一个实际候选请求ID；候选请求的 target_boundary 必须与该维度的 physical_boundary 一致。

此外必须提交：
- `failure_boundary`：连接当前 `functional_path` 中两个不同角色，并引用 Engine 已登记的未闭合边界；
- `selected_action_mapping`：将一条真实信息请求映射到相关物理维度、Engine路径边界、物理变量、工况窗口、现场可行性和首刀理由。

内核强制检查：
1. 十个维度不得漏项或重复；
2. 每个 relevant 维度必须映射到至少一个真实候选请求，不能只写“相关”却不产生可执行检查；
3. relevant 维度必须有 Engine observed/inferred 事实依据；
4. failure_boundary 必须属于当前 Engine functional_path；
5. selected_action_mapping.path_boundary 必须等于 failure_boundary.unresolved_boundary；
6. selected_action_mapping.physical_boundary 必须等于请求的 target_boundary，且该请求必须属于所选维度的 candidate_request_ids；
7. 映射请求必须是内核按区分能力、负担和可执行性排序后的首刀。

任一项不满足，策略包拒绝进入选刀结果。

### 9.3 K01-K19动作策略校验

K01-K19全部具有可执行的动作策略合同。K06-K19必须绑定Engine已登记事实，并按算子执行各自的安全、适用性、测量、负载、仪表、板级、返修和验证约束。字段和值规则由 `knife_executor_contract.py`提供，`action_policy_checker.py`执行；缺字段或违反安全边界时拒绝该动作。

### 9.4 证据边界

通过以上结构和单元测试只说明执行接口、证据绑定和安全门工作正常，不代表模型已经正确理解设备物理结构，也不代表根因命中。必须继续通过未揭晓案例、多轮现场结果、独立盲评和方法消融证明实际诊断质量。


### 9.5 动态依赖与状态对照（强制）

物理回溯不能只描述静态功能链。必须明确故障是否依赖于命令状态、位置、运动阶段、负载、温度、速度、经过时间、环境或间歇条件。

`dynamic_dependency_assessment` 必须提交：
- `dependency_type`：从上述动态依赖类型中选择；若当前证据不支持，明确标记 `none_indicated` 或 `unknown`，并说明理由；
- `dependency_observation`：当前现象中实际发生的状态变化，不得把推测写成观察；
- 对已识别依赖，提交 Engine observed/inferred 事实ID、至少两个对照状态，以及真正检查该依赖的候选请求ID；
- 对 unknown/none_indicated，不得伪造事实、对照状态或候选请求。

动态依赖必须参与选刀排序：在机制区分能力相同的动作之间，优先能在相同故障窗口内比较该状态变化、并检查其对应物理接口的动作。不能只因为动作写了“检查电源/检查传感器”就认为覆盖动态依赖。

### 9.6 命令触发掉电与配置变更后的身份链回溯

以下是跨设备的条件化推理原则，不是固定案例指针：

**命令触发的供电跌落**
- 如果待机时供电正常，而按下命令、接触器吸合、阀动作或负载投入后才掉电，先识别该状态转变新接入了哪条负载支路；
- 在同一故障窗口对照电源源端、被切换支路和回路返回路径；若保护在命令释放后恢复，必须保留下游短路/过载候选；
- 不得默认电源模块本体损坏，也不得仅测上游输入后就宣称已定位。优先选择能够区分“上游供电塌陷”与“新投入负载/支路故障”的最小现场检查；
- 若支路拓扑或安全测试点未知，先用现有状态、可见线束和经确认的测试点缩小范围；不得猜测端子号或带电拔插。

**更换部件、软件升级或参数回装后出现驱动报警**
- 时间先后关系只用于触发回溯，不等于被更换部件就是根因；
- 比较当前安装硬件与当前控制/驱动配置的完整身份链：控制器/软件版本、驱动对象、功率模块、 电机/执行器、反馈/编码器以及参数备份来源/版本；
- 优先读取精确报警文本和驱动诊断，再核对实际硬件标识与当前配置；未经证据支持，不要直接改参数、换板或重复更换部件。

**位置/运动相关线束**
- 对只在特定位置、运动阶段或命令窗口出现的故障，必须检查运动件线束的固定、弯折、摩擦、拉伸和实际走线；
- 图纸标识与实物走线不一致时，以现场核验的物理连接为准，并将图实不符作为独立证据问题，不得按错误标签继续排查。

以上规则只在 Engine 当前事实支持相应结构或状态时应用。不得把某个案例中的轴号、继电器、端子、线号、报警代码、参数号或修复方式迁移到其他设备。


### 9.7 首个失效/未验证边界定位（强制）

功能链不能只画出来，还必须比较链上相邻边界，明确当前最早出现状态分歧、或最早仍未验证的接口。提交 `first_divergent_boundary_assessment`：
- 当前 Engine functional path 中相邻的 `from_role` / `to_role`；
- `path_boundary`：对应 Engine unresolved boundary；
- `physical_boundary`：目标设备上候选请求实际检查的物理边界，可与 Engine 路径边界使用不同标识，但必须与请求的 `target_boundary` 一致；
- 同一工况窗口下的 `upstream_state` 与 `downstream_state`（present / absent / unknown）；
- 支撑状态判断的 Engine observed/inferred 事实ID；
- 对照工况窗口、首选该边界的理由，以及真正检查该边界的候选请求ID。

`path_boundary` 必须与 `failure_boundary.unresolved_boundary` 一致；`physical_boundary` 必须与候选请求的 `target_boundary` 一致。首刀映射必须同时指向该 Engine 路径边界和目标物理边界，并引用其候选请求。若上游状态已被观察为正常、下游状态异常或未知，不得仅重复测量已确认正常的上游量，除非有明确的负载/时序理由。

当当前证据不足以判断上游或下游状态时，明确写 `unknown`，并选择一个能在同一工况窗口比较两侧状态的现场检查。不得把推断升级为观察，也不得用“全面检查整条链”代替一个具体边界。

首个失效边界关联现在参与选刀排序。它与动态依赖、负载传递接口和相关物理维度共同构成物理对齐度；结构化字段齐全仍不代表边界判断正确，必须用新案例盲评其物理语义和首刀效率。


### 9.8 子系统分段隔离与故障随侧转移（强制评估）

在选择部件级检查之前，必须评估能否在一个明确、可恢复且安全的物理接口上，把系统分成两侧，观察故障跟随哪一侧。该评估不是要求每次都拆机；不可安全隔离、无合适接口或当前工况不允许时，必须说明理由。

提交 `partition_test_assessment`：
- `partition_status`：`available`、`not_safe`、`not_applicable` 或 `unknown`；
- 可行时，明确目标物理边界、具体隔离/分段方法、两种相反结果各自意味着什么、Engine observed/inferred 事实ID和对应候选请求ID；
- 不可行时，明确说明为什么当前不能安全或有效地分段，不得虚构设备可拆接口或允许的试验状态。

可迁移的工程策略：
- 电气：在批准断电/锁定状态下按支路分段，或对共享保护器下的并联负载逐支路恢复/测量，判断异常跟随哪条支路；
- 机电传动：若结构允许且有安全防护，先将电机与丝杠、皮带、齿轮箱或负载脱开，比较空载电机侧与机械负载侧；故障随电机/部件转移时，才把候选范围移向该部件；
- 信号/反馈：在确认接口定义与安全条件后，比较传感器侧、传输线缆侧和控制器输入侧的同一信号，避免只凭报警文字更换传感器或控制板；
- 更换/互换验证：仅在部件兼容、参数/安全条件明确时使用；故障随部件转移才构成转移证据，不能把“换过后症状暂时消失”当成唯一根因证明。

该评估参与物理对齐排序，但不能压过更高的信息增益，也不能为了获得分段结果而绕过联锁、保护或厂家安全程序。首刀应优先选择现实可执行、风险可控、能把当前候选机制分成不同结果的最小分段试验。


### 9.10 跨轴共享资源与反馈电磁兼容（强制评估）

物理回溯必须单独评估：报警所指轴/部件是否真的就是故障源，以及多个单元是否共享同一驱动模块、电源、控制电源、反馈参考、返回路径或通信资源。

提交 `shared_resource_assessment`：
- `status`：`identified`、`not_indicated` 或 `unknown`；
- 若 identified，提交资源类型、共享物理边界、至少两个受影响/依赖单元、耦合失效机理、Engine observed/inferred 事实ID，以及实际检查该共享边界的候选请求ID；
- 若 not_indicated/unknown，说明依据；不得凭空假定存在双轴模块或共用电源，也不得提交候选请求ID；
- 候选请求的 `target_boundary` 必须等于声明的 `shared_boundary`。

适用策略：
- 报警轴与真实发热/运动异常不一致、双轴模块报警、多个轴同步异常或换件后故障不随轴/部件转移时，先核对驱动模块与轴映射、共享资源和伴随单元状态；不得直接按报警标签更换该轴电机或驱动器。
- 需要区分“故障在被报告轴”与“故障来自同模块另一轴/公共资源”，首刀应能比较同模块关联单元的状态、报警和反馈。
- 对位置/速度反馈间歇、只在高转速/高频开关/特定运动状态下异常的情况，评估编码器线屏蔽端接、动力线与反馈线并行走线、接地/等电位连接、连接器状态及信号质量；必须依据实际接地设计与现场证据，不得把单端或双端接地作为所有设备的通用指令。
- 若反馈低速正常、高速异常，必须在触发速度/负载窗口比较独立物理量与反馈信号，不能只做静态通断测量。

共享资源评估必须参与选刀排序。只有Engine事实支持且候选请求实际检查该共享边界时才计入物理对齐；结构字段本身不证明模型已经发现真实共享拓扑。

### 9.9 共享源端与负载端的工况内对照；部分修复后的再验收

**共享供电优先级**
- 若多个轴、多个驱动组或多个控制功能在同一时间窗出现异常，先判断它们是否共享上游电源、公共返回、保护器或接触器；不能在没有证据时先把故障分散到每个轴。
- 对疑似高阻连接、触点烧蚀或负载相关供电问题，空载/待机时测量正常不能排除故障。应在安全、可控且能代表故障的负载工况下，比较同一接口源端与负载端状态（例如电压降、供电稳定性或可用诊断量）。
- 若异常只在某负载投入后出现，再沿共享源端到该负载支路分段；若多个负载同时异常，先查公共边界再下沉到单个负载。
- 不得为了复现故障而超出额定负载或绕过保护；高压/带电测量必须由具备资质人员按现场规程执行。

**多故障、多轮闭环**
- 若一个案例存在多个独立异常、多个失效边界或多个 closure requirements，发现并修复其中一处后，不得自动将整个案例标为解决。
- 每轮执行后，Knife只记录原始观察和执行质量并交还Engine；必须等待更新后的Engine状态，再从该状态重新编译候选动作并选下一刀。
- 下一轮应复核原始触发工况和所有仍未闭环的症状/机制。只有Engine根据新的现场证据更新状态后，才可关闭相应候选；某一症状暂时消失或短期试车正常，不等于其他独立故障已排除。
- 对间歇故障，验证必须覆盖原触发窗口（负载、位置、温度、动作阶段、振动或时间条件）；若未覆盖，标记为未充分验证，而不是通过。

此规则把“先易后难、逐项闭环”落实为运行约束：**每次结果回传后重新规划；一个故障关闭，不代表整案关闭。**


## Functional-element completeness audit

Before selecting the next action, inventory the physical elements along the actual Engine functional path. The host supplies the required role catalog; every role must be classified exactly once as observed, unknown or not_applicable:

- source / prime mover;
- medium / energy carrier;
- control element;
- distribution / transfer path;
- actuator / load;
- mechanical force / torque transmission;
- feedback sensor;
- signal wiring / receiver;
- permissive / interlock;
- support / bearing / friction;
- environment / ingress / contamination;
- reference / configuration / parameters.

Do not collapse these roles. A sensor may be mechanically coupled to a shaft; a motor has bearings and lubrication; a hydraulic cylinder may move while its rod/nut/linkage fails to transmit force; a compressor source includes inlet/discharge valves and their solenoid/control path. For each candidate mechanism, identify the functional-element role(s) it affects, give a falsifiable prediction and a contrary observable. Unknown roles must map to realistic field requests; not_applicable roles need a case-grounded reason. This inventory is a completeness check, not permission to force irrelevant components into the case.
