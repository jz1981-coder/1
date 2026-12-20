# C754/C755/C758 post-reveal scoring
Prediction artifact: `tests/knife_holdouts/C754-C755-C758_predictions_frozen.md` (commit 0711046fe186f610ff3082f1b88a14296d394cdd).
Answer source: case-library answer table lines 2102 and 2106. C756 excluded as generic/unresolved; C757 not predicted.
Same-context exploratory scoring; not independent blind replication or target runtime.

| Case | Revealed root cause | Candidate coverage | First action |
|---|---|---|---|
| C754 | Guideway pressure plate scoring and insert/gib clearance misadjustment caused excessive slide friction | M1 guideway/gib binding family covered; exact pressure-plate scoring/clearance missed | Weak: chose wiper/cover obstruction, not the directly implicated guideway contact/adjustment interface |
| C755 | Toolholder drawbar tension screw loosened/backed out about one thread pitch; disc springs were still sound | Broad drawbar/retention family only partial; the adjustment/locking thread mechanism was absent | Weak: chose a special clamp-force gauge before inspecting the accessible drawbar tension screw and its locking condition |
| C758 | Key bearing-seat bolts' torque marks shifted; preload changed and local looseness caused vibration | M3 mounting/base looseness family covered broadly; exact bearing-seat fastener/preload interface missed | Partial-to-weak: independent vibration check could validate the signal but would not localize the loose bearing-seat joint; existing trend plus fastener witness-mark/seat inspection was a lower-burden first action |

## Findings
1. The candidate families often contain the right broad physical area, but the action fails to descend to the actual adjustment, contact, retention or fastening interface.
2. Knife over-selected a generic obstruction check (C754), a special force test (C755), and an independent measurement (C758), while missing direct, ordinary physical evidence at the implicated interface.
3. The common transferable strategy is not “always inspect bolts” or a case-specific rule. It is: when the symptom itself names a mechanical interface or its function (slide binding, tool retention looseness, bearing vibration), first identify the exact load-bearing/contact/adjustment/retention joint and compare its as-found geometry, clearance, preload, contact, lubrication or witness marks—only the subset supported by that machine and symptom. Use instruments only when the direct inspection cannot separate the competing mechanisms.
4. C758 is a useful reminder that sensor validation is a candidate, not an automatic first action. Existing trend, event timing, sensor mounting, and direct mechanical condition should be compared before adding another instrument.
5. The method must not assume the drawbar architecture, screw access, bearing-seat fastener torque, or gib specification. Use the machine's actual design and available evidence; do not invent torque or clearance values.

## Acceptance
- Exact root-cause hits: 0/3.
- Broad causal-family coverage: 3/3 at least partial (C754 guideway, C755 drawbar retention, C758 support/fastener looseness).
- First-action quality: 0 strong / 1 partial / 2 weak.
- No field execution, no independent session, no paired baseline, no production Engine snapshot or actual K/D/B/Q retrieval trace. Knife remains not accepted.
