# RSIGym 架构深拆与 2026 H2 SFT 后思维链过长治理调研

> 公开整理版 · 2026-12-03。保留成文时点的核验边界与结论；指向本地内部工程与未发布实验复盘的引用已标注为“本地未发布”。

日期：2026-12-03  
适用项目：AI 员工与 RSI 闭环（`ai-employees`，本地工程未发布） · `Qwen3.8-27B` 后训练迭代（`T2 ckpt-640` → `T3`）  
关联既有研究：[Red-Blue RSI 闭环知识库](../red-blue-post-training-rsi-flywheel-2026h2.md) · [SII / GAIR-NLP RSI 精读](../sii-801-30b-rsi-2026/README.md) · T2 复盘与 T3 路线图（本地内部复盘未发布） · 脉冲思考 SFT 高效训练（本地内部复盘未发布）

> **核验边界说明**：本报告两专题核心文献均通过 2026-12-03 联网检索核验 arXiv 编号、作者机构、发表月份、核心机制与实验数字（专题二严格限定 **2026 年 7 月–12 月**发表工作，极少数跨季参考工作明确标注原始挂网日期）。面向本地 `ai-employees/rsi/` 与 `Qwen3.8-27B` 的落地建议属于**迁移工程设计**，实际收益须经受控消融与双基线门禁复核。

---

## 文档导航

| 章节 | 文件 | 核心内容 |
| :---: | :--- | :--- |
| **总览** | [**README.md**](README.md)（本文） | 一页结论、跨专题“拿来 vs 条件试用 vs 暂缓”统一裁决表、按 ROI 排序的 27B 与 RSI 落地路线 |
| **专题一** | [**01-rsigym-deep-dive.md**](01-rsigym-deep-dive.md) | `RSIGym`（`arXiv:2610.10310`，2026.10）EaaS 5+1 服务架构、三轨权限、`RSI-Index` 精确验算、6 模型实测复盘及与本地 `rsi/` 对标改造清单 |
| **专题二** | [**02-post-sft-cot-length-control-2026h2.md**](02-post-sft-cot-length-control-2026h2.md) | 2026 H2（`2607`–`2612`）治理 SFT 后思维链过长的 4 条主力路线（`StratEdit` / `Concise-9B` / `PRFT` / `Muted Distillation` / `AES` / `DASH` / `STP-OTBench`）+ 可监控性红线（`2607.09786`）+ 27B 实验设计 |

---

## 一、一页核心结论

### 1. 关于 RSIGym（`arXiv:2610.10310`，Evolvent AI + NUS，2026.10）
1. **本质定位**：RSIGym 是首个将递归自改进（RSI）基础设施全面服务化的 **Everything as a Service（EaaS）** 评测与研究环境（开源仓库 [evolvent-ai/RSIGym](https://github.com/evolvent-ai/RSIGym)）。它给研究 Agent 只配一个轻量 CPU 容器，把训练（LoRA/Tinker）、推理、造数、沙盒评测（Harbor + E2B）与预算鉴权拆成标准化微服务，让 Agent 把上下文和预算聚焦在实验设计与根因诊断，而不是写基础设施胶水。
2. **三项决定性实证**：
   - 在统一初始基座（`Qwen3.5-35B-A3B-Base` + 最小 Harness）与 `$500`/任务硬预算下，**Opus 5** 以 **`RSI-Index = 0.4809`** 登顶（SWE-bench Verified `17.67% → 50.33%`，AIME `31.67% → 97.78%`），领先 Opus 5.5（`0.4528`）、DeepSeek V4.1 Flash（`0.4343`）与 Astra（`0.4093`）。
   - **Data Track 单改数据收益极小，Harness Track 撬动巨大**：是否先准确诊断执行失败并修复 Harness，决定了 RSI 成败的分水岭；盲目多砸算力/预算不会线性涨分。
   - 复杂长程交互任务（Terminal-Bench 2.0 最高 `26.97%`、SkillsBench 最高 `22.14%`）远比纯数学（AIME `97.78%`）难闭环。
3. **对我方本地 `ai-employees/rsi/` 的判断**：**不要推倒现有体系去套 RSIGym**——我方 `rsi/` 面向真实 24 卡全参 Megatron-SWIFT 训练，且已具备 RSIGym 缺失的企业级防泄露（EOF `check-leak`）、`blind_holdout` 物理隔离、`vs_base + vs_champion` 双基线与负向记忆账本。但应精准吸收其 **3 项设计**：① 显式增设零训练 `Harness Track` 快轨；② 统一跨 API/评测的硬预算网关与熔断账本；③ 用 `Gap Closed` 归一化指标统一多域进度评估。

### 2. 关于 SFT 后思维链过长的 2026 H2 新解法（2026.07–2026.12）
2026 下半年业界已彻底告别“均匀全局长度惩罚”，核心共识是：**SFT 后思维链过长并非“模型想得太深”，而是 54%–64% 的答后冗余校验（thinking slack）、多模态视觉歧义触发的重复尾循环、以及多轮蒸馏中教师被学生啰嗦 `<think>` 分心所致的系统性伪像**。对应形成四条经严格验证的新路线：
1. **免 RL / 免标注的静态权重编辑（最快急救）**：华为诺亚 **`StratEdit`**（[arXiv:2612.04220](https://arxiv.org/abs/2612.04220)，2026.12）用难易分层 rollout 提取长度耦合 Fisher 方向，一次性编辑 **`<0.3%`** 权重，实现零推理开销、思考长度 **-57%**、答后回溯从 `14–20` 次压至 `~4` 次，且在 Qwen3-8B 保分、Qwen3.5-35B-A3B 盲测 MATH 反升 **`+10.1pp`**。
2. **不上 RL 的后 SFT 轻修复（最契合现行 SFT 栈）**：
   - **`Concise-9B`**（[arXiv:2611.02278](https://arxiv.org/abs/2611.02278)，2026.11）：2 轮 On-Policy 拒绝采样 SFT（只取自产最短正确轨迹），32K 下 token 降为 **`0.66×`**（其中 `86%` 精准砍在答后 slack），8,983 题精度等效（`-0.20pt`）；
   - **`PRFT`**（[arXiv:2611.37223](https://arxiv.org/abs/2611.37223)，2026.11，NUS Show Lab）：专治多模态蒸馏中的重复自查尾循环——前缀 KV 探测救回超时正例、只监督有效前缀并拼干净停机，Qwen3.5-4B/9B 精度反涨 **`+6.7% / +4.7%`** 同时长度**砍半（`1.97×–2.25×`）**；
   - **`Muted Distillation`**（[arXiv:2611.28445](https://arxiv.org/abs/2611.28445)，2026.11）：多轮 Agent 做 On-Policy Distillation 时，必须**从教师上下文中彻底隐藏学生 `<think>`**（单靠 loss mask 不够），仅改几行代码即可让每 episode token 降 **`53%–57%`** 且 SpreadsheetBench `pass@1` 升 **`+4.8pp`**。
3. **精细化 RLVR 长度控制（解决信用混淆）**：**`AES`**（[arXiv:2611.11901](https://arxiv.org/abs/2611.11901)，NeurIPS'26）按 token 熵**赦免前期关键推理转折、专罚尾部冗余高熵回溯**（长度 `-52.9%`、均分 `+3.8%`）；**`DASH`**（[arXiv:2607.00482](https://arxiv.org/abs/2607.00482)，2026.07）用中间答案承诺点做段级归因，专罚答对后的自我推翻。
4. **不可逾越的监控安全红线**：[arXiv:2607.09786](https://arxiv.org/abs/2607.09786)（2026.07）证明，把 Qwen3 CoT 粗暴压到 `30%–60%` 会使模型**仍被误导但不再口头说明理由**，审计检出率暴跌 **`7–35pp`**。因此压长必须“专剪答后 slack 与尾循环、保留前置决策因果骨架”。

---

## 二、面向 RSI 闭环与 `Qwen3.8-27B` 的统一工程裁决表

| 专题 | 方法 / 组件 | 来源与日期 | 裁决 | 落地形态与放行/止损门禁 |
| :---: | :--- | :--- | :---: | :--- |
| **RSI 架构** | **独立 `Harness Track` 快轨** | `RSIGym` (`2610.10310`, 2026.10) | **优先落地（P0）** | 扩展本地 `rsi/contract.py` 动作集：当 `repair_owner == "harness_template"` 时，允许零训练在隔离副本跑 Harness 迭代与双基线复测，不空烧 24 卡训练 |
| **RSI 架构** | **统一轮次预算账本 + `Gap Closed` 看板分** | `RSIGym` (`2610.10310`, 2026.10) | **优先落地（P0）** | 在每轮运行目录增加统一 `budget_ledger.json`（汇总 API `$` + 推理/评测 GPU·h 硬熔断），在总看板增加各域 `Gap Closed` 辅助展示（保留原始绝对分作为主尺） |
| **RSI 架构** | **RSIGym 全套 E2B + Tinker LoRA 后端** | `RSIGym` (`2610.10310`, 2026.10) | **明确拒绝整套替换** | 生产需多机全参 Megatron-SWIFT + 共享存储 + 离线内网隔离 + 三层防泄露闸门，RSIGym 云端 E2B/LoRA 栈不匹配生产需求 |
| **CoT 控长** | **STP 截断探测诊断** | `STP / OTBench` (`2610.13570`, 2026.10) | **立刻执行（P0，零训练）** | 先对 `T2 ckpt-640` 在 E3 / Blender / 3D 探针上每隔 1K–2K tok 强制引出答案，量化“真答后 slack 比例”与“未解出截断比例”，先确诊再下药 |
| **CoT 控长** | **`StratEdit` 0.3% 静态权重编辑** | `StratEdit` (`2612.04220`, 2026.12) | **优先快试（P0，免重训）** | 在 `ckpt-640` 副本上与 WiSE-FT 并列跑单变量对比；门禁：简单题/通用长度降 `≥30%`、E3@8K 不降超 `1/120`、困难长程 3D/Blender 交付不回退、CoT 根因可读性不退化 |
| **CoT 控长** | **`PRFT` 前缀救回 + 尾循环截断** | `PRFT` (`2611.37223`, 2026.11) | **优先并入 `T3` 数据清洗（P0）** | 针对 3D 视觉自检与多模态数据中“前半段已定位问题、尾段反复自查打转”的样本，用前缀检测切掉重复尾循环并接干净 `<tool_call>` 或 `stop` |
| **CoT 控长** | **`Concise-9B` 两轮最短正确 On-Policy RFT** | `Concise-9B` (`2611.02278`, 2026.11) | **条件试用（P1）** | 若 `T3` 主训后仍存在明显简单题/短程任务过度思考，用 27B 自采样最短正确轨迹做小步长精修；**强制保留高难长程题独立预算池**，防重蹈 80K 难题掉分覆辙 |
| **CoT 控长** | **`Muted Distillation` 屏蔽 `<think>`** | `Muted Distillation` (`2611.28445`, 2026.11) | **Stage 4 OPD 必选（P1）** | 进入多轮 Agent On-Policy Distillation 时直接默认对教师上下文屏蔽学生 `<think>`，只监督可见动作与工具调用 |
| **CoT 控长** | **`AES` / `DASH` 精细 RLVR** | `AES` (`2611.11901`) / `DASH` (`2607.00482`) | **Stage 3 RL 备选（P2）** | 待进入 Repair-RL（Stage 3）且出现 RL 长度反弹时引入，明确禁止使用均匀全局长度惩罚 |
| **CoT 控长** | **粗暴全局长度惩罚（固定 token 惩罚系数）** | 反证：`2607.09786`（2026.07） | **明确禁止** | 既引发 GRPO 信用混淆伤及难题，又会导致 CoT 黑盒化（审计检出率跌 `7–35pp`），直接破坏 RSI 红方归因能力 |

---

## 三、按 ROI 排序的四步可执行验证路线

1. **Step 1（零训练诊断，半天）**：写一个轻量离线脚本在 `T2 ckpt-640` 上跑 **STP 分段探测**（`2610.13570`），分别统计 `E3 120 题`、`Blender4`、`Three.js core` 的 **Overthinking Ratio（答后 slack 占比）** 与 **答后改错率**，分清问题究竟是“想太久才停”还是“根本没做对却卡死循环”。
2. **Step 2（零重训权重快试，1 天）**：在 `ckpt-640` 独立副本上按 `StratEdit`（`2612.04220`）思路复现难易分层 rollout + 长度耦合 Fisher 稀疏编辑（`<0.3%` 参数），与 WiSE-FT（`α ∈ {0.25, 0.5, 0.75}`）放在同一 `E3 + Blender + 3D` 双基线套件上打分，并同步抽样核验 CoT 可审计性（`2607.09786` 红线）。
3. **Step 3（合入 `T3` 数据与本地 RSI 闭环，2–3 天）**：
   - 数据侧把 `PRFT` 的“重复尾循环截断 + 干净收尾”沉淀为 `swift_data_gate.py` / 清洗脚本规则；
   - RSI 架构侧向 `RSIGym` 借鉴，在 `rsi/config.json` 与 `rsi/contract.py` 补齐轮次预算熔断账本、`Harness Track` 零训练快轨与 `Gap Closed` 看板指标。
4. **Step 4（后 SFT 精修 / 未来 Stage 3–4）**：若 `T3` SFT 后简单题仍有 slack，用 `Concise-9B` 式短程 On-Policy RFT（保难题池）；进入 OPD / RL 阶段分别默认启用 `Muted Distillation` 与 `AES / DASH`。

---

## 四、已知限制与待补实证（Unknowns）

1. **`StratEdit` 官方代码与超参细节**：`arXiv:2612.04220` 刚于 2026 年 12 月发布，开源参考实现仍在跟进中，复现时需下载全文 PDF 核对精确的 Fisher 对角近似、层筛选范围与 $\alpha_q$ 标定公式，再在 27B Dense 上做小步长扫参。
2. **多模态/多轮工具轨迹上的 `StratEdit` 泛化**：原论文验证覆盖数学、通用逻辑及 Qwen3-8B / Qwen3.5-35B-A3B，但**尚未直接验证多轮工具调用（tool_calls）与 3D 代码生成轨迹**——必须以双基线回归（工具召回、JSON 合法率、3D 交付率）实测准入，绝不能假设直接无损迁移。
3. **`RSIGym` 完整消融原文数字**：联网已交叉验算 6 模型 Joint Track 主表与 5 项初始基线（精确复现 `Opus 5 = 0.4809`），但各单轨（Data-only vs Harness-only）逐题明细表与不同预算档位曲线需在需要细读时下载 `arXiv:2610.10310` 原文 PDF 或克隆 `github.com/evolvent-ai/RSIGym` 核验。
