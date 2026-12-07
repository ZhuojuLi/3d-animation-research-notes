# 02 · GAIR-NLP Automated Data Curation & Post-Training Agent Deep Dive (Implementation-Grade Extraction)

> 公开整理版 · 2026-12-07。保留成文时点的核验边界与结论；本机路径、内部节点/代理端口、原始提交编号及离线缓存（`papers/` PDF/纯文本、`repos/` 浅克隆与 `archive_manifest.json`）已按 [整理说明](../../PROVENANCE.md) 脱敏泛化或改链至上游公开仓库/arXiv，未收录本地附件均标注为“本地未发布”。

- **Date**: `2026-12-07`
- **Role**: `lora-forgetting` (Track 02 — GAIR-NLP Data Cleaning & Curation Agent Architecture Dissection)
- **Target Problem**: Our 3D visual-coding SFT datasets (`Three.js` / `Blender bpy` / `CadQuery` / `2D`) have historically been hard to score objectively, allowing silent trajectory pathologies (e.g., Turn-1 `39.4 KB` monolithic Blender dumps, `99.6%` orphan compaction continuation tails, flat/dark `aesthetic_lighting` renders supervised with `loss=True`, blind `read_image` boilerplate, and `33–55%` `<think>` slack) to pass basic formatting checks and degrade post-SFT performance.
- **Local Context Baseline**: Builds directly on our existing SII/GAIR RSI audit in [sii-801-30b-rsi-2026/README.md](../sii-801-30b-rsi-2026/README.md) (which already covers `801-30B` Table 4 Anti-Hacking, `ASI-Evolve`, and `Nex-N2.6` without duplication here) and targets our `Qwen4-35B-A3B` / `Qwen3.8-27B` visual-coding pipeline.
- **Evidence Standard**: Every paper, arXiv ID, publication date, formula, and `github.com/GAIR-NLP/*` repository structure below is verified against live primary sources as of `2026-12-07`.

---

## Executive Summary: Five Cloneable GAIR-NLP Primitives for 3D SFT Curation

Across GAIR-NLP's 2024–2026 data-centric systems (`ProX`, `LIMO/LIMR/LIMI`, `DatasetResearch`, `MegaScience`, `Data Darwinism I/II`, `DataOrchestra`, `daVinci-Dev/Agency/Env`, and `MED`), **five concrete engineering mechanisms** directly solve why our 3D SFT data was unjudgeable and poisoned downstream training:

1. **Closed-Loop Evolutionary Curation with Persistent Memory (`DataEvolve`, `arXiv:2603.14420`, `2026-03-15`, [`GAIR-NLP/DataEvolve`](https://github.com/GAIR-NLP/DataEvolve))**: Replace one-pass manual QA prompts with a 4-role loop (`Data Observer → Strategy Designer → Data Cleaner/Executor → Quality Judge`) backed by two JSONL memory stores (`experience_database.jsonl` + `prompt.jsonl`) using **elitist best-parent selection + diagnostic mutation**. *Crucial 3D patch*: replace its fixed 30-iteration budget with adaptive plateau stopping + a Gold-Set `FPR ≤ 2%` gate to prevent over-cleaning.
2. **Programmatic Sandbox DSL + Per-Example Triage (`ProX`, `arXiv:2409.17115` + `DataOrchestra`, `arXiv:2607.24717`, `2026-07-27`)**: Never run uniform full-LLM rewriting over an entire corpus. First triage every trajectory into **`Drop / Untouch / Clean`** (`DataOrchestra`), protecting already-clean 3D episodes (`Untouch`) from rewrite noise; then execute deterministic, zero-hallucination **DSL operators** (`ProX` `drop_doc / remove_lines / normalize` → extended for 3D into `mask_turn_loss / trim_think_slack / strip_orphan_compaction`) inside a Python sandbox before ever invoking an LLM refiner.
3. **Strict `L4` vs. `L5` vs. `L7` Boundary for Multimodal Code (`Data Darwinism Part I`, `arXiv:2602.07824`, `2026-02-08`)**: In 3D code trajectories, **`L4` (structural refinement without inventing facts)** maps safely to `<think>` slack trimming and noise-line pruning; **`L5` (cognitive completion)** is *only* safe for rewriting blind visual self-critique grounded strictly in an already-rendered PNG + actual `CodeDiff`; **`L7` (executable environment verification)** is mandatory before any code edit receives `loss=True`—**never let an L4/L5 LLM fabricate unexecuted `bpy`/Three.js code!**
4. **Extreme Signal-Density Selection (`LIMI`, `arXiv:2509.17567` + `LIMR`, `arXiv:2502.11886` + `LIMO`, `arXiv:2502.03387`)**: `LIMI` doubled `Qwen3-32B` AgencyBench (`8.4% → 20.5%`) while *improving* OOD (`35.2% → 37.1%`) with just **78 curated trajectories**, and `LIMR` beat an 8,523-sample pool using **1,389** samples scored by learning-curve alignment $s_i$. For `Qwen4-35B-A3B` (already `32/32` zero-SFT on multi-turn 3D), **curating a `200–800` Golden Seed** via `LIMO` difficulty bracketing (`pass@8 ∈ [1/8, 3/8]`) + `LIMI` zero-defect verification + `LIMR` trajectory alignment beats mixing 28K uneven trajectories into SFT.
5. **Semantic Thresholding + Visual-Tool Call-Gain Attribution (`daVinci-Agency`, `arXiv:2602.02619` + `daVinci-Env`, `arXiv:2603.13023` + `MED`, `arXiv:2602.01334`, ICML 2026)**: Unfiltered long-horizon trajectories collapse model scores (`~0.205` in `daVinci-Agency`), whereas strict semantic-alignment filtering (`s ≥ 0.8`) lets **239** stitched long-horizon trajectories (`~85K` tok / `~116` tool calls) lift `GLM-4.6` **`+47%` on Toolathlon**. Crucially, `GAIR-NLP/Med`'s 4-term decomposition proves visual tool-use RL often achieves zero **Call Gain** (merely reducing **Call/Schema Harm**) unless training data explicitly isolates trajectories where `read_image` detects and repairs real intrinsic visual defects!

---

## 1. `DataEvolve` (Data Darwinism Part II) & `Data Darwinism Part I` / `daVinci-LLM`

### 1.1 Verified Primary Sources & Live `GAIR-NLP/DataEvolve` Codebase Architecture

| System | Exact arXiv ID & Date | Venue / Status | Official GitHub Repo | Verified Scale & Core Artifact |
|---|---|---|---|---|
| **Data Darwinism Part I** (*Unlocking the Value of Scientific Data for Pre-training*) | [`arXiv:2602.07824`](https://arxiv.org/abs/2602.07824) (`2026-02-08`) | ACL 2026 | [`GAIR-NLP/Data-Darwinism`](https://github.com/GAIR-NLP/Data-Darwinism) | L0–L9 taxonomy; `Darwin-Science` (`~900B` raw STEM books/papers processed L0→L5; `+2.12–2.95` overall / `+5.60–8.40` domain-aligned on `daVinci-origin-3B/7B`) |
| **Data Darwinism Part II: DataEvolve** (*AI can Autonomously Evolve Pretraining Data Curation*) | [`arXiv:2603.14420`](https://arxiv.org/abs/2603.14420) (`2026-03-15`) | 2026 Preprint + Open Code | [`GAIR-NLP/DataEvolve`](https://github.com/GAIR-NLP/DataEvolve) | 4-agent closed evolutionary loop; `30` generations/category × `8` categories on `672B` Nemotron-CC → **`504B` `Darwin-CC`** (outperforms DCLM, Ultra-FineWeb, FineWeb-Edu on 3B pretraining) |
| **daVinci-LLM** (*Towards the Science of Pretraining*) | [`arXiv:2603.27164`](https://arxiv.org/abs/2603.27164) (`2026-03-28`) | 2026 Open-Science Pretraining | [`GAIR-NLP/daVinci-LLM`](https://github.com/GAIR-NLP/daVinci-LLM) | Full traceable L0–L5 pretraining (**`daVinci-LLM-3B`**, `8T` tokens, `51.72` avg vs `OLMo-3 7B` `51.65`, MATH `62.80` vs `39.60`; note `daVinci-origin-3B/7B` is from Part I `2602.07824`) |

**Exact Verified Repository Tree of [`GAIR-NLP/DataEvolve`](https://github.com/GAIR-NLP/DataEvolve)** *(License note: repository has **no `LICENSE` file** as of `2026-12-07` — treat as reference only and implement a **clean-room port**)*:
```text
DataEvolve/
├── pipeline.py                  # Main orchestrator executing the Observe -> Design -> Clean -> Judge loop
├── config.py                    # Category specs, iteration budget (default 30), API/model endpoints
├── observer/                    # Top-level Data Observer: diagnoses recurring defects on raw category samples
├── prompt_designer/             # Top-level Strategy Designer: mutates best parent prompt using Experience + Strategy pools
├── executor/                    # Top-level Data Cleaner / Executor: runs evolved prompts/scripts over sample batches
├── quality_judge/               # Top-level Quality Judge: scores (orig, cleaned) pairs 1-10 + residual flaw comments
├── clean/                       # Standalone API cleaning scripts (api_clean.py, sample_clean.sh, utils.py)
├── tools/                       # Top-level helper execution / evaluation tools
├── utils/                       # Top-level JSONL I/O, formatting, logging utilities
└── data/
    └── level={level}--domain={domain}--content={content}/
        ├── sample_data/sample_data.jsonl   # Stratified raw category sample input
        ├── experience_database.jsonl       # Persistent Experience Pool (discovered defects & diagnostics)
        └── prompt.jsonl                    # Persistent Strategy Pool (candidate prompts, scores, feedback)
```
*(Uses standard `OPENAI_API_KEY` / `OPENAI_BASE_URL` env configuration; runs directly via `python pipeline.py` and scales cleanly across heterogeneous categories using Ray.)*

### 1.2 Exact Evolutionary Loop, Pool Schemas & Elitist Update Mechanics

Unlike single-pass LLM auditors, `DataEvolve` treats curation instructions/scripts as evolving genotypes scoped per data category `(level, domain, content)`:

1. **Data Observer (`observer/`)**: Samples raw documents from `sample_data.jsonl` and extracts structured recurring defect patterns (HTML/navigation debris, broken LaTeX/tables, boilerplate footers, code comment remnants), appending novel failure modes to **`experience_database.jsonl`** (the **Experience Pool**).
2. **Strategy Designer (`prompt_designer/`)**: Reads both the **Experience Pool** (`experience_database.jsonl`) and the **Strategy Pool** (`prompt.jsonl`).
   - **Elitist Best-Parent Selection Rule** (NOT random crossover or gradient weights): At generation $t \to t+1$, the Strategy Designer retrieves the **single highest-scoring parent strategy** $S^* = \arg\max_{S \in \mathcal{P}_{\text{strat}}} \bar{J}(S)$ along with its Quality Judge diagnostic comments (what improved, what defects persisted, what edge cases broke) and generates a targeted textual/structural mutation $S_{t+1}$. Lower-scoring branches are pruned naturally rather than merged blindly.
3. **Data Cleaner / Executor (`executor/`, plus standalone `clean/api_clean.py`)**: Applies candidate strategy $S_{t+1}$ to the category evaluation slice—using open-weights instruction models (e.g., `Qwen2.5-Coder-32B-Instruct` or fast refiner endpoints) to execute evolved cleaning prompts and/or generated cleaning filters.
4. **Quality Judge (`quality_judge/`)**: Evaluates every `(original_doc, cleaned_doc)` pair on a **1–10 scalar rubric** alongside free-text diagnostic critiques of improvements and remaining flaws.
   - **Fitness Score**: $\bar{J}(S_{t+1}) = \frac{1}{N}\sum_{j=1}^N \text{score}(\text{orig}_j, \text{clean}_j)$.
   - **Persistence**: Writes `(gen_id, parent_id, strategy_text, mean_score, per_doc_diagnostics)` back to `prompt.jsonl` and appends newly exposed residual failure patterns to `experience_database.jsonl`.

**How `DataEvolve` Scales from Evolution Samples to 672B Tokens (`Darwin-CC`) — And Its 3 Documented Failure Modes**:
- Running downstream 3B pretraining per mutation is impossible, so `DataEvolve` decouples **inner evolutionary search** (30 generations on small category slices judged by sample-level Quality Judge fitness) from **outer mass deployment** (locking the top evolved strategy per category and distributing execution across 672B tokens via Ray to emit 504B `Darwin-CC`).
- **Three explicit failure modes documented in `arXiv:2603.14420` (and how our 3D clone MUST fix them)**:
  1. **Rigid Fixed Generation Cap (No Adaptive Stopping)**: Default runs burn all 30 iterations per category even after fitness saturates. *3D Fix*: Stop early when rolling 3-generation fitness gain $\Delta \bar{J} < 0.05$ or Gold-Set recall plateaus.
  2. **Premature Local-Optimum Stagnation**: Elitist greedy selection can trap `prompt_designer` in superficial wording tweaks. *3D Fix*: Combine elitist selection with `801-30B`-style **negative-memory logging** (explicitly listing ruled-out/rejected mutations in `experience_database.jsonl`) and periodic diversity restarts from top-3 strategies.
  3. **Over-Cleaning & Semantic Degradation**: Aggressive prompt evolution strips rare domain syntax or valid code structure under the guise of "noise removal." *3D Fix*: Mandatory **Gold-Set False-Positive Gate (`FPR ≤ 2%` on known-good 3D trajectories)** + `DataOrchestra`'s `Untouch` bypass before any strategy enters production!

### 1.3 Complete Data Darwinism `L0–L9` Taxonomy Mapped to Multimodal 3D Code Trajectories

| Level | `Data Darwinism I` (`2602.07824`) Definition | Exact Mapping to Our 3D / Visual-Coding SFT & RFT Pipeline | Safe for 3D Code? |
|---|---|---|---|
| **L0** | **Data Acquisition** (raw collection) | Raw multi-turn trajectories from Claude/Kimi/Qwen3.8/Qwen4 rollouts, Blender PBR scripts, Three.js scenes, CadQuery repos. | Input only |
| **L1** | **Format Normalization** (OCR, parsing, schema) | Unified `messages[]` + `images[]` schema, tool-call XML/JSON canonicalization, `Qwen4Tokenizer` ID-level TITO alignment. | **Mandatory ($0)** |
| **L2** | **Rule-Based Filtering** (heuristics, dedup) | AST parse gate, Turn-1 monolith size cap (`scene.py` LOC/KB), orphan compaction-tail detection (`749/752` skew), `801-30B` Table 4 6-class Anti-Hacking regex, `<think>` repetition cap. | **Mandatory ($0)** |
| **L3** | **Lightweight Model Filtering** (classifiers) | Frozen **DINOv2 / SigLIP2 / Depth Anything V2** multi-view geometry/semantic check + `DataOrchestra`-style **`Drop / Untouch / Clean`** triage router. | **Mandatory ($0 GPU)** |
| **L4** | **Generative Refinement** (remove noise, fix broken format **without adding external facts**) | **SAFE**: Trimming redundant `<think>` slack, stripping boilerplate/failed-loop chatter via `loss_mask=False`, cleaning unexecuted comments. **FORBIDDEN**: Rewriting `bpy`/Three.js code without re-rendering! | **Safe ONLY for text/masking; NEVER unverified code** |
| **L5** | **Cognitive Completion** (explicate implicit reasoning steps to close the *Learnability Gap*) | **BOUNDED USE ONLY**: Upgrading terse/blind `read_image` responses (`"looks good"`) into explicit visual-to-code diagnosis **strictly conditioned on `(Render_t, CodeDiff_{t+1}, Render_{t+2})`**—explaining *why* the real verified `CodeDiff` fixed the visible defect in `Render_t`. | **Safe ONLY when grounded in real `Render_t` + verified `CodeDiff`** |
| **L6** | **Contextual Completion** (cross-doc background integration) | Injecting missing Blender 4.2/5.0 or CadQuery 2.6.1 API contracts into system/tool context before synthesis (not post-hoc fabrication). | Cold-start synthesis only |
| **L7** | **Environment Synthesis** (executable sandboxes verifying hypotheses via execution) | **CORE 3D GATE**: Headless Playwright/Chromium (Three.js 6-view) + Blender Cycles (4-view + `.glb` scene-graph/photometric telemetry) + OCCT `cad_inspect.py` executing every candidate trajectory! | **NON-NEGOTIABLE CORE** |
| **L8** | **Ecosystem Synthesis** (multi-agent interaction traces) | Red-vs-Blue RSI (`agentic_active_v2` 13-view visual critic + surgical repair actor + cross-family Kimi K3.1 Pro jury). | Active RSI Flywheel |
| **L9** | **World Synthesis** (closed-loop co-evolving curricula) | Autonomous procedural 3D failure-driven curriculum (`BlenderFORGE` perturbations + `DEO` challenger + `Qwen4` MoE RL). | Phase 3 Horizon |

---

## 2. `ProX`, `DataOrchestra`, `MegaScience` & `DatasetResearch`

### 2.1 `ProX` (`arXiv:2409.17115`, ICML 2025, [`GAIR-NLP/ProX`](https://github.com/GAIR-NLP/ProX)): Programmatic Cleaning via Deterministic DSL

*Programming Every Example: Lifting Pre-training Data Quality Like Experts at Scale* (`2024-09-25`) solves the #1 flaw of LLM-based data cleaning: **direct LLM text rewriting is expensive, non-deterministic, hallucinates facts, and destroys stylistic diversity**.

**Exact Cloneable Architecture**:
1. **Small Programmer Model (`0.3B–0.4B` `Prox-Refining-LM`)**: Instead of outputting rewritten documents, a tiny fine-tuned SLM outputs a **short executable DSL script** per document/chunk, executed inside a deterministic Python sandbox (used to clean `500B+` tokens into **`DCLM-Pro`**, yielding `>2%` downstream benchmark uplift at drastically reduced compute).
2. **Exact Verified Two-Level DSL Primitives**:
   - **Document-Level**:
     - `drop_doc()` — discard entire corrupted/low-value sample.
     - `keep_doc()` — pass document to chunk-level stage.
   - **Chunk-Level** (splits long docs into manageable `≤1,500`-word windows):
     - `remove_lines(line_start: int, line_end: int)` — surgically delete inclusive noisy line spans (footers, nav bars, boilerplate, stack-trace junk).
     - `normalize(source_str: str, target_str: str)` — deterministic substring normalization/artifact stripping.
     - `keep_chunk()` / `skip_chunk()` — leave clean chunks 100% untouched.

**Direct Port to Our 3D Multi-Turn Trajectory DSL (`3D-ProX`)**:
Rather than asking Kimi/LLM to rewrite 64K-token JSONL trajectories, our `StrategyDesignerAgent` emits deterministic programs over a **6-primitive 3D Trajectory DSL** executed in a pure-Python sandbox:
- `drop_episode(reason)` — reject broken final renders, unrecoverable orphan compaction tails, or Table 4 cheating.
- `keep_episode()` — fast-path `Untouch` passthrough.
- `mask_turn_loss(turn_idx, reason)` — set `loss=False` on Turn-1 monolithic dumps, dead-end crash turns, or regressive edits while preserving conversation context for subsequent recovery turns!
- `trim_think_slack(turn_idx, line_start, line_end)` — remove repetitive `<think>` loops inside an assistant turn without touching code/tool blocks.
- `strip_tool_noise(turn_idx, source_str, target_str)` — scrub dirty history echoes (e.g., `"(no content)"`, ANSI escape junk, redundant verbose stdout logs).
- `flag_for_l5_critique_repair(turn_idx)` — route *only* verified-fix turns with blind `read_image` commentary to bounded L5 visual-grounded explanation refinement.

### 2.2 `DataOrchestra` (`arXiv:2607.24717`, `2026-07-27`, [`GAIR-NLP/DataOrchestra`](https://github.com/GAIR-NLP/DataOrchestra)): Per-Example Triage

Building on our prior note in `sii-801-30b-rsi-2026/README.md`, primary-source inspection reveals the exact model stack and cost law of `DataOrchestra` (Huang, Wang, Xia, Liu — Fudan / SJTU / GAIR):
- **Hierarchical Routing**: A lightweight **Orchestrator** classifies each sample into **`Drop` / `Untouch` / `Clean`**, and for `Clean` dynamically selects only the required subset of three escalating stages + per-example instructions:
  1. **`NP` (Noise Pruning — `NP-0.6B`)**: Fine-tuned **`Qwen3-0.6B-Base`** (BF16, `d=1024`) executing ProX-style programmatic `remove_lines` deletion.
  2. **`SR` (Surface Rectification — `Qwen3-4B` non-thinking)**: Fixes mangled structural formatting/LaTeX/tables without changing semantics (`L4`).
  3. **`PA` (Pedagogical Augmentation — `Qwen3-4B` non-thinking)**: Expands implicit reasoning and conceptual clarity (`L5`).
- **Key Lesson for 3D SFT**: Uniform fixed pipelines (`Drop + NP + SR + PA` on every row) waste massive compute (`>1,236+ EFLOPs` at pretraining scale) *and* degrade already-clean samples via unnecessary rewriting. In 3D SFT, **clean multi-turn trajectories that pass L7 render telemetry + VLM aesthetic threshold MUST route to `Untouch`**!

### 2.3 `MegaScience` (`arXiv:2507.16812`, `2025-07-22`, COLM) & `DatasetResearch` (`arXiv:2508.06960`, `2025-08-09`)

- **`MegaScience`** ([`GAIR-NLP/MegaScience`](https://github.com/GAIR-NLP/MegaScience), `1.25M` mixed science instances + `650K` `TextbookReasoning` from `12K` university textbooks, `15`-benchmark `lm-open-science-evaluation`): Establishes strict **LLM-based decontamination + deduplication** and proves via systematic selection ablations (**difficulty-aware vs. response-length filtering vs. random**) that naive uniform mixtures lose to difficulty-and-length-calibrated subsets across Llama-3.1, Qwen2.5, and Qwen3.
- **`DatasetResearch`** ([`arXiv:2508.06960`](https://arxiv.org/abs/2508.06960), `208` real-world dataset demands + `20` hard corner cases in `DatasetResearch-pro` where `GPT-4o-search` scored lowest under SFT; frontier systems still peak around `22%` on `pro`): Introduces a **Tri-Dimensional Proxy Evaluation Framework** that directly solves our "how do we know cleaned data helps SFT *before* burning 16×H100 for 24 hours?" problem:
  1. **6-Dimension Metadata Alignment** (`o3`-parsed `Introduction`, `Task type`, `Question format`, `Input spec`, `Output format`, `Example samples` scored against target contract via BLEU/ROUGE/F1/EM/Acc);
  2. **Downstream SFT Proxy Correlation** (small-scale SFT canary validating actual student gain, exposing when static metadata/judge scores fail to translate to SFT lift);
  3. **Multi-Regime Generalization** (zero-shot, few-shot, and full-shot evaluation to catch overfitting vs. genuine skill transfer).
  - **Direct 3D Translation**: Never promote a `DataEvolve` cleaned dataset solely on Quality Judge scores! Require a **20–50 step LoRA Micro-SFT Canary** (`1×8` H100, `<30 min`) checking **both** 3D validation lift and `<1 pp` general-agent (`MF20`) drift before unlocking full training!

---

## 3. `LIMO / LIMO-v2`, `LIMR` & `LIMI`: Exact Selection Algorithms for a 3D Golden Seed

### 3.1 Exact Verified Selection Rubrics & Mathematical Formulas

| Framework | Exact arXiv & Date | Repo / HF | Dataset Compression | Exact Selection Algorithm / Formula | Verified Downstream Result |
|---|---|---|---|---|---|
| **`LIMO` / `LIMO-v2`** | [`arXiv:2502.03387`](https://arxiv.org/abs/2502.03387) (`2025-02-05`, COLM 2025) | [`GAIR-NLP/LIMO`](https://github.com/GAIR-NLP/LIMO) · `GAIR/LIMO-v2` | Tens of thousands → **`817`** (`LIMO`) / **`~800`** (`LIMO-v2`) | **2-Tier Difficulty Bracket**: (1) Filter trivial items using `Qwen2.5-Math-7B-Instruct`; (2) Sample `32` rollouts with `DeepSeek-R1-Distill-Qwen-32B` and retain ONLY hard cognitive-template items with **`1–3 / 32` pass rate**; (3) Curate step-by-step explicit solutions from `o1-preview` / `DeepSeek-R1` / `QwQ`. | `Qwen2.5-32B-Instruct` hits strong competition math (incl. `AIME25 ~44.6` on LIMO series) with `<1K` rows. |
| **`LIMR`** (*Less is More for RL Scaling*) | [`arXiv:2502.11886`](https://arxiv.org/abs/2502.11886) (`2025-02-17`) | [`GAIR-NLP/LIMR`](https://github.com/GAIR-NLP/LIMR) | `8,523` → **`1,389`** (`16.3%`) | **Learning Impact Measurement (LIM)** across monitored steps $k=1..K$: $$s_i = 1 - \frac{\sum_{k=1}^K \left(r_k^i - r_k^{\mathrm{avg}}\right)^2}{\sum_{k=1}^K \left(1 - r_k^{\mathrm{avg}}\right)^2}$$ Ranks samples by normalized alignment between sample $i$'s reward curve $r_k^i$ and the model's systemic average progression $r_k^{\mathrm{avg}}$. | `1,389`-sample subset matches/beats full `8,523`-sample math RL pool at `~6×` lower data volume. |
| **`LIMI`** (*Less is More for Agency*) | [`arXiv:2509.17567`](https://arxiv.org/abs/2509.17567) (`2025-09-22` / v2 `09-25`) | [`GAIR-NLP/LIMI`](https://github.com/GAIR-NLP/LIMI) · `GAIR/LIMI` | `10,000+` baseline scale → **`78` trajectories** | **3-Stage Expert Curation**: (1) `60` authentic dev/research multi-turn queries + `18` `GPT-5` PR-synthesized queries from `>10K`-star repos filtered by **4 PhD annotators**; (2) Human-AI interactive rollout with strong teacher (`GPT-5`) inside `SII CLI` capturing `(m_{i,j}, t_{i,j}, o_{i,j})`; (3) **Zero-defect verification** (flawless tool syntax, spec compliance, real multi-turn error correction, zero redundant loops). | `Qwen3-32B`: AgencyBench **`8.4% → 20.5%`** (+12.1 pp) while **OOD improved `35.2% → 37.1%`**; flagship LIMI hits **`73.5%`** AgencyBench, beating `10,000+`-sample baselines! |

### 3.2 How to Replicate `LIMI + LIMR` for 3D Visual Coding (`100–800` Golden Seed vs. 28K Noisy SFT)

Why did 180M-token / 28K-row SFT trigger `-30 pp` general forgetting on `Qwen3.8-27B` while `Qwen4-35B-A3B` already achieves `32/32` (`6.93` VLM) zero-SFT? Because dense base models already possess coding/tool syntax—dumping thousands of noisy, redundant, or half-broken 3D trajectories destroys base calibration without teaching new visual self-repair!

To build a **`200–800` Golden Seed** (for `Qwen4-35B-A3B` minimal CAD/2D cold-start OR Stage-4 on-policy `RFT` write-back) by combining `LIMO` + `LIMI` + `LIMR`:

1. **Step 1 — `LIMO` Difficulty Bracket on Target Student (`Qwen4-35B-A3B`)**:
   - Sample `N = 8` rollouts per prompt in our offline Docker sandbox (`Three.js` / `Blender` / `CadQuery` / `2D`).
   - **Drop saturated easy prompts** (`pass@8 ≥ 6/8` AND `aesthetic_lighting ≥ 7.5` — zero marginal value, causes over-drift).
   - **Drop unsolvable/underspecified prompts** (`0/8` pass across both student and teacher — corrupts gradients).
   - **Retain the Goldilocks bracket**: prompts with `pass@8 ∈ [1/8, 4/8]` OR `clean_pass = True` but `aesthetic_lighting ∈ [4.0, 6.5]` (exact zone of Qwen4's Blender L3/L4 `4.75–5.31` bottleneck!).
2. **Step 2 — `LIMI` Zero-Defect Trajectory Qualification (`m_{i,j}, t_{i,j}, o_{i,j}` Gate)**:
   - Require every admitted trajectory to satisfy **all 6 hard predicates**: (a) starts cleanly from Turn 0 (zero orphan compaction tails); (b) modular Turn-1 skeleton (`<25 KB`, never `39 KB` monolith); (c) `≥2` genuine `read_image` calls on *self-rendered* views; (d) positive verified visual-edit delta (`Δaesthetic_lighting ≥ +1.0` or `hard_defect: True → False` across `(Render_t → CodeDiff → Render_{t+1})`); (e) zero Table 4 anti-hacking or malformed tool calls; (f) clean final `aesthetic_lighting ≥ 7.5` + `overall ≥ 7.5` under position-swapped Kimi K3.1 Pro jury.
3. **Step 3 — `LIMR` Dynamic Pruning During Iterative RFT / RLVR**:
   - Across `K = 4–6` probe checkpoints during micro-RL or multi-round RSI flywheel, compute the exact `LIM` alignment score $s_i = 1 - \frac{\sum_k (r_k^i - r_k^{\mathrm{avg}})^2}{\sum_k (1 - r_k^{\mathrm{avg}})^2}$ for each prompt in our task pool.
   - Keep the **top `20–30%` highest-$s_i$ prompts** (typically `200–800` trajectories) for `RFT` / `ReMind` replay, pruning flat-0, flat-1, and erratic noisy prompts that drag down learning velocity.

---

## 4. `daVinci-Dev`, `daVinci-Agency`, `daVinci-Env (OpenSWE)` & `MED` (Vision Tool-Use Diagnosis)

### 4.1 Verified Trajectory-Quality Filters Across the `daVinci` Suite

| Project | Exact arXiv & Date | GitHub Repo | Exact Quality-Centric Filtering & Stitching Mechanisms | Quantitative Impact |
|---|---|---|---|---|
| **`daVinci-Dev`** (*Agent-native Mid-training for SWE*) | [`arXiv:2601.18418`](https://arxiv.org/abs/2601.18418) (`2026-01-26`, ICML 2026 Oral) | [`GAIR-NLP/daVinci-Dev`](https://github.com/GAIR-NLP/daVinci-Dev) | Splits into **Contextually-Native** ($\mathcal{D}_{\text{py}}^{\text{ctx}}$: permissive-license filter retains `60%` = **`~4.1M` PRs**, LLM-enhanced complete file-discovery → edit flows) + **Environmentally-Native** ($\mathcal{D}_{\text{pass}}^{\text{env}}$: real tool/test rollouts); applies **difficulty-aware filtering** (prunes unsolvable & trivial tasks) + strict hygiene caps (`≤80K` tok, `≤100` turns, drop malformed tool calls/timeouts/missing deliverables). | Bridges static pretraining and dynamic multi-turn SWE environments cleanly. |
| **`daVinci-Agency`** (*Unlocking Long-Horizon Agency Data-Efficiently*) | [`arXiv:2602.02619`](https://arxiv.org/abs/2602.02619) (`2026-02-02`) | [`GAIR-NLP/daVinci-Agency`](https://github.com/GAIR-NLP/daVinci-Agency) | **Multi-Stage PR Chain Stitching** (up to `5` consecutive real PRs): recursively propagates prior patch onto next commit $S_{\mathrm{init}}^{(t)} = B_t \oplus \Delta\tau_{t-1}$ to build `~85K`-token / `~116`-tool-call trajectories. **Strict Semantic Rejection Sampling**: `GLM-4.6` evaluator scores agent patch vs. gold patch functional alignment, retaining **ONLY trajectories with $s \ge 0.8$**! | Unfiltered raw trajectories **collapse avg score to `~0.205`**; **`239` filtered rows** lift `GLM-4.6` **`+47%` relative on Toolathlon**! |
| **`daVinci-Env` / `OpenSWE`** (*Open SWE Environment Synthesis at Scale*) | [`arXiv:2603.13023`](https://arxiv.org/abs/2603.13023) (`2026-03-13`) | [`GAIR-NLP/OpenSWE`](https://github.com/GAIR-NLP/OpenSWE) | **4-Stage PR Filter**: (1) repo `≥5` GitHub stars; (2) primary language Python; (3) linked valid non-empty issue; (4) non-empty patch modifying **non-test** source code (excludes `*tests*/*spec*/*e2e*`-only PRs). Followed by **PR-Issue Misalignment** check (patch actually resolves issue) & **Triviality / Solution-Leak** check (drops issues leaking fix code) + difficulty curation (`572K` PRs → `45,320` Docker envs → `~9,000` quality-guaranteed envs → **`~13,000` curated trajectories**). | Enables `OpenSWE-32B 62.4%` / `OpenSWE-72B 66.0%` SWE-bench Verified and notable out-of-domain MATH-500 / science boosts. |

**Direct 3D Engineering Takeaways from `daVinci-*`**:
1. **Semantic Rejection Threshold (`s ≥ 0.8`) Is Non-Negotiable**: Just as unfiltered `daVinci-Agency` trajectories collapsed average scores to `~0.205`, mixing unverified/mediocre 3D renders (`aesthetic_lighting 4–5`) into SFT actively poisons the policy.
2. **State-Propagated Multi-Stage 3D Stitching ($S_{\mathrm{init}}^{(t)} = B_t \oplus \Delta\tau_{t-1}$)**: Instead of training on broken `99.6%` orphan compaction tails, synthesize clean 3-stage iterative 3D trajectories by chaining `(Stage 1: Lean Geometry Skeleton → Stage 2: PBR Materials & Lighting Pass → Stage 3: Camera Framing & Defect Surgical Repair)` where each stage genuinely inherits the rendered output & scene file of the previous stage!
3. **3D Equivalent of "Non-Test Substantive Patch" & "Solution-Leak" Filtering**: Reject synthetic 3D repair traces whose `CodeDiff` merely tweaks comments/camera-zoom-out/canvas-hiding without modifying geometry/material/lighting nodes, and reject prompts that leak raw hardcoded Blender/Three.js code in the prompt text.

### 4.2 `MED`: Vision Tool-Use RL Diagnosis (`arXiv:2602.01334`, ICML 2026, [`GAIR-NLP/Med`](https://github.com/GAIR-NLP/Med))

*What Does Vision Tool-Use Reinforcement Learning Really Learn? Disentangling Tool-Induced and Intrinsic Effects for Crop-and-Zoom* (Yan Ma, Weiyu Zhang, Tianle Li, Linge Du, Xuyang Shen, Pengfei Liu — v1 `2026-02-01` / v2 `2026-05-21`, ICML 2026) delivers the exact mathematical microscope we need to audit our multimodal 3D `read_image` trajectories!

**Exact Four-Term Decomposition Identity (Eq. 7)**:
Define net tool-induced gain $G(t) \triangleq \mathrm{Acc}_{\mathrm{w}}(t) - \mathrm{Acc}_{\mathrm{wo}}(t)$ (tool-available vs. tool-free accuracy), partitioning tasks into intrinsic failures $\mathcal{D}_{\text{fail}}(t)$ and intrinsic successes $\mathcal{D}_{\text{succ}}(t)$:

$$
\begin{aligned}
G(t) =
&\underbrace{P(\mathcal{D}_{\text{fail}}) P(c \mid \mathcal{D}_{\text{fail}}) P(\checkmark \mid c, \mathcal{D}_{\text{fail}})}_{\textbf{Term 1: Call Gain (genuine visual error recovery)}}
+ \underbrace{P(\mathcal{D}_{\text{fail}}) P(\neg c \mid \mathcal{D}_{\text{fail}}) P(\checkmark \mid \neg c, \mathcal{D}_{\text{fail}})}_{\textbf{Term 2: Schema Gain}} \\
- &\underbrace{P(\mathcal{D}_{\text{succ}}) P(c \mid \mathcal{D}_{\text{succ}}) P(\times \mid c, \mathcal{D}_{\text{succ}})}_{\textbf{Term 3: Call Harm (tool breaks working draft)}}
- \underbrace{P(\mathcal{D}_{\text{succ}}) P(\neg c \mid \mathcal{D}_{\text{succ}}) P(\times \mid \neg c, \mathcal{D}_{\text{succ}})}_{\textbf{Term 4: Schema Harm (tool prompt interference)}}
\end{aligned}
$$

- **Shocking Empirical Finding**: Standard vision tool-use RL barely increases **Term 1 (Call Gain)** — models mostly learn to *"safely coexist with tools"* by reducing **Terms 3 & 4 (Call Harm & Schema Harm)** while relying on intrinsic reasoning gains!
- **Direct Application to Our 3D Data Cleaning Agent (`read_image` Audit)**:
  - **Supervise Term 1 (`Call Gain`) Trajectories**: Prioritize multi-turn 3D trajectories where the **Turn-1 draft fails** (`hard_defect=True` or `aesthetic_lighting < 6.0` → $\mathcal{D}_{\text{fail}}$), the model calls `read_image` ($c$), explicitly diagnoses the visible defect in the PNG, and its subsequent `Edit` turns the scene into a **verified pass** ($\checkmark$).
  - **Mask or Drop Term 3 (`Call Harm`) & Zero-Gain Filler**: Automatically detect and **mask (`loss=False`) or reject** any turn where a `read_image → Edit` cycle *degrades* scene telemetry/VLM score ($\mathcal{D}_{\text{succ}} \to \times$, i.e., `Call Harm`), OR where `read_image` is followed by blind boilerplate praise despite a measurable photometric/geometry defect (`0` Call Gain)!

---

## 5. Master GAIR-NLP Cloneability & 3D Porting Blueprint (Handoff to Tracks `04` & `05`)

| GAIR-NLP Repo / System | Primary Source & Date | What to Clone Directly (Architecture / Logic) | What Fails Naively on 3D SFT | Exact Port Into Our 3D Data Cleaning Agent |
|---|---|---|---|---|
| **[`GAIR-NLP/DataEvolve`](https://github.com/GAIR-NLP/DataEvolve)** *(⚠️ No `LICENSE` file — clean-room port only)* | [`arXiv:2603.14420`](https://arxiv.org/abs/2603.14420) (`2026-03-15`) | Top-level 4-agent loop (`observer / prompt_designer / executor / quality_judge`) + `experience_database.jsonl` & `prompt.jsonl` elitist best-parent update loop. | Built for text-only web pretraining; fixed 30-gen cap; no visual/execution telemetry; risks over-cleaning syntax; no `LICENSE` file. | **Clean-room port** into our codebase: upgrade `Executor` to run **3D-ProX Python operators + headless Blender/Three.js telemetry**; add **Gold-Set `FPR ≤ 2%` gate**, negative-memory (`801-30B`), and adaptive early stop. |
| **[`GAIR-NLP/ProX`](https://github.com/GAIR-NLP/ProX)** | [`arXiv:2409.17115`](https://arxiv.org/abs/2409.17115) (`2024-09-25`, ICML'25) | Sandboxed deterministic DSL (`drop_doc / keep_doc / remove_lines / normalize / keep_chunk`) replacing free-form LLM rewrites. | Line-level web DSL cannot operate on multi-turn `messages[]` tool schemas or turn-level loss masks. | Port to 6-op **3D Trajectory DSL** (`drop_episode`, `keep_episode`, `mask_turn_loss`, `trim_think_slack`, `strip_tool_noise`, `flag_for_l5_critique_repair`). |
| **[`GAIR-NLP/DataOrchestra`](https://github.com/GAIR-NLP/DataOrchestra)** | [`arXiv:2607.24717`](https://arxiv.org/abs/2607.24717) (`2026-07-27`) | Per-example **`Drop / Untouch / Clean`** triage + escalating `NP → SR → PA` cost funnel. | Text-only `NP-0.6B` / `Qwen3-4B` cannot judge 3D visual defects. | Triage 3D rows via `$0` AST + Blender/Three.js scene-graph/photometric funnel first: clean rows go straight to **`Untouch`**; defective turns get `NP` (`mask_turn_loss`) before bounded `L5` repair. |
| **[`GAIR-NLP/LIMI`](https://github.com/GAIR-NLP/LIMI)** + **[`LIMR`](https://github.com/GAIR-NLP/LIMR)** + **[`LIMO`](https://github.com/GAIR-NLP/LIMO)** | `2509.17567` (`2025-09`), `2502.11886` (`2025-02`), `2502.03387` (`2025-02`) | `LIMO` `1–3/32` difficulty bracket, `LIMI` zero-defect `(m, t, o)` curation, `LIMR` exact $s_i$ curve alignment formula. | `LIMI` relied on 4 PhD annotators for 78 text/CLI queries; 3D needs automated visual verification. | Replace manual check with `$0` L7 render telemetry + swapped Kimi `ProRubric` to distill 30K noisy rows into a **`200–800` Golden Seed** (`pass@8 ∈ [1/8, 4/8]` + `Δaesthetic ≥ +1.0`). |
| **[`GAIR-NLP/daVinci-Agency`](https://github.com/GAIR-NLP/daVinci-Agency)** + **[`OpenSWE`](https://github.com/GAIR-NLP/OpenSWE)** *(⚠️ AGPL-3.0; `/app` dual non-commercial — algorithm only, do NOT copy `/app`)* + **[`daVinci-Dev`](https://github.com/GAIR-NLP/daVinci-Dev)** | `2602.02619` (`2026-02`), `2603.13023` (`2026-03`), `2601.18418` (`2026-01`) | Semantic alignment rejection threshold (**`s ≥ 0.8`**), 4-stage source filter, PR-issue alignment & solution-leak pruning, state-propagated chain stitching $S_{\mathrm{init}}^{(t)} = B_t \oplus \Delta\tau_{t-1}$. | GitHub PR unit tests don't cover Cycles lighting/camera framing; `OpenSWE` AGPL-3.0 `/app` licensing constraint. | **Clean-room algorithm port**: enforce semantic visual-alignment threshold (`≥ 7.5/10` + `hard_defect=False`), ban comment-only/camera-cheat patches, and replace orphan compaction tails with clean 3-stage stitched 3D refinement chains. |
| **[`GAIR-NLP/Med`](https://github.com/GAIR-NLP/Med)** | [`arXiv:2602.01334`](https://arxiv.org/abs/2602.01334) (`2026-02-01`, ICML'26) | Exact 4-term `Call Gain / Schema Gain / Call Harm / Schema Harm` attribution decomposition (Eq. 7). | Original paper studied 2D crop-and-zoom QA. | Evaluate every `read_image → Edit` transition in 3D trajectories: **upweight `Call Gain` turns** (flawed render → grounded critique → verified fix) and **mask `Call Harm` turns** (`Δscore < 0`) with `loss=False`. |
| **`DatasetResearch` & `MegaScience`** | `2508.06960` (`2025-08`), `2507.16812` (`2025-07`) | Tri-dimensional proxy eval (metadata alignment + downstream SFT correlation + multi-regime generalization) & decontamination. | Text NLP metrics (BLEU/ROUGE) don't measure 3D render quality. | Gate every `DataEvolve` cleaned release with a **20–50 step LoRA Micro-SFT Canary** on `Qwen4-35B-A3B` / `Qwen3.8` confirming 3D gain + `<1 pp` general-agent drift before full training. |
