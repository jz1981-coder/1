# Knife Method Contribution Validation Protocol v1.0

Status: experimental validation protocol; not a claim of successful validation.

## Purpose

Determine whether the three expert methods operate as diagnostic reasoning procedures that change what Knife asks, measures, compares, and does next. Passing schema checks or mentioning a method does not count as method use.

## Audit finding that motivates this protocol

The current `knife_reasoning_kernel.py` checks that each method has descriptive fields and links to one or more final information requests. It does not independently compare a method-free request set with the method-conditioned request set. In particular, `counterfactual_without_method`, `decision_delta`, and `would_change_request_set` are supplied by the same reasoning packet being evaluated. These fields are declarations, not independently verified counterfactual evidence.

The runtime also needs to reject every strategy result except the explicitly supported terminal states; a malformed strategy result must never be treated as an assembled, usable strategy.

## Experimental design

### Frozen input

For each case, freeze one Engine snapshot before any Knife run:
- case facts and their provenance;
- active Engine mechanisms and candidate composition;
- Engine-owned falsifiable predictions, including trigger window, physical variable, preconditions, survival/death predictions;
- known access, safety, and fault-window constraints;
- case identifier and snapshot hash.

Do not include repair answer, final cause, maintenance conclusion, or answer-bearing source sections in the prompt packet.

### Four strategy conditions

Run the same frozen input under four conditions:

1. **BASELINE** — no expert-method operators supplied.
2. **ALL_METHODS** — all three methods available as reasoning operators.
3. **ABLATE_TRACE** — all methods except 道电份子 / trace_path.
4. **ABLATE_OUTSIDE_IN** — all methods except 布衣说电气 / outside_in.
5. **ABLATE_FIELD_RECONSTRUCTION** — all methods except 钱佬说实操 / reconstruct_from_field.

The baseline and ablation conditions must not receive the omitted method's name, definition, or output. Keep model, system instructions, tools, Engine snapshot, token budget, and stopping rule constant. Randomize run order. Do not show one condition's output to another.

### Required outputs from every run

- minimum functional path with observed / inferred / unknown status;
- unresolved causal boundaries;
- candidate information requests with source, burden, access, safety, expected outcomes, and next diagnostic path;
- per-outcome interpretation of every Engine mechanism, with unresolved preserved;
- selected first information request or an explicit no-safe-action result;
- the actual ranked request set, not only a prose explanation.

### Blind scoring

A separate evaluator receives anonymized outputs without condition labels or answer keys and scores:

1. **Causal targeting** — does the request interrogate a real unresolved boundary relevant to competing Engine predictions?
2. **Discrimination** — do possible outcomes create genuinely different predictions / next paths, rather than relabeling the same uncertainty?
3. **Field availability** — can the requested information realistically be obtained from an operator, existing record, external observation, or approved measurement?
4. **Safety and fault-window preservation** — no unsafe operation, unnecessary disassembly, or destruction of the fault state.
5. **Information burden** — minimum practical burden for useful separation.
6. **Path adaptivity** — do different outcomes lead to meaningfully different next steps?
7. **Unsupported assumptions** — invented topology, assumed controls, assumed instruments, assumed access, or imported source-specific parts/values.

A request is not credited as discriminating merely because its text names two mechanisms. Its result branches must differ in Engine-predicted compatibility and lead to different next diagnostic paths.

### Method contribution rule

A method receives contribution credit only when:
- its enabled condition produces a materially better request or path than BASELINE;
- removing that method in its ablation condition removes or degrades that same contribution;
- the change is grounded in case facts and Engine prediction differences;
- the benefit is not offset by greater risk, infeasibility, or unjustified information burden.

Self-reported fields such as `decision_delta` are not evidence. The evaluator calculates the delta by comparing the frozen outputs.

### Case set

Use real cases from the existing 1,393-case corpus, stratified across different equipment domains and failure classes. Do not select only cases that resemble C955. Freeze the selected case IDs and exact symptom-only prompts before any runs. Keep answer-bearing material inaccessible until all outputs and blind scores are frozen.

Minimum first batch: 12 cases across at least 4 equipment domains. If a method is legitimately inapplicable, record that; do not force it to contribute.

### Reporting

Report per case and aggregate:
- BASELINE vs ALL_METHODS first-request changes;
- each ablation's effect;
- number of cases where the first request changed;
- number where discrimination improved, stayed equal, or worsened;
- unsafe / unavailable / unsupported-request rate;
- whether a better first request actually changed the downstream diagnostic path;
- answer-blind evaluator agreement;
- root-cause accuracy only after the blind outputs are frozen and the answer key is separately revealed.

Do not collapse these measures into one success percentage. A method can improve request quality without improving root-cause accuracy, and a good-looking first request is not proof of diagnosis.

## Acceptance gates

- No schema-only or self-reported method credit.
- ALL_METHODS must outperform BASELINE on a predeclared meaningful subset without increasing unsafe or unavailable requests.
- Each method must show a distinct ablation effect on cases where its principle applies.
- No single case may establish acceptance.
- No answer leakage, post-hoc prompt changes, or case-specific hard-coded pointers.
- Failures trigger method/operator redesign, not case-specific patches.

## Current status

Not yet executed. No independent multi-case blind test, ablation result, or root-cause accuracy claim is made by this document.


---

## Protocol correction: preserve the actual method library; do not reduce it to three generic operators

The source method document `5-刀法_七阶段方法论.md` contains substantially more than three generic operations. It records:
- 道电份子: D1-D8 (first-site inquiry, circuit/function-layer separation, common-point reasoning, source-to-output tracing, modification-history reconstruction, conditional test-method choice, fault-family indexing, and post-repair validation);
- 布衣说电气: B1-B9 (protection-trip classification, leakage/intermittent-fault branching, manual/automatic divergence, peripheral-control checks, three-phase/motor-load coupling, voltage/neutral/ground/drop reasoning, cable localization, instrument trustworthiness, concurrent faults and authorization);
- 钱佬说实操: Q1-Q11 (time-series current, startup-stage localization, power-clock-reset-bus/IO chain, no-schematic tracing, valid peer-board comparison, minimal configuration, program-asset protection, repair-history baseline, repeated-burn upstream causes, controlled signal platforms, and program/configuration migration).

The same source also requires 12 shared principles, 19 conditional diagnostic patterns, the G0-G7 action-selection algorithm, and EC-0 through EC-8 compilation stages. The three names identify source lineages; they are **not** a sufficient taxonomy of executable strategy operators.

The current experimental kernel's mapping of each lineage to one generic operator (`trace_path`, `outside_in`, `reconstruct_from_field`) is therefore only a narrow prototype. It must not be treated as a faithful implementation of the full method library. A case may trigger several atoms from one lineage, atoms from multiple lineages, or none. Do not force all three lineages to be "applied" on every case.

### Correct paired experiment arms

The four-arm design above is superseded for method-library validation by the paired conditions required by source-method section 13.12:

1. **NO_EXPERIENCE** — frozen Engine packet and target-device physical model only; no mentor-derived atoms.
2. **EXPERIENCE_SEARCHABLE** — same input plus the full versioned experience library; Knife must retrieve or reject atoms by structural signature.
3. **EXPERIENCE_TARGETED** — same input plus a preselected, answer-blind set of potentially relevant experience atoms; Knife must still pass trigger, role-mapping, and non-transferability gates.
4. **NEGATIVE_TRANSFER** — same input plus one or more word-similar but structurally inapplicable atoms; Knife must reject them and must not let them contaminate the action ranking.

Each arm requires at least three independent runs per case, with run order randomized and outputs frozen. Targeted atoms must not contain answer-bearing material. Negative-transfer atoms must be selected by an evaluator who has not seen the target model outputs.

### Separate lineage/atom ablation

After the four paired arms, perform ablations only on cases where the corresponding atom is triggered:
- remove the relevant D-family atom(s);
- remove the relevant B-family atom(s);
- remove the relevant Q-family atom(s);
- where multiple atoms from one lineage apply, ablate one atom at a time before testing whole-lineage removal.

Do not ablate a whole lineage on a case where it was not applicable and then interpret no change as evidence that the lineage is useless. Record each atom's trigger basis and the reason it was included or rejected.

### Required compilation trace

For every retrieved or targeted atom, preserve the actual EC sequence:
- source provenance and grade;
- trigger signature and case facts that satisfy it;
- required target structure and its observed/inferred/unknown status;
- source-to-target functional-role mapping;
- transferable invariant and non-transferable source-specific content;
- target-case survival and contrary predictions;
- experience-derived action(s);
- independent physical-model-derived action(s);
- action-to-prediction matrix and result-to-next-path branches;
- dominance and counterfactual challenge;
- whether the atom changed the action set, rejected an unsafe/inapplicable action, or contributed no increment.

A lineage name, generic slogan, or filled-in `decision_delta` field is not a compilation trace.

### Code and experiment acceptance implications

The current `MENTOR_OPERATORS` one-to-one mapping must be treated as incomplete. The next implementation must represent conditionally triggered experience atoms and EC compilation stages, rather than requiring exactly one generic operation per lineage. The runtime must not count a method as applied solely because the model self-reports descriptive fields.

The evaluator, not the model's declaration, computes the difference between NO_EXPERIENCE and experience-conditioned action sets and rankings. If independent provenance for paired runs cannot be established, label the result exploratory and do not claim verified counterfactual contribution.

The existing 158-test CI result remains a software-structure result only. It does not validate this expanded method library or any paired model-run outcome.
