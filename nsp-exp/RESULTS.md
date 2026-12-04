# Adaptive-NSP v2 8×H100 确认实验实测结果与诊断（2026-12-04）

本报告记录 [实验方案](rounds/01-h100-confirmation/PLAN.md)（`design.json` ID `adaptive-nsp-v2-live-shared-turn0-r3-20261204`，代码基线提交 `d693e1d`）在 8 × NVIDIA H100 80 GB 节点上的完整远端执行结果、预注册统计检验、同权复测稳定性及开发/正式接口诊断。全部脚本与 `design.json` 在本次执行中保持原样未改动。

---

## 1. 一句话总结

- **预注册主检验一（PRESERVE 成功显式提交率：`v2_projection` vs `legacy_raw`）**：**未支持**（`diff_pp = 0.00 pp`，`p_holm_two = 1.0`，两臂在 112 题 × 6 种子 = 672 局 PRESERVE 中成功显式提交均为 `0/672`；工作树通过率 `v2_projection` `4/672` vs `legacy_raw` `0/672`，有效修改局数 `47` vs `4`）。
- **预注册主检验二（PRESERVE 每局平均生成 token：`v2_projection` vs `redist_projection`）**：**显著支持**（`diff_tokens = -535.96`，仓库等权均值 `1,670.85` vs `2,206.82`，**成本比 `0.7571`**，双侧 Holm 校正 **`p_holm_two = 1.00e-5`**，200,000 次符号翻转中 `0` 次极端值；仓库族 × 种子交叉 95% CI 为 `[-868.98, -166.36]` tokens、比值 `[0.6272, 0.9212]`；6 个配对种子中 5 个节省，且未伴随工作树通过率或有效编辑数下降）。
- **范围与瓶颈说明**：遵循预注册 [实验方案](rounds/01-h100-confirmation/PLAN.md) 的可推广范围披露要求，本次在真实多文件 SWE-bench-Live 仓库上四臂绝对工作树通过率均处于 `0.00%–1.05%` 极低区间。对全部 `dev`（128 局）和 `primary`（5,376 局）轨迹的逐轮诊断显示，核心瓶颈在于 `inspection_files.py` 严格拒绝了模型常用的 `find ... | grep -i / | head / | xargs grep` 与 `rg --type` 管道（PRESERVE 下四臂有 **41.7%–54.4%** 的工具调用被容器拒绝），叠加 `temperature=0.0` 贪心解码与 `max_tool_calls=8` 上限，导致绝大多数局在耗尽 8 步调用前未能进入有效编辑或显式 `submit`。

---

## 2. 执行配置、面板构建与资源耗时

| 维度 | 实测配置与核验状态 | 对应收据 |
|---|---|---|
| 底模 | `Qwen/Qwen3-8B` BF16（12 个权重与 tokenizer 文件逐一 SHA-256 核验通过） | [modelscope-base.json](runner/modelscope-base.json) |
| 24 个新训 LoRA | 4 臂 × 6 种子（`42, 123, 777, 2027, 4099, 8191`），`weights.py check --complete` 24/24 通过；已发布至私有仓 `GeorgeLee02/nsp-h100-r3-qwen3-8b-confirmation-lora` 固定提交 `00fdafdb94dbbeb640655df35abda7e851788389`（50 文件 SHA-256 远端核验通过） | [modelscope-adapters.json](runner/modelscope-adapters.json) · [24 份训练收据](results/h100-r3-20261204/training-receipts/) |
| 推理服务 | `vLLM 0.19.1`，8 × H100 80 GB 独立副本，全部加载 `Qwen3-8B` + 24 个 LoRA 别名 | — |
| 官方数据集与判题器 | `SWE-bench-Live/SWE-bench-Live` `test` 划分（`babb27e45e072219195db7a744bbf0d3c1a36e56`，1,000 题）+ `microsoft/SWE-bench-Live`（`9b4b11c5d77365107e91bc19d7a3aebbe8da76b7`） | [official.jsonl.source.json](results/h100-r3-20261204/official.jsonl.source.json) |
| 洁净面板构建 | 按 `exclusions.json` 剔除 124 个历史仓库族、合并更名仓库（`meta-llama/llama-stack` → `llamastack/llama-stack`）、剔除安全/CI/文档/维护/近重复与 `uv run` 在线重建套件，并在统一设施门槛下筛选通过 `LiveRepository` 洁净工作树检查与官方金标/空操作检查（`<= 240s`）的 122 题 / 48 个新仓库族 → 固定 **`dev` 8 题（8 族）** + **`primary` 112 题（40 族）** + **`repeat` 32 题** | [dev.json](results/h100-r3-20261204/dev.json) · [test-panel-index.json](results/h100-r3-20261204/test-panel-index.json) |
| 官方双预检 | `preflight-dev`：8/8 金标通过、0/8 空操作通过，且目标节点 `test_target_docker_fork` `OK`（2.90s）；`preflight-all`：120/120 金标通过、0/120 空操作通过（17.0 分钟） | [preflight-dev-verified.json](results/h100-r3-20261204/preflight-dev-verified.json) · [preflight-all-verified.json](results/h100-r3-20261204/preflight-all-verified.json) |

### 各阶段实测耗时（独占 8 × H100 节点，0 基础设施错误）

| 阶段 | 规模 | 墙钟耗时 | 节点卡时（GPU-h） | 计时文件 |
|---|---|---:|---:|---|
| 24 个 LoRA 重训与校验 | 4 臂 × 6 种子 | `25.3 分钟` | `3.37` | — |
| `dev` rollout + 官方判题 + 校准 | 8 题 / 128 局（64 对） | `10.8 分钟`（rollout `2.2m` + 判题 `8.6m`） | `1.45`（`88.53 局/卡时`） | [dev-run/timing.json](results/h100-r3-20261204/dev-run/timing.json) · [capacity.json](results/h100-r3-20261204/capacity.json) |
| `preflight-all` 全量预检 | 120 题（金标 + 空操作） | `17.0 分钟`（32 并发） | `2.27` | [preflight-all-verified.json](results/h100-r3-20261204/preflight-all-verified.json) |
| **`primary` 主确认运行 + 判题 + 审计** | **112 题 / 40 族 / 5,376 局（2,688 对）** | **`175.9 分钟`**（rollout `55.9m` + 判题 `119.9m`） | **`23.45`** | [primary-run/timing.json](results/h100-r3-20261204/primary-run/timing.json) |
| **`repeat` 同权复测 + 判题 + 对比** | **32 题 / 512 局（256 对）** | **`24.3 分钟`**（rollout `8.0m` + 判题 `16.3m`） | **`3.24`** | [repeat-run/timing.json](results/h100-r3-20261204/repeat-run/timing.json) |
| **合计（不含镜像拉取与服务启动）** | **24 LoRA + 6,016 局** | **`~4.2 小时`** | **`~33.8 GPU-h`** | 远低于 48 小时 / 384 GPU-h 预算 |

---

## 3. 预注册主检验结果（`primary`，112 题 / 40 仓库族 / 5,376 局）

数据来源：[primary-run/summary.json](results/h100-r3-20261204/primary-run/summary.json)（`manifest_sha256 = dc9655314f85ea455685f93c556117f9e55e0f2f53423e0a40963e1c8dd54d75`）。

### 3.1 两项预注册 PRESERVE 主检验（双侧符号翻转，共同 Holm 校正）

1. **`preserve_successful_submit_vs_legacy_raw`**（`v2_projection` − `legacy_raw`，预设方向 `> 0 pp`）
   - `diff_pp = 0.0`，`method = exact_zero_observed`，`p_unadjusted = 1.0`，**`p_holm_two = 1.0`**，**`supports_direction = false`**
   - 逐种子差（`42, 123, 777, 2027, 4099, 8191`）：`[0.0, 0.0, 0.0, 0.0, 0.0, 0.0]` pp
   - 仓库族 95% CI：`[0.0, 0.0]` pp；仓库族 × 种子交叉 95% CI：`[0.0, 0.0]` pp
2. **`preserve_generated_tokens_vs_redist`**（`v2_projection` − `redist_projection`，预设方向 `< 0`）
   - **`diff_tokens = -535.9635`**，**`token_ratio = 0.757133`**
   - `method = monte_carlo_plus_one`（`200,000` 次 PCG64 符号翻转，`extreme_draws = 0`），`p_unadjusted = 5.00e-6`，**`p_holm_two = 1.00e-5`**，**`supports_direction = true`**
   - 逐种子 token 差（`42, 123, 777, 2027, 4099, 8191`）：`[-132.25, -778.73, -648.98, -719.19, -977.21, +40.56]`
   - 逐种子成本比：`[0.9421, 0.6405, 0.7026, 0.6366, 0.6137, 1.0193]`
   - 仓库族 95% CI：`[-699.64, -368.99]` tokens；仓库族 × 种子交叉 95% CI：**`[-868.98, -166.36]` tokens**，交叉比值 95% CI：**`[0.6272, 0.9212]`**

### 3.2 四臂分历史完整表现（每臂每历史 672 局）

| 历史 | 训练臂 | 工作树通过（仓库等权） | 成功显式提交（仓库等权） | 显式 `submit` 次数 | 修好未交局数 | 有效查看局数 | 有效修改局数 | 仓库等权生成 token（原始均值） | 平均工具调用 | 严格协议率 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| PRESERVE | `v2_projection` | `4/672` (`0.38%`) | `0/672` (`0.00%`) | `3` | `4` | `610` | `47` | `1,670.85` (`1,669.40`) | `7.43` | `98.6%` |
| PRESERVE | `raw_teacher` | `6/672` (`0.28%`) | `0/672` (`0.00%`) | `2` | `6` | `643` | `36` | `623.51` (`633.30`) | `7.58` | `98.9%` |
| PRESERVE | `redist_projection` | `1/672` (`0.05%`) | `0/672` (`0.00%`) | `0` | `1` | `534` | `11` | `2,206.82` (`2,160.49`) | `7.74` | `99.5%` |
| PRESERVE | `legacy_raw` | `0/672` (`0.00%`) | `0/672` (`0.00%`) | `0` | `0` | `636` | `4` | `739.37` (`746.13`) | `6.83` | `97.2%` |
| STRIP | `v2_projection` | `7/672` (`1.05%`) | `2/672` (`0.83%`) | `18` | `5` | `617` | `87` | `3,514.18` (`3,485.12`) | `6.82` | `96.5%` |
| STRIP | `raw_teacher` | `5/672` (`0.38%`) | `0/672` (`0.00%`) | `0` | `5` | `646` | `27` | `631.38` (`639.20`) | `7.11` | `97.3%` |
| STRIP | `redist_projection` | `8/672` (`0.69%`) | `0/672` (`0.00%`) | `46` | `8` | `569` | `135` | `2,603.57` (`2,564.88`) | `6.91` | `96.7%` |
| STRIP | `legacy_raw` | `6/672` (`0.75%`) | `1/672` (`0.21%`) | `3` | `5` | `632` | `69` | `1,995.33` (`2,086.52`) | `4.31` | `84.4%` |

- **修好未交原因（`solved_without_submit_stops`）**：PRESERVE 下全部 11 局工作树通过均未显式提交，其中 **10/11** 止于 `tool_cap_reached`（`raw_teacher` 6/6、`redist_projection` 1/1、`v2_projection` 3/4），另 1 局为 `parse_stop:duplicate_or_unknown_argument`。
- **次级历史交互（`(v2 PRESERVE − 对照 PRESERVE) − (v2 STRIP − 对照 STRIP)`）**：
  - 工作树通过率与成功提交率的 6 项历史交互均不显著（`p_unadjusted ∈ [0.781, 1.0]`）；
  - 生成 token 的 3 项历史交互均显著为负：`v2` vs `raw_teacher` `-1,835.47`（`p = 5.00e-6`）、`v2` vs `redist_projection` `-1,446.58`（`p = 5.00e-6`）、`v2` vs `legacy_raw` `-587.37`（`p = 9.50e-5`），主要由 `v2_projection` 在 STRIP 模式下 token 显著上升（`3,514.18` vs PRESERVE `1,670.85`）驱动。

---

## 4. 开发诊断与工具接口瓶颈分析

### 4.1 `dev` 面板接口诊断（[dev-run/summary.json](results/h100-r3-20261204/dev-run/summary.json)，8 题 × 2 种子）

| 臂 | 共享首轮数 | 首轮接受 | 首轮被拒（占比） | 首轮有效查看（占比） | PRESERVE 有效编辑 | STRIP 有效编辑 | `dev` 官方通过 |
|---|---:|---:|---:|---:|---:|---:|---:|
| `v2_projection` | 16 | 11 | 4 (`25.0%`) | 11 (`68.75%`) | `0/16` | `1/16` | `0/32` |
| `redist_projection` | 16 | 13 | 3 (`18.75%`) | 12 (`75.00%`) | `1/16` | `5/16` | `0/32` |
| `raw_teacher` | 16 | 16 | 0 (`0.0%`) | 16 (`100.0%`) | `2/16` | `0/16` | `0/32` |
| `legacy_raw` | 16 | 15 | 0 (`0.0%`) | 14 (`87.50%`) | `0/16` | `0/16` | `0/32` |

### 4.2 `primary` 全量 5,376 局工具拒绝统计（逐轮轨迹汇总）

| 历史 | 臂 | 被拒工具调用 / 总工具调用（拒绝率） | 其中 `find` 语法被拒（占被拒比例） | 止于 `tool_cap_reached` 局数 |
|---|---|---:|---:|---:|
| PRESERVE | `v2_projection` | `2,716 / 4,990` (**`54.4%`**) | `1,571` (`57.8%`) | `599 / 672` (`89.1%`) |
| PRESERVE | `redist_projection` | `2,720 / 5,203` (**`52.3%`**) | `1,306` (`48.0%`) | `646 / 672` (`96.1%`) |
| PRESERVE | `legacy_raw` | `2,182 / 4,589` (**`47.5%`**) | `1,119` (`51.3%`) | `542 / 672` (`80.7%`) |
| PRESERVE | `raw_teacher` | `2,124 / 5,091` (**`41.7%`**) | `981` (`46.2%`) | `615 / 672` (`91.5%`) |
| STRIP | `v2_projection` | `2,339 / 4,583` (`51.0%`) | `1,131` (`48.4%`) | `488 / 672` (`72.6%`) |
| STRIP | `redist_projection` | `2,100 / 4,641` (`45.2%`) | `459` (`21.9%`) | `464 / 672` (`69.0%`) |
| STRIP | `raw_teacher` | `2,060 / 4,776` (`43.1%`) | `1,333` (`64.7%`) | `542 / 672` (`80.7%`) |
| STRIP | `legacy_raw` | `940 / 2,895` (`32.5%`) | `292` (`31.1%`) | `134 / 672` (`19.9%`) |

**根因定位**：训练语料（68 条轨迹）中教师频繁使用带过滤/截断管道的只读探索命令（如 `find ... -name "*.py" | grep -v "__pycache__" | grep -i ... | head -n 20`、`find ... | xargs grep -l ...`、`rg "..." --type python`、`cat FILE | grep -A ...`），但 `inspection_files.py` 仅放行极窄子集（`find PATH -type f [-name PAT] [| grep -v __pycache__] [| sort]`），其余全部返回 `Tool error: Unsupported find options` 或 `unsupported operation`。在贪心解码下，模型容易对同一条被拒命令连续重试直至触发 8 步工具上限。本次为严格保留 `d693e1d` 预注册口径未修改 `inspection_files.py`；后续若基于本批已训好的 24 个 LoRA 做放宽工具解析器的二期验证，可直接对照本基线。

---

## 5. 同权复测稳定性（`repeat`，32 题 × 4 臂 × 2 种子 × 2 历史 = 512 局）

数据来源：[repeat-run/rerun_stability.json](results/h100-r3-20261204/repeat-run/rerun_stability.json) 与 [repeat-run/summary.json](results/h100-r3-20261204/repeat-run/summary.json)。

- 512 局独立干净重跑中，共发生 **`6 / 512`（`1.17%`）次工作树通过翻转**与 **`2 / 512`（`0.39%`）次成功显式提交翻转**：
  - `legacy_raw`：PRESERVE 0 翻转（s42/s2027）；STRIP s42 工作树 `0→1` 1 次（同时成功提交 `0→1` 1 次），s2027 0 翻转；
  - `raw_teacher`：PRESERVE s42 工作树 `0→1` 1 次，其余 3 格均 0 翻转；成功提交全部 0 翻转；
  - `redist_projection`：全部 4 格工作树与成功提交均 **0 翻转**；
  - `v2_projection`：PRESERVE s42 工作树 `0→1` 1 次、s2027 工作树 `1→0` 1 次（成功提交均 0 翻转）；STRIP s42 工作树 `0→1` 1 次（同时成功提交 `0→1` 1 次）、s2027 工作树 `0→1` 1 次。

---

## 6. 归档清单与校验和

以下机器可读收据与汇总文件已随本仓库归档；完整含第三方题面原文的 `test.json`（原始 SHA-256 `dc9655314f85ea455685f93c556117f9e55e0f2f53423e0a40963e1c8dd54d75`，其中 `pypa__twine-1240` 原题面含示例 PyPI token 字符串）、大体积原始逐局轨迹（`episodes/`）、官方判题容器日志（`grades/`）与 `official.jsonl` 保留于 `${SHARED_DATA}`（本地附件未发布，遵循 [PROVENANCE.md](../PROVENANCE.md)）；公开仓改为收录去题面原文的 [test-panel-index.json](results/h100-r3-20261204/test-panel-index.json)（保留全部题目 ID、仓库族、提交 SHA、固定镜像摘要、`repeat_ids`、逐题题面 SHA-256 及原始 `test.json` SHA-256）。

| 文件 | SHA-256 |
|---|---|
| [modelscope-adapters.json](runner/modelscope-adapters.json) | `b314690ad6f4b7824492119ae789fd12682fabf4e051b39b9edef64bfdfe7c2d` |
| [results/h100-r3-20261204/dev.json](results/h100-r3-20261204/dev.json) | `3db75a0b073ff27d305b44b6a83b87d8d8000c4e74af81df65c528571b905466` |
| [results/h100-r3-20261204/capacity.json](results/h100-r3-20261204/capacity.json) | `1b3590cde305c0aecc28a557617ca73c54ef97fc2d6b5b8dd23913f473d8f305` |
| [results/h100-r3-20261204/test-panel-index.json](results/h100-r3-20261204/test-panel-index.json) | `a4d0c4036f6613aa22e8a1a87ad07b7af1a2512b1c167b37112e8567d64e9d9c` |
| [results/h100-r3-20261204/preflight-dev-verified.json](results/h100-r3-20261204/preflight-dev-verified.json) | `61da0f2bee0c70f41e48fedbc8464c5d62f2673f02f0f087fdc2477057d43b15` |
| [results/h100-r3-20261204/preflight-all-verified.json](results/h100-r3-20261204/preflight-all-verified.json) | `55d9837c3916406e1873a3e21f9830442f71a395d4367822f763e51eb83b4de8` |
| [results/h100-r3-20261204/dev-run/summary.json](results/h100-r3-20261204/dev-run/summary.json) | `185b7ac9d14d2a2030c561fef0a0d900f78226e94596043a9a2efb5d0176c423` |
| [results/h100-r3-20261204/primary-run/summary.json](results/h100-r3-20261204/primary-run/summary.json) | `f95368a2af66dabfa89705030fbc13439e42ffb383412ce41b685d3a43824fcc` |
| [results/h100-r3-20261204/repeat-run/summary.json](results/h100-r3-20261204/repeat-run/summary.json) | `524cc451a2a6030080385c101a3ef27a83b4c7c937dd60005519c95f21a46e0c` |
| [results/h100-r3-20261204/repeat-run/rerun_stability.json](results/h100-r3-20261204/repeat-run/rerun_stability.json) | `d2f297d5974046e668a584ec0f9930e492aa3edc68fdb40ad66d8a1e75595d5d` |
