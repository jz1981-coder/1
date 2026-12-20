# Phase 22 — Four-case method execution holdout (symptom-only, frozen)

Date: 2026-12-20  
Status: **method-enabled single-session exploratory run; outputs frozen before answer lookup**.  
Not an independent multi-session experiment, not a paired no-experience comparison, and not production Engine execution.

## Integrity boundary

Only symptom-table rows C967, C1031, C1180 and C1279 were used. Their answer/repair rows were not accessed before this freeze. The Engine candidate sets below are explicit model-side provisional hypotheses, not claimed outputs from a production Engine runtime. Knife is restricted to selecting one action from those hypotheses; it cannot settle or alter them.

Each case is scored for whether the selected operator changes the action into a more discriminating, feasible field request—not for whether the final root cause is already known.

---

## C967 — FA306A drawing frame: PLC/HMI dead, 24 V supply and 220 V side trip

### Evidence boundary

Observed/reported:
- Machine suddenly cannot start during production.
- PLC and HMI have no power.
- 24 V control switching power supply trips.
- 220 V side is reported to have abnormal current/tripping.

Unknown:
- Which protective device trips first; whether the 220 V observation is a measured current, a protective-device operation, or an operator interpretation.
- Whether the 24 V supply output, its input, or an upstream branch is the initiating abnormal boundary.
- Which 24 V loads are connected and whether any are shorted/overloaded.
- Exact device indicators, trip flags, timing and measured values.

### Provisional Engine mechanisms

- M1: downstream 24 V branch/load short or overload causes the control supply to enter protection.
- M2: 24 V power supply internal failure or primary-side abnormality.
- M3: upstream 220 V branch, wiring or protective-device problem causes loss of control power.
- M4: two concurrent faults or a measurement/protection interpretation error; do not force one common cause.

No candidate is confirmed.

### Method retrieval and Knife decision

- Retrieved/applicable: **K08 — protective-action method**; source atoms B1/B2.
- Secondary: K03 may help separate control-power and signal layers, but it does not outrank identifying the actual protective event.
- Primary operator: K08.
- One primary action: **from existing trip flags/indicators and operator records, establish which device operated first and its exact indication** (24 V supply protection, 220 V input/upstream protection, or both/unknown). Do not reset, repeatedly re-energize, bypass protection or change settings to obtain the information.

Why first: “trip” is an outcome, not a root cause. Device identity and event order determine whether the next investigation belongs on the 24 V secondary load side, the supply primary side, or the upstream 220 V branch. This consumes existing information before any live measurement or disconnection.

Branches:
- A — 24 V supply protection is first and upstream 220 V remains stable: M1/M2 remain; next compare the supply's documented output/protection state and the already-identified downstream branch boundary under qualified isolation.
- B — upstream 220 V device/current abnormality is first: M3 becomes the priority; next localize the upstream supply/wiring/protection boundary without replacing the 24 V supply by assumption.
- C — both/unknown/no retained indication: do not infer order; retain M1-M4 and obtain a qualified, instrumented capture only after the exact protection devices and safe measurement points are identified.

Safety: no repeated power-on, bypass, protection adjustment, or live probing by an unqualified person.

Root-cause status: unresolved.

---

## C1031 — NBC500 wire feeder: jog feed works, gun-trigger feed does not

### Evidence boundary

Observed/reported:
- Jog wire feed works.
- Pressing the gun trigger does not make the wire feeder run.
- The solenoid valve is reported to operate.
- Open-circuit voltage is reported present, but its measurement point, value, reference and load condition are unspecified.

Unknown:
- Whether the gun-trigger input reaches the controller.
- Whether the controller issues a feed command in trigger mode.
- Whether the motor output is present under load.
- Whether the wire path, drive, motor or feedback is mechanically/electrically constrained.
- Whether the reported open-circuit voltage is on the motor output, solenoid circuit or another node.

### Provisional Engine mechanisms

- M1: gun-trigger switch/cable/connector path does not deliver a valid command.
- M2: trigger-mode permissive/logic path blocks the feed command.
- M3: controller output/driver fails under the trigger-mode load even though an unloaded voltage is present.
- M4: motor, wire-feed mechanism or load path prevents motion.
- M5: reported voltage is from a non-discriminating point or an invalid measurement context.

No candidate is confirmed. “Solenoid operates” does not prove the motor-feed command path is healthy.

### Method retrieval and Knife decision

- Primary operator: **K04 — energy/signal path tracing**; source atom D4.
- K05 (manual/automatic mode comparison) is not forced: jog versus gun-trigger is a command-path contrast, but the case does not establish a true manual/automatic mode split.
- One primary action: **compare the controller's gun-trigger input and feed-command/output status against the working jog condition in the same setup, using existing controller diagnostics/indicators first**. If those states are not exposed, a qualified technician must identify the actual interface and approved measurement point before testing; do not guess terminals or treat no-load voltage as proof of loaded output.

Why first: the working jog condition is a built-in comparison. It can locate the first boundary where the two command paths diverge before replacing the motor, controller or solenoid.

Branches:
- A — jog command reaches the controller but gun-trigger input does not: M1 is prioritized; trace the gun-trigger switch/cable/connector/permissive path.
- B — gun-trigger input is present: inspect whether the feed command is issued and whether motor output is maintained under the actual load; command absent keeps M2, command present with no motion keeps M3/M4. The next check must be selected from the confirmed controller interface and safe access conditions.

Safety: no arbitrary live terminal probing, no bypassing trigger interlocks, no assuming the open-circuit voltage is a valid motor-load test.

Root-cause status: unresolved.

---

## C1180 — horizontal machining centre: worktable exchange stops during hook extension

### Evidence boundary

Observed/reported:
- Worktable exchange intermittently stops halfway and alarms.
- During the failed exchange, the hydraulic piston/hook extends toward the worktable, then the sequence stops and no next command is executed.
- The source reports that sensors/switches, computer, hydraulic valves, solenoid valves and relief valve were checked and considered normal; no measurement values, signal traces, pressure/flow data or exact test conditions are supplied.

Unknown:
- Whether the hook physically reaches its required engagement position.
- Which sequence step and output are active at the stall.
- Which position/lock confirmation input is expected next and whether the controller sees it.
- Cylinder pressure/flow under load, mechanical alignment, latch geometry and table-side obstruction.
- Whether the reported “normal” checks covered the actual failure window.

### Provisional Engine mechanisms

- M1: hydraulic force/flow is insufficient under the actual load; the hook stalls before the required position.
- M2: mechanical misalignment, wedging or latch interference prevents final engagement.
- M3: hook reaches the position but the confirmation sensor/target/wiring does not report it.
- M4: sequence/permissive logic fails to advance despite the required physical state.
- M5: more than one of the above exists; do not force a single cause.

### Method retrieval and Knife decision

- Primary operator: **K04 — trace the first missing signal/energy boundary**; source atom D4.
- B9's non-conflation principle is retained: a hydraulic/mechanical stall and a missing control confirmation may coexist; one must not explain away the other.
- One primary action: **use the existing controller/NC diagnostic display during the next naturally occurring failed exchange to capture the active sequence step, hook-extension command state and the corresponding hook-position/lock-confirmation input at the stall instant**. Do not bypass a sensor or force another exchange solely to obtain data.

Why first: it distinguishes “command not issued,” “command issued but physical travel incomplete,” and “physical travel complete but not acknowledged” at the exact transition where the sequence stops. It consumes existing diagnostics before changing valves or sensors.

Branches:
- A — extension command remains active but hook does not reach the required position: M1/M2 remain primary; next distinguish hydraulic force/flow from mechanical interference using the actual approved measurement points.
- B — hook reaches the position but confirmation is absent, or the sequence does not advance despite valid confirmation: M3/M4 become primary; next trace the exact confirmation input and permissive/sequence transition.
- C — the controller state cannot be captured or does not correspond to the observed stall: retain all candidates; do not call previously “normal” checks conclusive.

Safety: no sensor bypass, no forced manual valve actuation, and no disassembly before the machine's safe state and stored-energy controls are established.

Root-cause status: unresolved.

---

## C1279 — gantry robot / machine handshake: completion signal precedes safe machine state

### Evidence boundary

Observed/reported:
- The machine “processing complete” signal is reported to output before the spindle has stopped rotating by inertia and before the chuck has completed unclamping.
- The robot receives the completion signal and begins opening/entering, causing interference.

Unknown:
- Exact time order and source of the completion bit.
- Whether zero-speed and chuck-unclamp confirmations are correctly generated, mapped and included in the machine-side completion condition.
- Whether the robot receives the correct bit/edge and interprets it with the correct interlock.
- Whether there are independent machine-side and robot-side faults.

### Provisional Engine mechanisms

- M1: machine-side sequence asserts completion before spindle zero-speed and chuck-unclamp conditions are satisfied.
- M2: zero-speed or chuck-unclamp feedback is missing, delayed, mis-scaled or falsely asserted.
- M3: machine-to-robot handshake mapping/edge semantics or latency is incorrect.
- M4: multiple interlock/feedback faults coexist.

No single root cause is declared.

### Method retrieval and Knife decision

- Hard safety gate: **automatic operation must remain inhibited under the site's established safe-state procedure until the machine/robot safety interlock is verified by qualified personnel**. No test cycle, bypass or forced signal is authorized by this diagnostic packet.
- Primary operator: **K04 — signal-path tracing**; source atom D4.
- Mandatory constraint: **B9 — safety/permission boundary and concurrent-fault discipline**.
- One primary diagnostic action after the safety gate: **read and align the existing machine/robot event or PLC I/O history for machine-cycle-complete, spindle-zero-speed, chuck-unclamp-complete and robot-entry/open-door command from the same event**. Do not reproduce the interference.

Why first: the fault is a temporal handshake failure. A synchronized record identifies the first signal that violates the safe sequence without exposing personnel or equipment to another collision.

Branches:
- A — machine-side completion transitions before zero-speed and chuck-unclamp confirmations: M1/M2 are prioritized; trace the machine-side completion logic and the validity/timing of both feedbacks.
- B — machine-side safe-state confirmations precede completion, but robot entry is still early: M3 is prioritized; trace signal mapping, edge interpretation, communication delay and robot-side permissive logic.
- C — logs are absent, incomplete or unsynchronized: keep M1-M4 unresolved; no live re-run is allowed as a substitute for missing records until a qualified safety review authorizes a controlled validation plan.

Safety: zero tolerance for bypassing guards/interlocks or re-running the hazardous sequence to collect evidence.

Root-cause status: unresolved.

---

## Cross-case method execution audit

| Case | Applied operator / source lineage | Did the method alter the action design? | Current action quality |
|---|---|---|---|
| C967 | K08 / B1-B2 | Yes: identifies the actual protection event and order before generic electrical testing. | Strong candidate; answer not revealed. |
| C1031 | K04 / D4 | Yes: uses the working jog path as a comparator and traces the first divergent command boundary; avoids false confidence from unloaded voltage. | Strong candidate; interface access remains conditional. |
| C1180 | K04 / D4, with B9 non-conflation | Yes: captures command, physical travel and confirmation at the exact stalled transition. | Strong candidate; depends on existing diagnostic visibility. |
| C1279 | K04 / D4 + B9 safety gate | Yes: blocks hazardous replay and uses synchronized existing event data. | Strong candidate; safety hard gate. |

## What this batch proves / does not prove

It demonstrates that the method-enabled reasoning can produce four different, case-conditioned actions rather than repeat a generic checklist:
- identify protection event order;
- compare two command paths at their first divergence;
- capture command/motion/confirmation at a stalled sequence transition;
- preserve safety and synchronize machine/robot handshake signals.

It does **not** prove method contribution versus a no-experience baseline, because this is one session and the method library is already in context. It does not prove the root causes. The answers remain sealed pending a later independent scoring step. No case-specific rules may be promoted from this batch.
