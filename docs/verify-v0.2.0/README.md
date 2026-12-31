# CAC-Lab · v0.2.0 跨机器复验

2026-12-31 · 第一台机器复验通过，第二台机器待执行。

## 已取得的证据

- 本机从 [GitHub Release](https://github.com/SultanSah/ceruleon-agent-core/releases/tag/v0.2.0) 下载命名附件，119998 字节。与提交 1528b739aab9271f69a68632f9caede9ee4d0c6b 对应标签的 git archive ZIP 摘要相同。
- Windows、Python 3.13.14，临时目录解压，工作台 12/12、研究工具 9/9，见 [JSON 回执](result.json)。错误输入返回 1，未解压、未运行测试。没有访问个人主库。研究工具回归不计作新模型实测。

## 独立复验步骤

下载 [指定 ZIP](https://github.com/SultanSah/ceruleon-agent-core/releases/download/v0.2.0/CERULEON-Agent-Core-v0.2.0.zip)，请勿选择自动生成的 Source code。Python 3.10+，在空目录执行，核对第一条输出后再继续。

~~~text
python -c "import hashlib,pathlib; print(hashlib.sha256(pathlib.Path('CERULEON-Agent-Core-v0.2.0.zip').read_bytes()).hexdigest())"
python -m zipfile -e CERULEON-Agent-Core-v0.2.0.zip .
cd CERULEON-Agent-Core-v0.2.0
python -V
python -B -X utf8 studio/test_studio.py
python -B -X utf8 -m unittest test_analysis test_study
~~~

预期 SHA-256 为 ca516705f32a585a4ade9a3e352a2d6ae993c7d81ef2d90cbdd912fbd06f663c。不同则停止并报告文件名、大小、摘要。若环境禁止本地回环监听，保留受阻项，不能登记为通过。

持有 [verify.py](verify.py) 时也可直接执行 python verify.py CERULEON-Agent-Core-v0.2.0.zip。脚本校验后自动在临时目录运行两组测试。

回传系统类型、Python 版本、摘要、两组实跑数量及结果。失败时附脱敏后的首条错误。只有独立环境回执和两组测试全部匹配，才能登记第二台机器复验通过。跨宿主判断质量仍需另行设计未见任务。
