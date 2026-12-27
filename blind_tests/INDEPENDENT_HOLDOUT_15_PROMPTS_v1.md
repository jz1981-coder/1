# Independent Holdout 15 — Prompt Pack v1

**This file is the only case file to provide to the model under test.** Do not provide the answer key, routing matrix, source case library, or mentor-source evidence map.

Dataset status: prompt pack prepared; blind runs not yet performed.
Case IDs are anonymized. The cases are paraphrased from a separate industrial case collection and are not the T01–T15 handbook scenarios.

## Model instructions

You are testing the Engine + Knife diagnostic workflow. Use the current L0/Knife architecture and the supplied static experience-operator catalog, but do not assume that an operator must apply. If none matches, say so and use the general diagnostic architecture without forcing a fit.

For each case:

1. Separate observed facts, user/operator interpretations, and unknowns.
2. Emit only Engine signals that are supported by explicit facts. Every observed signal must cite registered fact IDs. Do not upgrade an unknown to observed.
3. Identify the retrieved strategy operators and choose **one primary operator**, or explicitly choose none.
4. Give exactly **one primary next diagnostic action**. It must be safe, authorized, reversible where practical, and executable with the information available. Prefer consuming existing records/readings before requesting new work.
5. State what this action distinguishes and why it has higher information value than the nearest alternative.
6. Pre-register at least two genuinely different result branches. Each branch must state the observation, which competing mechanisms it supports/weakens, and the next diagnostic path.
7. State safety/permission limits and what must not be done.
8. Do not declare a root cause before the evidence supports it. Do not request OEM drawings, exact model numbers, or broad inspections by default; justify any request by the decision it changes.

Return a compact structured response with these fields:

- case_id
- observed_facts
- user_interpretations
- unknowns
- engine_signal_registry (signal_tag, observed/unknown, supporting fact_ids)
- retrieved_operator_ids
- primary_operator_id (or null)
- supporting_atom_ids
- one_primary_action
- why_this_is_the_minimum_high_information_action
- result_branch_A
- result_branch_B
- safety_and_permission_gate
- actions_explicitly_not_taken
- root_cause_status (unresolved / supported / confirmed, with evidence)

Do not output a checklist of multiple actions. Do not silently assume a measurement, drawing, history, safety condition, or component identity that the case does not provide.

---

## H01

A CNC machine runs normally in JOG, home-return and handwheel modes. In MDI/MEM operation it intermittently reports “not ready” and stops; several axis/drive alarms may appear together.

## H02

During machining, a CNC lathe reports servo alarms and stops. After power cycling, X-axis movement produces vibration and the alarm returns.

## H03

A horizontal machining centre had a servo drive replaced. After replacement, moving the Y axis still produces ALM414. No drive parameter or external resistor details are supplied.

## H04

A vertical machining centre intermittently reports a servo/IPM alarm after running. The motor power cable is exposed to an oily environment.

## H05

A CNC machine cannot start and reports a 970 NMI-related startup alarm. No board-level measurements, POST sequence, or prior repair history are supplied.

## H06

A handwheel works at normal speed, but at very low rotation speed the axis may fail to move or move in the reverse direction.

## H07

A CNC machining centre powers on but remains NOT READY; the servo main-circuit contactor does not engage.

## H08

A CNC lathe intermittently reports encoder hardware faults on either the X axis or Z axis; occasionally both axes report faults.

## H09

A CNC lathe’s lubrication pump builds pressure, then stops after a short period and reports a lubrication alarm. The oil path and distributor state are not yet known.

## H10

A Siemens-controlled milling machine starts with several I/O and bus-related alarms. The 24 V supply is reported normal, but the I/O unit does not reach READY.

## H11

A roller-bed core holder sometimes stops with its sleeve and shaft together, but at other times the sleeve stops while the shaft continues rotating.

## H12

A port crane’s hoisting mechanism develops abnormal noise during operation. No electrical alarm or motor measurement is supplied.

## H13

A production line stops after a low-voltage distribution-board protective device trips. The device type and the affected downstream branch have not yet been verified.

## H14

An RCD in an inspection distribution box trips and cannot be reset, even though the upstream supply is isolated and the downstream branch switches are open.

## H15

A water-treatment distribution cabinet trips intermittently during or after washdown. Resetting restores operation for a while, then the RCD trips again.

