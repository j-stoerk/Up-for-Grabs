"""A small real-valued expression language. No Python evaluation or generated code."""

import ast
from dataclasses import dataclass
import math
import operator

import numpy as np
import sympy as sp


_FUNCTIONS = {
    "sqrt": (sp.sqrt, np.sqrt),
    "log": (sp.log, np.log),
    "exp": (sp.exp, np.exp),
    "abs": (sp.Abs, np.abs),
    "sin": (sp.sin, np.sin),
    "cos": (sp.cos, np.cos),
}
_OPERATIONS = {
    ast.Add: ("+", operator.add),
    ast.Sub: ("-", operator.sub),
    ast.Mult: ("*", operator.mul),
    ast.Div: ("/", operator.truediv),
    ast.Pow: ("**", np.power),
}


@dataclass(frozen=True)
class Formula:
    symbolic: sp.Expr
    instructions: tuple
    complexity: int

    def evaluate(self, columns: dict[str, np.ndarray], size: int) -> np.ndarray:
        stack = []
        with np.errstate(all="ignore"):
            for kind, value in self.instructions:
                if kind == "number":
                    stack.append(np.float64(value))
                elif kind == "variable":
                    stack.append(columns[value])
                elif kind == "unary":
                    stack.append(value(stack.pop()))
                else:
                    right = stack.pop()
                    stack.append(value(stack.pop(), right))
            result = np.broadcast_to(np.asarray(stack.pop(), dtype=float), (size,))
        if not np.isfinite(result).all():
            raise ValueError("Formula must return a finite real number on every row.")
        return result


def parse_formula(source: str, variables: list[str], cap: int = 48) -> Formula:
    if not isinstance(source, str) or not source.strip() or len(source) > 1024:
        raise ValueError("Supply a formula between 1 and 1024 characters.")
    try:
        tree = ast.parse(source.strip(), mode="eval").body
    except (SyntaxError, ValueError, RecursionError):
        raise ValueError("Invalid formula syntax.") from None
    program = []

    def visit(node):
        if isinstance(node, ast.Constant) and type(node.value) in (float, int):
            if abs(node.value) > 1e12 or not math.isfinite(node.value):
                raise ValueError("Formula constants must be finite and at most 1e12 in magnitude.")
            program.append(("number", node.value))
            return sp.Float(node.value)
        if isinstance(node, ast.Name) and node.id in variables:
            program.append(("variable", node.id))
            return sp.Symbol(node.id, real=True)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            child = visit(node.operand)
            neg = isinstance(node.op, ast.USub)
            program.append(("unary", operator.neg if neg else operator.pos))
            return sp.Mul(-1, child, evaluate=False) if neg else child
        if isinstance(node, ast.BinOp) and type(node.op) in _OPERATIONS:
            left, right = visit(node.left), visit(node.right)
            op, func = _OPERATIONS[type(node.op)]
            program.append(("binary", func))
            if op == "+":
                return sp.Add(left, right, evaluate=False)
            if op == "-":
                return sp.Add(left, sp.Mul(-1, right, evaluate=False), evaluate=False)
            if op == "*":
                return sp.Mul(left, right, evaluate=False)
            if op == "/":
                return sp.Mul(left, sp.Pow(right, -1, evaluate=False), evaluate=False)
            return sp.Pow(left, right, evaluate=False)
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id in _FUNCTIONS and len(node.args) == 1 and not node.keywords):
            symbolic, numeric = _FUNCTIONS[node.func.id]
            child = visit(node.args[0])
            program.append(("unary", numeric))
            return symbolic(child, evaluate=False)
        raise ValueError("Unsupported formula expression or variable.")

    # Count the mathematical nodes, including each repeated operand. Exclude AST
    # operator/context markers and the function name already represented by a Call.
    size = sum(isinstance(n, ast.expr) - isinstance(n, ast.Call) for n in ast.walk(tree))
    if size > min(cap, 128):
        raise ValueError("Formula exceeds the complexity limit.")
    symbolic = visit(tree)
    return Formula(symbolic, tuple(program), len(program))


def score_metric(name, predictions, targets):
    p, t = np.asarray(predictions, dtype=float), np.asarray(targets, dtype=float)
    if p.shape != t.shape or p.size == 0:
        raise ValueError("Predictions must cover every row.")
    with np.errstate(all="ignore"):
        if name == "log_rmse":
            if np.any(p <= 0) or np.any(t <= 0):
                raise ValueError("The log metric requires positive predictions.")
            p, t = np.log10(p), np.log10(t)
        elif name == "poisson_deviance":
            # Mean Poisson deviance for event counts; an observed zero contributes 2*mu.
            if np.any(p <= 0) or np.any(t < 0):
                raise ValueError("The Poisson metric requires positive predicted rates and nonnegative counts.")
            ratio = np.where(t > 0, t * np.log(np.where(t > 0, t, 1) / p), 0.0)
            value = float(np.mean(2 * (ratio - (t - p))))
            if not np.isfinite(value):
                raise ValueError("Score must be finite.")
            return value
        elif name not in ("rmse", "mae"):
            raise ValueError("Unsupported metric.")
        errors = p - t
        value = np.mean(np.abs(errors)) if name == "mae" else np.sqrt(np.mean(np.square(errors)))
    if not np.isfinite(value):
        raise ValueError("Score must be finite.")
    return float(value)
