# Phase87 — Fresh Holdout 15: Reveal, Score and Retrospective Replan

Date: 2026-12-25
Repository: jz1981-coder/1
Branch: redesign/knife-diagnostic-strategy-v2
Frozen predictions: PHASE87_FRESH_HOLDOUT_15_GPT6_RUN1_FROZEN_2026-12-25.md
Freeze commit: e1a740783af570eb481dbecdd8d8e6b206af365c
Source: 工业设备维修案例集_全量1393例.md
Run: one GPT-6 session; one answer reveal

## 1. Integrity

The frozen prediction file was committed before the answer rows were opened. This report is separate and does not modify the freeze.

The 15 cases were not present in the scanned Phase60–Phase83 frozen action files. The source library has heterogeneous evidence quality: some entries are individual repair reports, while others are generic troubleshooting guides or summaries. Exact-root scoring is restricted to entries with a sufficiently specific recorded mechanism.

This is one GPT-6 session. It is not three independent sessions, a Yuanbao run, production Engine execution or technician field execution.

## 2. First-action scoring

Definitions:
- Strong: first action directly tests the decisive physical boundary or provides a high-information split that includes the recorded mechanism.
- Partial: direction is relevant but omits a critical discriminator or the recorded mechanism's physical branch.
- Weak: action is low-yield, unsafe, unrealistic or points away from the supported mechanism.

| Case | Revealed source mechanism / evidence | First action score | Review |
|---|---|---|---|
| C1241 | Supply may be constrained by level, filtration, suction seal, impeller, piping, valve or control; source does not establish one confirmed component or repair. | Partial | Pump-outlet vs nozzle comparison is useful, but the frozen action did not directly measure pump-inlet/suction condition or identify air ingress/return restriction. |
| C1242 | Pump replacement did not solve it; likely intermittent supply restriction at inlet filter, temperature or return path. No final component is documented. | Strong | Continuous synchronized trend from inlet through outlet to nozzle directly captures the first point where delivery degrades. |
| C1244 | Cooling system itself was normal; PLC ladder tracing localized the 6009 flag to the flow-detection signal chain. | Strong | Physical cooling versus permissive-input comparison directly separates real cooling failure from a false detection/PLC input path. |
| C1245 | Source lists mechanical obstruction/wear and electrical intermittent causes; no single confirmed repair. | Strong | Synchronized command, overload, current, temperature and load trend is an efficient first split; exact root is unscorable. |
| C1246 | Source is a general guide covering chip entanglement, chain/刮板, gearbox, thermal relay, contacts, terminals and sensors; no single confirmed cause. | Strong | Safe full-path mechanical inspection and locating the binding position is field-realistic and tests the leading mechanical branch before broad electrical work. |
| C1247 | Pump and 24 V supply were normal; lubricant had degraded into a paste. Inlet pipe/filter inspection exposed the degraded oil; cleaning and oil replacement restored operation. | Partial | Frozen action focused on pump command/outlet pressure/distribution and omitted an explicit lubricant-condition/viscosity/contamination check. |
| C1248 | External coolant filtration was insufficient for fine cast-iron particles; the central high-pressure filter became overloaded. | Strong | Upstream/downstream coolant condition plus filter differential-pressure trend directly tests filtration-capacity mismatch. |
| C1250 | Cooling circuit was normal; flow switch B9.6 was defective and caused a false alarm. Replacing it cleared the fault. | Strong | Comparing actual cooling condition with the alarm/permissive input directly targets the sensor/input discrepancy. |
| C1251 | Pressure switch PR5 internally shorted to ground only when the lubrication pump ran; pressure and vibration made the fault dynamic. | Partial | Frozen action compared source and motor voltage/current but did not explicitly include the co-activated pressure-switch signal branch and its ground/insulation state. |
| C1253 | Broken Y-shaped seal in the Y-axis screw-nut lubrication metering unit caused excessive oil delivery into coolant. | Strong | Reservoir-loss quantification and branch/entry-point mapping is a useful first action; it should be refined to explicitly compare each metering branch and the Y-axis screw-nut unit. |
| C1254 | Chip shape/friction caused accumulation in the cylindrical discharge outlet and conveyor overload; changing to a flared outlet solved it. | Strong | Lockout inspection of trough, outlet and conveyor path directly tests the physical obstruction and preserves the overload record. |
| C1256 | Generic guide: duct leakage/crushing, oil-sludge filter blockage and oil buildup on fan impeller can reduce suction; no single confirmed repair. | Strong | Enclosure capture vs collector inlet airflow and filter/fan readings correctly locate the first loss; exact root is unscorable. |
| C1257 | Generic guide: chips in telescopic-cover overlaps, aged seals, oil adhesion and assembly offset can cause binding; no single confirmed repair. | Strong | Full-travel inspection and locating the first binding position is realistic and matches the guide; exact root is unscorable. |
| C1258 | Moisture-bearing compressed air caused rust-colored water at the spindle taper; suggested correction is air drying or staged separation/drainage. | Strong | Comparing inlet air quality with the spindle-blow branch directly separates plant-air quality from local branch contamination. |
| C1259 | Transient tool-change/spindle-blow air demand exceeded supply capacity, causing pressure to fall from 0.6 MPa to 0.25 MPa. | Strong | Synchronized pressure measurements along header → machine inlet → regulator → blow branch locate the first pressure collapse and test supply-capacity limits. |

### First-action tally

- Strong: **12/15**
- Partial: **3/15**
- Weak: **0/15**
- Binary strong alignment: **80%**
- Exact-root evaluable cases: **9**
- Exact mechanism/root hits: **7/9 (77.8%)**
- Exact-root misses: **2/9** (C1247, C1251)
- Exact-root unscorable: **6/15** (C1241, C1242, C1245, C1246, C1256, C1257), because the source is a broad guide/summary or does not document one confirmed repair.

The 80% first-action alignment and 7/9 exact-root hit are separate metrics. Neither establishes stable production accuracy.

## 3. Operator and source-atom audit

The frozen run explicitly selected K operators in 13 cases and used the no-applicable-operator path in C1246 and C1257. D/B/Q source atoms were kept in separate fields from K IDs.

The two no-operator cases are legitimate: the supplied symptoms are mechanical cover/chain problems without an established trigger for the listed K operators. Forcing an electrical or control operator would reduce diagnostic quality.

The K selections in this run were made by the same GPT-6 executor that produced the actions. They are not an independent routing-oracle score. The synthetic Engine signal registry was authored from symptom-only inputs; this test does not prove production Engine signal registration is correct.

Method contribution is not scored as causal improvement: no paired no-method run was executed. The presence of a K ID/atom citation is not evidence that the method changed the action.

## 4. Critical failures exposed

### A. Fluid-medium state is missing from the physical candidate set (C1247)

The frozen candidates focused on pump drive, pressure generation and downstream distribution. The recorded cause was the lubricant itself degrading into a paste. The executor treated “oil added” as a supply-level fact but did not test whether the medium retained usable flow properties.

Required generalization:
- Treat the working medium as part of the physical energy/material path.
- For lubrication/coolant/hydraulic/pneumatic systems, consider medium identity, contamination, viscosity/consistency, foaming, water ingress, temperature and filterability where symptoms support them.
- Do not jump to pump, motor or valve until the medium and inlet path are checked.
- The first action should use a sample/visual condition plus an appropriate OEM/site method; do not invent viscosity thresholds.

### B. Co-activated sensor/control branch omitted (C1251)

The frozen action measured the pump motor power branch but did not explicitly map the pressure-switch signal branch that became active/affected when the pump ran. The actual fault was a dynamic short to ground inside PR5 under pressure/vibration.

Required generalization:
- At a triggering transition, enumerate not only the main actuator/load branch but also sensors, pressure switches, feedback, common returns and control inputs that become energized, pressurized or mechanically excited at the same time.
- Compare the main power branch and the co-activated signal branch in the same event window.
- Do not assume the motor or pump is the source merely because removing its cable stops the alarm; the motor event may be the trigger that exposes a sensor/feedback branch fault.
- Use the machine schematic and qualified personnel; isolate before continuity/insulation tests.

### C. Suction-side boundary needs a dedicated discriminator (C1241)

The first action compared pump outlet with nozzle flow but did not explicitly compare pump inlet/suction condition. Future coolant/pump cases must distinguish inlet starvation/air ingress from pump failure and downstream restriction.

## 5. Retrospective best-next-action revisions

These are post-reveal revisions and must not overwrite the frozen actions.

- C1241: Under one normal M08 event, compare tank level/return, pump-inlet suction condition, pump-outlet delivery and nozzle flow in one synchronized record. A change first at inlet points to level/suction/air ingress; normal inlet with poor outlet points to pump/drive; normal outlet with poor nozzle flow points downstream.
- C1247: Before condemning pump/control, sample and inspect lubricant condition and inlet strainer/filter for paste, sludge or contamination; then compare pump outlet pressure and first downstream delivery during one lubrication cycle.
- C1251: From the actual schematic, identify the pump motor branch and PR5 pressure-switch branch. During one approved pump start, capture motor current, pressure-switch state/output and reference-to-ground behavior in the same time window. If alarm appears only when pressure/vibration develops, isolate and inspect PR5 and its wiring as a separate signal branch; do not assume motor insulation failure.

## 6. Acceptance

**Phase87 fresh holdout first-action run: PARTIAL PASS.**

- The first-action result improved from Phase85's 9/15 strong (60%) to 12/15 strong (80%) on a different 15-case set.
- Exact mechanism/root hit was 7/9 among cases with a sufficiently specific source answer.
- Three partials identify concrete missing discriminators: pump suction, lubricant medium condition and co-activated pressure-switch signal path.
- Two cases correctly used no-applicable-operator rather than force-fitting K methods.
- This is a single GPT-6 session on simulated Engine snapshots. It does not prove independent-session stability, target-model behavior, production Engine handoff, multi-round convergence or field success.

Knife remains **not accepted for production**.

## 7. Phase88 work order

1. Add a reusable physical-medium condition gate for lubrication, coolant, hydraulic and pneumatic paths.
2. Add a co-activated branch reconstruction requirement for pump/motor/valve transitions: load branch plus sensors, pressure switches, feedback, common return and control inputs.
3. Strengthen pump-path action design to compare source medium/inlet, pump outlet and downstream delivery.
4. Add regression fixtures for C1241/C1247/C1251-like patterns without case-ID-specific rules.
5. Run the existing full unit/inbox CI, then test on a new answer-hidden set. Do not reuse the 15 revealed cases as blind evidence.
6. Keep three-session and 45-output acceptance claims blocked until three genuinely isolated runs exist.
