# C809 / C812 / C813 post-reveal scoring

Prediction freeze: `tests/knife_holdouts/C809-C812-C813_predictions_frozen.md` (commit `9dd979672789e1db7f023be447c3e22e8b9a9758`).

## C809 — converter primary dedusting draft fluctuates; smoke escapes
**Revealed mechanism:** A hole in the fan guide-channel wall caused suction/draft fluctuation and smoke escape.

- Engine candidate coverage: **partial**. Fan/flow-path instability and gas-path leakage/bypass were both present at a broad level, but the prediction did not explicitly consider an internal fan guide-channel wall defect or internal recirculation/bypass.
- Knife first action: **partial**. Correlating draft with fan speed/current was a reasonable low-risk discriminator, but the revealed case shows the decisive defect was an internal structural defect in the fan. The planned branch “draft collapses with steady fan → downstream leakage/bypass” was too narrow and could send inspection to the wrong section. A better follow-on after steady fan with unstable draft is to include fan internal flow-path integrity, not only downstream duct leakage.
- Historical diagnostic path: many prior adjustments/cleaning/replacements had temporary or no effect; final disassembly found the small hole. This warns against endless parameter adjustment when the draft fluctuation persists.

## C812 — sudden shear-line failure; upper blade fractured and liner damaged
**Revealed record:** The case confirms upper shear blade fracture and liner damage, then describes an emergency overhaul and successful restart. It does **not** establish the initiating failure mechanism (e.g. overload, clearance, fatigue, retention or timing).

- Engine candidate coverage: **not scoreable for root cause** because the source case itself does not provide a proven initiating cause. The prediction's mechanism candidates remain unconfirmed.
- Knife first action: **partial**. Preserving fracture surfaces and checking contact/clearance/retention is a sensible safe forensic step, but this case record contains no evidence to determine whether it was the highest-yield discriminator.
- Root-cause hit: **not scored**, not counted as miss or hit.

## C813 — strip steering deviation at 1250 mm width in pickling section
**Revealed mechanism:** Wringer-roll installation angle and parallelism deviated, reducing steering correction capability for the maximum-width strip.

- Engine candidate coverage: **strong at causal-family level**. Roll geometry/non-parallelism was explicitly listed.
- Knife first action: **partial-to-strong**. Comparing strip position across the relevant roll group against actual centerline was a sound localizing discriminator. However, the prediction did not explicitly prioritize measuring wringer-roll installation angle and parallelism, which was the exact causal variable. The case's actual improvement required an adjustable frame and alignment correction.
- Exact mechanism: **covered at family level**, but not fully operationalized into the precise first measurement.

## Batch score
- Causal-family coverage among scoreable cases: **2/2** (C809 partial; C813 strong). C812 is unscorable because its source does not establish the initiating cause.
- Exact causal detail: **1/2** (C813; C809 missed fan guide-channel wall defect).
- First-action quality: **0 strong / 3 partial / 0 weak**. C812's action is sensible but not validated by the source's causal evidence.
- Root-cause convergence: not tested; no live measurements or follow-up branches were supplied.
- No protocol amendment: one case is insufficient to generalize. C809 does suggest a candidate future check for internal fan flow-path defects when fan command/speed is stable but draft fluctuates; this must recur across cases before becoming a rule.
- Same-context exploratory evaluation only; not independent replication, target runtime or field validation.
