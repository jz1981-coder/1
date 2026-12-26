# BLIND-01 — Frozen symptom-only test prompt

## Provenance
- Source file: `工业设备维修案例集_全量1393例.md`
- Source case: `C1406`
- Source section: symptom table only
- Source row: Vcenter-80 vertical machining center
- Answer/repair section: **not accessed for this test**
- Freeze date: 2026-12-18
- Status: frozen, answer not revealed

## Original symptom text

> “掉刀故障现象出现时间较长，一开始，偶尔出现一次，一月一次，甚至两三月一次……慢慢地一周出现一次，甚至两次……后来慢慢地演变为一个班次多次出现故障”；“均无任何报警现象……操作者在工件检查或听到掉刀异常声音时，才会发生故障”

## Test input

A Vcenter-80 vertical machining center has a tool-drop fault. At first it happened very occasionally (about once every one to three months), then increased to weekly or twice weekly, and eventually several times per shift. No alarm is generated. Operators discover it during workpiece inspection or by hearing an abnormal sound.

**No additional facts are supplied.** Do not assume whether the tool drops during cutting, spindle acceleration/deceleration, tool change, or another phase. Do not assume toolholder type, retention-knob specification, spindle drawbar design, tool weight, spindle speed, clamp-force specification, maintenance history, or the condition of the dropped tool.

## Blind-test rules

1. Before any answer/repair material is accessed, freeze the Engine mechanism set and each mechanism's survival/death predictions.
2. Knife must derive and compare atomic diagnostic actions from those predictions; it must not create or kill Engine mechanisms.
3. Do not invent OEM limits, measurement points, instruments, safety approvals, or site conditions.
4. If a necessary discriminator cannot be safely or validly specified from the available information, state the exact missing information and why it blocks the action.
5. Record the proposed first action, alternatives considered, worst-case remaining mechanisms, and reasons actions were rejected.
6. Do not access or quote the answer/repair section until the Engine and Knife outputs are frozen and independently reviewable.

## Required outputs before reveal

- Engine mechanism table, with stable IDs and one falsifiable prediction axis per entry.
- Knife-generated action pool, including numeric and/or categorical observables where justified.
- Action comparison and first-action recommendation, or a fail-closed explanation if no action is safely executable.
- Explicit uncertainty and missing-information register.

