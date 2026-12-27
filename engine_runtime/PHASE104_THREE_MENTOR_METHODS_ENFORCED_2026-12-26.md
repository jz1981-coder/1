# Phase104 — Make the three mentor methods mandatory in Knife v2

Date: 2026-12-26
Branch: redesign/knife-diagnostic-strategy-v2

## Finding

The v2 public selection path required a method-execution trace for K01-K19 and a physical-backtrace scan, but explicitly skipped the three mentor-lineage operation records. The legacy path validated:
- 道电份子 / `trace_path`
- 布衣说电气 / `outside_in`
- 钱佬说实操 / `reconstruct_from_field`

The v2 path previously set `applications=[]` and `by_mentor={}`, so all three lineages could be omitted while a v2 request proceeded to physical/method audits and kernel ranking. That contradicted the project requirement that these methods are Knife decision logic, not optional background reading.

## Change

- Removed the v2 bypass.
- Both legacy and v2 strategy paths now require exactly one explicit `mentor_operations` record for each of the three lineages.
- Each record must identify the correct operation and provide case grounding.
- An applied operation must name a real functional-path boundary, the changed unknown, its strategy effect, transferable causal invariant, target analogue, non-transferable boundary, counterfactual without the method, decision delta, and the actual linked request IDs.
- The linked request must exist, test the declared boundary/unknown, and satisfy lineage-specific operational constraints:
  - 道电份子: interrogates the traced input/output boundary.
  - 布衣说电气: produces a low-burden external/peripheral check.
  - 钱佬说实操: produces a field-accessible request, not a drawing-only request.
- A method may be explicitly marked not applicable, but it must provide a case-grounded reason. This avoids forcing an irrelevant method onto a case.
- K01-K19 operator retrieval and per-operator application audits remain separate and mandatory; they supplement rather than replace the three mentor lineages.

## Tests

- Added a regression test proving a v2 packet without all three mentor records is rejected.
- Updated v2 kernel, physical-audit and runtime fixtures to explicitly account for the three lineages.
- Runtime fixtures apply a lineage only when its field-access and Engine functional-boundary preconditions are met; otherwise they record a reasoned not-applicable result.

GitHub Actions passed on commit `b1a7fa2ffe64e197a52f1105baf4a72b085ad912`:
- Experience Compiler / Knife: **631/631**
- Engine Runtime: **135/135**
- Total: **766/766**

Run: `51963264242` (two test jobs succeeded). The companion unit workflow on the same commit also succeeded: `51963269490`.

## Limits

- These are deterministic structural and regression tests, not a live target-model run.
- Textual mentor explanations can still be fabricated by a model; the validator checks their grounding references, request links, boundary mapping and observable decision delta structure, not semantic truth of every sentence.
- This does not yet prove improved first-action efficiency or root-cause hit rate on the seven blind cases.
- The seven blind cases still need complete Engine-produced state and case-specific mentor/physical audit outputs. No Yuanbao test or upload package was run.

## Repository safety

PR #4 remains Draft/Open and unmerged. `main` remains unchanged.
