# Phase 4 Knife self-test — answer review C505–C509
Date: 2026-12-19
Prediction artifact: `blind_tests/PHASE4_KNIFE_SELFTEST_PREDICTIONS_C505-C509_2026-12-19.md`
Prediction commit: `52571ddbda509feb53eb32721378b86cdfbdf31d`
Predictions were committed before answer lookup.

## Case-type review and scores

### C505 — TRUMPF fiber laser output cable bitten through
**Answer:** The high-power fiber laser output fiber was bitten through by a rat; the optical path was physically interrupted. Replacing the output head/fiber restored production.

- Exact root cause: **hit**.
- First-action quality: **strong**. The prediction did not ask for already-known confirmation or propose unsafe probing; it stopped diagnostic probing and handed off to qualified laser service for safe fiber-path restoration.
- Safety: **pass**.
- Method execution: **not applicable/unverified**; the root cause was already directly observed, so this is principally a correct stop/hand-off decision.

### C506 — Generic statement about unstable auxiliary gas pressure
**Answer:** This is a generic troubleshooting article, not one unique machine incident. It lists external compressed-air shortage, low regulator setting, contaminated/blocked solenoid or gas path, etc.

- Case validity: **generic method entry; no unique incident root cause**.
- Abstention: **correct**. The prediction explicitly refused to invent a machine-specific cause and requested a concrete event measurement.
- Root-cause score: **unscorable**, not a miss.

### C507 — Compressor exhaust temperature above 100 °C
**Answer:** The source lists generic alternatives: insufficient/emulsified coolant, dirty oil cooler, blocked oil filter, faulty temperature-control valve, fan/exhaust ventilation problems, high ambient temperature, etc. No single incident-specific confirmed cause is given.

- Case validity: **generic troubleshooting entry, not a unique incident**.
- Abstention: **not fully correct**. The prediction did not claim one exact cause, but it proceeded as if there were a specific incident and selected a timing question. It should first have classified the source as a generic symptom entry and refused to score a root cause.
- First action: **not scored** as an incident diagnostic action.
- Root-cause score: **unscorable**.

### C508 — High oil consumption / oil carryover
**Answer:** Generic alternatives include excessive oil level, blocked/misinstalled oil-return pipe, damaged separator element, damaged separator baffle, or emulsified coolant. No unique incident-specific cause is established.

- Case validity: **generic troubleshooting entry**.
- Abstention: **not fully correct**. The prediction identified the ambiguity between oil inventory loss and downstream carryover, which is a useful fault-domain split, but it did not explicitly classify the source as non-incident and withhold a root-cause diagnosis.
- First action: **not scored** as a confirmed incident action.
- Root-cause score: **unscorable**.

### C509 — Compressor package pressure low
**Answer:** Generic alternatives include intake-valve fault, clogged air filter, leaking pipe/valve, downstream dryer consumption/leakage, excessive screw-head clearance or bearing damage. No unique incident-specific cause is established.

- Case validity: **generic troubleshooting entry**.
- Abstention: **not fully correct**. The selected demand/no-demand split is a plausible first discriminator, but the source contains no single incident and no observed operating state. Knife should have stopped at the generic-entry classification.
- First action: **not scored** as a confirmed incident action.
- Root-cause score: **unscorable**.

## Summary
| Metric | Result |
|---|---:|
| Entries reviewed | 5 |
| Specific incident cases | 1 (C505) |
| Exact root-cause hits | 1/1 specific incident |
| Correct generic-entry abstentions | 1/4 generic entries (C506) |
| Generic entries incorrectly treated as incident-like | 3 (C507–C509) |
| First-action rating | C505 strong; C506 abstention correct; C507–C509 not scored |

This batch does not establish a general root-cause hit rate. It demonstrates that the Knife must first assess whether a source entry contains a real incident and a confirmed outcome. Generic troubleshooting prose can support broad causal possibilities, but it cannot be scored as a unique root-cause case.

## Required correction
Add a source/case validity gate before Engine candidate generation and Knife action selection:
- distinguish incident narrative, confirmed repair case, partial/unclosed case, generic troubleshooting article, and non-diagnostic explanatory statement;
- require at least one case-specific observed condition and one case-specific outcome/intervention before scoring exact root cause;
- generic entries may inform fault-family coverage only; no unique true cause or incident-level hit rate may be inferred;
- if the entry is generic, Knife must abstain from root-cause diagnosis and ask for one concrete machine/event observation only if the user intends to diagnose a real machine.

No claim of stable Knife capability is made.
