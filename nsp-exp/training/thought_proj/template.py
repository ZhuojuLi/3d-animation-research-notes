"""Exact Qwen3.8 chat template renderer with character-level semantic slot tracking.

Matches `the project reference chat_template.jinja` character-for-character
while tracking exact `[char_start, char_end)` spans for:
- `system`
- `user`
- `tool_response`
- `think`           (inside `<think>\n...\n</think>`)
- `content`         (assistant visible response / code)
- `tool_call`       (`<tool_call>...</tool_call>`)
- `vision_pad`      (`<|vision_start|><|image_pad|><|vision_end|>`)
- `template_control`
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .schema import ContentType, Message, SlotSpan, Trajectory

XHIGH_INSTRUCTION = (
    "Reasoning effort is set to xhigh. Please think carefully through the task, "
    "validate key assumptions, consider plausible alternatives, and prioritize "
    "correctness, consistency, and clarity in the final answer."
)
LOW_INSTRUCTION = (
    "Reasoning effort is set to low. Keep your thinking brief and focused, "
    "moving directly to the conclusion without unnecessary elaboration."
)
TOOL_PROTOCOL_SUFFIX = (
    "\n\nIf you choose to call a function ONLY reply in the following format with NO suffix:\n\n"
    "<tool_call>\n"
    "<function=example_function_name>\n"
    "<parameter=example_parameter_1>\n"
    "value_1\n"
    "</parameter>\n"
    "<parameter=example_parameter_2>\n"
    "This is the value for the second parameter\n"
    "that can span\n"
    "multiple lines\n"
    "</parameter>\n"
    "</function>\n"
    "</tool_call>\n\n"
    "<IMPORTANT>\n"
    "Reminder:\n"
    "- Function calls MUST follow the specified format: an inner <function=...></function> "
    "block must be nested within <tool_call></tool_call> XML tags\n"
    "- Required parameters MUST be specified\n"
    "- You may provide optional reasoning for your function call in natural language BEFORE "
    "the function call, but NOT after\n"
    "- If there is no function call available, answer the question like normal with your "
    "current knowledge and do not tell the user about function calls\n"
    "</IMPORTANT>"
)


@dataclass
class RenderedTrajectory:
    """Rendered Qwen3.8 prompt text together with exact slot spans and extracted image refs."""

    text: str
    spans: List[SlotSpan]
    image_refs: List[Dict[str, Any]]
    vision_mode: str


def _jinja_tojson(obj: Any, sort_keys: bool = False) -> str:
    """Match HuggingFace/vLLM Jinja2 `| tojson` (or vanilla Jinja2 when `sort_keys=True`)."""
    return json.dumps(obj, ensure_ascii=False, sort_keys=sort_keys, separators=(", ", ": "))


def _resolve_reasoning_instructions(
    enable_thinking: bool,
    reasoning_effort: str,
    compat_high: bool = True,
) -> str:
    if not enable_thinking:
        return ""
    eff = reasoning_effort
    if eff == "high" and compat_high:
        eff = "xhigh"
    if eff not in ("xhigh", "medium", "low"):
        raise ValueError(
            f"Unexpected reasoning effort {reasoning_effort!r}. "
            "Supported types are xhigh (default), medium, and low."
        )
    if eff == "xhigh":
        return XHIGH_INSTRUCTION
    if eff == "low":
        return LOW_INSTRUCTION
    return ""


def _render_content_string(
    content: ContentType,
    image_counter: List[int],
    video_counter: List[int],
    do_vision_count: bool,
    is_system_content: bool = False,
    add_vision_id: bool = False,
    vision_mode: str = "grounded",
    collected_images: Optional[List[Dict[str, Any]]] = None,
) -> str:
    if isinstance(content, str):
        return content
    if content is None:
        return ""
    if isinstance(content, list):
        parts: List[str] = []
        for item in content:
            if not isinstance(item, dict):
                raise ValueError(f"Unexpected item in content list: {item!r}")
            if "image" in item or "image_url" in item or item.get("type") == "image":
                if is_system_content:
                    raise ValueError("System message cannot contain images.")
                if do_vision_count:
                    image_counter[0] += 1
                    if collected_images is not None:
                        collected_images.append(item)
                prefix = f"Picture {image_counter[0]}: " if add_vision_id else ""
                if vision_mode == "placeholder":
                    parts.append(f"{prefix}[IMAGE_{image_counter[0]}]")
                else:
                    parts.append(f"{prefix}<|vision_start|><|image_pad|><|vision_end|>")
            elif "video" in item or item.get("type") == "video":
                if is_system_content:
                    raise ValueError("System message cannot contain videos.")
                if do_vision_count:
                    video_counter[0] += 1
                prefix = f"Video {video_counter[0]}: " if add_vision_id else ""
                parts.append(f"{prefix}<|vision_start|><|video_pad|><|vision_end|>")
            elif "text" in item:
                parts.append(str(item["text"]))
            else:
                raise ValueError(f"Unexpected item type in content: {item!r}")
        return "".join(parts)
    raise ValueError(f"Unexpected content type: {type(content)}")


def _find_last_query_index(messages: Sequence[Message]) -> int:
    multi_step_tool = True
    last_query_index = len(messages) - 1
    for idx in range(len(messages) - 1, -1, -1):
        msg = messages[idx]
        if multi_step_tool and msg.role == "user":
            rendered = _render_content_string(
                msg.content, [0], [0], do_vision_count=False
            ).strip()
            if not (
                rendered.startswith("<tool_response>")
                and rendered.endswith("</tool_response>")
            ):
                multi_step_tool = False
                last_query_index = idx
    if multi_step_tool:
        raise ValueError("No user query found in messages.")
    return last_query_index


def render_qwen38_with_spans(
    messages: Sequence[Message],
    tools: Optional[Sequence[Dict[str, Any]]] = None,
    *,
    reasoning_effort: str = "medium",
    enable_thinking: bool = True,
    preserve_thinking: bool = True,
    strip_history_thinking: bool = False,
    history_think_mode: Optional[str] = None,
    strip_masked_only: bool = False,
    add_generation_prompt: bool = False,
    add_vision_id: bool = False,
    compat_high: bool = True,
    vision_mode: str = "grounded",
    sort_tool_keys: bool = False,
) -> RenderedTrajectory:
    """Render messages exactly like Qwen3.8 chat_template.jinja and return semantic spans.

    Args:
        history_think_mode:
            Optional explicit mode for assistant thinking blocks:
            - "preserve": retain `<think>\\n{rc}\\n</think>\\n\\n` (default unless `strip_history_thinking=True`)
            - "empty": keep `<think>\\n\\n</think>\\n\\n` boundary tags while emptying historical thought text
            - "strip": omit `<think>...</think>` boundary tags and thought text completely
            When `strip_masked_only=True`, `"empty"` / `"strip"` apply ONLY to assistant messages
            with `msg.loss_mask is True` (for turn-separated history-augmentation training).
        vision_mode:
            - "grounded": emits exact `<|vision_start|><|image_pad|><|vision_end|>` tokens
              and collects image payloads for multimodal model forward passes.
            - "placeholder": ablation mode replacing images with `[IMAGE_k]` text placeholders.
    """
    if not messages:
        raise ValueError("No messages provided.")
    if vision_mode not in ("grounded", "placeholder"):
        raise ValueError(f"Unknown vision_mode: {vision_mode!r}")
    eff_mode = history_think_mode if history_think_mode is not None else ("strip" if strip_history_thinking else "preserve")
    if eff_mode not in ("preserve", "empty", "strip"):
        raise ValueError(f"Unknown history_think_mode: {eff_mode!r}")

    chunks: List[str] = []
    spans: List[SlotSpan] = []
    cursor = 0
    image_refs: List[Dict[str, Any]] = []

    def emit(
        piece: str,
        slot: str,
        msg_idx: int,
        asst_turn: Optional[int] = None,
    ) -> None:
        nonlocal cursor
        if not piece:
            return
        start = cursor
        chunks.append(piece)
        cursor += len(piece)
        spans.append(SlotSpan(slot, start, cursor, msg_idx, asst_turn))

    reasoning_instructions = _resolve_reasoning_instructions(
        enable_thinking=enable_thinking,
        reasoning_effort=reasoning_effort,
        compat_high=compat_high,
    )

    # 1. System + Tools header
    if tools:
        emit("<|im_start|>system\n", "template_control", 0)
        header_parts: List[str] = []
        if reasoning_instructions:
            header_parts.append(reasoning_instructions + "\n\n")
        header_parts.append("# Tools\n\nYou have access to the following functions:\n\n<tools>")
        for tool in tools:
            header_parts.append("\n" + _jinja_tojson(tool, sort_keys=sort_tool_keys))
        header_parts.append("\n</tools>")
        header_parts.append(TOOL_PROTOCOL_SUFFIX)
        if messages[0].role == "system":
            sys_content = _render_content_string(
                messages[0].content, [0], [0], do_vision_count=False, is_system_content=True
            ).strip()
            if sys_content:
                header_parts.append("\n\n" + sys_content)
        emit("".join(header_parts), "system", 0)
        emit("<|im_end|>\n", "template_control", 0)
    else:
        if messages[0].role == "system":
            sys_content = _render_content_string(
                messages[0].content, [0], [0], do_vision_count=False, is_system_content=True
            ).strip()
            if sys_content:
                emit("<|im_start|>system\n", "template_control", 0)
                prefix = (reasoning_instructions + "\n\n") if reasoning_instructions else ""
                emit(prefix + sys_content, "system", 0)
                emit("<|im_end|>\n", "template_control", 0)
            elif reasoning_instructions:
                emit("<|im_start|>system\n", "template_control", 0)
                emit(reasoning_instructions, "system", 0)
                emit("<|im_end|>\n", "template_control", 0)
        elif reasoning_instructions:
            emit("<|im_start|>system\n", "template_control", 0)
            emit(reasoning_instructions, "system", 0)
            emit("<|im_end|>\n", "template_control", 0)

    # 2. Find last non-tool-response user query
    last_query_index = _find_last_query_index(messages)

    # 3. Main message loop
    image_counter = [0]
    video_counter = [0]
    asst_turn = -1

    for idx, msg in enumerate(messages):
        content_str = _render_content_string(
            msg.content,
            image_counter,
            video_counter,
            do_vision_count=True,
            is_system_content=False,
            add_vision_id=add_vision_id,
            vision_mode=vision_mode,
            collected_images=image_refs,
        ).strip()

        if msg.role == "system":
            if idx != 0:
                raise ValueError("System message must be at the beginning.")
        elif msg.role == "user":
            emit("<|im_start|>user\n", "template_control", idx)
            emit(content_str, "user", idx)
            emit("<|im_end|>\n", "template_control", idx)
        elif msg.role == "assistant":
            asst_turn += 1
            rc = msg.reasoning_content.strip() if isinstance(msg.reasoning_content, str) else ""
            apply_mode = eff_mode if (not strip_masked_only or msg.loss_mask is True) else "preserve"
            if apply_mode == "strip":
                emit("<|im_start|>assistant\n", "template_control", idx, asst_turn)
                if content_str:
                    emit(content_str, "content", idx, asst_turn)
            elif apply_mode == "empty":
                emit("<|im_start|>assistant\n<think>\n", "template_control", idx, asst_turn)
                emit("\n</think>\n\n", "think_end", idx, asst_turn)
                if content_str:
                    emit(content_str, "content", idx, asst_turn)
            elif preserve_thinking or idx > last_query_index:
                emit("<|im_start|>assistant\n<think>\n", "template_control", idx, asst_turn)
                if rc:
                    emit(rc, "think", idx, asst_turn)
                emit("\n</think>\n\n", "think_end", idx, asst_turn)
                if content_str:
                    emit(content_str, "content", idx, asst_turn)
            else:
                emit("<|im_start|>assistant\n", "template_control", idx, asst_turn)
                if content_str:
                    emit(content_str, "content", idx, asst_turn)

            if msg.tool_calls:
                for tc_idx, tc in enumerate(msg.tool_calls):
                    tc_parts: List[str] = []
                    if tc_idx == 0:
                        if content_str:
                            tc_parts.append(f"\n\n<tool_call>\n<function={tc.name}>\n")
                        else:
                            tc_parts.append(f"<tool_call>\n<function={tc.name}>\n")
                    else:
                        tc_parts.append(f"\n<tool_call>\n<function={tc.name}>\n")

                    if tc.arguments not in ("", None):
                        if isinstance(tc.arguments, dict):
                            for arg_name, arg_val in tc.arguments.items():
                                tc_parts.append(f"<parameter={arg_name}>\n")
                                val_str = (
                                    arg_val
                                    if isinstance(arg_val, str)
                                    else _jinja_tojson(arg_val, sort_keys=sort_tool_keys)
                                )
                                tc_parts.append(f"{val_str}\n</parameter>\n")
                        else:
                            tc_parts.append(f"{tc.arguments}\n")
                    tc_parts.append("</function>\n</tool_call>")
                    emit("".join(tc_parts), "tool_call", idx, asst_turn)

            emit("<|im_end|>\n", "turn_end", idx, asst_turn)
        elif msg.role == "tool":
            prev_role = messages[idx - 1].role if idx > 0 else None
            next_role = messages[idx + 1].role if idx + 1 < len(messages) else None
            if prev_role is not None and prev_role != "tool":
                emit("<|im_start|>user", "template_control", idx)
            emit("\n<tool_response>\n", "template_control", idx)
            emit(content_str, "tool_response", idx)
            emit("\n</tool_response>", "template_control", idx)
            if next_role is None or next_role != "tool":
                emit("<|im_end|>\n", "template_control", idx)
        else:
            raise ValueError(f"Unexpected message role: {msg.role!r}")

    if add_generation_prompt:
        if not enable_thinking:
            emit("<|im_start|>assistant\n<think>\n\n</think>\n\n", "template_control", len(messages))
        else:
            emit("<|im_start|>assistant\n<think>\n", "template_control", len(messages))

    return RenderedTrajectory(
        text="".join(chunks),
        spans=spans,
        image_refs=image_refs,
        vision_mode=vision_mode,
    )


def render_trajectory(
    trajectory: Trajectory,
    *,
    reasoning_effort: str = "medium",
    preserve_thinking: bool = True,
    vision_mode: str = "grounded",
    compat_high: bool = True,
    sort_tool_keys: bool = False,
) -> RenderedTrajectory:
    """Convenience wrapper rendering a Trajectory with Qwen3.8 official template semantics."""
    return render_qwen38_with_spans(
        messages=trajectory.messages,
        tools=trajectory.tools,
        reasoning_effort=reasoning_effort,
        enable_thinking=True,
        preserve_thinking=preserve_thinking,
        add_generation_prompt=False,
        compat_high=compat_high,
        vision_mode=vision_mode,
        sort_tool_keys=sort_tool_keys,
    )


def sanitize_mid_conversation_system_messages(trajectory: Trajectory) -> Tuple[Trajectory, int]:
    """Fix 3DCodeFactory-style mid-conversation `role='system'` messages by merging/converting.

    Qwen3.8 official template raises `System message must be at the beginning.` if any
    non-initial system message exists. This helper moves/converts non-initial system notices
    safely into user notices without touching assistant actions.
    """
    cleaned = trajectory.clone()
    converted = 0
    for idx, msg in enumerate(cleaned.messages):
        if idx > 0 and msg.role == "system":
            msg.role = "user"
            msg.metadata["converted_from_mid_system"] = True
            converted += 1
    return cleaned, converted
