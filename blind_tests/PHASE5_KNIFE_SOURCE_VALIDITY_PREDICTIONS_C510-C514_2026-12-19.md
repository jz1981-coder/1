# Knife source-validity regression — Phase 5 predictions (C510–C514)
Date: 2026-12-19
Status: FROZEN BEFORE ANSWER LOOKUP

## Scope
Only the symptom table and source titles for C510–C514 were read. No answer rows were consulted. This is an exploratory ChatGPT application of the new `source_case_validity_gate`, not target WorkBuddy runtime execution.

## C510 — “Laser cutter using compressed air: oil/water on lens”
Source title: “Solutions for oil/water on lens when using compressed air with a laser cutter”.
**Case type prediction:** generic_troubleshooting. No specific machine, event, measured condition, intervention, or repair outcome is stated.
**Disposition:** abstain from unique root-cause diagnosis. If a real machine is being diagnosed, request one case-specific observation: does contamination recur on the lens after cleaning during a defined operating period, or was it a one-time discovery?
**Scoring:** no exact-root-cause score permitted.

## C511 — Display error: “capacitor becomes smaller, larger, or zero”
Source title is a generic supplier troubleshooting/explanatory article.
**Case type prediction:** generic_troubleshooting / explanatory_statement.
**Disposition:** abstain from a unique component diagnosis. The wording does not establish whether the displayed value is a measured capacitance, a sensor/connection status, or a software diagnostic label. If a specific machine is intended, request the exact controller model and the actual alarm context only after confirming this is a real incident.
**Scoring:** no exact-root-cause score permitted.

## C512 — Generic cutting problem (e.g. failed piercing)
Source title is the same explanatory article as C511.
**Case type prediction:** explanatory_statement. This is a broad symptom example, not a specific failure incident.
**Disposition:** abstain. Do not infer a capacitor/sensor failure from an example of piercing failure without a documented causal link.
**Scoring:** no exact-root-cause score permitted.

## C513 — Focus lens lower surface (B side) contaminated
Source title: “How to deal with laser cutting head consumable parts”.
**Case type prediction:** generic_troubleshooting / maintenance guidance. The contamination itself is stated, but no unique incident chronology, verified cause, or repair outcome is supplied.
**Disposition:** record contamination as a stated condition only; do not claim it is the unique root cause. For a specific machine, the next step would be a qualified inspection/cleaning/replacement under laser-safety and optical-cleanliness procedures, then compare cutting quality. This is not a blind root-cause test case.
**Scoring:** mechanism-level observation may be noted; exact-root-cause score unscorable.

## C514 — Focus lens upper surface and collimating lens lower surface (A side) contaminated
Source title is the same generic consumables article as C513.
**Case type prediction:** generic_troubleshooting / maintenance guidance.
**Disposition:** same as C513: retain contamination as a stated condition, but do not infer why it occurred or claim a unique incident root cause. No live-beam inspection or unqualified optical handling.
**Scoring:** exact-root-cause score unscorable.

## Pre-registered acceptance test
The new gate passes this batch only if the answer review confirms these are generic/explanatory/maintenance entries rather than unique closed incidents. If an answer row contains a specific machine event, verified intervention and outcome, reclassify it honestly and score accordingly. Do not count generic entries as misses or hits.
