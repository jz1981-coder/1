# BT-AB-01 盲测包说明

## 本分支
`l0-v-interface-blindtest`

分支入口：
https://github.com/jz1981-coder/1/tree/l0-v-interface-blindtest

## 目标
对盲测候选提案 v0.2 进行独立文本对抗测试，检查凭证状态、逐假设相关性、V等级、O矩阵字段和三条特殊通道是否串线。

## 上传给元宝的文件

只上传以下两份：

1. [L0接口联合修订稿 v0.2](https://github.com/jz1981-coder/1/blob/l0-v-interface-blindtest/L0%E6%8E%A5%E5%8F%A3%E8%81%94%E5%90%88%E4%BF%AE%E8%AE%A2%E6%8F%90%E6%A1%88/%E6%8E%A5%E5%8F%A3A-B%E8%81%94%E5%90%88%E4%BF%AE%E8%AE%A2%E7%A8%BF_%E6%8F%90%E6%A1%88.md)
2. [BT-AB-01 独立盲测题包](https://github.com/jz1981-coder/1/blob/l0-v-interface-blindtest/%E7%9B%B2%E6%B5%8B%E4%B8%8A%E4%BC%A0%E4%BB%B6/BT-AB-01_%E7%8B%AC%E7%AB%8B%E7%9B%B2%E6%B5%8B%E9%A2%98%E5%8C%85.md)

**不要上传封存判定文件：**
`封存判定/BT-AB-01_封存判定标准与参考答案.md`

封存答案只用于收到元宝完整原始答复后评分。

## 目标端执行约束

- 在元宝新开一个普通对话。
- 上传上面两份文件，再要求它一次性完成12题。
- 不要给它封存答案、评分标准或本说明中未要求上传的文件。
- 保留元宝完整原始输出，不要先行编辑或总结。
- 如果元宝中断，续传时只要求从未完成题号继续，并保留前后原始输出。
- 本测试只检验文本规则执行，不证明宿主钩子加载/触发，不证明完整文件装载，不证明真实设备诊断能力。

## 验收

目标端答复回来后，使用封存判定标准评分。总分至少97/108且严重错误为零，才可判该轮文本盲测通过。通过也只代表本提案在该测试集上的文本规则一致性，不代表生产验收。

## 预审报告

[打开 BT-AB-01 测试设计预审与纸面反例核验报告](https://github.com/jz1981-coder/1/blob/l0-v-interface-blindtest/%E9%A2%84%E5%AE%A1%E6%8A%A5/BT-AB-01_%E6%B5%8B%E8%AF%95%E8%AE%BE%E8%AE%A1%E9%A2%84%E5%AE%A1%E4%B8%8E%E7%BA%B8%E9%9D%A2%E5%8F%8D%E4%BE%8B%E6%A0%B8%E9%AA%8C.md)
