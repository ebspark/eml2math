"""Minimal explicit domain assumptions used by safe conditional rewrites."""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from eml2math.ast import (
    Add,
    Constant,
    Divide,
    Expression,
    Function,
    Multiply,
    Power,
    Subtract,
    Variable,
)


@dataclass(frozen=True, slots=True)
class Assumptions:
    """Known real-domain facts, designed to grow without changing AST nodes."""

    positive: frozenset[str] = field(default_factory=frozenset)
    nonzero: frozenset[str] = field(default_factory=frozenset)
    real: frozenset[str] = field(default_factory=frozenset)

    def proves_positive(self, expression: Expression) -> bool:
        """Conservatively determine whether an expression is strictly positive."""
        match expression:
            case Constant(value=value):
                return math.isfinite(value) and value > 0
            case Variable(name=name):
                return name in self.positive
            case Function(name="exp") | Function(name="cosh"):
                return True
            case Function(name="sqrt", argument=argument):
                return self.proves_positive(argument)
            case Subtract(left=Function(name="exp", argument=inner), right=right):
                # Splitter lemma: exp(s) - s >= 1 for every real s.
                return inner == right
            case (
                Add(left=left, right=right)
                | Multiply(left=left, right=right)
                | Divide(left=left, right=right)
            ):
                return self.proves_positive(left) and self.proves_positive(right)
            case Power(left=left):
                return self.proves_positive(left)
            case _:
                return False

    def proves_nonzero(self, expression: Expression) -> bool:
        """Conservatively determine whether an expression cannot be zero."""
        match expression:
            case Constant(value=value):
                return math.isfinite(value) and value != 0
            case Variable(name=name):
                return name in self.nonzero or name in self.positive
            case Function(name="exp"):
                return True
            case _:
                return self.proves_positive(expression)
