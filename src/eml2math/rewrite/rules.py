"""Rule registry and built-in local algebraic identities."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass

from eml2math.assumptions import Assumptions
from eml2math.ast import (
    EML,
    Add,
    Binary,
    Constant,
    Divide,
    Exp,
    Expression,
    Function,
    Multiply,
    Negate,
    Power,
    Subtract,
)
from eml2math.rewrite.declarative import DeclarativeRule, RewriteStep

Transformer = Callable[[Expression], Expression | None]


@dataclass(frozen=True, slots=True)
class RewriteRule:
    """A named local transformation; returning ``None`` means no match."""

    name: str
    transform: Transformer
    priority: int = 100
    group: str = "general"


class RuleRegistry:
    """An ordered, user-extensible set of rewrite rules."""

    def __init__(self, rules: Iterable[RewriteRule | DeclarativeRule] = ()) -> None:
        self._rules = list(rules)

    @property
    def rules(self) -> tuple[RewriteRule | DeclarativeRule, ...]:
        # Python's stable sort preserves registration order for equally ranked
        # rules, making identity packs reproducible without alphabetical bias.
        return tuple(sorted(self._rules, key=lambda rule: rule.priority))

    def register(self, rule: RewriteRule | DeclarativeRule) -> None:
        if any(existing.name == rule.name for existing in self._rules):
            raise ValueError(f"A rule named {rule.name!r} is already registered")
        self._rules.append(rule)

    def rewrite_once(
        self,
        expression: Expression,
        *,
        assumptions: Assumptions | None = None,
        groups: frozenset[str] | None = None,
        trace: list[RewriteStep] | None = None,
    ) -> Expression:
        assumptions = assumptions or Assumptions()
        for rule in self.rules:
            if groups is not None and rule.group not in groups:
                continue
            replacement = (
                rule.apply(expression, assumptions)
                if isinstance(rule, DeclarativeRule)
                else rule.transform(expression)
            )
            if replacement is not None and replacement != expression:
                if trace is not None:
                    trace.append(RewriteStep(rule.name, expression, replacement))
                return replacement
        return expression


def _constant_fold(expression: Expression) -> Expression | None:
    from eml2math.evaluate import EvaluationError, evaluate

    if isinstance(expression, (Constant,)) or not all(
        isinstance(node, Constant) for node in _children(expression)
    ):
        return None
    try:
        return Constant(evaluate(expression))
    except EvaluationError:
        return None


def _children(expression: Expression) -> tuple[Expression, ...]:
    match expression:
        case Binary(left=left, right=right):
            return left, right
        case Negate(operand=operand) | Function(argument=operand):
            return (operand,)
        case _:
            return ()


def _neutral(expression: Expression) -> Expression | None:
    match expression:
        case Add(left=left, right=Constant(value=0)) | Add(
            left=Constant(value=0), right=left
        ):
            return left
        case Subtract(left=left, right=Constant(value=0)):
            return left
        case Multiply(left=left, right=Constant(value=1)) | Multiply(
            left=Constant(value=1), right=left
        ):
            return left
        case Multiply(_, Constant(value=0)) | Multiply(Constant(value=0), _):
            return Constant(0)
        case Divide(left=left, right=Constant(value=1)):
            return left
        case Power(left=left, right=Constant(value=1)):
            return left
        case Negate(operand=Negate(operand=operand)):
            return operand
        case _:
            return None


def _eml_identities(expression: Expression) -> Expression | None:
    match expression:
        case EML(left=left, right=Constant(value=1)):
            return Exp(left)
        case EML(left=left, right=Function(name="exp", argument=right)):
            return Subtract(Exp(left), right)
        case EML(left=Constant(value=0), right=Function(name="exp", argument=right)):
            return Subtract(Constant(1), right)
        case _:
            return None


def _canonical_order(expression: Expression) -> Expression | None:
    if isinstance(expression, (Add, Multiply)) and repr(expression.left) > repr(
        expression.right
    ):
        return type(expression)(expression.right, expression.left)
    return None


def _common_factor(expression: Expression) -> Expression | None:
    # a*b + a*c -> a*(b+c), including reversed factors.
    if (
        not isinstance(expression, Add)
        or not isinstance(expression.left, Multiply)
        or not isinstance(expression.right, Multiply)
    ):
        return None
    left_factors = (expression.left.left, expression.left.right)
    right_factors = (expression.right.left, expression.right.right)
    for factor in left_factors:
        if factor in right_factors:
            return Multiply(
                factor,
                Add(
                    left_factors[1] if left_factors[0] == factor else left_factors[0],
                    (
                        right_factors[1]
                        if right_factors[0] == factor
                        else right_factors[0]
                    ),
                ),
            )
    return None


def default_rules() -> tuple[RewriteRule, ...]:
    """Return the conservative built-in rewrite sequence."""
    return (
        RewriteRule("constant-fold", _constant_fold),
        RewriteRule("neutral-elements", _neutral),
        RewriteRule("eml-identities", _eml_identities),
        RewriteRule("factor-common-term", _common_factor),
        RewriteRule("canonical-order", _canonical_order),
    )
