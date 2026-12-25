"""The two safe tools the agent can use. Each takes a string and returns a string."""
import ast
import operator
from pathlib import Path

NOTES = (Path(__file__).parent / "notes").resolve()

OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.USub: operator.neg,
}


def calculator(expression):
    """Work out + - * / and brackets. Anything else is refused, so it can never run code."""

    def solve(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
            return OPERATORS[type(node.op)](solve(node.left), solve(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in OPERATORS:
            return OPERATORS[type(node.op)](solve(node.operand))
        raise ValueError("only numbers, + - * / and brackets are allowed")

    if len(expression) > 200:
        raise ValueError("expression is too long")
    return str(solve(ast.parse(expression.strip(), mode="eval").body))


def read_note(name):
    """Read one file from the notes folder. Paths that lead outside it are refused."""
    path = (NOTES / name).resolve()
    if not path.is_relative_to(NOTES):
        raise ValueError("only files inside the notes folder can be read")
    return path.read_text(encoding="utf-8")


TOOLS = {"calculator": calculator, "read_note": read_note}
