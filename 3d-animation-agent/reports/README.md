# 实验报告与失败复盘

精选本地实验报告。技术通过率、视觉盲评、NLL 与最终训练收益使用不同口径；原始轨迹、权重和运行附件未随笔记发布。

| 文档 | 内容 |
| --- | --- |
| [**3D Agent 三大核心决策 24 小时验证报告（256K+HCPF-Lite 全参 vs 384K LoRA、10% 通用防遗忘、Frontier v3.0 与 `core20` 超时根因，2026-11-29）**](exp-24h-20261129/REPORT.md) | `3d-animation-agent/reports/exp-24h-20261129/REPORT.md` · [result.json](exp-24h-20261129/result.json) |
| [9B 有界样本 Loss 加权 Mini-A/B：Raw-U 对照未显示收益（2026-11-29）](exp-9b-loss-weight-gpu38-20261129/REPORT.md) | `3d-animation-agent/reports/exp-9b-loss-weight-gpu38-20261129/REPORT.md` · [result.json](exp-9b-loss-weight-gpu38-20261129/result.json) |
| [**3D 项目阶段实验与策略整合总报告（2026-11-23 ～ 2026-11-27）**](CONSOLIDATED-REPORT-20261127.md) | `3d-animation-agent/reports/CONSOLIDATED-REPORT-20261127.md` |
| [XHS Three.js 沙盒长程评测报告（`xhs-threejs-val-v1 / core20`）](xhs-threejs-eval-core20-20261126/REPORT.md) | `3d-animation-agent/reports/xhs-threejs-eval-core20-20261126/REPORT.md` |
| [checkpoint-10946 单轮补测（`oneshot30-20261124-001`）](oneshot30-checkpoint10946-20261124-001/REPORT.md) | `3d-animation-agent/reports/oneshot30-checkpoint10946-20261124-001/REPORT.md` |
| [小红书 `3DCodeFactory` 训练策略拆解与单轮 vs 长程多轮对照报告](oneshot-vs-longhorizon-3dcodefactory-20261126/REPORT.md) | `3d-animation-agent/reports/oneshot-vs-longhorizon-3dcodefactory-20261126/REPORT.md` |
| [小红书 `3DCodeFactory` 分片分段与视觉 Token 分布审计报告](xhs-threejs-segment-audit-20261126/REPORT.md) | `3d-animation-agent/reports/xhs-threejs-segment-audit-20261126/REPORT.md` |
| [XHS Three.js 留出集 `core20` 沙盒评测报告（3600s 原生基准）](xhs-threejs-eval-core20-20261126-3600s-noprefix/REPORT.md) | `3d-animation-agent/reports/xhs-threejs-eval-core20-20261126-3600s-noprefix/REPORT.md` |
| [Round 2 `v3` 全参评测报告](round2-v3-full-eval-20261126/REPORT.md) | `3d-animation-agent/reports/round2-v3-full-eval-20261126/REPORT.md` |
| [Round 2 `v3` 放宽窗口对照评测报告](round2-v3-relaxed-eval-20261126/REPORT.md) | `3d-animation-agent/reports/round2-v3-relaxed-eval-20261126/REPORT.md` |
| [Aodi 万级 one-shot 27B SFT 效果复核](aodi-one-shot-sft-review-20261121.md) | `3d-animation-agent/reports/aodi-one-shot-sft-review-20261121.md` |
| [Aodi one-shot 与 Kimi ReAct 对照报告](aodi-one-shot-vs-react-final-20261122.md) | `3d-animation-agent/reports/aodi-one-shot-vs-react-final-20261122.md` |
| [3D Agent 夜间采集与初审最终报告](overnight-collection-report-20261122.md) | `3d-animation-agent/reports/overnight-collection-report-20261122.md` |
| [3D Agent 首轮双模型种子采集最终报告](seed-collection-final-report.md) | `3d-animation-agent/reports/seed-collection-final-report.md` |
| [CadQuery 参数化 / 3D 打印建模轨 Phase 0 摸底报告（`evals/print-seed-v1`）](cad-print-seed-baseline-20261125-001/REPORT.md) | `3d-animation-agent/reports/cad-print-seed-baseline-20261125-001/REPORT.md` |
| [DeepSeek 接入沙盒 Claude Code 教师链路实测报告](deepseek-teacher-canary-20261124-001/REPORT.md) | `3d-animation-agent/reports/deepseek-teacher-canary-20261124-001/REPORT.md` |
| [3D 动画评测体系升级（Eval v3）与历史基线全量重评报告](eval-v3-devtest-v2-20261125-001/REPORT.md) | `3d-animation-agent/reports/eval-v3-devtest-v2-20261125-001/REPORT.md` |
| [首版 SFT 运行问题记录](first-sft-20261123-001/ISSUES.md) | `3d-animation-agent/reports/first-sft-20261123-001/ISSUES.md` |
| [3D Agent 首版混合 SFT](first-sft-20261123-001/REPORT.md) | `3d-animation-agent/reports/first-sft-20261123-001/REPORT.md` |
| [首版训后测评运行记录](first-sft-eval-20261123-001/ISSUES.md) | `3d-animation-agent/reports/first-sft-eval-20261123-001/ISSUES.md` |
| [首版 3D Agent 训后配对评测](first-sft-eval-20261123-001/REPORT.md) | `3d-animation-agent/reports/first-sft-eval-20261123-001/REPORT.md` |
| [首版 3D Agent 配对评测](first-sft-eval-20261123-001/protocol.md) | `3d-animation-agent/reports/first-sft-eval-20261123-001/protocol.md` |
| [React 采集数据溯源排查：是否存在"缺信息的本地历史"问题](harness-data-provenance-20261124-001/REPORT.md) | `3d-animation-agent/reports/harness-data-provenance-20261124-001/REPORT.md` |
| [checkpoint-10946 的 30 题 xhigh 单轮补测](oneshot30-checkpoint10946-20261124-002-xhigh/REPORT.md) | `3d-animation-agent/reports/oneshot30-checkpoint10946-20261124-002-xhigh/REPORT.md` |
| [Round 2 阶段 1 线 B 交付与 10 题 DeepSeek `high` 全链路 Canary 实测报告](round2-canary-20261124-001/REPORT.md) | `3d-animation-agent/reports/round2-canary-20261124-001/REPORT.md` |
| [Round 2 阶段 1 · 线 A：评测基线与根因诊断总报告](round2-line-a-eval-20261124-001/REPORT.md) | `3d-animation-agent/reports/round2-line-a-eval-20261124-001/REPORT.md` |
| [旧 Dev“空答缺 HTML”与“broken_delivery”根因精准诊断](round2-line-a-eval-20261124-001/old-dev-failure-diagnosis.md) | `3d-animation-agent/reports/round2-line-a-eval-20261124-001/old-dev-failure-diagnosis.md` |
| [Round 2 阶段 1 · 线 C（2D 动画与 3D 打印冻结种子评测集建设）验收报告](round2-line-c-seeds-20261124-001/REPORT.md) | `3d-animation-agent/reports/round2-line-c-seeds-20261124-001/REPORT.md` |
| [Round 2 27B SFT Frozen Dataset (`round2-sft-27b-v3`)](round2-phase2-curation-20261125/FREEZE-REPORT.md) | `3d-animation-agent/reports/round2-phase2-curation-20261125/FREEZE-REPORT.md` |
| [Round 2 阶段 2 前置封口任务 2 交付报告](round2-prep-20261125/REPORT.md) | `3d-animation-agent/reports/round2-prep-20261125/REPORT.md` |
| [Kimi ReAct 首版 SFT 转换报告](sft-conversion-20261123-001/REPORT.md) | `3d-animation-agent/reports/sft-conversion-20261123-001/REPORT.md` |
| [问题记录：Round 2 DeepSeek CoT 二次压缩引入 `<think>` 槽位文风错位与 off-policy 分布偏移](student-cot-projection-exp-20261125-001/COT-PRUNE-OFFPOLICY-ISSUE.md) | `3d-animation-agent/reports/student-cot-projection-exp-20261125-001/COT-PRUNE-OFFPOLICY-ISSUE.md` |
| [27B 基座 NLL 分布体检与学生原生 CoT 投影实验报告（arXiv:2610.02140 轻量化落地）](student-cot-projection-exp-20261125-001/REPORT.md) | `3d-animation-agent/reports/student-cot-projection-exp-20261125-001/REPORT.md` |
| [Claude Code 轨迹到 Swift 的双样本烟测](training-pipeline-smoke-20261121/REPORT.md) | `3d-animation-agent/reports/training-pipeline-smoke-20261121/REPORT.md` |
