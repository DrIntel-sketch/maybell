"""
calculator.py - spoken maths: "what is 12 times 7".

WHY NOT eval()?
    The old code ran eval() on the text. eval executes ANY Python. A regex
    filter made it mostly safe, but "9**9**9**9" could still freeze the phone.
    Instead we PARSE the expression into a tree (ast) and walk it ourselves,
    allowing only the operations we list. Anything else is rejected. This
    "allow-list" approach is how you handle untrusted input safely.
"""
from __future__ import annotations

import ast
import operator
import re

from maybell.registry import skill

# Spoken word -> symbol. Order matters: "multiplied by" must go before "by".
WORD_OPERATORS = [
    (r"\bmultiplied by\b", "*"), (r"\bdivided by\b", "/"),
    (r"\bto the power of\b", "**"), (r"\bplus\b", "+"), (r"\bminus\b", "-"),
    (r"\btimes\b", "*"), (r"\bover\b", "/"), (r"\bx\b", "*"),
    (r"\bmod(?:ulo)?\b", "%"),
]

_BINARY = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.Pow: operator.pow, ast.Mod: operator.mod,
}
_UNARY = {ast.USub: operator.neg, ast.UAdd: operator.pos}
MAX_EXPONENT = 100  # stops 9**9**9 style attacks/accidents


def to_expression(command: str) -> str:
    """'what is 5 plus 3' -> '5 + 3'"""
    expr = command
    for pattern, symbol in WORD_OPERATORS:
        expr = re.sub(pattern, f" {symbol} ", expr)
    expr = expr.replace("^", "**")
    # Throw away everything that isn't a digit, operator, bracket or dot
    # (this also deletes the words "what is"). Commas go too: "1,000" -> "1000".
    expr = re.sub(r"[^0-9+\-*/().%\s]", "", expr)
    return re.sub(r"\s+", " ", expr).strip()    # collapse leftover double spaces


def _evaluate(node: ast.AST):
    """Recursively evaluate an expression tree, permitting only safe nodes."""
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY:
        left, right = _evaluate(node.left), _evaluate(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > MAX_EXPONENT:
            raise ValueError("exponent too large")
        result = _BINARY[type(node.op)](left, right)
        if isinstance(result, complex):          # e.g. (-8) ** 0.5
            raise ValueError("not a real number")
        return result
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY:
        return _UNARY[type(node.op)](_evaluate(node.operand))
    raise ValueError("unsupported expression")   # anything not allow-listed


def safe_eval(expression: str):
    tree = ast.parse(expression, mode="eval")    # text -> tree (may raise SyntaxError)
    return _evaluate(tree.body)


def format_number(value) -> str:
    value = round(value, 2)
    return str(int(value)) if float(value).is_integer() else str(value)


# The pattern is a cheap pre-filter: the sentence must contain a digit AND an
# operator. (?=...) is a "lookahead": a condition checked without consuming text.
MATH_TRIGGER = (
    r"(?=.*\d)(?=.*(?:\bplus\b|\bminus\b|\btimes\b|\bover\b|\bx\b|multiplied by"
    r"|divided by|to the power of|\bmod\b|[+\-*/^%]))"
)


@skill(MATH_TRIGGER)
def calculate(match, ctx):
    expression = to_expression(match.string)
    if not expression:
        return None
    try:
        value = safe_eval(expression)
    except ZeroDivisionError:
        return "I can't divide by zero. Nobody can."
    except (ValueError, SyntaxError, OverflowError, RecursionError):
        return None     # not real maths after all -> let another skill try
    return f"The answer is {format_number(value)}."
