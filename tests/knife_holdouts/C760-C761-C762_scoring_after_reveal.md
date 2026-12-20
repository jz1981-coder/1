# C760/C761/C762 post-reveal scoring
Prediction artifact: `tests/knife_holdouts/C760-C761-C762_predictions_frozen.md` (commit ea8e1c2118d5263732aa6ce29ecf995b38c21fa4).
Answer source: case-library answer table lines 2108–2110.
Same-context exploratory scoring; not independent blind replication or target runtime.

| Case | Revealed cause | Candidate coverage | First action |
|---|---|---|---|
| C760 | Welding heat distorted the base; 3/6 feet had soft-foot gaps, with weld heat and shim thickness adjustment interacting | Exact causal mechanism covered by M1 | Strong: repeated six-foot measurement with one datum before correction preserved as-found geometry |
| C761 | Compressor-side program and main-control PLC communication were out of synchronization; external electromagnetic interference was the trigger | EMC candidate M5 covered; application/program synchronization mechanism was under-specified | Partial: reading both PLCs' CPU/interface status is safe and useful, but the selected observation omitted application-layer handshake/synchronization state |
| C762 | Poorly executed power supply, wiring and EMC caused I/O errors and CPU STOP; CPU voltage was measured at about 23.3 V | Power-supply, EMC and I/O candidates covered broadly; exact wiring/voltage mechanism not specified | Partial: preserve diagnostic buffer first, but the branch should explicitly compare measured CPU supply at the actual terminals under load against the applicable supply specification |

## Results
- Exact root-cause mechanism coverage: 1/3 (C760).
- Broad causal-family coverage: 3/3.
- First-action quality: 1 strong / 2 partial / 0 weak.
- C760 shows that a geometry-preserving measurement can be an effective first action when the symptom is explicitly a measurable installation gap.
- C761 exposes a recurring boundary distinction: physical link/port state is not the same as PLC application-level synchronization or handshake state. “Communication interrupted” must preserve both layers as candidates.
- C762 shows that CPU diagnostic logs do not replace measuring the actual power supply at the CPU/rack input under the relevant load. The two observations answer different questions and should be sequenced by the Engine's first-out evidence.
- No source-specific address/bit, force value, or voltage threshold is transferable. The answer's DW13/MW10 bits and 23.3 V reading are case facts, not general prescriptions.

## Limits
Three cases from one source file; one ChatGPT context; no independent sessions, paired baseline, field execution, or actual production Engine snapshot/operator retrieval. No unit-test pass or Knife acceptance is implied.
