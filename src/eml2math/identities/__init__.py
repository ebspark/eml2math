"""Named exact EML identities for documentation and custom rule sets."""

from __future__ import annotations

from eml2math.ast import EML, Exp, Expression, Function, Subtract
from eml2math.identities.database import Confidence, Identity, IdentityDatabase


def unfold_eml(expression: EML) -> Expression:
    """Expand an EML node to its defining elementary expression.

    The result is ``exp(x) - log(y)``. This is useful for consumers that want
    a conventional elementary AST rather than a retained EML gate.
    """
    return Subtract(Exp(expression.left), Function("log", expression.right))


def eml_of_exp(expression: EML) -> Expression | None:
    """Apply ``eml(a, exp(b)) = exp(a) - b`` when its pattern is present."""
    if isinstance(expression.right, Function) and expression.right.name == "exp":
        return Subtract(Exp(expression.left), expression.right.argument)
    return None


__all__ = [
    "Confidence",
    "Identity",
    "IdentityDatabase",
    "eml_of_exp",
    "unfold_eml",
]
