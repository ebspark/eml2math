"""Precedence-aware plain-text, Unicode, and LaTeX printers."""

from __future__ import annotations

from eml2math.ast import (
    EML,
    Add,
    Binary,
    Constant,
    Divide,
    Expression,
    Function,
    Multiply,
    Negate,
    Power,
    Subtract,
    Variable,
)

_PRECEDENCE = {Add: 10, Subtract: 10, Multiply: 20, Divide: 20, Power: 30, Negate: 25}
_SUPERSCRIPTS = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")


def _number(value: float) -> str:
    if value.is_integer():
        return str(int(value))
    return repr(value)


def _render(
    expression: Expression, mode: str, parent: int = 0, right: bool = False
) -> str:
    if isinstance(expression, Constant):
        return _number(expression.value)
    if isinstance(expression, Variable):
        return expression.name
    if isinstance(expression, Function):
        arg = _render(expression.argument, mode)
        if expression.name == "exp":
            return f"e^({arg})" if mode != "latex" else f"e^{{{arg}}}"
        function = "ln" if expression.name == "log" else expression.name
        return (
            f"\\{function}\\left({arg}\\right)"
            if mode == "latex" and function in {"sin", "cos", "tan", "sqrt"}
            else f"{function}({arg})"
        )
    if isinstance(expression, EML):
        return (
            f"eml({_render(expression.left, mode)}, {_render(expression.right, mode)})"
        )
    if isinstance(expression, Negate):
        value = "-" + _render(expression.operand, mode, _PRECEDENCE[Negate])
        return f"({value})" if _PRECEDENCE[Negate] < parent else value
    assert isinstance(expression, Binary)
    precedence = _PRECEDENCE[type(expression)]
    if isinstance(expression, Divide) and mode == "latex":
        left, right_expr = _render(expression.left, mode), _render(
            expression.right, mode
        )
    else:
        # A Power left operand must re-wrap an equal-precedence child because
        # ^ parses right-associatively; other operators bind left.
        left_parent = precedence + 1 if isinstance(expression, Power) else precedence
        left, right_expr = _render(expression.left, mode, left_parent), _render(
            expression.right, mode, precedence, True
        )
    if isinstance(expression, Add):
        operator = " + "
    elif isinstance(expression, Subtract):
        operator = " - "
    elif isinstance(expression, Multiply):
        operator = " \\cdot " if mode == "latex" else " * "
    elif isinstance(expression, Divide):
        value = (
            f"\\frac{{{left}}}{{{right_expr}}}"
            if mode == "latex"
            else f"{left} / {right_expr}"
        )
        return (
            f"({value})"
            if precedence < parent or (right and precedence == parent)
            else value
        )
    elif isinstance(expression, Power):
        if mode == "latex":
            value = f"{left}^{{{right_expr}}}"
        elif (
            mode == "unicode"
            and isinstance(expression.right, Constant)
            and expression.right.value.is_integer()
        ):
            value = left + _number(expression.right.value).translate(_SUPERSCRIPTS)
        else:
            value = f"{left}^{right_expr}"
        return f"({value})" if precedence < parent or right else value
    else:
        raise TypeError(expression)
    value = left + operator + right_expr
    return (
        f"({value})"
        if precedence < parent or (right and precedence == parent)
        else value
    )


def to_text(expression: Expression) -> str:
    """Render an expression in portable ASCII mathematical notation."""
    return _render(expression, "text")


def to_unicode(expression: Expression) -> str:
    """Render an expression with Unicode superscript integers where possible."""
    return _render(expression, "unicode")


def to_latex(expression: Expression) -> str:
    """Render an expression as a LaTeX math fragment."""
    return _render(expression, "latex")
