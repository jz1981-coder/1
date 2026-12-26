# Phase90 — Multi-Medium Paths and Complete Co-Activated Branch Chain

Date: 2026-12-25
Repository: jz1981-coder/1
Branch: redesign/knife-diagnostic-strategy-v2
Implementation commit: d0577443313e682b7c89292c9882eab7de47a151
CI run: 51807152983

## 1. Defects addressed

Phase89 exposed that a generic medium label such as pneumatic_air or mixed could hide separate physical systems:
- process air and pneumatic control/actuation air can be supplied from different takeoff points and have different moisture/contamination states;
- refrigerated dryers contain a compressed-air process path and a separate refrigerant circuit;
- a co-activated pump/motor event can span command source, intermediate relay/contactor, physical actuator, feedback switch and driven load.

A two-branch inventory (motor plus one auxiliary) was insufficient to represent all causal boundaries.

## 2. Implementation

### A. Multiple physical media and source paths
- Added medium_components to the physical-backtrace contract.
- Each component has a unique ID, role, medium, source node, transfer path, target node and independent condition assessment.
- Supported roles include process_supply, control_actuation, refrigeration_loop, lubrication and cooling.
- A top-level mixed medium now requires at least two separately mapped components.
- Each unverified component must have a candidate request whose target_unknown and target_boundary exactly match that component's declared physical boundary.
- Expanded medium-condition variables to include refrigerant charge/leakage, refrigerant pressure/temperature, hot-gas bypass state, control-air source identity, process-air source identity, dryer regeneration and source takeoff point.

### B. Complete co-activated branch chain
For relevant or unknown co-activated events, the runtime now requires explicit status and branch mapping for:
1. command_source;
2. output_device (relay/contactor/valve coil);
3. physical_actuator (brake/valve/cylinder);
4. feedback_sensor or pressure/flow switch;
5. driven_load.

Every present role must link to a separately listed branch ID with a compatible branch role. Absent/unknown roles require a reason; unknown roles must have a candidate mapping request. This prevents an intermediate relay or physical brake from disappearing inside a generic “auxiliary” branch.

### C. Reusable protocol updates
- Refrigerated dryers now explicitly separate compressed-air process path from refrigerant loop and require leak/capillary/expansion/hot-gas-bypass checks.
- Desiccant dryers now explicitly distinguish process air from control/actuation air and require the actual control-air takeoff point to be traced.
- Pneumatic actuator logic retains the distinction between valve command, valve shift, chamber/exhaust behavior, actual stroke and final mechanical release.
- Concurrent motor-start protocol now requires the command/output/actuator/feedback/load chain and keeps independent faults open.

## 3. Regression coverage

Added:
- mixed medium requires separately mapped components;
- component-specific medium-condition requests must target their own physical boundaries;
- relevant co-activated branch requires complete command/output/actuator/feedback/load role coverage;
- missing branch-chain assessment is rejected.

The existing valid not_indicated path remains available, so cases without a co-activated event are not forced into an irrelevant branch inventory.

## 4. Automated verification

GitHub Actions:
- Run ID: 51807152983
- Commit: d0577443313e682b7c89292c9882eab7de47a151
- Result: SUCCESS

| Suite | Result |
|---|---:|
| EC structural/unit tests | 585 passed |
| Engine runtime inbox tests | 123 passed |
| Total | **708 passed** |

This verifies schema/validator behavior and regression compatibility. It does not prove the model will always select the correct medium component or branch chain.

## 5. Important evaluation limitation

Phase89's five-case GPT-6 run used simulated Engine snapshots and a reduced authored prediction record; it did not execute the full runtime's complete 48-protocol applicability review. Its 2/5 strong-action result is a useful reasoning warning, but it is not a production executor benchmark. A future model run must consume the actual assembled executor contract, protocol review requirements, Engine fact registry and candidate views.

## 6. Acceptance

**Phase90 structural implementation: PASS.**

**Knife overall: NOT ACCEPTED.** The fresh reasoning tests still show missed medium sub-paths and incomplete multi-fault coverage. No Yuanbao test was performed. No production release claim is made.

## 7. Phase91 work order

1. Build a proper prompt harness from the actual runtime-assembled Knife executor contract, including all required protocol reviews and Engine fact/candidate IDs.
2. Use a new answer-hidden holdout set that contains a refrigerated dryer with refrigerant fault, a desiccant dryer with separate control-air takeoff, and a motor/brake/relay multi-fault case.
3. Freeze model outputs before reveal and score protocol applicability, source-path mapping, complete branch-chain coverage, first action and exact root separately.
4. Run three genuinely isolated sessions only after the first run is structurally compliant; do not substitute repeated turns in one session for independent runs.
5. Keep production acceptance blocked until the model—not only the validator—passes the unseen multi-round cases.


## 8. Upload-package refresh

After the code and method document changes:
- 05_刀法_七阶段方法论.md was upgraded to **v1.2** on branch 装载件, adding mandatory fluid/multi-medium source-path review and the five-role co-activated branch/multi-fault review.
- README_上传说明.md was updated to identify 05 v1.2 as the on-demand Knife document; it remains a construction candidate, not a production release.
- GitHub Actions package refresh run **51807496590** completed successfully and pushed both ZIPs to branch 装载件:
  - Knife预测推导运行时接口包/Knife预测推导运行时接口包.zip — 172,966 bytes.
  - 元宝装载件_完整上传包.zip — 465,116 bytes.
- Upload branch commit: 58e1e77beb2bbe0f0c63c3afb8afb475de706e83.
- The full Yuanbao package remains a document-based load package; Python runtime files are repository-side audit/runtime assets and are not required dependencies for Yuanbao ordinary-chat reasoning.
- No Yuanbao target-model test or production acceptance was performed.

The development branch remains separate from main. Main remains at e72a903e8d5ddf4d4991938558b95ef297fc6ae2; no merge or auto-merge was performed.
