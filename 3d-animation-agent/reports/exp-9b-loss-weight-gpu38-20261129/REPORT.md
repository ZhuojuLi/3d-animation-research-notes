# 9B 有界样本 Loss 加权 Mini-A/B：Raw-U 对照未显示收益

> 公开整理版 · 2026-11-29。保留实验设置、分母、配对审计与结论边界；环境路径已泛化，原始轨迹、运行日志、训练数据和模型权重未发布。发布范围见 [整理说明](../../../PROVENANCE.md)。

- **实验日期**：2026-11-29
- **状态**：已完成训练、NLL 与真实任务配对评测
- **实验类型**：单种子、`Qwen3.5-9B`、LoRA、`64K` 小样本短期降级验证
- **机器可读结果**：[result.json](result.json)

## 1. 结论

**本次实验没有证明有界样本 Loss 加权有效，不支持将其作为已验证改进直接推广到 27B。**

- Raw-U 与 Bounded 两臂均完成 `12/12` 次有效更新，逐步输入、监督 token、图片、packed samples、microbatch 与学习率完全一致。
- 在同一组 10 条无加权验证轨迹上，Bounded 相对 Raw-U 的整体 NLL 为 **`+0.0014`**（越低越好），即略微变差而非改善。
- 在同一组 12 个真实任务上，Raw-U 为 **交付 `0/12`、技术通过 `0/12`**；Bounded 为 **交付 `1/12`、技术通过 `0/12`**。
- Bounded 唯一交付的 `v2-looksay-build` 仍因 `page.waitForFunction: Timeout 30000ms exceeded` 未通过浏览器就绪检查，不能记为成功。
- 这是单种子、小样本、12 步 LoRA 筛选；结果不能证明该方法无效，也不能外推为 27B 全参训练或视觉质量结论。

## 2. 实验设计与配对控制

### 2.1 对照臂

- **Raw-U**：保留原始轨迹及已有角色级 `loss_scale`，不增加样本级权重。
- **Bounded**：对可训练 assistant 消息乘以有界样本权重。设样本监督 token 数为 $U_i$，归一化前权重为：

$$
w_i^0=\operatorname{clip}\left(\left(\frac{65536}{\max(U_i,2048)}\right)^{1/4},0.55,2.55\right)
$$

再按监督 token 数归一化：

$$
w_i=\frac{w_i^0}{\sum_j U_jw_j^0/\sum_j U_j},\qquad E_U[w]=1
$$

两臂仅样本级权重不同。模板自动添加的 EOS/suffix 固定权重 `1.0`，审计中单独计为 `framework_suffix_unscaled`，不是权重改写失败。

### 2.2 数据

- 来源：`${SHARED_DATA}/3d-animation-reports/exp-9b-no-oneshot-20261126/`（本地附件未发布）。
- 原始数据 `571` 条，其中 `413` 条满足 `≤64K` 且有有效监督。
- 按长度分层、固定随机种子选取 `256` 条，共 `5,096,316` 个监督 token。
- 验证集 `10` 条，所有可训练消息统一 `loss_scale=1.0`，避免加权验证 loss 造成口径偏移。
- 两臂输入 IDs、labels 与图片保持一致；训练期间逐步 `input_tokens`、`supervised_tokens`、`packed_samples`、`total_microbatches` 与 LR 也完全一致。

### 2.3 训练配置

| 配置 | 值 |
| --- | --- |
| 基座 | `${MODEL_ROOT}/Qwen3.5-9B` |
| 框架 | `ms-swift 4.5.2 Megatron` |
| 调参方式 | LoRA，`rank=64`、`alpha=128`、`dropout=0.05`、`all-linear` |
| 视觉模块 | `freeze_vit=true`、`freeze_aligner=true` |
| 序列与 packing | `max_length=packing_length=65536` |
| 批量 | `global_batch_size=8`、`micro_batch_size=1` |
| 优化 | 峰值 LR `8e-5`、最小 LR `1e-6`、warmup `1` step |
| 步数与种子 | `12` steps；`seed=data_seed=42` |

12 步只是短期筛选，并非对 256 条数据完成一个 epoch。两臂训练退出码均为 `0`，所有更新均 `applied=true`，loss 与 `grad_norm` 均为有限值，合并 checkpoint 与权重索引已核验。

| 训练臂 | 最终训练 loss | 峰值预留显存 |
| --- | ---: | ---: |
| Raw-U | `0.671586` | `55.992 GiB` |
| Bounded | `0.660965` | `55.992 GiB` |

训练 loss 使用不同的样本权重，不能把上述终值差直接解释为泛化收益。

## 3. 同一验证集 NLL

Base、Raw-U、Bounded 使用同一组 10 条无加权验证轨迹，共 `227,300` 个计分 token。图片以确定性文本占位参与计分，因此该指标不是端到端视觉质量评测。

| 模型 | 全部 NLL ↓ | `≤32K` NLL ↓ | `>32K` NLL ↓ |
| --- | ---: | ---: | ---: |
| Base | `1.0374` | `1.1780` | `1.0243` |
| Raw-U | **`0.9331`** | **`1.0121`** | **`0.9257`** |
| Bounded | `0.9345` | `1.0125` | `0.9272` |
| Bounded − Raw-U | `+0.0014` | `+0.0004` | `+0.0015` |

两臂相对 Base 的 NLL 均下降，但 Bounded 在全部、短段与长段口径都没有优于 Raw-U。差异很小，且没有多种子置信区间，不能据此宣称任一有界加权方案稳定退步；能确认的只是**本次短验未显示收益**。

## 4. 真实任务端到端评测

两臂使用同一组 12 题：6 个从零生成、3 个修复、3 个局部编辑。每题超时预算 `900s`，`max_output_tokens=8192`，压缩窗口 `40000`，工具结果上限 `4096` token，并发 `4`。

| 模型 | 真实任务交付 | 技术通过 | 配对技术通过结果 |
| --- | ---: | ---: | --- |
| Base | 未测 | 未测 | 未测 |
| Raw-U | `0/12` | `0/12` | 两臂共同失败 `12/12` |
| Bounded | `1/12` | `0/12` | Raw-only / Bounded-only 通过均为 `0` |

技术通过的配对精确检验 `p=1.0`。`1/12` 交付与 `0/12` 交付的差异不是技术通过率提升，更不是视觉质量提升。

## 5. GPU 使用与释放

实验节点为本地记录中的 `gpu38`（`8×H800`）。预检后仅使用 GPU `0/3/5/6`：Raw-U 在 GPU0、Bounded 在 GPU3 训练，Base/Bounded/Raw-U 的 NLL 分别使用 GPU5/GPU5/GPU6。GPU1 因预检异常升温被排除，GPU `2/4/7` 按既有散热故障记录排除。

实验结束后，所用 GPU 均为 `0 MiB`；实验容器、模型服务和 SSH 隧道均已关闭。原始运行记录与释放凭据保留在本地，未随公开笔记上传。

## 6. 复现材料与下一步边界

本地脚本（未发布完整工程源码）：

- `scripts/exp_9b_loss_weight_20261129/build_data.py`
- `scripts/exp_9b_loss_weight_20261129/launch_gpu38.sh`
- `scripts/exp_9b_loss_weight_20261129/serve_eval.sh`
- `scripts/exp_9b_loss_weight_20261129/run_e2e.sh`
- `scripts/exp_9b_loss_weight_20261129/eval_nll.py`
- `scripts/exp_9b_loss_weight_20261129/summarize_results.py`

离线单测命令为 `python3 -m pytest -q tests/test_exp_9b_loss_weight.py`，结果 **`7 passed`**。完整本地产物位于 `${SHARED_DATA}/3d-agent-sft/exp-9b-loss-weight-gpu38-20261129/`，公开仓库只保留本报告与统计汇总 [result.json](result.json)。

若继续验证，应先扩大训练样本与优化步数、增加随机种子，并保持 Raw-U 严格配对和相同真实任务评测；不能将本次结果包装成已验证改进后直接放量到 27B。
