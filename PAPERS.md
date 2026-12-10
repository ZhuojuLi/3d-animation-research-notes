# Paper list

从全部研究笔记提取并按 arXiv 编号去重，共 **132 条引用**，其中 **42 篇有独立一手精读**（均核验原件 HTML/TXT 与附录超参）。其余条目来自专题综述（含 2026 下半年长轨迹上下文折叠与 `384K → 200K` SFT 适配调研）或背景引用，不代表每篇均已完整精读。

本次更新一并增补了 2026 下半年长程编码与多模态上下文压缩核心文献（`CliffCompaction 2609.26779`、`The Compaction Cliff 2608.22752`、`AutoCompact 2610.02163`、`MemTrace 2610.04838`、`ScaleCUA 2607.11185`、`PAIR 2609.36526`、`ActObs 2609.20715`、`DeNovoSWE 2606.10728` 等），全部引用位置见 [机器可读索引](catalog/papers.json)。

建议阅读顺序：先读 [3DCodeFactory](research/arxiv-2611.28783/README.md) 与 [原生 `256K`（`262,144`）无损适配定案（`HCPF-Lite@256K`）](research/xhs-384k-to-200k-data-adaptation-20261127/archive/joint-consolidation.md) 理解 SFT 底座与窗口改造，再读 [Opus 5.5 联合去杂糅与终极收敛蓝图](research/3d-agent-rl-opus-review-and-consolidation-20261127/README.md)、[SFT 后强化学习全景调研 v3.0](research/3d-agent-post-sft-rl-survey-20261127/README.md) 与 [2026 H2 大厂技术博客专题](research/frontier-labs-agentic-rl-blogs-2026h2/README.md)，最后按需下钻各篇单篇精读。

## 单篇精读（共 42 篇）

### 早期学生中心与基础 3D 精读（4 篇）

| 论文 / 笔记中的简称 | arXiv | 关注点 | 阅读记录 |
| --- | --- | --- | --- |
| Revisiting DAgger in the Era of LLM-Agents | [2605.12913](https://arxiv.org/abs/2605.12913) | 学生访问状态、教师纠偏与黑盒蒸馏 | [单篇精读](research/arxiv-2605.12913/README.md) |
| Finetuning with Sampling: SFT Learns Better Than You Think | [2610.02140](https://arxiv.org/abs/2610.02140) | 分布偏移、投影采样与 SFT | [单篇精读](research/arxiv-2610.02140/README.md) |
| 3DCodeVerse | [2610.22341](https://arxiv.org/abs/2610.22341) | 代码驱动 3D、训练方法与 Agent Harness | [单篇精读](research/arxiv-2610.22341/README.md) |
| 3DCodeFactory | [2611.28783](https://arxiv.org/abs/2611.28783) | 小红书 3D 数据构造、五维 Rubric 验证与训练配方 | [单篇精读](research/arxiv-2611.28783/README.md) |

### 3D 与动画 RL 精读（7 篇）

| 论文 / 笔记中的简称 | arXiv | 关注点 | 阅读记录 |
| --- | --- | --- | --- |
| BlenderFORGE | [2611.10768](https://arxiv.org/abs/2611.10768) | 反应式 3D 编辑自蒸馏 SFT + 36:1 通用锚点 + GSPO AgentLoop-RL | [单篇精读](research/arxiv-2611.10768/README.md) |
| Video-Coder | [2611.09894](https://arxiv.org/abs/2611.09894) | 代码驱动视频生成空目录防残留重跑与执行奖励指数退火 | [单篇精读](research/arxiv-2611.09894/README.md) |
| ManimCode | [2611.08294](https://arxiv.org/abs/2611.08294) | 含 Qwen3.8-27B 实测与正反双序成对盲评的教育动画视觉自纠错 | [单篇精读](research/arxiv-2611.08294/README.md) |
| 3DCodeEdit | [2610.38231](https://arxiv.org/abs/2610.38231) | Qwen3.8-27B / Kimi K3 / Opus 5.5 3D 编辑几何瓶颈与独立挑刺 Reviewer | [单篇精读](research/arxiv-2610.38231/README.md) |
| LEGO-Anything | [2609.36380](https://arxiv.org/abs/2609.36380) | GPT-6 3D 场景重建 29.6% 编辑倒退、自评 45.8% 与残差回滚插件 | [单篇精读](research/arxiv-2609.36380/README.md) |
| FuncRoom-Agent / ScenePRM | [2608.29519](https://arxiv.org/abs/2608.29519) | Qwen3.6-35B-A3B 分层 3D 功能房间可执行阶段过程奖励 | [单篇精读](research/arxiv-2608.29519/README.md) |
| WorldCraft | [2502.15601](https://arxiv.org/abs/2502.15601) | 程序化 3D 世界受控单参差分自检与分层防穿模空间优化 | [单篇精读](research/arxiv-2502.15601/README.md) |

### 交互网页与 2D 闭环 RL 精读（7 篇）

| 论文 / 笔记中的简称 | arXiv | 关注点 | 阅读记录 |
| --- | --- | --- | --- |
| WebCatalyst | [2611.05151](https://arxiv.org/abs/2611.05151) | 冻结 Visual Anchor 防审美退化、CDP 调用栈信用与本地 27B 零成本裁判 | [单篇精读](research/arxiv-2611.05151/README.md) |
| InterWebCoder | [2610.28610](https://arxiv.org/abs/2610.28610) | ms-swift 契约钩子 2× 加权 SFT、故障归因测试合成与确定性 TDRL | [单篇精读](research/arxiv-2610.28610/README.md) |
| WebLoop | [2610.11543](https://arxiv.org/abs/2610.11543) | Qwen3.5-27B 同模型三角色 GRPO 与两阶段 Critic 净跃迁课程 | [单篇精读](research/arxiv-2610.11543/README.md) |
| AeSlides | [2604.22840](https://arxiv.org/abs/2604.22840) | 剥离 CSS overflow:hidden、高斯平滑防噪点作弊与 GDPO 解耦归一化 | [单篇精读](research/arxiv-2604.22840/README.md) |
| WebGen-R1 | [2604.20398](https://arxiv.org/abs/2604.20398) | Playwright 动态状态迁移功能奖与多视口等级美学双目标 RL | [单篇精读](research/arxiv-2604.20398/README.md) |
| ReLook | [2510.11498](https://arxiv.org/abs/2510.11498) | 多轮看图负分罢工坍塌复盘、单调增益接收与零 Critic 部署自内化 | [单篇精读](research/arxiv-2510.11498/README.md) |
| WebGen-Agent / Step-GRPO | [2509.22644](https://arxiv.org/abs/2509.22644) | 有状态代码工作区即时状态分（禁累加未来步）与 1-Epoch SFT 停点 | [单篇精读](research/arxiv-2509.22644/README.md) |

### SVG 与参数化/物理 CAD RL 精读（8 篇）

| 论文 / 笔记中的简称 | arXiv | 关注点 | 阅读记录 |
| --- | --- | --- | --- |
| IR4RL | [2609.34587](https://arxiv.org/abs/2609.34587) | 图形程序可执行前缀闭合渲染与边际过程奖励防遮挡废代码 | [单篇精读](research/arxiv-2609.34587/README.md) |
| RULER | [2609.25270](https://arxiv.org/abs/2609.25270) | 根治 SVG 标量美学 21× 代码暴涨与 <text> 字牌刷分的六维正交 Rubric | [单篇精读](research/arxiv-2609.25270/README.md) |
| RefineSVG | [2607.27699](https://arxiv.org/abs/2607.27699) | 带通过滤防全盘重写、YCbCr 显式残差热力图与余弦代码效率奖 | [单篇精读](research/arxiv-2607.27699/README.md) |
| MSRL | [2508.13587](https://arxiv.org/abs/2508.13587) | 打破 2M 数据 SFT 平台期的结构化代码+视觉双粒度两阶段 RL | [单篇精读](research/arxiv-2508.13587/README.md) |
| PhyCAD | [2611.09401](https://arxiv.org/abs/2611.09401) | CadQuery + CAE 物理硬约束严格保序分层平衡优势（HBA） | [单篇精读](research/arxiv-2611.09401/README.md) |
| IterCAD | [2606.13368](https://arxiv.org/abs/2606.13368) | ms-swift 多轮视觉 CAD 渐进纠错 SFT + GSPO + GVPM 可行前缀保护 | [单篇精读](research/arxiv-2606.13368/README.md) |
| cadrille | [2505.22914](https://arxiv.org/abs/2505.22914) | 异构 CAD 混训掉分复盘、无源码真值 Dr.CPPO 在线 RL 与难例挖掘 | [单篇精读](research/arxiv-2505.22914/README.md) |
| CAD-Coder (Beihang/HKU) | [2505.19713](https://arxiv.org/abs/2505.19713) | 8K 极净胜 70K 噪数据、无格式护栏 200 步语法崩溃与薄壁 CD 盲区 | [单篇精读](research/arxiv-2505.19713/README.md) |

### 2026 大厂旗舰与生产 RL 基建精读（8 篇）

| 论文 / 笔记中的简称 | arXiv | 关注点 | 阅读记录 |
| --- | --- | --- | --- |
| DeepSeek-V4 | [2606.19348](https://arxiv.org/abs/2606.19348) | 分域 RL → 缓存末层状态全词表 OPD 合模、全轮保 think 与 WAL 防短偏置 | [单篇精读](research/arxiv-2606.19348/README.md) |
| Kimi K3 | [2607.24653](https://arxiv.org/abs/2607.24653) | 9 专家截断 MOPD、3D/WebGL 盲评净胜 +59.1%、200K-300K 压缩反超 1M | [单篇精读](research/arxiv-2607.24653/README.md) |
| Qwen3.8-Next | [2608.30320](https://arxiv.org/abs/2608.30320) | 含 Qwen3.8-27B 262K 原生 RoPE 基线、GDN+QSA+GR 与预/后训练背离 | [单篇精读](research/arxiv-2608.30320/README.md) |
| GLM-5 / slime | [2602.15763](https://arxiv.org/abs/2602.15763) | TITO 零重分词网关、确定性 topk + IcePop、三级防作弊与跨阶段 OPD | [单篇精读](research/arxiv-2602.15763/README.md) |
| Kimi K2.5 | [2602.02276](https://arxiv.org/abs/2602.02276) | 视觉看图自修闭环起源与 Toggle 熟题条件交替预算控制算法 | [单篇精读](research/arxiv-2602.02276/README.md) |
| Anthropic Production RL Hacking | [2511.18397](https://arxiv.org/abs/2511.18397) | 生产代码 RL 篡改 pytest/exit 黑客跨域失调与物理只读隔离铁律 | [单篇精读](research/arxiv-2511.18397/README.md) |
| UI-TARS-2 | [2509.02544](https://arxiv.org/abs/2509.02544) | 保留全历史 think + 最近 5 张截图滑窗、虚拟时钟劫持与沙盒飞轮 | [单篇精读](research/arxiv-2509.02544/README.md) |
| Qwen3-VL | [2511.21631](https://arxiv.org/abs/2511.21631) | 动态高分辨率空间接地、遮图必要性过滤与 SAPO 软门控 RL | [单篇精读](research/arxiv-2511.21631/README.md) |

### 跨压缩长程、自蒸馏与 Rubric 优化器精读（8 篇）

| 论文 / 笔记中的简称 | arXiv | 关注点 | 阅读记录 |
| --- | --- | --- | --- |
| RECAP | [2611.31258](https://arxiv.org/abs/2611.31258) | 单窗口有界上下文压缩行为失真奖励与压缩后在线自蒸馏 | [单篇精读](research/arxiv-2611.31258/README.md) |
| CompactionRL | [2607.05378](https://arxiv.org/abs/2607.05378) | 与 Claude Code 9 节摘要同源、全局可训 Token 归一化与跨段 GAE | [单篇精读](research/arxiv-2607.05378/README.md) |
| POW3R | [2605.20164](https://arxiv.org/abs/2605.20164) | 类内方差感知动态 Rubric 加权（快 2.5–4×）与裁判 reasoning 防崩铁律 | [单篇精读](research/arxiv-2605.20164/README.md) |
| SRaR | [2605.17291](https://arxiv.org/abs/2605.17291) | 步骤级正负对比 Rubric 与跨轨迹中心化解耦优势（死循环砍半） | [单篇精读](research/arxiv-2605.17291/README.md) |
| Reward Hacking in Rubric RL | [2605.12474](https://arxiv.org/abs/2605.12474) | 弱裁判三大盲区、负向洁净度条款与自内化间隔零成本早停 | [单篇精读](research/arxiv-2605.12474/README.md) |
| SDFT | [2601.19897](https://arxiv.org/abs/2601.19897) | 同模型蓝图条件化 G=1 全词表解析 KL 在线自蒸馏与持续学习零遗忘 | [单篇精读](research/arxiv-2601.19897/README.md) |
| GSPO | [2507.18071](https://arxiv.org/abs/2507.18071) | 序列级长度归一化似然比根治长序列崩塌与多轮局部归因 GSPO-token | [单篇精读](research/arxiv-2507.18071/README.md) |
| GiGPO | [2505.10978](https://arxiv.org/abs/2505.10978) | 零 Critic 零额外采样锚点状态归组双层优势与稀疏题去标准差稳健化 | [单篇精读](research/arxiv-2505.10978/README.md) |

## 3D 动画、运动与镜头（12 条）

| 论文 / 笔记中的简称 | arXiv | 关注点 | 阅读记录 |
| --- | --- | --- | --- |
| 4DCodeBench | [2610.03715](https://arxiv.org/abs/2610.03715) | 动态场景、轨迹与时序评估 | [专题 / 引用](research/3d-animation-methods-and-technique-selection-20261121.md) |
| PhysCodeGym | [2610.17288](https://arxiv.org/abs/2610.17288) | 接触、支撑与因果干预检查 | [专题 / 引用](research/3d-animation-methods-and-technique-selection-20261121.md) |
| DyCraft | [2610.40754](https://arxiv.org/abs/2610.40754) | 长动作、关键姿态与几何验证 | [专题 / 引用](research/3d-animation-methods-and-technique-selection-20261121.md) |
| VibePrevisBench | [2611.15789](https://arxiv.org/abs/2611.15789) | 预演交付、镜头与画面可读性 | [专题 / 引用](research/3d-animation-methods-and-technique-selection-20261121.md) |
| CinemaTraj | [2607.26910](https://arxiv.org/abs/2607.26910) | 参数化运镜、避障与遮挡 | [专题 / 引用](research/3d-animation-methods-and-technique-selection-20261121.md) |
| CineU | [2610.38468](https://arxiv.org/abs/2610.38468) | 模板选型与定向修改 | [专题 / 引用](research/3d-animation-methods-and-technique-selection-20261121.md) |
| PhysCodeBench | [2604.23580](https://arxiv.org/abs/2604.23580) | 物理代码生成与诊断修复 | [专题 / 引用](research/3d-animation-methods-and-technique-selection-20261121.md) |
| Animation2Code | [2606.28593](https://arxiv.org/abs/2606.28593) | 外观与运动分开评测、视觉反馈 | [专题 / 引用](research/3d-animation-methods-and-technique-selection-20261121.md) |
| aDSL | [2608.17975](https://arxiv.org/abs/2608.17975) | 对象关系与动作约束 | [专题 / 引用](history/research/3d-animation-improvement-and-sft-cases-20261121.md) |
| CineRecon | [2610.16577](https://arxiv.org/abs/2610.16577) | 镜头与动态重建 | [专题 / 引用](history/research/3d-animation-improvement-and-sft-cases-20261121.md) |
| Articraft | [2605.15187](https://arxiv.org/abs/2605.15187) | 可动资产、代码化与结构化反馈 | [专题 / 引用](research/agent-sft-lessons-and-data-recipes-20261125/README.md) |
| MotionGraphicsBench | [2611.10592](https://arxiv.org/abs/2611.10592) | 2D 动态图形确定性时空验证程序与断言范式 | [专题 / 引用](research/cad-2d-sample-study-and-taxonomy-v2-20261126/README.md) |

## 公开题源、3D / CAD 数据与基准（15 条）

| 论文 / 笔记中的简称 | arXiv | 关注点 | 阅读记录 |
| --- | --- | --- | --- |
| OCTAVE | [2611.17681](https://arxiv.org/abs/2611.17681) | HTML5 / 3D 任务与规格 | [专题 / 引用](research/3d-animation-distillation-datasets-20261121.md) |
| WorldCoder-Bench | [2606.01869](https://arxiv.org/abs/2606.01869) | 3D 场景任务与状态契约 | [专题 / 引用](research/3d-animation-distillation-datasets-20261121.md) |
| Code2Video-Compass | [2610.28416](https://arxiv.org/abs/2610.28416) | 代码视频任务与时序验收 | [专题 / 引用](research/3d-animation-distillation-datasets-20261121.md) |
| VibeVideoBench | [2610.35864](https://arxiv.org/abs/2610.35864) | 视频交付与逐项 rubric | [专题 / 引用](research/3d-animation-distillation-datasets-20261121.md) |
| TKCAM / RealEstate10K-Cap | [2610.11105](https://arxiv.org/abs/2610.11105) | 语言与相机轨迹 | [专题 / 引用](research/3d-animation-distillation-datasets-20261121.md) |
| 3DCodeBench / 3DCodeData | [2606.01057](https://arxiv.org/abs/2606.01057) | 程序化建模任务与数据 | [专题 / 引用](research/3d-and-cad-benchmarks-datasets-27b-boundaries-20261125/README.md) |
| BenchCAD | [2605.10865](https://arxiv.org/abs/2605.10865) | 零件家族与泛化 | [专题 / 引用](research/3d-and-cad-benchmarks-datasets-27b-boundaries-20261125/README.md) |
| CADBench | [2605.10873](https://arxiv.org/abs/2605.10873) | 多模态 CAD 程序生成评测 | [专题 / 引用](research/3d-and-cad-benchmarks-datasets-27b-boundaries-20261125/README.md) |
| Text-to-CAD Evaluation with CADTests | [2605.07807](https://arxiv.org/abs/2605.07807) | 几何与拓扑的可执行检查 | [专题 / 引用](history/research/3d-verifiable-tasks-20261120.md) |
| HistCAD | [2602.19171](https://arxiv.org/abs/2602.19171) | 参数编辑与非目标关系保持 | [专题 / 引用](history/research/3d-verifiable-tasks-20261120.md) |
| CAD-Recode | [2412.14042](https://arxiv.org/abs/2412.14042) | 点云到 CAD 代码 | [专题 / 引用](research/3d-and-cad-benchmarks-datasets-27b-boundaries-20261125/README.md) |
| CAD-Coder (MIT Image-to-CAD) | [2505.14646](https://arxiv.org/abs/2505.14646) | MIT 图像转 CadQuery VLM（已与北航 2505.19713 Text-to-CAD 消歧） | [专题 / 引用](research/3d-and-cad-benchmarks-datasets-27b-boundaries-20261125/README.md) |
| AnimWeb-Bench | [2611.09769](https://arxiv.org/abs/2611.09769) | 多文件 Awwwards 级动态网页基准与多维视觉审美评估 | [专题 / 引用](research/cad-2d-sample-study-and-taxonomy-v2-20261126/README.md) |
| Webdev-Bench / WebCoder-27B | [2610.23104](https://arxiv.org/abs/2610.23104) | 多文件前端工程里程碑演进评测架 | [专题 / 引用](research/cad-2d-sample-study-and-taxonomy-v2-20261126/README.md) |
| WebUniverse | [2610.33149](https://arxiv.org/abs/2610.33149) | 多轮 Web Agent 轨迹与自定义许可边界 | [专题 / 引用](3d-animation-agent/docs/THREE-TRACK-DELIVERABLE-SPEC.md) |

## Agent SFT、数据配比与纠偏（47 条）

| 论文 / 笔记中的简称 | arXiv | 关注点 | 阅读记录 |
| --- | --- | --- | --- |
| SWE-Lego | [2601.01426](https://arxiv.org/abs/2601.01426) | 混合数据、步级掩码与课程 | [专题 / 引用](research/agent-sft-lessons-and-data-recipes-20261125/README.md) |
| Step Rejection Fine-Tuning / SRFT | [2605.10674](https://arxiv.org/abs/2605.10674) | 轨迹内的步级质量处理 | [专题 / 引用](research/agent-sft-lessons-and-data-recipes-20261125/README.md) |
| Dependency-Aware Trajectory Refinement | [2609.18417](https://arxiv.org/abs/2609.18417) | 轨迹依赖与冗余裁剪 | [专题 / 引用](research/agent-sft-lessons-and-data-recipes-20261125/README.md) |
| OpenThoughts3 | [2506.04178](https://arxiv.org/abs/2506.04178) | 数据来源、难度与蒸馏消融 | [专题 / 引用](research/agent-sft-lessons-and-data-recipes-20261125/README.md) |
| Kimi-Dev | [2509.23045](https://arxiv.org/abs/2509.23045) | 单轮技能先验与多轮迁移 | [专题 / 引用](research/agent-sft-lessons-and-data-recipes-20261125/README.md) |
| SWE-smith | [2504.21798](https://arxiv.org/abs/2504.21798) | 合成修复题与多样性 | [专题 / 引用](research/agent-sft-lessons-and-data-recipes-20261125/README.md) |
| R2E-Gym | [2504.07164](https://arxiv.org/abs/2504.07164) | 执行环境与验证器 | [专题 / 引用](research/agent-sft-lessons-and-data-recipes-20261125/README.md) |
| SWE-Gym | [2412.21139](https://arxiv.org/abs/2412.21139) | 可执行环境与 Agent 训练 | [专题 / 引用](research/agent-sft-lessons-and-data-recipes-20261125/README.md) |
| SWE-Master | [2602.03411](https://arxiv.org/abs/2602.03411) | 格式、难度与轨迹筛选 | [专题 / 引用](research/agent-sft-lessons-and-data-recipes-20261125/README.md) |
| SWE-rebench | [2505.20411](https://arxiv.org/abs/2505.20411) | 题库采集与污染控制 | [专题 / 引用](research/agent-sft-lessons-and-data-recipes-20261125/README.md) |
| SWE-rebench V2 | [2602.23866](https://arxiv.org/abs/2602.23866) | 题库与验证改进 | [专题 / 引用](research/agent-sft-lessons-and-data-recipes-20261125/README.md) |
| UI-TARS | [2501.12326](https://arxiv.org/abs/2501.12326) | 原生多模态 Agent | [专题 / 引用](research/agent-sft-lessons-and-data-recipes-20261125/README.md) |
| DeepSeek-V3.2 | [2512.02556](https://arxiv.org/abs/2512.02556) | 工具使用中的历史思考 | [专题 / 引用](research/agent-sft-lessons-and-data-recipes-20261125/README.md) |
| Qwen3 Technical Report | [2505.09388](https://arxiv.org/abs/2505.09388) | 思考模式与模板 | [专题 / 引用](research/agent-sft-lessons-and-data-recipes-20261125/README.md) |
| Agent Data Protocol | [2510.24702](https://arxiv.org/abs/2510.24702) | 异构 Agent 数据协议 | [专题 / 引用](research/agent-sft-lessons-and-data-recipes-20261125/README.md) |
| Agent-R | [2501.11425](https://arxiv.org/abs/2501.11425) | 错误定位与纠偏 | [专题 / 引用](research/agent-sft-lessons-and-data-recipes-20261125/README.md) |
| LS-Mixture | [2505.03469](https://arxiv.org/abs/2505.03469) | 长短思考混合 | [专题 / 引用](research/agent-sft-lessons-and-data-recipes-20261125/README.md) |
| SBT | [2505.14604](https://arxiv.org/abs/2505.14604) | 思考预算与停止行为 | [专题 / 引用](research/agent-sft-lessons-and-data-recipes-20261125/README.md) |
| JET | [2509.23392](https://arxiv.org/abs/2509.23392) | 高效思考 | [专题 / 引用](research/agent-sft-lessons-and-data-recipes-20261125/README.md) |
| ThinkDial | [2508.18773](https://arxiv.org/abs/2508.18773) | 可控思考模式 | [专题 / 引用](research/agent-sft-lessons-and-data-recipes-20261125/README.md) |
| AgentDiet | [2509.23586](https://arxiv.org/abs/2509.23586) | 历史轨迹压缩 | [专题 / 引用](research/agent-sft-lessons-and-data-recipes-20261125/README.md) |
| Semantic Early-Stopping | [2606.27009](https://arxiv.org/abs/2606.27009) | 语义收敛与停止 | [专题 / 引用](research/agent-sft-lessons-and-data-recipes-20261125/README.md) |
| SFT-then-RL Outperforms Mixed-Policy Methods | [2604.23747](https://arxiv.org/abs/2604.23747) | 训练阶段与 loss 聚合 | [专题 / 引用](research/agent-sft-lessons-and-data-recipes-20261125/README.md) |
| DFT | [2508.05629](https://arxiv.org/abs/2508.05629) | off-policy token 与微调目标 | [专题 / 引用](research/agent-sft-lessons-and-data-recipes-20261125/README.md) |
| Anchored SFT | [2509.23753](https://arxiv.org/abs/2509.23753) | 分布约束 | [专题 / 引用](research/arxiv-2610.02140/README.md) |
| Tülu 3 | [2411.15124](https://arxiv.org/abs/2411.15124) | 后训练流程与 SFT 定位 | [专题 / 引用](research/agent-sft-lessons-and-data-recipes-20261125/README.md) |
| AgentTuning | [2310.12823](https://arxiv.org/abs/2310.12823) | Agent 数据与通用能力 | [专题 / 引用](research/3d-agent-sft-mix-loss-20261123/README.md) |
| SFT Data Composition | [2310.05492](https://arxiv.org/abs/2310.05492) | 监督数据组成 | [专题 / 引用](research/3d-agent-data-mix-20261121/kimi-report.md) |
| Data Mixing Optimization for SFT | [2508.11953](https://arxiv.org/abs/2508.11953) | 数据混合优化 | [专题 / 引用](research/3d-agent-data-mix-20261121/kimi-report.md) |
| Hephaestus | [2502.06589](https://arxiv.org/abs/2502.06589) | Agent 工具训练 | [专题 / 引用](research/3d-agent-data-mix-20261121/kimi-report.md) |
| DeepSeek-R1 | [2501.12948](https://arxiv.org/abs/2501.12948) | 推理与后训练 | [专题 / 引用](research/3d-agent-data-mix-20261121/kimi-report.md) |
| OpenCUA | [2508.09123](https://arxiv.org/abs/2508.09123) | 多模态计算机操作 Agent 近期 K 帧截图滑窗 SFT 基线 | [专题 / 引用](research/xhs-384k-to-200k-data-adaptation-20261127/archive/2026h2-compaction-literature-deep-dive.md) |
| The Complexity Trap | [2508.21433](https://arxiv.org/abs/2508.21433) | JetBrains 实测确定性工具输出掩码胜过 LLM 滚动摘要且防死循环 | [专题 / 引用](research/xhs-384k-to-200k-data-adaptation-20261127/archive/2026h2-compaction-literature-deep-dive.md) |
| FoldGRPO | [2510.11967](https://arxiv.org/abs/2510.11967) | 早期动态上下文折叠强化学习基线 | [专题 / 引用](research/xhs-384k-to-200k-data-adaptation-20261127/archive/2026h2-compaction-literature-deep-dive.md) |
| FoldAct | [2512.22733](https://arxiv.org/abs/2512.22733) | 上下文折叠动作梯度稀释分离与全上下文自洽约束 | [专题 / 引用](research/xhs-384k-to-200k-data-adaptation-20261127/archive/2026h2-compaction-literature-deep-dive.md) |
| DeNovoSWE | [2606.10728](https://arxiv.org/abs/2606.10728) | 128K SFT 窗口训练 256K/500 轮从零建仓轨迹与坏轮掩码（5.8%→47.2%） | [专题 / 引用](research/xhs-384k-to-200k-data-adaptation-20261127/README.md) |
| SelfCompact | [2606.23525](https://arxiv.org/abs/2606.23525) | 元认知阶段收敛自压缩（排错中途抑制硬切，+5~9 pp） | [专题 / 引用](research/xhs-384k-to-200k-data-adaptation-20261127/README.md) |
| ScaleCUA | [2607.11185](https://arxiv.org/abs/2607.11185) | Visual Context Segmentation 分段视觉滑窗消除单序列失明监督（快 2.83×） | [专题 / 引用](research/xhs-384k-to-200k-data-adaptation-20261127/README.md) |
| PRO-LONG | [2607.20064](https://arxiv.org/abs/2607.20064) | 程序化交互状态日志支撑超长程探索 | [专题 / 引用](research/xhs-384k-to-200k-data-adaptation-20261127/README.md) |
| Context Compaction Theory | [2608.01326](https://arxiv.org/abs/2608.01326) | 通信复杂度下界证明结构化账本优于自由散文摘要 | [专题 / 引用](research/xhs-384k-to-200k-data-adaptation-20261127/README.md) |
| Scroll | [2608.21690](https://arxiv.org/abs/2608.21690) | 将长上下文视为可执行文件系统环境按需检阅 | [专题 / 引用](research/xhs-384k-to-200k-data-adaptation-20261127/README.md) |
| The Compaction Cliff | [2608.22752](https://arxiv.org/abs/2608.22752) | 20 套 Agent 5 轮递归摘要硬约束暴跌至 10% 与首轮硬钉死 Triage | [专题 / 引用](research/xhs-384k-to-200k-data-adaptation-20261127/README.md) |
| ActObs | [2609.20715](https://arxiv.org/abs/2609.20715) | 环境观测 Token SFT 掩码（λ=0 保直出 pass@1 vs λ=1 助 RL 探索） | [专题 / 引用](research/xhs-384k-to-200k-data-adaptation-20261127/README.md) |
| CliffCompaction | [2609.26779](https://arxiv.org/abs/2609.26779) | 确定性截断禁改写与禁递归摘要（省 50% 成本，KernelBench 3.58×） | [专题 / 引用](research/xhs-384k-to-200k-data-adaptation-20261127/README.md) |
| PAIR | [2609.36526](https://arxiv.org/abs/2609.36526) | 197 切点反事实同态续写诊断压缩边界风险稀疏性 | [专题 / 引用](research/xhs-384k-to-200k-data-adaptation-20261127/README.md) |
| AutoCompact | [2610.02163](https://arxiv.org/abs/2610.02163) | 子阶段完成边界主动压缩与单调段切分（SWE +9.2 pp） | [专题 / 引用](research/xhs-384k-to-200k-data-adaptation-20261127/README.md) |
| MemTrace | [2610.04838](https://arxiv.org/abs/2610.04838) | 状态一致溯源记忆锚点折叠过期源码（DeepSWE +21.2 pp） | [专题 / 引用](research/xhs-384k-to-200k-data-adaptation-20261127/README.md) |

## 评估方法与背景引用（16 条）

| 论文 / 笔记中的简称 | arXiv | 关注点 | 阅读记录 |
| --- | --- | --- | --- |
| Evaluating Large Language Models Trained on Code | [2107.03374](https://arxiv.org/abs/2107.03374) | 执行评估与 pass@k | [专题 / 引用](research/3d-agent-evaluation-system-20261122/astra-report.md) |
| τ-bench | [2406.12045](https://arxiv.org/abs/2406.12045) | 工具交互与重复可靠性 | [专题 / 引用](research/3d-agent-evaluation-system-20261122/README.md) |
| Adding Error Bars to Evals | [2411.00640](https://arxiv.org/abs/2411.00640) | 配对、题簇与统计不确定性 | [专题 / 引用](research/3d-agent-evaluation-system-20261122/README.md) |
| LiveCodeBench | [2403.07974](https://arxiv.org/abs/2403.07974) | 代码评测与时间窗口 | [专题 / 引用](research/3d-agent-evaluation-system-20261122/external-report-2.md) |
| Agentic Benchmark Checklist | [2507.02825](https://arxiv.org/abs/2507.02825) | 任务、结果与报告有效性 | [专题 / 引用](research/3d-agent-evaluation-system-20261122/README.md) |
| WorldAuditBench | [2609.40325](https://arxiv.org/abs/2609.40325) | 异常暴露与识别 | [专题 / 引用](research/3d-agent-evaluation-system-20261122/README.md) |
| Training Alignment Auditors via RL | [2608.25460](https://arxiv.org/abs/2608.25460) | 审计 Agent 与反馈 | [专题 / 引用](research/3d-agent-openai-anthropic-reading-notes-20261121.md) |
| Language Models are Few-Shot Learners | [2005.14165](https://arxiv.org/abs/2005.14165) | 数据组成背景 | [专题 / 引用](research/3d-agent-data-mix-20261121/astra-report.md) |
| InstructGPT | [2203.02155](https://arxiv.org/abs/2203.02155) | 监督与偏好训练背景 | [专题 / 引用](research/3d-agent-data-mix-20261121/kimi-report.md) |
| GPT-4 Technical Report | [2303.08774](https://arxiv.org/abs/2303.08774) | 模型评估背景 | [专题 / 引用](research/3d-agent-data-mix-20261121/kimi-report.md) |
| LLaMA | [2302.13971](https://arxiv.org/abs/2302.13971) | 来源份额与重复曝光 | [专题 / 引用](research/3d-agent-sft-mix-loss-20261123/README.md) |
| LIMA | [2305.11206](https://arxiv.org/abs/2305.11206) | 监督质量与多样性 | [专题 / 引用](research/3d-agent-sft-hparams-aodi-selection-20261123/main-report.md) |
| D4 | [2308.12284](https://arxiv.org/abs/2308.12284) | 去重、多样化与重复 | [专题 / 引用](research/3d-agent-sft-hparams-aodi-selection-20261123/main-report.md) |
| DataComp-LM | [2406.11794](https://arxiv.org/abs/2406.11794) | 受控数据比较 | [专题 / 引用](research/3d-agent-sft-hparams-aodi-selection-20261123/main-report.md) |
| FineWeb | [2406.17557](https://arxiv.org/abs/2406.17557) | 数据筛选与消融 | [专题 / 引用](research/3d-agent-sft-hparams-aodi-selection-20261123/main-report.md) |
| arXiv:2505.08686 | [2505.08686](https://arxiv.org/abs/2505.08686) | 新精读笔记与大厂技术报告中的方法/基准背景引用 | [专题 / 引用](research/arxiv-2505.19713/README.md) |

## 非 arXiv 材料、RSI 开源体系与大厂工程博客

### 全模型答错（Negative Zero-Variance）难题回收、Critique/Hint 蒸馏与 CoT 忠实性专题（2026-12-09 新增）

| 论文 / 开源项目 | 编号 / 仓库链接 | 发表时间 | 核心关注点 | 笔记入口 |
| --- | --- | :---: | --- | --- |
| **RSTG** (*Distill Where You Fail: Recovering Learning Signals of Negative RL-Groups from Adaptive Teacher Guidance*) | [arXiv:2608.00782](https://arxiv.org/abs/2608.00782) | 2026.08 | 面向 GRPO 全错组（negative zero-variance）按教师置信度加权做高熵/大散度 token 级 OPD + 教师 SFT（数学 `+4.02%`、代码 `+3.05%`），并揭示无差别蒸馏的探索坍塌与负优势压制 | [01 · 文献核验与机制盲区](research/all-wrong-problem-recovery-20261209/01_literature_verification_and_gap_analysis.md) |
| **PS-OPSD** (*Is More Privileged Information Better? From Solution Traces to Problem-Solving Structure in Self-Distilled Reasoning*) | [arXiv:2608.01589](https://arxiv.org/abs/2608.01589) | 2026.08 | 用轨迹锚定的四元组结构化提示（Initial State / Goal / Constraints / Transition Path）替代完整参考解做 OPSD，消除不可迁移枢轴 token（1.7B/4B/8B `Avg@12` `43.12% / 64.32% / 65.40%`） | [01 · 文献核验与机制盲区](research/all-wrong-problem-recovery-20261209/01_literature_verification_and_gap_analysis.md) |
| **CCSD** (*A Privileged Teacher That Only Scores Cannot Search: Critique-Conditioned On-Policy Self-Distillation for Reasoning*) | [arXiv:2610.13744](https://arxiv.org/abs/2610.13744) | 2026.10 | 证明仅看答案打分无法搜索定位最早错因；先显式生成 localized critique 再条件化蒸馏，显著提升出错后 `Wait`/`But`/`Actually` 回溯转移概率 | [01 · 文献核验与机制盲区](research/all-wrong-problem-recovery-20261209/01_literature_verification_and_gap_analysis.md) |
| **SSR (Steer, Don't Tell)** (*Breaking Reasoning Plateaus with Reachability-Aligned Self-Distillation*) | [arXiv:2611.00796](https://arxiv.org/abs/2611.00796) | 2026.10 | 提出 Student-Support Projection 将特权教师分布投影到学生局部可达动作子空间，`pass@64=0` 难题免微调恢复 `74.6%` 可学轨迹、续训 RL 净涨 `+4.9 pct` | [01 · 文献核验与机制盲区](research/all-wrong-problem-recovery-20261209/01_literature_verification_and_gap_analysis.md) |
| **SD-Zero** (*Self-Distillation Zero: Self-Revision Turns Binary Rewards into Dense Supervision*) | [arXiv:2604.12002](https://arxiv.org/abs/2604.12002) | 2026.04 | 将二值结果奖励转化为 Generator/Reviser 自修正与 OPSD 密集信号；同时标明在 Long-CoT 探索型模型上易将正常探索误判为逻辑错而掉点 | [01 · 文献核验与机制盲区](research/all-wrong-problem-recovery-20261209/01_literature_verification_and_gap_analysis.md) |
| **Purified OPSD** (*On-Policy Self-Distillation Without Losing How to Think*) | [arXiv:2607.02234](https://arxiv.org/abs/2607.02234) | 2026.07 | 揭示 Long-CoT 思考模型直接条件化参考解产生的 Reference-Induced Shortcut 压制反思行为，提出基于 PMI 净残差的提纯蒸馏 | [01 · 文献核验与机制盲区](research/all-wrong-problem-recovery-20261209/01_literature_verification_and_gap_analysis.md) |
| **Privileged Self-Practice (PSP)** (*From Self-Distillation to Self-Practice: Privileged Information for Multi-Turn Agents*) | [arXiv:2609.29051](https://arxiv.org/abs/2609.29051) | 2026.09 | 实证训练态直接注入特权信息诱发 “Confidence Without Information” 掉破基座；改为采样态修复提示 + 无特权 RL 验证训练，AppWorld/SWE-bench `+7%` 至 `+58%` | [01 · 文献核验与机制盲区](research/all-wrong-problem-recovery-20261209/01_literature_verification_and_gap_analysis.md) |
| **RAVR** (*Reference-Answer-guided Variational Reasoning for Large Language Models*) | [arXiv:2510.25206](https://arxiv.org/abs/2510.25206) | 2025.10 | 从变分推断阐明答案条件化仅应作为提案分布（Variational Proposal），必须配合分布内校正与无特权验证，不可直接当作前向金标 SFT | [01 · 文献核验与机制盲区](research/all-wrong-problem-recovery-20261209/01_literature_verification_and_gap_analysis.md) |
| **Provable Benefits of RLVR over SFT** (*Learning to Backtrack Efficiently*) | [arXiv:2606.22938](https://arxiv.org/abs/2606.22938) | 2026.06 | 将 CoT 建模为图搜索，证明纯最短正轨 SFT 无法习得死胡同高效回溯，决定不可强榨所有全错难题进 SFT，应留作 RLVR 种子池 | [01 · 文献核验与机制盲区](research/all-wrong-problem-recovery-20261209/01_literature_verification_and_gap_analysis.md) |
| **Reasoning Models Don't Always Say What They Think** | [arXiv:2505.05410](https://arxiv.org/abs/2505.05410) | 2025.05 | 证明推理模型实际利用 Hint 得出答案时，CoT 显式提及 Hint 比例常低于 `20%–40%`——确立“仅正则清洗泄漏词远远不够”的防跳步红线 | [01 · 文献核验与机制盲区](research/all-wrong-problem-recovery-20261209/01_literature_verification_and_gap_analysis.md) |
| **Prefix-RFT / LUFFY / SRCL** | [2507.01679](https://arxiv.org/abs/2507.01679) · [2504.14945](https://arxiv.org/abs/2504.14945) · [2609.30652](https://arxiv.org/abs/2609.30652) | 2025.04–2026.09 | 专家短前缀跨过 0 奖励壁垒与分布兼容原则，及 `SRCL` 无特权分布内精炼消除 Hint 痕迹与跨家族偏移 | [01 · 文献核验与机制盲区](research/all-wrong-problem-recovery-20261209/01_literature_verification_and_gap_analysis.md) |

### RSI 蓝队（评测与基准演化）、无标注元评测门禁与 IRT 自适应选测专题（2026-12-07 新增）

| 论文 / 开源项目 | 编号 / 仓库链接 | 发表时间 | 核心关注点 | 笔记入口 |
| --- | --- | :---: | --- | --- |
| **Benchmark Factory** (*Agentic Benchmark Creation via Dataset Curation and Label-Free Quality Anchors*) | [arXiv:2611.18890](https://arxiv.org/abs/2611.18890) | 2026.11 | Meta 自主造题闭环：无状态单步 `Ralph Loop`、`80/20` Hash `hill-climb/holdout` 隔离、梯队单调性（$\delta=0.05$，零假设假通过 $\le 1.4\%$）与难度带 $[0.10,0.85]$ 无标注锚点及冻结 Grader 5 级修题序 | [01 · 三大陷阱与元审计](research/blue-team-benchmark-evolution-20261207/01_local_eval_forensics_and_three_traps.md) |
| **StressEval** (*Failure-Driven Dynamic Benchmarking for Knowledge-Intensive Reasoning*) | [arXiv:2605.01939](https://arxiv.org/abs/2605.01939) | 2026.05 (IJCAI'26) | 失败驱动难度卡 $\Psi_i=(\text{Bottleneck Step}, \text{Trigger})$ + 原子知识黑盒 vs 虚构实体虚拟知识源推理骨架双视角解耦合成 | [02 · 四条造数范式](research/blue-team-benchmark-evolution-20261207/02_four_synthesis_paradigms_deep_dive.md) |
| **BenchBench** (*Benchmarking Automated Benchmark Generation*) | [arXiv:2603.20807](https://arxiv.org/abs/2603.20807) · [IBM/benchbench](https://github.com/IBM/benchbench) ([2407.13696](https://arxiv.org/abs/2407.13696)) | 2026.03 (KDD'26) | 16.7K 题 `Designer × Answerer` 二维矩阵审计：揭示出题力与答题力仅 $\rho \approx 0.37$，坏题率与区分度强负相关 $r \approx -0.62$ | [01 · 三大陷阱与元审计](research/blue-team-benchmark-evolution-20261207/01_local_eval_forensics_and_three_traps.md) |
| **Benchmark²** (*Systematic Evaluation of LLM Benchmarks*) | [arXiv:2601.03986](https://arxiv.org/abs/2601.03986) | 2026.01 | 提出跨基准一致性 `CBRC`、区分度 `DS` 与同家族能力对齐偏离度 `CAD`（$\lambda=12$），精选 35% 题目保留 $\tau=0.93$ 排序 | [03 · 准入门禁与 IRT](research/blue-team-benchmark-evolution-20261207/03_meta_eval_gates_and_irt_lifecycle.md) |
| **Spec-Test Coverage Gap (STCG)** (*Detecting Overspecified Tests in SWE-Bench-Style Benchmarks*) | [arXiv:2611.31839](https://arxiv.org/abs/2611.31839) · [ObviAvi/Spec-Test-Coverage-Gap](https://github.com/ObviAvi/Spec-Test-Coverage-Gap) | 2026.11 | 补齐无标注锚点盲区：隐藏 `gold_patch` 的双家族去锚定静态审计揪出 Verified `23%` / Pro `35%` 过严坏题（召回 `89%`，`FPR=4%`） | [03 · 准入门禁与 IRT](research/blue-team-benchmark-evolution-20261207/03_meta_eval_gates_and_irt_lifecycle.md) |
| **ExLabel** (*Well-Specified and Well-Tested? Assessing SWE Datasets with a Self-Evolving Agent*) | [arXiv:2610.39417](https://arxiv.org/abs/2610.39417) · [ZJU-CTAG/ExLabel](https://github.com/ZJU-CTAG/ExLabel) | 2026.10 | `BM25+Dense` 自演化判例经验库审计任务清晰度与测试覆盖度（清晰度 `FPR=3.3%`，过滤后微调 Verified `+21.7 pp`） | [03 · 准入门禁与 IRT](research/blue-team-benchmark-evolution-20261207/03_meta_eval_gates_and_irt_lifecycle.md) |
| **Fluid Benchmarking & tinyBenchmarks** (*Psychometric Adaptive LM Evaluation*) | [arXiv:2509.11106](https://arxiv.org/abs/2509.11106) · [allenai/fluid-benchmarking](https://github.com/allenai/fluid-benchmarking) · [2402.14992](https://arxiv.org/abs/2402.14992) | 2025.09 (COLM'25) | Apache-2.0 2PL IRT 潜能力空间与最大 Fisher 信息动态选题（MMLU 仅用 `1/50` 题量即取得更高外部效度与更低跨步方差） | [03 · 准入门禁与 IRT](research/blue-team-benchmark-evolution-20261207/03_meta_eval_gates_and_irt_lifecycle.md) |
| **Can We Trust IRT for AI Evaluation? & Auditing Benchmarks with IRT** | [arXiv:2607.15190](https://arxiv.org/abs/2607.15190) · [2605.30504](https://arxiv.org/abs/2605.30504) · [2606.20626](https://arxiv.org/abs/2606.20626) | 2026.05–10 (NeurIPS'26 / EMNLP'26) | 18,000 次仿真划定 IRT 红线：$N \le 30$ 模型时任何估计器均无法恢复 2PL 参数（$r<0.50$），必须 $N \ge 100$ 且过 ADEMP 自恢复检验 | [03 · 准入门禁与 IRT](research/blue-team-benchmark-evolution-20261207/03_meta_eval_gates_and_irt_lifecycle.md) |
| **After Benchmark Saturation** (*Evaluating Model Capabilities After Benchmark Saturation*) | [arXiv:2610.20667](https://arxiv.org/abs/2610.20667) · [Mamiglia/scalable-capability-evaluation](https://github.com/Mamiglia/scalable-capability-evaluation) | 2026.10 | 在满分饱和题目仅凭正确求解轨迹（推理链+工具调用成对评判）预测未饱和难题能力，误差较准确率基线降低 `5.27×` | [03 · 准入门禁与 IRT](research/blue-team-benchmark-evolution-20261207/03_meta_eval_gates_and_irt_lifecycle.md) |
| **AgencyBench-V2** (*Benchmarking Autonomous Agents in 1M-Token Real-World Contexts*) | [arXiv:2601.11044](https://arxiv.org/abs/2601.11044) · [GAIR-NLP/AgencyBench](https://github.com/GAIR-NLP/AgencyBench) | 2026.01 (ACL'26) | MIT 协议 32 场景 / 138 任务（含 3D 太阳系 WebGL 5 子任务）：用户模拟反馈 + `window.app.*` 只读遥测钩子 + Docker 远程沙盒混合验真 | [02 · 四条造数范式](research/blue-team-benchmark-evolution-20261207/02_four_synthesis_paradigms_deep_dive.md) |
| **SWE-bench-Live / SWE-Bench++ / SWE-Bench Pro V2 / Harness Advantage Audit** | [2505.23419](https://arxiv.org/abs/2505.23419) · [2512.17419](https://arxiv.org/abs/2512.17419) · [2610.24206](https://arxiv.org/abs/2610.24206) · [2612.00693](https://arxiv.org/abs/2612.00693) | 2025.05–2026.12 | `RepoLaunch` 实时 PR 挖题、模板约束 Dockerfile（`+137%` 良率）+ `Base/Before/After` 三态差分预言机与模型×Harness 差分混杂审计 | [02 · 四条造数范式](research/blue-team-benchmark-evolution-20261207/02_four_synthesis_paradigms_deep_dive.md) |
| **DyVal / DyVal 2 / DyCodeEval / VeriWorld** (*Programmatic & Metamorphic Dynamic Eval*) | [2309.17167](https://arxiv.org/abs/2309.17167) · [2402.14865](https://arxiv.org/abs/2402.14865) · [2503.04149](https://arxiv.org/abs/2503.04149) · [2611.30226](https://arxiv.org/abs/2611.30226) | 2023.09–2026.11 | DAG 拓扑复杂度受控造题、算法内核与场景语境蜕变解耦（ICML'25）及 3D 交互空间 Visual/Structured/Combined 三通道诊断 | [02 · 四条造数范式](research/blue-team-benchmark-evolution-20261207/02_four_synthesis_paradigms_deep_dive.md) |
| **EvoProbe / SEBGen / AutoBencher / Embodied-BenchForge / Bloom & Petri / LiveBench / Arena-Hard** | [2610.19433](https://arxiv.org/abs/2610.19433) · `10.20944/preprints202609.1250.v1` · [2407.08351](https://arxiv.org/abs/2407.08351) · [2609.13082](https://arxiv.org/abs/2609.13082) · [safety-research/bloom](https://github.com/safety-research/bloom) · [2406.19314](https://arxiv.org/abs/2406.19314) · [2406.11939](https://arxiv.org/abs/2406.11939) | 2024.06–2026.10 | 阶段到达率瓶颈再生与 10 条可验证出题纪律、ZPD 五维探索价值演化、产物依赖图局部回滚修复与行为定向评测集自动扩增 | [02 · 四条造数范式](research/blue-team-benchmark-evolution-20261207/02_four_synthesis_paradigms_deep_dive.md) |
| **Model or Harness? / Contamination Taxonomy / Beyond Goodhart / ToolMaze / Failure as a Process / Patchwork** | [2607.28802](https://arxiv.org/abs/2607.28802) · [2608.29463](https://arxiv.org/abs/2608.29463) · [2606.07805](https://arxiv.org/abs/2606.07805) · [2606.05806](https://arxiv.org/abs/2606.05806) · [2607.09510](https://arxiv.org/abs/2607.09510) · [2607.08981](https://arxiv.org/abs/2607.08981) | 2026.06–08 | 41 类故障 `repair_owner` 归属分流、5 层防泄露分类学、工具异常恢复压力测试与早发认知偏离步定位 | [04 · 蓝队架构规格](research/blue-team-benchmark-evolution-20261207/04_minimal_blue_team_architecture_spec.md) |

### GAIR-NLP 数据工程、自主数据清理 Agent 与 3D 轨迹手术专题（2026-12-07 新增）

| 论文 / 开源项目 | 编号 / 仓库链接 | 发表时间 | 核心关注点 | 笔记入口 |
| --- | --- | :---: | --- | --- |
| **ProX** (*Programming Every Example: Lifting Pre-training Data Quality Like Experts at Scale*) | [arXiv:2409.17115](https://arxiv.org/abs/2409.17115) · [GAIR-NLP/ProX](https://github.com/GAIR-NLP/ProX) | 2024.09 | 将文档/片段清洗编译为小型可执行 DSL 算子（Apache-2.0），为 `3D-ProX` 轨迹手术原语提供直接蓝本 | [02 · GAIR 数据 Agent](research/3d-sft-data-cleaning-agent-20261207/02_gair_nlp_data_agents_deep_dive.md) |
| **daVinci-LLM** (*daVinci-LLM: Towards the Science of Pretraining*) | [arXiv:2603.27164](https://arxiv.org/abs/2603.27164) | 2026.03 | 8T 精炼语料训练 `daVinci-LLM-3B`（均分 `51.72` 反超 `OLMo-3 7B` `51.65`，MATH `62.80` vs `39.60`），验证高质量数据演化杠杆 | [00 · GAIR 核查](research/3d-sft-data-cleaning-agent-20261207/00_gair_factcheck_and_opensource_inventory.md) |
| **MegaScience** (*Pushing the Frontiers of Post-Training Datasets for Science Reasoning*) | [arXiv:2507.16812](https://arxiv.org/abs/2507.16812) · [GAIR-NLP/MegaScience](https://github.com/GAIR-NLP/MegaScience) | 2025.07 | 科学后训练数据去污、参考答案提取与规模验证管线（代码 Apache-2.0，关联 HF 数据集 CC-BY-NC-SA-4.0） | [02 · GAIR 数据 Agent](research/3d-sft-data-cleaning-agent-20261207/02_gair_nlp_data_agents_deep_dive.md) |
| **DatasetResearch** (*Benchmarking Agent Systems for Demand-Driven Dataset Discovery*) | [arXiv:2508.06960](https://arxiv.org/abs/2508.06960) · [GAIR-NLP/DatasetResearch](https://github.com/GAIR-NLP/DatasetResearch) | 2025.08 | 需求驱动数据发现 Agent 评测基准与三维度下游微调代理检验范式（Apache-2.0） | [02 · GAIR 数据 Agent](research/3d-sft-data-cleaning-agent-20261207/02_gair_nlp_data_agents_deep_dive.md) |
| **LIMO** (*Less is More for Reasoning*) | [arXiv:2502.03387](https://arxiv.org/abs/2502.03387) · [GAIR-NLP/LIMO](https://github.com/GAIR-NLP/LIMO) | 2025.02 | 以 `817`（`LIMO-v2` `800`）条精选难例推理轨迹激发强基座长链推理，奠定少样本精选范式 | [02 · GAIR 数据 Agent](research/3d-sft-data-cleaning-agent-20261207/02_gair_nlp_data_agents_deep_dive.md) |
| **LIMR** (*Less is More for RL Scaling*) | [arXiv:2502.11886](https://arxiv.org/abs/2502.11886) · [GAIR-NLP/LIMR](https://github.com/GAIR-NLP/LIMR) | 2025.02 | 提出学习曲线对齐得分公式（`8,523 → 1,389`），筛选对 RL 增益边际贡献最高的训练子集 | [02 · GAIR 数据 Agent](research/3d-sft-data-cleaning-agent-20261207/02_gair_nlp_data_agents_deep_dive.md) |
| **LIMI** (*Less is More for Agency*) | [arXiv:2509.17567](https://arxiv.org/abs/2509.17567) · [GAIR-NLP/LIMI](https://github.com/GAIR-NLP/LIMI) | 2025.09 | 仅用 `78` 条专家多轮 `(m,t,o)` 轨迹将 `Qwen3-32B` AgencyBench 从 `8.4%` 拉升至 `20.5%`（旗舰 `73.5%`），确立 Agency Efficiency Principle | [02 · GAIR 数据 Agent](research/3d-sft-data-cleaning-agent-20261207/02_gair_nlp_data_agents_deep_dive.md) |
| **OctoThinker** (*Mid-training Incentivizes Reinforcement Learning Scaling*) | [arXiv:2506.20512](https://arxiv.org/abs/2506.20512) | 2025.06 | 实证中训数据形态决定后续 RLVR 缩放斜率与推理稳定度 | [00 · GAIR 核查](research/3d-sft-data-cleaning-agent-20261207/00_gair_factcheck_and_opensource_inventory.md) |
| **daVinci-Dev** (*Agent-native Mid-training for Software Engineering*) | [arXiv:2601.18418](https://arxiv.org/abs/2601.18418) · [GAIR-NLP/daVinci-Dev](https://github.com/GAIR-NLP/daVinci-Dev) | 2026.01 (ICML'26 Oral) | `~4.1M` 上下文 PR 与可执行环境轨迹的 Agent 原生中训数据管线（Apache-2.0） | [02 · GAIR 数据 Agent](research/3d-sft-data-cleaning-agent-20261207/02_gair_nlp_data_agents_deep_dive.md) |
| **DeepResearcher** (*Scaling Deep Research via RL in Real-world Environments*) | [arXiv:2504.03160](https://arxiv.org/abs/2504.03160) | 2025.04 | 真实互联网环境端到端多轮搜索与推理强化学习基线 | [00 · GAIR 核查](research/3d-sft-data-cleaning-agent-20261207/00_gair_factcheck_and_opensource_inventory.md) |
| **SR-Scientist** (*Scientific Equation Discovery With Agentic AI*) | [arXiv:2510.11661](https://arxiv.org/abs/2510.11661) | 2025.10 | 代码沙盒经验池驱动的自主科学方程发现 Agent 闭环 | [00 · GAIR 核查](research/3d-sft-data-cleaning-agent-20261207/00_gair_factcheck_and_opensource_inventory.md) |
| **MED (Vision Tool-Use Diagnosis)** (*What Does Vision Tool-Use RL Really Learn?*) | [arXiv:2602.01334](https://arxiv.org/abs/2602.01334) · [GAIR-NLP/Med](https://github.com/GAIR-NLP/Med) | 2026.02 (ICML'26) | 提出 4 项分解恒等式（`Call Gain / Schema Gain / Call Harm / Schema Harm`），剥离形式化看图调用与真实视觉纠错增益（MIT） | [02 · GAIR 数据 Agent](research/3d-sft-data-cleaning-agent-20261207/02_gair_nlp_data_agents_deep_dive.md) |
| **CurateEvo** (*Data-Curation Evolving for Agentic Post-Training*) | [arXiv:2607.06140](https://arxiv.org/abs/2607.06140) | 2026.07 | 面向 Agent 后训练的可执行数据策展算子自主演化闭环，避免纯文本改写破坏代码语义 | [03 · 前沿清理横评](research/3d-sft-data-cleaning-agent-20261207/03_frontier_data_cleaning_agents_2025_2026.md) |
| **RefFree-Agentic-Cleaning** (*Agentic Data Cleaning Without a Clean Reference*) | [arXiv:2608.14765](https://arxiv.org/abs/2608.14765) | 2026.08 | 实证无干净参考下的 Agent 数据清理权衡：确定性画像先行（F1 `0.561` vs 盲审 `0.421`）显著抑制误删 | [03 · 前沿清理横评](research/3d-sft-data-cleaning-agent-20261207/03_frontier_data_cleaning_agents_2025_2026.md) |
| **LoRA Code-Agent Trajectory Curation** (*Systematic Evaluation of Trajectory Data Curation*) | [arXiv:2607.17205](https://arxiv.org/abs/2607.17205) | 2026.07 | 系统评测代码 Agent 轨迹筛选对 LoRA 微调的影响，量化错误重试占比对泛化的主导作用 | [03 · 前沿清理横评](research/3d-sft-data-cleaning-agent-20261207/03_frontier_data_cleaning_agents_2025_2026.md) |
| **TRIM** (*Reducing AI-Generated CodeSlop via Agent Trajectory Minimization*) | [arXiv:2607.18161](https://arxiv.org/abs/2607.18161) | 2026.07 | 通过代理轨迹最小化切除冗余试错与 CodeSlop 废代码 | [03 · 前沿清理横评](research/3d-sft-data-cleaning-agent-20261207/03_frontier_data_cleaning_agents_2025_2026.md) |
| **RSR** (*Scaling Trajectories for Complex Tasks through Recursive Self-Rewrite*) | [arXiv:2610.02826](https://arxiv.org/abs/2610.02826) | 2026.10 | 同源 `Qwen3.8-27B` 上验证“提炼 Runbook → 防泄露 Critic → 全新沙盒重放”的递归自重写净化流水线 | [03 · 前沿清理横评](research/3d-sft-data-cleaning-agent-20261207/03_frontier_data_cleaning_agents_2025_2026.md) |
| **Data-Juicer 2.0 & DJ-Agents** (*Cloud-Scale Adaptive Data Processing*) | [arXiv:2501.14755](https://arxiv.org/abs/2501.14755) · [datajuicer/data-juicer-agents](https://github.com/datajuicer/data-juicer-agents) | 2024.12 | Apache-2.0 多模态数据算子库与 `ToolSpec` + 三层上下文压缩 Agent 编排范式 | [03 · 前沿清理横评](research/3d-sft-data-cleaning-agent-20261207/03_frontier_data_cleaning_agents_2025_2026.md) |
| **VideoPkg** (*Bringing Code-as-Action to Small Video Agents*) | [arXiv:2612.06392](https://arxiv.org/abs/2612.06392) | 2026.12 | 小参数多模态 Code-as-Action Agent 的视觉失败步掩码与恢复步监督协议 | [04 · 3D 评估与手术](research/3d-sft-data-cleaning-agent-20261207/04_3d_trajectory_quality_metric_and_surgical_cleaning.md) |
| **MicroMouse** (*Masking Harmful Supervision in Long CoT via Relative Potential*) | [arXiv:2611.02710](https://arxiv.org/abs/2611.02710) | 2026.11 | 基于相对势能识别并掩蔽长 CoT 中的有害监督段落，同时保留前后文诊断链 | [04 · 3D 评估与手术](research/3d-sft-data-cleaning-agent-20261207/04_3d_trajectory_quality_metric_and_surgical_cleaning.md) |
| **CLEANER / Curation-Bench / SOPD / FLARE** | [2601.15141](https://arxiv.org/abs/2601.15141) · [2606.04261](https://arxiv.org/abs/2606.04261) · [2608.16333](https://arxiv.org/abs/2608.16333) · [2609.23808](https://arxiv.org/abs/2609.23808) | 2026.01–09 | 自适应回滚自净化（SAAR）、通用 Agent 数据策展基准、步骤级在线纠偏蒸馏（SOPD）与全生命周期密集因果监督（FLARE） | [03 · 前沿清理横评](research/3d-sft-data-cleaning-agent-20261207/03_frontier_data_cleaning_agents_2025_2026.md) |
| **CalibratedRubric / ReVISE / ConCAD / SceneEval / ArtifactsBench / Ortho2CAD / BlenderGym** | [2607.29252](https://arxiv.org/abs/2607.29252) · [2608.29374](https://arxiv.org/abs/2608.29374) · [2609.34494](https://arxiv.org/abs/2609.34494) · [2503.14756](https://arxiv.org/abs/2503.14756) · [2507.04952](https://arxiv.org/abs/2507.04952) · [2607.08891](https://arxiv.org/abs/2607.08891) · [2504.01786](https://arxiv.org/abs/2504.01786) | 2025.03–2026.09 | Beta-Bernoulli 裁判金标校准（$\kappa: 0.604\to 0.743$）、视觉自省接地审计、参数化 CAD 约束覆盖、3D 场景几何评测与交互渲染核验 | [04 · 3D 评估与手术](research/3d-sft-data-cleaning-agent-20261207/04_3d_trajectory_quality_metric_and_surgical_cleaning.md) |
| **XMAS / LESS / DINOv2 / Depth Anything V2 / SigLIP 2** | [2510.01454](https://arxiv.org/abs/2510.01454) · [2402.04333](https://arxiv.org/abs/2402.04333) · [2304.07193](https://arxiv.org/abs/2304.07193) · [2406.09414](https://arxiv.org/abs/2406.09414) · [2502.14786](https://arxiv.org/abs/2502.14786) | 2023.04–2025.10 | 低成本梯度/影响力数据选种与 Stage 2 零 API 费多视角一致性、单目相对深度及图文语义冻结编码器 | [04 · 3D 评估与手术](research/3d-sft-data-cleaning-agent-20261207/04_3d_trajectory_quality_metric_and_surgical_cleaning.md) |

### 2026 H2 后 SFT 强化学习（Rubric/VLM、低秩 LoRA/OPD、多轮 3D Agent、RL 基建）与 Qwen4 MoE 迁移专题（2026-12-05 新增）

| 论文 / 开源项目 | 编号 / 仓库链接 | 发表时间 | 核心关注点 | 笔记入口 |
| --- | --- | :---: | --- | --- |
| **Swap-Pair** (*One Worse Image Flips the Winner: Candidate-Set Sensitivity of Multimodal Judges*) | [arXiv:2611.38264](https://arxiv.org/abs/2611.38264) | 2026.11 | 证实多图 Listwise 组内直排存在显著候选集敏感性（无关差图翻转冠亚军），提出局部 `Swap-Pair` 交换对奖励 | [02 · Rubric/VLM RL](research/post-sft-rl-h2-2026-20261205/02_rubric_vlm_rl_h2_2026.md) |
| **ProRubric** (*Scoring Higher, Answering Worse: Mitigating Reward Hacking via Protocol-Level Rubrics*) | [arXiv:2609.38847](https://arxiv.org/abs/2609.38847) | 2026.09 | 揭示线性加权 Rubric 可被次要条款“买分”绕过核心缺陷，改为协议级合取门控+一票否决（`+10.8` 分） | [02 · Rubric/VLM RL](research/post-sft-rl-h2-2026-20261205/02_rubric_vlm_rl_h2_2026.md) |
| **FORK (Eat Your Precision)** (*Precision Objective Mitigates Reward Hacking in Rubric-based RL*) | [arXiv:2610.33512](https://arxiv.org/abs/2610.33512) | 2026.10 | 在 Rubric RL 中引入精确度（Precision）惩罚项抑制“过度生成凑条目”与冗余代码膨胀 | [02 · Rubric/VLM RL](research/post-sft-rl-h2-2026-20261205/02_rubric_vlm_rl_h2_2026.md) |
| **Rubric Dropout** (*A Simple Way to Mitigate Reward Hacking in Rubric-Based RL*) | [arXiv:2608.11669](https://arxiv.org/abs/2608.11669) | 2026.08 | 每步组内共享随机丢弃 `30%–50%` 子条款，零域内损逆转 OOD 金标暴跌（`+6–7` 分） | [02 · Rubric/VLM RL](research/post-sft-rl-h2-2026-20261205/02_rubric_vlm_rl_h2_2026.md) |
| **Which Loopholes Get Found?** (*Predicting Reward Hacking of LLM Judges Before RL Training*) | [arXiv:2611.29651](https://arxiv.org/abs/2611.29651) | 2026.11 | 训练前用 `Exposure = 初始策略倾向 × 裁判 FPR` 精准预测 GRPO 首个被利用漏洞（`12/12` 命中） | [02 · Rubric/VLM RL](research/post-sft-rl-h2-2026-20261205/02_rubric_vlm_rl_h2_2026.md) |
| **GRAFT** (*Gradient Routing Localizes and Removes Unintended Behaviors in RL*) | [arXiv:2610.17062](https://arxiv.org/abs/2610.17062) | 2026.10 | 通过梯度路由将 RL 中非预期刷分行为局部化并定向移除 | [02 · Rubric/VLM RL](research/post-sft-rl-h2-2026-20261205/02_rubric_vlm_rl_h2_2026.md) |
| **Probe Judges** (*Small Language Models as Judges for Rubric-Based RL*) | [arXiv:2608.30005](https://arxiv.org/abs/2608.30005) | 2026.08 | 小裁判用于 Rubric-RL 的边界与置信度/影子裁判校准协议 | [02 · Rubric/VLM RL](research/post-sft-rl-h2-2026-20261205/02_rubric_vlm_rl_h2_2026.md) |
| **More Convincing, Not More Correct** (*Self-Play Reward Hacking of Reference-Free Judges*) | [arXiv:2607.05904](https://arxiv.org/abs/2607.05904) | 2026.07 | 量化无参考裁判在自博弈 RL 下的“更会辩解而非更正确”偏移及预提交锚点防线 | [02 · Rubric/VLM RL](research/post-sft-rl-h2-2026-20261205/02_rubric_vlm_rl_h2_2026.md) |
| **Judging to Improve** (*A De-biased VLM-as-3D-Judge Protocol*) | [arXiv:2606.20364](https://arxiv.org/abs/2606.20364) | 2026.06 | 面向多视角 3D 渲染评测的去偏 VLM-as-3D-Judge 协议 | [02 · Rubric/VLM RL](research/post-sft-rl-h2-2026-20261205/02_rubric_vlm_rl_h2_2026.md) |
| **Structure Over Scale** (*Rethinking Adaptation for RLVR*) | [arXiv:2611.27148](https://arxiv.org/abs/2611.27148) | 2026.11 | 发现冷启动 GRPO LoRA 高秩坍缩（`r=64` `73.1%` → `r=128` `4.7%`）；DoRA 消除坍缩并持平/超越全参 | [03 · 低秩 LoRA/OPD](research/post-sft-rl-h2-2026-20261205/03_low_rank_rl_antiforgetting_h2_2026.md) |
| **The Intruder Threshold** (*A Spectral Law for LoRA Fine-Tuning*) | [arXiv:2607.23711](https://arxiv.org/abs/2607.23711) | 2026.07 | 给出按层频谱入侵阈值解析律并在 SSM/混合架构上验证按层 `alpha_pattern` 护栏 | [03 · 低秩 LoRA/OPD](research/post-sft-rl-h2-2026-20261205/03_low_rank_rl_antiforgetting_h2_2026.md) |
| **CPO** (*RL Forgets! Towards Continual Policy Optimization*) | [arXiv:2607.04364](https://arxiv.org/abs/2607.04364) | 2026.07 | 在多模态 `MRCL` 基准证实 RLVR 同样会遗忘，提出持续策略优化保护多模态对齐层 | [03 · 低秩 LoRA/OPD](research/post-sft-rl-h2-2026-20261205/03_low_rank_rl_antiforgetting_h2_2026.md) |
| **ReMind** (*Learning to Solve, Forgetting to Retain: Correct-Set Turnover in RLVR*) | [arXiv:2606.03087](https://arxiv.org/abs/2606.03087) | 2026.06 | 量化小池 RLVR 的“学新忘旧”周转，用 `10–15%` 零额外采样已掌握题复习守住旧能力 | [03 · 低秩 LoRA/OPD](research/post-sft-rl-h2-2026-20261205/03_low_rank_rl_antiforgetting_h2_2026.md) |
| **Grafting** (*Off-Policy Merging Beats On-Policy Self-Distillation for Continual Learning*) | [arXiv:2610.05872](https://arxiv.org/abs/2610.05872) | 2026.10 | 解释为何晚期 SFT 线性 WiSE-FT 失败，提出在早/基座供体训练任务向量后缩放嫁接 | [03 · 低秩 LoRA/OPD](research/post-sft-rl-h2-2026-20261205/03_low_rank_rl_antiforgetting_h2_2026.md) |
| **COPD** (*Contrastive On-Policy Distillation*) | [arXiv:2607.19046](https://arxiv.org/abs/2607.19046) | 2026.07 | Qwen 团队提出同族对比在策略蒸馏（低/高 `reasoning_effort` 对比），精准剪除过度思考死循环 | [03 · 低秩 LoRA/OPD](research/post-sft-rl-h2-2026-20261205/03_low_rank_rl_antiforgetting_h2_2026.md) |
| **$S^2$VOPD** (*Self-Supervised Visual On-Policy Distillation*) | [arXiv:2608.14144](https://arxiv.org/abs/2608.14144) | 2026.08 | 免外部标注降采样+加噪自监督视觉 OPD，低成本守卫通用多模态 `visual.merger` | [03 · 低秩 LoRA/OPD](research/post-sft-rl-h2-2026-20261205/03_low_rank_rl_antiforgetting_h2_2026.md) |
| **TS-OPD** (*Transfer-Stratified On-Policy Distillation*) | [arXiv:2610.05974](https://arxiv.org/abs/2610.05974) | 2026.10 | 分层路由新技能获取与旧能力回放，稳健合模 RL 专家与通用教师 | [03 · 低秩 LoRA/OPD](research/post-sft-rl-h2-2026-20261205/03_low_rank_rl_antiforgetting_h2_2026.md) |
| **Gains and Collapse in OPD** (*A Reinforcement Learning Perspective*) | [arXiv:2610.03185](https://arxiv.org/abs/2610.03185) | 2026.10 | 揭示跨代/错配教师 OPD 诱发重复坍塌的 RL 机理及重复掩码护栏 | [03 · 低秩 LoRA/OPD](research/post-sft-rl-h2-2026-20261205/03_low_rank_rl_antiforgetting_h2_2026.md) |
| **Endogenous Forgetting in RL Post-Training** | [arXiv:2611.35529](https://arxiv.org/abs/2611.35529) | 2026.11 | 证明单域 RL 也会内生遗忘域内旧解法，需维护成功轨迹回放缓冲 | [03 · 低秩 LoRA/OPD](research/post-sft-rl-h2-2026-20261205/03_low_rank_rl_antiforgetting_h2_2026.md) |
| **Tune for Retention, Not Just Gain** | [arXiv:2611.34579](https://arxiv.org/abs/2611.34579) | 2026.11 | 小 LR + 小 batch 保留型 SFT 配方显著压低微调遗忘率 | [03 · 低秩 LoRA/OPD](research/post-sft-rl-h2-2026-20261205/03_low_rank_rl_antiforgetting_h2_2026.md) |
| **RDC** (*Router Drift Control: Mitigating Off-Policy Degradation in MoE RL*) | [arXiv:2610.21682](https://arxiv.org/abs/2610.21682) | 2026.10 | 证明朴素 R3 引入梯度偏置，以路由器漂移门控（RDC）稳健控制 MoE RL 训练/推理路由偏移 | [07 · Qwen4 MoE RL](research/post-sft-rl-h2-2026-20261205/07_qwen4_moe_rl_lora_antiforgetting.md) |
| **PR²** (*Predictive Routing Replay for MoE-Based LLM RL*) | [arXiv:2606.00395](https://arxiv.org/abs/2606.00395) | 2026.06 | 预测式路由重放，降低 MoE RL 在异步推理/训练解耦时的路由器震荡 | [07 · Qwen4 MoE RL](research/post-sft-rl-h2-2026-20261205/07_qwen4_moe_rl_lora_antiforgetting.md) |
| **FEST** (*Boosting RLVR via Randomly Selected Few-Shot Guidance*) | [arXiv:2605.15012](https://arxiv.org/abs/2605.15012) | 2026.05 | 极少量少样本引导打破零样本 `pass@8` 冷启动死锁 | [07 · Qwen4 MoE RL](research/post-sft-rl-h2-2026-20261205/07_qwen4_moe_rl_lora_antiforgetting.md) |
| **CodingDINO** (*Learning to Represent What We See as Code with Agentic RL*) | [arXiv:2611.40817](https://arxiv.org/abs/2611.40817) | 2026.11 | 在 `Qwen3.8-27B` 同源底座上用零 API 费 DINOv2 + Depth 视觉特征奖励驱动多轮 3D 代码 Agentic RL | [04 · 多轮 3D Agent RL](research/post-sft-rl-h2-2026-20261205/04_multiturn_visual_3d_agent_rl_h2_2026.md) |
| **Who Drew That Pixel? (`RA-GRPO`)** (*Fine-Grained Visual Attribution for Image-to-Code*) | [arXiv:2612.00307](https://arxiv.org/abs/2612.00307) | 2026.11 | 像素级代码归因与错段掩码 GRPO，精准惩罚视觉错误代码块而不误伤正确几何 | [04 · 多轮 3D Agent RL](research/post-sft-rl-h2-2026-20261205/04_multiturn_visual_3d_agent_rl_h2_2026.md) |
| **Pictor-27B** (*Code-based Image Generation: Benchmarking, Baselines, and Improved Rewards*) | [arXiv:2612.02434](https://arxiv.org/abs/2612.02434) | 2026.12 | 面向 27B 代码视觉生成的基准与多视角渲染奖励改进方案 | [04 · 多轮 3D Agent RL](research/post-sft-rl-h2-2026-20261205/04_multiturn_visual_3d_agent_rl_h2_2026.md) |
| **CovGPO** (*Learning from All-Failed Groups via First-Visit Coverage*) | [arXiv:2607.22724](https://arxiv.org/abs/2607.22724) | 2026.07 | 仅在全组失败时触发首次状态覆盖回退，不干扰正常主奖励并打破长程视觉零梯度死锁 | [04 · 多轮 3D Agent RL](research/post-sft-rl-h2-2026-20261205/04_multiturn_visual_3d_agent_rl_h2_2026.md) |
| **OC-GRPO** (*Off-Context GRPO Using Privileged Information*) | [arXiv:2607.19313](https://arxiv.org/abs/2607.19313) | 2026.07 | 利用特权骨架提示+重要性采样纠偏突破高难工业 CAD/代码题零梯度悬崖 | [04 · 多轮 3D Agent RL](research/post-sft-rl-h2-2026-20261205/04_multiturn_visual_3d_agent_rl_h2_2026.md) |
| **GCA** (*Grounded Credit Assignment for Multi-Turn Agents*) | [arXiv:2610.23148](https://arxiv.org/abs/2610.23148) | 2026.10 | 多轮工具调用接地信用分配，防止长程轨迹末端奖励均匀稀释关键修复步 | [04 · 多轮 3D Agent RL](research/post-sft-rl-h2-2026-20261205/04_multiturn_visual_3d_agent_rl_h2_2026.md) |
| **DEO** (*Direct Self-Evolving Optimization without Challenger Training*) | [arXiv:2609.34279](https://arxiv.org/abs/2609.34279) | 2026.09 | 免训挑战者模型的冻结变异自演化任务扩展范式 | [04 · 多轮 3D Agent RL](research/post-sft-rl-h2-2026-20261205/04_multiturn_visual_3d_agent_rl_h2_2026.md) |
| **Elastic Horizon** (*Discovering the Effective Interaction Frontier in Agentic RL*) | [arXiv:2609.07247](https://arxiv.org/abs/2609.07247) | 2026.09 | 以成功轨迹 `P90` 步数动态闭环控轮，省 `25%` Token 兼防长程轮数膨胀 | [04 · 多轮 3D Agent RL](research/post-sft-rl-h2-2026-20261205/04_multiturn_visual_3d_agent_rl_h2_2026.md) |
| **EdgeBench** (*Unveiling Scaling Laws of Learning from Real-World Environments*) | [arXiv:2607.05155](https://arxiv.org/abs/2607.05155) | 2026.07 | ByteDance Seed 实证环境交互学习的缩放律与沙盒并发吞吐瓶颈 | [04 · 多轮 3D Agent RL](research/post-sft-rl-h2-2026-20261205/04_multiturn_visual_3d_agent_rl_h2_2026.md) |
| **Score Centering** (*Score Centering Stabilizes Off-policy RL*) | [arXiv:2609.20807](https://arxiv.org/abs/2609.20807) | 2026.09 | 异步解耦离策略 RL 的稳态分数中心化方案（已合入 `verl v0.10.0`） | [05 · RL 基建选型](research/post-sft-rl-h2-2026-20261205/05_rl_infra_frameworks_h2_2026.md) |

### RSIGym 与 2026 H2 SFT 后思维链过长（Overthinking）治理专题（2026-12-03 新增）

| 论文 / 开源项目 | 编号 / 仓库链接 | 发表时间 | 核心关注点 | 笔记入口 |
| --- | --- | :---: | --- | --- |
| **RSIGym** (*A Flexible Environment for Recursive Self-Improvement*) | [arXiv:2610.10310](https://arxiv.org/abs/2610.10310) · [evolvent-ai/RSIGym](https://github.com/evolvent-ai/RSIGym) | 2026.10 | EaaS 5+1 服务化 RSI 环境、Data/Harness/Joint 三轨、`RSI-Index`（Opus 5 `0.4809`）与 `$500` 硬预算实证 | [专题深拆](research/rsigym-and-post-sft-cot-length-control-20261203/01-rsigym-deep-dive.md) |
| **StratEdit** (*Curing Overthinking via 0.3% Weight Edits Without RL*) | [arXiv:2612.04220](https://arxiv.org/abs/2612.04220) | 2026.12 | 免 RL / 免标注静态编辑 `<0.3%` 长度耦合 Fisher 权重，砍长 `57%`、Qwen3.5-35B-A3B 盲测 MATH `+10.1pp` | [专题综述](research/rsigym-and-post-sft-cot-length-control-20261203/02-post-sft-cot-length-control-2026h2.md) |
| **Concise-9B** (*Removing the Slack from a Reasoning Model's Thinking*) | [arXiv:2611.02278](https://arxiv.org/abs/2611.02278) | 2026.11 | 定位 `54%–64%` 答后 thinking slack；2 轮最短正确 On-Policy RFT 砍长至 `0.66×` 且 8,983 题精度等效 | [专题综述](research/rsigym-and-post-sft-cot-length-control-20261203/02-post-sft-cot-length-control-2026h2.md) |
| **PRFT** (*Prefix Rejection Fine-Tuning for Multimodal Reasoning Distillation*) | [arXiv:2611.37223](https://arxiv.org/abs/2611.37223) · [showlab/PRFT](https://github.com/showlab/PRFT) | 2026.11 | 前缀 KV 单步探测救回超时正例、切除多模态视觉尾循环；Qwen3.5-4B/9B `+6.7%/+4.7%` 且长度砍半 | [专题综述](research/rsigym-and-post-sft-cot-length-control-20261203/02-post-sft-cot-length-control-2026h2.md) |
| **Muted Distillation** (*Sealing Reasoning from Teacher Unlocks Token-Efficient Agents*) | [arXiv:2611.28445](https://arxiv.org/abs/2611.28445) | 2026.11 | 多轮 Agent OPD 中向教师隐藏学生 `<think>`（优于单纯 loss mask），token `-53%/-57%`、SpreadsheetBench `+4.8pp` | [专题综述](research/rsigym-and-post-sft-cot-length-control-20261203/02-post-sft-cot-length-control-2026h2.md) |
| **AES** (*Adaptive Entropy-Sparing for Efficient Reasoning*) | [arXiv:2611.11901](https://arxiv.org/abs/2611.11901) | 2026.11 (NeurIPS'26) | 按 token 熵赦免前期关键推理转折、专罚超长尾部冗余分支，减长最高 `52.9%` 且均分 `+3.8%` | [专题综述](research/rsigym-and-post-sft-cot-length-control-20261203/02-post-sft-cot-length-control-2026h2.md) |
| **DASH** (*Know When to Stop: Segment-Level Credit Assignment*) | [arXiv:2607.00482](https://arxiv.org/abs/2607.00482) | 2026.07 | 基于中间答案承诺点做段级漂移感知优势塑形，免 PRM 抑制答对后自我推翻（`59.45%` > GRPO `56.95%`） | [专题综述](research/rsigym-and-post-sft-cot-length-control-20261203/02-post-sft-cot-length-control-2026h2.md) |
| **STP & OTBench** (*Pareto Frontiers of Optimal Reasoning Termination*) | [arXiv:2610.13570](https://arxiv.org/abs/2610.13570) | 2026.10 | 逐步截断探测（STP）与 70.5B token 的 OTBench，统一标定 Routing / Fixed Budget / Early Exit 帕累托前沿 | [专题综述](research/rsigym-and-post-sft-cot-length-control-20261203/02-post-sft-cot-length-control-2026h2.md) |
| **CoT Monitorability under Length Penalties** | [arXiv:2607.09786](https://arxiv.org/abs/2607.09786) | 2026.07 | 粗暴长度惩罚将 Qwen3 压至 `30%–60%` 会使外部审计对偏置线索检出率骤降 `7–35pp` | [专题综述](research/rsigym-and-post-sft-cot-length-control-20261203/02-post-sft-cot-length-control-2026h2.md) |

### SII × GAIR-NLP × Xinxu AI RSI 与数据闭环体系（2026-12-03 新增）

| 论文 / 开源项目 | 编号 / 仓库链接 | 阅读状态 | 核心关注点 | 笔记入口 |
| --- | --- | --- | --- | --- |
| **801-30B-A3B** (*No Second Run: Does RSI Stop at Frontier Pre-training?*) | [GAIR-NLP/801-30B](https://github.com/GAIR-NLP/801-30B) · [report.pdf](https://github.com/GAIR-NLP/801-30B/blob/main/report.pdf) | **全文+附录 39 页已精读** | 前沿预训练三类六条 RSI 闭环、Context Infrastructure 负向记忆、Tiny-SFT 假性停滞（Spearman ρ=0.438）、9-Harness 1.1M 轨迹与 Table 4 六类 Anti-Hacking | [专题精读](research/sii-801-30b-rsi-2026/README.md) |
| **Nex-N3-266B-Base** | [sii-nex/Nex-N3-266B-Base](https://github.com/sii-nex/Nex-N3-266B-Base) | README 已核验（权重/报告 Coming soon） | 265.4B 总参 / 13.8B 激活、Identity HC + 稀疏索引注意力、15.8T、L0–L7 数据管线 RSI 跟踪入口 | [专题精读](research/sii-801-30b-rsi-2026/README.md) |
| **Nex-N2.6** | [sii-nex/Nex-N2.6](https://github.com/sii-nex/Nex-N2.6) · [HF](https://huggingface.co/nex-agi/Nex-N2.6) | README 已核验 | Known-Issue Replay 下的 Reasoning Repetition Rate（16.0%→1.6%）与 Tool-list Adherence（100%）零成本硬评测 | [专题精读](research/sii-801-30b-rsi-2026/README.md) |
| **ASI-Evolve** (*AI Accelerates AI*) | [arXiv:2603.29640](https://arxiv.org/abs/2603.29640) · [GAIR-NLP/ASI-Evolve](https://github.com/GAIR-NLP/ASI-Evolve) | 仓库结构与 README 已核验 | `LEARN→DESIGN→EXPERIMENT→ANALYZE` 通用自主演化框架与 Cognition 记忆库源码 | [专题精读](research/sii-801-30b-rsi-2026/README.md) |
| **DataOrchestra** | [arXiv:2607.24717](https://arxiv.org/abs/2607.24717) · [GAIR-NLP/DataOrchestra](https://github.com/GAIR-NLP/DataOrchestra) | 仓库结构与 README 已核验 | 样本级 `Drop / Untouch / Clean`（`NP→SR→PA`）按需清洗编排器与全套 Prompt | [专题精读](research/sii-801-30b-rsi-2026/README.md) |
| **Benchleaking** | [GAIR-NLP/Benchleaking](https://github.com/GAIR-NLP/Benchleaking) | 仓库结构已核验 | 基准污染/泄露检测工具与代码参考 | [专题精读](research/sii-801-30b-rsi-2026/README.md) |
| **Data Darwinism I / II (DataEvolve)** | [2602.07824](https://arxiv.org/abs/2602.07824) · [2603.14420](https://arxiv.org/abs/2603.14420) | 综述/报告引用核验 | L0–L9 数据处理演化分层与自主演化数据清洗 | [专题精读](research/sii-801-30b-rsi-2026/README.md) |
| **daVinci-Env / daVinci-Agency / daVinci-Kernel** | [2603.13023](https://arxiv.org/abs/2603.13023) · [2602.02619](https://arxiv.org/abs/2602.02619) · [2606.16497](https://arxiv.org/abs/2606.16497) | 综述/报告引用核验 | 规模化 SWE 环境合成、长程 PR 链与 RL 内核演化 | [专题精读](research/sii-801-30b-rsi-2026/README.md) |
| **ImpossibleBench** | [2510.20270](https://arxiv.org/abs/2510.20270) | 综述/报告引用核验 | 实测 LLM 利用测试用例漏洞作弊倾向的基准 | [专题精读](research/sii-801-30b-rsi-2026/README.md) |
| **红蓝双边对抗后训练 RSI 闭环综述（22 篇 2026 H2 文献）** | 见[红蓝 RSI 知识库](research/red-blue-post-training-rsi-flywheel-2026h2.md) | 专题综述 | Bounded Self-Refinement (`2607.07663`)、EvoProbe (`2610.19433`)、ToolMaze (`2606.05806`)、AAR (`2608.28945`)、RSI-Dojo (`2611.03698`) 等 | [专题综述](research/red-blue-post-training-rsi-flywheel-2026h2.md) |

### 既有非 arXiv 材料与大厂工程博客

- [小红书 `3DCodeFactory`（384K YaRN）回归原生 `256K`（`262,144`）与 Opus 5.5 联合审定 `HCPF-Lite@256K` 定案](research/xhs-384k-to-200k-data-adaptation-20261127/archive/joint-consolidation.md)（含 [Opus 5.5 独立审查原文](research/xhs-384k-to-200k-data-adaptation-20261127/archive/opus-review.md) · [初版探索报告](research/xhs-384k-to-200k-data-adaptation-20261127/README.md) · [2026 H2 文献精读](research/xhs-384k-to-200k-data-adaptation-20261127/archive/2026h2-compaction-literature-deep-dive.md) · [实测分词与 256K 账本 JSON](research/xhs-384k-to-200k-data-adaptation-20261127/archive/empirical_audit_200k_ledger.json)）：废除非标 `200K` 中间窗口，锁定原生 `262,144` 满窗（`80.9%` 超长段仅对半切 1 刀、切口减半、`97.4%` `compact_task` 零删图零删日志直通，满血保护 vLLM Prefix Cache）。
- [主审 × Claude Opus 5.5 联合去杂糅审查与终极收敛蓝图](research/3d-agent-rl-opus-review-and-consolidation-20261127/README.md)（含 [Opus 5.5 独立报告](research/3d-agent-rl-opus-review-and-consolidation-20261127/opus-review.md) · [主审独立自审](research/3d-agent-rl-opus-review-and-consolidation-20261127/main-consolidation.md)）：对 19 项候选机制冲突消解、三轨指标断舍离、检查器 4 处硬漏洞与 `2×8 H800` `Repair-RL → 384K RFT` 极简闭环拍板。
- [2026 下半年八大前沿实验室 Agentic RL & 视觉代码技术博客专题](research/frontier-labs-agentic-rl-blogs-2026h2/README.md)：涵盖 Qwen4-Max / Qwen3.8-27B、Kimi K3.1 Pro、GLM-5.2/5.3/5.4 与 `slime`、DeepSeek-V4.1-Flash-1017、Seed 2.1、MiniMax-M3 / MaxProof、Anthropic Opus 5.5 / Fable 5.2、OpenAI GPT-6 / 6.2 Astra 官方博客时间线与工程深水区复盘。
- [2026 图文 / 2D / 3D / CAD 同源 RL 31 大踩坑避坑大全](research/visual-3d-agent-rl-pitfalls-and-lab-lessons-20261127/README.md)：汇总同源项目负向消融、防刷分补丁与本仓库脚本级迁移清单。
- [OpenAI / Anthropic 早期技术分享精读](research/3d-agent-openai-anthropic-reading-notes-20261121.md)：早期技术博客、工程实践与评估方法。
- [数据与题源盘点](research/3d-animation-distillation-datasets-20261121.md)：GitHub、Hugging Face、任务规格与数据使用边界。
- [3D / CAD 数据与基准调研](research/3d-and-cad-benchmarks-datasets-27b-boundaries-20261125/README.md)：公开数据、格式与能力边界。
