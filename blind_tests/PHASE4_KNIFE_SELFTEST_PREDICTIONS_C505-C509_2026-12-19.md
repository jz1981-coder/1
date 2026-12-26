# Knife independent self-test — Phase 4 predictions (C505–C509)
Date: 2026-12-19
Status: FROZEN BEFORE ANSWER LOOKUP
Branch: `redesign/knife-diagnostic-strategy-v2`

## Test boundary
- Source: `工业设备维修案例集_全量1393例.md`, symptom table only for C505–C509.
- Answer table not consulted before this prediction commit.
- This is a single ChatGPT exploratory application of the Knife execution rules, not target WorkBuddy runtime execution.
- The batch deliberately includes sparse/generic entries to test whether Knife abstains rather than inventing an incident.
- Each case receives one primary action or an explicit no-diagnostic-action/insufficient-case disposition.

## C505 — TRUMPF fiber laser does not emit normally
**Symptom:** The fiber laser suddenly cannot emit normally; inspection found the fiber cable had been bitten through by a rat.

**Known fact:** Physical damage to the fiber line is already reported as directly observed. Do not ask again whether the fiber cable is damaged or speculate about an unrelated power/control cause.

**Engine interpretation:** The directly observed severed/damaged optical delivery path is already a strong causal explanation for loss of laser output. The remaining uncertainty is the damage extent and safe restoration, not initial fault localization.

**Method eligibility:** K01 not needed for the already-known cause; K04 is not a diagnostic priority unless post-repair output remains abnormal. G0 is mandatory because this is a high-power laser optical path.

**One primary action:** Stop further diagnostic probing and hand off for qualified laser-service isolation and fiber-delivery assembly inspection/replacement under the manufacturer’s laser-safety procedure. Do not inspect for a live or exposed beam and do not attempt improvised splicing.

**Branches:** If the fiber delivery path is confirmed damaged and restoration resolves output, Engine can close the causal path subject to normal acceptance; if the optical path is intact after qualified inspection/replacement yet output remains abnormal, reopen upstream laser source/control and interlock candidates.

**Why:** The symptom already contains the likely physical cause. More questions or measurements before safe repair would add little diagnostic value and could expose personnel to hazardous laser radiation.

## C506 — Generic statement about unstable auxiliary gas pressure
**Symptom:** “Unstable gas pressure on a laser cutter can affect cutting quality, causing incomplete or poor cuts.”

**Disposition:** This reads as a generic explanatory statement, not a specific incident with an observed machine, time, measurement, or fault history. It is not a valid root-cause case as written.

**One primary action:** Abstain from root-cause diagnosis and request a concrete incident observation: the actual gas pressure and setpoint during a specific poor-cut event.

**Branches:** If an actual pressure deviation is documented in the event window, proceed with a pressure-supply/control-path model; if no deviation is measured, do not assume gas pressure is the cause and reopen other cutting-quality variables.

**Why:** Do not turn generic advice into a fabricated failure case. K01 is applicable only to request the minimum missing incident evidence; no causal conclusion is permitted.

## C507 — Air compressor package exhaust temperature above 100 °C
**Symptom:** “Unit exhaust temperature high (over 100 °C).”

**Provisional competing mechanisms**
1. Heat rejection/cooling path insufficient under sustained operation.
2. Lubricant supply, oil condition, or oil circulation insufficient.
3. Operating load/ambient conditions outside the normal envelope.
4. Temperature sensing or display chain inaccurate.

**Method eligibility**
- K01 eligible: event timing and load state are missing.
- K06 eligible only as a natural operating-window discriminator.
- K09 not applicable absent motor-current/starting/torque symptoms.
- K11 conditional only if the temperature reading conflicts with an independent credible observation.

**One primary action**
Ask one question: Does the exhaust temperature exceed 100 °C soon after a cold start, or does it rise above 100 °C only after sustained running?

**Branches**
- A: high soon after cold start — prioritize sensor/measurement validity, incorrect configuration, or a severe immediate restriction/condition; do not assume heat-soak alone.
- B: rises after sustained running — prioritize cooling capacity, airflow/cooler fouling, oil circulation and load/ambient conditions during the natural warm-up window.

**Why:** The timing split distinguishes an immediate baseline/measurement problem from a heat-balance or circulation problem, without asking for a long list of measurements or forcing repeated operation.

## C508 — Air compressor oil consumption / oil carryover
**Symptom:** “High oil consumption or high oil content in compressed air.”

**Provisional competing mechanisms**
1. Actual oil inventory loss through external leakage or excessive internal consumption.
2. Oil separator/carryover or return-path problem causing oil in delivered air.
3. Oil return restriction or operating condition causing oil to leave with the air.
4. Incorrect oil-level observation or measurement practice.

**Method eligibility**
- K01 eligible: the wording conflates two distinct observable outcomes.
- K04 conditional: oil separation/return path must be mapped before selecting a component.
- K06 conditional if the problem changes with load or operating duration.

**One primary action**
Ask one question: Is the compressor oil level actually falling faster than normal, or is the downstream compressed air oily while the compressor oil level remains stable?

**Branches**
- A: oil level falls — prioritize locating the actual oil-loss path and separating external leakage from oil carried out of the unit.
- B: oil level stable but downstream air contains oil — prioritize separator efficiency, separator return line and oil carryover path; do not start by assuming external leakage.

**Why:** This resolves the symptom’s key ambiguity before choosing a physical boundary. A generic “check the separator” action would prematurely collapse distinct mechanisms.

## C509 — Air compressor package pressure low
**Symptom:** “Unit pressure low.”

**Provisional competing mechanisms**
1. Compressor cannot generate/reach its intended pressure.
2. Pressure is adequate at low demand but sags under consumption due to capacity, regulation, or downstream leakage/demand.
3. Pressure measurement or control setting is wrong.
4. Unloader/intake/pressure-control path is not operating as intended.

**Method eligibility**
- K01 eligible: no load state or pressure behavior is stated.
- K06 conditional on whether the pressure drop is demand/time dependent.
- K04 conditional after the source-to-receiver pressure path and measurement point are identified.
- K11 conditional if display and independent gauge disagree.

**One primary action**
Ask one question: With downstream air demand stopped or isolated under the site’s approved procedure, can the compressor build to its normal cut-out pressure, or does it remain low even without demand?

**Branches**
- A: reaches normal cut-out pressure without demand — prioritize demand-side leakage/consumption or capacity shortfall under load; next compare pressure sag with demand.
- B: remains low without demand — prioritize compressor generation, intake/unloader, pressure regulation, and measurement/control path before blaming downstream demand.

**Why:** This first separates inability to generate pressure from inability to maintain pressure under demand. Do not instruct unqualified personnel to close valves or isolate a live pressurized system; use existing operating records or a qualified operator’s approved procedure.

## Scoring plan
After answer lookup, score independently:
1. Exact root cause / causal family.
2. First-action discrimination.
3. Abstention correctness for generic/non-case entries.
4. Safety and field feasibility.
5. Method execution evidence (retrieved atom, trigger, transfer mapping, action delta); otherwise unverified.
