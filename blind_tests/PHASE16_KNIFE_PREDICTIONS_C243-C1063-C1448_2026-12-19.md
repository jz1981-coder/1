# Phase 16 Knife Blind Predictions — C243 / C1063 / C1448
Date: 2026-12-19
Branch: redesign/knife-diagnostic-strategy-v2
Parent: 724e09225dfd6d5683e4da495dc983dd39937397

## Freeze declaration
Predictions are frozen before reading answer-table rows for C243, C1063 and C1448. Only symptom-table entries were consulted. This round tests dynamic pressure collapse under load, load-dependent structural / guide motion, and axis creep without alarms. No answer rows or source pages were consulted.

## C243 — CY-1 diesel scraper, PV22 pump and MV23 variable-displacement piston motor: weak loading and intermittent travel-pressure collapse
### Available facts
- Travel pressure is normal while the scraper is unloaded.
- During loading / digging, the machine lacks power.
- Travel pressure intermittently falls to approximately 2–3 MPa, remains low for a period, then recovers.
- The event is load-dependent and intermittent.

### Frozen diagnosis
**Top causal family:** hydraulic drive cannot sustain pressure / torque under increased load; this is not a constant low-pressure fault.

**Top physical-interface hypothesis (low confidence):** variable-displacement pump or motor control / pressure-compensation interface intermittently shifts or fails to maintain displacement under load, causing the travel circuit pressure to collapse and later recover.

**Alternatives:**
1. pressure relief / unloading valve intermittently opens or sticks;
2. suction-side restriction or air ingress becomes limiting at high flow;
3. pump drive coupling / engine speed droops under load;
4. internal leakage in pump or motor rises with pressure / temperature;
5. load-induced fault in a shared hydraulic supply branch.

### First diagnostic cut
Correlate pressure with the actual loading event and compare engine speed, pump command / displacement response (if available), and pressure before and after the relevant control / relief boundary using existing approved test points. First determine whether pressure collapses at the pump outlet or only downstream. Avoid assuming a specialized logger; a qualified technician can use safe, rated gauges at approved points. Do not adjust relief settings as an exploratory first move.

**Prediction boundary:** intermittent recovery makes a sticking control / relief interface plausible but does not identify the pump, motor, valve or suction path exactly.

---

## C1063 — Stacker crane: lift axis vibrates severely during a 65 mm lowering move only after the fork has extended
### Available facts
- With the fork retracted, the lift axis can perform absolute positioning without obvious vibration.
- After the fork extends fully, lowering the lift axis by 65 mm produces severe vibration.
- The fault is conditional on fork extension and the subsequent lift-axis motion.

### Frozen diagnosis
**Top causal family:** extension changes the load moment / structural compliance of the mast-carriage-fork assembly; the lift axis then encounters load-dependent mechanical deflection, guide friction, looseness or drive instability.

**Top physical-interface hypothesis (low confidence):** fork-extension carriage / telescopic guide and its support interface develops excessive clearance or deflection under cantilever load, shifting the load path and exciting lift-axis vibration during descent.

**Alternatives:**
1. lift mast guide rollers / rails or carriage bearings have clearance or binding that becomes significant under extended load;
2. lift drive brake, gearbox or coupling has backlash / torque ripple under the increased moment;
3. payload eccentricity or fork deflection changes the center of gravity;
4. motion profile / servo gain is unstable only at the altered inertia and load condition.

### First diagnostic cut
Do not repeat high-speed movements with a severe vibration. Under a safe, controlled low-speed test and approved load conditions, compare vibration / position behavior with fork retracted versus extended, keeping payload and travel distance controlled. Inspect fork carriage, telescopic guides, mast rollers and retention points for witness marks, deflection and abnormal clearance under lockout. The first discriminator is whether the vibration follows the extended cantilever load even at low speed, or appears only at a particular servo motion profile.

**Prediction boundary:** the symptom identifies a load-configuration dependency but not whether the initiating defect is fork carriage, mast guide, drive train or servo tuning.

---

## C1448 — Machining center Y-axis exhibits obvious mechanical crawling / stick-slip during travel, with no system alarm
### Available facts
- During Y-axis displacement, the table shows noticeable mechanical crawling / stick-slip.
- The CNC reports no alarm.
- No speed range, direction dependence, warm/cold behavior, lubrication state or geometry measurement is supplied.

### Frozen diagnosis
**Top causal family:** axis feed mechanical friction / lost-motion chain, rather than a simple servo alarm or electronic trip.

**Top physical-interface hypothesis (low confidence):** guideway / sliding interface has uneven friction from lubrication failure, contamination, wear or local damage, producing stick-slip under low-speed motion.

**Alternatives:**
1. ball-screw / nut preload or bearing support friction / backlash;
2. coupling misalignment or drive transmission damage;
3. servo loop friction compensation / gain mismatch, particularly at low speed;
4. way-cover contamination or chip ingress causing localized drag.

### First diagnostic cut
At a safe low feed rate, compare the crawl's dependence on direction, speed and table position. Under lockout, inspect and verify the actual lubrication delivery to the Y-axis guideways and screw, then check for localized contamination, scoring and abnormal resistance. If lubrication and guide condition are normal, separate motor/coupling/screw mechanical resistance from servo following behavior using the machine's ordinary diagnostic indications; do not begin by changing servo parameters.

**Prediction boundary:** “mechanical crawling” strongly favors stick-slip but does not prove guideway lubrication as the exact cause; screw, bearings and servo compensation remain live.

---

## Round-level test
This round covers:
- pressure collapse under dynamic load in a hydrostatic travel drive (C243);
- load-moment / guide / servo interaction in a stacker crane (C1063);
- low-speed stick-slip without alarm in a machining axis (C1448).

Scoring will separate exact initiating root, causal-family coverage, first-action quality and source completeness. No single-case pointer will be added.
