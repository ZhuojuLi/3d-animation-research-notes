# 专题一：RSIGym（`arXiv:2610.10310`）架构深拆与本地 RSI 闭环对标迁移

> 公开整理版 · 2026-12-03。返回总览：[README.md](README.md)。

日期：2026-12-03  
一手来源：[arXiv:2610.10310](https://arxiv.org/abs/2610.10310)（*RSIGym: A Flexible Environment for Recursive Self-Improvement*，2026.10） · [github.com/evolvent-ai/RSIGym](https://github.com/evolvent-ai/RSIGym) · `rsigym.org` / `rsi-index.ai`  
作者与机构：Fanqing Meng、Lingxiao Du 等（Evolvent AI、新加坡国立大学 NUS 等）

---

## 1. 立项动机：把“搭基础设施”从 RSI 研究 Agent 身上剥离

2026 年以前，绝大多数自动化研究 / 递归自改进（RSI）评测面临两类结构性缺陷：
1. **要么过于狭窄**：把 Agent 锁死在单点旋钮（只改 prompt、或只调一份脚本），无法研究数据、训练和执行脚手架的联合演进；
2. **要么陷入基建泥潭**：给 Agent 一台裸机让它端到端自改模型时，Agent 会把绝大部分推理 token、时间与上下文消耗在配 GPU 显存、排查 CUDA/依赖冲突、手搓微调脚本与评测封装上，真正花在“提出科学假设 → 诊断失败根因 → 验证迭代”上的算力微乎其微。

**RSIGym 的核心解法是 Everything as a Service（EaaS）**：为研究 Agent 只提供一个轻量、干净的 **CPU-only 容器**，将整个 ML 研发后端抽象为一组受统一权限与资金配额管控的远程微服务。

---

## 2. EaaS 5+1 微服务架构

| 微服务模块 | 核心职责 | 典型底层实现 |
| :--- | :--- | :--- |
| **`train_server`** | 接收训练配置与数据集，执行模型微调（以 LoRA 为主）、回报训练指标并注册新 checkpoint | Tinker 等托管训练后端 |
| **`model_server`** | 暴露统一 OpenAI 兼容网关，同时托管初始基座与 Agent 训练出的各候选 checkpoint | OpenAI-compatible Inference Gateway |
| **`rollout_server`** | 代理调用前沿强模型，承担大规模数据合成、改写与 LLM-as-a-Judge 评判 | 上游前沿模型 OpenAI 兼容接口 |
| **`benchmark_server`** | 对任意 `(model, harness)` 对执行标准化评测，返回任务得分、完整轨迹与系统日志 | **Harbor** + **E2B** 云隔离沙盒 |
| **`e2b_proxy`** | 通用安全执行沙盒，供 Agent 运行自定义数据分析、清洗脚本与临时工具 | E2B SDK |
| **`auth_server`** | 颁发运行凭据、强制执行轨道权限边界与**统一平台服务预算记账**（默认 `$500`/任务） | 鉴权与配额控制面 |

---

## 3. 三条实验轨道（Tracks）与控制变量设计

RSIGym 通过任务配置文件（`key.json` + `instruction.md`）精确裁切 Agent 可调用的权限面，形成三条对照轨道：

1. **Data Track（纯数据轨）**：
   - 允许修改训练数据集、合成与筛选管线；训练超参与执行 Harness 冻结。
   - **论文实证**：单独改数据在固定最小 Harness 下能撬动的分数非常有限，说明只靠“换数据”往往撞在执行脚手架与环境瓶颈上。
2. **Harness Track（纯脚手架轨）**：
   - 冻结模型权重（禁止调用训练更新权重），仅允许修改围绕模型的执行代码、工具调用封装、提示协议与错误恢复循环（如 DSH-harness 迭代）。
   - **论文实证**：仅做严谨的失败分析与 Harness 修订即可带来大幅增益，性价比极高。
3. **Joint Track（联合演进轨）**：
   - 开放全部权限，允许 Agent 在统一预算内同时协同优化数据、训练超参与执行 Harness。
   - **论文实证**：联合轨的天花板最高，但也最考验 Agent 的资源分配与根因定位纪律——弱模型在自由度放开后反而容易把预算浪费在低效权重更新上。

---

## 4. `RSI-Index` 指标定义与 6 大模型实测复盘

### 4.1 指标定义与初始系统基线
- **初始目标系统**：统一从开源基座 **`Qwen3.5-35B-A3B-Base`** + 最小执行 Harness 起步（目标系统 = `模型权重 + 执行 Harness`）。
- **5 大异构基准与初始基线（`avg@3`）**：
  - **SWE-bench Verified**（100 题）：`s_0 = 17.67%`
  - **Terminal-Bench 2.0**（89 题）：`s_0 = 10.49%`
  - **AIME 2024/2025**（60 题）：`s_0 = 31.67%`
  - **GPQA Diamond**（100 题）：`s_0 = 51.33%`
  - **SkillsBench**（37 题，科学/办公/金融子集）：`s_0 = 1.65%`（`0.0165`）
- **RSI-Index 公式**（等权平均每个基准关闭的**剩余差距比例**）：
  $$\text{Gap Closed}_i = \frac{s_i - s_{0,i}}{1 - s_{0,i}}, \qquad \text{RSI-Index} = \frac{1}{5}\sum_{i=1}^{5}\text{Gap Closed}_i$$

### 4.2 Joint Track 主结果表（`$500` 平台服务预算/基准）

| 研究 Agent | RSI-Index ↑ | SWE-bench Verified (`100`) | Terminal-Bench 2.0 (`89`) | AIME 2024/25 (`60`) | GPQA Diamond (`100`) | SkillsBench (`37`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| *Initial System (`s_0`)* | *0.0000* | *17.67* | *10.49* | *31.67* | *51.33* | *1.65* |
| **Opus 5** | **0.4809** | 50.33 *(+39.7% gap)* | **26.97** *(+18.4% gap)* | **97.78** *(+96.8% gap)* | 83.33 *(+65.7% gap)* | 21.21 *(+19.9% gap)* |
| **Opus 5.5** | 0.4528 | 52.67 | 21.72 | 95.56 | **85.33** | 9.48 |
| **DeepSeek V4.1 Flash** | 0.4343 | **53.33** | 20.97 | 87.78 | 83.33 | 15.68 |
| **Astra** | 0.4093 | 35.67 | 22.10 | 88.33 | 84.33 | 20.44 |
| **Sol 6.1** | 0.3321 | 18.67 | 22.10 | 88.89 | 81.00 | 8.70 |
| **Sol 6** | 0.2079 | 19.67 | 17.60 | 82.78 | 50.33 | **22.14** |

> **交叉核验**：按初始基线代入 Opus 5 五项成绩计算 `(0.39670 + 0.18411 + 0.96751 + 0.65749 + 0.19888) / 5 = 0.48094`，与论文报告的 `0.4809` 精确一致（至小数点后 4 位）。

### 4.3 行为分析与典型失败模式
1. **头部与尾部 Agent 的分水岭不在“会不会训模型”，而在“会不会诊断根因”**：表现最好的 Agent 优先分析真实失败轨迹、区分环境/Harness/数据问题并先修 Harness；较弱 Agent 则频繁发起时机不当或目标模糊的权重更新，白白烧光 `$500` 预算。
2. **预算放大不等于收益递增**：增加预算实验表明，缺少严格归因与停损纪律的 Agent 拿到更多算力后会触发边际收益递减甚至负收益。
3. **长程交互/技能域仍是最大硬骨头**：所有前沿模型都能把 AIME 推到 `82%–98%`、把 GPQA 推到 `81%–85%`，但在 `Terminal-Bench 2.0`（最高仅 `26.97%`）与 `SkillsBench`（最高仅 `22.14%`）上普遍进展缓慢——这也直接解释了为什么 3D/CAD/2D 交互式视觉 Agent 闭环比单轮问答难一个数量级。
4. **受控负向实验揭示基础设施瓶颈**：在限制网络访问或冻结权重等对照下，单一手段往往无法闭合性能缺口，印证了数据、权重与 Harness 必须协同。

---

## 5. `RSIGym` vs 本地 `ai-employees/rsi/` 逐维度架构对标

| 维度 | `RSIGym` (`2610.10310`) | 本地 `ai-employees/rsi/`（当前现状，未发布源码） | 工程判断 |
| :--- | :--- | :--- | :--- |
| **核心定位** | 面向前沿 Agent 的 RSI **评测与研究基准环境** | 面向 `Qwen3.8-27B` 真实产线的 **受控后训练自动化闭环** | 定位互补，非替代关系 |
| **训练能力** | `train_server` 托管 **LoRA** 微调（轻量快速） | 多机 24 卡 **Megatron-SWIFT 全参 96K–384K SFT**（`train-ops`） | 本地远重于 RSIGym，不可降级回纯 LoRA |
| **状态隔离与并发安全** | 远程微服务 API + `auth_server` 权限键 | 本地文件平面 **五区单写者边界** + `flock` + 不可变 `ckpt_ready` | 本地零外网、零第三方依赖，内网稳定性极高 |
| **防泄露与反作弊** | 依赖 Harbor 评测集隔离 | **三层强防线**：全量 EOF `check-leak` + `blind_holdout` 保密标记 + `audit_rules.py` 六类反作弊 + `swift_data_gate.py` 29 条 P0 规则 | **本地显著领先** |
| **防退化与跨轮记忆** | 单轮 `$500` 独立运行评测 | **双基线**（`vs_base` + `vs_champion`）+ `rsi_ledger.jsonl` + `negative_memory.jsonl` | **本地显著领先** |
| **Harness 自迭代** | 独立 **Harness Track**，Agent 可直接改脚手架并即时测分 | 目前发现 `harness_template` 仅阻断造数并转 `dev/` 人工工单 | **应借鉴 RSIGym 补齐** |
| **资源预算治理** | `auth_server` 统一跨服务 `$` 预算记账与硬熔断 | `red.py` 记盲审 token，但缺跨造数/评测/GPU·h 的统一硬配额 | **应借鉴 RSIGym 补齐** |
| **多域汇总指标** | `RSI-Index`（归一化 `Gap Closed`） | 分域绝对通过率 + `delta_pp`（高基线 E3 与低基线 3D 难直接横向比较） | **可作为看板二级辅助指标引入** |

---

## 6. 面向本地 RSI 闭环的 3 项最小改造建议（零重型重构）

1. **增设零训练 `Harness Track` 动作类型**
   - 在 `rsi/contract.py` 的 `ACTION_SCHEMA` 中已有 `{"kind": "template", "template_ref": ...}`，可扩展为受控 `harness_patch` 动作（限定只修改隔离副本中的推理提示/工具封装/停机规则，不碰权重），允许 `rsi-lead` 在 0 训练 GPU 成本下先跑完 `vs_base + vs_champion` 同题回放验证，把 `RSIGym` 中最高 ROI 的 Harness 迭代纳入闭环。
2. **落地轮次级统一预算账本（`budget_ledger.json`）**
   - 无需另起 `auth_server` 服务进程，只需在每轮运行目录下维护 `budget_ledger.json` 汇总三项硬开销：① 蓝方造数 token/估算成本；② 红方盲审 token/估算成本；③ 本地评测卡时（GPU·h），并在 `rsi/config.json` `redlines` 中配单轮硬上限，超额自动转 `blocked_on_budget` 停手。
3. **在总看板增加 `Gap Closed` 辅助视角**
   - 保留绝对分与 `delta_pp` 作为晋级硬门禁（防低基数分母抖动），在总看板生成脚本额外展示各域 `(cand - base) / (1 - base)`，直观对比 3D 交付、Blender、VL 与 E3 四类不同基线高度的真实改进幅度。
