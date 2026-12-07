# 06 · 本地论文库与轻量级开源参考仓库归档索引（Papers & Repos Local Archive）

> 公开整理版 · 2026-12-07。保留成文时点的核验边界与结论；本机路径、内部节点/代理端口、原始提交编号及离线缓存（`papers/` PDF/纯文本、`repos/` 浅克隆与 `archive_manifest.json`）已按 [整理说明](../../PROVENANCE.md) 脱敏泛化或改链至上游公开仓库/arXiv，未收录本地附件均标注为“本地未发布”。

- **归档日期**：`2026-12-07`（生成时间 `2026-12-07T15:01:55+08:00`）
- **负责角色**：Swarm `rl-infra`
- **网络与缓存纪律**：优先复用 `${WORKSPACE}/research/` 已有本地缓存（零重复下载）；新增 PDF 与 Git 浅克隆通过独立受控下载通道完成，并开启 `GIT_LFS_SKIP_SMUDGE=1 --depth 1 --single-branch`。注：按 [整理说明](../../PROVENANCE.md)，`papers/` PDF/纯文本缓存、`repos/` 浅克隆与 `archive_manifest.json` 仅保存在本地工作区（**本地离线缓存未发布**），本公开文档已全部改链至上游 `arxiv.org` 与 `github.com` 公开入口。
- **机读清单**：`archive_manifest.json`（本地离线缓存清单未发布）

---

## 一、归档总览与磁盘占用统计

| 类别 | 数量统计 | 新增磁盘占用 | 复用本地软链缓存 | 校验标准 |
|---|---|---|---|---|
| **arXiv 论文库** (`papers/`) | **`48 / 48`** 篇（每篇含 `.pdf` + 可 `rg` 纯文本 `.txt`，另有 `6` 篇已软链本地 `.html`） | **`182.61 MB`** | `7.37 MB`（`1` 篇 PDF + `6` 篇 `.txt` 软链复用） | 100% 校验 `%PDF-` 魔数、`>50 KB`、SHA-256 及非空 `.txt`（`>1 KB`） |
| **轻量参考仓库** (`repos/`) | **`13`** 个可用（`11` 全量浅克隆 + `1` 稀疏纯代码克隆 + `1` 本地软链）+ **`1`** 个跳过（`RSIGym` 超限且 NC） | **`128.48 MB`** | `4.43 MB`（`3DCodeFactory` 软链复用） | 100% 记录 `HEAD` Commit SHA、实测 `LICENSE` 文件与洁净室边界 |
| **合计新增空间** | **`48` 篇论文 + `13` 个仓库可用** | **`311.10 MB`** | `11.80 MB` | 零 CAPTCHA 绕过、零凭据泄露、本地离线缓存未发布，公开版保留上游公开链接与校验元信息 |

### 毫秒级全文检索速查（`rg`）

```bash
# 在全部 48 篇论文全文中毫秒检索任意术语（-L 穿透本地缓存软链）
rg -L -n -i "loss[ _]mask|error masking" ${WORKSPACE}/research/3d-sft-data-cleaning-agent-20261207/papers/*.txt

# 在全部 13 个参考仓库源码中检索 Prompt / 算子 / 门禁实现（-L 穿透 3DCodeFactory 软链）
rg -L -n "PromptDesigner|apply_turn_loss_masks|ToolSpec" ${WORKSPACE}/research/3d-sft-data-cleaning-agent-20261207/repos/
```

---

## 二、轻量级参考开源仓库归档与合规边界表（`repos/`）

> **合规红线说明**：① `GAIR-DataEvolve`、`GAIR-DataOrchestra`、`GAIR-LIMR` 经实测**无 `LICENSE` 文件且 README 无许可声明**，仅作算法参考与洁净室重写蓝本，**禁止直接复制代码**；② `GAIR-MegaScience` 通过 `--filter=blob:none --no-checkout` 稀疏检出排除了 `145 MB` 的原始 MMLU/GPQA 评测集 JSON（`151 MB → 1.7 MB`），其代码为 Apache-2.0，但关联 HF 数据集为 CC-BY-NC-SA-4.0；③ `evolvent-ai/RSIGym` 实测体量 `154.67 MB`（超 80 MB 预算）且为 **CC-BY-NC-4.0** 非商用协议，故已跳过仓库克隆（其论文已归档于 [arXiv:2610.10310 PDF](https://arxiv.org/pdf/2610.10310)）；④ `GAIR-NLP/OpenSWE` 因 **AGPL-3.0** 未纳入本地克隆（见 [00_gair_factcheck_and_opensource_inventory.md](00_gair_factcheck_and_opensource_inventory.md)）。

| 仓库代号（上游入口） | 仓库地址 | 来源方式 | `HEAD` SHA | 实测大小 / 文件数 | 许可证实测 | 复用与洁净室边界 |
|---|---|---|---|---|---|---|
| [3DCodeFactory](https://github.com/3DCodeFactory/3DCodeFactory) | [3DCodeFactory (local mirror)](https://github.com/3DCodeFactory/3DCodeFactory) | 🔗 本地软链 | `a4e50136f4` | `4.43 MB` / `58` | Apache-2.0 (declared in README; no standalone LICENSE file) | Direct reuse allowed for code (`trajectory.py`, `validation.py`, `P09–P11`); check HF dataset terms separately |
| [GAIR-DataEvolve](https://github.com/GAIR-NLP/DataEvolve) | [GAIR-NLP/DataEvolve](https://github.com/GAIR-NLP/DataEvolve) | 📦 Git 浅克隆 | `1593baeea1` | `7.13 MB` / `38` | NO LICENSE file & no README license declaration | ⚠️ Reference-only / clean-room reimplementation required — do NOT copy code verbatim |
| [GAIR-ProX](https://github.com/GAIR-NLP/ProX) | [GAIR-NLP/ProX](https://github.com/GAIR-NLP/ProX) | 📦 Git 浅克隆 | `0a8287ca91` | `12.32 MB` / `86` | Apache-2.0 (LICENSE file verified) | ✅ Direct reuse / port allowed (Apache-2.0) |
| [GAIR-DataOrchestra](https://github.com/GAIR-NLP/DataOrchestra) | [GAIR-NLP/DataOrchestra](https://github.com/GAIR-NLP/DataOrchestra) | 📦 Git 浅克隆 | `6faa892f58` | `2.12 MB` / `61` | NO LICENSE file & no README license declaration | ⚠️ Reference-only / clean-room reimplementation required — do NOT copy code verbatim |
| [GAIR-LIMO](https://github.com/GAIR-NLP/LIMO) | [GAIR-NLP/LIMO](https://github.com/GAIR-NLP/LIMO) | 📦 Git 浅克隆 | `2284c6a0e6` | `47.54 MB` / `292` | MIT declared in README (no standalone LICENSE file) | 🟡 Reference / cautious port (verify upstream MIT intent) |
| [GAIR-LIMR](https://github.com/GAIR-NLP/LIMR) | [GAIR-NLP/LIMR](https://github.com/GAIR-NLP/LIMR) | 📦 Git 浅克隆 | `98ebf1bd54` | `16.20 MB` / `108` | NO LICENSE file & no README license declaration | ⚠️ Reference-only / clean-room reimplementation required — do NOT copy code verbatim |
| [GAIR-LIMI](https://github.com/GAIR-NLP/LIMI) | [GAIR-NLP/LIMI](https://github.com/GAIR-NLP/LIMI) | 📦 Git 浅克隆 | `896c05d9f2` | `3.70 MB` / `181` | MIT declared in README (no standalone LICENSE file) | 🟡 Reference / cautious port (verify upstream MIT intent) |
| [GAIR-DatasetResearch](https://github.com/GAIR-NLP/DatasetResearch) | [GAIR-NLP/DatasetResearch](https://github.com/GAIR-NLP/DatasetResearch) | 📦 Git 浅克隆 | `986006f77b` | `5.87 MB` / `456` | Apache-2.0 (LICENSE file verified) | ✅ Direct reuse / port allowed (Apache-2.0) |
| [GAIR-MegaScience](https://github.com/GAIR-NLP/MegaScience) | [GAIR-NLP/MegaScience](https://github.com/GAIR-NLP/MegaScience) | ✂️ 稀疏 Git 浅克隆 | `0fd6395d74` | `1.07 MB` / `134` | Apache-2.0 code (LICENSE file verified); linked HF dataset is CC-BY-NC-SA-4.0 | ✅ Code reuse OK (sparse code-only clone excluding 145 MB benchmark dumps); ⚠️ do NOT use NC dataset commercially |
| [GAIR-daVinci-Dev](https://github.com/GAIR-NLP/daVinci-Dev) | [GAIR-NLP/daVinci-Dev](https://github.com/GAIR-NLP/daVinci-Dev) | 📦 Git 浅克隆 | `81968c804f` | `4.61 MB` / `52` | Apache-2.0 (LICENSE file verified) | ✅ Direct reuse / port allowed (Apache-2.0) |
| [GAIR-daVinci-Agency](https://github.com/GAIR-NLP/daVinci-Agency) | [GAIR-NLP/daVinci-Agency](https://github.com/GAIR-NLP/daVinci-Agency) | 📦 Git 浅克隆 | `8e0b44d7df` | `14.33 MB` / `373` | MIT (LICENSE file verified) | ✅ Direct reuse / port allowed (MIT) |
| [GAIR-Med](https://github.com/GAIR-NLP/Med) | [GAIR-NLP/Med](https://github.com/GAIR-NLP/Med) | 📦 Git 浅克隆 | `9812212edf` | `8.37 MB` / `401` | MIT (LICENSE file verified) | ✅ Direct reuse / port allowed (MIT) |
| [data-juicer-agents](https://github.com/datajuicer/data-juicer-agents) | [datajuicer/data-juicer-agents](https://github.com/datajuicer/data-juicer-agents) | 📦 Git 浅克隆 | `41dd9703ef` | `5.23 MB` / `309` | Apache-2.0 (LICENSE file verified) | ✅ Direct reuse / port allowed (Apache-2.0) |
| ~~`RSIGym`~~ (Skipped) | [evolvent-ai/RSIGym](https://github.com/evolvent-ai/RSIGym) | ⏭️ 探测后跳过 | `c2cc090a2b` | 探测 `154.67 MB` / `1362` | CC-BY-NC-4.0 (Creative Commons Attribution-NonCommercial 4.0 International) | ⛔ Skipped (154.67 MB > 80 MB budget AND Non-Commercial CC-BY-NC-4.0 license); paper archived in `papers/2610.10310_RSIGym.pdf` |

---

## 三、本地 arXiv 论文全量归档表（`papers/`，48 篇全校验）

全部 48 篇论文按三大主题分组，每篇均包含可阅读的 `.pdf` 与可直接 `rg` 的 `.txt`（本地 `research/arxiv-*` 已有副本自动软链零重复）。

### 3.1 GAIR-NLP 数据工程与后训练核心系列（18 篇）

| arXiv ID | 日期 | 论文标题 | 上游 PDF（离线归档大小） | 离线纯文本缓存（本地未发布） | 来源 | PDF SHA-256（前 12 位） |
|---|---|---|---|---|---|---|
| [2409.17115](https://arxiv.org/abs/2409.17115) | `2024/09/25` | Programming Every Example: Lifting Pre-training Data Quality Like Experts at Scale | [arXiv:2409.17115 PDF](https://arxiv.org/pdf/2409.17115) (`2.14 MB`) | `2409.17115_ProX.txt`（本地离线文本缓存未发布） (`147 KB`) | arXiv PDF + pdftotext | `b4735dd12bd8` |
| [2602.07824](https://arxiv.org/abs/2602.07824) | `2026/02/08` | Data Darwinism Part I: Unlocking the Value of Scientific Data for Pre-training | [arXiv:2602.07824 PDF](https://arxiv.org/pdf/2602.07824) (`3.40 MB`) | `2602.07824_DataDarwinism-Part1.txt`（本地离线文本缓存未发布） (`161 KB`) | arXiv PDF + pdftotext | `4484852a0d81` |
| [2603.27164](https://arxiv.org/abs/2603.27164) | `2026/03/28` | daVinci-LLM:Towards the Science of Pretraining | [arXiv:2603.27164 PDF](https://arxiv.org/pdf/2603.27164) (`2.05 MB`) | `2603.27164_daVinci-LLM.txt`（本地离线文本缓存未发布） (`178 KB`) | arXiv PDF + pdftotext | `fbf758061785` |
| [2603.14420](https://arxiv.org/abs/2603.14420) | `2026/03/15` | Data Darwinism Part II: DataEvolve -- AI can Autonomously Evolve Pretraining Data Curation | [arXiv:2603.14420 PDF](https://arxiv.org/pdf/2603.14420) (`3.04 MB`) | `2603.14420_DataEvolve.txt`（本地离线文本缓存未发布） (`80 KB`) | arXiv PDF + pdftotext | `19ade6a00407` |
| [2607.24717](https://arxiv.org/abs/2607.24717) | `2026/07/27` | DataOrchestra: Learning to Orchestrate Per-Example Curation of Pretraining Data | [arXiv:2607.24717 PDF](https://arxiv.org/pdf/2607.24717) (`1.51 MB`) | `2607.24717_DataOrchestra.txt`（本地离线文本缓存未发布） (`119 KB`) | arXiv PDF + pdftotext | `befbf6432629` |
| [2507.16812](https://arxiv.org/abs/2507.16812) | `2025/07/22` | MegaScience: Pushing the Frontiers of Post-Training Datasets for Science Reasoning | [arXiv:2507.16812 PDF](https://arxiv.org/pdf/2507.16812) (`1.72 MB`) | `2507.16812_MegaScience.txt`（本地离线文本缓存未发布） (`101 KB`) | arXiv PDF + pdftotext | `179e68f735a1` |
| [2508.06960](https://arxiv.org/abs/2508.06960) | `2025/08/09` | DatasetResearch: Benchmarking Agent Systems for Demand-Driven Dataset Discovery | [arXiv:2508.06960 PDF](https://arxiv.org/pdf/2508.06960) (`2.15 MB`) | `2508.06960_DatasetResearch.txt`（本地离线文本缓存未发布） (`98 KB`) | arXiv PDF + pdftotext | `b045956aa82e` |
| [2502.03387](https://arxiv.org/abs/2502.03387) | `2025/02/05` | LIMO: Less is More for Reasoning | [arXiv:2502.03387 PDF](https://arxiv.org/pdf/2502.03387) (`1.68 MB`) | `2502.03387_LIMO.txt`（本地离线文本缓存未发布） (`57 KB`) | arXiv PDF + pdftotext | `a4f2ac531f22` |
| [2502.11886](https://arxiv.org/abs/2502.11886) | `2025/02/17` | LIMR: Less is More for RL Scaling | [arXiv:2502.11886 PDF](https://arxiv.org/pdf/2502.11886) (`0.47 MB`) | `2502.11886_LIMR.txt`（本地离线文本缓存未发布） (`23 KB`) | arXiv PDF + pdftotext | `0ed638f37717` |
| [2509.17567](https://arxiv.org/abs/2509.17567) | `2025/09/22` | LIMI: Less is More for Agency | [arXiv:2509.17567 PDF](https://arxiv.org/pdf/2509.17567) (`1.88 MB`) | `2509.17567_LIMI.txt`（本地离线文本缓存未发布） (`107 KB`) | arXiv PDF + pdftotext | `cd0c87edcd3a` |
| [2506.20512](https://arxiv.org/abs/2506.20512) | `2025/06/25` | OctoThinker: Mid-training Incentivizes Reinforcement Learning Scaling | [arXiv:2506.20512 PDF](https://arxiv.org/pdf/2506.20512) (`2.84 MB`) | `2506.20512_OctoThinker.txt`（本地离线文本缓存未发布） (`79 KB`) | arXiv PDF + pdftotext | `9811dc3e4d65` |
| [2601.18418](https://arxiv.org/abs/2601.18418) | `2026/01/26` | daVinci-Dev: Agent-native Mid-training for Software Engineering | [arXiv:2601.18418 PDF](https://arxiv.org/pdf/2601.18418) (`1.80 MB`) | `2601.18418_daVinci-Dev.txt`（本地离线文本缓存未发布） (`72 KB`) | arXiv PDF + pdftotext | `f8e629d40467` |
| [2602.02619](https://arxiv.org/abs/2602.02619) | `2026/02/02` | daVinci-Agency: Unlocking Long-Horizon Agency Data-Efficiently | [arXiv:2602.02619 PDF](https://arxiv.org/pdf/2602.02619) (`5.16 MB`) | `2602.02619_daVinci-Agency.txt`（本地离线文本缓存未发布） (`71 KB`) | arXiv PDF + pdftotext | `9705922f6b52` |
| [2603.13023](https://arxiv.org/abs/2603.13023) | `2026/03/13` | daVinci-Env: Open SWE Environment Synthesis at Scale | [arXiv:2603.13023 PDF](https://arxiv.org/pdf/2603.13023) (`2.18 MB`) | `2603.13023_OpenSWE-daVinci-Env.txt`（本地离线文本缓存未发布） (`73 KB`) | arXiv PDF + pdftotext | `bfea430570de` |
| [2504.03160](https://arxiv.org/abs/2504.03160) | `2025/04/04` | DeepResearcher: Scaling Deep Research via Reinforcement Learning in Real-world Environments | [arXiv:2504.03160 PDF](https://arxiv.org/pdf/2504.03160) (`1.11 MB`) | `2504.03160_DeepResearcher.txt`（本地离线文本缓存未发布） (`72 KB`) | arXiv PDF + pdftotext | `132d2eaede6f` |
| [2510.11661](https://arxiv.org/abs/2510.11661) | `2025/10/13` | SR-Scientist: Scientific Equation Discovery With Agentic AI | [arXiv:2510.11661 PDF](https://arxiv.org/pdf/2510.11661) (`2.49 MB`) | `2510.11661_SR-Scientist.txt`（本地离线文本缓存未发布） (`81 KB`) | arXiv PDF + pdftotext | `b7acf9b0f941` |
| [2606.16497](https://arxiv.org/abs/2606.16497) | `2026/06/15` | daVinci-kernel: Co-Evolving Skill Selection, Summarization, and Utilization via RL for GPU Kernel Optimization | [arXiv:2606.16497 PDF](https://arxiv.org/pdf/2606.16497) (`1.36 MB`) | `2606.16497_daVinci-kernel.txt`（本地离线文本缓存未发布） (`75 KB`) | arXiv PDF + pdftotext | `569498007bf8` |
| [2602.01334](https://arxiv.org/abs/2602.01334) | `2026/02/01` | What Does Vision Tool-Use Reinforcement Learning Really Learn? Disentangling Tool-Induced and Intrinsic Effects for Crop-and-Zoom | [arXiv:2602.01334 PDF](https://arxiv.org/pdf/2602.01334) (`6.37 MB`) | `2602.01334_MED-VisionToolUse.txt`（本地离线文本缓存未发布） (`83 KB`) | arXiv PDF + pdftotext | `62f52e4ab7a8` |

### 3.2 前沿自主数据清理 Agent 与多轮轨迹手术系列（9 篇）

| arXiv ID | 日期 | 论文标题 | 上游 PDF（离线归档大小） | 离线纯文本缓存（本地未发布） | 来源 | PDF SHA-256（前 12 位） |
|---|---|---|---|---|---|---|
| [2607.06140](https://arxiv.org/abs/2607.06140) | `2026/07/07` | CurateEvo: Data-Curation Evolving for Agentic Post-Training | [arXiv:2607.06140 PDF](https://arxiv.org/pdf/2607.06140) (`0.71 MB`) | `2607.06140_CurateEvo.txt`（本地离线文本缓存未发布） (`65 KB`) | arXiv PDF + pdftotext | `7f5aaffc6f55` |
| [2608.14765](https://arxiv.org/abs/2608.14765) | `2026/08/14` | Agentic Data Cleaning Without a Clean Reference: An Experimental Study of Capabilities and Trade-offs | [arXiv:2608.14765 PDF](https://arxiv.org/pdf/2608.14765) (`0.33 MB`) | `2608.14765_RefFree-Agentic-Cleaning.txt`（本地离线文本缓存未发布） (`80 KB`) | arXiv PDF + pdftotext | `8ff2d68e61d1` |
| [2607.17205](https://arxiv.org/abs/2607.17205) | `2026/07/19` | A Systematic Evaluation of Trajectory Data Curation for LoRA Fine-Tuning of Code Agents | [arXiv:2607.17205 PDF](https://arxiv.org/pdf/2607.17205) (`0.39 MB`) | `2607.17205_LoRA-CodeAgent-Curation.txt`（本地离线文本缓存未发布） (`32 KB`) | arXiv PDF + pdftotext | `22d6e111558d` |
| [2607.18161](https://arxiv.org/abs/2607.18161) | `2026/07/20` | TRIM: Reducing AI-Generated CodeSlop via Agent Trajectory Minimization | [arXiv:2607.18161 PDF](https://arxiv.org/pdf/2607.18161) (`9.18 MB`) | `2607.18161_TRIM-CodeSlop.txt`（本地离线文本缓存未发布） (`66 KB`) | arXiv PDF + pdftotext | `79849e2ff7f9` |
| [2610.02826](https://arxiv.org/abs/2610.02826) | `2026/10/02` | Scaling Trajectories for Complex Tasks through Recursive Self-Rewrite | [arXiv:2610.02826 PDF](https://arxiv.org/pdf/2610.02826) (`0.96 MB`) | `2610.02826_RSR-RecursiveSelfRewrite.txt`（本地离线文本缓存未发布） (`58 KB`) | arXiv PDF + pdftotext | `24ae4ec47493` |
| [2601.01426](https://arxiv.org/abs/2601.01426) | `2026/01/04` | SWE-Lego: Pushing the Limits of Supervised Fine-tuning for Software Issue Resolving | [arXiv:2601.01426 PDF](https://arxiv.org/pdf/2601.01426) (`7.31 MB`) | `2601.01426_SWE-Lego.txt`（本地离线文本缓存未发布） (`71 KB`) | arXiv PDF + pdftotext | `d76cd2919b49` |
| [2501.14755](https://arxiv.org/abs/2501.14755) | `2024/12/23` | Data-Juicer 2.0: Cloud-Scale Adaptive Data Processing for and with Foundation Models | [arXiv:2501.14755 PDF](https://arxiv.org/pdf/2501.14755) (`4.04 MB`) | `2501.14755_Data-Juicer-2.0.txt`（本地离线文本缓存未发布） (`136 KB`) | arXiv PDF + pdftotext | `5e867a91308a` |
| [2610.10310](https://arxiv.org/abs/2610.10310) | `2026/10/07` | RSIGym: A Flexible Environment for Recursive Self-Improvement | [arXiv:2610.10310 PDF](https://arxiv.org/pdf/2610.10310) (`0.76 MB`) | `2610.10310_RSIGym.txt`（本地离线文本缓存未发布） (`55 KB`) | arXiv PDF + pdftotext | `98bab004313d` |
| [2607.05378](https://arxiv.org/abs/2607.05378) | `2026/07/06` | CompactionRL: Reinforcement Learning with Context Compaction for Long-Horizon Agents | [arXiv:2607.05378 PDF](https://arxiv.org/pdf/2607.05378) (`0.52 MB`) | `2607.05378_CompactionRL.txt`（本地离线文本缓存未发布） (`58 KB`) · [arXiv HTML](https://arxiv.org/html/2607.05378) | arXiv PDF + TXT软链 | `a1a829f967d4` |

### 3.3 3D 视觉代码、Rubric 防 Hack 与 H2 2026 后训练 RL 蓝图系列（21 篇）

| arXiv ID | 日期 | 论文标题 | 上游 PDF（离线归档大小） | 离线纯文本缓存（本地未发布） | 来源 | PDF SHA-256（前 12 位） |
|---|---|---|---|---|---|---|
| [2611.28783](https://arxiv.org/abs/2611.28783) | `2026/11/21` | 3DCodeFactory: Scaling Training Data for 3D Code Agents | [arXiv:2611.28783 PDF](https://arxiv.org/pdf/2611.28783) (`18.88 MB`) | `2611.28783_3DCodeFactory.txt`（本地离线文本缓存未发布） (`119 KB`) · [arXiv HTML](https://arxiv.org/html/2611.28783) | arXiv PDF + TXT软链 | `cfd711668d5d` |
| [2611.10768](https://arxiv.org/abs/2611.10768) | `2026/11/07` | BlenderFORGE: Framework for Optimizing Reactive 3D-Graphics Editing Ability of MLLMs | [arXiv:2611.10768 PDF](https://arxiv.org/pdf/2611.10768) (`11.98 MB`) | `2611.10768_BlenderFORGE.txt`（本地离线文本缓存未发布） (`109 KB`) · [arXiv HTML](https://arxiv.org/html/2611.10768) | arXiv PDF + TXT软链 | `914d22e6a7d8` |
| [2610.22341](https://arxiv.org/abs/2610.22341) | `2026/10/15` | 3DCodeVerse: Exploring 3D Worlds as Code | [arXiv:2610.22341 PDF](https://arxiv.org/pdf/2610.22341) (`6.76 MB`) | `2610.22341_3DCodeVerse.txt`（本地离线文本缓存未发布） (`175 KB`) | PDF软链 + TXT软链 | `11b0aa916b55` |
| [2609.25270](https://arxiv.org/abs/2609.25270) | `2026/09/21` | RULER: Instance-aware Rubric Rewards for SVG Generation | [arXiv:2609.25270 PDF](https://arxiv.org/pdf/2609.25270) (`1.16 MB`) | `2609.25270_SVG-RULER.txt`（本地离线文本缓存未发布） (`84 KB`) · [arXiv HTML](https://arxiv.org/html/2609.25270) | arXiv PDF + TXT软链 | `2d7603441a4b` |
| [2610.11543](https://arxiv.org/abs/2610.11543) | `2026/10/08` | Learning the Loop, Not Just the Page: Execution-Grounded Loop Learning for Web Generation | [arXiv:2610.11543 PDF](https://arxiv.org/pdf/2610.11543) (`3.65 MB`) | `2610.11543_WebLoop.txt`（本地离线文本缓存未发布） (`77 KB`) · [arXiv HTML](https://arxiv.org/html/2610.11543) | arXiv PDF + TXT软链 | `6499ba36631c` |
| [2611.40817](https://arxiv.org/abs/2611.40817) | `2026/11/30` | CodingDINO: Learning to Represent What We See as Code with Agentic Reinforcement Learning | [arXiv:2611.40817 PDF](https://arxiv.org/pdf/2611.40817) (`17.15 MB`) | `2611.40817_CodingDINO.txt`（本地离线文本缓存未发布） (`76 KB`) | arXiv PDF + pdftotext | `48d13c9a14cb` |
| [2612.00307](https://arxiv.org/abs/2612.00307) | `2026/11/30` | Who Drew That Pixel? Fine-Grained Visual Attribution for Image-to-Code Generation and Editing | [arXiv:2612.00307 PDF](https://arxiv.org/pdf/2612.00307) (`8.43 MB`) | `2612.00307_RA-GRPO-VisualAttr.txt`（本地离线文本缓存未发布） (`82 KB`) | arXiv PDF + pdftotext | `9540048ed8ea` |
| [2612.02434](https://arxiv.org/abs/2612.02434) | `2026/12/01` | Code-based Image Generation: Benchmarking, Baselines, and Improved Rewards | [arXiv:2612.02434 PDF](https://arxiv.org/pdf/2612.02434) (`8.32 MB`) | `2612.02434_Pictor-27B-CodeImgGen.txt`（本地离线文本缓存未发布） (`89 KB`) | arXiv PDF + pdftotext | `6b11ee697f37` |
| [2611.38264](https://arxiv.org/abs/2611.38264) | `2026/11/27` | One Worse Image Flips the Winner: Candidate-Set Sensitivity of Multimodal Judges and Swap-Pair Rewards for Image Generation | [arXiv:2611.38264 PDF](https://arxiv.org/pdf/2611.38264) (`22.06 MB`) | `2611.38264_Swap-Pair-Rewards.txt`（本地离线文本缓存未发布） (`218 KB`) | arXiv PDF + pdftotext | `b4f09f0368ce` |
| [2609.38847](https://arxiv.org/abs/2609.38847) | `2026/09/30` | Scoring Higher, Answering Worse: Mitigating Reward Hacking in Rubric-Based RL via Protocol-Level Rubrics | [arXiv:2609.38847 PDF](https://arxiv.org/pdf/2609.38847) (`0.76 MB`) | `2609.38847_ProRubric.txt`（本地离线文本缓存未发布） (`94 KB`) | arXiv PDF + pdftotext | `5d17b50794ba` |
| [2610.33512](https://arxiv.org/abs/2610.33512) | `2026/10/24` | Eat Your Precision: Precision Objective Mitigates Reward Hacking in Rubric-based RL | [arXiv:2610.33512 PDF](https://arxiv.org/pdf/2610.33512) (`1.83 MB`) | `2610.33512_FORK-PrecisionRubric.txt`（本地离线文本缓存未发布） (`104 KB`) | arXiv PDF + pdftotext | `2dd11d1a5bcc` |
| [2608.11669](https://arxiv.org/abs/2608.11669) | `2026/08/12` | Rubric Dropout: A Simple Way to Mitigate Reward Hacking in Rubric-Based RL | [arXiv:2608.11669 PDF](https://arxiv.org/pdf/2608.11669) (`1.65 MB`) | `2608.11669_Rubric-Dropout.txt`（本地离线文本缓存未发布） (`71 KB`) | arXiv PDF + pdftotext | `eb36dc9b05f7` |
| [2611.29651](https://arxiv.org/abs/2611.29651) | `2026/11/22` | Which Loopholes Get Found? Predicting Reward Hacking of LLM Judges Before RL Training | [arXiv:2611.29651 PDF](https://arxiv.org/pdf/2611.29651) (`0.56 MB`) | `2611.29651_Which-Loopholes-Get-Found.txt`（本地离线文本缓存未发布） (`68 KB`) | arXiv PDF + pdftotext | `e22261e20a3a` |
| [2607.23711](https://arxiv.org/abs/2607.23711) | `2026/07/26` | The Intruder Threshold: A Spectral Law for LoRA Fine-Tuning | [arXiv:2607.23711 PDF](https://arxiv.org/pdf/2607.23711) (`0.76 MB`) | `2607.23711_Intruder-Threshold-LoRA.txt`（本地离线文本缓存未发布） (`58 KB`) | arXiv PDF + pdftotext | `44bf6d254170` |
| [2611.27148](https://arxiv.org/abs/2611.27148) | `2026/11/20` | Structure Over Scale: Rethinking Adaptation for Reinforcement Learning with Verifiable Rewards | [arXiv:2611.27148 PDF](https://arxiv.org/pdf/2611.27148) (`0.67 MB`) | `2611.27148_Structure-Over-Scale-RLVR.txt`（本地离线文本缓存未发布） (`85 KB`) | arXiv PDF + pdftotext | `9c7b46c4cb00` |
| [2609.20807](https://arxiv.org/abs/2609.20807) | `2026/09/17` | Score Centering Stabilizes Off-policy Reinforcement Learning | [arXiv:2609.20807 PDF](https://arxiv.org/pdf/2609.20807) (`1.29 MB`) | `2609.20807_Score-Centering-RL.txt`（本地离线文本缓存未发布） (`55 KB`) | arXiv PDF + pdftotext | `73173515a8f1` |
| [2610.21682](https://arxiv.org/abs/2610.21682) | `2026/10/15` | Router Drift Control: Mitigating Off-Policy Degradation in Mixture-of-Experts Reinforcement Learning | [arXiv:2610.21682 PDF](https://arxiv.org/pdf/2610.21682) (`0.75 MB`) | `2610.21682_Router-Drift-Control-MoE.txt`（本地离线文本缓存未发布） (`44 KB`) | arXiv PDF + pdftotext | `b7f1faf76087` |
| [2612.06392](https://arxiv.org/abs/2612.06392) | `2026/12/03` | VideoPkg: Bringing Code-as-Action to Small Video Agents | [arXiv:2612.06392 PDF](https://arxiv.org/pdf/2612.06392) (`6.18 MB`) | `2612.06392_VideoPkg.txt`（本地离线文本缓存未发布） (`97 KB`) | arXiv PDF + pdftotext | `bd8dd4afd6c3` |
| [2611.02710](https://arxiv.org/abs/2611.02710) | `2026/11/02` | MicroMouse: Masking Harmful Supervision in Long CoT via Relative Potential | [arXiv:2611.02710 PDF](https://arxiv.org/pdf/2611.02710) (`1.06 MB`) | `2611.02710_MicroMouse.txt`（本地离线文本缓存未发布） (`80 KB`) | arXiv PDF + pdftotext | `0a9aecd7210e` |
| [2611.37223](https://arxiv.org/abs/2611.37223) | `2026/11/27` | PRFT: Prefix Rejection Fine-Tuning for Multimodal Reasoning Distillation | [arXiv:2611.37223 PDF](https://arxiv.org/pdf/2611.37223) (`2.38 MB`) | `2611.37223_PRFT.txt`（本地离线文本缓存未发布） (`82 KB`) | arXiv PDF + pdftotext | `4edca77cf57a` |
| [2612.04220](https://arxiv.org/abs/2612.04220) | `2026/12/02` | StratEdit: Curing Overthinking via 0.3% Weight Edits Without RL | [arXiv:2612.04220 PDF](https://arxiv.org/pdf/2612.04220) (`1.98 MB`) | `2612.04220_StratEdit.txt`（本地离线文本缓存未发布） (`108 KB`) | arXiv PDF + pdftotext | `0c8cf69dce43` |

---

## 四、同级目录已有本地参考资产（避免重复归档）

- **SII `801-30B` RSI 技术报告**：[report.pdf](https://github.com/GAIR-NLP/801-30B/blob/main/report.pdf)（`12.79 MB`，39 页，已配精读笔记 [sii-801-30b-rsi-2026/README.md](../sii-801-30b-rsi-2026/README.md)）。
- **本地 `3DCodeFactory` 原始镜像仓**：[3DCodeFactory-repo](https://github.com/3DCodeFactory/3DCodeFactory)（已软链为 `repos/3DCodeFactory`）与原始多模态解包目录 [arxiv-2611.28783](../arxiv-2611.28783/README.md)（其 `paper.txt`/`paper.html` 已软链复用）。
- **本地 `3DCodeVerse` 原始目录**：[arxiv-2610.22341](../arxiv-2610.22341/README.md)（其 `3dcodeverse-paper.pdf` 与 `paper.txt` 均已双软链复用）。
- **历史 `arxiv-*` HTML/TXT 缓存**：[arxiv-2611.10768](../arxiv-2611.10768/README.md)（BlenderFORGE）、[arxiv-2607.05378](../arxiv-2607.05378/README.md)（CompactionRL）、[arxiv-2609.25270](../arxiv-2609.25270/README.md)（SVG-RULER）、[arxiv-2610.11543](../arxiv-2610.11543/README.md)（WebLoop）的 `paper.txt` 与 `paper.html` 均已通过软链零拷贝接入 `papers/`，本次仅补齐对应 `.pdf`。
