# 2026-H2 Agent 评测基准核验、多轮后训练数据合成与四维 RSI（Serving / Infra / Harness / Weight）全景总纲（2026-12-12）

> **公开整理版 · 2026-12-12**：本机路径、主机名与用户名已按 [PROVENANCE.md](../../PROVENANCE.md) 泛化为占位符；可复用标准库代码见伴生代码仓 [`posttrain-rsi-ops`](https://github.com/ZhuojuLi/posttrain-rsi-ops)。
> **调研目标与升级路径**：面向 **`Qwen3.8-Flash-Next`（256K 原生上下文；`125B-A6B MoE + 51B` 主机内存 N-gram + `3:1 GDN/QSA`）**，将现有单轮后训练闭环（[`posttrain-closed-loop` (`posttrain-rsi-ops`)](https://github.com/ZhuojuLi/posttrain-rsi-ops) + [`exec-assert-code-synth` (`posttrain-rsi-ops`)](https://github.com/ZhuojuLi/posttrain-rsi-ops)）全面升级为 **Agent 评测冷启动 + 多轮后训练数据合成 + 推理/脚手架/权重四维解耦 RSI 闭环**。  
> **独立审计状态**：全套五卷报告（`01`–`05`）已通过独立事实核查官（`fact-auditor`）多轮 **70+ 次一手实时检索 + 本机只读环境/秘密/隔离扫描** 交叉签发（`P0/P1 = 0`，跨卷零矛盾，零凭据泄露）。  
> **隔离与证据声明**：全程严格遵守 `GEMINI.md`（本地工作区证据与盲测隔离规则） 规则，未触碰 `local_holdout_25/` 或 `qwennext-sft-data/eval_benchmarks*`；所有评测基准及其 canary（含 `Terminal-Bench`、`DeepSWE`、`SWE-bench Pro V2`、`tau2/tau3`、`JobBench`、`ALE`、`Toolathlon`、`MCPMark`、`GDP.pdf`）须强制登记至只读去污防火墙 `decontam_readonly/`，**严禁以任何形式进入 SFT / RLVR 训练集**；下文严格物理区分**已验证一手事实（Verified Facts）**、**仅见于新闻稿待源码复核声明（Press-Only Claims）**与**项目裁决建议及待核未知项（Recommendations & Open Unknowns）**。

---

## 九条核心实证裁决（Executive Verdicts）

1. **基准初稿核心方向成立，但揪出 6 项必须立即纠正的版本/实体混淆与归因偏差（详见 `01`）**：
   - **日期与版本勘误**：`SWE-bench Pro V2`（Scale Labs & Reflection AI）数据集 `v2.0.0` 实为 **`2026-09-22`** 发布、配套论文 [`arXiv:2610.24206`](https://arxiv.org/abs/2610.24206) 于 `2026-10` 发布（人工+Agent 修复/淘汰 `480/731` 题，淘汰 `89` 题 $\to$ **`642` 纯净公开题 + `51` Hard**）；`SWE-bench Verified` 由 OpenAI 于 `2026-02` 停报（污染 + ~59% 缺陷/过严测试），Vals AI 等平台于 `2026-09` 归档（~93–97% 饱和）；`MCPMark Verified` 成为默认标准实为 **`2026-06-12`**（非 `2026.07`，`127` 题）；`OSWorld 2.0`（`2026-06`）已被 **`OSWorld 2.1`**（**`2026-09-16`**，JSON 清单锁版本 + 补反作弊漏洞）替代；`EvalScope` 已越过 `v1.10` 进入 **`v1.11`–`v1.15+`**。
   - **同名实体拆解**：初稿将两套独立 MIT 仓库合并为同一 `ClawEval`——实为 **`AIgenteur/ClawEval` v2**（59 角色、`1,220` 自动检查点）与 **PKU/HKU `claw-eval/claw-eval`**（`arXiv:2604.06132`、`300` 人工验真题、`2,159` Rubric、`Pass^3`、`ClawEval-MM` ~20 GB 视频资产）；`CoWorkBench` 实为 **4 套不同基准**（Qwen 内部闭源 `CoWorkBench`、Mercor `CoworkerBench` `100` 题、`SWE-CoWork` `arXiv:2611.20218` `101` 题非商用红线、`0717376/cowork_bench` `496` 俄语本地 MCP 题 Apache-2.0）；`ITBench` 核心三支柱为 **SRE / FinOps / CISO**（`ITBench-AA` 为 59 题 SRE；Artificial Analysis 另行维护 `AA-AnalystAgent`）。
   - **指标口径与停服核验**：Artificial Analysis 实测 `Qwen3.8-Flash-Next`（2026-08 发布）均值 **`148k` output tokens**（同期中位 `~78.1k`）与 **`25.8–26.1` min/题** 墙钟耗时确有其事，但口径源自 **AA Intelligence Index / 综合评测负载**（非仅限 Coding Agent Index v2.1；已核实 `FrontierCode-AA 2.0` **`27.1%`**、`Terminal-Bench` 变体 **`24.2%–25.3%`**、Intelligence Index `28–29`）；`Toolathlon` 官方公开评测服务确于 **`2026-12-09`** 暂停；`BFCL V4` 官方文档/榜单确停更于 **`2026-04-12`**。
   - **2026 H2 高价值漏项补齐**：补入 **`OSWorld 2.1`**、Meta FAIR **`GAIA2 + ARE`**（`arXiv:2602.11964`, ICLR 2026, 800 异步时间感知写动作验证场景，MIT/CC-BY-4.0）、**`ReproBoundary`**（`arXiv:2612.03381`, 47 篇论文复现，均值仅 23.9%）、**`AgencyBench-V2`**（MIT）、**`SWE-rebench V2 / FeatureBench / SWE-bench-Live / SWE-EVO`**、离线固定 100K 语料的 **`BrowseComp-Plus`**（`arXiv:2508.06600`, MIT）、**`WebArena-Verified`**，以及评测脚手架 **`ArtificialAnalysis/Stirrup`**（MIT）、**`OpenHands/benchmarks`**（MIT）与 **`princeton-pli/hal-harness`**（Apache-2.0）。

2. **P0 宿主机基建阻塞红线（启动任何容器评测/试产前必改，详见 `01` §3.1）**：
   - 本机 `<eval-host>` 拥有充裕 CPU/内存与虚拟化条件（**128 vCPU、2.0 TiB RAM [1.9 TiB 可用]、`/dev/kvm` 就绪、Docker `29.5.3` `overlayfs`、`uv` 已装**），但 **`DockerRootDir=/var/lib/docker` 落在根分区 `/` 上，该盘已用 `92%`（仅余 `68 GiB`）**，而 `${DATA_DISK}` 尚余 **`2.8 TiB`**。
   - **硬门禁**：在拉取 `Terminal-Bench 4.1`、`JobBench`、`ALE` 或任何试产 Docker 镜像前，**必须先将 Docker `data-root` 迁移至 `${DATA_DISK}`** 并配置容器自动回收，否则将立即打爆根分区导致宿主机故障。同时 Stage-1 三基准沙盒均可在 CPU-only 下运行（0 MiB GPU 显存），GPU 按 `GEMINI.md` Rule 4 专供 `Qwen3.8-Flash-Next` 推理服务。

3. **Stage-1 冷启动“三驾马车”与双底座统一 Harness 方案（详见 `01` §3.2–3.3）**：
   - **冷启动三锚点**：
     1. **`Terminal-Bench 4.1`**（快照 `2026-11-03` / 发布 `2026-11-09`，**66 题** + CPU-only 子集，**Apache-2.0**，`RewardKit` 加固确定性容器验证）——编码/终端/运维核心标尺；
     2. **`tau2-bench` + `tau3-Banking`（$\tau$-Knowledge）**（`sierra-research/tau2-bench`，**MIT**，**免 Docker 纯 Python**：`279` 文本题 [`50/115/114`] + `97` 公开银行政策题 [~700 篇文档 / ~195K tok]，确定性 DB/策略断言 + **`pass^k`** 稳定性标尺）——工具/政策可靠性核心标尺；
     3. **`JobBench`**（`arXiv:2605.26329`, `2026-05-25`，35 职业、`65 main / 63 easy`，**2 vCPU / 2 GB RAM** 轻量 Docker，**MIT 数据 / Apache-2.0 评测码**）——长程办公交付物核心标尺。**⚠️ 关键校验警示**：`JobBench` 并非程序化确定性验证，而是用 **LLM-as-a-Judge（默认 `grok-4.3`）** 对 `RUBRICS.json`（均 >35 项二值判据）打分——Stage-1 必须锁定裁判版本与提示、记录全量裁判轨迹，并结合 `Commit-Before-Inspect`（`arXiv:2607.05904`）防假阳性盆地。
   - **推荐 Harness 组合**：以 **`Harbor`（Apache-2.0）** 为容器评测主底座（原生官方跑 `Terminal-Bench 4.1`、`DeepSWE v1.1`、`Terminal-Bench-Science 0.1`、`sierra-research/tau3-bench`），以 **`EvalScope`（Apache-2.0，`v1.11–v1.15+`）** 为 Qwen 原生 `JobBench` + `tau2-bench` + 服务吞吐 `[perf]` 伴侣；叠加 **`Inspect AI + OptStop`（MIT，`arXiv:2608.14425`）** 做贝叶斯早停压低冗长模型评测 token 燃烧（兼跑免 Docker `BrowseComp`），并用 **`ArtificialAnalysis/Stirrup`（MIT）** 复现 AA 148k 冗长诊断，实现 `Model vs Harness vs Env` 三路剥离。

4. **2026-H2 后训练数据合成范式跃迁：从静态单轮/洁净 Mock 转向“抗作弊状态沙盒 + 失败分叉 + 协议故障注入”（详见 `02` & `03`）**：
   - **Coding & Terminal（`02`）**：`When Terminal-Agent Training Stalls`（`2610.02405`）证伪“镜像能跑即等于可训”，要求物理拆分**结构合法、验证器忠实、模型专属 ZPD、并发基建稳定**四道门；`TMin`（`2612.04874`）证实小池动态 ZPD 可在 4 卡上追平 64×H100 但**纯验证器 RL 会剧烈放大 Reward Hacking**，必须将隐藏容器单测与 **`HVTB` (`2608.22103`) `inotify` 蜜罐 + `Truthgate` (`2611.23335`) 宿主机纯净重跑 + `801-30B Table 4` 六类指纹 + 反作弊裁判**并联；轨迹策划摒弃“高分教师离线全克隆+失败整轨丢弃”（`OpenThoughts-Agent 2606.24855`），改用 **`SRFT`/`GLM-5` 坏轮 `loss: false` 掩码 + `ReTerm`（`2610.18484`）失败状态分叉 + 多 Harness 混训**。
   - **Tool / Policy / Office / Visual-Doc（`03`）**：转向代码生成的 **SQLite + FastAPI/MCP 状态沙盒**（`AWM 2602.10090`，1,000 应用，CC-BY-4.0）、**协议级故障注入**（`MCP-Injector 2610.32555`、`When Tools Fail, Agents Fabricate 2611.28341` — 证实仅扩参数无法获得容错，须专训抗静默截断编造）、**弱用户澄清与策略自训**（`StaGPO 2610.24294`、`PVST 2610.19372`、`AC-DPO 2612.06988`、`PASS@(k,T) 2604.14877` 证实组合工具 RL 真正外扩能力边界而纯 SFT 退化），以及 **可执行 OOXML 规则 + LibreOffice 公式重算**（`OfficeRL 2612.13448` 675 规则把 `Qwen3.5-9B` 在 SpreadsheetBench 拉升 `+18.8pp`、PPT-Eval `+20.0pp`，CC-BY-4.0/Apache-2.0；`Spreadsheet-RL 2605.22642` 防硬编码常量作弊）。对于被单轮隔离的 50–200 页 `GDP.pdf`（`2607.11192`），Stage-1.5/2 承接 `GapSight`（`2608.21762`）+ `DeepEyesV2`（`2511.05271`, Apache-2.0）多轮 `zoom/crop` 工具链。

5. **专治 `Qwen3.8-Flash-Next`（`~148k` tok / `~26m`）冗长病灶与稀疏 MoE + QSA 长程 RL 生死锁（详见 `02` §3 & `03` §4）**：
   - **冗长病灶四层治理（守住 `2607.09786` CoT 可监控性红线——只砍答后 Slack 与重复空转，严禁粗暴全局压长破坏前期诊断骨架）**：
     - *零在线 RL 优先层*：同题多采样零成本提取 **轨迹级 `Stop-DPO`**（紧致过关 vs 冗长兜圈/超时）+ **`AC-DPO / PVST-DPO`**（首个分叉步对齐澄清/查政策/抗编造）+ **`SRFT` 坏轮掩码** + 低数据自适应控长参考 **`Hint Tuning`**（`redai-studio/hint-tuning`, `2605.08665`, Apache-2.0, `-31.5%` tokens）+ 若引入 OPD 必开 **`Muted Distillation`**（`2611.28445`，屏蔽教师输入侧学生 `<think>`，降耗 `53%–57%` 且反涨分）；对 `>2K` 脉冲 `<think>` 监控 `W` 占比（本地实测可高达 `51.7%–55.2%`），超 `35%–40%` 时启用亚线性权重封顶。
     - *多轮卫生 6 条铁律*：严格排除 `role="tool"` 观测出 `SUP` 账本；跨轮保留 `<think>`（`DeepSeek-V4`），对历史空 `rc` 轮及坏步标 `loss: false`；消灭丢尾轮（本地 `phanrouter` Claude 通道达 `99.8%`）、中段 `role="system"`、工具表漂移（`25 vs 6`）与畸形 JSON 调用。
   - **稀疏 MoE (`125B-A6B`) + 稀疏注意力 (`QSA`) + `256K` 进入 RLVR 的 5 项硬锁**：必须原生落地 **`TITO`**（传原始采样 token ID 防重分词错位）+ **`R³`（Rollout Routing Replay，重放推理期专家路由，`T1 2609.11042`）** + **冻结确定性 `torch.topk` 稀疏 Indexer + `IcePop`（`GLM-5 2602.15763`）** + **`CompactionRL`（`2607.05378v2`）全局可训 token 归一化 `1/|M|`（不用段均值，避免 `-6.4pp` 坍缩）与跨段 GAE** + **`TMin` 动态 ZPD + 反作弊塑形 + Token 级 `WAL`（容器超时一律 mask 不判负分）**。

6. **推理/基建 RSI（`RedRSI-Serve` / RAI Studio / `AlphaEvolve` 后继）：新闻稿边界严隔，`Nebula/HYPIC` + 三层级联门禁是最高 ROI 即用项（详见 `04`）**：
   - **`RedRSI-Serve`（小红书 RAI Studio，`2026-12-11`）透明度红线**：多家权威中文财经/科技媒体证实其于 `2026-12-11` 宣布开源，报道 Tier-1/2/3 热更与带缓存拓扑快重启、`1.5×–3.9×` 加速比、`-90%` 单次验证耗时及跨 Ascend/GPU/SGLang/vLLM 零崩溃无损验收；**但截至 `2026-12-12`，`github.com/redai-studio/RedRSI-Serve` 的源码树、README、根目录 `LICENSE` 与基准脚本尚未在公开索引可见**——所有数字须**严格标记为“新闻稿口径待源码 8 项验收”**，严禁提前写入排期承诺。
   - **RAI Studio 可即用商用安全兄弟栈**：最高 ROI 目标为 **`redai-studio/HYPIC`（`arXiv:2607.01299`, ATC'26）$\to$ `redai-studio/Nebula`**（均 **Apache-2.0**）——专攻**混合线性+全注意力模型**在 SGLang 上的位置无关缓存（较 Prefix Cache 均值降 TTFT **`3.25×`**），高度契合 `Qwen3.8-Flash-Next` 的 `3:1 GDN + QSA`（PoC 须先过 `TITO/R³` logprob 一致性验收）；其余已核实开源仓包括 `Relax`（`2604.11554`）、`PIPO`（`2605.27255`）、`hint-tuning`（`2605.08665`）、`hybrid-routing-agent`（`2608.03327`）均 **Apache-2.0**，`HiSVD`（ACL'26）为 **MIT**；`AgentSphere / Red Token Hub / QuickSilver / RedSlim / 内部 rLLM` 属内部企业平台（**严防将小红书内部 `rLLM` 与开源 RL 库 `agentica-project/rllm` 混为一谈**）。
   - **系统/算子 RSI 与 Stage-1 克制策略**：`AlphaEvolve`（`2506.13131`）已于 **`2026-07-09`** 在 Google Cloud GA；2026 H2 标杆为 `InfraRSI`（`2611.11558`, 最高 `2.75×`, MFU `17.4%→30.0%`, 根目录 LICENSE 待核）与 NVIDIA/多伦多大学 `µSmith`（`2612.02898`, GB300 最高 `16.0×`）。**Stage-1 明确 No-Go 自研 `µSmith` 引擎或无监督 CUDA Kernel**（防破坏 MoE RL 数值一致性），立即落地 **3 级 Serve-Cascade 门禁（Gate 0 静态/VRAM/`${DATA_DISK}` 缓存检查 $\to$ Gate 1 16 探针固定种子 `max|Δlogp|` 无损验证 $\to$ Gate 2 256K 隔离零崩溃压测）**。

7. **脚手架与联合 RSI（`RRSI` / `ModularRSI` / 四维 RSI 解耦）：抓住 `ModularRSI` `CC BY-NC` 红线，下周先落三道零算力门禁（详见 `05`）**：
   - **`RRSI`（`arXiv:2609.24972`, `2026-09-21`, [`google-research/rrsi`](https://github.com/google-research/rrsi), `Apache-2.0`）与 `Meta-Harness`（`2603.28052`, `MIT`）可安全复用**：核实 `RRSI` 全部核心机制（Analyst/Proposer/Critic、Ledger、退火预算、重复 $H_0$ 估计噪声地板 $\delta$、Cost Rule + Structural Pruning、静态防泄漏 Critic）及冻结 `Claude Opus 4.8` 上 **6 个未见切分全正增益、零回退**（纠偏初稿口径：实为 **5 个 OOD 基准 + 1 个 `Harvey LAB` ID Held-out**；**`-36.3%`** 策略 token [`3.80M→2.42M`] 系 agentic-workspace 对无正则进化口径，摘要整体口径 `~30%`）。
   - **`ModularRSI`（`arXiv:2609.14857`, `IQuestLab/ModularRSI`）与 `HyperAgents`（`2603.19461`, `facebookresearch/HyperAgents`）均踩 P0 非商用协议红线**：`ModularRSI` 的 5 解耦模块（`Loop/Tool/Observation/Context/Completion`）、$K$ 轨对比 `P/C/N` 分析、2,000 隔离任务、`Program Check → Diff Review → 2-task Exec` 三级验真与 `DeepSeek-V4-Flash-Preview` 跨域提分全部属实，但**其自有代码与 `ModularRSI_2000_Instances` 数据集均为 `CC BY-NC 4.0`（非商用）**；`HyperAgents` 为 **`CC BY-NC-SA`**——**均严禁拷代码/灌数据入商用管线，只允许洁净室重写设计模式**。
   - **模型–脚手架联合共进化预警与四维 RSI 分层**：`Co-Evolving Harnesses and Models`（`2609.09134`）暴露 **“拟合争抢（fit contention）”**——用强专家在进化脚手架下的整轨直接微调弱模型反而倒退，印证我方 On-Policy 纠偏路线；2026 末两篇同名 `CoEvo-RSI`（`2610.25078` 脑体失配 + 历史档案 SFT；`2612.06756` 行为变化/自判别分配）进一步指出须解耦四层平面：**Serving RSI（`RedRSI-Serve`/`Nebula`） $\perp$ Algorithm RSI（`AlphaEvolve`/`InfraRSI`） $\perp$ Frozen-Model Harness RSI（`RRSI`/`ModularRSI` 模式） $\perp$ Model-Weight Data/RL RSI（`posttrain-closed-loop`）**。

8. **商用许可证与反污染硬红线（全团队统一拦截口径，汇总 `01`–`05`）**：
   - **绿灯（商用安全，须按上游单仓逐条核验许可证并过 `>=8` 原题审验门）**：
     - *Coding/Terminal*：`OpenThoughts-Agent-SFT-100K/RL-5K/TB-dev-v2`（Apache-2.0）、`ReTerm-10K`（数据 ODC-BY / 代码 Apache-2.0）、`TerminalTraj` / `CLI-Gym` / `TermiGen` / `Endless Terminals` / `R2E-Gym` / `SWE-Lego`（Apache-2.0 / MIT）、`SWE-rebench-V2`（CC-BY-4.0，剔除 GPL/NC 上游仓）。
     - *Tool/Office/Visual-Doc*：`Snowflake/AgentWorldModel-1K`（CC-BY-4.0）、`baidu-frontier-research/OfficeRL-500` & 675 规则（数据 CC-BY-4.0 / 代码 Apache-2.0）、`Agent-Ark/Toucan-1.5M`（Apache-2.0，需强清洗与 on-policy 重采）、`nvidia/Nemotron-Agentic-v1`（CC-BY-4.0）、`DeepEyes-47k / DeepEyesV2`（Apache-2.0）。
     - *Infra / Harness RSI*：`google-research/rrsi`、`redai-studio/HYPIC` & `Nebula`、`Relax`、`PIPO`、`hint-tuning`、`hybrid-routing-agent`、`OpenEvolve`、`ShinkaEvolve`（均 **Apache-2.0**）；`Meta-Harness`、`HiSVD`、`ArtificialAnalysis/Stirrup`、`OpenHands/benchmarks`、`Inspect AI/OptStop`（均 **MIT**）。
   - **红灯（严禁并入商用训练池或闭源管线）**：
     - **`GAIR/OpenSWE` (`daVinci-Env`)**：**AGPL-3.0**（强传染 Copyleft）；
     - **`IQuestLab/ModularRSI` & `ModularRSI_2000_Instances`**（`2609.14857`）、**`Salesforce/APIGen-MT-5k`**：**CC BY-NC 4.0**（非商用禁止，仅洁净室借鉴架构）；
     - **`Vision2Web`**（`zai-org/Vision2Web`，实为视觉前端编程而非 CUA）、**`SWE-CoWork`**（`2611.20218`）、**`facebookresearch/HyperAgents`**（`2603.19461`）：**CC BY-NC-SA-4.0**（非商用禁止）；
     - **`VeriWorld`**：**PolyForm Noncommercial 1.0.0**；**`Mini-o3`**：**Research-Use Only**；
     - **`hkust-nlp/Toolathlon-Trajectories` & `Toolathlon-Verified_Trajectories`**：**门控严禁用于预训练、SFT、RL、蒸馏与合成数据**（仅限评测/去污审计）；
     - **全部公开评测集**（`Terminal-Bench`、`DeepSWE`、`SWE-bench Pro V2`、`NL2Repo-Bench/Pro`、`tau2/tau3`、`JobBench`、`ALE`、`MCPMark`、`GDP.pdf` 等）仅登记 `decontam_readonly/`。

9. **下周可执行 Stage-1 小批量试产与三层门禁路线（`Pilot-First`，锚定 `posttrain-closed-loop`，详见 `01`–`05`）**：
   - **Step 0（Day 1 基建前置与 Serving 门禁）**：迁移本机 Docker `data-root` 至 `${DATA_DISK}`；建立独立 `uv` 环境安装 `Harbor` + `EvalScope` + `Inspect AI/OptStop`；把全部基准题干与 canary 写入 `decontam_readonly/`；部署 **3 级 Serve-Cascade 门禁**（静态 $\to$ 16 探针 `max|Δlogp|` 无损 $\to$ 256K 零崩溃）并排期 `redai-studio/Nebula` PoC。
   - **Step 1（Day 2–3 冻结脚手架冷启动基线 + 噪声地板 $\delta$ 标定）**：执行 **Alternating Freeze 协议**（测模型/数据时锁死 Harness SHA；改脚手架时锁死模型权重），在 `Qwen3.8-Flash-Next`（256K + 固定步数/超时上限）跑通 Stage-1 三基准基线（`Terminal-Bench 4.1` CPU-only、`tau2` + `tau3-Banking` $k=4$、`JobBench easy 63` 固定裁判），同步通过重复基线估计 **经验噪声地板 $\delta$**、初始化 `harness_rsi_ledger.jsonl`（接入 RRSI Cost Rule），并用 **零额外算力 `k=4` `P/C/N` 对比诊断** 映射到 `C1..C6 × M1..M4` 与 5 模块脚手架边界，拆清 `148k` 冗长与 `Model vs Harness vs Env` 占比。
   - **Step 2（Day 4–7 双轨零撞车小批量试产：`N=48` Coding/Terminal + `N=60` Tool/Office）**：
     - **Coding/Terminal `N=48`**（24 CLI 运维 + 24 跨语言仓级开发）：执行 **5 臂 `<1.0%` 容器负对照**（含 `HVTB` 蜜罐与 `3×` 并发零抖动）+ `k=3` 学生优先漏斗；
     - **Tool/Office `N=60`**（30 SQLite+MCP 策略/弱用户/故障注入 + 30 异构文件 `OfficeRL`+LibreOffice+双层判分）：执行 **4 类 `<1.0%` 状态/产物负对照** + `k=4` 学生优先漏斗（同步出 `pass@1 / pass@4 / pass^4`）。
   - **放行门槛与统一交付契约**：必须满足 **Teacher `pass@1 >= 80–85%`、Student 落在 ZPD 可解带（~`25%–45%`）、负对照 `<1.0%`、并发 `0%` 抖动、20 题闭卷抽检零隐式接口契约**，方可扩产；训练 JSONL 严格锁死顶层三字段 **`["uuid", "messages", "tools"]`**，`1-to-1` 旁挂 `verifiers.jsonl`（含 `turn_loss_mask` 与 `SUP`-only 账本），并自动产零成本 **`Trajectory Stop-DPO + AC-DPO`** 与 50/50 零重叠 SFT/RLVR 切分。

---

## 2026-H2 核心文献、基准、RSI 框架与开源数据速查对照表

| 类别 | 名称 | 核心来源（arXiv / Repo / HF） | 规模 / 核心指标 | 已核实协议 | 工程裁决 |
|---|---|---|---|---|---|
| **Stage-1 基准** | **Terminal-Bench 4.1** | [`harbor-framework/terminal-bench`](https://github.com/harbor-framework/terminal-bench) · `2601.11868` | 66 题（快照 `2026-11-03` / 发布 `11-09`），`RewardKit` 加固 + CPU-only | Apache-2.0 | **Stage-1 主尺（严禁入训）** |
| **Stage-1 基准** | **$\tau^2$-bench & $\tau^3$-Banking** | [`sierra-research/tau2-bench`](https://github.com/sierra-research/tau2-bench) · `2506.07982` / `2603.04370` | 279 文本题 (`50/115/114`) + 97 公开银行政策题，`pass^k`，免 Docker | MIT | **Stage-1 主尺（严禁入训）** |
| **Stage-1 基准** | **JobBench** | [`Job-Bench/job-bench-eval`](https://github.com/Job-Bench/job-bench-eval) · `2605.26329` | 130 题域（`65 main / 63 easy`），2 vCPU/2 GB；**`grok-4.3` LLM 裁判** | MIT / Apache-2.0 | **Stage-1 办公尺（须锁裁判+负对照）** |
| **Stage-2 基准** | **ALE v1.1 / DeepSWE v1.1 / SWE-bench Pro V2 / OSWorld 2.1 / GAIA2** | `2606.05405` / `2607.07946` / `2610.24206` / `2606.29537` / `2602.11964` | ALE 122 (`78` Docker+`44` KVM)；DeepSWE 113；Pro V2 `642+51`；OSW 2.1 108；GAIA2 800 | Apache-2.0 / MIT / CC-BY-4.0 | **Stage-2 扩尺（仅评测隔离）** |
| **统一 Harness** | **Harbor / EvalScope / Inspect AI+OptStop / AgentCompass / Stirrup** | `harbor-framework/harbor` · `modelscope/evalscope` · `UKGovernmentBEIS/*` (`2608.14425`) · `open-compass/AgentCompass` (`2607.13705`) · `ArtificialAnalysis/Stirrup` | Docker 主跑 / Qwen 原生 JobBench+`[perf]` / 贝叶斯早停 / 40+ 归因 / AA 复现 | Apache-2.0 / MIT | **Harbor + EvalScope 双主，Inspect/Stirrup 辅** |
| **Serving / Infra RSI** | **RedRSI-Serve / HYPIC→Nebula / Relax / Hint Tuning / AlphaEvolve / InfraRSI / µSmith** | `redai-studio/{HYPIC,Nebula,Relax,hint-tuning}` (`2607.01299`, `2604.11554`, `2605.08665`) · `2506.13131` (GA `2026-07-09`) · `2611.11558` · `2612.02898` | `RedRSI-Serve` 新闻稿 `1.5×–3.9×`/`-90%`（**待源码核**）；`Nebula` `3.25×` TTFT；`Hint Tuning` `-31.5%` tok；`InfraRSI` `2.75×`；`µSmith` `16.0×` | RAI 兄弟仓 Apache-2.0 / `HiSVD` MIT；`RedRSI-Serve` & `InfraRSI` 协议待核 | **先落 Serve-Cascade + `Nebula` PoC；Stage-1 拒 `µSmith`** |
| **Harness / Joint RSI** | **RRSI / Meta-Harness / Co-Evolving (`2609.09134`) / CoEvo-RSI (`2610.25078` & `2612.06756`)** | [`google-research/rrsi`](https://github.com/google-research/rrsi) (`2609.24972`) · `2603.28052` · `2609.09134` · `2610.25078` · `2612.06756` | `RRSI` 6 未见切分零回退、`-36.3%` workspace / `~30%` 策略 tok；拟合争抢 & 脑体失配防坑 | `RRSI` **Apache-2.0**；`Meta-Harness` **MIT** | **下周落 Alternating Freeze + $\delta$ + Cost Rule + `P/C/N`** |
| **Coding 绿灯池** | **OpenThoughts-Agent / ReTerm-10K / SWE-rebench-V2 / TerminalTraj / CLI-Gym** | `2606.24855` / `2610.18484` / `2602.23866` / `2602.01244` / `2602.10999` | SFT `100K` + RL `5K` + `TB-dev-v2` / `10K` 纠错 / `32K+` 20 语言 / `50K+` / `1,655` | Apache-2.0 / ODC-BY / CC-BY-4.0 | **首选底座（逐仓滤上游协议）** |
| **Tool/Office 绿灯池** | **AgentWorldModel-1K / OfficeRL-500 / Toucan-1.5M / Nemotron-Agentic-v1 / DeepEyesV2** | `2602.10090` / `2612.13448` / `2510.01179` / HF / `2511.05271` | 1,000 SQLite+MCP 应用 / 675 OOXML 规则 (`+18.8/+20.0pp`) / 1.5M / 335K / 47K+ | CC-BY-4.0 / Apache-2.0 | **首选底座（Toucan/Nemotron 须严洗）** |
| **核心后训练方法** | **T1 (`TITO+R³`) / GLM-5 (`IcePop`) / CompactionRL / RECAP / Muted Distill / TMin / StaGPO / PVST / AC-DPO** | `2609.11042` / `2602.15763` / `2607.05378` / `2611.31258` / `2611.28445` / `2612.04874` / `2610.24294` / `2610.19372` / `2612.06988` | MoE 300 轮稳训 / 防熵坍缩 / 全局 `1/|M|` 防 `-6.4pp` / 降耗 `53%–57%` / ZPD+防作弊 / 弱用户&策略自训 | 学术方法（已一手核验） | **直接合入 SFT/DPO/RLVR 配方** |
| **协议红灯池** | **GAIR/OpenSWE / ModularRSI / HyperAgents / Vision2Web / SWE-CoWork / APIGen-MT-5k / VeriWorld / Mini-o3 / Toolathlon-Trajectories** | `2603.13023` / `2609.14857` / `2603.19461` / `2603.26648` / `2611.20218` / `2504.03601` / 本地归档 / `2509.07969` / `2510.25726` | 45K 环境 / 2K 任务+码 / 自进化码 / 193 前端 / 101 题 / 5K 轨 / 3D / 视觉搜索 / 5K+ 评测轨 | **AGPL-3.0 / CC BY-NC(-SA) / PolyForm NC / Research-Only / Gated No-Train** | **严禁入商用训练池（仅洁净室借鉴思想）** |

---

## 严格分层边界：已核实事实 vs 新闻稿待核项 vs 待实证建议与未知项

- **已核实一手事实（Verified Primary Facts）**：`01`–`05` 中全部 benchmark 版本/日期/题量/验证机制/许可证、70+ 篇 2025–2026 H2 一手 arXiv 与开源仓库（含 `RRSI` Apache-2.0、`ModularRSI` `CC BY-NC 4.0`、`HyperAgents` `CC BY-NC-SA`、`HYPIC→Nebula` / `Relax` / `PIPO` / `hint-tuning` / `hybrid-routing-agent` Apache-2.0、`HiSVD` MIT、`AlphaEvolve` GCP GA `2026-07-09`、两篇独立 `CoEvo-RSI` `2610.25078` & `2612.06756`）、`Qwen3.8-Flash-Next` 在 AA Intelligence Index 的 `~148k` 输出与 `~25.8–26.1m` 耗时画像，以及本机 `<eval-host>` 根分区 `/` 仅余 `68 GiB`（92%）实况，均已完成一手校验。
- **仅见于新闻稿待源码复核项（Press-Only Claims）**：`RedRSI-Serve`（`2026-12-11`）报道的 `1.5×–3.9×` 加速比、`-90%` 验证耗时、Tier-1/2/3 热更耗时与零崩溃/无损验收口径，截至 `2026-12-12` 尚未在公网索引到代码树与 `LICENSE`，须按 `04` §4.3 的 8 项清单逐项核验后方可采信。
- **待实证建议（Pilot-Gated Recommendations）**：Stage-1 双轨 `N=48 + N=60` 样本配比、ZPD 放行门槛（`25%–45%`）、轨迹级 `Stop-DPO + AC-DPO` 超参、3 级 Serve-Cascade 门禁与 3 项下周 Harness RSI 门禁（Alternating Freeze / $\delta$ + Cost Rule / `k=4` `P/C/N`），均须经下周小批量实盘试跑验证后方可扩产。
- **核心待核未知项（Open Unknowns — 禁止预判）**：
  1. 本机非 root 账户 `${USER}`迁移 `/var/lib/docker` 至 `${DATA_DISK}` 及访问 `/dev/kvm` 的实际权限；
  2. `Qwen3.8-Flash-Next` 本地原始轨迹上 `148k` 冗长中“答后 slack vs 重复工具循环 vs Harness 截断失忆”的精确占比、在 `tau2/tau3` 与 `JobBench` 上的 `pass@1` vs `pass^4` 实测断崖，以及重复运行 $H_0$ 标定出的 **经验噪声地板 $\delta$**（含 `SWE-Atlas-QnA-AA` 细分分值）；
  3. **`RedRSI-Serve` 8 项源码验收**（代码树、根目录 `LICENSE`、真实复现脚本、无损口径、Tier-2/3 耗时）与 **`HYPIC/Nebula`** 在 `Qwen3.8-Flash-Next`（`3:1 GDN + QSA`）上的实际 TTFT 增益及与 `TITO/R³` 的 logprob 兼容性；
  4. 外部多轮工具/办公教师（`gpt-6.2-sol` vs `kimi-k3.1-pro` vs `claude`）的 `16–20` 题多教师预筛胜率与工具 JSON 稳定度（严禁跨模态直接沿用单轮视觉结论）；
  5. `ms-swift` / `verl` / `slime` 集群对 `Qwen3.8-Flash-Next`（`125B-A6B MoE + 51B` Host-RAM N-gram + `QSA`）原生开启 `R³` 路由重放与确定性 `torch.topk` 的工程适配成本；
  6. 待核根目录 `LICENSE` 项：`TokenRhythm/InfraRSI`（`2611.11558`）、`joykirat18/Tmin`（`2612.04874`）、`ByteDance-Seed/Multi-SWE-RL` `other` 条款，以及 `EvalScope` 对 `tau3-Banking` 与 `AgentCompass` 对 `TB 4.1 RewardKit` 的最新 HEAD 适配度。

---

## 分卷阅读目录

| 卷号 | 文档 | 核心内容 |
|---|---|---|
| **01** | [01_benchmarks_and_harness_verification.md](01_benchmarks_and_harness_verification.md) | 34 项评测基准/榜单/统一 Harness 逐项一手事实核查矩阵、6 项重大勘误与红线告警、Stage-1 三基准深拆与 `Harbor/AgentCompass/Inspect AI/EvalScope` 对比、本机 Linux/Docker 存储隐患及 2026 H2 漏项清单 |
| **02** | [02_coding_terminal_agent_data_2026h2.md](02_coding_terminal_agent_data_2026h2.md) | Coding/Terminal/SWE Agent 四条环境合成范式、抗作弊纵深防线（`HVTB/BenchShield/Truthgate/TMin`）、`ReTerm`/`SRFT`/`DAgger` 多轮恢复、专治 `Qwen3.8-Flash-Next` 冗长与 MoE+QSA RL 的 `TITO+R³+IcePop+CompactionRL` 配方、商用协议分级表与 Stage-1 `N=48` 试产蓝图 |
| **03** | [03_tool_policy_and_work_agent_data_2026h2.md](03_tool_policy_and_work_agent_data_2026h2.md) | Stateful SQLite/MCP 与协议级故障注入（`AWM`/`MCP-Injector`/`When Tools Fail`）、`pass^k` 与弱用户/策略自训（`StaGPO`/`PVST`/`AC-DPO`）、办公交付物验证（`OfficeRL` 675 OOXML 规则/`Spreadsheet-RL`）与 `GDP.pdf` 多轮 `zoom/crop` 桥接、6 大轨迹卫生铁律与 Stage-1 `N=60` 试产规格 |
| **04** | [04_redrsi_serve_and_infra_rsi_2026h2.md](04_redrsi_serve_and_infra_rsi_2026h2.md) | 小红书 RAI Studio `RedRSI-Serve`（`2026-12-11`）新闻稿 vs 源码核查及 8 项验收清单、RAI Studio 兄弟开源栈（`HYPIC→Nebula`/`Relax`/`PIPO`/`hint-tuning`/`hybrid-routing-agent`/`HiSVD` 与内部 `rLLM` 消歧）、`AlphaEvolve`（GCP GA `2026-07-09`）/`InfraRSI`/`µSmith` 全景与 `Qwen3.8-Flash-Next` 3 级 Serve-Cascade 落地方案 |
| **05** | [05_harness_rsi_rrsi_modularrsi_2026h2.md](05_harness_rsi_rrsi_modularrsi_2026h2.md) | `RRSI`（`2609.24972`, Apache-2.0）与 `ModularRSI`（`2609.14857`, **`CC BY-NC 4.0` 商用红线**）一手核验、2026 末 Harness 与模型–脚手架共进化（`2609.09134` 拟合争抢、两篇 `CoEvo-RSI` `2610.25078` & `2612.06756`、`HyperAgents` NC 红线）、四维 RSI 分层架构与下周 `ai-employees` 三道零算力门禁 |
