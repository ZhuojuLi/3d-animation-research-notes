# RSI 蓝队（评测与基准演化侧）深度调研总纲：自动化高区分度造题、无标注元评测门禁与 IRT 饱和退役体系

> 公开整理版 · 2026-12-07。保留成文时点的核验边界与结论；本机路径、内部节点/代理端口及离线缓存（`papers/` PDF/纯文本、`repos/` 浅克隆与 `archive_manifest.json`）已按 [整理说明](../../PROVENANCE.md) 脱敏泛化或改链至上游公开仓库/arXiv，未收录本地附件均标注为“本地未发布”。

- **调研日期**：`2026-12-07`
- **本地离线资产（100% 校验落盘）**：**`41` 篇一手全文论文**（`papers/`（本地离线缓存未发布，见 `05` 上游链接表），含 `.pdf` + 可 `rg` 纯文本 `.txt`）+ **`21` 个轻量级开源代码仓**（`repos/`（本地浅克隆缓存未发布，见 `05` 上游链接表））+ 机读校验清单 `archive_manifest.json`（本地离线缓存清单未发布）。

---

## 零、术语对齐说明（防止与并行推进的红队 Agent 产生命名歧义）

在安全对抗与自进化文献中，“红/蓝”存在两种常见镜像叫法。为确保团队多 Agent 并行开发零冲突，特此明确**职责与现有代码模块的精确映射**：

| 职能角色 | 本调研（及安全防御视角）称谓 | 现有 `ai-employees/rsi/` 历史脚本命名 | 核心职责边界（物理隔离） |
|---|---|---|---|
| **评测与基准演化侧**<br>*(Benchmark & Eval Evolution)* | **🔵 蓝队（Blue Team，本报告主题）** | 对应现有 `rsi/red.py`、`eval_runner.py`、`eval_compare.py`、`eval_sanity.py`、`return_audit.py` + 拟建 `rsi/bench_factory/` | 负责 ZPD 活题库造题、Hash 强切 `hill_climb/holdout`、无标注梯队锚点 + STCG 欠定义审计、冻结验证器、饱和题退役入 `regression_canary`，向对方只输出脱敏失败聚类与禁入哈希 |
| **模型训练与数据攻克侧**<br>*(Training / Solver / Data Cleaning)* | **🔴 红队（Red Team，并行 Agent 推进中）** | 对应现有 `rsi/blue.py`、`ckpt_selector.py` + 数据清洗/合成飞轮 `data_evolve_3d/` | 消费评测侧输出的 `model_posttrain` 失败聚类，清洗/手术训练轨迹、合成训练药方、微调或 RL 攻克前沿考题，**严禁接触 `holdout` 题面或修改 Grader** |

---

## 一、核心结论与一级文献/源码核查的五大关键增量发现

用户梳理的四段式蓝队框架（三大陷阱 → 四条造题范式 → 无标注锚点 + IRT 退役 → 权限物理拆分的极简闭环）与 2025–2026.12 最新顶会/大厂一级文献 **100% 吻合**。在此基础上，我们通过对 **41 篇全文与 21 个源码仓**的逐行深挖及**本机 `bench-3d-multiturn-v1`（32 题 × 6 组运行）实盘元审计**，提炼出落地时最关键的 **5 项工程补丁**：

1. **⚠️ 补丁 1 · 小样本下盲上 2PL IRT 会严重扭曲题目诊断（NeurIPS 2026 [`2607.15190`](https://arxiv.org/abs/2607.15190) 18,000 次仿真铁证）**：
   - Ai2 [`Fluid Benchmarking`](https://arxiv.org/abs/2509.11106)（`2509.11106`）之所以能用 `1/50` 题量超越全量静态评测，前提是 OpenLLM Leaderboard 上有 **$N > 100\text{–}5,000$ 个模型**拟合 2PL 参数 $(a_j, b_j)$。
   - `2607.15190` 严格证明：**当被测模型数 $N \le 30$ 时，所有四种估计器（`MML-EM`/`MCMC`/`py-irt VI`/`PSN`）的 2PL 难度与区分度恢复率均跌破 `0.50 / 0.60`（`MML-EM` 崩溃率 `69.45%`）**！因此日常 RSI 内环（$N < 100$）必须用 **Wilson 通过率带 + 点二列相关 $r_{\text{pb}}$ + 家族内 `CAD` + 连续 2 轮 `pass@3=100%` 硬规则**驱动题库退役；待历史累计模型达 $N \ge 100$ 且通过 ADEMP 参数自恢复检验（$r \ge 0.80$）后，再无缝切入本地已克隆的 [`fluid-benchmarking`](https://github.com/allenai/fluid-benchmarking/blob/main/fluid_benchmarking/engine.py)（Apache-2.0）2PL Fisher 信息选测。
2. **⚠️ 补丁 2 · 堵死 Meta `Benchmark Factory` 的“欠定义题全员掉分”盲区（[`2611.31839`](https://arxiv.org/abs/2611.31839) `STCG` + [`2610.39417`](https://arxiv.org/abs/2610.39417) `ExLabel`）**：
   - Meta [`Benchmark Factory`](https://arxiv.org/abs/2611.18890)（`2611.18890` §IV-A）坦承其人工抽检中 **100% 的错误 FAIL 判决均来自题面漏写细节而测试强行扣分**（因强弱模型等幅掉分，梯队排序锚点无法检出）。
   - 11 天后发布的 `Spec-Test Coverage Gap (STCG)`（`2611.31839`）给出精准静态补丁：只给两个异构家族强模型看 `(题面规格, 测试脚本/Rubric)`、**严禁看参考答案 `gold_patch` 防锚定**，双模型均打 $\ge 3$ 分即拦截，实测揪出 `SWE-bench Verified` 23% 过严坏题（检出率 **`89%`**，好题误伤仅 **`4%`**）！
3. **⚠️ 补丁 3 · 无参考 LLM/VLM 裁判存在跨家族共享的假阳性盆地，必须 `Commit-Before-Inspect`（[`2607.05904`](https://arxiv.org/abs/2607.05904)）**：
   - 理论与实验证明（Proposition 2）：只要裁判先看到候选答案且无 Ground-Truth 锚点，哪怕 3 个异构家族模型做 `MIN` 全票通过集成，仍会放行 `55%` 的高伪装错解（单裁判 `FPR = 0.719`）；**在入库/看候选前预先冻结预期构件与正反判据锚点（Commit-Before-Inspect）**，可将 `FPR` 从 **`0.719` 压至 `0.012`**。
4. **⚠️ 补丁 4 · 开放式 3D / 前端 / 多轮 Agent 任务的可验证化标准模板（GAIR [`AgencyBench-V2`](https://github.com/GAIR-NLP/AgencyBench/blob/main/AgencyBench-v2/Frontend/scenario3/description.json) + `CAD/3D` 参数化生成）**：
   - 一手检视 `AgencyBench-V2`（MIT 协议）内置的 **3D 太阳系场景（`Frontend/scenario3`）**可见：通过在题面契约中规定只读遥测钩子（`window.app.describeLayout()`, `telemetry()`, `exportKeyframes()`）+ 5 轮渐进式子任务，Playwright 可在调用任何 VLM 裁判前完成 80% 确定性状态与动画断言；结合 `DyVal`/`DyCodeEval` 在 CAD（OCCT 精确体积/包围盒真值）与 Blender（BVH 悬浮/射线可见度/光度学真值）上的结构解耦生成，可彻底根除静态题记忆污染。
5. **⚠️ 补丁 5 · 本机 `bench-3d-multiturn-v1`（32 题）实盘元审计立竿见影抓出 4 个真实问题**：
   - ① **二值 `exec_pass` 已饱和**（`Qwen4-35B = 1.000`、`27B-Base-t3600 = 0.969`，冲破 `0.85` 难度带上限），切换为冻结质量门 `pass@t7.0` 后立刻回到 `[0.312, 0.562]` 高区分区间（`Benchmark²` **`DS = 0.464`**）；
   - ② **墙钟限时混杂**：默认限时下 `ckpt200` 超时率高达 `43.8%`，改 `t3600` 轮数封顶后降至 `0.0%`——证实必须在 `anchor_gate` 前置 `Run-Health` 与轮数预算标准化；
   - ③ **单题退场与隔离清单已就绪**：Three.js `L1` 整体 `pass@7.0 = 0.917` 已饱和（`js_l1_02`、`js_l1_04` 6/6 全通，应迁入 `regression_canary`），`js_l1_01` 因双语修饰歧义触发 `CAD` 强弱反转，Blender `L1`（`0.250`）实测比 `L3`（`0.292`）更难（档位倒挂）；
   - ④ **开源协议避坑**：一级核查发现 [`VeriWorld-3D-SWE`](https://github.com/VITA-Group/VeriWorld/blob/main/LICENSE) 为 **PolyForm Noncommercial 1.0.0** 非商用协议，另有 6 个学术仓无 `LICENSE` 文件——均已在归档表中标红实行洁净室隔离。

---

## 二、专题报告导航（`01`–`05` 全套深度文档）

| 编号与文档 | 核心内容 | 快速入口 |
|---|---|---|
| **01 · 三大造题陷阱与本地评测栈实证元审计** | `BenchBench` ($r=-0.62$) / `StressEval` / `Benchmark Factory` / `STCG` (23–35% 过严测试) / `Commit-Before-Inspect` 一手证据 + 本机 32 题 `bench-3d-multiturn-v1` 实算 `DS`/`CAD`/饱和度诊断 | [01_local_eval_forensics_and_three_traps.md](01_local_eval_forensics_and_three_traps.md) |
| **02 · 四条核心造数范式源码与算法深拆** | `StressEval` 难度卡与虚拟知识源骨架、`EvoProbe` 10 条出题铁律、Anthropic `Bloom`、Meta 无状态 `Ralph Loop`、`SWE-bench-Live/++` 三态差分预言机、`AgencyBench-V2` 3D 遥测钩子、`DyVal/DyCodeEval` 参数化 3D/CAD 生成、`SEBGen` ZPD 五维探索价值 | [02_four_synthesis_paradigms_deep_dive.md](02_four_synthesis_paradigms_deep_dive.md) |
| **03 · 无标注准入门禁、欠定义审计与双区制 IRT 状态机** | `Run-Health` + 梯队间隔 + 难度带 + `Benchmark²` (`CBRC`/`DS`/`CAD`) 精确公式、`STCG + ExLabel` 去参考锚定审计、Ai2 `Fluid Benchmarking` 2PL 源码 vs NeurIPS'26 小样本 $N<100$ 失真护栏与三池流转表 | [03_meta_eval_gates_and_irt_lifecycle.md](03_meta_eval_gates_and_irt_lifecycle.md) |
| **04 · 精简蓝队闭环工程架构规格（`rsi/bench_factory/`）** | 造题权限与裁判权限物理拆分架构图、4 条硬隔离红线代码约束、5 个纯 stdlib 脚本职责、3 份极简 JSON Schema 契约与 3 阶段低风险落地路线 | [04_minimal_blue_team_architecture_spec.md](04_minimal_blue_team_architecture_spec.md) |
| **05 · 本地 41 篇论文与 21 个轻量代码仓归档索引** | 全量 PDF/TXT SHA-256 校验表、21 个参考仓 `HEAD` SHA / 磁盘体量 / 许可证红线表及毫秒级 `rg` 检索指南 | [05_local_papers_and_repos_archive.md](05_local_papers_and_repos_archive.md) |
