# 答案隔离逐段回放控制器 v0.1

## 用途

这是宿主侧回放顺序控制器，用于离线验证：

`初始 Engine 状态 + Knife 首步封存 → 逐段释放历史证据 → Engine 结算 → Knife 下一步封存 → 下一段证据`

所有回合完成后，组织者才提交答案正文进行承诺核验和揭盲。

## 最小使用方式

```python
from answer_isolated_replay import AnswerIsolatedReplay, answer_commitment

# 答案正文保存在组织者独立文件/权限域；不要传给 Engine 或 Knife。
answer_salt = "organizer-held-secret"
sealed_answer = {"cause_family": "organizer-only"}
commitment = answer_commitment(sealed_answer, answer_salt)

session = AnswerIsolatedReplay(
    case_id="CASE-001",
    session_id="RUN-001",
    symptom_packet={"facts": [{"fact_id": "S1", "text": "raw symptom"}]},
    evidence_stages=[
        {"stage_id": "R1", "source_ref": "case://R1", "raw_excerpt": "first historical excerpt"},
        {"stage_id": "R2", "source_ref": "case://R2", "raw_excerpt": "second historical excerpt"},
    ],
    answer_commitment_hex=commitment,
    commitment_salt=answer_salt,
)

opening = session.opening_packet()
# 先将 opening 交给 Engine；收到初始状态后，连同 Knife 首步决定一起封存。
session.seal_initial(engine_state=engine_initial_state,
                     knife_first_decision=knife_first_decision)

while session.phase == "ready_for_evidence":
    released = session.release_next_evidence()
    engine_result = run_engine_adjudication(released)
    session.record_engine_adjudication(engine_result)
    knife_result = run_knife_next_step(engine_result, released)
    session.record_knife_decision(knife_result)
    session.seal_round()

# 仅在所有轮次封存后，组织者才读取答案并揭盲。
result = session.reveal_answer(sealed_answer)
assert result["event_chain_valid"]
```

上例中的 `run_engine_adjudication` 和 `run_knife_next_step` 是调用方注入的真实模型/宿主接口，不由本模块实现。

## 关键限制

- 构造器只接收答案承诺，不接收答案正文。
- 每次只释放一段历史材料；下一段必须等当前轮 Engine 与 Knife 均封存。
- Engine 先结算，Knife 后决策；双方不能交换所有权。
- 历史摘要片段只属于离线回放输入，不是新执行的现场动作或真实刀账本记录。
- SHA-256 哈希链可检测局部篡改；若攻击者可重写整条链，仍需外部信任锚。
- 本模块不是恶意 Python 进程的安全沙箱。若 Engine/Knife 与组织者共用进程并能读取答案文件或组织者内存，仍可能越权；强隔离需独立进程、操作系统权限域或外部密钥托管。
- 本模块不推理候选、不生成预测、不判断证据物理效力、不确认根因，也不授权现场作业。

## 测试

在仓库回放目录运行：

```bash
python -m unittest test_answer_isolated_replay -v
```

仅使用 Python 标准库。
