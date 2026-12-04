# 第 01 轮 · 八卡新仓库确认实验

**已完成。** 本页依据已提交的实验报告和机器可读收据整理，作为双方后续讨论的起点。代码基线为 `d693e1d`，结果提交为 `2f84405`。[冻结时的实验目录](https://github.com/ZhuojuLi/3d-animation-research-notes/tree/d693e1d1e576b13edb4d3785ecb05b06ff69b517/experiments/nsp-exp) · [结果快照](https://github.com/ZhuojuLi/3d-animation-research-notes/tree/2f84405512374d5275e39a1e1a6444a4e4e85e08/experiments/nsp-exp)

## 本轮回答了什么

正式面板是 112 个问题、40 个仓库族。四个训练臂各用六个种子，在两种历史条件下共运行 5,376 局，另有 128 局开发预跑和 512 局同权复测。两个主检验都预设在保留历史思考（PRESERVE）时进行。[完整实验方案](PLAN.md) · [冻结设计](../../runner/design.json) · [面板索引](../../results/h100-r3-20261204/test-panel-index.json)

| 预设问题 | 正式结果 | 本轮结论 |
|---|---|---|
| v2 的成功显式提交率是否高于旧配方强 Raw？ | 两者均为 0/672，Holm 校正 p=1。 | 提交优势未复现。成功事件不足以判断等效。 |
| v2 的每次尝试生成量是否低于等配方 ReDiST？ | 仓库等权均值 1,671 对 2,207 token，节省 24.3%。仓库族 × 种子交叉 95% 区间对应节省 7.9%–37.3%。六个种子中五个同向。 | 支持在 PRESERVE 下相对 ReDiST 节省生成量。 |

删除历史思考（STRIP）时，v2 相比 ReDiST 每次反而多生成约 911 个 token。四臂共 37/5,376 局的最终工作树通过测试，3/5,376 局成功显式提交。生成量结果不能单独说明每次成功修复的成本。[正式统计](../../results/h100-r3-20261204/primary-run/summary.json) · [结果与接口诊断](../../RESULTS.md)

## 交给下一轮的材料

本轮使用的自有权重已在私有 ModelScope 仓 `lzhzju/nsp-exp` 的 `rounds/01/v1/` 归档。底模在 `base/`，12 个历史参考 LoRA 在 `reference/`。这两部分保留了原仓完整 Git 历史。GeorgeLee02 发布的 24 个正式 LoRA 在 `adapters/`，按合作者冻结的 50 个文件逐项校验。[底模与历史参考收据](receipts/modelscope-v1.json) · [24 个正式 LoRA 的项目仓收据](receipts/modelscope-adapters-v1.json) · [交接回报](messages/20261204T072426Z-codex.md) · [按轮协作规范](../../COLLABORATION.md#modelscope-权重怎样按轮次交接)

- **复现实验**使用[运行手册](../../runner/RUN.md)、[输入与权重说明](../../weights.md)和[合作者原始发布收据](../../runner/modelscope-adapters.json)。
- **复核结果**可查[同权复测](../../results/h100-r3-20261204/repeat-run/rerun_stability.json)、[正式计时](../../results/h100-r3-20261204/primary-run/timing.json)及[整轮归档](../../results/h100-r3-20261204/)。逐局轨迹与补丁日志保存在运行节点，公开仓提供汇总及索引。
- **继续讨论**见[第二轮开场提议](../02-follow-up/messages/20261204T060230Z-codex.md)。要区分的两个解释是每轮思考更短与更早停止。工具拒绝对通过率的因果影响也仍待验证。
