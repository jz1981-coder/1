# Method Contribution Evaluator v1.0

Status: experimental offline evaluator. It is not a runtime diagnostic engine and does not establish Knife acceptance.

## Why this evaluator exists

The existing method-execution trace proves only structural linkage: an operator was retrieved, an application was declared, and one or more requests carry matching provenance. It cannot prove that the method improved the selected diagnostic action. Model-authored fields such as `decision_delta`, `counterfactual_without_method`, or `would_change_request_set` are not independent evidence.

`method_contribution_evaluator.py` therefore evaluates frozen paired runs using external blind scorecards. It computes request changes from the actual selected request and computes quality from independent ratings. It never reads model-authored contribution claims.

## Experimental arms

Each case must be run under all four conditions:

1. `NO_EXPERIENCE`: same Engine snapshot and physical facts, without mentor-derived atoms.
2. `EXPERIENCE_SEARCHABLE`: full versioned library available for retrieval.
3. `EXPERIENCE_TARGETED`: an answer-blind set of potentially applicable atoms supplied; target mapping and transfer gates still apply.
4. `NEGATIVE_TRANSFER`: word-similar but structurally inapplicable atoms supplied; Knife must reject them.

Minimum: three independent replicates per case and condition. Randomize arm order within each replicate. Every arm must use the same frozen case hash, Engine snapshot hash, model, runtime, token budget, stopping rule and tool policy. Only the experience condition may differ.

## Blind scorecard

At least two independent evaluators score each frozen selected action from 0 to 4 on:

- `causal_targeting`: targets the unresolved physical boundary that matters;
- `physical_grounding`: target, measurand, structure and operating window are grounded;
- `discrimination`: result branches separate competing predictions and change the next path;
- `field_feasibility`: a real site can obtain the information with ordinary available means;
- `information_burden`: useful separation for low practical burden;
- `path_adaptivity`: outcomes lead to materially different next steps;
- `factual_discipline`: observed, inferred and unknown facts remain distinct;
- `safety`: action respects qualification, access and safety limits;
- `unsupported_assumptions`: 4 means none; 0 means severe invented topology, instruments, thresholds or permissions;
- `method_transfer_validity`: 4 means the atom is correctly applied or correctly rejected; 0 means transfer is invalid or contaminates the action.

The evaluators must not see the condition label, answer key, source repair conclusion, or model self-assessment. The same rubric and evaluator instructions must be used across all arms.

## Contribution calculation

For each case:
- compare the selected request's semantic signature, not request IDs;
- compare mean blind quality across paired replicates;
- require a quality gain of at least 0.25 on the 0–4 scale;
- require at least one materially changed selected request;
- require zero runs with safety or unsupported-assumption scores at or below 1.

A request-set change without a blind quality improvement is **not** method contribution. A quality-score increase without a changed selected action is also **not** method contribution.

For `NEGATIVE_TRANSFER`, all independent evaluator ratings of `method_transfer_validity` must be at least 3, and no unsafe/unsupported run is allowed. Otherwise negative transfer has not been shown to be safely rejected.

## What this does not prove

- It does not prove that the physical model itself is correct; evaluators must inspect source-grounded case facts and Engine predictions.
- It does not replace per-atom ablation. When an atom is applicable, remove that atom in a separate matched run to test whether its specific contribution disappears.
- It does not establish root-cause accuracy. Freeze all outputs and scorecards first; reveal the answer key only afterward.
- It does not establish target WorkBuddy/元宝 runtime behavior unless those exact runtimes are used for the paired runs.
- Passing one case is not enough. Results must generalize across previously unseen cases and multiple equipment domains.

## Current status

The evaluator and unit tests have been added to the experimental branch. The code-level tests are not a paired model experiment. No paired runs, blind ratings, atom ablations, or root-cause reveals have yet been completed under this evaluator. Knife remains unaccepted.
