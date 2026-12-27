# Phase 8 Knife self-test — answer review C555–C559
Date: 2026-12-19
Prediction artifact: `blind_tests/PHASE8_KNIFE_PREDICTIONS_C555-C559_2026-12-19.md`
Prediction commit: `505bb167fc25a6d44237be9e940feb3733cc5b80`
Predictions were committed before answer-table lookup.

## Case-by-case answer comparison

### C555 — water ingress → insulation failure → induction coil/yoke arcing → KP SCR damage
**Answer evidence:** The source says the manufacturer traced the chain backward from water leakage and discharge traces; the insulation rod, induction coil and yoke were damaged. The arc-damaged area was treated and the KP thyristor replaced; melting time improved by 10 minutes. The answer does not name the exact leaking hose/joint or document a separate upstream leak repair in this row.

- Case validity: **incident_partial / repair event with causal chain**, but exact leak origin remains unspecified.
- Exact initiating component: **not hit**. The prediction correctly retained water ingress as the upstream initiator, but it only listed generic line/joint/cooling passage possibilities and did not localize the leak.
- Causal-chain coverage: **strong**. It correctly separated water leak, insulation damage, coil/yoke arcing and downstream semiconductor damage; explicitly rejected the KP SCR as the initiating fault.
- First action: **partial**. The action to locate leakage before energizing or replacing downstream power parts is causal and safe. However, it is too broad unless the technician localizes the actual leak at the water circuit boundary and verifies water cannot reach the insulation path.
- Critical caveat: The source reports treating the arc site and replacing the thyristor, but does not state in this row exactly how the leak was permanently eliminated. Improved melt time is a performance outcome, not proof by itself that the original leak path was closed.

### C556 — insulation rod carbonization, asbestos ring breakdown and PTFE ignition
**Answer evidence:** The source judges the insulation rod and ring to be arc-damaged based on the carbonization, breakdown and PTFE fire; it recommends factory return because the carbonized insulation rod cannot be repaired on site, followed by rebuilding the insulating ring and rod.

- Case validity: **incident_partial / damage assessment and repair recommendation**, no validated initiating cause in this row.
- Exact initiating cause: **unscorable**. The answer does not establish why the insulation first failed.
- Mechanism coverage: **partial**. The prediction retained moisture/contamination, clearance/displacement and hot/loose joint as alternative initiators and correctly refused to import C555's water leak as a fact into C556.
- First action: **partial**. Localized origin inspection is reasonable, but the source's evidence indicates severe carbonization and recommends factory refurbishment. The practical first response should prioritize safe de-energization, discharge verification and controlled factory/service assessment, rather than prolonged on-site investigation of an irreparably carbonized part.

### C557 — water hose at yoke water nozzle near water-cooled cable ruptured
**Answer evidence:** Manufacturer found leakage at the yoke water nozzle near the water-cooled cable. The nozzle was rewelded, pressure-tested, then two furnace melts ran normally.

- Case validity: **incident_confirmed** (specific leak location, corrective intervention, pressure-test verification and operating result).
- Exact root cause: **partial**. The prediction correctly treated the leaking hose/nozzle region beside the water-cooled cable as the causal boundary and selected route/contact inspection. It did not predict the exact repair: rewelding the yoke water nozzle.
- Causal family: **hit** — local cooling-water nozzle/hose rupture and leakage.
- First-action quality: **strong-to-partial**. Inspection of the complete route and contact region is discriminating, but the final repair confirms the nozzle/weld itself was the failed interface. The action should have explicitly separated hose-body rupture from nozzle/weld leakage at the same local joint.
- Repair closure: **strong**. Pressure test plus two normal melts provides stronger closure evidence than merely replacing a part and observing one restart.

### C558 — rotary kiln tyre retaining pads/stops detach and tyre migrates
**Answer evidence:** Long-term loading caused tyre pads and retaining plates to detach/fracture, removing the tyre's axial restraint. Initial welding/rewedging failed under extrusion; the final intervention used jacks for repeated fine adjustment, then replaced 36 pads and 36 retaining plates at high temperature and restored operation.

- Case validity: **incident_confirmed** (specific on-site event, observed failed retainers, intervention and restored operation).
- Exact root cause: **partial**. The prediction included long-term axial load and failed retaining interfaces but did not explicitly identify the source's decisive finding: long-term load caused pad/stop detachment and loss of axial restraint.
- Causal family: **hit** — tyre retention / axial restraint failure.
- First-action quality: **partial**. The fracture-pattern inspection was appropriate, but it did not sufficiently prioritize the load history and loss of axial restraint as the governing mechanism. It also did not compare the retention parts' condition with the tyre's actual axial movement and support geometry.
- Repair closure: **strong**. Replacement of all 36 pad and stop assemblies and restored tyre position is a documented intervention/outcome. The failed weld attempt shows a superficial local repair was not sufficient.

### C559 — tunnel kiln car jams
**Answer evidence:** The answer lists multiple possible contributors: wheel-bearing lubrication failure, missing/moved large brick, collapsed refractory, rail deformation, kiln-wall expansion and seal-brick detachment. It describes safe response options by jam location and cause; it does not identify one confirmed incident cause.

- Case validity: **generic_troubleshooting / diagnostic guidance**, not a single closed incident.
- Prediction: **correctly abstained from a unique root cause** and proposed location-vs-car comparison as a low-cost discriminator.
- First-action quality: **partial**. Location-vs-car is a useful partition but should be paired with the answer's explicit safe first step: stop further car pushing and locate the actual jam point; never increase pusher force.
- Exact-root-cause score: **unscorable**.

## Summary
- Entries reviewed: 5.
- Confirmed incident: C557, C558 (2).
- Partial incident / damage assessment: C555, C556 (2).
- Generic diagnostic guide: C559 (1).
- Strict exact initiating-component hits: **0/2 confirmed incidents**.
- Causal-family coverage: strong/hit on C555, C557, C558; partial on C556; C559 correctly unscored.
- First-action quality: no full exact-component localization; C557 strongest, C555/C556/C558 partial, C559 partial.
- C555–C557 all cite the same maintenance table. Their individual records are not automatically independent machines/events; the answer does not explicitly state that they are the same event, so they are retained as separate rows but flagged as a source cluster. Do not count them as three independent confirmations of one method.

## Generalizable failure findings
1. **Cascade direction was understood, endpoint localization was not.** Knife correctly moved upstream from the failed KP SCR toward water leakage, but failed to specify the actual physical ingress interface. A causal chain is incomplete until it identifies the first failed containment boundary and the path by which fluid reaches an energized insulation zone.
2. **A visible damaged part is not necessarily the initiating part.** For C555/C556, burned insulation and failed power electronics are downstream evidence. Diagnosis must reconstruct the direction of damage propagation, preserve the physical arc/track evidence and locate the origin before cleaning or replacing parts.
3. **A repair result must be tied to the cause it actually closes.** Replacing a thyristor or rebuilding insulation may restore operation, but does not alone prove a leaking cooling circuit was fixed. Pressure testing a rewelded nozzle and observing two normal melts is stronger process-chain closure.
4. **Structural retention requires load-path and restraint reasoning.** For C558, pads/stops are not just broken components; they provide axial constraint against tyre movement under long-term load and thermal operating conditions. A failed weld is not equivalent to restoring the restraint design.
5. **Safe response is itself part of the first action.** For a stuck kiln car, the first priority is stop pushing and identify the jam point; increasing pusher pressure can worsen structural damage and create hazards.

## Next generalization target
Add an initiating-boundary / damage-propagation gate and a load-bearing-retention gate. These must remain general:
- distinguish initiating failure → propagation medium → secondary damage → final failure;
- require a specific fluid/material ingress or force-transfer boundary, not just a subsystem family;
- connect repair validation to the upstream condition actually repaired;
- for rotating/heated structures, model axial/radial loads, thermal expansion, supports and retention devices as a complete force path;
- prohibit repeated energization or force-increase where it can extend damage.

No stable root-cause capability is claimed.
