# Phase 12 Knife Blind Predictions — C645 / C648 / C650
Date: 2026-12-19
Branch: redesign/knife-diagnostic-strategy-v2
Parent: 846a9a7d45c394ea136c86b28859069adfc4ccc1

## Freeze declaration
These predictions are frozen before reading the answer-table rows for C645, C648, and C650. The only case material used is the symptom-table text. No source pages, answer rows, or later repair findings were consulted. The three cases are treated as separate source clusters pending source deduplication.

Scoring will separate:
1. exact initiating physical defect / interface;
2. causal-family coverage;
3. first-action quality and feasibility;
4. whether abstention was warranted by source completeness.

No claim of runtime Knife execution is made; this is a model-side blind reasoning round.

---

## C645 — SKF UC209 bearing repeatedly fails on a cardboard cutting machine suction-belt shaft
### Available facts
- The bearing on the suction-belt shaft fails repeatedly, reportedly every few days.
- Each replacement costs more than two hours.
- The site has not found the cause.
- No load, speed, temperature, lubrication, fit, alignment, contamination, or failure-surface details are supplied.

### Frozen diagnosis
**Top causal family:** a persistent installation / load-path condition is destroying the replacement bearing, rather than an isolated defective bearing.

**Top physical-interface hypothesis (low confidence):** shaft-to-bearing / bearing-to-housing fit or alignment is abnormal (loose/creeping seat, distorted housing, shaft runout or angular misalignment), producing repeated abnormal internal loading and early damage. This is a hypothesis, not a confirmed root cause.

**Alternatives that remain live:**
1. excessive belt tension or pulley overhung load;
2. contamination ingress or ineffective sealing;
3. lubrication starvation / wrong lubricant / relubrication failure;
4. bearing selection or operating-speed/load mismatch.

### First diagnostic cut
Do not replace another bearing first. On the next safe shutdown, preserve and inspect the failed bearing and its seat as one matched interface:
- record which race/rolling elements show the primary damage and its circumferential distribution;
- check shaft and housing seat condition for fretting/creep, looseness, scoring and distortion;
- check shaft runout/alignment and belt tension only if the first inspection does not already identify a decisive interface defect.

The first useful discriminator is **damage morphology plus seat condition**, not a generic “check lubrication” instruction. Do not infer a fit defect from recurrence alone.

### Prediction boundary
Exact root cause is not identifiable from the symptom line alone. If the source case does not contain a decisive finding, classify it unresolved rather than manufacture precision.

---

## C648 — Double-head precision saw with a faint intermittent clicking sound
### Available facts
- A double-head precision saw was running at an apparently steady pace.
- A faint, intermittent “click” was noticed against its normal operating sound.
- No location, motion phase, load dependence, speed dependence, or inspection result is supplied.

### Frozen diagnosis
**Top causal family:** a localized mechanical interface with intermittent relative movement or periodic contact, not a broad electrical/control fault.

**Top physical-interface hypothesis (low confidence):** looseness at a gearbox / transmission mounting or connection interface (fastener, locating surface, coupling or gear-side retention) causing a small impact under changing torque or vibration.

**Alternatives that remain live:**
1. gear tooth / bearing defect producing a rotation-synchronous click;
2. coupling key, hub or retaining element with intermittent clearance;
3. guard, cover, cable carrier or other adjacent component making periodic contact;
4. workpiece clamp / feed mechanism clearance.

### First diagnostic cut
Localize the click without reaching into moving equipment:
- compare whether click cadence tracks shaft rotation, feed motion, or a once-per-cycle event;
- use safe external listening/localization from guarded positions;
- at a proper lockout, inspect the nearest transmission/mounting interfaces for witness marks, loosened fasteners, fretting and abnormal clearance.

The discriminating question is **which motion cycle the click is phase-locked to**. Do not tighten every fastener or open the gearbox as the first action.

### Prediction boundary
The symptom alone cannot identify a particular bolt, bearing, gear or coupling. If the source lacks a later localization/repair finding, score as unresolved.

---

## C650 — MAG machining center U-axis broken-tool detection system frequently malfunctions
### Available facts
- The broken-tool detection system on the U-axis has been malfunctioning frequently.
- The fault affects production.
- No false-positive / false-negative distinction, alarm, sensor type, motion phase, or inspection result is supplied.

### Frozen diagnosis
**Top causal family:** loss of repeatability at the tool-detection sensing interface during U-axis motion, rather than assuming the tool itself is repeatedly broken.

**Top physical-interface hypothesis (low confidence):** relative position / gap instability between the detector and its target, potentially from a loose or worn mounting / slide interface, causing the sensor's detection window to shift.

**Alternatives that remain live:**
1. detector contamination or chip/coolant obstruction;
2. sensor cable / connector intermittency under axis movement;
3. detector threshold, teach value or PLC timing / interlock logic;
4. actual tool breakage or tool geometry variation, if the failures are confirmed positives.

### First diagnostic cut
First classify the failure as false-positive, false-negative, or intermittent no-signal using the existing machine indication and a known-good tool under the approved diagnostic procedure. Then observe whether the detector state changes with U-axis position while stationary and during a safe commanded cycle. Inspect the detector-to-target gap and mounting witness marks before changing thresholds or replacing the sensor.

The key discriminator is **whether the signal failure follows physical position/movement or remains fixed independent of movement**. Do not bypass the tool-break interlock.

### Prediction boundary
Without the error polarity and sensor architecture, no exact component can be named responsibly. If the answer table supplies a specific physical cause, score the frozen hypothesis against it strictly.

---

## Round-level test
This round deliberately spans three mechanical interfaces:
- repeated rolling-bearing damage and fit/load path (C645);
- intermittent transmission click and phase localization (C648);
- moving-axis detection and sensor-target geometry (C650).

The test is whether Knife descends from a broad causal family to a discriminating physical interface without inventing unavailable evidence or unsafe actions.
