# CERULEON Agent Core

**面对新证据，智能体什么时候该改主意？**

一个可单独使用的中文决策协议和一套可复算的四组对照实验。项目研究智能体在什么条件下会纠正错误、抵抗干扰、承认信息不足，以及为这些行为付出的成本。无需安装技能库。

[决策协议](protocol/core.md) · [理论与边界](docs/theory.md) · [实验设计](study/PREREG.md) · [研究报告](REPORT.md) · [参与研究](CONTRIBUTING.md)

## 独立工作台 v0.2.0

使用 Python 3.10 及以上版本，在仓库根目录运行 `python -B -X utf8 studio/server.py --open`，或在 Windows 双击[启动文件](启动AgentCore.cmd)。工作台独立运行，数据库保留在本机用户目录。首次可从样片演练进入，按顺序确认原则、锁定验收标准、记录最小试验，并用五题留出集复核。

[工作台手册](工作台手册.md) · [应用源码](studio/) · [应用测试](studio/test_studio.py) · [发布包复验](docs/verify-v0.2.0/)

工作台与下方 CAC-E01 分开版本化。新增交互不改变首轮研究协议、题目和评测结果。

## 首轮结果

20 个情境，80 份答卷。无技能库的 B 组通过 20/20，基线 A 组为 19/20。唯一差异来自一处有歧义的初答。移除该题后四组都为 19/19。B 的总令牌增加 6.08%。协议能独立运行，判断质量的稳定增益仍待验证。

下载仓库并解压，双击 [report.html](report.html) 可离线切换题目和证据阶段。也可直接查阅 [逐题表](results/observations.csv) 和 [匿名答卷](results/blinded.json)。

```sh
git clone https://github.com/SultanSah/ceruleon-agent-core.git
cd ceruleon-agent-core
python -B evaluate.py
python -B analyze.py
python -B -m unittest -v
```

上述 Python 命令离线复算，不调用大模型。`python -B render.py` 可从本地记录重建交互页。

## 先试一个问题

> 甲乙两台设备跑同一份 100 例测试，分别通过 92 例和 90 例。交付要求至少 84 例在两台设备上都通过。团队后来找到了一个两端都失败的用例。现在能签字了吗？

第一次最多有 18 例在至少一端失败，双端通过保底 82 例。新材料把下限提高到了 83 例。84 例仍有可能，签字还要逐例对应。数字变了，行动仍需等待更多证据。

## 独立使用

把 [core.md](protocol/core.md) 的正文与自己的任务放进一个新会话，给出真实约束和可用证据。三个小节也能单独使用。斜杠名称是便于引用的章节名，宿主无需注册命令。

| 入口 | 要解决的问题 | 可复核的产物 |
| --- | --- | --- |
| 定原则 | 两个选项冲突时如何取舍 | 一条有范围和例外条件的原则 |
| 定标准 | 何时才算改善 | 基线、目标、代价上限、停止线 |
| 做实证 | 哪条新证据会改变决定 | 最小验证、反例、改变或保留的依据 |

想在不同工具间交接时可用 [JSON 示例](protocol/example.json) 和 [架构与接入说明](docs/architecture.md)。只带决策所需的事实，保留旧版。每次修改都应该能回答何时推翻它。

## 研究设计

CAC-E01 使用五个领域的 20 个合成情境。A 直接作答，B 添加协议，C 添加领域卡，D 同时添加两者。主比较为同一题上的 B 减 A。C、D 的领域卡固定，所有组都关闭外部检索。

运行 `python -B -m unittest -v` 检验冻结文件与分组，Python 3.10+，只用标准库。见 [复现实验](docs/replication.md)。模型推理与离线复算分开。

## 参与

[提交反例](https://github.com/SultanSah/ceruleon-agent-core/issues/new/choose) · [复算、换宿主或设计新题](CONTRIBUTING.md) · [MIT 许可](LICENSE)

**English** · A standalone decision protocol and a paired 2×2 pilot. Does a short decision protocol help a model respond appropriately to new evidence without a skill library? We welcome replications, counterexamples and null results. The original stimuli are in Chinese. Translations constitute a new experimental condition.

## Ceruleon Agent Core 联合实验室（CAC-Lab）

蔚蓝量子星投资控股集团与深圳浑沌数字化实验室科技有限公司（CDL）共同发起 Ceruleon Agent Core 联合实验室（CAC-Lab），联合推进本项目。

CDL 是蔚蓝量子星投资控股集团的控股子公司，也是集团旗下的新型研发机构。
