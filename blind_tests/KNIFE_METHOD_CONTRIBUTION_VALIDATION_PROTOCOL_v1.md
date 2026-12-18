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
