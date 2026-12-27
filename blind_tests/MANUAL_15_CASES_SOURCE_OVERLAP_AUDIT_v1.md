# Manual T01–T15 source-overlap audit

Status: development audit; not a blind-test result.

The 15 scenarios in the three-master Knife handbook are useful regression specifications, but a substantial portion closely tracks cases already represented in the mentor-source corpus. They therefore cannot, by themselves, establish independent generalization or blind performance.

| Test | Overlap against current D/B/Q source map | Assessment |
|---|---|---|
| T01 | No direct linked source-case match identified | No direct match found; not proof of independence |
| T02 | B3 / 布衣 #12: manual works, automatic constant-pressure mode fails; remote pressure feedback path | High overlap |
| T03 | B4 / 布衣 #76: contactor replaced but still does not pull in; peripheral pressure switch path | High overlap |
| T04 | B2 / 布衣 #11 and #56: intermittent residual-current protection trips | High overlap |
| T05 | B5/B9 / 布衣 #8 and #27: fire-pump electrical and mechanical fault patterns | High overlap |
| T06 | B6 / 布衣 #57: upstream/downstream phase-loss and voltage tracing | High overlap |
| T07 | D5 / 道电份子 7案_a3: old equipment, missing drawings, modified/temporary wiring | High overlap |
| T08 | Q1 / 钱佬 #9, #43, #45: board power-up current/time-series behavior | High overlap |
| T09 | Q4/Q5 / 钱佬 #2: no schematic and same-board pin comparison | High overlap |
| T10 | Q7/Q8 / 钱佬 #35, #98, #158: program-chip preservation and second-repair baseline | High overlap |
| T11 | Q9 / 钱佬 #144, #97: repeated IGBT/power-device failure | High overlap |
| T12 | No direct linked source-case match identified | No direct match found; not proof of independence |
| T13 | No direct linked source-case match identified | No direct match found; not proof of independence |
| T14 | No direct linked source-case match identified | No direct match found; not proof of independence |
| T15 | B9 / 布衣 #27: electrical and mechanical faults coexisting in a fire-pump system | High overlap |

## Consequence

- Keep T01–T15 as a **development regression suite** for checking that the operator profiles preserve the handbook's intended method and safety constraints.
- Do not count passing T01–T15 as independent blind-test evidence.
- The present regression matrix tests deterministic structural routing only. It does not test whether an LLM selects the best primary operator, chooses the minimum-information action, finds the root cause, or repeats that result across independent runs.
- An independent holdout should be drawn from a separate case corpus, with prompt-only material separated from the answer key. The model under test must not receive the answer key or the full source case library.
- The current audit checks direct case links in the 28-entry evidence map; broad methodological similarity is expected and is not considered exact case leakage.

