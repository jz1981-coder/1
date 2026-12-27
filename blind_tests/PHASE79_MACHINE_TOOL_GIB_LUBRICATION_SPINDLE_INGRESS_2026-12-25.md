# Phase79 — Machine-Tool Gib/Lubrication and Spindle Coolant-Ingress Protocols

Date: 2026-12-25  
Repository: `jz1981-coder/1`  
Branch: `redesign/knife-diagnostic-strategy-v2`

## 1. Phase78 partials addressed

Phase78 produced 13 strong / 2 partial first-action assessments. The two partials exposed reusable machine-tool reasoning gaps:

1. Spindle-box vibration/chatter and bore error need explicit gib/pressure-plate clearance and actual automatic-lubrication delivery checks.
2. Repeated spindle/guideway failures need a direct coolant-ingress/waterproofing review rather than repeated bearing replacements.

## 2. Added protocols

- `machine_tool_gib_clearance_and_lubrication_delivery`
  - Compare no-load/cutting-load vibration, spindle current, axis movement and tool-contact timing.
  - Inspect gib/pressure-plate clearance and guideway contact.
  - Verify actual oil arrival at each lubrication point; pump command/indicator is not proof of delivery.
  - Keep multi-axis backlash branches separate.

- `machine_tool_spindle_coolant_ingress_and_waterproofing`
  - Preserve repair and coolant-exposure history.
  - Inspect spindle seals, labyrinths, splash guards, drain paths and coolant routes.
  - Verify lubricant contamination and bearing/sleeve condition.
  - Do not reproduce coolant ingress on an exposed rotating spindle.

The applicability matrix and deterministic kernel expand from **38 to 40** mandatory reusable protocols.

## 3. CI verification

Latest code/test commit: `7fc812f88d5c2f3bb0745b61552df74faf8fb6ea`

- Push run `51792316769`: success.
- PR run `51792321621`: success.
- Experience Compiler: **562 passed**.
- Engine Runtime: **123 passed**.
- Total: **685 passed**.

The final push and PR runs both passed with no test failures.

## 4. Acceptance

**Not accepted as production Knife.** The new protocols and the 40-item applicability inventory are structurally tested. The current case results are still one-run first-action alignment, not proof of exact-root hit rate, repeated-session stability or multi-round convergence. Continue with fresh answer-hidden holdout and independent multi-round replay; Yuanbao remains out of scope.
