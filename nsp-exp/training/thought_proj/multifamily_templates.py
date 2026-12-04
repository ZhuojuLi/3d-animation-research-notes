"""Exact chat template renderers with character-level semantic slot spans for non-Qwen families.

Supports:
1. `phi4`: Microsoft Phi-4-mini-reasoning (`<|system|>...<|end|><|user|>...<|end|><|assistant|><think>...</think>...<|end|>`)
2. `deepseek_llama`: Meta Llama-3.1 DeepSeek-R1-Distill-Llama-8B (`<｜begin▁of▁sentence｜>...<｜User｜>...<｜Assistant｜><think>...</think>...<｜end▁of▁sentence｜>`)
3. `qwen38`: delegates directly to `render_qwen38_with_spans`.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional, Sequence

from .schema import Message, SlotSpan, Trajectory
from .template import RenderedTrajectory, render_qwen38_with_spans

PHI4_DEFAULT_SYSTEM = "Your name is Phi, an AI math expert developed by Microsoft."


def _tool_calls_to_json(msg: Message) -> str:
    payload = [
        {"name": tc.name, "arguments": tc.arguments}
        for tc in msg.tool_calls
    ]
    return json.dumps(payload, ensure_ascii=False)


def render_phi4_with_spans(
    messages: Sequence[Message],
    tools: Optional[Sequence[Dict[str, Any]]] = None,
    *,
    preserve_thinking: bool = True,
    history_think_mode: Optional[str] = None,
    strip_masked_only: bool = False,
    add_generation_prompt: bool = False,
    enable_thinking: bool = True,
) -> RenderedTrajectory:
    """Exact Microsoft Phi-4-mini-reasoning template renderer with character-level slot spans."""
    eff_mode = history_think_mode if history_think_mode is not None else ("preserve" if preserve_thinking else "strip")
    if eff_mode not in ("preserve", "empty", "strip"):
        raise ValueError(f"Unknown history_think_mode: {eff_mode!r}")
    chunks: List[str] = []
    spans: List[SlotSpan] = []
    cursor = 0

    def emit(piece: str, slot: str, msg_idx: int, asst_turn: Optional[int] = None) -> None:
        nonlocal cursor
        if not piece:
            return
        start = cursor
        chunks.append(piece)
        cursor += len(piece)
        spans.append(SlotSpan(slot, start, cursor, msg_idx, asst_turn))

    emit("<|system|>", "template_control", 0)
    sys_parts = [PHI4_DEFAULT_SYSTEM]
    for msg in messages:
        if msg.role == "system":
            txt = msg.extract_text().strip()
            if txt:
                sys_parts.append(" " + txt)
    emit("".join(sys_parts), "system", 0)
    if tools:
        emit("<|tool|>" + json.dumps(list(tools), ensure_ascii=False) + "<|/tool|>", "system", 0)
    emit("<|end|>", "template_control", 0)

    asst_turn = -1
    last_user_idx = max((i for i, m in enumerate(messages) if m.role == "user"), default=-1)
    for idx, msg in enumerate(messages):
        if msg.role == "system":
            continue
        txt = msg.extract_text().strip()
        if msg.role == "user":
            emit("<|user|>", "template_control", idx)
            emit(txt, "user", idx)
            emit("<|end|>", "template_control", idx)
        elif msg.role == "tool":
            emit("<|tool_response|>", "template_control", idx)
            emit(txt, "tool_response", idx)
            emit("<|end|>", "template_control", idx)
        elif msg.role == "assistant":
            asst_turn += 1
            rc = (msg.reasoning_content or "").strip()
            emit("<|assistant|>", "template_control", idx, asst_turn)
            apply_mode = eff_mode if (not strip_masked_only or msg.loss_mask is True) else "preserve"
            if apply_mode == "strip":
                pass
            elif apply_mode == "empty":
                emit("<think>\n", "template_control", idx, asst_turn)
                emit("\n</think>\n\n", "think_end", idx, asst_turn)
            elif preserve_thinking or idx > last_user_idx:
                emit("<think>\n", "template_control", idx, asst_turn)
                if rc:
                    emit(rc, "think", idx, asst_turn)
                emit("\n</think>\n\n", "think_end", idx, asst_turn)
            if txt:
                emit(txt, "content", idx, asst_turn)
            if msg.tool_calls:
                prefix = "\n" if txt else ""
                emit(prefix + "<|tool_call|>" + _tool_calls_to_json(msg) + "<|/tool_call|>", "tool_call", idx, asst_turn)
            emit("<|end|>", "turn_end", idx, asst_turn)

    if add_generation_prompt:
        if enable_thinking:
            emit("<|assistant|><think>\n", "template_control", len(messages))
        else:
            emit("<|assistant|><think>\n\n</think>\n\n", "template_control", len(messages))
    else:
        emit("<|endoftext|>", "template_control", len(messages))

    return RenderedTrajectory(text="".join(chunks), spans=spans, image_refs=[], vision_mode="placeholder")


def render_deepseek_llama_with_spans(
    messages: Sequence[Message],
    tools: Optional[Sequence[Dict[str, Any]]] = None,
    *,
    preserve_thinking: bool = True,
    history_think_mode: Optional[str] = None,
    strip_masked_only: bool = False,
    add_generation_prompt: bool = False,
    enable_thinking: bool = True,
) -> RenderedTrajectory:
    """Exact DeepSeek-R1-Distill-Llama-8B template renderer with character-level slot spans."""
    eff_mode = history_think_mode if history_think_mode is not None else ("preserve" if preserve_thinking else "strip")
    if eff_mode not in ("preserve", "empty", "strip"):
        raise ValueError(f"Unknown history_think_mode: {eff_mode!r}")
    chunks: List[str] = []
    spans: List[SlotSpan] = []
    cursor = 0

    def emit(piece: str, slot: str, msg_idx: int, asst_turn: Optional[int] = None) -> None:
        nonlocal cursor
        if not piece:
            return
        start = cursor
        chunks.append(piece)
        cursor += len(piece)
        spans.append(SlotSpan(slot, start, cursor, msg_idx, asst_turn))

    emit("<｜begin▁of▁sentence｜>", "template_control", 0)
    sys_texts = [m.extract_text().strip() for m in messages if m.role == "system" and m.extract_text().strip()]
    sys_block = "\n\n".join(sys_texts)
    if tools:
        tool_desc = "\n\nAvailable tools:\n" + json.dumps(list(tools), ensure_ascii=False)
        sys_block = (sys_block + tool_desc).strip()
    if sys_block:
        emit(sys_block, "system", 0)

    asst_turn = -1
    in_tool_outputs = False
    last_user_idx = max((i for i, m in enumerate(messages) if m.role == "user"), default=-1)
    for idx, msg in enumerate(messages):
        if msg.role == "system":
            continue
        txt = msg.extract_text().strip()
        if msg.role == "user":
            if in_tool_outputs:
                emit("<｜tool▁outputs▁end｜>", "template_control", idx)
                in_tool_outputs = False
            emit("<｜User｜>", "template_control", idx)
            emit(txt, "user", idx)
        elif msg.role == "tool":
            if not in_tool_outputs:
                emit("<｜tool▁outputs▁begin｜><｜tool▁output▁begin｜>", "template_control", idx)
                in_tool_outputs = True
            else:
                emit("\n<｜tool▁output▁begin｜>", "template_control", idx)
            emit(txt, "tool_response", idx)
            emit("<｜tool▁output▁end｜>", "template_control", idx)
        elif msg.role == "assistant":
            asst_turn += 1
            rc = (msg.reasoning_content or "").strip()
            if in_tool_outputs:
                emit("<｜tool▁outputs▁end｜>", "template_control", idx, asst_turn)
                in_tool_outputs = False
            emit("<｜Assistant｜>", "template_control", idx, asst_turn)
            apply_mode = eff_mode if (not strip_masked_only or msg.loss_mask is True) else "preserve"
            if apply_mode == "strip":
                pass
            elif apply_mode == "empty":
                emit("<think>\n", "template_control", idx, asst_turn)
                emit("\n</think>\n\n", "think_end", idx, asst_turn)
            elif preserve_thinking or idx > last_user_idx:
                emit("<think>\n", "template_control", idx, asst_turn)
                if rc:
                    emit(rc, "think", idx, asst_turn)
                emit("\n</think>\n\n", "think_end", idx, asst_turn)
            if txt:
                emit(txt, "content", idx, asst_turn)
            if msg.tool_calls:
                tc_chunks = ["<｜tool▁calls▁begin｜>"]
                for tc_i, tc in enumerate(msg.tool_calls):
                    if tc_i > 0:
                        tc_chunks.append("\n")
                    arg_json = (
                        json.dumps(tc.arguments, ensure_ascii=False)
                        if isinstance(tc.arguments, dict)
                        else str(tc.arguments)
                    )
                    tc_chunks.append(
                        f"<｜tool▁call▁begin｜>function<｜tool▁sep｜>{tc.name}\n```json\n{arg_json}\n```<｜tool▁call▁end｜>"
                    )
                tc_chunks.append("<｜tool▁calls▁end｜>")
                emit("".join(tc_chunks), "tool_call", idx, asst_turn)
            emit("<｜end▁of▁sentence｜>", "turn_end", idx, asst_turn)

    if in_tool_outputs:
        emit("<｜tool▁outputs▁end｜>", "template_control", len(messages))
    if add_generation_prompt:
        if enable_thinking:
            emit("<｜Assistant｜><think>\n", "template_control", len(messages))
        else:
            emit("<｜Assistant｜><think>\n\n</think>\n\n", "template_control", len(messages))

    return RenderedTrajectory(text="".join(chunks), spans=spans, image_refs=[], vision_mode="placeholder")


def render_family_trajectory(
    trajectory: Trajectory,
    *,
    family: str = "qwen38",
    preserve_thinking: bool = True,
    history_think_mode: Optional[str] = None,
    strip_masked_only: bool = False,
    add_generation_prompt: bool = False,
    enable_thinking: bool = True,
    reasoning_effort: str = "medium",
) -> RenderedTrajectory:
    if family == "qwen38":
        return render_qwen38_with_spans(
            trajectory.messages,
            tools=trajectory.tools,
            reasoning_effort=reasoning_effort,
            enable_thinking=enable_thinking,
            preserve_thinking=preserve_thinking,
            history_think_mode=history_think_mode,
            strip_masked_only=strip_masked_only,
            add_generation_prompt=add_generation_prompt,
            vision_mode="placeholder",
        )
    if family == "phi4":
        return render_phi4_with_spans(
            trajectory.messages,
            tools=trajectory.tools,
            preserve_thinking=preserve_thinking,
            history_think_mode=history_think_mode,
            strip_masked_only=strip_masked_only,
            add_generation_prompt=add_generation_prompt,
            enable_thinking=enable_thinking,
        )
    if family == "deepseek_llama":
        return render_deepseek_llama_with_spans(
            trajectory.messages,
            tools=trajectory.tools,
            preserve_thinking=preserve_thinking,
            history_think_mode=history_think_mode,
            strip_masked_only=strip_masked_only,
            add_generation_prompt=add_generation_prompt,
            enable_thinking=enable_thinking,
        )
    raise ValueError(f"Unknown template family: {family!r}")
