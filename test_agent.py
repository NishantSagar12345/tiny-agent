"""Tests for tiny-agent. They use a fake model, so they are free and repeatable."""
import json
import unittest

from agent import run_agent, should_continue
from tools import calculator, read_note


class FakeModel:
    """Gives scripted replies in order, then repeats the last one forever."""

    def __init__(self, *replies):
        self.replies = [r if isinstance(r, str) else json.dumps(r) for r in replies]
        self.calls = 0
        self.seen = []

    def __call__(self, messages):
        self.calls += 1
        if self.calls > 10:
            raise AssertionError("The loop did not stop: the model was called over 10 times")
        self.seen = list(messages)
        return self.replies[min(self.calls, len(self.replies)) - 1]


class ToolTests(unittest.TestCase):
    def test_calculator_does_arithmetic(self):
        self.assertEqual(calculator("4 * 350"), "1400")
        self.assertEqual(calculator("-(2 + 3) / 2"), "-2.5")

    def test_calculator_refuses_code(self):
        with self.assertRaises(ValueError):
            calculator("__import__('os').getcwd()")

    def test_read_note(self):
        self.assertIn("Pasta: 350", read_note("menu.txt"))

    def test_read_note_stays_inside_notes_folder(self):
        with self.assertRaises(ValueError):
            read_note("../requirements.txt")


class ShouldContinueTests(unittest.TestCase):
    TOOL = {"tool": "calculator", "input": "1 + 1"}
    ANSWER = {"answer": "2"}

    def check(self, action, steps, expected):
        state = {"messages": [], "action": action, "steps": steps, "max_steps": 3}
        self.assertEqual(should_continue(state), expected)

    def test_ends_when_model_answers(self):
        self.check(self.ANSWER, 0, "end")

    def test_runs_tools_when_model_wants_one(self):
        self.check(self.TOOL, 0, "tools")
        self.check(self.TOOL, 2, "tools")

    def test_ends_at_step_limit(self):
        self.check(self.TOOL, 3, "end")


class GraphTests(unittest.TestCase):
    def test_uses_tool_then_answers(self):
        model = FakeModel({"tool": "calculator", "input": "4 * 350"}, {"answer": "1400 rupees"})
        self.assertEqual(run_agent("Dinner for 4?", model), "1400 rupees")
        self.assertIn("1400", model.seen[-1]["content"])

    def test_model_that_never_finishes_is_stopped(self):
        model = FakeModel({"tool": "calculator", "input": "1 + 1"})
        self.assertIn("step limit", run_agent("Loop forever", model, max_steps=3))
        self.assertEqual(model.calls, 4)

    def test_errors_go_back_to_the_model(self):
        for bad in ({"tool": "delete_everything", "input": ""}, "not json",
                    {"tool": "calculator", "input": "1 / 0"}):
            with self.subTest(bad=bad):
                model = FakeModel(bad, {"answer": "ok"})
                self.assertEqual(run_agent("Try", model), "ok")
                self.assertIn("Error", model.seen[-1]["content"])


if __name__ == "__main__":
    unittest.main()
