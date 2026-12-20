# C769/C770/C771 post-reveal scoring
Frozen prediction artifact: `tests/knife_holdouts/C769-C770-C771_predictions_frozen.md` (commit 72b1d758cfac0b44078df4b7ba81ded1be590e8f).
Answer source: case-library answer table, retrieved after prediction freeze (Files result turn57file0).
Same-context exploratory scoring; not independent blind replication or target runtime execution.

| Case | Revealed mechanism | Engine candidate coverage | Knife first action |
|---|---|---|---|
| C769 | Micro-oil ignition produced high-energy EMI; it coupled through the cable into the thermocouple measurement module. Two thermocouples were too close to the ignition gun; relocating them resolved the fault. | M1 covered the exact causal family and the ignition-event relationship. The prediction did not explicitly prioritize cable proximity/separation as the physical coupling path. | Partial: preserving event correlation and module diagnostics was safe, but the strongest low-burden first action should have been to compare the affected thermocouple cable route/separation/shielding with the ignition source, after safe isolation. The chosen action delayed physical coupling localization. |
| C770 | Vertical mounting plus mechanical vibration loosened module-base contacts; humid/heat conditions oxidized contacts, creating an intermittent DP-bus connection. Touching modules restored contact. | M1/M2 covered loose/oxidized common expansion-bus contact. Vibration and humidity were represented as possible contributors but not elevated from the symptom. | Strong: inspect the common upstream expansion-bus connection with the station de-energized, preserving as-found retention/contact condition before reseating. This targets the shared failure boundary and avoids unsafe live pressing. |
| C771 | Modbus communication link failed, preventing multi-point temperature data from reaching DCS; handling the DCS communication card restored all 36 points. | M1/M3 covered the exact communication-path / DCS-interface causal family. The actual failed DCS communication card was not uniquely identified before reveal. | Strong-to-partial: source-versus-DCS receive comparison is discriminating and avoids 36 independent loop checks. However, a more efficient first action would inspect the shared DCS Modbus communication card's diagnostics/link/receive counters first, because all 36 points failed together. |

## Strict result
- Exact causal-family coverage: 3/3.
- Exact component/mechanism detail hit: 1/3 (C770 common bus contact was specifically predicted; C769 cable coupling and C771 DCS comm card were not selected as leading exact component).
- First-action quality: 2 strong / 1 partial / 0 weak.
- Root-cause completion: 0/3. These predictions did not establish all revealed physical details or verify repair closure.

## What this batch says
1. Event correlation is useful but is not enough: when an ignition/switching source and a signal cable are both implicated, the next step must localize the physical coupling route, not stop at a time correlation.
2. A group of downstream modules failing together plus recovery on touch is a strong common-boundary clue. Inspect the shared connector/bus mechanically and environmentally before replacing modules.
3. When many DCS points fail simultaneously, prioritize the shared communication interface/card and its diagnostics over checking each instrument loop. Compare source data and DCS receive status only to discriminate whether the failure is upstream or at the DCS interface.
4. Do not treat this batch as evidence of stable generalization: all three are DCS/I/O cases from a related source family, and the scoring is same-context.

## Limits
Three cases from one case-library source cluster, one ChatGPT context, no independent sessions, paired baseline, field execution, production Engine snapshot, or actual K/D/B/Q retrieval trace. No CI result or Knife acceptance is implied.
