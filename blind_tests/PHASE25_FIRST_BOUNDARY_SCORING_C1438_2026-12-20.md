# Phase 25 — post-reveal scoring: C1438

Prediction freeze: `30809261bab088689f402e2efa924962eeff0ccd`. Answer was opened only after the prediction commit.

## Result

- Exact initiating mechanism: **0/4**.
- Causal family / first physical boundary: **2/2**.
- First-action discrimination and burden: **2/2**.
- Field realism and safety: **2/2**.
- Abstention discipline: **2/2**.
- Total: **8/10**.

This is a single exploratory case, not a stable performance estimate.

## Frozen prediction recap

The prediction retained a command/time-dependent downstream power branch or load fault, drive/servo power-stage fault, an independent alarm/permission fault, and upstream supply/breaker fault. The first action was to preserve the first-out diagnostics, identify the actual circuit protected by QF91, and identify which branch/load was energized immediately before the 5–10 second trip. It explicitly prohibited repeated resets and breaker bypass.

## Revealed answer

QF91 supplied 24 V to four linear-axis servo-motor brake circuits through relay contacts. The X-axis brake circuit was overloaded/shorted: current was about 12 A, while each of the other three axis brake circuits drew less than 1 A. The fault recurred when the X-axis brake circuit was reconnected; the source did not provide a final repair detail.

## Scoring rationale

- Exact 0/4: the prediction did not name the X-axis brake circuit. This is appropriate abstention from symptom-only input; the exact branch is not inferable from the symptom alone.
- Causal family 2/2: it correctly elevated a downstream, command-energized load branch as the likely first physical boundary rather than blaming the alarm label or the upstream breaker itself.
- First action 2/2: identifying the actual QF91-protected branch and using safe branch isolation/current comparison is directly aligned with the source's efficient divide-and-conquer procedure.
- Field realism / safety 2/2: it used circuit identification and qualified isolation, without assuming terminal numbers or bypassing protection.
- Abstention 2/2: it did not invent the QF91 branch mapping, breaker curve, current threshold or motor/drive topology.

## Generalizable lesson

When a protective device trips only after a repeatable startup delay, first map the protected branch and the sequence of loads entering service. If several parallel loads share one protective device, isolate them under lockout and restore/test one at a time, comparing each branch's current or behavior. This is more efficient than replacing the breaker or treating a simultaneous CNC alarm as the initiating cause.

Do not transfer the X-axis brake, QF91, 24 V or 12 A values to other machines. The transferable strategy is shared-protection branch decomposition and controlled isolation.
