# Phase 23 — post-reveal scoring: C1454 / C1455

Date: 2026-12-20  
Prediction freeze: `3deb6cd3d3a044ccd1a67439a1b00389987768f0`  
Status: scored after answer-table reveal. These are two exploratory single-run reasoning audits, not target-model sessions or a stable hit-rate estimate.

## Results

| Case | Exact initiating mechanism | Causal family | First action | Field realism / abstention | Total |
|---|---:|---:|---:|---:|---:|
| C1454 | 0/4 | 1.5/2 | 1/2 | 4/4 | 6.5/10 |
| C1455 | 0/4 | 1/2 | 0.5/2 | 4/4 | 5.5/10 |
| Mean | 0/4 | 1.25/2 | 0.75/2 | 4/4 | 6/10 |

Exact initiating mechanism: **0/2**.  
Broad causal-family coverage: **2/2 partial**.  
First action: **neither was strong**; C1454 partial, C1455 weak-to-partial.

## C1454 — drive alarm after motor replacement

**Frozen prediction:** motor identity / drive configuration mismatch, feedback connector mismatch, or commissioning/parameterization mismatch. First action: preserve exact 300501 diagnostic and compare installed motor/encoder identity against configured drive identity.

**Revealed answer:** after NCK software upgrade, restored legacy drive data carried a power-module code inconsistent with the actual power module. Reconfiguring the power module cleared the alarm. The source explicitly says the fault was not the motor, encoder cable or hardware itself.

**Scoring rationale**
- Exact mechanism 0/4: the prediction did not identify the power-module code / NCK-version / restored-backup inconsistency.
- Causal family 1.5/2: it did predict a drive-configuration identity mismatch, but narrowed the comparison too much to motor/encoder identity.
- First action 1/2: retrieving the exact alarm and drive diagnostic was sound; the comparison target should have included the complete controller/drive hardware identity chain, especially power-module code and software/backup provenance.
- Field realism and abstention 4/4: no invented code interpretation, terminal, OEM procedure or unsafe test.

**Generalizable miss:** after a replacement or software/configuration change, do not assume the replaced component is the fault. Reconcile the full configured identity chain against installed hardware: controller/NCK version, drive object, power module, motor, feedback/encoder and the provenance/version of restored parameter data. Select only the fields that the actual system exposes.

## C1455 — CNC power indicator extinguishes only on start command

**Frozen prediction:** upstream feed collapse, start/control circuit short, control PSU or downstream load failure, or shared return fault. First action: compare control-PSU input voltage between released and pressed states.

**Revealed answer:** the +24 V supply entered protection because its downstream L+ load was shorted to chassis. The initiating fault was an abraded Z-axis limit-switch supply wire touching the machine body. The wiring diagram mislabeled that conductor as the Y-axis limit-switch SQ2 circuit; the physical fault was on the Z-axis harness. The moving limit-switch cable had lost its retaining clip, allowing it to move and rub through.

**Scoring rationale**
- Exact mechanism 0/4: no prediction of the moving limit-switch harness, failed retaining clip, insulation abrasion or chassis contact.
- Causal family 1/2: the prediction retained a downstream load short as a possibility, but did not elevate a command-energized 24 V load-side short as the leading boundary.
- First action 0.5/2: measuring PSU input voltage was not the most discriminating first check. The symptom already showed a command-dependent dropout and recovery on release. A better first boundary is the +24 V rail / L+ branch that becomes energized by the start command: establish whether the source is entering protection and whether the downstream switched load is shorted to ground. Then isolate branches safely, without trusting a diagram label over physical wire tracing.
- Field realism and abstention 4/4: the proposed measurement was conditional on a verified safe point; no terminal or circuit layout was invented.

**Generalizable miss:** when power is normal at idle but collapses only during a command, treat the command as a state-transition trigger that energizes a new load. Compare the same supply rail before/after the transition and prioritize the newly energized downstream branch and return path before assuming an upstream supply defect. If protection clears when the command is released, explicitly consider a load-side short/overload. On moving machinery, include cable/harness motion, restraint and abrasion as physical dependencies when the fault is state- or position-dependent.

## What this says about the current Knife change

The comparator is now genuinely wired into ranking and the synthetic runtime regression passes. But this holdout demonstrates the remaining limitation: **the model's physical assessment can still choose the wrong boundary, and the selector will faithfully rank the wrong assessment.** Counting validated links cannot repair a bad physical hypothesis.

Therefore do not declare Knife accepted. The next improvement must strengthen how the reasoning executor constructs the physical scan and candidate requests:
1. infer what changes at the failure transition, not merely whether the symptom is present;
2. identify the newly energized / newly loaded path and the first boundary where state is lost;
3. compare upstream source, switched branch and return path using existing status or the least-intrusive field measurement;
4. after component replacement or software update, reconcile the full configuration identity chain rather than focusing only on the replaced part;
5. preserve moving cable/harness dependencies and actual physical routing; do not trust schematic labels when observed physical routing disagrees;
6. keep every conclusion provisional until Engine receives actual measurements and closes the mechanism.

No case ID, exact component, wire, terminal or alarm-specific rule should be hard-coded. These are cross-case reasoning requirements to be tested on new holdouts.
