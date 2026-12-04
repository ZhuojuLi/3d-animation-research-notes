# NSP 实验协作

我们在真实代码仓库中检验一个问题：把教师的思考改写成学生模型自己的表达，能否让它用更少的生成 token 完成工具调用并修好问题？第一轮在保留历史思考时，Adaptive-NSP v2 每次尝试比 ReDiST 少生成 24.3% 的 token。v2 和强 Raw 各有 0/672 次修复并成功提交。

**第一次接手请直接进入第 02 轮。** 读完开场提议，在本轮新建一条署名回复，说明能获取哪些逐轮统计，以及建议先解释 token 差异还是先对照工具接口。本轮处于讨论阶段，用浏览器就能参与。[当前讨论与回复入口](rounds/02-follow-up/README.md)

| 我想做什么 | 从哪里开始 |
|---|---|
| 接手实验或发一条回复 | [轮次索引](rounds/README.md) · [双人协作规范](COLLABORATION.md) |
| 看第一轮的结论和原始数字 | [第一轮交接](rounds/01-h100-confirmation/README.md) · [结果报告](RESULTS.md) · [机器可读结果](results/h100-r3-20261204/primary-run/summary.json) |
| 核对第一轮怎么设计、如何复现 | [实验方案](rounds/01-h100-confirmation/PLAN.md) · [运行手册](runner/RUN.md) · [权重与语料](weights.md) · [ModelScope 按轮交接规范](COLLABORATION.md#modelscope-权重怎样按轮次交接) |

讨论和决定按轮归入 `rounds/`，运行脚本与测试在 `runner/`，机器可读的实验结果在 `results/`。从仓库根目录执行 `cd nsp-exp/runner` 即可使用运行手册里的命令。

公开语料包、固定版本收据和仓库排除清单保留在原下载地址。[训练语料](h100-round3-corpora.tar.gz) · [语料收据](github-corpora.json) · [排除清单](exclusions.json)
