"""CPU regression tests for the episode budget, schema gate and both history modes."""

import io
import json
import unittest
import urllib.error
from unittest.mock import Mock

from rollout import ContextLimit, VLLMGenerator, run_episode


def schema(name, fields, required=()):
    return {
        "type": "function",
        "function": {
            "name": name,
            "parameters": {"type": "object", "properties": fields, "required": list(required)},
        },
    }


TOOLS = [
    schema(
        "str_replace_editor",
        {"path": {"type": "string"}, "command": {"type": "string"}, "view_range": {"type": "array"}},
        ["path", "command"],
    ),
    schema("submit", {}),
]
VIEW = (
    "decision one\n</think>\n<tool_call>\n<function=str_replace_editor>\n"
    "<parameter=path>\nhello.py\n</parameter>\n"
    "<parameter=command>\nview\n</parameter>\n"
    "<parameter=view_range>\n[1, 4]\n</parameter>\n</function>\n</tool_call>"
)
SUBMIT = "ready\n</think>\n\n<tool_call>\n<function=submit>\n</function>\n</tool_call>"


class FakeRepository:
    def __init__(self):
        self.calls = []

    def execute_tool(self, call):
        self.calls.append(call)
        return "current file bytes", call["name"] == "submit"

    def final_patch(self):
        return "the final repository diff"


class RolloutTest(unittest.TestCase):
    def test_history_conditions_and_remaining_budget(self):
        prompts = {}
        for history in ("preserve", "strip"):
            generate = Mock(side_effect=[(VIEW, 100, 6, "stop"), (SUBMIT, 121, 4, "stop")])
            repo = FakeRepository()
            result = run_episode(
                "repair the demo", history, repo, generate, tools=TOOLS, max_tokens=10, turn_tokens=8
            )
            calls = generate.call_args_list
            self.assertEqual([c.args[1] for c in calls], [8, 4])
            self.assertTrue(calls[0].args[0].endswith("<|im_start|>assistant\n<think>\n"))
            prompts[history] = [c.args[0] for c in calls]
            self.assertIn("current file bytes", prompts[history][1])
            self.assertIn("<parameter=path>\nhello.py", prompts[history][1])
            self.assertEqual(repo.calls[0]["arguments"]["view_range"], [1, 4])
            self.assertEqual(result["total_generated_tokens"], 10)
            self.assertEqual(result["total_prompt_tokens"], 221)
            self.assertEqual(result["stop_reason"], "submitted")
            self.assertEqual(result["tool_calls_executed"], 2)
        self.assertEqual(prompts["strip"][0], prompts["preserve"][0])
        self.assertNotIn("decision one", prompts["strip"][1])
        self.assertIn("<think>\ndecision one\n</think>", prompts["preserve"][1])

    def test_stops_at_live_budget_and_tool_cap(self):
        generate = Mock(return_value=(VIEW, 25, 1, "stop"))
        for limits, expected in [
            ({"max_tokens": 1}, "token_budget_exhausted"),
            ({"max_calls": 1}, "tool_cap_reached"),
        ]:
            repo = FakeRepository()
            result = run_episode("task", "strip", repo, generate, tools=TOOLS, **limits)
            self.assertEqual(result["stop_reason"], expected)
            self.assertEqual(len(repo.calls), 1)
            self.assertEqual(result["patch"], repo.final_patch())

    def test_malformed_or_unregistered_calls_are_never_executed(self):
        invalid = [
            VIEW.replace("</think>", ""),
            SUBMIT + "stray suffix",
            VIEW.replace("str_replace_editor", "unregistered"),
            VIEW.replace("parameter=command", "parameter=path"),
            VIEW.replace("parameter=view_range", "parameter=alias"),
            VIEW.replace("[1, 4]", "not an array"),
            SUBMIT + SUBMIT,
        ]
        for text in invalid:
            with self.subTest(text=text):
                repo = FakeRepository()
                result = run_episode(
                    "task", "strip", repo, Mock(return_value=(text, 20, 10, "stop")), tools=TOOLS
                )
                self.assertTrue(result["stop_reason"].startswith("parse_stop:"))
                self.assertEqual(repo.calls, [])

    def test_context_and_usage_accounting(self):
        result = run_episode(
            "task", "strip", FakeRepository(), Mock(side_effect=ContextLimit), tools=TOOLS
        )
        self.assertEqual(result["stop_reason"], "context_limit")
        with self.assertRaises(RuntimeError):
            run_episode(
                "task",
                "strip",
                FakeRepository(),
                Mock(return_value=(VIEW, 20, 5, "stop")),
                tools=TOOLS,
                max_tokens=4,
            )

    def test_service_model_alias_and_token_usage(self):
        generator = VLLMGenerator("http://localhost:8000/v1", "adapter_s42", seed=317)
        reply = {
            "choices": [{"text": "done", "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 88, "completion_tokens": 3},
        }
        generator.opener = Mock()
        generator.opener.open.return_value = io.BytesIO(json.dumps(reply).encode())
        self.assertEqual(generator("rendered prompt", 10), ("done", 88, 3, "stop"))
        request = generator.opener.open.call_args.args[0]
        self.assertEqual(request.full_url, "http://localhost:8000/v1/completions")
        payload = json.loads(request.data)
        self.assertEqual(payload["model"], "adapter_s42")
        self.assertEqual(payload["seed"], 317)
        self.assertEqual(payload["max_tokens"], 10)
        generator.opener.open.side_effect = urllib.error.HTTPError(
            request.full_url, 400, "Bad Request", {}, io.BytesIO(b"maximum context length")
        )
        with self.assertRaises(ContextLimit):
            generator("rendered prompt", 10)


if __name__ == "__main__":
    unittest.main()
