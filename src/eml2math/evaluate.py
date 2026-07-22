"""Numerical evaluation for expression trees."""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping

from eml2math.ast import (
    EML,
    Binary,
    Constant,
    Expression,
    Function,
    Negate,
    Variable,
    walk,
)


class EvaluationError(ValueError):
    """Raised when an expression is outside the real evaluator's domain."""


_FUNCTIONS: dict[str, Callable[[float], float]] = {
    "exp": math.exp,
    "log": math.log,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "asin": math.asin,
    "acos": math.acos,
    "atan": math.atan,
    "sinh": math.sinh,
    "cosh": math.cosh,
    "tanh": math.tanh,
    "asinh": math.asinh,
    "acosh": math.acosh,
    "atanh": math.atanh,
    "sqrt": math.sqrt,
    "abs": abs,
}


def evaluate(
    expression: Expression, environment: Mapping[str, float] | None = None
) -> float:
    """Evaluate an expression over real numbers.

    ``EvaluationError`` wraps missing variables, domain failures, and overflow
    so callers can distinguish invalid samples from a valid numerical result.
    """
    env = environment or {}
    try:
        match expression:
            case Constant(value=value):
                return value
            case Variable(name=name):
                return float(env[name])
            case Negate(operand=operand):
                return -evaluate(operand, env)
            case EML(left=left, right=right):
                return math.exp(evaluate(left, env)) - math.log(evaluate(right, env))
            case Function(name=name, argument=argument):
                return _FUNCTIONS[name](evaluate(argument, env))
            case Binary(left=left, right=right):
                left_value, right_value = evaluate(left, env), evaluate(right, env)
                match type(expression).__name__:
                    case "Add":
                        return left_value + right_value
                    case "Subtract":
                        return left_value - right_value
                    case "Multiply":
                        return left_value * right_value
                    case "Divide":
                        return left_value / right_value
                    case "Power":
                        result = left_value**right_value
                        if isinstance(result, complex):
                            # float ** float yields complex for a negative
                            # base with a fractional exponent; stay real.
                            raise ValueError(
                                "negative base with a non-integer exponent"
                            )
                        return result
                    case _:
                        raise TypeError(
                            f"Unsupported binary expression: {expression!r}"
                        )
            case _:
                raise TypeError(f"Unsupported expression: {expression!r}")
    except (ArithmeticError, KeyError, ValueError, OverflowError) as exc:
        raise EvaluationError(str(exc)) from exc


def variables(expression: Expression) -> tuple[str, ...]:
    """Return variable names in stable lexical order."""
    return tuple(
        sorted({node.name for node in walk(expression) if isinstance(node, Variable)})
    )
