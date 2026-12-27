# Knife holdout scoring after reveal — C815 / C817 / C822

- Round: Phase 30
- Frozen prediction commit: b65df30c16c0ce92cc7ef896afc03ae74dfacf10
- Answer source: case-library answer table, rows C815–C822, read only after the prediction file was committed.
- Branch: redesign/knife-diagnostic-strategy-v2
- PR: #4 (Draft/Open; not merged)
- Evaluation mode: same-context exploratory holdout. Not an independent blind test and not field verification.

## C815 — coiler expansion/retraction failure

### Revealed case conclusion
Expansion slide blocks were worn and galled; the drum's internal mechanism was mechanically seized. External hydraulic pressure, oil pressure, and expansion/retraction action checks were normal. Increasing pressure, jack assistance, and hammering while retracting did not free it. After protected return winding and disassembly, the galled slide blocks were addressed and the drum retracted normally.

### Prediction score
- Causal-family coverage: **Strong**.
- Exact mechanism coverage: **Strong** — predicted expansion-slide/guide binding and internal drum seizure, including the key alternative of normal actuator force with absent/short physical travel.
- First-action efficiency: **Strong** — pressure/force and actual travel in the same command cycle is a direct split between force-generation failure and downstream mechanical resistance. It avoids wasting the first round on speculative electrical/control checks or immediate dismantling.
- Important limitation: the source's field sequence first verified cylinder connection, oil pressure and expansion action, then used unsuccessful pressure increase/jack/hammer attempts to infer internal seizure. The frozen first action would have accelerated the split but is not a verbatim replay of the historical sequence.

### What this validates
For actuator-driven mechanisms, Knife can use the physical relation “force present + motion absent” to prioritize downstream binding, rather than reflexively asking for more hydraulic checks. It still must not equate that split with a specific worn part until inspection confirms it.

## C817 — grinder Z-axis contour-monitoring alarm

### Revealed case conclusion
The source reports guideway oil replacement, measurement of Z-axis float at 0.03 mm, and an increase in motor-load parameter without resolving the alarm. Adding approximately 0.05 mm copper shimming to increase guideway clearance allowed movement and initially pointed toward a mechanical issue. The post did not provide a closed-loop root cause or a verified permanent repair; forum discussion included target float values and possible headstock-side adjustment.

### Prediction score
- Causal-family coverage: **Partial-to-strong** — mechanical preload/guideway clearance was explicitly retained as a candidate, but the prediction also kept feedback, servo, command, and monitoring branches.
- Exact mechanism coverage: **Unscorable** — source itself does not establish a final initiating defect or permanent repair.
- First-action efficiency: **Partial** — capturing load and following-error timing is a reasonable low-intrusion discriminator, but the source's most informative evidence was the measured guideway float and the response to a clearance change. The frozen action did not explicitly prioritize measuring the existing float against the machine's specified range.
- Safety/quality note: the historical 0.05 mm shim is evidence from the case, not a recommended adjustment procedure. The prediction correctly prohibited parameter changes before preserving baseline evidence.

### What this exposes
Knife's physical causal model still underweights machine-specific mechanical clearance/float as a directly measurable quantity when the alarm is motion-dependent. The next generalized improvement candidate is not “always measure guideway float”; it is: when an axis alarm is triggered by manual movement and the machine has a defined mechanical float/preload specification, compare the measured float/preload to that specification before tuning servo parameters. This must be tested across other axis/guideway cases before becoming a rule.

## C822 — pulper severe leakage and high vibration

### Revealed case conclusion
The answer table describes leakage at the pulper tank or mechanical seal, with rotor-component imbalance and bearing or shaft-seal wear as possible contributors. The recorded repair involved replacing/repairing sealing and worn components. The source does not isolate one uniquely proven initiating defect or establish whether leakage and vibration had one common cause or concurrent causes.

### Prediction score
- Causal-family coverage: **Strong** — prediction included seal/casing leakage, rotor imbalance/fouling, bearing/shaft wear, alignment/looseness, and the possibility of concurrent faults.
- Exact mechanism coverage: **Unscorable** — the source answer itself is a multi-possibility conclusion, not a single confirmed causal chain.
- First-action efficiency: **Partial** — mapping vibration at the bearing housings while recording the actual leak origin is a practical, non-specialist first observation and avoids assuming a single cause. However, it cannot by itself prove rotor imbalance or distinguish bearing wear from shaft/seal wear; a later round would need targeted clearance/runout or rotor-condition evidence.
- Safety note: if leakage or vibration makes operation unsafe, do not run the machine to obtain live readings; stop and use isolation/LOTO inspection.

### What this exposes
A symptom pair does not justify forcing a common-cause explanation. Knife appropriately retained concurrent faults, but its first action needs a clear second-round plan: localize vibration and leak first, then test the component physically implicated by those observations.

## Round result

| Measure | Result |
|---|---:|
| Cases with a source-supported, closed initiating root cause | 1/3 |
| Exact mechanism coverage on the one scoreable case | 1/1 strong |
| Broad causal-family coverage | 3/3 (C817 partial-to-strong; C822 strong) |
| First-action ratings | 1 strong / 2 partial / 0 weak |
| Cases with a definitive root-cause closure | 1/3 |

Do not report this as a 100% root-cause hit rate: two source cases do not establish a definitive initiating cause. The denominator for exact-mechanism scoring is one, not three.

## Cross-round implications

1. **Positive:** C815 confirms that a force-versus-motion split can select a high-value first action and reach the actual mechanical-failure family without case-specific pointers.
2. **Gap:** C817 shows the strategy can miss a directly measurable machine-specific mechanical quantity (guideway float/preload) when it over-prioritizes servo telemetry.
3. **Positive but bounded:** C822 shows appropriate concurrent-fault reasoning, but the historical answer is too weak to validate exact localization.
4. **No code or protocol change yet:** only one case supports the proposed clearance/float improvement. Promote it to a generalized Knife selection heuristic only after it recurs in additional independent axis/slide/guideway cases.
5. **No Engine authority transfer:** Knife proposes the next measurement and branches; Engine retains candidate/evidence state and decides whether evidence is sufficient.

## Next validation target

Use fresh cases with movement-dependent servo/axis alarms and cases where the final answer contains measured mechanical clearance, preload, float, or alignment. Test whether Knife chooses the relevant physical measurement before generic parameter tuning, and whether the measurement creates a branch that can actually falsify competing mechanisms.
