# 共同验证 Agent Core

欢迎中英文讨论。反例、零结果、失败复现和改进建议同样有价值。先开 Issue 描述目标。修改工具时附最小复现、预期和测试命令。

## 三种参与方式

1. **独立复算**。下载仓库，离线运行评分，指出题面可能允许的另一答案。请给出题号、适用条件和可核查的计算。
2. **换宿主复测**。保留同一宿主的 A、B 配对，披露模型和版本、预算、隔离证据、失败数、原始分母及逐题翻转。复用已公开的题只算重放。需要新证据时先封存未公开题的摘要和判据，结束后再发表去标识的题面与答案。
3. **提供反例**。描述何时加入协议反而干扰决策，给出保留旧做法的条件。协议修订另起版本，原冻结文件保留。

## 合并前

- 仅提交自己可按 MIT 授权的原创内容。使用合成案例，不附真实客户材料、私有记录、系统消息、凭证、设备路径或个人会话标识。
- 实验只需要简短可核验依据。不要提交私密推理过程。公开 issue 的内容可能被检索和长期保存。
- 冻结数据有错也保留，另交勘误和敏感性分析。用新的题集验证修订，避免把调试成功算成泛化。
- 运行 `python -B -m unittest -v` 并说明使用的操作系统和 Python 版本。涉及单次模型输出时给出可重现的输入与评分规则。

English contributions are welcome. Report negative and unchanged outcomes too. Use synthetic examples only. Keep frozen artifacts immutable, publish corrections separately, and use new held-out cases to evaluate a change. Please include the exact revision, host, paired outcomes and budget. Contributions are under MIT.
