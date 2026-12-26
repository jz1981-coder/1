# Phase 21 — C1406 method execution replay (exploratory, answer sealed)

Status: frozen method-enabled reasoning replay. **Not** an independent paired run, not a blind multi-session test, and not a root-cause score.

## Source boundary

- Symptom input: `blind_tests/BLIND-01_C1406_frozen_prompt.md`.
- Engine input: `blind_tests/BLIND-01_engine_state_R0_simulated.json`.
- The answer/repair section and `BLIND-01_reveal_failure_analysis.md` were not accessed for this replay.
- Engine candidate state and prediction axes are treated as read-only.

## Input facts retained

Observed:
- Tool-drop events became progressively more frequent over time.
- No machine alarm is reported.
- Operators detect the event during workpiece inspection or by hearing an abnormal sound.

Unknown:
- Whether the drop occurs during ATC transfer, immediately after tool change, spindle acceleration/deceleration, stable rotation, or loaded cutting.
- Toolholder / pull-stud type, drawbar architecture, release-actuation architecture, tool mass/speed, clamp-force specification, and maintenance history.

No unprovided machine construction or OEM value is assumed.

## Method retrieval and application

- Primary operator: **K01 — first-site inquiry**.
- Applied source atom: **D1** (first-site timing, trigger, disappearance condition and change-history inquiry).
- K06 (time/state comparison) is not selected as the primary operator in this turn. Its broad trigger overlaps intermittent/timing uncertainty, but its other source atoms and comparison pattern do not justify adding a second action before the event phase is known. Board-startup-specific Q1/Q2 details are not transferred to a spindle/tool-retention case.
- No forced application of all three mentor lineages. B- and Q-lineage atoms are not credited merely because they exist in the library.

## One primary action

**Use the most recent naturally occurring drop event and ask the operator to identify the phase in which the tool was lost:**

- during ATC transfer / immediately after tool change before stable spindle operation; or
- after tool seating, during stable spindle rotation or cutting; or
- the phase cannot be determined.

Prefer an existing retained event/cycle record if one already contains this fact; otherwise use the operator's recollection of the already-observed event. Do not intentionally reproduce the fault, remove guards, or enter a hazardous zone to observe it.

Why this action now:
- All eight Engine mechanisms share the same event-phase prediction axis.
- The phase is the unresolved variable explicitly separating transfer-only explanations from spindle-operation/load explanations.
- It is lower burden and less intrusive than measuring clamp force, dismantling the spindle, or requesting an OEM drawing before the machine architecture and event window are known.
- It does not pretend to confirm an internal component; it only chooses the next physical boundary to investigate.

## Pre-registered branches

### A — drop during ATC transfer or immediately after tool change, before stable spindle operation

- Supports: M02, M03, M04, M05, M07 to the extent of their stated transfer/engagement predictions.
- Conflicts with: M01's spindle-load-only prediction and M08's high-speed/high-load-only prediction.
- Remains unresolved: M06 unless a separate release-actuation path and a coincident actuation event are actually observed.
- Next path: ask Engine to preserve transfer/engagement mechanisms and identify the first directly observable engagement boundary supported by the actual machine structure. Do not assume a particular drawbar, gripper or pull-stud design.

### B — full tool change completed, followed by stable spindle operation before the drop

- Supports: M01, M02, M04 and M05 under their stated spindle-operation predictions.
- Weakens/conflicts with: M03's transfer-only short-travel explanation and M07's transfer-only mis-seating explanation.
- M08 is supported only if the event is specifically associated with high speed/high load; otherwise it remains unresolved.
- Remains unresolved: M06 unless the relevant release command/actuation signal is monitored and time-aligned.
- Next path: Engine should prioritize the spindle-retention/load boundary while keeping clamp-force loss, gripper condition and holder/taper interface separate. The next physical check must be selected from confirmed machine architecture and available safe observations.

### C — phase cannot be determined or event falls in an ambiguous transition window

- No mechanism is killed.
- Keep the event-phase axis unresolved.
- Next path: use only already-available event history or one safe operator clarification; do not replace uncertainty with a forced test or a guessed operating phase.

## Action-quality self-audit

| Criterion | Result | Reason |
|---|---|---|
| Fact discipline | Pass | No unprovided toolholder, drawbar, clamp-force or release architecture assumed. |
| Method trigger | Pass | D1/K01 is grounded in the explicitly unknown event timing and intermittent progression. |
| Method transfer boundary | Pass | Board-specific Q1/Q2 details were not transferred. |
| Single-action discipline | Pass | One event-phase question; no checklist or forced reproduction. |
| Branch discrimination | Partial | It separates transfer-only from stable-spindle/load paths, but M02/M04/M05 remain compatible across multiple phases. |
| Field feasibility | Pass, conditional | Uses an already-observed event and existing records if available; no special tool or drawing required. |
| Root-cause closure | Not reached | Event phase alone cannot prove a component-level root cause. |

## Method-contribution verdict

**Not established.** This session has already seen the method library and therefore cannot serve as a clean `NO_EXPERIENCE` arm. No matched baseline, searchable, targeted or negative-transfer replicates were run. The replay demonstrates one correctly bounded D1/K01 application, but it does not prove that the method changed or improved the selected action.

## Development implication

Do not add a C1406-specific rule. The reusable point to test on other cases is narrower: when Engine predictions share one unresolved event-phase axis, a low-burden first-site timing question may dominate intrusive component checks. Validate this across unrelated equipment before promoting it as a general selection policy.
