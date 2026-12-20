# C804–C806 post-reveal scoring

Prediction freeze: `tests/knife_holdouts/C804-C805-C806_predictions_frozen.md` (commit `66a2ff3955d3f14fa079c99bd53659c2dd78025b`).

## Case-by-case

### C804 — F6 AGC cannot reach zero after work-roll replacement
**Revealed case mechanism:** New work roll diameter was too small; required roll gap exceeded the AGC hydraulic cylinder's effective stroke, leaving the cylinder at its upper travel limit.

- Engine candidate coverage: **partial**. The prediction included mechanical roll replacement geometry and hydraulic positioning-chain limitation, but did not explicitly instantiate the decisive relation: work-roll diameter + pad/stack geometry → required gap → available cylinder stroke.
- Knife first action: **partial**. Comparing actual gap with reported AGC position could distinguish physical non-closure from feedback offset, but the sharper first check was to compare the cylinder's actual stroke/end position against the required roll-gap geometry at the failure point. The plan's generic physical-gap comparison did not explicitly ask whether the cylinder had reached its upper limit.
- Lesson: in a post-roll-change zeroing failure, the key boundary is not merely “physical gap vs displayed position”; it is required roll-gap travel vs available hydraulic-cylinder travel, with the installed roll diameter and pad stack included.

### C805 — straightener motor current fluctuates above limit
**Revealed case mechanism:** Abnormality in the straightener reducer high-speed shaft caused increased operating current.

- Engine candidate coverage: **partial**. Mechanical transmission resistance was present, but the high-speed shaft/reducer was not explicitly localized.
- Knife first action: **partial**. Existing current-trend correlation is low-risk and may show periodic mechanical loading, but it is not as direct as checking the reducer high-speed shaft's condition when current is known to be high. The source summary says the team initially investigated and localized the reducer shaft, but does not provide the intermediate measurements needed to judge the exact best first check.
- Evidence limit: the symptom-only input lacks current waveform, load timing, shaft speed, reducer history and inspection access. A single symptom cannot justify naming the high-speed shaft before evidence.

### C806 — lower-roll transmission shaft wobble, vibration and noise
**Revealed case mechanism:** Multiple concurrent defects: loose transmission-shaft connection, excessive bearing clearance, coaxiality deviation and loose fastening bolts.

- Engine candidate coverage: **strong at mechanism-family level**, not exact single-defect level. The prediction explicitly included coupling/fit looseness, bearing/support defect and shaft/drive misalignment. It did not list loose fastening bolts as a separate item.
- Knife first action: **partial**. Inspecting coupling and bearing-support interfaces is on the correct mechanical boundary, but the case was multi-factor. A more complete high-yield first inspection should preserve the observed wobble/noise and check the shaft's connection/retention, bearing clearance and alignment as one defined transmission assembly inspection, recording each independently rather than stopping after finding one loose interface.
- Important: do not collapse the four concurrent defects into one cause or assume the first found defect explains all vibration.

## Batch score
- Exact complete causal-chain coverage: **0/3**.
- Broad causal-family coverage: **3/3** (C804 partial coverage of roll geometry/stroke chain; C805 mechanical transmission; C806 shaft/bearing/alignment assembly).
- First-action quality: **0 strong / 3 partial / 0 weak**.
- Root-cause convergence: not tested; no actual follow-up measurements were supplied. This is one-step action planning against historical cases, not a multi-round field execution.
- No case-specific code pointer or generalized protocol amendment was added. C804 is a useful candidate for a future cross-case check: whether post-maintenance setup changes are evaluated against actuator travel limits, not just sensor zero and alarm state.
- Same-context reasoning and structured case-library evaluation; not independent blind replication, target WorkBuddy runtime, paired baseline or field verification.
