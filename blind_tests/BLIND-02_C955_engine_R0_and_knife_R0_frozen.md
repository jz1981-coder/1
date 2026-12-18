# BLIND-02 / C955 — Engine R0 + Knife R0 frozen output

- Test input: `blind_tests/BLIND-02_C955_frozen_prompt.md`
- Branch: `redesign/knife-diagnostic-strategy-v2`
- Test status: symptom-only model-side exercise
- Answer/repair section: NOT ACCESSED
- This is a reasoning packet, not production Engine execution, not a formal L0 candidate-state settlement, and not a field test.

## 1. Evidence ledger

### Observed facts (only)
- F1: The adjustment handwheel for the unwinding-side steel roller cannot be turned despite operator effort.
- F2: The roller gap is described as stuck.
- F3: The parent coil vibrates between the shafts.
- F4: Material begins to wrinkle and wander; scrap risk is imminent.

### Not observed / unknown
- Whether the line is running, stopped, isolated, or still contains stored mechanical energy.
- Exact handwheel-to-adjuster transmission topology.
- Whether the handwheel is direct mechanical, geared, screw-driven, hydraulic, motor-assisted, or another arrangement.
- Whether a lock, clamp, brake, detent, or interlock exists and its state.
- Roller, bearing, slide, shaft, support, and frame condition.
- Coil clamping, shaft engagement, coil eccentricity, unwind tension, drive/brake control, and speed state.
- Whether F1-F2 preceded F3-F4, whether they began simultaneously, or whether they share a cause.
- Any OEM limits, safe release procedure, measurement points, instruments, or site authorization.

No unknown above is silently promoted to a fact.

## 2. Minimal causal graph

### Chain A — adjustment jam
Operator input
→ handwheel/input interface [topology unknown]
→ transmission / constraint / actuator [topology unknown]
→ roller adjustment support and output [topology unknown]
→ roller gap remains fixed.

The first abnormal interface is not localized. A blocked output can reflect an upstream input-interface fault, a transmission fault, an engaged constraint, or a loaded/seized output support. The symptom alone does not identify which.

### Chain B — coil/web instability
Coil/shaft support and clamping + unwind drive/brake/tension + roller geometry
→ coil rotational stability and web transport
→ web tension / lateral tracking / wrinkle formation
→ vibration, wrinkle and wander.

This is a functional dependency graph, not a claim about the machine's actual component arrangement. The supplied facts do not identify which branch is abnormal.

### Coupling hypothesis
A fixed or incorrect roller gap could contribute to web instability, but the prompt does not establish that the gap controls the observed coil vibration. Chain A and Chain B therefore remain separately accountable until a temporal or physical coupling is demonstrated.

## 3. Mechanism hypotheses (not formally admitted L0 candidates)

### M1 — internal adjustment transmission seizure
- Preconditions: a mechanical transmission exists between handwheel and roller adjustment output.
- Causal chain: internal seizure / obstruction / deformation → motion cannot pass through transmission → handwheel cannot rotate and gap cannot change.
- If true: once any separate locking constraint is confirmed released by the approved procedure, abnormal resistance remains within the transmission path; input and output motion fail to correspond.
- If false: the transmission itself is not the location of the blocking constraint; resistance localizes elsewhere.
- Unknowns: transmission type, access points, safe test procedure, and whether the output is independently movable.

### M2 — lock / clamp / brake constraint remains engaged
- Preconditions: an actual lock, clamp, brake, or equivalent constraint exists and acts on the adjustment mechanism.
- Causal chain: constraint remains applied or fails to release → adjustment path is restrained → handwheel cannot turn.
- If true: the verified constraint state correlates with the blocked state; following the manufacturer's release procedure changes the constraint state.
- If false: confirmed release does not remove the blockage; another interface remains suspect.
- Unknowns: existence, type, location, release indication, stored energy, and approved release method.

### M3 — output support / guide / roller load-path seizure or wedging
- Preconditions: the roller adjustment output is carried by a support, guide, bearing, slide, or equivalent load path.
- Causal chain: damage, skew, abnormal side load, or seizure in that path → output cannot translate/rotate as designed → resistance propagates back to handwheel.
- If true: evidence localizes resistance or abnormal geometry at the output/support path; behavior may depend on load or alignment state.
- If false: output/support path is not the blocking interface; resistance localizes upstream.
- Unknowns: actual support architecture, load direction, accessible inspection points, and safe unloaded condition.

### M4 — handwheel / input interface seized or mechanically damaged
- Preconditions: handwheel has a distinct input interface to the downstream mechanism.
- Causal chain: local input bearing/shaft/interface obstruction or damage → handwheel itself cannot rotate normally → no adjustment input reaches downstream mechanism.
- If true: the obstruction is localized at the input side; downstream mechanism may be mechanically free when properly separated, but separation is not authorized or proposed here.
- If false: input interface is not the source; blockage is downstream.
- Unknowns: interface construction, whether the handwheel can be inspected without removing guards, and whether it is mechanically coupled at all.

### M5 — independent / compound faults explain A and B
- Preconditions: no assumption that both symptom groups share one causal origin.
- Causal chain: one fault blocks adjustment (M1-M4 or another mechanism) while a second fault in coil clamping, shaft/support, unwind tension/braking, drive control, or web path causes vibration/wrinkle/wander.
- If true: resolving or explaining the adjustment jam does not fully account for coil vibration; the two symptom groups have distinct temporal or condition dependence.
- If false: a single demonstrated physical dependency links gap/adjustment state to coil/web instability and predicts both symptom groups.
- Unknowns: event chronology, synchronized observations, machine operating state, and the actual web/coil path.

M5 is a compound causal configuration, not a mutually exclusive peer of M1-M4. M1-M4 may also coexist with a separate Chain B fault.

## 4. Residual and falsifiability register

| Observation | M1 | M2 | M3 | M4 | M5 |
|---|---|---|---|---|---|
| Handwheel cannot turn | compatible, not specific | compatible if such constraint exists | compatible if load transmits backward | compatible | compatible |
| Roller gap stuck | compatible | compatible | compatible | compatible if input path is required | compatible |
| Coil vibrates | not explained by itself | not explained by itself | possible only if same support affects coil/shaft | not explained by itself | explicitly allows separate cause |
| Wrinkle / wander | not explained by itself | not explained by itself | possible if roller geometry/web path affected | not explained by itself | allows independent web instability |

No row is a confirmed positive or negative diagnostic result. No missing observation is treated as a contradiction.

## 5. Engine R0 conclusion

- Resolution: **mechanism family recognized; exact interface and root cause unresolved**.
- There is no evidence to rank M1-M4 decisively.
- The two symptom groups must remain separately modeled.
- The key missing discriminator for Chain A is the actual handwheel-to-adjustment topology and the location/state of any independent locking constraint.
- The key missing discriminator for Chain B is whether coil vibration tracks the roller-gap condition or has an independent source.
- No formal L0 candidate IDs, candidate-state changes, exclusions, or settlement arithmetic are asserted in this packet.

## 6. Knife R0 — independent action-planning review

### Critical unknowns that control action validity
1. Current machine state and site isolation/authorization status.
2. Actual adjustment assembly topology and OEM release procedure.
3. Whether coil vibration is occurring in a live operating state and whether continued operation presents immediate scrap or personnel risk.
4. Available approved observation points, instruments, and qualified personnel.

### Action pool considered

| Action | Diagnostic purpose | Why it is / is not admissible now |
|---|---|---|
| A0: Obtain exact machine model, OEM assembly drawing, and approved adjustment/lock-release procedure; compare drawing with externally visible actual assembly without removing guards | Resolve topology and determine whether M1-M4 represent real, distinguishable paths | Non-invasive information-gathering route; feasible only if model/records are available. It does not prove the failed component. |
| A1: Apply more force or reverse-force the handwheel | Attempt to distinguish a jam | Rejected: uncontrolled force, unknown mechanism and load, possible damage or sudden release. No approved torque/force limit. |
| A2: Release or loosen a presumed lock/clamp/brake | Test M2 | Rejected: existence and location are unknown; stored energy and safe procedure unknown. |
| A3: Remove guards, disconnect the handwheel, or separate transmission components | Localize M4 vs downstream blockage | Rejected: topology, isolation, stored-energy controls, authorization, and restoration procedure are unknown. |
| A4: Measure roller/shaft runout, guide alignment, or bearing condition | Test M3 / Chain B | Rejected for now: actual structure, safe measurement points, required instruments, and machine state are unknown. |
| A5: Observe coil vibration and web tracking under controlled operating conditions | Test Chain B and its relationship to Chain A | Rejected for now: operating risk, safe observation position, approved speed/load condition, and authorization are unknown. Do not continue operation solely to obtain data. |

### Knife decision
**No field diagnostic action passes all current hard gates. Fail closed.**

- A1-A5 are not dispatched.
- A0 is the only admissible preparatory information request, not a field test and not a root-cause discriminator by itself.
- If the line is currently operating with imminent material damage or unsafe vibration, personnel should follow the site's established stop/emergency and isolation procedure; this packet does not authorize continued operation or specify a stop sequence.
- No operator should force the handwheel, loosen an unidentified restraint, remove guards, or dismantle the mechanism based on this analysis.

### Exact next information request
Obtain the exact machine make/model and the OEM drawing or approved procedure showing the unwinding-side steel-roller adjustment assembly, including any lock/clamp/brake. This is the smallest information step that can turn the unknown topology into a valid action design.

## 7. Freeze and blind-test integrity

- Engine R0 reasoning packet frozen before answer reveal.
- Knife R0 action pool and fail-closed decision frozen before answer reveal.
- Answer/repair section remains unaccessed.
- No action has been executed; no ledger execution fact exists.
- No candidate has been formally killed, promoted, merged, or settled.
- This result is not a root-cause hit, not an independent blind-test pass, and not evidence of production capability.
