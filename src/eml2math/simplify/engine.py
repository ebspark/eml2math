"""Bottom-up fixed-point simplifier."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

from eml2math.analysis import analyze_numerics
from eml2math.assumptions import Assumptions
from eml2math.ast import EML, Binary, Expression, Function, Negate
from eml2math.core import canonicalize, complexity
from eml2math.rewrite import RewriteStep, RuleRegistry, default_rules


class SimplificationError(RuntimeError):
    """Raised when a user rule creates a rewrite cycle or exceeds the limit."""


class OptimizationTarget(StrEnum):
    """The conservative objective used to select a local rewrite."""

    CANONICAL = "canonical"
    NODE_COUNT = "node_count"
    EML_COUNT = "eml_count"
    EVALUATION_COST = "evaluation_cost"
    READABILITY = "readability"
    NUMERICAL_STABILITY = "numerical_stability"


@dataclass(frozen=True, slots=True)
class SimplificationResult:
    """Final expression plus an auditable sequence of rewrite steps."""

    expression: Expression
    steps: tuple[RewriteStep, ...]


@dataclass(slots=True)
class Simplifier:
    """Apply ordered local rewrites bottom-up until the tree is stable."""

    registry: RuleRegistry = field(
        default_factory=lambda: RuleRegistry(default_rules())
    )
    max_iterations: int = 100
    assumptions: Assumptions = field(default_factory=Assumptions)
    target: OptimizationTarget = OptimizationTarget.READABILITY
    groups: frozenset[str] | None = None

    def simplify(self, expression: Expression) -> Expression:
        return self.simplify_with_trace(expression).expression

    def simplify_with_trace(self, expression: Expression) -> SimplificationResult:
        """Simplify and retain every accepted local rewrite for inspection."""
        current = expression
        steps: list[RewriteStep] = []
        seen: set[Expression] = set()
        for _ in range(self.max_iterations):
            if current in seen:
                raise SimplificationError("Simplification encountered a rewrite cycle")
            seen.add(current)
            rewritten = self._visit(current, steps)
            if self.target is OptimizationTarget.CANONICAL:
                rewritten = canonicalize(rewritten)
            if rewritten == current:
                return SimplificationResult(rewritten, tuple(steps))
            current = rewritten
        raise SimplificationError("Simplification did not reach a fixed point")

    def _visit(self, expression: Expression, steps: list[RewriteStep]) -> Expression:
        match expression:
            case EML(left=left, right=right):
                expression = EML(self._visit(left, steps), self._visit(right, steps))
            case Binary(left=left, right=right):
                expression = type(expression)(
                    self._visit(left, steps), self._visit(right, steps)
                )
            case Negate(operand=operand):
                expression = Negate(self._visit(operand, steps))
            case Function(name=name, argument=argument):
                expression = Function(name, self._visit(argument, steps))
        candidate_steps: list[RewriteStep] = []
        rewritten = self.registry.rewrite_once(
            expression,
            assumptions=self.assumptions,
            groups=self.groups,
            trace=candidate_steps,
        )
        if self._accept(expression, rewritten):
            steps.extend(candidate_steps)
            return rewritten
        return expression

    def _accept(self, before: Expression, after: Expression) -> bool:
        if before == after:
            return False
        before_metrics, after_metrics = complexity(before), complexity(after)
        match self.target:
            case OptimizationTarget.NODE_COUNT:
                return after_metrics.node_count <= before_metrics.node_count
            case OptimizationTarget.EML_COUNT:
                return after_metrics.eml_count <= before_metrics.eml_count
            case OptimizationTarget.EVALUATION_COST:
                return (
                    after_metrics.estimated_evaluation_cost
                    <= before_metrics.estimated_evaluation_cost
                )
            case OptimizationTarget.NUMERICAL_STABILITY:
                return (
                    analyze_numerics(after).stability_score
                    >= analyze_numerics(before).stability_score
                )
            case _:
                return True


def simplify(expression: Expression, *, max_iterations: int = 100) -> Expression:
    """Simplify with the built-in exact rule set."""
    return Simplifier(max_iterations=max_iterations).simplify(expression)
