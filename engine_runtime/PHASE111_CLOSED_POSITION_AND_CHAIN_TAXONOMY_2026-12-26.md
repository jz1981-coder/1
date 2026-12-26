# Phase111 — Closed nine-position and five-chain structural credential taxonomy

Date: 2026-12-26
Branch: redesign/knife-diagnostic-strategy-v2

## Source audit

Reviewed L0 §0.9.9 and the L0 structure-tree rules, plus L1 v2.44 Appendix 7.

The authoritative nine position classes are:
1. 动力源
2. 传输路径
3. 连接界面
4. 控制节点
5. 执行末端
6. 传感节点
7. 本体
8. 介质
9. 调整量

L1 Appendix 7 supplies closed subclass lists only for positions ③, ⑤, ⑥ and ⑦. The other five positions explicitly have no empirical subclass list. This implementation therefore does not invent child categories for them.

The five chain types are:
- signal_chain
- power_chain
- fluid_chain
- enable_chain
- mechanical_chain

Each chain has exactly four L0 segments:
- source_end
- middle_segment
- receiving_end
- symptom_terminal

## Implementation

Added `engine_runtime/structure_asset_taxonomy.py` and integrated it into the candidate compiler's alpha/structure credential validation.

The validator now enforces:
- exactly one structural coordinate per alpha credential: a direction-card ID, one of the nine position classes, or one five-chain/four-segment coordinate;
- a replayable `source_ref` is mandatory;
- positions ③/⑤/⑥/⑦ require an exact Appendix 7 subclass;
- invented or missing subclasses for those four positions are rejected;
- positions ①/②/④/⑧/⑨ reject invented subclasses rather than fabricating a taxonomy;
- five-chain credentials must identify one of the five L0 chains and one of its four exact segments;
- a subclass cannot appear without its parent position class.

The candidate compiler now consumes this validator. Existing test fixtures were aligned to the actual L0/L1 taxonomy rather than using the invented class label "控制链" or the noncanonical segment label "control_signal_transfer".

## Verification

Final code/test commit: `3d317e24255dca03aad9e9c86d29f14b6566085e`

GitHub Actions passed:
- Experience Compiler / Knife: **631/631**
- Engine Runtime: **207/207**
- Total: **838/838**

Successful runs:
- `51970052911` — unit-tests.
- `51970047886` — unit-tests.
- `51970047895` — Experience Compiler / Knife and Engine Runtime.

Regression coverage includes all nine position classes, all published Appendix 7 subclasses, all 20 chain/segment coordinates, unknown classes, invented/missing subclasses, invented subcategories for the five classes without empirical lists, invalid chain/segment labels, mixed coordinates, missing source references, and orphaned subclasses.

## Explicit limitations / next work

This phase validates the structural coordinate carried by each candidate's alpha credential. It does **not yet** prove that every case has completed the full nine-position coverage scan, that all relevant five-chain four-segment branches were enumerated, or that a parallel-branch STOP gate was run when triggered.

Next production work must turn L0 §0.9.9① and the STOP gates into a case-bound coverage ledger:
- each of the nine position classes gets a fact-backed candidate / not-applicable / pending disposition;
- triggered chain types require all four segments, and unknown segments remain pending rather than being defaulted away;
- the parallel-branch gate is triggered by the L0 conditions and requires all downstream loads/branches to be enumerated, with candidate creation only for branches that are action-engaged and can explain all symptoms;
- candidate claims and source credentials must be reconciled with the coverage ledger before Engine publication.

No physical completeness, root-cause accuracy or case-library hit-rate claim is made. Seven Phase95 snapshots remain blocked as incomplete production packets. No live target-model invocation or Yuanbao test.

## Repository safety

PR #4 remains Draft/Open and unmerged, base `refactor/four-module-architecture`. `main` remains unchanged at `e72a903e8d5ddf4d4991938558b95ef297fc6ae2`. No upload ZIP was produced.
