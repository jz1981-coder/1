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
- `information_requests`: concrete requests with outcomes and mechanism effects.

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

The trace is an audit trail, not proof of semantic correctness. A well-formed trace can still contain bad engineering reasoning.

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
