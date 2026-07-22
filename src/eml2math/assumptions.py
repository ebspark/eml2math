"""Minimal explicit domain assumptions used by safe conditional rewrites."""

from __future__ import annotations

from dataclasses import dataclass, field

from eml2math.ast import Constant, Expression, Function, Variable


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
                return value > 0
            case Variable(name=name):
                return name in self.positive
            case Function(name="exp"):
                return True
            case _:
                return False

    def proves_nonzero(self, expression: Expression) -> bool:
        """Conservatively determine whether an expression cannot be zero."""
        match expression:
            case Constant(value=value):
                return value != 0
            case Variable(name=name):
                return name in self.nonzero or name in self.positive
            case Function(name="exp"):
                return True
            case _:
                return False
