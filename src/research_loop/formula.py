"""What a law says at one setting, from its formula and constants as the ledger has them.

A formula is a sum, product or power of numbers, constants by name, x, and a few functions. It is
read as that and nothing else: a ledger may come from somewhere else, and nothing in it is run as
code."""

from __future__ import annotations

import ast
import math
import operator
import random
from collections.abc import Sequence
from functools import cache
from itertools import permutations


def _exp(v: float) -> float:
    """e to the v: infinite where that is more than a number holds, as in the lower part of a steep
    step, 1/(1 + exp(-k*(x - m)))."""
    return math.exp(v) if v < 709.0 else math.inf


FUNCTIONS = {
    "exp": _exp, "log": math.log, "sqrt": math.sqrt, "sin": math.sin, "cos": math.cos,
    "tan": math.tan, "tanh": math.tanh, "abs": abs,
}  # fmt: skip
OPERATORS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
    ast.Pow: operator.pow, ast.USub: operator.neg, ast.UAdd: operator.pos,
}  # fmt: skip


def evaluate(formula: str, constants: dict, x: float) -> float | None:
    """The formula at x; None where it gives no number, or is not one that can be read."""
    known = {"x": x, "pi": math.pi, **constants}

    def value(node: ast.AST) -> float:
        if isinstance(node, ast.Constant) and isinstance(node.value, int | float):
            return float(node.value)
        if isinstance(node, ast.Name):
            return float(known[node.id])
        if isinstance(node, ast.BinOp):
            return OPERATORS[type(node.op)](value(node.left), value(node.right))
        if isinstance(node, ast.UnaryOp):
            return OPERATORS[type(node.op)](value(node.operand))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and len(node.args) == 1:
            return FUNCTIONS[node.func.id](value(node.args[0]))
        raise ValueError(f"not a part of a formula: {ast.dump(node)}")

    try:
        out = value(ast.parse(formula, mode="eval").body)
    except (ArithmeticError, KeyError, SyntaxError, TypeError, ValueError):
        return None
    return out if isinstance(out, float) and math.isfinite(out) else None


@cache
def exchanges(formula: str, constants: tuple[str, ...]) -> list[dict[str, str]]:
    """The ways in which the constants of a law can change places and leave it the same: with each,
    which one stands where another stood. Two steps in one law can, c + a/(1 + exp(-k*(x - m))) +
    b/(1 + exp(-k*(x - n))), and which of the two a fit calls the first is an accident."""
    there = _where_all_count(formula, constants)

    def same(way: dict[str, str]) -> bool:
        for values, x, y in there:
            other = evaluate(formula, {c: values[way[c]] for c in constants}, x)
            if other is None or abs(other - y) > 1e-9 * abs(y):
                return False
        return True

    ways = (dict(zip(constants, p, strict=True)) for p in permutations(constants) if there)
    return [w for w in ways if any(a != b for a, b in w.items()) and same(w)]


def _where_all_count(
    formula: str, constants: Sequence[str], places: int = 4, tries: int = 4000
) -> list[tuple[dict[str, float], float, float]]:  # fmt: skip
    """Constants and an x drawn by chance, with y, where each of the constants moves y; [] where no
    such place is found. The draws go further and further afield: with constants near 1,
    c + a*exp(-e/(8.617e-5*x)) is c, whatever a and e are."""
    draw, out = random.Random(1), []
    for n in range(tries):
        far = 8 * n / tries  # powers of ten, either way
        some = [draw.uniform(0.5, 2) * 10 ** draw.uniform(-far, far) for _ in (*constants, "x")]
        values, x = dict(zip(constants, some, strict=False)), some[-1]
        y = evaluate(formula, values, x)
        if y is None:
            continue
        moved = (evaluate(formula, {**values, c: 1.01 * v}, x) for c, v in values.items())
        if all(m is not None and abs(m - y) > 1e-6 * abs(y) for m in moved):
            out.append((values, x, y))
        if len(out) == places:
            return out
    return []
