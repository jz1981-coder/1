# Phase92 — Protocol-to-Action Coverage Blind Run 1 Frozen

Date: 2026-12-25
Repository: jz1981-coder/1
Branch: redesign/knife-diagnostic-strategy-v2
Frozen JSON: PHASE92_PROTOCOL_TO_ACTION_COVERAGE_6_CASE_GPT6_RUN1_FROZEN_2026-12-25.json
Freeze commit: 7049cf2e397e2ccb31c70101b597d13a2e69610a

## 1. Blind integrity

- Six fresh cases: C1343, C1361, C1363, C1376, C1387, C1390.
- Only symptom-table rows were used; answer rows remain unopened at freeze.
- Each prompt was rendered by the repository's actual prompt builder with Engine snapshot facts, candidate mechanisms/predictions, runtime atom and K-operator retrieval, the complete 48-protocol contract, and the host-generated required-check catalog.
- The new protocol-to-action coverage instructions and stable check IDs were included.
- This is one GPT-6 session, not three independent sessions, not Yuanbao and not a field trial.

## 2. Frozen first actions

| Case | Host-retrieved K operators | Primary | First action |
|---|---|---|---|
| C1343 | K01, K02, K04, K06 | K04 | Capture Profibus master/node diagnostics, error counters, affected/unaffected drive readiness and first alarm timestamp in one fault record. |
| C1361 | K02, K04 | K04 | Compare pump-outlet and chuck-side pressure during one secured clamp request, including build-up and hold. |
| C1363 | K02, K04 | K02 | Synchronously capture turret-release command/response, shared hydraulic pressure, chuck pressure feedback and spindle permissive during one tool-change event. |
| C1376 | K04, K05 | K05 | Compare one automatic and one manual tool-change event using the same tool request, tracing NC request, PLC edge, sequence state and position confirmation. |
| C1387 | K01, K02, K04, K06 | K02 | Preserve first-out startup alarms, isolate and inspect oil ingress/contamination around the PSM fan before any energization or module replacement. |
| C1390 | K04 | K04 | Compare independently measured liquid level, sensor output and PLC input at the same moment; verify the first divergent boundary. |

## 3. Required-check coverage frozen

| Case | Relevant protocols | Unknown protocols | Required checks classified |
|---|---:|---:|---:|
| C1343 | 2 | 1 | 18 |
| C1361 | 2 | 0 | 14 |
| C1363 | 2 | 0 | 13 |
| C1376 | 1 | 0 | 5 |
| C1387 | 1 | 3 | 22 |
| C1390 | 0 | 0 | 0 |

Every required check belonging to each relevant/unknown protocol has an explicit status and request mapping. Checks not performed in the first action are retained as later-round work or explicitly marked not applicable with basis facts. C1390 has no specialist protocol trigger and uses the general physical-feedback path without force-fitting.

## 4. Scope limitation

This is a frozen first-action and protocol-required-check coverage output. It is not yet a complete `assemble_action_pool` runtime packet, a root-cause result or a 45-output independent-session benchmark. The next step is to reveal and score the six cases against their source answer rows, then separately validate a full runtime packet against the new host coverage gate.
