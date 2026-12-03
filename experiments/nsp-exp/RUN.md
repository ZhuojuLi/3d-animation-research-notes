# 八张 H100、48 小时的运行顺序

从本目录执行。为这次确认实验新建 `WORK` 和 `H100_BUNDLE`（绝对路径）。控制程序用 Python 3.10+ 与 NumPy，拉取原始数据另需 datasets、huggingface_hub。训练环境见权重手册，vLLM 和官方评测器可在各自的环境中运行。Docker 镜像、CPU 评分并发和临时磁盘应在分配 GPU 前准备好。[输入权重和训练](weights.md)

## 1. 固定官方版本并划分新问题

`HARNESS` 是官方源码的本地绝对路径，`GRADER_PYTHON` 是已安装其依赖的解释器绝对路径。使用下列完整评分代码版本。下列数据版本已按官方提交记录核实。脚本核对完整 SHA、划分和内容，并保存下载收据。官方测试与金标补丁保存在评分端。[官方评分依赖](https://github.com/microsoft/SWE-bench-Live/blob/9b4b11c5d77365107e91bc19d7a3aebbe8da76b7/evaluation/README.md)

```bash
mkdir -p "$WORK"
git clone --recursive https://github.com/microsoft/SWE-bench-Live.git "$HARNESS"
git -C "$HARNESS" checkout --detach 9b4b11c5d77365107e91bc19d7a3aebbe8da76b7
git -C "$HARNESS" submodule update --init --recursive
HF_REV=babb27e45e072219195db7a744bbf0d3c1a36e56
python panel.py fetch --revision "$HF_REV" --split test --out "$WORK/official.jsonl"
python panel.py review-sheet --dataset "$WORK/official.jsonl" --out "$WORK/review.csv"
```

在 review.csv 先核对规范上游仓库族、题目范围及重复修复，只给日常 Python 功能缺陷标 `dev` 或 `test`。剔除漏洞类、环境维护类、训练及历次开发用题，记录剔除原因。人工检查 fork、更名和近重复，脚本补查已知仓库、ID 与规范化文本。开发建议 8 题覆盖不同仓库；正式候选至少 32 个完全不同的仓库族。先固定整个候选池及次序，再看开发吞吐量。开发结果只用于检验环境和测算规模。

```bash
python panel.py pin-images --sheet "$WORK/review.csv" --out "$WORK/pinned.csv"
python panel.py freeze --dev-only --dataset "$WORK/official.jsonl" --sheet "$WORK/pinned.csv" --out "$WORK/dev.json"
python campaign_score.py preflight --panel dev --manifest "$WORK/dev.json" --dataset "$WORK/official.jsonl" \
  --harness "$HARNESS" --python "$GRADER_PYTHON" --out "$WORK/preflight"
```

## 2. 从底模重训并测每卡时的实际吞吐

在新 bundle 放入五个私有语料和固定底模，然后训练 24 个 LoRA。以下使用同一 shell 的 `set -e`；中断后继续使用相同输出路径，已完成的单元会按凭据验证。先在训练环境运行。

```bash
set -e
python training/weights.py check --bundle "$H100_BUNDLE"
python training/weights.py fit-missing --bundle "$H100_BUNDLE" --devices 0,1,2,3,4,5,6,7
python training/weights.py check --bundle "$H100_BUNDLE" --complete
```

在推理环境的单独终端启动服务并保持运行，开发与正式运行都使用这批相同的服务。READY 时，将本次 `endpoints.json` 的绝对路径赋给 `ENDPOINTS`。命令加 `--dry-run` 可以先检查每张卡的服务参数。

```bash
python serve.py --bundle "$H100_BUNDLE" --grid primary --gpus 0,1,2,3,4,5,6,7 --port 8100
```

在控制终端计时。开发的 4 组 × 2 种子 × 2 历史全部要有官方裁决。记录从开发 rollout 开始到评分完成所占的总卡时 `PILOT_GPU_HOURS`（独占整节点时为 8 × 经过的墙钟小时，含 Docker 启停、等待和 CPU 测试）。控制程序从已评分的 summary 读取分子。

```bash
python campaign.py run --grid dev --manifest "$WORK/dev.json" --bundle "$H100_BUNDLE" \
  --endpoints-file "$ENDPOINTS" --preflight "$WORK/preflight/preflight-dev/verified.json" --out "$WORK/dev-run"
python campaign_score.py grade --manifest "$WORK/dev.json" --dataset "$WORK/official.jsonl" \
  --harness "$HARNESS" --python "$GRADER_PYTHON" --out "$WORK/dev-run"
python campaign.py calibrate --dev-manifest "$WORK/dev.json" --dev-summary "$WORK/dev-run/summary.json" --gpu-hours "$PILOT_GPU_HOURS" > "$WORK/capacity.json"
```

## 3. 冻结正式面板、运行、独立复测

```bash
set -e
python panel.py freeze --dataset "$WORK/official.jsonl" --sheet "$WORK/pinned.csv" \
  --capacity "$WORK/capacity.json" --dev-manifest "$WORK/dev.json" --out "$WORK/test.json"
python campaign_score.py preflight --panel all --manifest "$WORK/test.json" --dataset "$WORK/official.jsonl" \
  --harness "$HARNESS" --python "$GRADER_PYTHON" --out "$WORK/preflight"
for GRID in primary repeat; do
  python campaign.py grid --grid "$GRID" --manifest "$WORK/test.json"
  python campaign.py run --grid "$GRID" --manifest "$WORK/test.json" --bundle "$H100_BUNDLE" \
    --endpoints-file "$ENDPOINTS" --preflight "$WORK/preflight/preflight-all/verified.json" --out "$WORK/$GRID-run"
  python campaign_score.py grade --manifest "$WORK/test.json" --dataset "$WORK/official.jsonl" \
    --harness "$HARNESS" --python "$GRADER_PYTHON" --out "$WORK/$GRID-run"
  python campaign_score.py audit --manifest "$WORK/test.json" --out "$WORK/$GRID-run"
done
python campaign_score.py compare-repeat --manifest "$WORK/test.json" --primary "$WORK/primary-run" --repeat "$WORK/repeat-run"
```

预检失败时核查镜像和官方评分环境。运行异常的单元另存 `*.error.json`，同一配置下补齐。归档清单、每格权重哈希、服务版本、训练日志、每局补丁和测试裁决。主报告在 `primary-run/summary.json`，按两个历史读取 `p_holm_four`、`superiority_by_history` 与逐种子差；同权翻转计数在 `repeat-run/rerun_stability.json`。八卡时限和解释规则见实验首页。[实验设计](README.md)

仓库内的快速 CPU 验收可用 `python -m unittest discover -p 'test_*.py'`。正式吞吐和官方 Docker 端到端验证由目标节点记录。
