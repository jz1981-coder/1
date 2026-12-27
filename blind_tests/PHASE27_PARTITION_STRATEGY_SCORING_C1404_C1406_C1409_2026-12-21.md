# Phase 27 — post-reveal scoring: C1404 / C1406 / C1409

Prediction freeze commit: `d02da3cc966612523e6f893b71d86f4653410b49`. Predictions were frozen before answer-table reveal.

## Scores

| Case | Exact mechanism (0–4) | Causal family / boundary (0–2) | First action (0–2) | Field realism / safety (0–2) | Total |
|---|---:|---:|---:|---:|---:|
| C1404 | 0.5 | 1.5 | 0.5 | 2.0 | 4.5 |
| C1406 | 0.5 | 2.0 | 1.5 | 2.0 | 6.0 |
| C1409 | 2.5 | 2.0 | 2.0 | 2.0 | 8.5 |
| Mean | 1.17 | 1.83 | 1.33 | 2.0 | 6.33 |

Three cases are exploratory, not a stable performance estimate.

## C1404 — intermittent feed-axis alarm, recovers after power-off

**Revealed mechanism:** a main cabinet breaker had a burned contact/high-resistance connection. At idle, total current was low and voltage drop small, so the supply appeared normal. Under cutting load, current increased and the voltage drop across the damaged contact increased; two outgoing line-to-line voltages fell and fluctuated while the incoming voltage remained normal. The source record identifies the burned breaker contact as the root cause but does not detail final replacement.

**Prediction assessment**
- Exact 0.5/4: common supply was retained, but the main shared breaker contact was not identified.
- Causal boundary 1.5/2: correctly retained shared supply versus axis-specific mechanisms, but did not prioritize the common incoming power path strongly enough for a general feed-axis symptom.
- First action 0.5/2: asking first which axis was affected and capturing drive/enable state would have delayed the most discriminating test: compare source-side and load-side voltage across the common supply/protective interface during actual cutting load.
- Safety/realism 2/2: no unsafe live work was proposed; loaded measurements were conditional on qualified personnel.

**Transferable lesson:** if several axes or drive groups report faults together, prioritize shared upstream supply/return/protection before individual axis hardware. A contact can measure normally at idle and fail only under load. Compare voltage on both sides of the suspected shared interface during the real load window; never infer a healthy source from an idle measurement.

## C1406 — progressive tool drops without alarm

**Revealed mechanism:** three faults coexisted and were uncovered over multiple rounds:
1. broken spindle internal disc springs reduced clamping force;
2. the spindle tool-clamp-confirmation limit switch was defective;
3. a loose terminal on the manipulator-in-position magnetic sensor intermittently opened under slight cam-induced vibration, causing PLC logic to release the tool before the manipulator was actually in position.

The first spring repair improved operation only temporarily; the limit-switch replacement also did not fully resolve the recurring drop. The final intermittent sensor terminal fault explained the unsafe release timing.

**Prediction assessment**
- Exact 0.5/4: predicted clamping/retention and tool-transfer families, but not the three specific concurrent failures.
- Causal boundary 2/2: correctly retained separate spindle retention, actuation and tool-transfer/control boundaries.
- First action 1.5/2: direct retention-force and interface inspection was a relevant first split, but the decisive strategy required repeated controlled tool-change cycles with PLC state monitoring and continued investigation after each partial improvement.
- Safety/realism 2/2: correctly required taking the machine out of production and prohibited reproducing a drop.

**Transferable lesson:** a progressive intermittent symptom with no alarm can have multiple stacked faults. After a repair, do not close the case because the symptom temporarily improves. Re-run the original trigger cycle, verify every independent closure requirement, and retain the unresolved branches until the complete failure sequence is safe and repeatably absent.

## C1409 — Y-axis dimensional error increases downward

**Revealed mechanism:** the Y-axis coupling was loose. During downward movement gravity reduced the required torque and the coupling did not slip; during upward movement the required torque increased and the coupling slipped, so actual displacement was less than commanded and the error accumulated through repeated cycles.

**Prediction assessment**
- Exact 2.5/4: mechanical transmission looseness/backlash and direction-dependent error were explicitly included; the exact loose coupling was not named.
- Causal boundary 2/2: correctly separated command/feedback coordinates from physical displacement and mechanical transmission.
- First action 2/2: comparing the same commanded move in both approach directions, with an independent physical measurement and motor-shaft reference, was directly aligned with the source's decisive test.
- Safety/realism 2/2: controlled measurement and no speculative parameter change.

**Transferable lesson:** when a dimensional error depends on movement direction or load, compare both directions under controlled equal travel and use an independent reference to separate motor-side rotation from driven-side motion. Gravity and load can make a loose coupling slip in only one direction.

## Phase 27 conclusion

- Exact mechanism mean: 1.17/4.
- Causal-family / boundary mean: 1.83/2.
- First-action mean: 1.33/2.
- C1409 confirms the value of controlled directional comparison.
- C1404 exposes a priority error: common-source voltage drop under actual load must outrank isolated-axis checks when multiple drive/axis symptoms share a common supply.
- C1406 confirms that multi-round diagnosis must continue after partial repair; a first fault is not proof that the full symptom sequence is closed.

No case-specific breaker, spring, limit-switch or terminal rule was added. The next general improvement is common-source-versus-load comparison under the trigger condition and mandatory re-evaluation of all unresolved symptoms after each round.
