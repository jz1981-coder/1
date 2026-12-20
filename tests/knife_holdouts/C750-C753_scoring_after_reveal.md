# C750–C753 holdout scoring — after frozen predictions
Prediction artifacts:
- C750: tests/knife_holdouts/C750_prediction_frozen.md (commit 2fb8cd1415c853ddcf67f7685d30379f580675b9)
- C751–C753: tests/knife_holdouts/C751-C753_predictions_frozen.md (commit 739edb031c746d48ae2092c7fd402b3d420a868f)
Answer source: 用户案例库《工业设备维修案例集_全量1393例.md》答案表 lines 2098–2101.
Scoring is retrospective, by the same model/context; not independent blind scoring or target runtime.

## Summary
| Case | Case validity | Exact root cause | Causal-family coverage | First-action assessment |
|---|---|---|---|---|
| C750 | Confirmed incident | No | Partial | Partial: alignment check targets one real contributor but misses bolt-notch stress concentration and base vibration |
| C751 | Method/incident hybrid | Unscorable from symptom-only wording | Partial | Fail by abstention: should have preserved an alignment-measurement action instead of classifying it as generic only |
| C752 | Confirmed incident | No | Partial-to-full at broad fatigue family | Strong safety/extent action; prediction did not fully specify sustained heavy alternating load |
| C753 | Confirmed incident | No exact component/material match | Full at overload-induced frame cracking family | Strong but overbuilt: crack mapping is appropriate; generic NDT recommendation may be unnecessary vs direct visual measurement in the source |

## Detailed review

### C750 — coupling bolts break soon after commissioning
Answer: installation-axis adjustment error creates fatigue stress; rough machining at bolt relief groove creates a stress concentration; noncompliant metal-base casting aggravates vibration.
- Engine candidates: M1 shaft/coupling misalignment covered the installation-axis contributor; M2 installation/base distortion partially covered the base contributor; M3 generic fastener/assembly defect did not name rough relief-groove machining.
- Knife action A (measure parallel/angular alignment) is relevant and non-invasive, but a stronger strategy should explicitly preserve and inspect the failed bolt fracture origin/relief-groove finish and compare all bolts before discarding evidence.
- Score: partial mechanism coverage; no exact root cause. First action partial, not a completed diagnosis.
- Failure stage: candidate decomposition and action-set completeness; the fastener is not merely a bolt specification/torque question—geometric stress raisers at the fracture origin must be considered.

### C751 — alignment method is slow due to dial-gauge bracket sag
Answer: soft foot and cold/hot thermal expansion offset caused inaccurate conventional dial-gauge alignment; laser alignment and thermal growth compensation were used.
- The frozen prediction classified this as a diagnostic-method article and abstained from fault diagnosis.
- The answer shows an actual alignment case with a real equipment condition, but the symptom wording alone does not state vibration or out-of-tolerance alignment. Therefore exact root-cause scoring is not valid.
- The abstention was still too blunt: Knife should classify it as a method/incident hybrid, state that root cause is not established from the symptom, and give the directly relevant measurement strategy (soft-foot check plus cold/hot alignment compensation) only as a provisional method—not declare the cause.
- Failure stage: source-validity classification collapsed “not a conventional fault symptom” into “generic article”; the safe output should be abstain-from-root-cause, not abstain-from-useful-action.

### C752 — 1.6 m crack at ball-mill discharge-end shell weld
Answer: large weld crack propagated under long-term heavy alternating load; the source also notes that dismantling the large gear ring alone could not control welding deformation. Repair used CO₂ welding with a copper backing plate to control shell distortion.
- Frozen candidates included fatigue under cyclic stress at the weld, weld-quality defect, support/alignment effects and overload/material effects.
- M1 covered the broad fatigue family, but the prediction did not make sustained heavy alternating load the leading specific mechanism and retained weld defect too prominently without evidence.
- First action A (safe isolation, map crack, establish extent/origin before repair) is high value because it preserves evidence and prevents unsafe operation. Generic NDT must be selected by a qualified engineer for the actual shell material/geometry; it is not a mandatory special-tool assumption.
- Score: broad causal-family coverage partial-to-full; exact root cause not hit.

### C753 — multiple cracks on right side of Q11-13-2500 shear frame
Answer: HT15-32 cast-iron frame cracked after long-term overload; multiple cracks on the right side, maximum cumulative length 450 mm and depth 15–30 mm.
- Frozen M1 and M4 covered overload/fatigue and overload source; the specific HT15-32 cast-iron frame and crack extent/depth were not predicted.
- First action A (stop use, map all cracks and establish extent before repair) is appropriate and field-relevant, but a generic NDT recommendation should not be a hard prerequisite when visual mapping and direct crack measurement are sufficient for the first action.
- Score: causal-family coverage full; exact root-cause detail not hit; first action strong with an overengineering penalty.

## Cross-case findings
1. **Fracture cases need a fracture-origin/geometry path, not just generic fastener quality or weld defect lists.** Preserve the failed component; record crack origin, orientation, fracture surface, geometric stress raisers, loading direction and propagation evidence before repair. This must remain conditional on the actual failed part and safe access; it is not a case-specific pointer.
2. **Source validity needs a three-way output:** confirmed incident; method/incident hybrid with incomplete symptom; generic guidance. For hybrids, Knife must abstain from asserting a root cause but may still give a provisional measurement/action strategy. C751 shows that a binary incident-vs-generic gate is too coarse.
3. **Do not over-tool the first action.** Use direct visual measurement where sufficient; recommend NDT only when it changes the decision and a suitable qualified method is available.
4. **Multi-factor root causes remain a weak point.** C750 had three interacting contributors; the prediction named only broad neighboring families. The action plan must preserve parallel contributors without turning the first action into a broad checklist.

## Limits
- Four cases, one source file, one ChatGPT context. Not independent holdout replication, not a paired baseline, not WorkBuddy runtime, and not field execution.
- No unit-test result is implied by these Markdown-only test artifacts.
- Knife remains not accepted.
