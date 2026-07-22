"""Declarative term patterns, conditions, and conflict diagnostics."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from enum import StrEnum
from itertools import combinations

from eml2math.assumptions import Assumptions
from eml2math.ast import Binary, Expression, Function, Negate
from eml2math.core import children, rebuild


@dataclass(frozen=True, slots=True)
class Wildcard(Expression):
    """A named placeholder in a declarative expression pattern."""

    name: str


type Pattern = Expression | Wildcard
Bindings = Mapping[str, Expression]
Condition = Callable[[Bindings, Assumptions], bool]


def match(
    pattern: Pattern,
    expression: Expression,
    bindings: dict[str, Expression] | None = None,
) -> dict[str, Expression] | None:
    """Match a pattern and return consistent wildcard bindings, if any."""
    result = {} if bindings is None else dict(bindings)
    if isinstance(pattern, Wildcard):
        existing = result.get(pattern.name)
        if existing is None:
            result[pattern.name] = expression
            return result
        return result if existing == expression else None
    if type(pattern) is not type(expression):
        return None
    match pattern, expression:
        case Binary(left=left_pattern, right=right_pattern), Binary(
            left=left_expression, right=right_expression
        ):
            matched = match(left_pattern, left_expression, result)
            return (
                None
                if matched is None
                else match(right_pattern, right_expression, matched)
            )
        case Negate(operand=operand_pattern), Negate(operand=operand_expression):
            return match(operand_pattern, operand_expression, result)
        case Function(name=pattern_name, argument=pattern_argument), Function(
            name=expression_name, argument=expression_argument
        ):
            if pattern_name != expression_name:
                return None
            return match(pattern_argument, expression_argument, result)
        case _:
            return result if pattern == expression else None


def substitute(pattern: Pattern, bindings: Bindings) -> Expression:
    """Instantiate a replacement pattern from matcher bindings."""
    if isinstance(pattern, Wildcard):
        try:
            return bindings[pattern.name]
        except KeyError as exc:
            raise ValueError(f"Unbound wildcard {pattern.name!r}") from exc
    return rebuild(
        pattern, tuple(substitute(child, bindings) for child in children(pattern))
    )


class RewriteDirection(StrEnum):
    FORWARD = "forward"
    BACKWARD = "backward"


@dataclass(frozen=True, slots=True)
class DeclarativeRule:
    """A serializable rewrite relation with priority and optional assumptions."""

    name: str
    pattern: Pattern
    replacement: Pattern
    priority: int = 100
    group: str = "general"
    condition: Condition | None = None
    bidirectional: bool = False
    description: str = ""

    def apply(
        self,
        expression: Expression,
        assumptions: Assumptions | None = None,
        direction: RewriteDirection = RewriteDirection.FORWARD,
    ) -> Expression | None:
        """Return one valid replacement, or ``None`` when this rule does not apply."""
        assumptions = assumptions or Assumptions()
        if direction is RewriteDirection.BACKWARD and not self.bidirectional:
            return None
        pattern, replacement = (
            (self.replacement, self.pattern)
            if direction is RewriteDirection.BACKWARD
            else (self.pattern, self.replacement)
        )
        bindings = match(pattern, expression)
        if bindings is None or (
            self.condition is not None and not self.condition(bindings, assumptions)
        ):
            return None
        candidate = substitute(replacement, bindings)
        return candidate if candidate != expression else None


@dataclass(frozen=True, slots=True)
class RewriteStep:
    """One auditable simplification event."""

    rule: str
    before: Expression
    after: Expression
    direction: RewriteDirection = RewriteDirection.FORWARD


@dataclass(frozen=True, slots=True)
class RuleConflict:
    """A conservative indication that two rules may compete at the same root."""

    first: str
    second: str
    reason: str


def detect_conflicts(rules: tuple[DeclarativeRule, ...]) -> tuple[RuleConflict, ...]:
    """Report equal left-side patterns with incompatible replacements.

    Full Knuth--Bendix critical-pair completion is intentionally a future
    backend; this inexpensive check catches the most dangerous pack mistakes.
    """
    conflicts: list[RuleConflict] = []
    for first, second in combinations(rules, 2):
        if first.pattern == second.pattern and first.replacement != second.replacement:
            conflicts.append(
                RuleConflict(
                    first.name, second.name, "same pattern, different replacement"
                )
            )
    return tuple(conflicts)


def positive(name: str) -> Condition:
    """Build a reusable condition requiring one wildcard to be positive."""
    return lambda bindings, assumptions: assumptions.proves_positive(bindings[name])
