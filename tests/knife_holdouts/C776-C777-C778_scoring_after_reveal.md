# C776/C777/C778 post-reveal scoring
Frozen prediction artifact: `tests/knife_holdouts/C776-C777-C778_predictions_frozen.md` (commit 480777d79ade21185ac0eb8c0488c24acfa4d67f).
Answer source: case-library answer table lines 2123–2130, read after prediction freeze (Files result turn66file0).
Same-context exploratory scoring; not independent blind replication or target runtime.

| Case | Revealed cause | Candidate coverage | First action |
|---|---|---|---|
| C776 | PLC buffer output status bits remained “1” after power loss; UPS restoration released multiple drive outputs simultaneously, causing overcurrent. Startup initialization needed to clear the buffered state. | Exact mechanism hit: retained output image/startup initialization. | Strong: preserve retained output image and first-scan logic before another restoration attempt; safe and directly discriminating. |
| C777 | Welding machine earth/return lead was connected to PLC cabinet enclosure; surge entered and caused PLC program loss. | Exact mechanism hit: improper welding return path into PLC cabinet. | Strong: preserve event/work chronology and inspect the welding return path relative to cabinet/PE before reload or reset. |
| C778 | Loose communication connector between cabinet 3 and cabinet 2 caused widespread stoppage. | Exact mechanism hit: common inter-cabinet communication boundary. | Strong: cluster missing-ready devices by cabinet and compare cabinet 2/3 communication state before connector reseating. |

## Strict result
- Exact causal-mechanism coverage: 3/3.
- Broad causal-family coverage: 3/3.
- First-action quality: 3 strong / 0 partial / 0 weak.
- Root-cause completion: 3/3 at the case-mechanism level; no field confirmation by this test.

## Interpretation
This batch demonstrates strong alignment between the symptom-level clues and the correct causal boundary:
- power restoration → retained PLC output state → field outputs;
- welding activity → return-current path → PLC cabinet/memory;
- broad device stoppage → cabinet grouping → shared cabinet-to-cabinet communication connector.

Important limitation: the answer source gives concise, highly structured root causes. The test was run in one ChatGPT context, not in the production Engine/Knife runtime; it has no independent-session replication, paired baseline, or actual K/D/B/Q retrieval trace. It is not proof of stable diagnostic accuracy.
