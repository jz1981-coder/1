# Engine 执行完整性闸 v0.1

## 目的
修复候选结算与建案扫描之间的接口缺口：候选集为空不能单凭空 rows、candidate_count=0、sigma=0 被接受，必须先验证本轮建案流程有完整、可回指的执行记录。

模块：execution_completeness.py
入口：validate_execution_completeness(manifest)、validate_candidate_finalization(manifest, candidate_payload)。任何非空错误列表均表示不得完成候选结算。

## 必需步骤
- input_normalization
- five_step_model_rebuild
- direction_scan_pass_1
- direction_scan_pass_2
- morphology_scan
- sg_scan
- structure_coverage
- stop_condition_review
- candidate_route_accounting

第一遍方向扫描列出 14 个不同方向卡 ID；第二遍只列出第一遍命中/待核的全部候选方向，必须引用第一遍输出并说明覆盖范围，不重复列出全部 14 卡，更不要求枚举卡内所有原文片段。五步模型重建列出五个子步骤；结构覆盖列出九个不同位置。形态扫描允许经触发核对后记为 not_triggered，并提供触发评估、理由和证据引用。

## 状态语义
completed 必须有 rule_refs、input_refs、evidence_refs、output_ref。SG 与形态扫描可在触发评估后记为 not_triggered，必须有 trigger_evaluation_ref、rationale、evidence_refs。not_applicable 必须有 rule_ref、rationale。blocked、not_started、in_progress、unverified 均不能通过最终化闸门。

候选生成路线逐条登记。ruled_out 必须引用排除/证伪依据；blocked 路径阻止结算。没有路线记录不能结算。

## 空候选集
完整扫描后允许合法空集，但必须同时满足：所有必需步骤通过；每条路线均已生成候选或有依据地排除；candidate_count=0、sigma=0；empty_result_reason 为 all_routes_ruled_out 或 no_candidate_meets_registration_criteria；有 finalization_evidence_ref。不得为了通过闸门强行生成候选。

## 安全边界与局限
该模块已接入离线 candidate_view_contract 回放校验：候选视图快照为空时，缺少 execution_manifest 或其完整性校验失败都会使轨迹失败。它仍不是模型执行器，也不是生产运行时自动拦截器。它验证提交记录的结构和引用，不能证明模型真的完成语义扫描，不能证明引用目标真实、未篡改或物理判断正确。生产端必须在创建候选快照前实际调用此函数，并从受信运行日志取得输入/输出引用；仅上传模块不构成运行时接入。

CI 测试使用合成记录，证明本模块能拒绝指定反例，不构成生产模型行为验收。
