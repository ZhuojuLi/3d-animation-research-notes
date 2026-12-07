# 05 · 蓝队基准演化本地论文库（41 篇）与轻量级开源仓库（21 个）归档索引

> 公开整理版 · 2026-12-07。保留成文时点的核验边界与结论；本机路径、内部节点/代理端口及离线缓存（`papers/` PDF/纯文本、`repos/` 浅克隆与 `archive_manifest.json`）已按 [整理说明](../../PROVENANCE.md) 脱敏泛化或改链至上游公开仓库/arXiv，未收录本地附件均标注为“本地未发布”。

- **归档日期**：`2026-12-07`
- **网络与缓存合规**：全程严格执行 本地网络与缓存复用规范——先扫描 `${WORKSPACE}/research/` 已有缓存建立软链（零重复外网流量）；全部新增 arXiv PDF 与 GitHub 浅克隆/稀疏纯代码克隆均走独立受控大文件下载通道；对外部遇到 HTTP 403 反爬拦截的 `Preprints.org`（`SEBGen`, DOI `10.20944/preprints202609.1250.v1`）立即停止请求、零绕过尝试，仅记录核验元数据。
- **机读校验清单**：`archive_manifest.json`（本地离线缓存清单未发布）

---

## 一、归档体量与完整性校验总览

| 资产类别 | 归档数量 | 新增磁盘占用 | 本地软链复用 | 完整性与合规校验 |
|---|---:|---:|---:|---|
| **本地论文库 (`papers/`)** | **`41` 篇**（`34` 新增 + `7` 软链）+ `1` 篇仅元数据（`SEBGen`） | **`79.20 MB`** | `60.02 MB` | 100% 校验 `%PDF-` 魔数、文件大小、SHA-256 及 `pdftotext` 可检索 `.txt` |
| **轻量级代码仓 (`repos/`)** | **`21` 个**（`19` 浅克隆/稀疏纯代码克隆 + `2` 软链） | **`749.46 MB`** | `4.84 MB` | 100% 记录 `HEAD` Commit SHA、逐仓核查 `LICENSE` 原文并标注洁净室红线 |
| **总计** | **`41` 篇全文 + `21` 个代码仓** | **`828.66 MB`** | `64.86 MB` | 零坏包、零凭据泄露、支持离线毫秒级 `rg` 全文检索 |

### 离线毫秒级检索示例（`rg -L` 穿透软链）

```bash
# 1. 在全部 41 篇论文纯文本中检索特定指标、锚点或公式
rg -L -n -i "quality anchors|Capability Alignment Deviation|Fisher information|overspecified" \
  ${WORKSPACE}/research/blue-team-benchmark-evolution-20261207/papers/*.txt

# 2. 在全部 21 个参考代码仓中检索核心函数与 Prompt 模板
rg -L -n "select_mfi|fisher_information|overspecification_vector|CodeDAG|describeLayout" \
  ${WORKSPACE}/research/blue-team-benchmark-evolution-20261207/repos/
```

---

## 二、21 个本地轻量级参考仓库与许可证合规红线表（`repos/`）

> **合规红线提示**：① [VeriWorld-3D-SWE](https://github.com/VITA-Group/VeriWorld/blob/main/LICENSE) 经一级文件核查采用 **PolyForm Noncommercial License 1.0.0**，严禁将其任何代码拷入 `ai-employees/` 生产仓；② `DyCodeEval`、`AutoBencher`、`EvoProbe`、`ExLabel-SWE-Audit`、`Spec-Test-Coverage-Gap`、`IRT-Trust-Simulation` 仓库根目录**无 `LICENSE` 文件**（另外 `BenchBench` 论文声明的 `koanatakiyo/BenchBench` 实测返回 HTTP 404 尚未公开源码，Meta `Benchmark Factory` 明确声明因含内部代码不开源），上述工作一律仅借鉴数学公式与架构思想做**洁净室自研实现**；③ 其余 **13 个 MIT / Apache-2.0 仓库**可安全复用或移植。

| 本地目录 | 上游地址 / 来源 | 检出模式 | `HEAD` SHA | 磁盘占用 | 实测许可证 | 复用分级与核心参考价值 |
|---|---|---|---|---:|---|---|
| [3DCodeVerse](https://github.com/gaoypeng/3dcodeverse) | 本地缓存软链 | `local_symlink` | `local_extracted_snapshot` | `0.05 MB` | 无独立 LICENSE 文件 | ⚠️ 本地软链仅作评测方法参考，不直接拷贝代码 |
| [3DCodeFactory](https://github.com/3DCodeFactory/3DCodeFactory) | 本地缓存软链 | `local_symlink` | `a4e50136f4` | `4.79 MB` | Apache-2.0 (README.md) | ✅ 本地软链复用（`validation.py` 5 维难度校准与双证门禁） |
| [fluid-benchmarking](https://github.com/allenai/fluid-benchmarking) | [allenai/fluid-benchmarking](https://github.com/allenai/fluid-benchmarking) | `shallow` | `d704b14748` | `65.21 MB` | Apache-2.0 (LICENSE.md) | ✅ 允许直接复用/移植（2PL IRT + 最大 Fisher 信息选测引擎） |
| [GAIR-AgencyBench](https://github.com/GAIR-NLP/AgencyBench) | [GAIR-NLP/AgencyBench](https://github.com/GAIR-NLP/AgencyBench) | `shallow` | `ec65324be6` | `132.68 MB` | MIT (LICENSE) | ✅ 允许直接复用/移植（多轮用户模拟 + Docker 沙盒 + 3D/前端遥测钩子与原子 Rubric） |
| [SWE-bench-Live](https://github.com/microsoft/SWE-bench-Live) | [microsoft/SWE-bench-Live](https://github.com/microsoft/SWE-bench-Live) | `shallow` | `f04ca5c174` | `3.96 MB` | MIT (LICENSE) | ✅ 允许直接复用/移植（RepoLaunch 自动建镜像 + 四类坏题过滤） |
| [SWE-Bench-plus-plus](https://github.com/TuringEnterprises/SWE-Bench-plus-plus) | [TuringEnterprises/SWE-Bench-plus-plus](https://github.com/TuringEnterprises/SWE-Bench-plus-plus) | `shallow` | `f938edd189` | `0.66 MB` | MIT (LICENSE) | ✅ 允许直接复用/移植（跨语言 SWE 评测容器与预言机辅助工具） |
| [DyCodeEval](https://github.com/SeekingDream/DyCodeEval) | [SeekingDream/DyCodeEval](https://github.com/SeekingDream/DyCodeEval) | `shallow` | `4c5abbbc56` | `6.12 MB` | 无 LICENSE 文件 | ⚠️ 仅借鉴算法/蜕变关系做洁净室重写，禁止直接复制源码 |
| [promptbench-dyval](https://github.com/microsoft/promptbench) | [microsoft/promptbench](https://github.com/microsoft/promptbench) | `shallow` | `fcda538bd7` | `5.92 MB` | MIT (LICENSE) | ✅ 允许直接复用/移植（`promptbench/dyval/DAG/` 图结构动态造题与真值求解） |
| [LiveBench](https://github.com/LiveBench/LiveBench) | [LiveBench/LiveBench](https://github.com/LiveBench/LiveBench) | `shallow` | `f292e1ba9e` | `24.30 MB` | Apache-2.0 (LICENSE) | ✅ 允许直接复用/移植（防污染时序题库与确定性 Ground-Truth 评分器） |
| [tinyBenchmarks](https://github.com/felipemaiapolo/tinyBenchmarks) | [felipemaiapolo/tinyBenchmarks](https://github.com/felipemaiapolo/tinyBenchmarks) | `shallow` | `e9a8b1031b` | `160.09 MB` | MIT (LICENSE) | ✅ 允许直接复用/移植（IRT 锚点压缩与潜能力聚合估计） |
| [anthropic-bloom](https://github.com/safety-research/bloom) | [safety-research/bloom](https://github.com/safety-research/bloom) | `shallow` | `7a18428675` | `3.71 MB` | MIT (LICENSE) | ✅ 允许直接复用/移植（四阶段定向行为评测集自动扩增器） |
| [anthropic-petri](https://github.com/safety-research/petri) | [safety-research/petri](https://github.com/safety-research/petri) | `sparse_code` | `a50b15df2c` | `4.32 MB` | MIT (LICENSE) | ✅ 允许直接复用/移植（开放式多轮探索审计 Agent，稀疏检出纯代码） |
| [AutoBencher](https://github.com/XiangLi1999/AutoBencher) | [XiangLi1999/AutoBencher](https://github.com/XiangLi1999/AutoBencher) | `shallow` | `a05be9f1f7` | `0.36 MB` | 无 LICENSE 文件 | ⚠️ 仅借鉴声明式搜索算法做洁净室重写，禁止直接复制源码 |
| [EvoProbe](https://github.com/Qhovo1/EvoProbe) | [Qhovo1/EvoProbe](https://github.com/Qhovo1/EvoProbe) | `shallow` | `f70676d2c3` | `0.50 MB` | 无 LICENSE 文件 | ⚠️ 仅借鉴阶段瓶颈反馈与 10 条出题纪律做洁净室重写，禁止直接复制源码 |
| [IBM-benchbench](https://github.com/IBM/benchbench) | [IBM/benchbench](https://github.com/IBM/benchbench) | `shallow` | `1dfd46a6f5` | `1.31 MB` | Apache-2.0 (README.rst) | ✅ 允许直接复用/移植（跨基准排序一致性 Agreement Tester 统计检验包） |
| [arena-hard-auto](https://github.com/lmarena/arena-hard-auto) | [lmarena/arena-hard-auto](https://github.com/lmarena/arena-hard-auto) | `sparse_code` | `48e797c1ee` | `171.53 MB` | Apache-2.0 (LICENSE) | ✅ 允许直接复用/移植（`BenchBuilder/` 自动高区分度筛题与成对裁判管线） |
| [ExLabel-SWE-Audit](https://github.com/ZJU-CTAG/ExLabel) | [ZJU-CTAG/ExLabel](https://github.com/ZJU-CTAG/ExLabel) | `sparse_code` | `cef7b443ce` | `81.41 MB` | 无 LICENSE 文件 | ⚠️ 仅借鉴自演化判例经验库架构做洁净室重写，禁止直接复制源码 |
| [Spec-Test-Coverage-Gap](https://github.com/ObviAvi/Spec-Test-Coverage-Gap) | [ObviAvi/Spec-Test-Coverage-Gap](https://github.com/ObviAvi/Spec-Test-Coverage-Gap) | `sparse_code` | `2d6a299cc2` | `58.65 MB` | 无 LICENSE 文件 | ⚠️ 仅借鉴 STCG 1-4 量表与去参考锚定审计逻辑做洁净室重写，禁止直接复制源码 |
| [After-Saturation-Eval](https://github.com/Mamiglia/scalable-capability-evaluation) | [Mamiglia/scalable-capability-evaluation](https://github.com/Mamiglia/scalable-capability-evaluation) | `sparse_code` | `512e724f44` | `4.93 MB` | MIT (LICENSE) | ✅ 允许直接复用/移植（饱和基准正确轨迹特征提取与成对比较能力预测） |
| [IRT-Trust-Simulation](https://github.com/Salomeeeee/IRT-Simulation) | [Salomeeeee/IRT-Simulation](https://github.com/Salomeeeee/IRT-Simulation) | `sparse_code` | `24edc4658f` | `18.11 MB` | 无 LICENSE 文件 | ⚠️ 仅借鉴 ADEMP 蒙特卡洛参数恢复自检流程，禁止直接复制源码 |
| [VeriWorld-3D-SWE](https://github.com/VITA-Group/VeriWorld) | [VITA-Group/VeriWorld](https://github.com/VITA-Group/VeriWorld) | `sparse_code` | `4555400c73` | `5.70 MB` | PolyForm Noncommercial 1.0.0 | ⛔ 非商用协议红线！仅作 3D 三通道诊断论文研究参考，严禁任何代码拷入生产仓 |

---

## 三、41 篇本地全文论文归档清单（`papers/`，含 `.pdf` + `.txt`）

| arXiv ID | 发布日期 | 论文标题 | 机构 / 会议 | 本地 PDF | 本地可检索 TXT | 来源 | SHA-256 前 12 位 |
|---|---|---|---|---|---|---|---|
| [2610.22341](https://arxiv.org/abs/2610.22341) | `2026-10-15` | 3DCodeVerse: Exploring 3D Worlds as Code | 3D Visual Benchmark | [arXiv:2610.22341 PDF](https://arxiv.org/pdf/2610.22341) (`6.76 MB`) | `2610.22341_3DCodeVerse.txt`（本地离线文本缓存未发布） (`174 KB`) | 🔗 本地软链 | `11b0aa916b55` |
| [2611.28783](https://arxiv.org/abs/2611.28783) | `2026-11-21` | 3DCodeFactory: Scaling Training Data for 3D Code Agents | 3D Dual-Cert & 5D Calibration | [arXiv:2611.28783 PDF](https://arxiv.org/pdf/2611.28783) (`18.88 MB`) | `2611.28783_3DCodeFactory.txt`（本地离线文本缓存未发布） (`119 KB`) | 🔗 本地软链 | `cfd711668d5d` |
| [2612.02434](https://arxiv.org/abs/2612.02434) | `2026-12-01` | Code-based Image Generation: Benchmarking, Baselines, and Improved Rewards | Pictor-27B Benchmark | [arXiv:2612.02434 PDF](https://arxiv.org/pdf/2612.02434) (`8.32 MB`) | `2612.02434_Pictor-27B-CodeImgGen.txt`（本地离线文本缓存未发布） (`89 KB`) | 🔗 本地软链 | `6b11ee697f37` |
| [2611.38264](https://arxiv.org/abs/2611.38264) | `2026-11-27` | One Worse Image Flips the Winner: Candidate-Set Sensitivity & Swap-Pair Rewards | Swap-Pair VLM Judging | [arXiv:2611.38264 PDF](https://arxiv.org/pdf/2611.38264) (`22.06 MB`) | `2611.38264_Swap-Pair-Rewards.txt`（本地离线文本缓存未发布） (`217 KB`) | 🔗 本地软链 | `b4f09f0368ce` |
| [2609.38847](https://arxiv.org/abs/2609.38847) | `2026-09-30` | Scoring Higher, Answering Worse: Protocol-Level Rubrics (ProRubric) | Anti-Hacking Rubric | [arXiv:2609.38847 PDF](https://arxiv.org/pdf/2609.38847) (`0.76 MB`) | `2609.38847_ProRubric.txt`（本地离线文本缓存未发布） (`94 KB`) | 🔗 本地软链 | `5d17b50794ba` |
| [2610.33512](https://arxiv.org/abs/2610.33512) | `2026-10-24` | Eat Your Precision (FORK): Precision Objective Mitigates Rubric Reward Hacking | Anti-Length-Inflation Rubric | [arXiv:2610.33512 PDF](https://arxiv.org/pdf/2610.33512) (`1.83 MB`) | `2610.33512_FORK-PrecisionRubric.txt`（本地离线文本缓存未发布） (`103 KB`) | 🔗 本地软链 | `2dd11d1a5bcc` |
| [2611.29651](https://arxiv.org/abs/2611.29651) | `2026-11-22` | Which Loopholes Get Found? Predicting Reward Hacking of LLM Judges Before RL | Judge Loophole Audit | [arXiv:2611.29651 PDF](https://arxiv.org/pdf/2611.29651) (`0.56 MB`) | `2611.29651_Which-Loopholes-Get-Found.txt`（本地离线文本缓存未发布） (`67 KB`) | 🔗 本地软链 | `e22261e20a3a` |
| [2611.18890](https://arxiv.org/abs/2611.18890) | `2026-11-13` | Benchmark Factory: Agentic Benchmark Creation via Dataset Curation and Label-Free Quality Anchors | Meta | [arXiv:2611.18890 PDF](https://arxiv.org/pdf/2611.18890) (`0.22 MB`) | `2611.18890_Benchmark-Factory-Meta.txt`（本地离线文本缓存未发布） (`30 KB`) | 📥 arXiv PDF + pdftotext | `9d36265dc769` |
| [2605.01939](https://arxiv.org/abs/2605.01939) | `2026-05-03` | StressEval: Failure-Driven Dynamic Benchmarking for Knowledge-Intensive Reasoning in LLMs | SEU / ZJU / IJCAI 2026 | [arXiv:2605.01939 PDF](https://arxiv.org/pdf/2605.01939) (`5.72 MB`) | `2605.01939_StressEval.txt`（本地离线文本缓存未发布） (`139 KB`) | 📥 arXiv PDF + pdftotext | `a5e4d9edb531` |
| [2603.20807](https://arxiv.org/abs/2603.20807) | `2026-03-21` | BenchBench: Benchmarking Automated Benchmark Generation | NTU / KDD 2026 | [arXiv:2603.20807 PDF](https://arxiv.org/pdf/2603.20807) (`3.81 MB`) | `2603.20807_BenchBench-AutomatedGen.txt`（本地离线文本缓存未发布） (`77 KB`) | 📥 arXiv PDF + pdftotext | `848c492bb43d` |
| [2407.13696](https://arxiv.org/abs/2407.13696) | `2024-07-18` | Do These LLM Benchmarks Agree? Fixing Benchmark Evaluation with BenchBench | IBM Research | [arXiv:2407.13696 PDF](https://arxiv.org/pdf/2407.13696) (`4.31 MB`) | `2407.13696_BenchBench-Agreement.txt`（本地离线文本缓存未发布） (`45 KB`) | 📥 arXiv PDF + pdftotext | `5597ab5be071` |
| [2601.03986](https://arxiv.org/abs/2601.03986) | `2026-01-07` | Benchmark^2: Systematic Evaluation of LLM Benchmarks (CBRC / DS / CAD) | Fudan / WashU / Xiaohongshu | [arXiv:2601.03986 PDF](https://arxiv.org/pdf/2601.03986) (`0.53 MB`) | `2601.03986_Benchmark2-CBRC-DS-CAD.txt`（本地离线文本缓存未发布） (`50 KB`) | 📥 arXiv PDF + pdftotext | `8fe4f180c053` |
| [2509.11106](https://arxiv.org/abs/2509.11106) | `2025-09-14` | Fluid Language Model Benchmarking | Ai2 / UW / CMU (COLM 2025) | [arXiv:2509.11106 PDF](https://arxiv.org/pdf/2509.11106) (`1.86 MB`) | `2509.11106_Fluid-Benchmarking-Ai2.txt`（本地离线文本缓存未发布） (`60 KB`) | 📥 arXiv PDF + pdftotext | `e8927e3eab6b` |
| [2505.23419](https://arxiv.org/abs/2505.23419) | `2025-05-29` | SWE-bench Goes Live! (SWE-bench-Live & RepoLaunch) | Microsoft (NeurIPS 2025 D&B) | [arXiv:2505.23419 PDF](https://arxiv.org/pdf/2505.23419) (`2.08 MB`) | `2505.23419_SWE-bench-Live.txt`（本地离线文本缓存未发布） (`77 KB`) | 📥 arXiv PDF + pdftotext | `4126454bc9b1` |
| [2512.17419](https://arxiv.org/abs/2512.17419) | `2025-12-19` | SWE-Bench++: Scalable Generation of Software Engineering Benchmarks from Open-Source Repos | Turing Research | [arXiv:2512.17419 PDF](https://arxiv.org/pdf/2512.17419) (`4.34 MB`) | `2512.17419_SWE-Bench-PlusPlus.txt`（本地离线文本缓存未发布） (`61 KB`) | 📥 arXiv PDF + pdftotext | `a6c4e33a7cfd` |
| [2601.11044](https://arxiv.org/abs/2601.11044) | `2026-01-16` | AgencyBench: Benchmarking the Frontiers of Autonomous Agents in 1M-Token Real-World Contexts | SII / SJTU / GAIR (ACL 2026) | [arXiv:2601.11044 PDF](https://arxiv.org/pdf/2601.11044) (`1.25 MB`) | `2601.11044_AgencyBench-GAIR.txt`（本地离线文本缓存未发布） (`66 KB`) | 📥 arXiv PDF + pdftotext | `111675891b5a` |
| [2309.17167](https://arxiv.org/abs/2309.17167) | `2023-09-29` | DyVal: Dynamic Evaluation of Large Language Models for Reasoning Tasks | Microsoft Research (ICLR 2024) | [arXiv:2309.17167 PDF](https://arxiv.org/pdf/2309.17167) (`1.06 MB`) | `2309.17167_DyVal-DAG.txt`（本地离线文本缓存未发布） (`119 KB`) | 📥 arXiv PDF + pdftotext | `6f085b263ba0` |
| [2402.14865](https://arxiv.org/abs/2402.14865) | `2024-02-21` | DyVal 2: Dynamic Evaluation of Large Language Models by Meta Probing Agents | Microsoft Research | [arXiv:2402.14865 PDF](https://arxiv.org/pdf/2402.14865) (`0.61 MB`) | `2402.14865_DyVal2-MetaProbing.txt`（本地离线文本缓存未发布） (`72 KB`) | 📥 arXiv PDF + pdftotext | `32ae64e3ac99` |
| [2503.04149](https://arxiv.org/abs/2503.04149) | `2025-03-06` | DyCodeEval: Dynamic Benchmarking of Reasoning Capabilities in Code LLMs Under Contamination | Columbia Univ. (ICML 2025) | [arXiv:2503.04149 PDF](https://arxiv.org/pdf/2503.04149) (`1.78 MB`) | `2503.04149_DyCodeEval-ICML25.txt`（本地离线文本缓存未发布） (`59 KB`) | 📥 arXiv PDF + pdftotext | `ad374ffcbad7` |
| [2407.08351](https://arxiv.org/abs/2407.08351) | `2024-07-11` | AutoBencher: Towards Declarative Benchmark Construction | Stanford CRFM (ICLR 2025) | [arXiv:2407.08351 PDF](https://arxiv.org/pdf/2407.08351) (`1.60 MB`) | `2407.08351_AutoBencher.txt`（本地离线文本缓存未发布） (`87 KB`) | 📥 arXiv PDF + pdftotext | `f986963a0a1b` |
| [2406.19314](https://arxiv.org/abs/2406.19314) | `2024-06-27` | LiveBench: A Challenging, Contamination-Limited LLM Benchmark | Abacus.AI / NYU / UMD (ICLR 2025) | [arXiv:2406.19314 PDF](https://arxiv.org/pdf/2406.19314) (`0.75 MB`) | `2406.19314_LiveBench.txt`（本地离线文本缓存未发布） (`132 KB`) | 📥 arXiv PDF + pdftotext | `38207db03318` |
| [2610.19433](https://arxiv.org/abs/2610.19433) | `2026-10-14` | EvoProbe: Evaluation-Driven Benchmark Evolution for LLM Agents | NUDT / IIE CAS | [arXiv:2610.19433 PDF](https://arxiv.org/pdf/2610.19433) (`0.47 MB`) | `2610.19433_EvoProbe.txt`（本地离线文本缓存未发布） (`66 KB`) | 📥 arXiv PDF + pdftotext | `01df1779730a` |
| [2606.05806](https://arxiv.org/abs/2606.05806) | `2026-06-04` | When Tools Fail (ToolMaze): Benchmarking Dynamic Replanning and Anomaly Recovery in LLM Agents | ToolMaze Team | [arXiv:2606.05806 PDF](https://arxiv.org/pdf/2606.05806) (`3.13 MB`) | `2606.05806_ToolMaze-WhenToolsFail.txt`（本地离线文本缓存未发布） (`122 KB`) | 📥 arXiv PDF + pdftotext | `d62361bf89b1` |
| [2611.30226](https://arxiv.org/abs/2611.30226) | `2026-11-23` | VeriWorld: A Verifiable Visual SWE-Bench for Spatial Reasoning in 3D Environments | UT Austin / GaTech (NeurIPS 2026) | [arXiv:2611.30226 PDF](https://arxiv.org/pdf/2611.30226) (`13.42 MB`) | `2611.30226_VeriWorld-3D-Visual-SWEBench.txt`（本地离线文本缓存未发布） (`111 KB`) | 📥 arXiv PDF + pdftotext | `206c7051fb5e` |
| [2402.14992](https://arxiv.org/abs/2402.14992) | `2024-02-22` | tinyBenchmarks: Evaluating LLMs with Fewer Examples | Univ. of Michigan / IBM (ICML 2024) | [arXiv:2402.14992 PDF](https://arxiv.org/pdf/2402.14992) (`5.18 MB`) | `2402.14992_tinyBenchmarks.txt`（本地离线文本缓存未发布） (`66 KB`) | 📥 arXiv PDF + pdftotext | `f652b141ccc7` |
| [2610.20667](https://arxiv.org/abs/2610.20667) | `2026-10-14` | Evaluating Model Capabilities After Benchmark Saturation | LASR / Max Planck / UK AISI | [arXiv:2610.20667 PDF](https://arxiv.org/pdf/2610.20667) (`1.85 MB`) | `2610.20667_After-Benchmark-Saturation.txt`（本地离线文本缓存未发布） (`129 KB`) | 📥 arXiv PDF + pdftotext | `d32cafb27eb3` |
| [2607.15190](https://arxiv.org/abs/2607.15190) | `2026-07-16` | Can We Trust Item Response Theory for AI Evaluation? | JHU / UIUC / UCLA (NeurIPS 2026) | [arXiv:2607.15190 PDF](https://arxiv.org/pdf/2607.15190) (`6.98 MB`) | `2607.15190_Can-We-Trust-IRT.txt`（本地离线文本缓存未发布） (`82 KB`) | 📥 arXiv PDF + pdftotext | `d712e23af659` |
| [2605.30504](https://arxiv.org/abs/2605.30504) | `2026-05-28` | Auditing LLM Benchmarks with Item Response Theory | EMNLP 2026 | [arXiv:2605.30504 PDF](https://arxiv.org/pdf/2605.30504) (`0.78 MB`) | `2605.30504_Auditing-Benchmarks-IRT.txt`（本地离线文本缓存未发布） (`128 KB`) | 📥 arXiv PDF + pdftotext | `6494d7e06ffd` |
| [2606.20626](https://arxiv.org/abs/2606.20626) | `2026-05-26` | Efficient Safety Benchmarking via Item Response Theory | IRT Safety Eval | [arXiv:2606.20626 PDF](https://arxiv.org/pdf/2606.20626) (`1.35 MB`) | `2606.20626_Efficient-Safety-Benchmarking-IRT.txt`（本地离线文本缓存未发布） (`63 KB`) | 📥 arXiv PDF + pdftotext | `13c5d18718f9` |
| [2611.31839](https://arxiv.org/abs/2611.31839) | `2026-11-24` | Spec-Test Coverage Gap: Detecting Overspecified Tests in SWE-Bench-Style Benchmarks | Purdue Univ. | [arXiv:2611.31839 PDF](https://arxiv.org/pdf/2611.31839) (`0.27 MB`) | `2611.31839_Spec-Test-Coverage-Gap.txt`（本地离线文本缓存未发布） (`54 KB`) | 📥 arXiv PDF + pdftotext | `580eb6115560` |
| [2610.39417](https://arxiv.org/abs/2610.39417) | `2026-10-29` | Well-Specified and Well-Tested? Assessing SWE-bench-Style Datasets with ExLabel | Zhejiang Univ. | [arXiv:2610.39417 PDF](https://arxiv.org/pdf/2610.39417) (`1.67 MB`) | `2610.39417_Well-Specified-Well-Tested-SWE.txt`（本地离线文本缓存未发布） (`102 KB`) | 📥 arXiv PDF + pdftotext | `d81cac067779` |
| [2610.24206](https://arxiv.org/abs/2610.24206) | `2026-10-16` | SWE-Bench Pro V2: A Cleaner, Harder-to-Game Coding Benchmark | Scale AI | [arXiv:2610.24206 PDF](https://arxiv.org/pdf/2610.24206) (`0.35 MB`) | `2610.24206_SWE-Bench-Pro-V2.txt`（本地离线文本缓存未发布） (`47 KB`) | 📥 arXiv PDF + pdftotext | `7494fef8c6c7` |
| [2612.00693](https://arxiv.org/abs/2612.00693) | `2026-12-01` | Can Coding-Agent Leaderboards Tell Whether a Harness Advantage Is Model-Specific? | Terminal-Bench & SWE-bench Audit | [arXiv:2612.00693 PDF](https://arxiv.org/pdf/2612.00693) (`0.28 MB`) | `2612.00693_Leaderboard-Harness-Advantage-Audit.txt`（本地离线文本缓存未发布） (`36 KB`) | 📥 arXiv PDF + pdftotext | `492ad1950705` |
| [2608.29463](https://arxiv.org/abs/2608.29463) | `2026-08-29` | Benchmark Contamination: A Taxonomy Organized by Defeated Mitigation | Contamination Taxonomy | [arXiv:2608.29463 PDF](https://arxiv.org/pdf/2608.29463) (`0.34 MB`) | `2608.29463_Benchmark-Contamination-Taxonomy.txt`（本地离线文本缓存未发布） (`92 KB`) | 📥 arXiv PDF + pdftotext | `b8f062e9ae97` |
| [2606.07805](https://arxiv.org/abs/2606.07805) | `2026-06-05` | Beyond Goodharts Law: A Dynamic Benchmark for Evaluating Compliance in Multi-Agent Systems | Dynamic Compliance Eval | [arXiv:2606.07805 PDF](https://arxiv.org/pdf/2606.07805) (`1.87 MB`) | `2606.07805_Beyond-Goodharts-Law.txt`（本地离线文本缓存未发布） (`59 KB`) | 📥 arXiv PDF + pdftotext | `cb6698d7015d` |
| [2607.05904](https://arxiv.org/abs/2607.05904) | `2026-07-07` | More Convincing, Not More Correct: Self-Play Reward Hacking of Reference-Free LLM Judges | Institute of Science Tokyo | [arXiv:2607.05904 PDF](https://arxiv.org/pdf/2607.05904) (`0.70 MB`) | `2607.05904_Commit-Before-Inspect-JudgeHacking.txt`（本地离线文本缓存未发布） (`55 KB`) | 📥 arXiv PDF + pdftotext | `82f3e597a864` |
| [2607.28802](https://arxiv.org/abs/2607.28802) | `2026-07-30` | Model or Harness? An Interaction-Centric Taxonomy for Localizing Agent Failures | Repair-Assignment Taxonomy | [arXiv:2607.28802 PDF](https://arxiv.org/pdf/2607.28802) (`0.62 MB`) | `2607.28802_Model-or-Harness-FaultTaxonomy.txt`（本地离线文本缓存未发布） (`158 KB`) | 📥 arXiv PDF + pdftotext | `9b8380c76f69` |
| [2607.09510](https://arxiv.org/abs/2607.09510) | `2026-07-10` | Failure as a Process: An Anatomy of CLI Coding Agent Trajectories | CLI Trajectory Forensics | [arXiv:2607.09510 PDF](https://arxiv.org/pdf/2607.09510) (`0.88 MB`) | `2607.09510_Failure-as-a-Process.txt`（本地离线文本缓存未发布） (`65 KB`) | 📥 arXiv PDF + pdftotext | `5d45c4f70d9a` |
| [2607.08981](https://arxiv.org/abs/2607.08981) | `2026-07-09` | The Patchwork Problem in LLM-Generated Code | Global Repo Consistency | [arXiv:2607.08981 PDF](https://arxiv.org/pdf/2607.08981) (`1.03 MB`) | `2607.08981_The-Patchwork-Problem.txt`（本地离线文本缓存未发布） (`48 KB`) | 📥 arXiv PDF + pdftotext | `1f26e474f4ae` |
| [2406.11939](https://arxiv.org/abs/2406.11939) | `2024-06-17` | From Crowdsourced Data to High-Quality Benchmarks: Arena-Hard and BenchBuilder Pipeline | LMSYS / UC Berkeley (ICML 2025) | [arXiv:2406.11939 PDF](https://arxiv.org/pdf/2406.11939) (`0.56 MB`) | `2406.11939_ArenaHard-BenchBuilder.txt`（本地离线文本缓存未发布） (`75 KB`) | 📥 arXiv PDF + pdftotext | `09a311cf0297` |
| [2609.13082](https://arxiv.org/abs/2609.13082) | `2026-09-11` | Embodied-BenchForge: A Closed-Loop Agentic Workflow for Embodied Benchmark Construction | QiYuan Lab / Tsinghua | [arXiv:2609.13082 PDF](https://arxiv.org/pdf/2609.13082) (`4.85 MB`) | `2609.13082_Embodied-BenchForge.txt`（本地离线文本缓存未发布） (`138 KB`) | 📥 arXiv PDF + pdftotext | `29c0c94b8b80` |

### 附：外部反爬门控仅归档核验元数据的文献（合规零绕过）

- **`SEBGen`**（DOI: [`10.20944/preprints202609.1250.v1`](https://doi.org/10.20944/preprints202609.1250.v1)，`2026-09`，Jingjing Huang, Zhaowen Feng, Daode Xiong, Changwei Ren, Yunxiao Geng，*SEBGen: A Self-Evolving Benchmark Generation Framework for Software Engineering Agents*）：`Preprints.org` 下载端点返回 HTTP 403 反爬挑战，按安全合规准则立即停止抓取、不绕过挑战；其 ZPD 难度适配器、五维探索价值评估器与四重索引经验档案机制已在 [02_four_synthesis_paradigms_deep_dive.md](02_four_synthesis_paradigms_deep_dive.md) §4 完整核验还原。
