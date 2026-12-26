# Phase62 — CNC Control/Configuration Blind First-Action Reveal and Score

Date: 2026-12-24  
Repository: `jz1981-coder/1`  
Branch: `redesign/knife-diagnostic-strategy-v2`  
Frozen actions: `blind_tests/PHASE62_CNC_CONTROL_15_CASES_FROZEN_ACTIONS_2026-12-24.md`  
Freeze commit: `97f0b2121fcbfe2c5b5d8fca58ef4b6d403996fc`

## 1. Integrity and scope

The 15 first actions were frozen before the answer rows were opened. This is one answer-hidden first-pass run per case. It does not include three-round execution records or independent model-session stability.

The scoring is first-action alignment only. It is not an exact-root hit rate and does not mean the case was solved in one step.

## 2. Answer reveal and action review

| Case | Recorded mechanism/result | Frozen first-action assessment |
|---|---|---|
| C1321 | Multiple simultaneous causes: PPU DC-DC output ripple exceeded limits, CF card bad blocks damaged the system image, and PROFINET PHY degraded. | **Partial.** The frozen action checked PLC/NC/drive readiness and the first failed bus handshake, but did not explicitly include boot-media/CF integrity. The new NC boot protocol now requires power, storage and physical bus checks together. |
| C1322 | During MEM-A4 memory-board replacement, the backup battery was removed and machine parameters were lost. | **Strong.** Preserving power/battery/parameter-retention state before restoration is the correct first boundary. |
| C1323 | Multi-fault: short first damaged the display CNC board; later faults included Z encoder connector contact, spindle 24V relay and cycle-start wiring. | **Partial.** Separating “NC alive” from “display alive” is useful, but a multi-fault short/24V branch and follow-on I/O faults require sequential replan after the first repair. |
| C1324 | DMP module 24V supply failed; after power repair, PLC program/data were also missing and required controlled reload. | **Strong.** PLC CPU state, 24V and module readiness are the right first split; do not stop after the first power repair. |
| C1329 | Backup battery failed and parameters were lost; after reload, current physical position was incorrectly treated as reference, causing mid-travel soft-limit alarms. | **Partial.** Backup identity and reference parameters were included, but the first action needs an explicit physical-position-versus-machine-reference check before any soft-limit change. |
| C1330 | Z-axis deceleration switch was loose; the switch signal changed but reference return had not completed before soft-limit trip. | **Strong.** Comparing the switch/index transition with the actual machine coordinate in the homing window directly tests the first boundary. |
| C1331 | CB106/FK50 handwheel cable was damaged, preventing X10/X100 multiplier signals from reaching the PLC. | **Strong.** Reading PMC input state while switching the multiplier is the correct high-information first action. |
| C1332 | MDI position-page key contact was damaged, leaving the CRT fixed on the position page. | **Strong.** Separating key registration from page-state/display response targets the correct boundary. |
| C1333 | FANUC 0TA MDI T-key contact failed; other keys and functions worked. | **Strong.** Comparing the T-key input with a known-good adjacent key is the right first check. |
| C1335 | MDI keyboard unit had an internal short; replacing a 5A fuse without isolating it then damaged the main board. | **Partial.** The frozen action compared touch registration with other panel controls but did not explicitly isolate a suspected shorted keypad branch before fuse replacement. |
| C1336 | After Siemens 810M software upgrade 1232→1233, T-code BCD output format semantics changed; the relevant parameter bit was wrong. | **Strong.** Comparing version-specific tool-selection interface mapping is the correct first boundary. |
| C1337 | After software upgrade 1223→1232, working-area limit parameter units changed from μm to mm. | **Strong.** Comparing parameter semantics/units against the active version is the correct first action. |
| C1338 | FANUC 0i RS232 DNC failed on large programs because the receive buffer was exceeded; another case involved incompatible transfer software/environment. | **Strong.** Comparing program size/block length with buffer and transfer mode directly tests the observed size dependency. |
| C1339 | RS485 cable between operator panel interface and DMP was chewed through by a mouse, breaking PLC communication. | **Strong.** Checking PLC readiness and the first failed physical bus segment is the right first split. |
| C1340 | Damaged key membrane continuously asserted a key during power-up, causing memory loss and turret motion; parameter groups then needed controlled restoration. | **Partial.** The frozen action secured the turret and checked commanded versus actual output, but did not explicitly read stuck keyboard/MDI inputs before parameter restoration. |

### First-action tally

- Strong: **10/15**
- Partial: **5/15**
- Failed: **0/15**

This is a qualitative first-action alignment result only. Multi-fault cases C1321, C1323 and C1324 require round-by-round replanning; they cannot be scored as one-root/one-repair cases.

## 3. Generic protocol improvements added after the freeze

The following are generic, non-case-specific protocols added to the Knife executor contract:

1. **NC/PLC boot and communication:** compare PLC CPU state, control rails/DC-DC ripple, boot media/parameter retention, and physical RS232/RS485/PROFIBUS/PROFINET path before clearing or reloading data.
2. **Power-up stuck input/keyboard:** read keyboard/MDI/selector diagnostics before memory clear or fuse replacement; isolate a shorted panel branch under approved procedure.
3. **Reference recovery after parameter restore:** verify backup identity and physical position versus machine reference; never blindly enlarge soft limits to force movement.
4. **Software-version semantics:** compare version-specific parameter units, bit mappings and T-code/BCD interface semantics; identical numeric values do not guarantee identical behavior.

These additions address the five partial cases at the protocol level, but have not yet been rerun on a new blind holdout set.

## 4. Software validation after protocol additions

Latest code/test head: `7a159724508241149e8b18a0b58ef9e50a86b1f0`

- Push run `51389113063`: success.
- PR run `51389128243`: success.
- Experience Compiler: **523 passed**.
- Engine Runtime: **123 passed**.
- Total: **646 passed**.

These tests validate the structured contract and regression checks. They do not prove that a model will semantically generate the correct first action on unseen cases.

## 5. Acceptance decision

**Not accepted yet.**

The 15-case first-action screen is materially better than the previous cross-equipment screen, but five cases remain partial and no full multi-round replay was performed. The new NC boot, stuck-input, reference-recovery and version-semantics protocols were added after this freeze, so this set cannot be reused as a blind post-change test.

The next internal step is a new answer-hidden holdout set against the updated contract, then multi-round replays for the partial/multi-fault cases. Do not use Yuanbao until the internal regression and repeated-run stability gates are complete.
