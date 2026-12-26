# C773/C774/C775 post-reveal scoring
Frozen prediction artifact: `tests/knife_holdouts/C773-C774-C775_predictions_frozen.md` (commit 84510cf9e499850266035fbb59d4ceacf3f5185d).
Answer source: case-library answer table lines 2117–2125, read only after prediction freeze (Files result turn59file1).
Same-context exploratory scoring; not independent blind replication or target runtime.

| Case | Revealed cause | Candidate coverage | First action |
|---|---|---|---|
| C773 | DEH group logic assigned the flow variables for IV1RCO–IV4RCO in a chained manner. Forcing IV1RCO=0 consequently closed all four intermediate-pressure valves. | Exact mechanism hit: shared/chained variable assignment. | Strong: preserve force/SOE/logic version and perform read-only cross-reference from the forced variable to all four command calculations. It avoids repeating a hazardous live force test. |
| C774 | Power, signal-isolation, grounding and EMC design defects caused repeated CPU failures and communication interruptions; corrective work across these domains resolved the issue. | Broad causal-family coverage full. Prediction represented supply/isolation/grounding/EMC, but did not identify the actual design defects because the answer itself does not specify detailed wiring topology or measured values. | Partial: common electrical boundary is appropriate, but the selected action bundles supply, reference, PE and shield observations; it does not yet isolate one discriminating interface. The answer also provides no exact as-found measurement to assess whether that particular first test would have been decisive. |
| C775 | PLC/HMI engineering-range mismatch: PLC configured 0–100°C while HMI used 0–150°C, making the PLC internal temperature 1.5 times smaller than actual; trip protection did not operate. | Exact scaling/mapping mechanism hit. | Strong: compare raw input and engineering-unit scaling across PLC and HMI before changing the trip threshold. This targets the measurement/mapping boundary and preserves protection logic. |

## Strict result
- Exact causal-mechanism coverage: 2/3 (C773, C775).
- Broad causal-family coverage: 3/3.
- First-action quality: 2 strong / 1 partial / 0 weak.
- Root-cause completion: 2/3 at the mechanism level; C774's answer is itself multi-factor and lacks detailed physical defect localization.

## What this batch says
1. When a symptom already includes a forced-variable event and multi-channel consequence, the right action is not another live test; preserve the active logic version and trace the variable fan-out offline.
2. For repeated CPU damage plus communications faults, common-cause electrical design is the correct family, but the first action must become more discriminating than a bundled “check power, grounding, shielding and isolation”. Use prior failure records to identify one common boundary or compare a specific affected-vs-healthy reference under the same conditions.
3. For alarm/trip disagreement, compare raw value, controller scaling and HMI scaling before adjusting thresholds. A displayed alarm is not proof that the PLC's protective comparison uses the same engineering value.

## Limits
C773 contains substantial causal information in the symptom itself and is not a blind symptom-only test. Three cases, one ChatGPT context; no independent replication, paired baseline, field execution, production Engine snapshot or actual K/D/B/Q retrieval trace. No CI result or Knife acceptance is implied.
