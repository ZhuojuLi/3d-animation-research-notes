# 八张 H100、48 小时的运行顺序

在仓库根目录执行 `cd nsp-exp/runner`，再运行下列命令。为此次实验设置新的绝对路径 `WORK`（数据、评分及输出）和 `H100_BUNDLE`（训练输入及适配器）。控制环境需要 Python 3.10+ 与 NumPy，拉取官方数据另需 datasets 和 huggingface_hub。训练、vLLM 和官方评分器可使用各自的解释器。先准备官方 Docker 镜像、临时磁盘和评分 CPU 资源，再分配 GPU。[训练输入与环境](../weights.md)

## 1. 固定开发题、候选池和官方评分器

设置 `HARNESS` 为官方源码的本地绝对路径，`GRADER_PYTHON` 为已安装评分依赖的解释器绝对路径。控制端保留官方测试和金标补丁。运行器只向任务容器提供题面、初始提交和公开工具。[官方评分依赖](https://github.com/microsoft/SWE-bench-Live/blob/9b4b11c5d77365107e91bc19d7a3aebbe8da76b7/evaluation/README.md)

```bash
set -e
mkdir -p "$WORK"
git clone --recursive https://github.com/microsoft/SWE-bench-Live.git "$HARNESS"
git -C "$HARNESS" checkout --detach 9b4b11c5d77365107e91bc19d7a3aebbe8da76b7
git -C "$HARNESS" submodule update --init --recursive
HF_REV=babb27e45e072219195db7a744bbf0d3c1a36e56
python panel.py fetch --revision "$HF_REV" --split test --out "$WORK/official.jsonl"
python panel.py review-sheet --dataset "$WORK/official.jsonl" --out "$WORK/review.csv"
```

在 `review.csv` 核对规范上游仓库族、题目范围和重复修复，只给日常 Python 功能缺陷标 `dev` 或 `test`。剔除漏洞类、环境维护类、训练及历次开发用题，记录原因。人工检查 fork、更名和近重复，脚本补查历史仓库、ID 和规范化文本。建议开发面板选取 8 题并覆盖不同仓库；正式候选至少覆盖 32 个与开发集不重叠的仓库族。在看开发结果前固定候选池和顺序。

```bash
python panel.py pin-images --sheet "$WORK/review.csv" --out "$WORK/pinned.csv"
python panel.py freeze --dev-only --dataset "$WORK/official.jsonl" --sheet "$WORK/pinned.csv" --out "$WORK/dev.json"
python campaign_score.py preflight --panel dev --manifest "$WORK/dev.json" --dataset "$WORK/official.jsonl" \
  --harness "$HARNESS" --python "$GRADER_PYTHON" --out "$WORK/preflight"
```

预检要求每道开发题的金标补丁通过、空操作对照失败。随后在目标 Docker 节点用首个开发题的真实镜像测试分叉。该用例创建一个首轮文件，在分支修改文件，检验两个容器看到同一路径、分支独立、原工作树补丁未变。命令应报告一项测试 `OK`，留存输出后再开训练。常规 CPU 单测可在准备镜像前运行。

```bash
python -m unittest discover -s tests -p 'test_*.py'
NSP_FORK_TEST_MANIFEST="$WORK/dev.json" python -m unittest discover -v -s tests -p 'test_live_backend.py' -k test_target_docker_fork
```

## 2. 从底模重训四臂并启动服务

在目标节点从 ModelScope 下载固定版本的 Qwen3-8B 底模。项目底模仓需要 ModelScope 读取权限，公开底模可用 `--source official` 获取。`--corpora` 直接读取随仓库发布的压缩包并校验三份训练 JSONL 和一份验证 JSONL。四臂均用 68 条训练轨迹，由同一底模按 42、123、777、2027、4099、8191 六个种子分别重训，共 24 个 LoRA。[语料压缩包](../h100-round3-corpora.tar.gz) · [固定提交及摘要](../github-corpora.json) · [自选路径与输入校验](../weights.md)

| 训练臂 | 语料 | 每个种子的训练 |
|---|---|---|
| `v2_projection` | v2 改写 | 三轮、51 步，对齐混合历史 |
| `raw_teacher` | 教师原文 | 与 v2 等配方 |
| `redist_projection` | ReDiST 改写 | 与 v2 等配方 |
| `legacy_raw` | 同一份教师原文 | 复现强 Raw 的两轮、34 步整轨迹训练，保留原历史，工具与结束 token 权重均为 1 |

```bash
set -e
ms-hub login
python modelscope_weights.py --bundle "$H100_BUNDLE"
python modelscope_weights.py --bundle "$H100_BUNDLE" --corpora
python training/weights.py check --bundle "$H100_BUNDLE"
python training/weights.py fit-missing --bundle "$H100_BUNDLE" --devices 0,1,2,3,4,5,6,7
python training/weights.py check --bundle "$H100_BUNDLE" --complete
```

在单独的推理终端启动服务。下列命令让各端口加载全套别名，供开发、正式、复测三次运行复用。服务显示 `READY` 时，将这次日志目录中的 `endpoints.json` 绝对路径赋给控制终端的 `ENDPOINTS`。

```bash
python serve.py --bundle "$H100_BUNDLE" --grid primary --gpus 0,1,2,3,4,5,6,7 --port 8100
```

## 3. 开发运行、接口诊断与容量测算

同题、同臂、同种子的 PRESERVE 和 STRIP 共享一次首轮生成及工具执行；需要继续时从同一个首轮后工作树分叉，保留相同的容器内仓库路径。运行器交错四臂、平衡两种历史的续跑次序。每分支最多 8 次工具调用、累计生成 8,192 token，计费统计按每分支各记一次共享首轮开销。8 道开发题 × 4 臂 × 2 种子产生 64 个共享开始、128 个待评分分支。

```bash
set -e
python campaign.py run --grid dev --manifest "$WORK/dev.json" --bundle "$H100_BUNDLE" \
  --endpoints-file "$ENDPOINTS" --preflight "$WORK/preflight/preflight-dev/verified.json" --out "$WORK/dev-run"
python campaign_score.py grade --manifest "$WORK/dev.json" --dataset "$WORK/official.jsonl" \
  --harness "$HARNESS" --python "$GRADER_PYTHON" --out "$WORK/dev-run"
python campaign_score.py audit --manifest "$WORK/dev.json" --out "$WORK/dev-run"
```

第 3 轮归档有 576 个共享首轮，其中 527 次调用 bash。当前解析器离线接受 524 次（523 次列文件、1 次 git status），包括 6 次以当前目录为参数的 `ls -R`。另有 3 次使用了工具不支持的命令形式。该计数只检验历史命令语法；新面板上的路径是否存在、工具实际是否成功，应从开发运行的回执读取。

在冻结正式面板前逐臂查看开发报告中的下列数据。

| 分母 | `dev-run/summary.json` 字段 | 检查内容 |
|---|---|---|
| 每臂去重的共享首轮 | `development_interface[arm]` 的 `shared_starts`、`first_tool_status`、`rejected_first_tool_calls`、`valid_first_views` | 首轮被拒、成功查看、未产生调用的次数，另有以全部共享开始为分母的百分比 |
| 每臂每历史的完整分支 | `by_history[history].arms[arm]` 的 `episodes_with_valid_view`、`episodes_with_changed_edit`、`stops`、`solved_without_submit_stops` | 实际完成查看、编辑并改变补丁的局数，以及停止原因和修对却未提交的原因 |

出现成批拒绝或某一臂无法查看、编辑时，用归档的工具参数和回复检查原因。若修改接口或提示词，保留该轮开发结果，在新输出目录重新固定协议、跑开发与评分，再用新吞吐量测算容量。记录自开发 rollout 开始至官方评分完成的整节点卡时 `PILOT_GPU_HOURS`（独占八卡时为 8 × 实际墙钟小时），包括容器操作和等待评分。

```bash
python campaign.py calibrate --dev-manifest "$WORK/dev.json" --dev-summary "$WORK/dev-run/summary.json" \
  --gpu-hours "$PILOT_GPU_HOURS" > "$WORK/capacity.json"
```

## 4. 冻结正式面板、运行与同权复测

按校准给出的规模固定正式面板，目标 192 题、9,216 局。正式确认至少需要 96 题且覆盖 32 个独立仓库族。低于门槛时，冻结程序会停止，可将已有开发数据以探索性结果另行报告。复测使用固定的 32 题、四臂、种子 42 与 2027，共 512 局；每组从干净容器开始并重新生成共享首轮。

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

两分支作为一对原子落盘。基础设施错误保存在 `*.error.json`，在同代码、同服务、同权重和同清单下重跑原命令可补齐。保留冻结清单、训练凭据、开发诊断、每轮生成和工具回执、首轮与最终补丁哈希、最终补丁及官方测试裁决。[运行器](campaign.py)

## 5. 读取主结果

`primary-run/summary.json` 的 `confirmatory_tests` 有两项预注册 PRESERVE 检验。第一项比较 v2 与强 Raw 的成功提交率，要求终局补丁通过官方判题且显式提交，读取 `diff_pp`。第二项比较 v2 与 ReDiST 的每局平均生成 token，含所有已完成局及失败局，读取 `diff_tokens` 和 `token_ratio`。分别查看 `p_holm_two`、`supports_direction`、逐种子差和仓库族 × 种子的交叉区间。一项达到预设方向与阈值时，该项可单独报告。[统计实现](statistics_paired.py)

两种历史下的工作树通过率、提交率、成本及其他对照在 `by_history`，历史交互在 `secondary_preserve_minus_strip_interactions`。同权重复测结果在 `repeat-run/rerun_stability.json` 的 `cells`，按臂、种子和历史分别读取工作树及成功提交翻转、平均与平均绝对 token 变化。[完整实验设计](../rounds/01-h100-confirmation/PLAN.md)
