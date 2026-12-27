# Phase 3 Knife self-test — answer review C500–C504
Date: 2026-12-19
Prediction artifact: `blind_tests/PHASE3_KNIFE_SELFTEST_PREDICTIONS_C500-C504_2026-12-19.md`
Prediction commit: `7b19eeb54d1c2dc17226fdbae638fca6c1d91ccb`
The prediction artifact was committed before the answer table was queried.

## Scoring rules
- “Exact root cause” requires the specific failed component/mechanism, not merely the same broad subsystem.
- “Causal family” means the prediction included the physical causal path that the answer later established.
- First-action quality is scored separately from root-cause coverage.
- C504 explicitly points to C503 in the answer table; it is a linked/duplicate case, not an independent confirmation. It is scored descriptively but excluded from any independent case count.
- This is a single ChatGPT exploratory reasoning pass, not target WorkBuddy execution, not independent multi-session blind validation, and not a paired baseline.

## Case-by-case review

### C500 — Profinet packet loss and encoder feedback jumps
**Answer:** The 20 kW laser cutting unit and six-axis robot shared a transformer and network. Common-mode noise coupled through power and ground into the communication reference, causing both Profinet packet loss and encoder feedback jumps. The source reports residual packet loss after basic grounding/spacing/ferrite measures; subsequent filtering and cable/shield changes removed the drops over a 72-hour run.

- Exact root cause: **partial**. The prediction included a common electromagnetic disturbance/shared reference path, but did not identify the shared transformer/network and common-mode coupling into the communication reference.
- Causal family: **hit**.
- First action: **partial**. Time-correlating existing packet-loss and encoder-jump records would test whether symptoms belong to one event, but it does not localize the common-mode coupling path. It is a useful zero-state first discriminator, not a root-cause locating action.
- Method execution: **unverified**. D4/K04-style boundary tracing was named, but no retrieved source atom ID or independently measured method contribution was demonstrated.
- Unsupported assumption risk: assuming usable synchronized logs exist. The prediction did mark this as conditional, which limits but does not remove the feasibility weakness.

### C501 — Chiller compressor contactor burnt
**Answer:** The contactor had been replaced during November maintenance and burnt again after about one month. The source attributes the damage to frequent compressor starts and contact arcing, with poor-quality/counterfeit replacement contactor; poor heat-exchanger fin cooling aggravated frequent cycling.

- Exact root cause: **partial**. The prediction included contact wear/overheating and compressor starting/load causes, but missed the decisive frequent-starting/cycling mechanism and poor heat-exchanger cooling, as well as the recently replaced contactor history.
- Causal family: **hit** (contactor contact damage / compressor start-load context).
- First action: **weak-to-partial; scored weak**. Asking whether the coil or main contacts burnt is a coarse failure-location split. The better first question, given the stated symptom and the method’s emphasis on event history, would be whether the compressor is short-cycling/frequently restarting and whether the contactor was recently replaced. The selected question did not prioritize the most causal unknown.
- Method execution: **unverified**. B4 was referenced conceptually but not traced to a retrieved source atom and its effect on the chosen action.

### C502 — Z-axis contour monitoring / reference point wrong
**Answer:** The Z-axis 400 sensor had aged and failed, causing the reference-point error. Replacement of the Z-axis reference sensor resolved the fault.

- Exact root cause: **partial**. The prediction included reference switch / encoder reference acquisition failure, but did not specifically identify the aged 400 reference sensor.
- Causal family: **hit**.
- First action: **partial**. Asking whether the coordinate is already wrong after homing or only fails during motion is a useful fork, but the symptom already directly identifies the reference point as wrong. A better first action would be to verify the reference sensor’s state/output at the homing event and whether the controller receives the transition. The prediction was one step too generic.
- Method execution: **unverified**. K04 was only conditionally named; no actual source-to-receiver action was produced.

### C503 — CO₂ laser cavity-pressure alarm
**Answer:** Multiple linked conditions were present: a loose 230 V transformer-secondary jumper, intermittent 24 V at pressure switch B50, and N₂/He inlet/outlet pressure differential/valve settings that did not establish stable cavity pressure. The source reports adjustment of the Y50 pressure switch and gas valves until the cavity pressure stabilized at 100 hPa and high-voltage readiness returned.

- Exact root cause: **no**. The prediction did not cover the combined electrical supply + pressure-switch + gas-pressure conditions as a multi-factor chain.
- Causal family: **partial**. It included actual cavity pressure loss and pressure-sensor/switch-chain possibilities, but omitted the upstream 230 V supply interruption and the specific pressure-switch control condition.
- First action: **partial**. Asking whether the REAL value is below 90 hPa distinguishes physical pressure loss from display/logic disagreement, but it does not distinguish a genuine gas-pressure deficiency from loss of pressure-switch control power. The actual answer required more than one causal stage; the first action should have been designed around the pressure-switch/high-voltage readiness chain without assuming a single cause.
- Method execution: **unverified**. The prediction did not show a retrieved D/B/Q atom or an auditable method-to-action delta.

### C504 — N₂ / He pressures abnormal
**Answer:** The answer table explicitly says “see C503”; it is the same cavity-pressure issue, with N₂/He inlet/outlet pressures and differential insufficient to establish cavity pressure.

- Exact root cause: **partial** (same linked cause as C503).
- Causal family: **hit**.
- First action: **weak**. The symptom already states both N₂ and He pressures are abnormal. Asking whether both are abnormal at the same time largely repeats the known fact rather than locating the next unknown. The better discriminator is the actual inlet/outlet pressure and differential at the time cavity pressure is low.
- Independence: **excluded** from independent-case totals because the answer explicitly links it to C503.

## Results summary
| Metric | Result |
|---|---:|
| Independent cases | 4 (C500–C503) |
| Exact root-cause hits | 0/4 |
| Causal-family hits | 2/4 full, 2/4 partial |
| First-action ratings | 0 strong / 2 partial / 2 weak |
| C504 | Linked duplicate; not an independent case |

This small batch does not estimate general performance. It does expose a specific failure: the Knife can often identify the broad subsystem, but it sometimes selects a low-value classification question instead of the unknown that most directly separates the root-cause mechanisms. It also failed to represent the multi-stage/multi-factor chain in C503.

## Required correction targets
1. Add a question-value gate: the one question must not merely restate a known symptom; it must split the strongest competing causal paths and be ranked against alternative questions.
2. Require a multi-factor / serial-dependency review where the symptom can arise from a chain (supply → control power → pressure switch/valve → process pressure → readiness), not just one isolated component.
3. For a stated reference-point error, prefer direct event-boundary verification at the reference sensor/controller input over a generic timing question, unless the timing is truly unknown and changes the path.
4. A method name or lineage mention does not prove method execution. Until a retrieved source atom, trigger facts, transfer mapping and actual action delta are logged, mark method contribution unverified.

No claim of stable Knife capability is made.
