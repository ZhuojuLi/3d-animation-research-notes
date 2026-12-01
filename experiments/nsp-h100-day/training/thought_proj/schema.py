"""Canonical trajectory data schema, JSONL I/O, and byte-exact action-anchor integrity checks."""

from __future__ import annotations

import copy
import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union


ContentType = Union[str, List[Dict[str, Any]], None]


def canonical_json(obj: Any) -> str:
    """Deterministic UTF-8 JSON representation for hashing."""
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@dataclass
class ToolCall:
    """Normalized function/tool call inside an assistant turn."""

    name: str
    arguments: Union[Dict[str, Any], str] = field(default_factory=dict)
    id: Optional[str] = None
    type: str = "function"

    @classmethod
    def from_dict(cls, raw: Dict[str, Any]) -> "ToolCall":
        if "function" in raw and isinstance(raw["function"], dict):
            fn = raw["function"]
            name = fn.get("name", "")
            args = fn.get("arguments", {})
        else:
            name = raw.get("name", "")
            args = raw.get("arguments", {})
        if isinstance(args, str):
            stripped = args.strip()
            if stripped.startswith("{") and stripped.endswith("}"):
                try:
                    parsed = json.loads(stripped)
                    if isinstance(parsed, dict):
                        args = parsed
                except json.JSONDecodeError:
                    pass
        return cls(
            name=name,
            arguments=args,
            id=raw.get("id"),
            type=raw.get("type", "function"),
        )

    def to_dict(self) -> Dict[str, Any]:
        out: Dict[str, Any] = {
            "type": self.type,
            "function": {
                "name": self.name,
                "arguments": self.arguments,
            },
        }
        if self.id is not None:
            out["id"] = self.id
        return out


@dataclass
class Message:
    """A single chat/agent message supporting multimodal content, thinking, and tool calls."""

    role: str
    content: ContentType = ""
    reasoning_content: Optional[str] = None
    tool_calls: List[ToolCall] = field(default_factory=list)
    tool_call_id: Optional[str] = None
    name: Optional[str] = None
    loss_mask: Optional[bool] = None  # True = masked out (HF 3DCodeFactory convention)
    metadata: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, raw: Dict[str, Any]) -> "Message":
        tcs = [ToolCall.from_dict(tc) for tc in (raw.get("tool_calls") or [])]
        return cls(
            role=raw["role"],
            content=raw.get("content", ""),
            reasoning_content=raw.get("reasoning_content"),
            tool_calls=tcs,
            tool_call_id=raw.get("tool_call_id"),
            name=raw.get("name"),
            loss_mask=raw.get("loss_mask"),
            metadata=dict(raw.get("metadata") or {}),
        )

    def to_dict(self) -> Dict[str, Any]:
        out: Dict[str, Any] = {"role": self.role, "content": self.content}
        if self.reasoning_content is not None:
            out["reasoning_content"] = self.reasoning_content
        if self.tool_calls:
            out["tool_calls"] = [tc.to_dict() for tc in self.tool_calls]
        if self.tool_call_id is not None:
            out["tool_call_id"] = self.tool_call_id
        if self.name is not None:
            out["name"] = self.name
        if self.loss_mask is not None:
            out["loss_mask"] = self.loss_mask
        if self.metadata:
            out["metadata"] = self.metadata
        return out

    def clone(self) -> "Message":
        return copy.deepcopy(self)

    def has_images(self) -> bool:
        if isinstance(self.content, list):
            for item in self.content:
                if isinstance(item, dict) and (
                    "image" in item
                    or "image_url" in item
                    or item.get("type") == "image"
                ):
                    return True
        return False

    def extract_text(self) -> str:
        if self.content is None:
            return ""
        if isinstance(self.content, str):
            return self.content
        if isinstance(self.content, list):
            parts: List[str] = []
            for item in self.content:
                if isinstance(item, dict):
                    if "text" in item and isinstance(item["text"], str):
                        parts.append(item["text"])
                    elif (
                        "image" in item
                        or "image_url" in item
                        or item.get("type") == "image"
                    ):
                        parts.append("<image>")
            return "\n".join(parts)
        return str(self.content)

    def extract_images(self) -> List[Dict[str, Any]]:
        imgs: List[Dict[str, Any]] = []
        if isinstance(self.content, list):
            for item in self.content:
                if isinstance(item, dict) and (
                    "image" in item
                    or "image_url" in item
                    or item.get("type") == "image"
                ):
                    imgs.append(copy.deepcopy(item))
        return imgs


@dataclass(frozen=True)
class SlotSpan:
    """Character-level span inside a rendered prompt mapping to a semantic slot."""

    slot: str  # system | user | tool_response | think | content | tool_call | template_control | vision_pad
    char_start: int
    char_end: int
    message_index: int
    assistant_turn_index: Optional[int] = None  # 0-based index across assistant messages


@dataclass(frozen=True)
class ActionAnchorDigest:
    """Cryptographic fingerprint of every non-thinking field that must remain byte-identical."""

    tools_sha256: str
    images_sha256: str
    non_assistant_messages_sha256: str
    assistant_content_sha256: str
    assistant_tool_calls_sha256: str

    def to_dict(self) -> Dict[str, str]:
        return {
            "tools_sha256": self.tools_sha256,
            "images_sha256": self.images_sha256,
            "non_assistant_messages_sha256": self.non_assistant_messages_sha256,
            "assistant_content_sha256": self.assistant_content_sha256,
            "assistant_tool_calls_sha256": self.assistant_tool_calls_sha256,
        }


@dataclass
class Trajectory:
    """Unified single-turn or multi-turn multimodal agent trajectory."""

    id: str
    messages: List[Message]
    tools: List[Dict[str, Any]] = field(default_factory=list)
    images: List[str] = field(default_factory=list)
    domain: str = "unknown"  # threejs | cadquery | code | math
    mode: str = "react"  # oneshot | react
    teacher: str = "unknown"
    metadata: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, raw: Dict[str, Any]) -> "Trajectory":
        msgs = [Message.from_dict(m) for m in raw.get("messages", [])]
        tools = raw.get("tools", [])
        if isinstance(tools, str):
            try:
                parsed = json.loads(tools)
                tools = parsed if isinstance(parsed, list) else []
            except json.JSONDecodeError:
                tools = []
        mode = raw.get("mode")
        if not mode:
            asst_count = sum(1 for m in msgs if m.role == "assistant")
            has_tools = bool(tools) or any(m.tool_calls for m in msgs)
            mode = "react" if (asst_count > 1 or has_tools) else "oneshot"
        return cls(
            id=str(raw.get("id", raw.get("case_id", "unnamed"))),
            messages=msgs,
            tools=tools,
            images=list(raw.get("images") or []),
            domain=str(raw.get("domain", raw.get("metadata", {}).get("domain", "unknown"))),
            mode=mode,
            teacher=str(raw.get("teacher", raw.get("metadata", {}).get("teacher", "unknown"))),
            metadata=dict(raw.get("metadata") or {}),
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "domain": self.domain,
            "mode": self.mode,
            "teacher": self.teacher,
            "tools": self.tools,
            "images": self.images,
            "messages": [m.to_dict() for m in self.messages],
            "metadata": self.metadata,
        }

    def clone(self) -> "Trajectory":
        return copy.deepcopy(self)

    def assistant_message_indices(self) -> List[int]:
        return [i for i, m in enumerate(self.messages) if m.role == "assistant"]

    def count_images(self) -> int:
        inline = sum(len(m.extract_images()) for m in self.messages)
        return max(inline, len(self.images))

    def action_anchor_digest(self) -> ActionAnchorDigest:
        """Compute byte-exact SHA-256 digests of all immutable non-thinking fields."""
        non_asst = [
            (idx, m.to_dict())
            for idx, m in enumerate(self.messages)
            if m.role != "assistant"
        ]
        asst_contents = [
            (idx, m.content)
            for idx, m in enumerate(self.messages)
            if m.role == "assistant"
        ]
        asst_tool_calls = [
            (idx, [tc.to_dict() for tc in m.tool_calls])
            for idx, m in enumerate(self.messages)
            if m.role == "assistant"
        ]
        return ActionAnchorDigest(
            tools_sha256=sha256_text(canonical_json(self.tools)),
            images_sha256=sha256_text(canonical_json(self.images)),
            non_assistant_messages_sha256=sha256_text(canonical_json(non_asst)),
            assistant_content_sha256=sha256_text(canonical_json(asst_contents)),
            assistant_tool_calls_sha256=sha256_text(canonical_json(asst_tool_calls)),
        )

    def verify_action_anchor_preserved(
        self, other: "Trajectory"
    ) -> Tuple[bool, List[str]]:
        """Assert that `other` preserved every action/tool/observation/image byte-for-byte."""
        d1 = self.action_anchor_digest().to_dict()
        d2 = other.action_anchor_digest().to_dict()
        mismatches = [k for k in d1 if d1[k] != d2[k]]
        if len(self.messages) != len(other.messages):
            mismatches.append("message_count")
        return (len(mismatches) == 0), mismatches


def load_trajectories(path: Union[str, Path]) -> List[Trajectory]:
    p = Path(path)
    trajectories: List[Trajectory] = []
    with p.open("r", encoding="utf-8") as fh:
        for line_no, raw_line in enumerate(fh, start=1):
            line = raw_line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON at {p}:{line_no}: {exc}") from exc
            trajectories.append(Trajectory.from_dict(obj))
    return trajectories


def save_trajectories(trajectories: Sequence[Trajectory], path: Union[str, Path]) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8") as fh:
        for traj in trajectories:
            fh.write(json.dumps(traj.to_dict(), ensure_ascii=False) + "\n")
