# C767/C768 post-reveal scoring
Prediction artifact: `tests/knife_holdouts/C767-C768_predictions_frozen.md` (commit d6e255d9ae47a1b1d951683556a3020ec6260e70).
Answer source: case-library answer table lines 2115–2116.
Same-context exploratory scoring.

| Case | Revealed cause | Candidate coverage | First action |
|---|---|---|---|
| C767 | #14 controller main-board crystal fault; redundant #34 controller suffered communication blockage, watchdog misjudged/restarted it, and restart could not resume from checkpoint; excitation regulation dropped out and loss-of-excitation protection acted | Controller hardware and communication families broadly present, but oscillator/clock, watchdog false restart and checkpoint recovery were not explicit | Partial: preserving protection SOE is useful, but the selected first boundary over-focused on generator protection rather than controller execution/communication chronology |
| C768 | Main-controller fault did not trigger automatic backup switchover due to redundancy synchronization issue; poor fan cooling materially increased controller failure risk | Hardware and redundancy/synchronization families present; thermal/fan cooling contributor absent | Partial: comparing A/B and I/O states was useful, but did not inspect fan operation/temperature and the mismatch between engineer-station status and missing DCS history |

## Results
- Exact root-cause hits: 0/2.
- Broad causal-family coverage: 2/2.
- First-action quality: 0 strong / 2 partial.
- The DCS/controller candidate model needs to preserve additional layers beyond generic CPU and network state: clock/oscillator integrity, watchdog behavior, restart/checkpoint recovery, redundancy synchronization, cooling/fan and controller temperature.
- A “normal” engineering-station display does not prove the redundant controller or history path is healthy; compare independent status, event history and physical controller condition.
- For high-consequence generation/control events, preserve the causal sequence from controller state → excitation/control output → protection action → breaker trip. The protection relay's final action may be downstream rather than the initiating fault.

## Limits
Two cases, same ChatGPT context, no independent replication, paired baseline, field execution, production Engine snapshot or actual method retrieval. No unit-test pass or Knife acceptance is implied.
