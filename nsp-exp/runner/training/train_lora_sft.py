#!/usr/bin/env python3
"""Stage 2 Controlled LoRA SFT Trainer supporting Slot-Weighted SFT, Think-Zero, and DFT.

Training stack: torch 2.10, transformers 5.20 and PEFT 0.21.
Tracks per-step `grad_norm`, `clip_rate`, `think_loss`, and `action_loss` for ACL Figure 3 diagnostics.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from thought_proj.adaptive_policy import NSPRegimeConfig, resolve_regime_from_inputs
from thought_proj.multifamily_templates import render_family_trajectory
from thought_proj.schema import Trajectory, load_trajectories
from thought_proj.template import render_qwen38_with_spans, render_trajectory


def action_stream(groups):
    """Keep trajectory and encoded-sequence boundaries for the supervised action IDs."""
    return [
        [[token for token, slot in zip(ids[1:], slots[1:]) if slot == 2] for ids, _, slots in group]
        for group in groups
    ]


def compute_slot_matched_scales(
    ref_groups: List[List[Tuple[List[int], List[float], List[int]]]],
    tgt_groups: List[List[Tuple[List[int], List[float], List[int]]]],
    chunk_idxs: List[int],
) -> Tuple[Tuple[float, float, float], Dict[str, float]]:
    """Compute exact per-slot loss multipliers (s=1 think, s=2 action, s=3 end) so the target
    micro-batch matches the reference batch's exact slot loss shares:
        alpha_s = W_s^ref / D^ref,   scale_s = alpha_s / W_s^tgt  (0.0 if W_s^tgt == 0).
    When `tgt_groups == ref_groups`, `w_t * scale_s == w_t / D^ref` identically!
    """
    ref_w = [0.0, 0.0, 0.0, 0.0]
    ref_n = [0, 0, 0, 0]
    for i in chunk_idxs:
        for _, wts, sids in ref_groups[i]:
            for w, s in zip(wts[1:], sids[1:]):
                if w > 0.0 and s in (1, 2, 3):
                    ref_w[s] += float(w)
                    ref_n[s] += 1
    d_ref = sum(ref_n[1:])
    tgt_w = [0.0, 0.0, 0.0, 0.0]
    tgt_n = [0, 0, 0, 0]
    for i in chunk_idxs:
        for _, wts, sids in tgt_groups[i]:
            for w, s in zip(wts[1:], sids[1:]):
                if w > 0.0 and s in (1, 2, 3):
                    tgt_w[s] += float(w)
                    tgt_n[s] += 1

    if d_ref == 0:
        return (0.0, 0.0, 0.0), {"alpha_think": 0.0, "alpha_action": 0.0, "alpha_end": 0.0}

    alphas = [ref_w[s] / float(d_ref) for s in (1, 2, 3)]
    scales = tuple(
        (alphas[idx] / tgt_w[idx + 1]) if tgt_w[idx + 1] > 0.0 else 0.0
        for idx in range(3)
    )
    info = {
        "alpha_think": round(alphas[0], 6),
        "alpha_action": round(alphas[1], 6),
        "alpha_end": round(alphas[2], 6),
        "ref_denom": float(d_ref),
        "tgt_think_tok": float(tgt_n[1]),
        "tgt_action_tok": float(tgt_n[2]),
        "tgt_end_tok": float(tgt_n[3]),
    }
    return (scales[0], scales[1], scales[2]), info


def compute_global_matched_multipliers(
    ref_groups: List[List[Tuple[List[int], List[float], List[int]]]],
    tgt_groups: List[List[Tuple[List[int], List[float], List[int]]]],
) -> Tuple[Tuple[float, float, float], Dict[str, float]]:
    """Compute ONE corpus-wide constant per-slot multiplier vector `(g_1, g_2, g_3)` so that
    standard token-normalized SFT using fixed weights `w_t * g_s / D_batch^tgt` has the EXACT
    same corpus-average per-slot supervision weight as `slot_matched`, without per-batch or
    per-trajectory inflation adaptation:
        g_s = (W_s^{ref,all} / D^{ref,all}) / (W_s^{tgt,all} / D^{tgt,all}).
    """
    ref_w = [0.0, 0.0, 0.0, 0.0]
    ref_n = [0, 0, 0, 0]
    for grp in ref_groups:
        for _, wts, sids in grp:
            for w, s in zip(wts[1:], sids[1:]):
                if w > 0.0 and s in (1, 2, 3):
                    ref_w[s] += float(w)
                    ref_n[s] += 1
    tgt_w = [0.0, 0.0, 0.0, 0.0]
    tgt_n = [0, 0, 0, 0]
    for grp in tgt_groups:
        for _, wts, sids in grp:
            for w, s in zip(wts[1:], sids[1:]):
                if w > 0.0 and s in (1, 2, 3):
                    tgt_w[s] += float(w)
                    tgt_n[s] += 1
    d_ref = sum(ref_n[1:])
    d_tgt = sum(tgt_n[1:])
    if d_ref == 0 or d_tgt == 0:
        return (1.0, 1.0, 1.0), {"g_think": 1.0, "g_action": 1.0, "g_end": 1.0}
    gs = tuple(
        ((ref_w[s] / float(d_ref)) / (tgt_w[s] / float(d_tgt))) if tgt_w[s] > 0.0 else 0.0
        for s in (1, 2, 3)
    )
    info = {
        "g_think": round(gs[0], 6),
        "g_action": round(gs[1], 6),
        "g_end": round(gs[2], 6),
        "ref_total_tokens": float(d_ref),
        "tgt_total_tokens": float(d_tgt),
    }
    return (gs[0], gs[1], gs[2]), info


def build_token_weights(
    traj: Trajectory,
    tokenizer,
    *,
    max_length: int,
    think_weight: float,
    content_weight: float,
    tool_weight: float,
    reasoning_effort: str = "medium",
    template_family: str = "qwen38",
    supervise_end_tokens: bool = True,
    end_token_weight: float = 1.0,
    history_think_mode: str = "preserve",
    strip_masked_only: bool = False,
) -> Tuple[List[int], List[float], List[int]]:
    """Render trajectory with family-exact template and align token-level slot weights.

    Returns:
        input_ids, weights (0.0 for masked/non-assistant), slot_ids (0=other, 1=think, 2=action, 3=end)
    """
    if template_family == "qwen38":
        if history_think_mode != "preserve" or strip_masked_only:
            rendered = render_qwen38_with_spans(
                messages=traj.messages,
                tools=traj.tools,
                reasoning_effort=reasoning_effort,
                enable_thinking=True,
                preserve_thinking=True,
                history_think_mode=history_think_mode,
                strip_masked_only=strip_masked_only,
                add_generation_prompt=False,
                vision_mode="placeholder",
            )
        else:
            rendered = render_trajectory(traj, reasoning_effort=reasoning_effort, vision_mode="placeholder")
    else:
        rendered = render_family_trajectory(
            traj,
            family=template_family,
            preserve_thinking=True,
            history_think_mode=history_think_mode,
            strip_masked_only=strip_masked_only,
            add_generation_prompt=False,
            enable_thinking=True,
            reasoning_effort=reasoning_effort,
        )
    enc = tokenizer(
        rendered.text,
        return_offsets_mapping=True,
        add_special_tokens=False,
        truncation=True,
        max_length=max_length,
    )
    input_ids: List[int] = enc["input_ids"]
    offsets: List[Tuple[int, int]] = enc["offset_mapping"]

    # Build lookup of masked assistant messages (HF `loss_mask=True` means MASK OUT)
    masked_msg_indices = {
        idx
        for idx, m in enumerate(traj.messages)
        if m.role == "assistant" and m.loss_mask is True
    }

    spans = rendered.spans
    weights: List[float] = []
    slot_ids: List[int] = []  # 0=ignored, 1=think, 2=action(content+tool_call), 3=end(</think>+turn_end)

    sp_idx = 0
    num_spans = len(spans)
    for c_start, c_end in offsets:
        mid = (c_start + c_end) // 2
        while sp_idx + 1 < num_spans and spans[sp_idx].char_end <= mid:
            sp_idx += 1
        sp = spans[sp_idx] if sp_idx < num_spans else None
        if (
            sp is None
            or not (sp.char_start <= mid < sp.char_end)
            or sp.assistant_turn_index is None
            or sp.message_index in masked_msg_indices
        ):
            weights.append(0.0)
            slot_ids.append(0)
        elif sp.slot == "think":
            weights.append(think_weight)
            slot_ids.append(1)
        elif sp.slot == "content":
            weights.append(content_weight)
            slot_ids.append(2)
        elif sp.slot == "tool_call":
            weights.append(tool_weight)
            slot_ids.append(2)
        elif sp.slot in ("think_end", "turn_end") and supervise_end_tokens:
            # Explicitly supervise assistant closing `</think>` and turn-EOS tokens
            # (slot_id=3 ensures stopping delimiters are never dropped by high-surprisal masking
            # and can be matched separately under --loss-norm slot_matched).
            weights.append(end_token_weight)
            slot_ids.append(3)
        else:
            weights.append(0.0)
            slot_ids.append(0)

    return input_ids, weights, slot_ids


def sample_turn_history_modes(
    num_turns: int,
    *,
    history_strip_prob: float = 0.0,
    history_aug_mode: str = "strip",
    rng: Optional[random.Random] = None,
) -> List[Tuple[bool, str]]:
    """Sample deterministic `(do_aug, history_think_mode)` decisions for `num_turns` assistant turns."""
    modes: List[Tuple[bool, str]] = []
    for seen_prior_asst in range(num_turns):
        r_draw = rng.random() if rng is not None else random.random()
        do_aug = history_strip_prob > 0.0 and seen_prior_asst > 0 and (r_draw < history_strip_prob)
        if not do_aug:
            h_mode = "preserve"
        elif history_aug_mode == "mixed":
            r_mode = rng.random() if rng is not None else random.random()
            h_mode = "strip" if r_mode < 0.5 else "empty"
        else:
            h_mode = "strip"
        modes.append((do_aug, h_mode))
    return modes


def _build_turn_separated_samples_with_indices(
    target_traj: Trajectory,
    history_traj: Trajectory,
    tokenizer,
    *,
    max_length: int,
    think_weight: float,
    content_weight: float,
    tool_weight: float,
    reasoning_effort: str = "medium",
    template_family: str = "qwen38",
    supervise_end_tokens: bool = True,
    end_token_weight: float = 1.0,
    history_strip_prob: float = 0.0,
    history_aug_mode: str = "strip",
    rng: Optional[random.Random] = None,
    history_modes: Optional[Sequence[Tuple[bool, str]]] = None,
) -> List[Tuple[int, Tuple[List[int], List[float], List[int]]]]:
    if len(target_traj.messages) != len(history_traj.messages):
        raise ValueError(
            f"Message count mismatch for {target_traj.id}: {len(target_traj.messages)} vs {len(history_traj.messages)}"
        )
    unmasked_turns = sum(
        1 for m in target_traj.messages if m.role == "assistant" and m.loss_mask is not True
    )
    if history_modes is None:
        eff_modes = sample_turn_history_modes(
            unmasked_turns,
            history_strip_prob=history_strip_prob,
            history_aug_mode=history_aug_mode,
            rng=rng,
        )
    else:
        if len(history_modes) != unmasked_turns:
            raise ValueError(
                f"history_modes length ({len(history_modes)}) != unmasked assistant turns ({unmasked_turns}) for {target_traj.id}"
            )
        eff_modes = list(history_modes)

    out: List[Tuple[int, Tuple[List[int], List[float], List[int]]]] = []
    seen_prior_asst = 0
    for msg_idx, tgt_msg in enumerate(target_traj.messages):
        if tgt_msg.role != "assistant" or tgt_msg.loss_mask is True:
            continue
        msgs = []
        for i in range(msg_idx):
            m = history_traj.messages[i].clone()
            if m.role == "assistant":
                m.loss_mask = True
            msgs.append(m)
        cur = tgt_msg.clone()
        cur.loss_mask = False
        msgs.append(cur)
        sub = Trajectory(
            id=f"{target_traj.id}#m{msg_idx}",
            domain=target_traj.domain,
            mode=target_traj.mode,
            teacher=target_traj.teacher,
            tools=target_traj.tools,
            images=target_traj.images,
            messages=msgs,
            metadata=dict(target_traj.metadata),
        )
        do_aug, h_mode = eff_modes[seen_prior_asst]
        enc = build_token_weights(
            sub,
            tokenizer,
            max_length=max_length,
            think_weight=think_weight,
            content_weight=content_weight,
            tool_weight=tool_weight,
            reasoning_effort=reasoning_effort,
            template_family=template_family,
            supervise_end_tokens=supervise_end_tokens,
            end_token_weight=end_token_weight,
            history_think_mode=h_mode,
            strip_masked_only=do_aug,
        )
        turn_idx = seen_prior_asst
        seen_prior_asst += 1
        if sum(1 for w in enc[1][1:] if w > 0) > 0:
            out.append((turn_idx, enc))
    return out


def build_turn_separated_samples(
    target_traj: Trajectory,
    history_traj: Trajectory,
    tokenizer,
    *,
    max_length: int,
    think_weight: float,
    content_weight: float,
    tool_weight: float,
    reasoning_effort: str = "medium",
    template_family: str = "qwen38",
    supervise_end_tokens: bool = True,
    end_token_weight: float = 1.0,
    history_strip_prob: float = 0.0,
    history_aug_mode: str = "strip",
    rng: Optional[random.Random] = None,
    history_modes: Optional[Sequence[Tuple[bool, str]]] = None,
) -> List[Tuple[List[int], List[float], List[int]]]:
    """Construct per-turn samples separating history thoughts (`history_traj`) from current-turn supervision (`target_traj`).

    When `history_strip_prob > 0`, prior assistant turns (`loss_mask=True`) on post-turn-0 samples
    are randomly rendered with `history_think_mode='strip'` (if `history_aug_mode='strip'`) or
    equally split between `'strip'` and `'empty'` (if `history_aug_mode='mixed'`), leaving
    current-turn `<think>` and all action tokens completely untouched.
    """
    return [
        enc
        for _, enc in _build_turn_separated_samples_with_indices(
            target_traj,
            history_traj,
            tokenizer,
            max_length=max_length,
            think_weight=think_weight,
            content_weight=content_weight,
            tool_weight=tool_weight,
            reasoning_effort=reasoning_effort,
            template_family=template_family,
            supervise_end_tokens=supervise_end_tokens,
            end_token_weight=end_token_weight,
            history_strip_prob=history_strip_prob,
            history_aug_mode=history_aug_mode,
            rng=rng,
            history_modes=history_modes,
        )
    ]


def encode_aligned_train_and_ref_groups(
    train_trajs: Sequence[Trajectory],
    tokenizer,
    *,
    ref_by_id: Optional[Dict[str, Trajectory]] = None,
    hist_by_id: Optional[Dict[str, Trajectory]] = None,
    max_length: int,
    think_weight: float,
    content_weight: float,
    tool_weight: float,
    reasoning_effort: str = "medium",
    template_family: str = "qwen38",
    supervise_end_tokens: bool = True,
    end_token_weight: float = 1.0,
    history_strip_prob: float = 0.0,
    history_aug_mode: str = "strip",
    rng: Optional[random.Random] = None,
    ref_jsonl_name: Optional[str] = None,
    hist_jsonl_name: Optional[str] = None,
) -> Tuple[
    List[List[Tuple[List[int], List[float], List[int]]]],
    Optional[List[List[Tuple[List[int], List[float], List[int]]]]],
]:
    """Encode train groups and, when `ref_by_id` is given, turn-aligned reference groups.

    - When `history_strip_prob == 0.0` and `hist_by_id is None`, preserves exact full-sequence
      `build_token_weights(...)` encoding for both train and ref groups.
    - When turn-separated encoding is active (`history_strip_prob > 0.0` or `hist_by_id is not None`),
      `ref_groups` uses identical turn-separated expansion, identical per-turn `history_modes`,
      and identical common non-empty turn indices so `len(ref_grp) == len(tgt_grp)` strictly.
    """
    use_turn_separated = (hist_by_id is not None) or (history_strip_prob > 0.0)
    train_groups: List[List[Tuple[List[int], List[float], List[int]]]] = []
    ref_groups: Optional[List[List[Tuple[List[int], List[float], List[int]]]]] = (
        [] if ref_by_id is not None else None
    )

    if not use_turn_separated:
        for t in train_trajs:
            enc = build_token_weights(
                t,
                tokenizer,
                max_length=max_length,
                think_weight=think_weight,
                content_weight=content_weight,
                tool_weight=tool_weight,
                reasoning_effort=reasoning_effort,
                template_family=template_family,
                supervise_end_tokens=supervise_end_tokens,
                end_token_weight=end_token_weight,
            )
            if sum(1 for w in enc[1] if w > 0) > 0:
                train_groups.append([enc])
                if ref_by_id is not None and ref_groups is not None:
                    rt = ref_by_id.get(t.id)
                    if rt is None:
                        raise KeyError(f"Trajectory {t.id} missing from --ref-train-jsonl {ref_jsonl_name}")
                    enc_r = build_token_weights(
                        rt,
                        tokenizer,
                        max_length=max_length,
                        think_weight=think_weight,
                        content_weight=content_weight,
                        tool_weight=tool_weight,
                        reasoning_effort=reasoning_effort,
                        template_family=template_family,
                        supervise_end_tokens=supervise_end_tokens,
                        end_token_weight=end_token_weight,
                    )
                    ref_groups.append([enc_r])
        return train_groups, ref_groups

    for t in train_trajs:
        h = hist_by_id.get(t.id) if hist_by_id is not None else t
        if h is None:
            raise KeyError(f"Trajectory {t.id} missing from --history-jsonl {hist_jsonl_name}")
        unmasked_turns = sum(
            1 for m in t.messages if m.role == "assistant" and m.loss_mask is not True
        )
        modes = sample_turn_history_modes(
            unmasked_turns,
            history_strip_prob=history_strip_prob,
            history_aug_mode=history_aug_mode,
            rng=rng,
        )
        tgt_items = _build_turn_separated_samples_with_indices(
            t,
            h,
            tokenizer,
            max_length=max_length,
            think_weight=think_weight,
            content_weight=content_weight,
            tool_weight=tool_weight,
            reasoning_effort=reasoning_effort,
            template_family=template_family,
            supervise_end_tokens=supervise_end_tokens,
            end_token_weight=end_token_weight,
            history_strip_prob=history_strip_prob,
            history_aug_mode=history_aug_mode,
            history_modes=modes,
        )
        if not tgt_items:
            continue
        if ref_by_id is not None and ref_groups is not None:
            rt = ref_by_id.get(t.id)
            if rt is None:
                raise KeyError(f"Trajectory {t.id} missing from --ref-train-jsonl {ref_jsonl_name}")
            ref_items = _build_turn_separated_samples_with_indices(
                rt,
                rt,
                tokenizer,
                max_length=max_length,
                think_weight=think_weight,
                content_weight=content_weight,
                tool_weight=tool_weight,
                reasoning_effort=reasoning_effort,
                template_family=template_family,
                supervise_end_tokens=supervise_end_tokens,
                end_token_weight=end_token_weight,
                history_strip_prob=history_strip_prob,
                history_aug_mode=history_aug_mode,
                history_modes=modes,
            )
            ref_map = dict(ref_items)
            aligned_tgt = [enc for k, enc in tgt_items if k in ref_map]
            aligned_ref = [ref_map[k] for k, _ in tgt_items if k in ref_map]
            if aligned_tgt and aligned_ref:
                train_groups.append(aligned_tgt)
                ref_groups.append(aligned_ref)
        else:
            train_groups.append([enc for _, enc in tgt_items])

    if ref_groups is not None:
        assert len(ref_groups) == len(train_groups)
        assert all(len(rg) == len(tg) for rg, tg in zip(ref_groups, train_groups))
    return train_groups, ref_groups


def _add_sft_policy_args(parser: argparse.ArgumentParser, *, include_existing_overrides: bool = False) -> None:
    parser.add_argument(
        "--apply-adaptive-policy",
        action="store_true",
        help="Resolve Stage-2 SFT defaults from Adaptive NSP policy.",
    )
    parser.add_argument("--policy-json", default=None, help="Pre-resolved NSPRegimeConfig JSON path.")
    parser.add_argument("--pilot-stats-json", default=None, help="Pilot probe report/stats JSON for S2.")
    parser.add_argument("--config-yaml", default=None, help="Experiment YAML config path.")
    parser.add_argument("--routing-budget", type=float, default=None)
    parser.add_argument("--eval-effort", choices=["low", "medium", "xhigh"], default=None)
    parser.add_argument("--supports-reasoning-effort", action="store_true", default=None)
    parser.add_argument("--max-turns", type=int, default=None)
    parser.add_argument("--num-opt-steps", type=int, default=None)
    parser.add_argument("--require-action-drift", action="store_true", default=None)
    if include_existing_overrides:
        parser.add_argument("--template-family", choices=["qwen38", "phi4", "deepseek_llama"], default=None)
        parser.add_argument("--train-jsonl", default=None)
        parser.add_argument("--epochs", type=int, default=2)
        parser.add_argument("--grad-accum", type=int, default=8)


def build_sft_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Controlled LoRA SFT trainer for ACL ablations.")
    parser.add_argument("--train-jsonl", required=True)
    parser.add_argument(
        "--history-jsonl",
        default=None,
        help="Optional separate trajectory file providing history <think> context for History x Current-Turn 2x2 mechanism ablation.",
    )
    parser.add_argument("--val-jsonl", default=None)
    parser.add_argument("--model-path", required=True)
    parser.add_argument("--tokenizer-path", default=None, help="Optional override tokenizer directory (e.g. fixed ByteLevel BPE config).")
    parser.add_argument("--out-dir", required=True)
    parser.add_argument(
        "--loss-mode",
        choices=["standard", "dft", "slot_tempered", "surprisal_masked"],
        default="standard",
    )
    parser.add_argument(
        "--loss-norm",
        choices=["token", "slot_matched", "global_matched"],
        default="token",
        help="Batch loss normalization: 'token' (per-supervised-token mean), 'slot_matched' (exact per-batch slot matching vs --ref-train-jsonl), or 'global_matched' (ONE corpus-wide constant slot weight matching --ref-train-jsonl average without per-batch adaptation).",
    )
    parser.add_argument(
        "--ref-train-jsonl",
        default=None,
        help="Reference training JSONL (e.g., swesmith_train_40.jsonl) used to compute exact batch slot loss shares when --loss-norm slot_matched.",
    )
    parser.add_argument(
        "--history-strip-prob",
        type=float,
        default=0.0,
        help="If >0, use turn-separated samples where prior assistant turns have historical <think> augmented with this probability while keeping current-turn supervision & all action tokens identical.",
    )
    parser.add_argument(
        "--history-aug-mode",
        choices=["strip", "mixed"],
        default="strip",
        help="History augmentation mode when --history-strip-prob > 0: 'strip' (STRIP only) or 'mixed' (50/50 STRIP and EMPTY to prevent </think> omission as well as stripping collapse).",
    )
    parser.add_argument(
        "--mask-threshold",
        type=float,
        default=5.0,
        help="Per-token CE threshold above which <think> tokens are masked to 0 in --loss-mode surprisal_masked (High-Surprisal Masking).",
    )
    parser.add_argument(
        "--template-family",
        choices=["qwen38", "phi4", "deepseek_llama"],
        default="qwen38",
        help="Exact chat template family for multi-family Stage 2 SFT.",
    )
    parser.add_argument("--think-weight", type=float, default=0.5)
    parser.add_argument("--content-weight", type=float, default=1.0)
    parser.add_argument("--tool-weight", type=float, default=2.0)
    parser.add_argument(
        "--supervise-end-tokens",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Supervise assistant closing `</think>` and turn EOS tokens (default True; pass --no-supervise-end-tokens for legacy ablation).",
    )
    parser.add_argument("--end-token-weight", type=float, default=1.0)
    parser.add_argument(
        "--think-gamma",
        type=float,
        default=0.25,
        help="Surprisal tempering exponent gamma on <think> tokens for --loss-mode slot_tempered (0=standard MLE, 1=DFT on think).",
    )
    parser.add_argument(
        "--action-gamma",
        type=float,
        default=0.0,
        help="Surprisal tempering exponent gamma on action (code/tool_call) tokens (default 0.0 = exact proper MLE).",
    )
    parser.add_argument("--max-length", type=int, default=8192)
    parser.add_argument("--epochs", type=int, default=2)
    parser.add_argument("--grad-accum", type=int, default=8)
    parser.add_argument("--lr", type=float, default=1e-4)
    parser.add_argument("--max-grad-norm", type=float, default=1.0)
    parser.add_argument("--lora-r", type=int, default=16)
    parser.add_argument("--lora-alpha", type=int, default=32)
    parser.add_argument("--ce-chunk-size", type=int, default=256)
    parser.add_argument("--reasoning-effort", choices=["low", "medium", "xhigh"], default="medium")
    parser.add_argument("--save-adapter", action="store_true", default=True)
    parser.add_argument("--seed", type=int, default=42)
    _add_sft_policy_args(parser, include_existing_overrides=False)
    return parser


def parse_and_resolve_sft_args(
    argv: Optional[Sequence[str]] = None,
) -> Tuple[argparse.Namespace, Optional[NSPRegimeConfig]]:
    arg_list = list(sys.argv[1:] if argv is None else argv)
    parser = build_sft_parser()
    if "-h" in arg_list or "--help" in arg_list:
        return parser.parse_args(arg_list), None

    pre_parser = argparse.ArgumentParser(add_help=False)
    _add_sft_policy_args(pre_parser, include_existing_overrides=True)
    pre_args, _ = pre_parser.parse_known_args(arg_list)

    policy: Optional[NSPRegimeConfig] = None
    if (
        pre_args.apply_adaptive_policy
        or pre_args.policy_json
        or pre_args.config_yaml
        or pre_args.pilot_stats_json
    ):
        inferred_max_turns = pre_args.max_turns
        inferred_steps = pre_args.num_opt_steps
        if (
            pre_args.train_jsonl
            and Path(pre_args.train_jsonl).is_file()
            and not pre_args.policy_json
            and (inferred_max_turns is None or inferred_steps is None)
        ):
            trajs = load_trajectories(pre_args.train_jsonl)
            if inferred_steps is None:
                inferred_steps = max(
                    1, math.ceil((len(trajs) * int(pre_args.epochs)) / max(1, int(pre_args.grad_accum)))
                )
            if inferred_max_turns is None:
                pilot_has_turns = False
                if pre_args.pilot_stats_json and Path(pre_args.pilot_stats_json).is_file():
                    pdata = json.loads(Path(pre_args.pilot_stats_json).read_text(encoding="utf-8"))
                    if isinstance(pdata, dict) and (
                        pdata.get("max_turns") is not None or pdata.get("trajectories")
                    ):
                        pilot_has_turns = True
                if not pilot_has_turns:
                    inferred_max_turns = max(
                        1, max((len(t.assistant_message_indices()) for t in trajs), default=1)
                    )

        policy = resolve_regime_from_inputs(
            policy_json=pre_args.policy_json,
            config_yaml=pre_args.config_yaml,
            pilot_stats_json=pre_args.pilot_stats_json,
            template_family=pre_args.template_family,
            max_turns=inferred_max_turns,
            num_opt_steps=inferred_steps,
            supports_reasoning_effort=pre_args.supports_reasoning_effort,
            eval_effort=pre_args.eval_effort,
            routing_budget=pre_args.routing_budget,
            require_action_drift=pre_args.require_action_drift,
        )
        parser.set_defaults(
            template_family=policy.template_family,
            reasoning_effort=policy.effort_mode,
            loss_mode=policy.loss_mode,
            loss_norm=policy.loss_norm,
            mask_threshold=policy.residual_mask_threshold,
            think_weight=policy.think_weight,
            content_weight=policy.content_weight,
            tool_weight=policy.tool_weight,
            history_aug_mode=policy.history_aug_mode,
            history_strip_prob=policy.history_strip_prob,
            end_token_weight=policy.end_token_weight,
        )

    args = parser.parse_args(arg_list)
    return args, policy


def main(*, train_group_encoder=None) -> None:
    args, policy = parse_and_resolve_sft_args()

    import torch  # type: ignore
    import torch.nn.functional as F  # type: ignore
    from peft import LoraConfig, get_peft_model  # type: ignore
    from transformers import (  # type: ignore
        AutoConfig,
        AutoModelForCausalLM,
        AutoTokenizer,
        get_cosine_schedule_with_warmup,
    )

    random.seed(args.seed)
    torch.manual_seed(args.seed)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    tok_src = args.tokenizer_path or args.model_path
    tokenizer = AutoTokenizer.from_pretrained(tok_src, trust_remote_code=True)
    train_trajs = load_trajectories(args.train_jsonl)
    hist_by_id = None
    if args.history_jsonl:
        hist_trajs = load_trajectories(args.history_jsonl)
        hist_by_id = {t.id: t for t in hist_trajs}

    ref_by_id = None
    if args.loss_norm in ("slot_matched", "global_matched"):
        if not args.ref_train_jsonl:
            raise ValueError(f"--ref-train-jsonl is required when --loss-norm {args.loss_norm}")
        ref_trajs = load_trajectories(args.ref_train_jsonl)
        ref_by_id = {t.id: t for t in ref_trajs}

    def _encode_train_groups(epoch_rng: Optional[random.Random] = None) -> List[List[Tuple[List[int], List[float], List[int]]]]:
        if train_group_encoder is not None:
            return train_group_encoder(train_trajs, tokenizer, args)
        groups, _ = encode_aligned_train_and_ref_groups(
            train_trajs,
            tokenizer,
            ref_by_id=None,
            hist_by_id=hist_by_id,
            max_length=args.max_length,
            think_weight=args.think_weight,
            content_weight=args.content_weight,
            tool_weight=args.tool_weight,
            reasoning_effort=args.reasoning_effort,
            template_family=args.template_family,
            supervise_end_tokens=args.supervise_end_tokens,
            end_token_weight=args.end_token_weight,
            history_strip_prob=args.history_strip_prob,
            history_aug_mode=args.history_aug_mode,
            rng=epoch_rng,
            hist_jsonl_name=args.history_jsonl,
        )
        return groups

    encoded_ref_groups: Optional[List[List[Tuple[List[int], List[float], List[int]]]]] = None
    global_matched_mults: Optional[Tuple[float, float, float]] = None
    global_matched_info: Dict[str, float] = {}
    if train_group_encoder is not None:
        encoded_train_groups = _encode_train_groups(random.Random(args.seed + 1009))
        if not encoded_train_groups:
            raise RuntimeError("No supervised tokens found in training set.")
        if ref_by_id is not None:
            encoded_ref_groups = []
            for t in train_trajs:
                rt = ref_by_id.get(t.id)
                if rt is None:
                    raise KeyError(f"Trajectory {t.id} missing from --ref-train-jsonl {args.ref_train_jsonl}")
                enc_r = build_token_weights(
                    rt,
                    tokenizer,
                    max_length=args.max_length,
                    think_weight=args.think_weight,
                    content_weight=args.content_weight,
                    tool_weight=args.tool_weight,
                    reasoning_effort=args.reasoning_effort,
                    template_family=args.template_family,
                    supervise_end_tokens=args.supervise_end_tokens,
                    end_token_weight=args.end_token_weight,
                )
                encoded_ref_groups.append([enc_r])
            assert len(encoded_ref_groups) == len(encoded_train_groups)
    else:
        encoded_train_groups, encoded_ref_groups = encode_aligned_train_and_ref_groups(
            train_trajs,
            tokenizer,
            ref_by_id=ref_by_id,
            hist_by_id=hist_by_id,
            max_length=args.max_length,
            think_weight=args.think_weight,
            content_weight=args.content_weight,
            tool_weight=args.tool_weight,
            reasoning_effort=args.reasoning_effort,
            template_family=args.template_family,
            supervise_end_tokens=args.supervise_end_tokens,
            end_token_weight=args.end_token_weight,
            history_strip_prob=args.history_strip_prob,
            history_aug_mode=args.history_aug_mode,
            rng=random.Random(args.seed + 1009),
            ref_jsonl_name=args.ref_train_jsonl,
            hist_jsonl_name=args.history_jsonl,
        )
        if not encoded_train_groups:
            raise RuntimeError("No supervised tokens found in training set.")

    if args.loss_norm == "global_matched" and encoded_ref_groups is not None:
        global_matched_mults, global_matched_info = compute_global_matched_multipliers(
            encoded_ref_groups, encoded_train_groups
        )
        print(f"[train] global_matched constant multipliers: {global_matched_info}", flush=True)

    encoded_val = []
    if args.val_jsonl:
        val_trajs = load_trajectories(args.val_jsonl)
        encoded_val = [
            build_token_weights(
                t,
                tokenizer,
                max_length=args.max_length,
                think_weight=1.0,
                content_weight=1.0,
                tool_weight=1.0,
                reasoning_effort=args.reasoning_effort,
                template_family=args.template_family,
                supervise_end_tokens=False,
            )
            for t in val_trajs
        ]
        encoded_val = [e for e in encoded_val if sum(1 for w in e[1] if w > 0) > 0]

    cfg = AutoConfig.from_pretrained(args.model_path, trust_remote_code=True)
    loader_cls = AutoModelForCausalLM
    if getattr(cfg, "model_type", "") in ("qwen3_5", "qwen2_5_vl", "qwen3_vl") or any(
        "ConditionalGeneration" in a for a in (getattr(cfg, "architectures", None) or [])
    ):
        from transformers import AutoModelForImageTextToText  # type: ignore

        loader_cls = AutoModelForImageTextToText

    model = loader_cls.from_pretrained(
        args.model_path,
        dtype=torch.bfloat16,
        device_map={"": 0},
        trust_remote_code=True,
    )
    if hasattr(model, "config") and hasattr(model.config, "use_cache"):
        model.config.use_cache = False
    if hasattr(model, "config") and hasattr(model.config, "text_config"):
        model.config.text_config.use_cache = False
    model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})

    # Freeze vision tower if present and select only language-model linear projections that exist
    for pname, p in model.named_parameters():
        if "visual" in pname or "vision" in pname:
            p.requires_grad = False

    candidate_targets = [
        "q_proj",
        "k_proj",
        "v_proj",
        "qkv_proj",
        "o_proj",
        "gate_proj",
        "up_proj",
        "gate_up_proj",
        "down_proj",
        "in_proj_qkv",
        "in_proj_z",
        "out_proj",
    ]
    available_leaf_names = {
        name.split(".")[-1]
        for name, mod in model.named_modules()
        if isinstance(mod, torch.nn.Linear) and "visual" not in name and "vision" not in name
    }
    target_modules = [t for t in candidate_targets if t in available_leaf_names]
    print(f"[train] loader={loader_cls.__name__} lora_targets={target_modules}", flush=True)

    lora_cfg = LoraConfig(
        r=args.lora_r,
        lora_alpha=args.lora_alpha,
        lora_dropout=0.05,
        target_modules=target_modules,
        bias="none",
        task_type="CAUSAL_LM",
    )
    model = get_peft_model(model, lora_cfg)
    model.print_trainable_parameters()

    base_causal = model.get_base_model()
    backbone = base_causal.model
    lm_head = base_causal.lm_head

    def _chunked_hidden_ce_backward(
        hidden_2d,
        targets_1d,
        w_1d,
        s_1d,
        *,
        denom_tokens: float,
        chunk_size: int,
        loss_mode: str,
        think_gamma: float,
        action_gamma: float,
        mask_threshold: float,
        do_backward: bool,
        slot_scales: Optional[Tuple[float, float, float]] = None,
    ):
        """Exact Liger-style chunked LM-head CE: peak logits memory is O(chunk_size * vocab), not O(seq * vocab)."""
        n_tok = targets_1d.shape[0]
        h_in = hidden_2d.detach().requires_grad_(True) if do_backward else hidden_2d
        tot_loss = 0.0
        t_sum, t_cnt = 0.0, 0
        a_sum, a_cnt = 0.0, 0
        e_sum, e_cnt = 0.0, 0
        t_wloss, a_wloss, e_wloss = 0.0, 0.0, 0.0
        masked_t_cnt = 0

        for st in range(0, n_tok, chunk_size):
            ed = min(n_tok, st + chunk_size)
            c_logits = lm_head(h_in[st:ed]).float()
            c_targets = targets_1d[st:ed]
            c_w = w_1d[st:ed]
            c_s = s_1d[st:ed]
            ce = F.cross_entropy(c_logits, c_targets, reduction="none")
            if loss_mode == "dft":
                eff_w = c_w * torch.exp(-ce.detach())
            elif loss_mode == "slot_tempered":
                # Exact proper-scoring-rule MLE on action/end tokens (action_gamma=0.0);
                # gentle surprisal tempering p_t^{think_gamma} ONLY on think tokens (s == 1).
                gamma_vec = torch.where(
                    c_s == 1,
                    torch.full_like(ce, think_gamma),
                    torch.where((c_s == 2) | (c_s == 3), torch.full_like(ce, action_gamma), torch.zeros_like(ce)),
                )
                eff_w = c_w * torch.exp(-gamma_vec * ce.detach())
            elif loss_mode == "surprisal_masked":
                # High-Surprisal Masking (HSM): zero CE on extreme-surprisal <think> tokens (ce > mask_threshold)
                # while keeping action (s == 2) and end-delimiter (s == 3) tokens unmasked.
                drop_mask = (c_s == 1) & (c_w > 0) & (ce.detach() > mask_threshold)
                masked_t_cnt += int(drop_mask.sum().cpu())
                eff_w = torch.where(drop_mask, torch.zeros_like(c_w), c_w)
            else:
                eff_w = c_w
            if slot_scales is not None:
                sc_vec = torch.zeros_like(eff_w)
                sc_vec = torch.where(c_s == 1, torch.full_like(eff_w, slot_scales[0]), sc_vec)
                sc_vec = torch.where(c_s == 2, torch.full_like(eff_w, slot_scales[1]), sc_vec)
                sc_vec = torch.where(c_s == 3, torch.full_like(eff_w, slot_scales[2]), sc_vec)
                eff_w = eff_w * sc_vec
                chunk_loss = (ce * eff_w).sum()
            else:
                chunk_loss = (ce * eff_w).sum() / denom_tokens
            if do_backward and chunk_loss.requires_grad:
                chunk_loss.backward()
            tot_loss += float(chunk_loss.detach().cpu())
            ce_det = ce.detach()
            ew_det = eff_w.detach() if slot_scales is not None else (eff_w.detach() / denom_tokens)
            tm = c_s == 1
            am = c_s == 2
            em = c_s == 3
            if tm.any():
                t_sum += float(ce_det[tm].sum().cpu())
                t_cnt += int(tm.sum().cpu())
                t_wloss += float((ce_det[tm] * ew_det[tm]).sum().cpu())
            if am.any():
                a_sum += float(ce_det[am].sum().cpu())
                a_cnt += int(am.sum().cpu())
                a_wloss += float((ce_det[am] * ew_det[am]).sum().cpu())
            if em.any():
                e_sum += float(ce_det[em].sum().cpu())
                e_cnt += int(em.sum().cpu())
                e_wloss += float((ce_det[em] * ew_det[em]).sum().cpu())
            del c_logits, ce, eff_w, chunk_loss

        if do_backward and h_in.grad is not None:
            hidden_2d.backward(h_in.grad)
        return tot_loss, t_sum, t_cnt, a_sum, a_cnt, masked_t_cnt, e_sum, e_cnt, t_wloss, a_wloss, e_wloss

    def _eval_validation():
        if not encoded_val:
            return None
        model.eval()
        t_sum, t_cnt, a_sum, a_cnt = 0.0, 0, 0.0, 0
        with torch.no_grad():
            for ids, wts, sids in encoded_val:
                inp = torch.tensor([ids], dtype=torch.long, device=model.device)
                w_shift = torch.tensor(wts[1:], dtype=torch.float32, device=model.device)
                s_shift = torch.tensor(sids[1:], dtype=torch.long, device=model.device)
                targets = inp[:, 1:].squeeze(0)
                hidden = backbone(input_ids=inp, use_cache=False)[0][:, :-1, :].squeeze(0)
                _, ts, tc, as_, ac, _, _, _, _, _, _ = _chunked_hidden_ce_backward(
                    hidden,
                    targets,
                    w_shift,
                    s_shift,
                    denom_tokens=1.0,
                    chunk_size=args.ce_chunk_size,
                    loss_mode="standard",
                    think_gamma=0.0,
                    action_gamma=0.0,
                    mask_threshold=args.mask_threshold,
                    do_backward=False,
                )
                t_sum += ts
                t_cnt += tc
                a_sum += as_
                a_cnt += ac
                del hidden
        torch.cuda.empty_cache()
        model.train()
        return {
            "val_think_nll": round(t_sum / t_cnt, 6) if t_cnt else None,
            "val_action_nll": round(a_sum / a_cnt, 6) if a_cnt else None,
            "val_think_tokens": t_cnt,
            "val_action_tokens": a_cnt,
        }

    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, betas=(0.9, 0.95), weight_decay=0.01)
    total_opt_steps = max(1, math.ceil((len(encoded_train_groups) * args.epochs) / args.grad_accum))
    warmup_steps = max(1, int(0.05 * total_opt_steps))
    scheduler = get_cosine_schedule_with_warmup(optimizer, warmup_steps, total_opt_steps)

    step_logs: List[Dict] = []
    val_logs: List[Dict] = []
    opt_step = 0
    clipped_steps = 0
    t0 = time.time()

    if encoded_val:
        v0 = _eval_validation()
        if v0 is not None:
            v0["epoch"] = 0
            val_logs.append(v0)
            print(f"[val] {v0}", flush=True)

    model.train()
    action_audits = []
    for epoch in range(args.epochs):
        if args.history_strip_prob > 0.0 and epoch >= 1:
            if train_group_encoder is not None:
                encoded_train_groups = _encode_train_groups(random.Random(args.seed + 1009 * (epoch + 1)))
            else:
                encoded_train_groups, maybe_ref_groups = encode_aligned_train_and_ref_groups(
                    train_trajs,
                    tokenizer,
                    ref_by_id=ref_by_id,
                    hist_by_id=hist_by_id,
                    max_length=args.max_length,
                    think_weight=args.think_weight,
                    content_weight=args.content_weight,
                    tool_weight=args.tool_weight,
                    reasoning_effort=args.reasoning_effort,
                    template_family=args.template_family,
                    supervise_end_tokens=args.supervise_end_tokens,
                    end_token_weight=args.end_token_weight,
                    history_strip_prob=args.history_strip_prob,
                    history_aug_mode=args.history_aug_mode,
                    rng=random.Random(args.seed + 1009 * (epoch + 1)),
                    ref_jsonl_name=args.ref_train_jsonl,
                    hist_jsonl_name=args.history_jsonl,
                )
                if maybe_ref_groups is not None:
                    encoded_ref_groups = maybe_ref_groups
                    if args.loss_norm == "global_matched":
                        global_matched_mults, global_matched_info = compute_global_matched_multipliers(
                            encoded_ref_groups, encoded_train_groups
                        )
        if encoded_ref_groups is None:
            raise ValueError("Matched confirmation training requires raw reference groups")
        actions = action_stream(encoded_train_groups)
        if actions != action_stream(encoded_ref_groups):
            raise ValueError("Ordered action token IDs differ from raw on this epoch")
        action_audits.append({
            "epoch": epoch + 1,
            "tokens": sum(len(turn) for group in actions for turn in group),
            "encoded_sequences": sum(len(group) for group in actions),
            "sha256": hashlib.sha256(json.dumps(actions, separators=(",", ":")).encode()).hexdigest(),
        })
        indices = list(range(len(encoded_train_groups)))
        random.shuffle(indices)
        optimizer.zero_grad()

        # Token-weighted or Slot-Matched micro-batch accumulation
        for batch_start in range(0, len(indices), args.grad_accum):
            chunk_idxs = indices[batch_start : batch_start + args.grad_accum]
            denom_tokens = sum(
                sum(1 for w in sub[1][1:] if w > 0)
                for i in chunk_idxs
                for sub in encoded_train_groups[i]
            )
            if denom_tokens == 0:
                continue

            slot_scales = None
            slot_info = {}
            if args.loss_norm == "slot_matched" and encoded_ref_groups is not None:
                slot_scales, slot_info = compute_slot_matched_scales(encoded_ref_groups, encoded_train_groups, chunk_idxs)
            elif args.loss_norm == "global_matched" and global_matched_mults is not None:
                slot_scales = (
                    global_matched_mults[0] / float(denom_tokens),
                    global_matched_mults[1] / float(denom_tokens),
                    global_matched_mults[2] / float(denom_tokens),
                )
                slot_info = dict(global_matched_info)

            tot_loss_val = 0.0
            think_nll_sum, think_cnt = 0.0, 0
            action_nll_sum, action_cnt = 0.0, 0
            end_nll_sum, end_cnt = 0.0, 0
            tw_loss, aw_loss, ew_loss = 0.0, 0.0, 0.0
            masked_think_cnt = 0

            for i in chunk_idxs:
                for ids, wts, sids in encoded_train_groups[i]:
                    inp = torch.tensor([ids], dtype=torch.long, device=model.device)
                    w_shift = torch.tensor(wts[1:], dtype=torch.float32, device=model.device)
                    s_shift = torch.tensor(sids[1:], dtype=torch.long, device=model.device)
                    targets = inp[:, 1:].squeeze(0)

                    hidden = backbone(input_ids=inp, use_cache=False)[0][:, :-1, :].squeeze(0)
                    micro_loss, ts, tc, as_, ac, mc, es, ec, twl, awl, ewl = _chunked_hidden_ce_backward(
                        hidden,
                        targets,
                        w_shift,
                        s_shift,
                        denom_tokens=float(denom_tokens),
                        chunk_size=args.ce_chunk_size,
                        loss_mode=args.loss_mode,
                        think_gamma=args.think_gamma,
                        action_gamma=args.action_gamma,
                        mask_threshold=args.mask_threshold,
                        do_backward=True,
                        slot_scales=slot_scales,
                    )
                    tot_loss_val += micro_loss
                    think_nll_sum += ts
                    think_cnt += tc
                    action_nll_sum += as_
                    action_cnt += ac
                    end_nll_sum += es
                    end_cnt += ec
                    tw_loss += twl
                    aw_loss += awl
                    ew_loss += ewl
                    masked_think_cnt += mc
                    del hidden

            grad_norm = float(torch.nn.utils.clip_grad_norm_(model.parameters(), args.max_grad_norm))
            if grad_norm > args.max_grad_norm:
                clipped_steps += 1
            optimizer.step()
            scheduler.step()
            optimizer.zero_grad()
            opt_step += 1

            loss_denom = max(1e-12, tw_loss + aw_loss + ew_loss)
            rec = {
                "step": opt_step,
                "epoch": epoch + 1,
                "loss": round(tot_loss_val, 6),
                "think_nll": round(think_nll_sum / think_cnt, 6) if think_cnt else None,
                "action_nll": round(action_nll_sum / action_cnt, 6) if action_cnt else None,
                "end_nll": round(end_nll_sum / end_cnt, 6) if end_cnt else None,
                "think_loss_share": round(tw_loss / loss_denom, 4),
                "action_loss_share": round(aw_loss / loss_denom, 4),
                "end_loss_share": round(ew_loss / loss_denom, 4),
                "masked_think_rate": round(masked_think_cnt / think_cnt, 6) if think_cnt else 0.0,
                "grad_norm": round(grad_norm, 6),
                "lr": scheduler.get_last_lr()[0],
                "elapsed_s": round(time.time() - t0, 1),
            }
            if slot_info:
                if "alpha_think" in slot_info:
                    rec["slot_alphas"] = {k: slot_info[k] for k in ("alpha_think", "alpha_action", "alpha_end")}
                elif "g_think" in slot_info:
                    rec["global_mults"] = {k: slot_info[k] for k in ("g_think", "g_action", "g_end")}
            step_logs.append(rec)
            print(f"[train] {rec}", flush=True)

        if encoded_val:
            ve = _eval_validation()
            if ve is not None:
                ve["epoch"] = epoch + 1
                val_logs.append(ve)
                print(f"[val] {ve}", flush=True)

    model.save_pretrained(out_dir / "adapter")
    tokenizer.save_pretrained(out_dir / "adapter")
    summary = {
        "args": vars(args),
        "epoch_action_audits": action_audits,
        "adaptive_policy": policy.to_dict() if policy is not None else None,
        "num_train_samples": len(encoded_train_groups),
        "total_opt_steps": opt_step,
        "clip_rate": round(clipped_steps / max(1, opt_step), 4),
        "elapsed_s": round(time.time() - t0, 1),
        "val_logs": val_logs,
        "logs": step_logs,
    }
    (out_dir / "train_diagnostics.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"[train] finished in {summary['elapsed_s']}s, clip_rate={summary['clip_rate']} -> {out_dir}")


if __name__ == "__main__":
    main()
