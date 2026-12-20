# Phase 24 — post-reveal scoring: C1441 / C1442

Prediction freeze commit: `2685b31f72508c3a4a6b5c7e59cfb9cad5361427`. Answers were opened only after that commit.

| Case | Exact initiating mechanism | Causal family / physical boundary | First action | Field realism / abstention | Total |
|---|---:|---:|---:|---:|---:|
| C1441 | 0/4 | 1.5/2 | 1.5/2 | 4/4 | 7/10 |
| C1442 | 1.5/4 | 2/2 | 1/2 | 3.5/4 | 8/10 |
| Mean | 0.75/4 | 1.75/2 | 1.25/2 | 3.75/4 | 7.5/10 |

These are two exploratory single-run reasoning audits, not a stable model-performance rate.

## C1441 — NCU displays “8” and cannot boot

**Frozen prediction:** internal NCU/boot failure, supply or power sequencing, firmware/memory, or attached module/bus. First action: preserve code and LED pattern, obtain revision-matched diagnostic meaning before changing hardware or clearing memory.

**Revealed answer:** a failed 470 μF / 16 V solid-state filter capacitor on the NCU board had ESR rise and capacity loss, causing excessive 3.3 V rail ripple, watchdog triggering and startup stopping at self-test code “8”.

**Scoring**
- Exact 0/4: no prediction of the failed filter capacitor, elevated ESR or 3.3 V ripple.
- Causal family 1.5/2: internal NCU power/boot integrity was among the candidates, but the prediction did not descend to the local power-conversion/filter boundary.
- First action 1.5/2: preserving the exact code and LED pattern was useful; the revealed case shows that the LED state is especially discriminating and should be captured as a first-class observation before generic diagnostic lookup.
- Field realism / abstention 4/4: no invented code meaning, board architecture, component value or unsafe live work.

**Generalizable lesson:** for a stable NCU boot code, the exact display alone is insufficient. Preserve the simultaneous LED pattern and startup state; then compare the actual internal supply rails and ripple only at approved qualified test points. Do not jump directly to firmware reload or mainboard replacement.

## C1442 — spindle noise and vibration above 8000 rpm

**Frozen prediction:** speed-dependent imbalance/runout, bearing/preload/contact defect, resonance, lubrication delivery/thermal issue, or process excitation. First action: controlled safe speed sweep with synchronized rpm, load, temperature and vibration trend; do not repeat grease replacement first.

**Revealed answer:** multiple contributors: spindle-front bearing rolling-element damage, aluminum chips obstructing the oil-air lubrication passage, and dynamic imbalance. The source first separated the spindle motor from the spindle unit, localized noise to the front bearing, checked temperature and hand rotation, then used vibration spectrum and inspected the oil-air passage.

**Scoring**
- Exact 1.5/4: bearing, lubrication-path and imbalance mechanisms were all present in the candidate set, but the initiating bearing rolling-element damage and the aluminum-chip blockage were not specifically identified.
- Causal family 2/2: the prediction covered all three major physical families.
- First action 1/2: speed-dependent trending was relevant, but the source's motor/spindle separation and direct localization to the front bearing were a more efficient first discriminator once the actual drive architecture and safe isolation method were verified.
- Field realism / abstention 3.5/4: the test was explicitly conditional on approved limits and instrument availability; however, it leaned on vibration measurement rather than first using existing mechanical separation/locating evidence where available.

**Generalizable lesson:** after repeated lubrication replacement fails, do not repeat the same intervention. Distinguish the drive motor from the driven spindle where the actual coupling architecture permits safe separation; localize the noise to a specific bearing/interface; then verify both bearing condition and lubricant delivery path. A speed threshold is a dynamic clue, not proof of resonance or imbalance alone.

## Phase 23 + 24 combined observation

Across four fresh symptom-only cases:
- Exact initiating mechanism: C1454 0, C1455 0, C1441 0, C1442 partial (1.5/4).
- Causal-family coverage: all four at least partial; C1442 strong.
- First action: only C1441 was close to strong; C1455 was weak-to-partial; C1454/C1442 partial.
- The new dynamic-dependency requirement improved the explicitness of state/speed reasoning, but does not by itself guarantee the best physical boundary is selected.

The next development target is therefore not another broad checklist. It is **first-boundary localization**: identify what changes at the trigger, separate source from load and drive from driven unit where verified, and select one direct measurement/observation at the first interface where the physical state can diverge. Continue to score against new unseen cases; do not use these four revealed cases as future holdouts.
