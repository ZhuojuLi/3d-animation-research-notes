"""Run one Qwen3-8B episode with a mounted LoRA, real tool observations and a live budget."""

from __future__ import annotations

import hashlib
import json
import re
import time
import urllib.error
import urllib.request
from typing import Any, Callable, Protocol

from training.thought_proj.schema import Message, ToolCall
from training.thought_proj.template import render_qwen38_with_spans


class Repository(Protocol):
    def execute_tool(self, tool_call: dict) -> tuple[str, bool]: ...
    def final_patch(self) -> str: ...


class ContextLimit(Exception):
    """The common server context limit prevents this model's next turn."""


Generation = tuple[str, int, int, str]
SYSTEM_MESSAGE = (
    "Fix the Python functional defect described by the user in the supplied repository. "
    "Use the documented repository tools to inspect files, apply an edit, and run visible tests. "
    "Call submit when your patch is ready."
)


class VLLMGenerator:
    """Use raw completions, as the experiment provides its own exact training template."""

    def __init__(self, base_url: str, model: str, seed: int = 42, *, timeout: int = 600):
        self.url = base_url.rstrip("/") + "/completions"
        self.model = model
        self.seed = seed
        self.timeout = timeout
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def __call__(self, prompt: str, max_tokens: int) -> Generation:
        payload = {
            "model": self.model,
            "prompt": prompt,
            "max_tokens": max_tokens,
            "temperature": 0.0,
            "seed": self.seed,
            "stop": ["<|im_end|>", "<|endoftext|>"],
            "add_special_tokens": False,
            "skip_special_tokens": False,
        }
        request = urllib.request.Request(
            self.url,
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
        )
        try:
            with self.opener.open(request, timeout=self.timeout) as response:
                result = json.load(response)
        except urllib.error.HTTPError as exc:
            detail = exc.read(4096).decode(errors="replace")
            if exc.code == 400 and any(
                phrase in detail.lower()
                for phrase in ("maximum context length", "max_model_len", "maximum model length")
            ):
                raise ContextLimit(detail) from exc
            raise RuntimeError(f"vLLM returned HTTP {exc.code}: {detail}") from exc
        choice = result["choices"][0]
        usage = result["usage"]
        return (
            choice["text"],
            usage["prompt_tokens"],
            usage["completion_tokens"],
            choice["finish_reason"],
        )


NAME = r"[A-Za-z_][A-Za-z0-9_]*"
CALL_TAG = re.compile(rf"<tool_call>\s*<function=({NAME})>(.*?)</function>\s*</tool_call>", re.DOTALL)
PARAM_TAG = re.compile(rf"\s*<parameter=({NAME})>(.*?)</parameter>", re.DOTALL)


def parse_turn(text: str, schemas: dict[str, dict]) -> tuple[str, ToolCall | None, str]:
    """Parse exactly one complete trained XML call and retain literal file-edit whitespace."""
    thought, close, after = text.partition("</think>")
    thought = thought.removeprefix("<think>").strip()
    if not close:
        return thought, None, "missing_think_close"
    call = CALL_TAG.fullmatch(after.strip())
    if not call:
        return thought, None, "expected_one_tool_call"
    name, body = call.groups()
    if name not in schemas:
        return thought, None, "unknown_tool"
    spec = schemas[name]["parameters"]
    args: dict[str, Any] = {}
    offset = 0
    while body[offset:].strip():
        param = PARAM_TAG.match(body, offset)
        if not param:
            return thought, None, "malformed_arguments"
        key, raw = param.groups()
        if key in args or key not in spec.get("properties", {}):
            return thought, None, "duplicate_or_unknown_argument"
        value = raw.removeprefix("\n").removesuffix("\n")
        typ = spec["properties"][key].get("type", "string")
        if typ == "array":
            try:
                value = json.loads(value)
            except ValueError:
                return thought, None, "invalid_array"
            if not isinstance(value, list):
                return thought, None, "invalid_array"
        args[key] = value
        offset = param.end()
    if not set(spec.get("required", [])) <= args.keys():
        return thought, None, "missing_argument"
    return thought, ToolCall(name=name, arguments=args), "ok"


def run_episode(
    problem_statement: str,
    history_mode: str,
    backend: Repository,
    generate: Callable[[str, int], Generation],
    *,
    tools: list[dict] | None = None,
    max_tokens: int = 8192,
    max_calls: int = 8,
    turn_tokens: int = 2048,
) -> dict:
    """Return one final patch and its trajectory. Grading runs after the rollout."""
    if history_mode not in {"strip", "preserve"}:
        raise ValueError("history_mode must be 'strip' or 'preserve'")
    if not (0 < max_tokens <= 8192 and 0 < max_calls <= 8 and 0 < turn_tokens <= 2048):
        raise ValueError("Episode limits exceed the frozen design or are non-positive")
    if tools is None:
        from live_backend import public_tools

        tools = public_tools()
    schemas = {entry["function"]["name"]: entry["function"] for entry in tools}
    messages = [
        Message(role="system", content=SYSTEM_MESSAGE),
        Message(role="user", content=problem_statement),
    ]
    traces = []
    generated = prompt_total = calls = 0
    stop = "tool_cap_reached"
    for index in range(max_calls):
        allowance = min(turn_tokens, max_tokens - generated)
        prompt = render_qwen38_with_spans(
            messages=messages,
            tools=tools,
            reasoning_effort="medium",
            enable_thinking=True,
            preserve_thinking=True,
            history_think_mode=history_mode,
            add_generation_prompt=True,
        ).text
        start = time.monotonic()
        try:
            text, prompt_count, used, finish = generate(prompt, allowance)
        except ContextLimit:
            stop = "context_limit"
            break
        if (
            type(used) is not int
            or not 0 <= used <= allowance
            or type(prompt_count) is not int
            or prompt_count <= 0
        ):
            raise RuntimeError("Completion endpoint returned inconsistent token usage")
        generated += used
        prompt_total += prompt_count
        thought, call, note = parse_turn(text, schemas)
        trace = {
            "turn_index": index,
            "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
            "prompt_tokens": prompt_count,
            "generated_tokens": used,
            "max_tokens_requested": allowance,
            "remaining_budget_after": max_tokens - generated,
            "finish_reason": finish,
            "parse_note": note,
            "strict_protocol": call is not None,
            "generation_seconds": round(time.monotonic() - start, 4),
            "completion": text,
        }
        traces.append(trace)
        if call is None:
            stop = "parse_stop:" + note
            break
        action = {"name": call.name, "arguments": call.arguments}
        obs, done = backend.execute_tool(action)
        calls += 1
        messages.append(Message(role="assistant", reasoning_content=thought, tool_calls=[call]))
        messages.append(Message(role="tool", name=call.name, content=obs))
        trace.update(tool_call=action, observation=obs)
        if done:
            stop = "submitted"
            break
        if generated == max_tokens:
            stop = "token_budget_exhausted"
            break
    patch = backend.final_patch()
    return {
        "patch": patch,
        "patch_sha256": hashlib.sha256(patch.encode()).hexdigest(),
        "patch_nonempty": bool(patch.strip()),
        "stop_reason": stop,
        "history_mode": history_mode,
        "total_generated_tokens": generated,
        "total_prompt_tokens": prompt_total,
        "tool_calls_executed": calls,
        "strict_valid_turns": calls,
        "total_turns": len(traces),
        "turns": traces,
    }
