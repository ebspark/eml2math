"""Optional source-format adapters kept separate from the core grammar."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Any

from eml2math.ast import (
    EML,
    Add,
    Constant,
    Divide,
    Exp,
    Expression,
    Function,
    Log,
    Multiply,
    Negate,
    Power,
    Subtract,
    Variable,
)
from eml2math.parser.core import ParseError, parse


@dataclass(frozen=True, slots=True)
class ParseDiagnostic:
    """Structured parser failure suitable for editors and language servers."""

    message: str
    offset: int | None
    line: int | None
    column: int | None


def parse_with_diagnostics(
    source: str,
) -> tuple[Expression | None, ParseDiagnostic | None]:
    """Parse source without forcing interactive clients to catch exceptions."""
    try:
        return parse(source), None
    except ParseError as exc:
        offset = exc.position
        if offset is None:
            match = re.search(r"position (\d+)", str(exc))
            offset = int(match.group(1)) if match else None
        if offset is None:
            return None, ParseDiagnostic(str(exc), None, None, None)
        line = source.count("\n", 0, offset) + 1
        previous = source.rfind("\n", 0, offset)
        return None, ParseDiagnostic(str(exc), offset, line, offset - previous)


def from_sympy(expression: Any) -> Expression:
    """Convert common SymPy expression objects without importing SymPy at runtime."""
    name = expression.func.__name__
    if getattr(expression, "is_Number", False):
        return Constant(float(expression))
    if getattr(expression, "is_Symbol", False):
        return Variable(str(expression))
    arguments = tuple(from_sympy(argument) for argument in expression.args)
    if name == "Add":
        return _fold(Add, arguments)
    if name == "Mul":
        return _fold(Multiply, arguments)
    if name == "Pow":
        return Power(arguments[0], arguments[1])
    if name == "exp":
        return Exp(arguments[0])
    if name == "log":
        return Log(arguments[0])
    function_names = {"sin", "cos", "tan", "sqrt", "Abs"}
    if name in function_names:
        return Function("abs" if name == "Abs" else name, arguments[0])
    raise ValueError(f"Unsupported SymPy expression type: {name}")


def _fold(
    node_type: type[Add] | type[Multiply], values: tuple[Expression, ...]
) -> Expression:
    if not values:
        raise ValueError("SymPy operation had no arguments")
    result = values[0]
    for value in values[1:]:
        result = node_type(result, value)
    return result


def to_sympy(expression: Expression) -> Any:
    """Export to SymPy; EML is represented by its defining elementary form."""
    try:
        import sympy  # type: ignore[import-untyped]
    except ImportError as exc:
        raise ImportError(
            "Install eml2math[sympy] to export SymPy expressions"
        ) from exc
    match expression:
        case Constant(value=value):
            # EXACT semantics, never Float: a proof backend must not do
            # approximate arithmetic.  SymPy Float folding lets a tuned
            # constant pair like (c1, c2) with e^c2 - e^c1 = 0.5 + O(ulp)
            # "prove" equal to 1/2 — an evolved searcher exploited exactly
            # this.  Two exact readings: the double nearest Euler's number
            # is, by convention, the system's representation OF E (it is
            # the distinguished constant, and constant folding produces
            # exactly this bit pattern from exp(1)); every other finite
            # value means its own binary rational, under which e^c stays
            # symbolic and only true identities simplify to zero.
            # (Non-finite constants have no rational form; Float
            # preserves their behavior.)
            if value == math.e:
                return sympy.E
            if math.isfinite(value):
                return sympy.Rational(*value.as_integer_ratio())
            return sympy.Float(value)
        case Variable(name=name):
            return sympy.Symbol(name)
        case Negate(operand=operand):
            return -to_sympy(operand)
        case EML(left=left, right=right):
            return sympy.exp(to_sympy(left)) - sympy.log(to_sympy(right))
        case Function(name=name, argument=argument):
            functions = {
                "exp": sympy.exp,
                "log": sympy.log,
                "sin": sympy.sin,
                "cos": sympy.cos,
                "tan": sympy.tan,
                "sqrt": sympy.sqrt,
                "abs": sympy.Abs,
            }
            return functions[name](to_sympy(argument))
        case Add(left=left, right=right):
            return to_sympy(left) + to_sympy(right)
        case Subtract(left=left, right=right):
            return to_sympy(left) - to_sympy(right)
        case Multiply(left=left, right=right):
            return to_sympy(left) * to_sympy(right)
        case Divide(left=left, right=right):
            return to_sympy(left) / to_sympy(right)
        case Power(left=left, right=right):
            return to_sympy(left) ** to_sympy(right)
        case _:
            raise TypeError(f"Unsupported expression: {expression!r}")
