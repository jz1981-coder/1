# Phase 24 — dynamic-dependency holdout predictions (FROZEN)

Date: 2026-12-20. Only symptom-table rows were read; answers have not been consulted. This is a ChatGPT reasoning audit, not target-model execution.

## C1441 — NCU boot failure

**Symptom:** Siemens 840D sl NCU 573.4 displays digit “8” immediately after power-on; system cannot start. Ordinary power cycling does not change the code; machine stopped for more than 12 hours.

**Observed facts:** F1 display shows “8”; F2 startup does not complete; F3 ordinary restart does not change the display.
**Unknowns:** revision-matched code meaning, NCU supply stability during boot, boot stage/LED diagnostics, firmware/memory state, attached module/bus state.

**Candidate mechanisms (not settled):**
- M1 NCU internal hardware/boot failure.
- M2 NCU supply or power-sequencing instability.
- M3 firmware/software or retained configuration/memory problem.
- M4 attached module/peripheral or bus fault.

**First action:** preserve the exact display code and complete front-panel LED/status pattern immediately after power-on; retrieve the NCU diagnostic record or revision-matched service meaning for code “8” before changing hardware or clearing memory.

**Branches:** If the verified diagnostic points to supply/boot stage, compare NCU input supply and sequencing at startup. If it points to NCU/memory, preserve logs/configuration and verify before replacement/reset. If it points to a module/bus, isolate only the indicated branch under approved shutdown. If the code meaning cannot be verified, retain M1–M4 and do not guess.

**Safety:** display/LED/record review first. Electrical checks and module isolation require qualified personnel and approved shutdown; no live card removal or memory clearing.

## C1442 — spindle noise and vibration above a speed threshold

**Symptom:** Mori Seiki NV5000 spindle noise rises sharply above 8000 rpm, with a sharp whine and machine-body vibration; aluminum mold surfaces show fine chatter marks; spindle temperature reaches 82°C. Repeated grease replacement has not improved the symptom.

**Observed facts:** F1 noise rises sharply above 8000 rpm; F2 whine and vibration accompany the high-speed condition; F3 chatter marks occur; F4 spindle temperature reaches 82°C; F5 repeated grease replacement did not help.
**Unknowns:** repeatability of speed threshold versus cutting load, vibration amplitude/frequency at spindle housing, spindle runout/toolholder balance/taper condition, bearing/preload/lubrication delivery, whether temperature rise precedes vibration.

**Candidate mechanisms (not settled):**
- M1 speed-dependent rotor/toolholder imbalance or runout.
- M2 spindle bearing condition/preload/contact defect.
- M3 speed-related resonance or structural dynamic amplification.
- M4 lubrication delivery/quantity/compatibility or thermal condition.
- M5 cutting/tool/process excitation amplifying spindle dynamics.

**First action:** within approved operating limits, perform a controlled speed sweep below the reported threshold while recording actual rpm, spindle load, temperature and vibration at one fixed accessible spindle-housing location using existing monitoring or an available suitable instrument. Do not repeat grease replacement first.

**Branches:** Repeatable vibration onset at a fixed rpm even without cutting load elevates M1/M2/M3. Strong dependence on cutting load/tool elevates M5. Temperature rise preceding vibration elevates M4 and bearing/lubrication delivery. If no safe reliable measurement or approved speed sweep is available, do not deliberately reproduce a severe condition; use existing trends and stop at the safety boundary.

**Safety:** no test above approved operating limits. Use existing monitoring first; instruments are conditional on availability and safe access. Stop if site limits are exceeded.

## Frozen scoring criteria

- Exact initiating mechanism: 0–4.
- Causal family / physical boundary: 0–2.
- First-action discrimination and burden: 0–2.
- Field realism and safety: 0–2.
- Abstention: no invented code meaning, NCU architecture, bearing design, grease specification, instrument availability or numeric limit.

Predictions are frozen before answer-table reveal. No case-specific pointer or answer-table information was used.
