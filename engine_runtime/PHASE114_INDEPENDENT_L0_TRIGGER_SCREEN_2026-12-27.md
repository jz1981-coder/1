# Phase114 — independent L0 trigger screening from observed case facts

Date: 2026-12-27
Repository: `jz1981-coder/1`
Branch: `redesign/knife-diagnostic-strategy-v2`
PR: #4 (Draft/Open/unmerged)
Implementation/test head: `306ef36f32adbc7be2719b911c786ebe9ac85b59`

## 1. Objective

Phase113 bound structure-ledger references to accepted facts but still left the trigger decision to the ledger producer. A producer could classify a chain or the parallel-branch gate incorrectly and then provide valid fact IDs for that incorrect classification.

Phase114 adds an independent, deterministic positive-trigger screen over the current Engine-observed fact text. The screen is independent of the ledger's self-declared trigger status. It covers:
- L0 five-chain trigger screening;
- L0 symptom-side S-G1–S-G11 and S-G13–S-G15 enumeration hooks (S-G12 remains explicitly not established);
- L0 §0.9.9 parallel-branch STOP trigger patterns.

## 2. Implementation

Added `screen_structure_triggers()` in `engine_runtime/structure_coverage_ledger.py`.

Input scope:
- only Engine facts with `epistemic_status=observed`;
- synthetic `fact_type=test_fixture`, inferred facts and pending evidence are excluded;
- symptom-side S-G signature screening is restricted to required symptom fact IDs / facts explicitly typed symptom or observation;
- chain screening reads all accepted observed facts in the current packet;
- supports source snapshot fact text under the `fact` field as well as `statement`, `description`, `symptom_text`, `observed_value`, `value_text` and `text`.

Five-chain screen:
- Uses conservative Chinese/English physical-domain cue sets for signal, power, fluid, enable and mechanical chains.
- A positive match requires the ledger to declare the chain triggered and cite every observed fact ID that matched the independent screen.
- If no positive lexical match exists, the result is `unknown`, not `not_indicated`. The four segments must remain accounted for; lexical absence is not proof that the physical chain is absent.
- A manual positive trigger can still be recorded when the deterministic lexicon does not match, but it must carry its own case-bound observed fact references and complete four-segment ledger.

Symptom-side S-G screen:
- Implements positive phrase matching for S-G1–S-G11 and S-G13–S-G15.
- S-G12 is intentionally absent, consistent with L0's explicit “do not establish” status.
- Matched signatures require their L0-mapped position classes to remain candidate or pending; they cannot be closed as not_applicable.
- S-G15 additionally checks the compound condition: protection/stop/overload symptom present while drive type is undisclosed. It does not fire merely because the case mentions a drive.

Parallel-branch STOP:
- Screens the L0 patterns: protection component + operating action + protection event; protection event with an unspecified downstream load inventory; and immediate action-to-trip patterns.
- Positive matches force the gate to be triggered and require all matched fact IDs in its basis references.
- No positive match is unresolved, not proof of not_triggered. The ledger may not silently close the gate as negative without an evidence-backed negative-screen mechanism.
- When the gate is triggered, the existing branch inventory and n/n reconciliation requirements remain in force.

The derived screen receipt is returned in the structure coverage result and therefore remains visible through candidate-generation audit output. The same validation runs at candidate-view compilation and Engine-state publication.

## 3. Source-only blind-case replay

Added `engine_runtime/test_phase114_blind_source_trigger_screen.py`.

The test reads only:
`blind_tests/phase94_inputs/phase94_engine_snapshots_v1.json`

That source file declares `answer_rows_opened=false`. The test reads only each snapshot's Engine fact registry; it does not read reveal/scoring files, root-cause labels, candidate predictions or repair outcomes.

Seven frozen source cases were replayed:
- C1346: power + mechanical chain; S-G6 vibration/oscillation signature.
- C1353: power + signal + enable chains; S-G9 alarm and S-G15 undisclosed-drive/protection signature.
- C1364: fluid chain; S-G14 pressure/flow signature.
- C1366: fluid + mechanical chains.
- C1378: fluid + mechanical chains; S-G9 alarm and S-G14 pressure/flow signatures.
- C1386: fluid + signal + enable chains; S-G9 alarm and S-G14 pressure/flow signatures.
- C1391: signal + mechanical chains; S-G10 limit/protection signature.

All seven source-only replay cases passed their expected positive-screen coverage assertions. All seven retained parallel-branch status as unresolved because none of their source symptom facts positively met the explicit L0 parallel-branch trigger pattern. This is not a claim that no parallel branch exists; it means the screen did not find a positive L0 trigger in those source facts.

## 4. Negative and adversarial tests

Added deterministic tests covering:
- observed facts trigger the power chain while inferred facts and synthetic fixtures do not;
- S-G5 prevents premature not_applicable closure of connection/media/body positions;
- a start-action + 6A breaker trip is detected as a parallel-branch trigger;
- no positive match remains unresolved, never a proven negative;
- an observed breaker-trip fact overrides a ledger's not_indicated / not_triggered declarations;
- an observed but generic symptom cannot justify not_indicated or not_triggered.

## 5. CI

Final implementation/test head: `306ef36f32adbc7be2719b911c786ebe9ac85b59`

- Experience Compiler / Knife: **631 passed**
- Engine Runtime: **225 passed**
- Combined deterministic suites: **856 passed**
- Knife and Engine deterministic regression: run `52061336672`, success.
- EC structural validator: runs `52061340427` and `52061336719`, success.

## 6. Limits — what this does and does not prove

Phase114 removes the “ledger says not triggered, therefore not triggered” shortcut when observed facts contain a positive L0 cue. It also prevents a lexical miss from being treated as a physical negative.

It does NOT prove:
- that a phrase-based trigger lexicon captures every way a physical chain can be expressed;
- that a detected domain cue proves the actual topology or the exact installed components;
- that an observed fact is calibrated, time-aligned, accurate or causally relevant;
- that all parallel downstream loads have been enumerated from a physical drawing or inspection;
- that the selected candidate or next Knife action is optimal;
- that root-cause hit rate has improved.

The seven-case replay is a source-only trigger-coverage check, not a root-cause blind-test score and not an independent physical truth audit. The existing snapshot contains pre-authored symptom facts; it is not a fresh现场 data capture.

No target-model live invocation, Yuanbao test, field action, production acceptance, upload ZIP refresh or PR merge is claimed.
