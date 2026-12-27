# Phase 15 Knife Blind Predictions — C249 / C250 / C260
Date: 2026-12-19
Branch: redesign/knife-diagnostic-strategy-v2
Parent: 6255cec0bb19765757b55bd0375e23afeeb26535

## Freeze declaration
Predictions are frozen before reading the answer-table rows for C249, C250, and C260. Only the symptom-table entries were consulted. This round tests hydraulic chamber isolation, multi-cylinder synchronization, and dynamic accumulator / pressure behavior. No source pages or answer rows were consulted.

## C249 — CB3463-1 programmable six-station turret semi-automatic lathe: turret feed speed cannot be adjusted; creep persists with cutoff valve closed
### Available facts
- Turret feed speed cannot be adjusted.
- Creep / forward run-on persists even after cutoff valve 2 is closed.
- Motion only stops when the cylinder reaches its end.
- Machine cannot operate normally.

### Frozen diagnosis
**Top causal family:** the hydraulic actuator is not being hydraulically isolated when the cutoff valve is commanded closed; this is more consistent with internal bypass / leakage across a sealing or valve boundary than with a simple speed-adjustment fault.

**Top physical-interface hypothesis (low-to-medium confidence):** internal leakage across the turret feed cylinder piston seal / sealing interface, allowing oil to pass between chambers and the cylinder to creep despite the external cutoff command.

**Alternatives:**
1. cutoff valve spool / seat does not seal internally;
2. parallel bypass path or check valve leakage;
3. mechanical load / gravity causes movement because the circuit lacks adequate load-holding architecture;
4. contamination prevents the valve from fully seating.

### First diagnostic cut
With the machine safely isolated and supported against unintended movement, distinguish external valve leakage from cylinder internal bypass using the approved hydraulic test procedure:
- establish whether the cutoff valve actually blocks flow at its downstream port;
- if the valve boundary holds but the cylinder still creeps, investigate piston-seal bypass / chamber-to-chamber leakage;
- record whether creep changes with load direction and temperature.
Never loosen a pressurized line or rely on a closed command as proof of zero stored energy.

**Prediction boundary:** symptom alone does not distinguish cylinder seal bypass from a valve seat/spool leak. The cylinder seal is the leading hypothesis, not a confirmed exact root.

---

## C250 — 100 t trimming hydraulic press: two main cylinders move at different speeds, crossbeam skews and sometimes jams; left cylinder cannot hold pressure and creeps
### Available facts
- Two cylinders drive a common moving crossbeam.
- Their strokes are unsynchronized: one is faster, one slower.
- The crossbeam skews and can jam.
- The left cylinder does not hold pressure and exhibits creeping / inching.

### Frozen diagnosis
**Top causal family:** asymmetric cylinder force / displacement caused by loss of hydraulic holding or delivery on the left branch, producing crossbeam skew; the shared beam then couples the two cylinders mechanically.

**Top physical-interface hypothesis (medium confidence):** internal leakage across the left cylinder piston seal or its load-holding valve boundary causes the left side to lose pressure / drift, while the right cylinder continues to move, creating differential stroke and beam skew.

**Alternatives:**
1. unequal branch flow caused by divider / synchronizing valve malfunction;
2. external leakage or a branch restriction on the left side;
3. mechanical guide / crossbeam binding creates unequal apparent speed and secondary pressure loss;
4. unequal cylinder friction, load or geometry.

### First diagnostic cut
Do not continue full-pressure cycling while the crossbeam is skewed. Under safe support and approved pressure-release procedure:
- compare left/right cylinder drift or pressure retention independently at their approved test boundaries;
- distinguish cylinder internal bypass from branch valve / flow-divider imbalance;
- inspect crossbeam guides and parallelism only after the hydraulic asymmetry is characterized.
The discriminating observation is whether the left cylinder loses pressure / creeps when isolated from the common synchronization circuit.

**Prediction boundary:** “left cylinder cannot hold pressure” strongly implicates its branch but does not by itself prove the piston seal rather than a load-holding valve or branch leakage.

---

## C260 — Steel mill cooling-bed stepping-beam hydraulic system: large pressure fluctuations during operation cause lifting-beam vibration and product surface damage
### Available facts
- The existing accumulator is not suitably matched to actual operating conditions.
- During stepping-beam operation, hydraulic system pressure fluctuates substantially.
- The active beam vibrates during lifting / lowering, risking surface damage to steel.
- No accumulator precharge, volume, pump flow, cycle timing or pressure trace is supplied.

### Frozen diagnosis
**Top causal family:** transient hydraulic energy-storage / flow-demand mismatch; the system cannot buffer the cyclic demand of the stepping-beam actuator group.

**Top physical-interface hypothesis (low-to-medium confidence):** accumulator capacity / precharge / connection interface is inadequate for the actual transient flow demand, causing pressure droop and rebound during beam motion.

**Alternatives:**
1. accumulator bladder / diaphragm failure or loss of precharge;
2. pump flow or relief-valve response inadequate under simultaneous actuator demand;
3. long / restrictive manifold or branch pressure loss;
4. unequal cylinder loading / synchronization creates pressure pulsation that is misattributed to the accumulator.

### First diagnostic cut
During a representative, safe operating cycle, compare supply pressure at the pump/manifold and at the actuator-group inlet using existing approved test points and appropriately rated instruments. Correlate the pressure fluctuation with the step/lift transition and concurrent actuator demand. If the transient is common at the source, evaluate pump/accumulator response; if it is local to the branch, inspect distribution restriction and load imbalance. Verify accumulator precharge only with the system depressurized and by qualified personnel.

**Prediction boundary:** the symptom text already says the accumulator is unsuitable, but it does not identify whether the exact defect is capacity, precharge, bladder condition, sizing, or system-level demand mismatch. Do not claim a specific failed bladder without evidence.

---

## Round-level test
This round tests:
- cylinder internal bypass versus valve isolation (C249);
- two-cylinder coupled displacement and hydraulic asymmetry (C250);
- accumulator dynamics versus pump / branch / load effects (C260).

Scoring will separate exact physical root, causal-family coverage, multi-factor chain, and first-action feasibility. No single-case pointer will be added.
