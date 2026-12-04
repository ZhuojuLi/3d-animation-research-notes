"""Adaptive Native-Slot Projection (NSP) Pre-Training Regime Policy.

Resolves the complete Stage-1 projection and Stage-2 SFT configuration for our single
unified method `NSP` using ONLY pre-training diagnostics (student chat-template
properties, Stage-1 training-corpus probes, and training step count) plus one explicit
compute-budget routing parameter `routing_budget` B in (0, 1].

Zero test-set or evaluation-benchmark contact occurs at any point.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Union


VALID_TEMPLATE_FAMILIES = ("qwen38", "phi4", "deepseek_llama")
VALID_EFFORT_MODES = ("low", "medium", "xhigh")


@dataclass(frozen=True)
class NSPRegimeConfig:
    """Resolved projection + SFT configuration for unified Adaptive `NSP`."""

    template_family: str
    routing_budget: float
    # Switch 1: Control-token effort alignment
    effort_mode: str
    # Switch 2: Multi-turn verbosity-drift concise cap
    concise_guidance: bool
    max_gen_tokens: int
    max_action_nll_delta: Optional[float]
    # Switch 3: Step/turn-regime calibrated SFT (always Proper-MLE + residual l_t>5 clip)
    loss_mode: str
    residual_mask_threshold: float
    think_weight: float
    content_weight: float
    tool_weight: float
    # Audit log of pre-training diagnostic triggers (for full reproducibility)
    triggered_switches: Dict[str, Any] = field(default_factory=dict)
    # Upgraded Stage-1 length-bounded & Stage-2 dual-history/boundary-calibrated fields
    turn0_think_cap: Optional[int] = None
    turn_think_cap: Optional[int] = None
    length_penalty_weight: float = 0.0
    loss_norm: str = "token"
    history_aug_mode: str = "strip"
    history_strip_prob: float = 0.0
    end_token_weight: float = 1.0

    def to_dict(self) -> Dict[str, Any]:
        """Serialize full resolved regime to a JSON-safe dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "NSPRegimeConfig":
        """Reconstruct `NSPRegimeConfig` from a serialized dictionary."""
        return cls(
            template_family=str(data["template_family"]),
            routing_budget=float(data["routing_budget"]),
            effort_mode=str(data["effort_mode"]),
            concise_guidance=bool(data["concise_guidance"]),
            max_gen_tokens=int(data["max_gen_tokens"]),
            max_action_nll_delta=(
                None if data.get("max_action_nll_delta") is None else float(data["max_action_nll_delta"])
            ),
            loss_mode=str(data["loss_mode"]),
            residual_mask_threshold=float(data["residual_mask_threshold"]),
            think_weight=float(data["think_weight"]),
            content_weight=float(data["content_weight"]),
            tool_weight=float(data["tool_weight"]),
            triggered_switches=dict(data.get("triggered_switches") or {}),
            turn0_think_cap=(
                None if data.get("turn0_think_cap") is None else int(data["turn0_think_cap"])
            ),
            turn_think_cap=(
                None if data.get("turn_think_cap") is None else int(data["turn_think_cap"])
            ),
            length_penalty_weight=float(data.get("length_penalty_weight", 0.0)),
            loss_norm=str(data.get("loss_norm", "token")),
            history_aug_mode=str(data.get("history_aug_mode", "strip")),
            history_strip_prob=float(data.get("history_strip_prob", 0.0)),
            end_token_weight=float(data.get("end_token_weight", 1.0)),
        )

    def to_projection_cli_flags(self) -> List[str]:
        """Serialize Stage-1 projection flags compatible with projection scripts."""
        flags: List[str] = [
            "--proposal-slot",
            "native_think",
            "--max-gen-tokens",
            str(self.max_gen_tokens),
        ]
        if self.concise_guidance:
            flags.append("--concise-guidance")
        if self.turn0_think_cap is not None:
            flags.extend(["--turn0-think-cap", str(self.turn0_think_cap)])
        if self.turn_think_cap is not None:
            flags.extend(["--turn-think-cap", str(self.turn_think_cap)])
        if self.length_penalty_weight > 0.0:
            flags.extend(["--length-penalty-weight", f"{self.length_penalty_weight:.3f}"])
        if self.max_action_nll_delta is not None:
            flags.extend(["--max-action-nll-delta", f"{self.max_action_nll_delta:.2f}"])
        if self.template_family == "qwen38":
            flags.extend(["--reasoning-effort", self.effort_mode])
        if self.routing_budget < 1.0:
            flags.extend(["--budget-fraction", f"{self.routing_budget:.2f}"])
        return flags

    def to_sft_cli_flags(self, ref_train_jsonl: Optional[str] = None) -> List[str]:
        """Serialize Stage-2 LoRA SFT flags compatible with `scripts/core/train_lora_sft.py`."""
        flags = [
            "--template-family",
            self.template_family,
            "--reasoning-effort",
            self.effort_mode,
            "--loss-mode",
            self.loss_mode,
            "--loss-norm",
            self.loss_norm,
            "--mask-threshold",
            f"{self.residual_mask_threshold:.1f}",
            "--think-weight",
            f"{self.think_weight:.2f}",
            "--content-weight",
            f"{self.content_weight:.2f}",
            "--tool-weight",
            f"{self.tool_weight:.2f}",
            "--end-token-weight",
            f"{self.end_token_weight:.2f}",
        ]
        if self.history_strip_prob > 0.0:
            flags.extend(
                [
                    "--history-strip-prob",
                    f"{self.history_strip_prob:.2f}",
                    "--history-aug-mode",
                    self.history_aug_mode,
                ]
            )
        if ref_train_jsonl:
            flags.extend(["--ref-train-jsonl", str(ref_train_jsonl)])
        return flags


def resolve_nsp_regime(
    *,
    template_family: str,
    max_turns: int,
    num_opt_steps: int,
    supports_reasoning_effort: bool = False,
    eval_effort: Optional[str] = None,
    raw_think_tokens: Optional[float] = None,
    probe_proj_think_tokens: Optional[float] = None,
    raw_action_nll: Optional[float] = None,
    probe_proj_action_nll: Optional[float] = None,
    routing_budget: float = 1.0,
    concise_ratio_moderate: float = 3.0,
    concise_ratio_extreme: float = 9.0,
    long_horizon_steps: int = 60,
    residual_mask_threshold: float = 5.0,
    require_action_drift: bool = False,
    moderate_length_penalty: float = 0.15,
    extreme_length_penalty: float = 0.25,
    multiturn_history_strip_prob: float = 0.5,
    boundary_end_token_weight: float = 1.5,
) -> NSPRegimeConfig:
    """Resolve the unified Adaptive `NSP` configuration strictly from pre-training diagnostics.

    Three zero-test-leakage diagnostic switches:
      S1 (auto_effort): If `supports_reasoning_effort` is True and `eval_effort` is given,
          align projection and training effort (`e_proj = e_eval`) so `</think>` stopping
          priors match deployment latency.
      S2 (auto_concise): On multi-turn corpora (`max_turns > 1`), inspect the Stage-1
          training-probe expansion ratio `rho_len = probe_proj_think_tokens / raw_think_tokens`
          and action-anchor drift `delta_act = probe_proj_action_nll - raw_action_nll`.
          By default (`require_action_drift=False`), concise capping and mixed-history
          boundary-calibrated SFT trigger whenever `rho_len > concise_ratio_moderate`
          (even if corpus-mean `delta_act <= 0`):
          - If `rho_len > concise_ratio_extreme` (default 9.0): tight concise action-anchored
            cap (`turn0_think_cap=160`, `turn_think_cap=160`, `max_gen_tokens=160`,
            `length_penalty_weight=0.25`, `max_action_nll_delta=0.02`).
          - Else if `rho_len > concise_ratio_moderate` (default 3.0): moderate concise
            action-anchored cap (`turn0_think_cap=192`, `turn_think_cap=512`,
            `max_gen_tokens=512`, `length_penalty_weight=0.15`, `max_action_nll_delta=0.05`).
          - Otherwise keep unconstrained native thinking (`max_gen_tokens=1536`, `delta=None`).
          When S2 concise capping triggers (`s2_mode != "unconstrained"`), Stage-2 uses
          locked unified multi-turn defaults: `loss_mode="standard"`, `loss_norm="slot_matched"`,
          `tool_weight=1.5`, `end_token_weight=1.5`, `history_aug_mode="mixed"`,
          `history_strip_prob=0.5`.
      S3 (auto_weight): On unconstrained / single-turn regimes (`s2_mode == "unconstrained"`),
          enable calibrated Proper-MLE (`gamma=0`) plus residual `l_t > 5.0` thought-spike
          clipping (`loss_mode="surprisal_masked"`). Set `think_weight = 0.5` when
          multi-turn (`max_turns > 1`) or long-horizon (`num_opt_steps >= long_horizon_steps`),
          else `think_weight = 1.0`.

    One explicit compute-budget parameter:
      routing_budget B in (0, 1]: Top-B fraction of training traces ranked by forward-only
          Stage-1 `think_gt5` routed through native-slot projection.
    """
    if template_family not in VALID_TEMPLATE_FAMILIES:
        raise ValueError(
            f"Unsupported template_family={template_family!r}; expected one of {VALID_TEMPLATE_FAMILIES}."
        )
    if max_turns < 1:
        raise ValueError(f"max_turns must be >= 1, got {max_turns}.")
    if num_opt_steps < 1:
        raise ValueError(f"num_opt_steps must be >= 1, got {num_opt_steps}.")
    if not (0.0 < routing_budget <= 1.0):
        raise ValueError(f"routing_budget B must lie in (0, 1], got {routing_budget}.")
    if residual_mask_threshold <= 0.0:
        raise ValueError(f"residual_mask_threshold must be > 0, got {residual_mask_threshold}.")
    if not (0.0 <= multiturn_history_strip_prob <= 1.0):
        raise ValueError(
            f"multiturn_history_strip_prob must lie in [0, 1], got {multiturn_history_strip_prob}."
        )
    if boundary_end_token_weight < 0.0:
        raise ValueError(
            f"boundary_end_token_weight must be >= 0, got {boundary_end_token_weight}."
        )

    # ------------------------------------------------------------------
    # Switch 1 (S1): Control-Token Effort Alignment
    # ------------------------------------------------------------------
    if supports_reasoning_effort and eval_effort is not None:
        if eval_effort not in VALID_EFFORT_MODES:
            raise ValueError(
                f"Invalid eval_effort={eval_effort!r}; expected one of {VALID_EFFORT_MODES}."
            )
        effort_mode = eval_effort
        s1_triggered = True
    else:
        effort_mode = "medium"
        s1_triggered = False

    # ------------------------------------------------------------------
    # Switch 2 (S2): Multi-Turn Verbosity-Drift Concise Cap
    # ------------------------------------------------------------------
    rho_len: Optional[float] = None
    if (
        raw_think_tokens is not None
        and probe_proj_think_tokens is not None
        and raw_think_tokens > 0.0
    ):
        rho_len = float(probe_proj_think_tokens) / float(raw_think_tokens)

    delta_act: Optional[float] = None
    if raw_action_nll is not None and probe_proj_action_nll is not None:
        delta_act = float(probe_proj_action_nll) - float(raw_action_nll)

    action_drifted = delta_act is not None and delta_act > 0.0
    s2_eligible = (
        max_turns > 1
        and rho_len is not None
        and ((not require_action_drift) or action_drifted)
    )
    if s2_eligible and rho_len > concise_ratio_extreme:  # type: ignore[operator]
        concise_guidance = True
        max_gen_tokens = 160
        turn0_think_cap: Optional[int] = 160
        turn_think_cap: Optional[int] = 160
        max_action_nll_delta: Optional[float] = 0.02
        length_penalty_weight = float(extreme_length_penalty)
        s2_mode = "extreme_concise"
    elif s2_eligible and rho_len > concise_ratio_moderate:  # type: ignore[operator]
        concise_guidance = True
        max_gen_tokens = 512
        turn0_think_cap = 192
        turn_think_cap = 512
        max_action_nll_delta = 0.05
        length_penalty_weight = float(moderate_length_penalty)
        s2_mode = "moderate_concise"
    else:
        concise_guidance = False
        max_gen_tokens = 1536
        turn0_think_cap = None
        turn_think_cap = None
        max_action_nll_delta = None
        length_penalty_weight = 0.0
        s2_mode = "unconstrained"

    # ------------------------------------------------------------------
    # Switch 3 (S3): Step / Turn-Regime Calibrated SFT Weighting + Clip
    # ------------------------------------------------------------------
    is_multiturn = max_turns > 1
    is_long_horizon = num_opt_steps >= long_horizon_steps
    if is_multiturn or is_long_horizon:
        think_weight = 0.5
        s3_reason = "multiturn" if is_multiturn else "long_horizon_steps"
    else:
        think_weight = 1.0
        s3_reason = "short_step_single_turn"

    # Action weights: locked M3 concise multi-turn uses tool_weight=1.5; unconstrained preserves 2.0 MT / 1.0 ST
    content_weight = 1.0
    tool_weight = 1.5 if s2_mode != "unconstrained" else (2.0 if is_multiturn else 1.0)
    loss_mode = "standard" if s2_mode != "unconstrained" else "surprisal_masked"

    if s2_mode != "unconstrained":
        loss_norm = "slot_matched"
        history_aug_mode = "mixed"
        history_strip_prob = float(multiturn_history_strip_prob)
        end_token_weight = float(boundary_end_token_weight)
    else:
        loss_norm = "slot_matched" if is_multiturn else "token"
        history_aug_mode = "strip"
        history_strip_prob = 0.0
        end_token_weight = 1.0

    return NSPRegimeConfig(
        template_family=template_family,
        routing_budget=float(routing_budget),
        effort_mode=effort_mode,
        concise_guidance=concise_guidance,
        max_gen_tokens=max_gen_tokens,
        max_action_nll_delta=max_action_nll_delta,
        loss_mode=loss_mode,
        residual_mask_threshold=float(residual_mask_threshold),
        think_weight=think_weight,
        content_weight=content_weight,
        tool_weight=tool_weight,
        turn0_think_cap=turn0_think_cap,
        turn_think_cap=turn_think_cap,
        length_penalty_weight=length_penalty_weight,
        loss_norm=loss_norm,
        history_aug_mode=history_aug_mode,
        history_strip_prob=history_strip_prob,
        end_token_weight=end_token_weight,
        triggered_switches={
            "S1_auto_effort": s1_triggered,
            "S2_auto_concise": s2_mode,
            "S2_require_action_drift": bool(require_action_drift),
            "S2_rho_len": round(rho_len, 3) if rho_len is not None else None,
            "S2_delta_act": round(delta_act, 4) if delta_act is not None else None,
            "S2_turn0_think_cap": turn0_think_cap,
            "S2_turn_think_cap": turn_think_cap,
            "S2_length_penalty_weight": length_penalty_weight,
            "S2_history_aug_mode": history_aug_mode,
            "S2_history_strip_prob": history_strip_prob,
            "S2_end_token_weight": end_token_weight,
            "S3_think_weight_reason": s3_reason,
            "S3_loss_norm": loss_norm,
            "S3_residual_clip": loss_mode == "surprisal_masked",
            "routing_budget_B": float(routing_budget),
        },
    )


def resolve_regime_from_inputs(
    *,
    policy_json: Optional[Union[str, Path]] = None,
    config_yaml: Optional[Union[str, Path]] = None,
    pilot_stats_json: Optional[Union[str, Path]] = None,
    template_family: Optional[str] = None,
    max_turns: Optional[int] = None,
    num_opt_steps: Optional[int] = None,
    supports_reasoning_effort: Optional[bool] = None,
    eval_effort: Optional[str] = None,
    raw_think_tokens: Optional[float] = None,
    probe_proj_think_tokens: Optional[float] = None,
    raw_action_nll: Optional[float] = None,
    probe_proj_action_nll: Optional[float] = None,
    routing_budget: Optional[float] = None,
    require_action_drift: Optional[bool] = None,
) -> NSPRegimeConfig:
    """Resolve `NSPRegimeConfig` from serialized policy JSON, YAML config, and/or pilot stats JSON."""
    if policy_json is not None:
        raw_obj = json.loads(Path(policy_json).read_text(encoding="utf-8"))
        if isinstance(raw_obj, dict) and isinstance(raw_obj.get("adaptive_policy"), dict):
            raw_obj = raw_obj["adaptive_policy"]
        return NSPRegimeConfig.from_dict(raw_obj)

    yaml_student: Dict[str, Any] = {}
    yaml_policy: Dict[str, Any] = {}
    if config_yaml is not None:
        import yaml  # type: ignore

        ydata = yaml.safe_load(Path(config_yaml).read_text(encoding="utf-8")) or {}
        if isinstance(ydata, dict):
            yaml_student = dict(ydata.get("student") or {})
            yaml_policy = dict(ydata.get("adaptive_policy") or {})

    pilot_data: Dict[str, Any] = {}
    if pilot_stats_json is not None:
        pdata = json.loads(Path(pilot_stats_json).read_text(encoding="utf-8"))
        if isinstance(pdata, dict):
            if "summary_before" in pdata and "summary_after" in pdata:
                sb = pdata.get("summary_before") or {}
                sa = pdata.get("summary_after") or {}
                pilot_data["raw_think_tokens"] = (sb.get("think") or {}).get("token_count")
                pilot_data["probe_proj_think_tokens"] = (sa.get("think") or {}).get("token_count")
                pilot_data["raw_action_nll"] = (sb.get("action") or {}).get("mean_nll")
                pilot_data["probe_proj_action_nll"] = (sa.get("action") or {}).get("mean_nll")
                trajs_rep = pdata.get("trajectories") or []
                if trajs_rep:
                    pilot_data["max_turns"] = max(
                        1,
                        max(len(t.get("turn_records") or []) for t in trajs_rep if isinstance(t, dict)),
                    )
            else:
                pilot_data = dict(pdata)

    def _pick(override: Any, *fallbacks: Any) -> Any:
        if override is not None:
            return override
        for fb in fallbacks:
            if fb is not None:
                return fb
        return None

    eff_family = _pick(template_family, yaml_student.get("template_family"), pilot_data.get("template_family"), "qwen38")
    eff_max_turns = int(_pick(max_turns, pilot_data.get("max_turns"), yaml_student.get("max_turns"), 1))
    eff_steps = int(_pick(num_opt_steps, pilot_data.get("num_opt_steps"), yaml_policy.get("num_opt_steps"), 20))
    eff_supports_effort = bool(
        _pick(supports_reasoning_effort, yaml_student.get("supports_reasoning_effort"), False)
    )
    eff_eval_effort = _pick(eval_effort, yaml_student.get("eval_effort"))
    eff_raw_tok = _pick(raw_think_tokens, pilot_data.get("raw_think_tokens"))
    eff_proj_tok = _pick(probe_proj_think_tokens, pilot_data.get("probe_proj_think_tokens"))
    eff_raw_act = _pick(raw_action_nll, pilot_data.get("raw_action_nll"))
    eff_proj_act = _pick(probe_proj_action_nll, pilot_data.get("probe_proj_action_nll"))
    eff_budget = float(_pick(routing_budget, yaml_policy.get("routing_budget"), 1.0))
    eff_req_drift = bool(
        _pick(require_action_drift, yaml_policy.get("require_action_drift"), False)
    )

    kwargs: Dict[str, Any] = {
        "template_family": eff_family,
        "max_turns": eff_max_turns,
        "num_opt_steps": eff_steps,
        "supports_reasoning_effort": eff_supports_effort,
        "eval_effort": eff_eval_effort,
        "raw_think_tokens": eff_raw_tok,
        "probe_proj_think_tokens": eff_proj_tok,
        "raw_action_nll": eff_raw_act,
        "probe_proj_action_nll": eff_proj_act,
        "routing_budget": eff_budget,
        "require_action_drift": eff_req_drift,
    }
    for yk, pk in (
        ("concise_ratio_moderate", "concise_ratio_moderate"),
        ("concise_ratio_extreme", "concise_ratio_extreme"),
        ("long_horizon_steps", "long_horizon_steps"),
        ("residual_mask_threshold", "residual_mask_threshold"),
        ("moderate_length_penalty", "moderate_length_penalty"),
        ("extreme_length_penalty", "extreme_length_penalty"),
        ("multiturn_history_strip_prob", "multiturn_history_strip_prob"),
        ("boundary_end_token_weight", "boundary_end_token_weight"),
        ("end_token_weight", "boundary_end_token_weight"),
        ("history_strip_prob", "multiturn_history_strip_prob"),
        ("length_penalty_weight", "moderate_length_penalty"),
    ):
        if yk in yaml_policy and yaml_policy[yk] is not None and pk not in kwargs:
            kwargs[pk] = yaml_policy[yk]

    return resolve_nsp_regime(**kwargs)
