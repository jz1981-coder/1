# Knife holdout scoring — C1342 / C1361 / C1362

Predictions frozen at commit: 0bc7540ef03e531e13a5922b115bdce73e179419
Scoring status: AFTER ANSWER REVEAL
Source: Industrial equipment maintenance case library, answer/diagnostic/repair table.
Important limitation: the predictions were model-authored and frozen before answer lookup, but this was not a live invocation of the Knife runtime with an Engine state packet. This is a blind reasoning audit of the gate's intended behavior, not an end-to-end runtime integration test.

## C1342 — E-axis dresser runaway

### Revealed source facts
Root cause: feedback cable repeatedly flexed as the E-axis dresser moved with the Z-axis; cable conductor fractured/intermittently connected.
Diagnostic evidence: at limit impact the displayed coordinate was far smaller than actual travel; replacing the feedback board and encoder did not solve it; moving the dresser to the middle of Z travel and commanding reference return still reproduced runaway, showing position-dependent behavior.
Repair: locate and solder the broken point, add anti-flex protection; fault eliminated.

### Score
- Broad causal family: PARTIAL-TO-STRONG. Prediction included feedback/position measurement path, but did not explicitly model the moving cable segment as a mechanical-flex failure.
- Exact mechanism: MISS. Did not predict conductor fracture caused by repeated flexing during Z-axis movement.
- First action: PARTIAL. Comparing commanded speed with actual motion is a valid command-versus-execution split, but it is not the highest-information first action for this symptom. The better first split is to compare failure against E-axis/Z-axis position and inspect/monitor the moving feedback cable while safely checking coordinate display versus actual travel.
- Sequential update: PARTIAL. The frozen branch said to inspect feedback plausibility/cabling if command is normal, but did not make the key positional dependency a required next test.
- Method transfer: INCOMPLETE. The motion-chain abstraction was present, but it did not force the diagnostic to follow the cable's physical movement/flex path.
- Field realism/safety: PASS. No unsafe limit bypass or uncontrolled repeat was prescribed.

### Required general lesson
For a moving axis with a feedback harness, the physical trace must include the cable's full moving path, bend radius, strain relief and position-dependent continuity. If failure is tied to axis position, test the moving cable segment before replacing boards, encoders or drive components. This is a reusable physical invariant, not a C1342-specific pointer.

## C1361 — hydraulic station noise and chuck cannot clamp

### Revealed source facts
Root cause: damaged meshing teeth in the nylon toothed coupling between hydraulic pump and electric motor; hydraulic station pressure setting had also remained excessively high, increasing torque demand and contributing to the coupling failure/noise.
Diagnostic evidence: pump outlet pressure was zero; tank oil level and oil cleanliness were normal; subsequent inspection found the vane pump and motor rotation themselves normal, localizing the loss of torque transmission to the coupling.
Repair: replace coupling and reduce hydraulic station output-pressure setting; test restored normal function.

### Score
- Broad causal family: STRONG. Prediction placed the failure in hydraulic energy generation/transmission and included the pump drive coupling as a candidate.
- Exact mechanism: PARTIAL. It mentioned pump coupling/drive, but did not predict damaged nylon gear teeth combined with excessive pressure setting as the coupled cause.
- First action: STRONG. Reading pump outlet pressure during clamp demand immediately exposes zero pressure and separates a supply-generation/transmission failure from a downstream chuck/valve fault. Checking oil level/condition was also a low-cost exclusion.
- Sequential update: PARTIAL-TO-STRONG. Once zero pressure and normal oil level/cleanliness are established, the next best action is to verify motor-to-pump torque transmission/coupling before opening the pump. The frozen branch mentioned pump drive coupling but ranked suction restriction/air ingress ahead of the mechanical coupling.
- Method transfer: PARTIAL. The energy-path model produced a useful pressure measurement, but did not rank the torque-transfer coupling high enough given pump noise + zero outlet pressure + normal oil supply.
- Field realism/safety: PASS. The pressure reading uses an installed gauge; no live fitting loosening.

### Required general lesson
When a hydraulic pump is noisy and outlet pressure is zero while oil level/condition are normal, verify the motor-to-pump drive path (coupling/key/spline/rotation transmission) before condemning the pump internals. Also inspect the pressure setting/relief condition as a load contributor. This is a general hydraulic power-path rule, not a case pointer.

## C1362 — pneumatic valve does not close tightly

### Revealed source facts
Root cause: foreign material blocked and damaged the valve spool; the valve was also loosely connected to the pneumatic actuator while under load.
Diagnostic evidence: air supply pressure was normal, no leakage was found and seals were intact; mechanical inspection found substantial foreign material adhering externally, leading to internal contamination assessment.
Repair: clean or replace spool, add an inlet filter, and restore valve/actuator connection; valve sealed tightly.

### Score
- Broad causal family: STRONG. Prediction included valve-body obstruction/seat or spool contamination and mechanical linkage.
- Exact mechanism: PARTIAL. It did not explicitly predict the combination of contaminated/damaged spool plus loose valve-to-actuator connection under load.
- First action: PARTIAL. Verifying air supply/pilot energy is reasonable, but the source's quickest split was normal air supply/no leakage followed by direct external mechanical inspection for contamination and checking the loaded connection. Our first action spent too much attention on command/pilot circuitry before making that physical inspection explicit.
- Sequential update: PARTIAL. Branches covered adequate pilot pressure leading to valve-body/seat inspection, but did not explicitly test loose mounting/connection under load as a separate mechanical boundary.
- Method transfer: PARTIAL. Pneumatic energy chain was present, but the physical valve/actuator interface and contamination exposure were not given enough priority.
- Field realism/safety: PASS, subject to safe isolation before mechanical inspection.

### Required general lesson
For a valve that will not close tightly, distinguish supply/actuation from actual sealing. Once air pressure and leakage are normal, inspect the valve's external contamination, spool/seat and loaded valve-to-actuator connection before pursuing PLC logic or replacing the solenoid. Do not treat a correct close command or full actuator stroke as proof of tight shutoff.

## Aggregate result

| Dimension | Result |
|---|---:|
| Broad causal-family coverage | 3/3 (strong or partial-to-strong) |
| Exact initiating mechanism | 0/3 exact; 3/3 partial coverage of the relevant family |
| First action | 1 strong / 2 partial / 0 weak |
| Multi-round branch quality | 0 strong / 3 partial |
| Field realism and safety | 3/3 pass |
| Closed source root cause available | 3/3 |

Do not report this as 3/3 root-cause hits. Exact mechanism hit rate is 0/3. First-action strong rate is 1/3.

## Cross-case defect found

The remaining defect is not absence of a causal-chain template. It is failure to rank the most discriminating *physical boundary* inside the broad chain:

1. C1342: moving feedback cable flex/position dependence was not made the mandatory first discriminator.
2. C1361: pump-to-motor torque transmission and excessive pressure setting were not ranked above generic suction/pump hypotheses once zero pressure and normal oil condition were considered.
3. C1362: valve-body contamination and loaded valve/actuator mechanical connection were not made explicit high-priority checks once air supply is normal.

The shared failure is: Knife traces the functional chain, but does not consistently rank the local physical interface that can interrupt it. This is exactly where method execution must constrain action ranking, not just require a completed checklist.

## Next implementation target

Add a pre-ranking physical-boundary comparator:
- enumerate candidate boundaries along the chain (electrical command, pilot/energy supply, transmission/coupling, moving cable/connection, actuator travel, process element/sealing);
- for each candidate, record current supporting/contradicting facts, field-accessible discriminating test, and predicted branch outcomes;
- rank by expected candidate split per field cost/risk;
- explicitly compare interfaces and moving/loaded connections against upstream controls before selection;
- reject a first action that merely checks an upstream command when existing evidence already supports a downstream physical failure boundary.

This must be validated across unrelated new cases before any case-specific rule or acceptance claim. No code change is justified solely by these three cases until a general comparator is implemented and then cross-validated on a separate holdout set.
