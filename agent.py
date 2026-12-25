"""tiny-agent: a small agent loop built as a LangGraph graph.

START -> model -> should_continue? -> "end" -> END
           ^            |
           |         "tools"
           +--- tools <-+
"""
import json
import operator
import subprocess
import sys
import tempfile
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph

from tools import TOOLS

SYSTEM_PROMPT = """You are a small agent. Reply with exactly one JSON object and nothing else.
To use a tool: {"tool": "calculator", "input": "4 * 350"}
           or: {"tool": "read_note", "input": "menu.txt"}
To finish:     {"answer": "your final answer"}
Use one tool at a time. Use the calculator for all arithmetic. The only note is menu.txt."""


class State(TypedDict):
    """What the graph remembers while it runs."""

    messages: Annotated[list, operator.add]  # new messages are added to the list, not replaced
    action: dict  # the model's latest decision: a tool request or an answer
    steps: int  # how many times the tools node has run
    max_steps: int  # the step limit


def should_continue(state):
    """Decide where the graph goes after the model has replied.

    Return the string "end" or the string "tools".

    What you can use:
      state["action"]     a dict: {"answer": "..."} when the model is finished,
                          or {"tool": "...", "input": "..."} when it wants a tool
      state["steps"]      how many tool steps have already run
      state["max_steps"]  the most tool steps allowed

    There are two different reasons to end. In every other case, run the tools.
    """
    if "answer" in state["action"]:
        return "end"  # the model has finished
    if state["steps"] >= state["max_steps"]:
        return "end"  # the step limit is reached
    return "tools"


def parse_action(reply):
    """Turn the model's text into a dict. Unreadable replies become a request for no tool."""
    try:
        action = json.loads(reply[reply.index("{") : reply.rindex("}") + 1])
    except ValueError:
        return {"tool": None, "input": ""}
    return action


def run_tool(state):
    """The tools node: run the requested tool and send the result, or the error, back."""
    name = state["action"].get("tool")
    try:
        if name not in TOOLS:
            raise ValueError(f"reply with JSON using one of these tools: {', '.join(TOOLS)}")
        result = "Result: " + TOOLS[name](str(state["action"].get("input", "")))
    except (ValueError, SyntaxError, ArithmeticError, OSError) as error:
        result = f"Error: {error}"
    return {"messages": [{"role": "tool", "content": result}], "steps": state["steps"] + 1}


def ask_claude(messages):
    """The real model: runs `claude -p` with its own tools off, using your Claude Code login."""
    prompt = "\n".join(f"{m['role']}: {m['content']}" for m in messages)
    command = ["claude", "-p", "--tools", "", "--strict-mcp-config", "--no-session-persistence",
               "--system-prompt", SYSTEM_PROMPT]
    # An empty folder keeps this project's own instructions out of the prompt.
    with tempfile.TemporaryDirectory() as folder:
        done = subprocess.run(command, input=prompt, capture_output=True, text=True,
                              encoding="utf-8", cwd=folder, timeout=120)
    if done.returncode != 0:
        raise RuntimeError(f"claude failed: {done.stderr or done.stdout}")
    return done.stdout


def build_graph(model):
    """Connect the nodes. `model` is any function that takes messages and returns text."""

    def call_model(state):
        reply = model(state["messages"])
        return {"messages": [{"role": "assistant", "content": reply}],
                "action": parse_action(reply)}

    graph = StateGraph(State)
    graph.add_node("model", call_model)
    graph.add_node("tools", run_tool)
    graph.add_edge(START, "model")
    graph.add_conditional_edges("model", should_continue, {"tools": "tools", "end": END})
    graph.add_edge("tools", "model")
    return graph.compile()


def run_agent(question, model=ask_claude, max_steps=5, verbose=False):
    """Run the graph until it ends, then return the answer."""
    start = {"messages": [{"role": "user", "content": question}],
             "action": {}, "steps": 0, "max_steps": max_steps}
    # recursion_limit is LangGraph's own emergency brake, set above our step limit.
    final = build_graph(model).invoke(start, {"recursion_limit": 2 * max_steps + 10})
    if verbose:
        for message in final["messages"]:
            print(f"[{message['role']}] {message['content'].strip()}")
    if "answer" in final["action"]:
        return str(final["action"]["answer"])
    return f"Stopped: reached the step limit of {max_steps} without an answer."


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # so Windows prints symbols such as × correctly
    question = " ".join(sys.argv[1:]) or "What will pasta cost for 4 people? Check the menu."
    print("\nAnswer:", run_agent(question, verbose=True))
