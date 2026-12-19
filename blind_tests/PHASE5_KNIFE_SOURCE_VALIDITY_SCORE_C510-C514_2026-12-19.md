# Phase 5 Knife source-validity regression — answer review C510–C514
Date: 2026-12-19
Prediction artifact: `blind_tests/PHASE5_KNIFE_SOURCE_VALIDITY_PREDICTIONS_C510-C514_2026-12-19.md`
Prediction commit: `0b75d9efbee3fa4352b26d7b11eb1b278633df95`
Predictions were committed before answer lookup.

## Case-by-case source classification

### C510 — Oil/water contamination from compressed air
**Answer:** Generic article describes inadequate removal of oil/water from compressed air and the air-treatment chain (compressor, tank, filters, dryer, oil removal). No single machine/event, measured condition, intervention and validated outcome are provided.
- Case type: **generic_troubleshooting**.
- Prediction: **correct abstention**.
- Root-cause score: **unscorable**.

### C511 — Cutting-head display reports capacitance smaller/larger/zero
**Answer:** The source links abnormal capacitance to a damaged ceramic body/ring, potentially cracked by collision or excessive laser heating. The repair replaces the ceramic ring, observes positioning/seating requirements, recalibrates, and reports restored operation.
- Case type: **incident_partial**, not generic. Although the source title is an explanatory article, the row contains a specific display symptom, a component-level failure mechanism, an intervention and a restored result. The initiating cause of ceramic damage remains unresolved (collision vs heat/power), so it is not a fully confirmed initiating root cause.
- Prediction: **over-abstained and missed the mechanism family**. It treated the source title as generic and did not retain the ceramic capacitive sensor/ring as a candidate. This is a miss on mechanism coverage, even though exact initiating cause remains unscorable.
- Root-cause score: **partial/unresolved**; repair outcome supports the ceramic ring as the failed component but does not uniquely prove why it cracked.

### C512 — Cutting failure such as failed piercing
**Answer:** Explicitly “same as C511”; ceramic ring/nozzle/sensor circuit affects height detection/following. Replacing the ceramic ring and recalibrating restores piercing/cutting.
- Case type: **same linked incident as C511**, not an independent case.
- Prediction: **over-abstained and missed the mechanism family**.
- Root-cause score: **same as C511**; exclude as an independent sample.

### C513 — Focus lens lower surface (B side) contaminated
**Answer:** Generic maintenance article lists possible causes: damaged/misinstalled seal, poor gas cleanliness, or unstable following signal, with possible cleaning/replacement and maintenance actions. No one machine/event or unique validated repair outcome is established.
- Case type: **generic_troubleshooting / maintenance guidance**.
- Prediction: **correctly withheld unique root-cause diagnosis**.
- Root-cause score: **unscorable**.

### C514 — Focus lens upper surface and collimating lens lower surface (A side) contaminated
**Answer:** Generic maintenance guidance attributes possible contamination to cavity contamination or insufficient cleaning, with controlled cleanroom inspection and source remediation. No unique incident or confirmed intervention outcome is provided.
- Case type: **generic_troubleshooting / maintenance guidance**.
- Prediction: **correctly withheld unique root-cause diagnosis**.
- Root-cause score: **unscorable**.

## Summary
| Measure | Result |
|---|---:|
| Entries reviewed | 5 |
| Unique incident cases | 1 (C511/C512 are linked) |
| Generic guidance entries | 3 (C510, C513, C514) |
| Correct generic abstentions | 3/3 |
| Incident mechanism missed through over-abstention | 1 linked case (C511/C512) |
| Exact initiating root cause established | 0 |

The source-validity gate caught generic maintenance content but was too coarse: it over-weighted the article title and failed to detect a case-specific symptom + repair intervention + restored outcome embedded inside an explanatory article. Source type and case type must be classified separately. C511/C512 also demonstrate that linked duplicate rows must not inflate the sample count.

## Required correction
1. Separate `source_genre` (article, case report, list, explanation) from `case_type` (confirmed incident, partial incident, generic guidance, explanatory statement).
2. An explanatory article can contain a specific repair incident. If the row/source supplies a case-specific symptom, intervention and outcome, classify it as incident_partial/confirmed according to evidence—not generic merely because of the title.
3. If a failed component and repair outcome are supported but the initiating cause remains a list of alternatives, score mechanism coverage separately and mark initiating root cause unresolved.
4. Detect explicit links such as “same as C511”; merge them into one incident cluster for independent-case statistics.
5. Generic maintenance guidance without a specific event/intervention/outcome remains unscorable for exact root cause.

No claim of stable Knife capability is made.
