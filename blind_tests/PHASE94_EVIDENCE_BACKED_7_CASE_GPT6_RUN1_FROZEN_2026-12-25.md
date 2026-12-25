# Phase94 — Evidence-Backed Seven-Case Blind Run 1 Frozen

Date: 2026-12-25
Repository: jz1981-coder/1
Branch: redesign/knife-diagnostic-strategy-v2
Frozen predictions: PHASE94_EVIDENCE_BACKED_7_CASE_GPT6_RUN1_FROZEN_2026-12-25.json
Freeze commit: c7acbc6e2677282dfda76c1ccc48d8345ec59945
Prompt workflow: 51811669796 (success)

## 1. Blind integrity

- Seven fresh cases: C1346, C1353, C1364, C1366, C1378, C1386, C1391.
- Only symptom rows were used; answer rows remain unopened at freeze.
- Each prompt was rendered with the actual prompt builder, Engine facts/candidate views, host atom/operator retrieval, all 48 protocol definitions, and the host required-check catalog.
- Every covered/deferred protocol check has verbatim `coverage_evidence` copied from the host check text and included in the cited request question.
- Every case includes an explicit `first_action_priority` record with selected request, covered check IDs, Engine mechanisms separated and priority reason.
- This is one GPT-6 session, not three independent sessions, not Yuanbao and not field execution.

## 2. Frozen first actions

| Case | Host K operators | Primary | First action |
|---|---|---|---|
| C1346 | K01, K04, K06 | K04 | Capture commanded/actual speed and position, following error, current/torque, encoder state and first alarm through one unstable stop. |
| C1353 | K02, K04 | K04 | Preserve first-out alarm order and capture drive input/DC bus, current, drive-ready, servo-enable/VDI and E-stop states together. |
| C1364 | K04 | K04 | Compare pump-outlet, chuck-branch and independent chuck pressure with pressure-switch/PLC input during one clamp-and-hold event. |
| C1366 | K04 | K04 | During an approved static clamp test, capture valve output, cylinder pressure, piston/drawbar position and clamp confirmation through the sudden return. |
| C1378 | K04 | K04 | Compare compressed-air source, regulator outlet and hydrostatic-unit inlet pressure at startup using an independent gauge. |
| C1386 | K02, K04 | K02 | Preserve first-out order and capture common rails, PLC/I/O states, hydraulic pressure, tool-pot feedback, axis limit inputs and E-stop state together. |
| C1391 | K04 | K04 | At approved slow speed, capture physical reference switch, encoder index, NC feedback input and axis position before the hard limit. |

## 3. Protocol review and evidence coverage

- All 48 protocols were reviewed for each of the seven cases (336 protocol reviews).
- Relevant/unknown protocols have every host required-check ID classified exactly once.
- Every covered/deferred check carries verbatim evidence and a cited request.
- C1378 has no specialist protocol trigger and uses general pneumatic source-to-receiver localization without force-fitting.
- The complete check-by-check rows, prompt hashes and request mappings are in the frozen JSON.

## 4. Scope limitation

This is a frozen first-action, protocol-coverage and priority record. It is not yet a complete runtime strategy packet accepted by `evaluate_strategy`; the next step is to run the output through the actual host validator, then reveal and score the seven source answer rows. No root-cause acceptance claim is made before reveal.
