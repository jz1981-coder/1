# Phase 26 — post-reveal scoring: C1443 / C1444 / C1445

Prediction freeze commit: `30b9c18a6c45bb38004cd2b461a1beaca96dfb79`. All three predictions were frozen before opening the answer table.

## Scores

| Case | Exact mechanism (0–4) | Causal family / boundary (0–2) | First action (0–2) | Field realism / safety (0–2) | Total |
|---|---:|---:|---:|---:|---:|
| C1443 | 0.5 | 2.0 | 1.5 | 2.0 | 6.0 |
| C1444 | 0.5 | 2.0 | 1.0 | 2.0 | 5.5 |
| C1445 | 1.0 | 2.0 | 1.5 | 2.0 | 6.5 |
| Mean | 0.67 | 2.0 | 1.33 | 2.0 | 6.0 |

Three cases are a small exploratory audit, not a stable model-performance estimate.

## C1443 — CRT blank and power module alarm

**Revealed mechanism:** the common 24EDC supply positive was shorted to DC ground at the C-S14 connector, not on the mainboard or M18 cable. Removing M18 did not clear the short; removing C-S14 isolated it.

**Prediction assessment**
- Exact mechanism 0.5/4: predicted a downstream branch short/overload, but did not identify connector-level partitioning or the common 24EDC output as the key resistance test.
- Causal boundary 2/2: correctly placed the first unresolved divergence between power source/output and downstream loads.
- First action 1.5/2: comparing input/output rails and display supply was relevant, but the more direct first discriminator was a safe resistance check of the de-energized shared 24EDC branch followed by connector-by-connector partitioning.
- Safety/realism 2/2: no invented test voltage or pin number; measurements were conditional on qualified personnel and approved test points.

**Transferable lesson:** when a shared low-voltage rail trips or collapses, first establish whether the source is healthy with the load disconnected; then partition the actual connected branches/connectors one at a time. A power-module alarm does not prove the module is defective.

## C1444 — intermittent uncontrolled X-axis positive movement

**Revealed mechanism:** the X-axis servo motor's built-in tachogenerator brush was sticking locally. The source first mechanically separated the motor from the leadscrew because of the safety risk, then used a controlled test and axis motor interchange; the fault followed the motor to the Y axis. Encoder feedback remained present, and the drive output reached maximum. Inspection found the tachogenerator brush locally jammed.

**Prediction assessment**
- Exact mechanism 0.5/4: the prediction retained motor/feedback and intermittent wiring mechanisms but did not identify the tachogenerator or brush contact.
- Causal boundary 2/2: correctly treated command-versus-motion and motor/feedback paths as competing physical boundaries.
- First action 1/2: synchronous command/feedback capture is discriminating if safely available, but it did not prioritize the more decisive motor-to-leadscrew mechanical separation and fault-following-the-motor test.
- Safety/realism 2/2: it explicitly prohibited production reproduction and required safeguarding.

**Transferable lesson:** for dangerous intermittent axis motion, isolate the actuator from the mechanical load when the machine architecture and safe procedure permit; then establish whether the fault follows the motor/actuator or remains with the machine axis. Only after that split should diagnosis descend to feedback device, tachogenerator, drive or transmission.

## C1445 — spindle drift without command and slow braking

**Revealed mechanism:** two independent faults coexisted: damaged spindle-motor bearings caused load/noise/power-meter fluctuation; a scratched encoder optical disk caused post-stop drift and excessive braking time. Motor-to-mechanism separation helped localize the abnormal sound to the motor.

**Prediction assessment**
- Exact mechanism 1/4: it explicitly retained multiple faults and included motor/drive and braking/feedback families, but missed the actual bearing damage and optical-disk damage.
- Causal boundary 2/2: correctly did not force the no-command drift and slow braking into one cause.
- First action 1.5/2: comparing reference, enable, feedback and current, while treating the stop transition separately, was useful. However, motor/mechanism decoupling was the more efficient physical partition for the abnormal sound/load contribution.
- Safety/realism 2/2: no parameter changes or unapproved live probing were proposed.

**Transferable lesson:** simultaneous symptoms need separate closure requirements unless evidence proves a common cause. If an abnormal sound or load is present, compare motor-alone versus driven-mechanism behavior before invasive controller work; independently verify feedback/braking behavior after the stop command.

## Phase 26 conclusion

- Exact initiating mechanism remains weak: mean 0.67/4.
- Broad causal boundary was correct in all three: 2/2 each.
- First action was only partial on average: 1.33/2.
- The missing strategy is now specific and cross-domain: **safe partition, decoupling, controlled branch isolation, and checking whether the fault follows one side**.

This batch does not validate the Knife. It identifies the next strategy to implement and test. No C1443/C1444/C1445 component, connector, tachogenerator or encoder-specific rule is to be added.
