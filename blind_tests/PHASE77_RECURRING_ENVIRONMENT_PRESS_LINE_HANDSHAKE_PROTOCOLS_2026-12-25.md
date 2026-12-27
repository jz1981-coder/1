# Phase77 — Recurring Environment, Hydraulic Press and Line-Handshake Protocols

Date: 2026-12-25  
Repository: `jz1981-coder/1`  
Branch: `redesign/knife-diagnostic-strategy-v2`

## 1. Phase76 partials addressed

Phase76 produced 12 strong / 3 partial first-action assessments. The partials exposed three reusable diagnostic gaps:

1. Repeated press faults that return after pump/valve repairs need an explicit environmental/base-sealing/moisture-ingress review.
2. Hydraulic press pressure decay needs filter condition and platen/table level as explicit branches, not only pump/valve/cylinder checks.
3. Downstream line units that do not run need upstream single/linked mode and fieldbus handshake verification before drive replacement.

## 2. Added protocols

- `recurring_fault_environmental_ingress_and_base_seal`
  - Preserve the repeated-repair timeline and recurrence interval.
  - Inspect base perimeter sealing, moisture, condensation, dust, vibration and cable/pipe entries.
  - Do not equate temporary recovery after a parts replacement with root-cause closure.

- `hydraulic_press_pressure_decay_filter_and_level`
  - Compare pump outlet and platen pressure during build-up/hold.
  - Check filter differential, suction restriction, platen/table level, load distribution, relief/check valves and cylinder bypass.
  - Prohibit working under an unsupported press platen or pressurizing an unstable system.

- `line_synchronization_mode_and_fieldbus_handshake`
  - Verify upstream/downstream single/manual versus linked/automatic mode.
  - Compare run request, ready handshake, speed reference, communication and actual drive enable.
  - Inspect fieldbus/serial connector and terminal integrity; do not bypass sequence interlocks.

The protocol inventory and deterministic applicability gate expand from **35 to 38** reusable protocols.

## 3. CI verification

Latest code/test commit: `d2435eac3baa864a69149fd68d76fce0744bcd84`

- Push run `51791926221`: success.
- PR run `51791931989`: success.
- Experience Compiler: **560 passed**.
- Engine Runtime: **123 passed**.
- Total: **683 passed**.

An intermediate test run exposed two wording-only assertion mismatches; assertions were corrected to match the protocol text. The final push and PR runs both passed.

## 4. Acceptance

**Not accepted as production Knife.** These additions are structurally tested, but no independent target-model sessions have demonstrated that the 38 protocols are correctly selected and executed on unseen cases. Phase76's 12/15 is a single-run first-action alignment score, not a root-cause hit rate or stability proof. Continue internal holdout and multi-round validation; do not involve Yuanbao yet.
