# 在一台八卡 H100 节点运行

以下命令从 `experiments/nsp-h100-day/` 执行。主实验与混合历史对照使用相同的 Qwen3-8B 底模，共 30 个 rank-16 LoRA。开发面板可用现成的主实验三组 × 三个种子，共九个 LoRA。开发面板、主实验和混合对照分别写入不同目录。[模型组、校验和、训练和导出](weights.md)

## 环境与数据

训练环境、vLLM 服务和官方评测器可使用不同的 Python。控制程序使用 Python 3.10+、NumPy，下载数据时另需 datasets 及 huggingface_hub。项目此前用 vLLM 0.19.1 服务同一 Qwen3-8B 与 LoRA；H100 主机须具备兼容的驱动、Docker、足够的 CPU 测试并发、镜像存储和临时盘。先在官方评测器的独立环境安装该版本仓库列出的依赖。官方 Python 脚本需从同一份 clean checkout 运行。[官方评测器](https://github.com/microsoft/SWE-bench-Live/blob/main/evaluation/README.md) · [官方数据集与可用划分](https://huggingface.co/datasets/SWE-bench-Live/SWE-bench-Live)

```bash
python -m pip install numpy datasets huggingface_hub
git clone --recursive https://github.com/microsoft/SWE-bench-Live.git "$HARNESS"
git -C "$HARNESS" rev-parse HEAD
python -c "from huggingface_hub import HfApi; print(HfApi().dataset_info('SWE-bench-Live/SWE-bench-Live').sha)"
```

变量 `HARNESS` 是准备好的官方 checkout 的绝对路径，`GRADER_PYTHON` 是其评测环境解释器的绝对路径，`H100_BUNDLE` 是权重包根目录，`WORK` 是 Git 仓库外的独立运行目录。将上一步的完整数据版本和官方 Python 数据划分分别记作 `HF_REV`、`HF_SPLIT`。四份冻结训练语料只在补训时需要。用官方底模和项目提供的 LoRA 可直接跑开发组。

```bash
mkdir -p "$WORK"
python panel.py fetch --revision "$HF_REV" --split "$HF_SPLIT" --out "$WORK/official.jsonl"
python panel.py review-sheet --dataset "$WORK/official.jsonl" --out "$WORK/review.csv"
```

在 CSV 的 `split` 栏将已检查的普通 Python 功能缺陷标为 `dev` 或 `test`，其余留空。审核者核对 fork 的上游 repo_family，排除安全漏洞任务，以及训练、历史评测、开发集间重复的仓库、题干和近似修复。脚本自动检查已整理的 122 个历史仓库族、开发/测试重叠、重复 ID、相同归一化题干与相同参考补丁。模型每次只收到问题文本和该实例容器的公开观察。完整官方 JSONL 保存在评分端。按审核表解析镜像摘要并提前缓存镜像：

```bash
python panel.py pin-images --sheet "$WORK/review.csv" --out "$WORK/pinned.csv"
python panel.py freeze --dev-only --dataset "$WORK/official.jsonl" --sheet "$WORK/pinned.csv" --out "$WORK/dev.json"
python campaign.py grid --manifest "$WORK/dev.json" --grid dev
python campaign_score.py preflight --panel dev --manifest "$WORK/dev.json" --dataset "$WORK/official.jsonl" --harness "$HARNESS" --python "$GRADER_PYTHON" --out "$WORK/preflight-dev"
```

预检对每题分别验证参考补丁通过、无行为改动的补丁失败。后者会实际触发官方测试。Docker 镜像无法启动、基准提交不一致或评分器出错，都会单独报错。请把筛选和排除原因保存在运行目录。

## 开发测速、训练与正式运行

在装有 vLLM 的独立环境启动服务，例如在兼容 CUDA 的干净服务环境运行 `python -m pip install 'vllm==0.19.1'`。控制台输出 READY 后，在 `$H100_BUNDLE/logs/serve/` 下找到这次启动生成的 `endpoints.json`，将其完整路径赋给 `ENDPOINTS`。服务默认只监听本机。可以用 `--dry-run` 查看具体命令。

```bash
python serve.py --bundle "$H100_BUNDLE" --grid dev --gpus 0,1,2,3,4,5,6,7 --port 8100
```

在另一终端运行并正式评分，用**包含评分时间**的开发集总卡时和完成局数计算可承担的题数：

```bash
python campaign.py run --grid dev --manifest "$WORK/dev.json" --bundle "$H100_BUNDLE" --endpoints-file "$ENDPOINTS" --out "$WORK/dev-run"
python campaign_score.py grade --manifest "$WORK/dev.json" --dataset "$WORK/official.jsonl" --harness "$HARNESS" --python "$GRADER_PYTHON" --out "$WORK/dev-run"
python campaign.py calibrate --completed "$PILOT_COMPLETED" --gpu-hours "$PILOT_GPU_HOURS"
```

开发服务退出后，在训练环境用相同输入补训 21 个缺失适配器。正式服务使用 `--grid all` 并重新记录其端点清单。将标定出的整组题数设为 `PRIMARY_COUNT`；`CONTROL_COUNT` 通常为 40，最多为当日主面板题数。主面板至少 20 个仓库族。若一天容量低于该门槛，开发测速作为先导结果保留。

```bash
python training/weights.py fit-missing --bundle "$H100_BUNDLE" --devices 0,1,2,3,4,5,6,7
python training/weights.py check --bundle "$H100_BUNDLE" --complete
python panel.py freeze --dataset "$WORK/official.jsonl" --sheet "$WORK/pinned.csv" --primary-count "$PRIMARY_COUNT" --control-count "$CONTROL_COUNT" --out "$WORK/test.json"
python campaign_score.py preflight --panel all --manifest "$WORK/test.json" --dataset "$WORK/official.jsonl" --harness "$HARNESS" --python "$GRADER_PYTHON" --out "$WORK/preflight-all"
python serve.py --bundle "$H100_BUNDLE" --grid all --gpus 0,1,2,3,4,5,6,7 --port 8100
```

另一个终端对两个实验组分别执行以下命令。满配的主实验有 5,760 局，混合历史对照有 960 局。每次运行最多八次工具调用、累计最多 8,192 个生成 token；工具返回、当前代码和余下预算会影响后续动作。PRES 保留自己上轮的思考，STRIP 只移除上轮思考。每局只提交一个最终补丁。

```bash
for GRID in primary mixed; do
  python campaign.py grid --manifest "$WORK/test.json" --grid "$GRID" || break
  python campaign.py run --grid "$GRID" --manifest "$WORK/test.json" --bundle "$H100_BUNDLE" --endpoints-file "$ENDPOINTS" --out "$WORK/$GRID-run" || break
  python campaign_score.py grade --manifest "$WORK/test.json" --dataset "$WORK/official.jsonl" --harness "$HARNESS" --python "$GRADER_PYTHON" --out "$WORK/$GRID-run" || break
done
```

每组 `run.json` 绑定清单、权重和推理代码哈希，单局输出包含工具轨迹、停止原因、token 开销、补丁及其摘要。重复同一命令会跳过已完成且校验通过的局，基础设施错误保留在 `*.error.json`。官方评分逐模型与历史写入可恢复的裁决；齐全后生成 `summary.json`。主终点是 STRIP 的仓库等权 resolved 比率及 NSP 的两个成对差值，报告包括 Holm 校正、逐种子方向和仓库 × 训练种子区间。

```bash
python campaign_score.py audit --manifest "$WORK/test.json" --out "$WORK/primary-run"
python -m unittest discover -p 'test_*.py'
```
