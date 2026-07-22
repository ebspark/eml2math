"""A bounded equality-saturation engine for declarative EML rewrites.

This deliberately compact e-graph is an interoperable research baseline.  It
maintains congruence alternatives as immutable ASTs, records equivalence
classes, and extracts a term using the public complexity objectives.  Future
high-performance backends can implement the same API with optimized e-nodes.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field

from eml2math.assumptions import Assumptions
from eml2math.ast import Expression
from eml2math.core import children, complexity, rebuild
from eml2math.rewrite import DeclarativeRule
from eml2math.simplify import OptimizationTarget


@dataclass(frozen=True, slots=True)
class SaturationResult:
    """Outcome and resource usage of a bounded equality-saturation run."""

    iterations: int
    expressions: int
    unions: int
    saturated: bool


@dataclass(slots=True)
class EGraph:
    """An equality graph over immutable AST alternatives."""

    _ids: dict[Expression, int] = field(default_factory=dict)
    _parent: list[int] = field(default_factory=list)
    _members: dict[int, set[Expression]] = field(default_factory=dict)

    def add(self, expression: Expression) -> int:
        """Add a term and descendants, returning its equivalence-class id."""
        for child in children(expression):
            self.add(child)
        if expression not in self._ids:
            identifier = len(self._parent)
            self._ids[expression] = identifier
            self._parent.append(identifier)
            self._members[identifier] = {expression}
        return self.find(self._ids[expression])

    def find(self, identifier: int) -> int:
        """Find an equivalence-class representative with path compression."""
        parent = self._parent[identifier]
        if parent != identifier:
            self._parent[identifier] = self.find(parent)
        return self._parent[identifier]

    def union(self, first: Expression, second: Expression) -> bool:
        """Declare two expressions equivalent; return whether classes changed."""
        first_id, second_id = self.add(first), self.add(second)
        if first_id == second_id:
            return False
        if len(self._members[first_id]) < len(self._members[second_id]):
            first_id, second_id = second_id, first_id
        self._parent[second_id] = first_id
        self._members[first_id].update(self._members.pop(second_id))
        return True

    def equivalent(self, first: Expression, second: Expression) -> bool:
        """Return whether two added terms belong to the same equivalence class."""
        return self.add(first) == self.add(second)

    def alternatives(self, expression: Expression) -> tuple[Expression, ...]:
        """Return all known equivalent root-level alternatives."""
        return tuple(self._members[self.add(expression)])

    def saturate(
        self,
        roots: Iterable[Expression],
        rules: Iterable[DeclarativeRule],
        *,
        assumptions: Assumptions | None = None,
        max_iterations: int = 8,
        max_expressions: int = 10_000,
    ) -> SaturationResult:
        """Apply every declarative equality everywhere until a bounded fixed point."""
        roots = tuple(roots)
        for root in roots:
            self.add(root)
        rules = tuple(rules)
        assumptions = assumptions or Assumptions()
        unions = 0
        for iteration in range(1, max_iterations + 1):
            changed = False
            for expression in tuple(self._ids):
                for rule in rules:
                    for replacement in _rewrite_everywhere(
                        expression, rule, assumptions
                    ):
                        if len(self._ids) >= max_expressions:
                            return SaturationResult(
                                iteration, len(self._ids), unions, False
                            )
                        if self.union(expression, replacement):
                            unions += 1
                            changed = True
            if not changed:
                return SaturationResult(iteration, len(self._ids), unions, True)
        return SaturationResult(max_iterations, len(self._ids), unions, False)

    def extract(
        self,
        expression: Expression,
        target: OptimizationTarget = OptimizationTarget.NODE_COUNT,
    ) -> Expression:
        """Select the best known equivalent term under a transparent cost model."""
        alternatives = self.alternatives(expression)

        def cost(candidate: Expression) -> tuple[float, int, str]:
            metrics = complexity(candidate)
            primary = {
                OptimizationTarget.NODE_COUNT: metrics.node_count,
                OptimizationTarget.EML_COUNT: metrics.eml_count,
                OptimizationTarget.EVALUATION_COST: metrics.estimated_evaluation_cost,
            }.get(target, metrics.node_count)
            return float(primary), metrics.node_count, repr(candidate)

        return min(alternatives, key=cost)


def _rewrite_everywhere(
    expression: Expression, rule: DeclarativeRule, assumptions: Assumptions
) -> tuple[Expression, ...]:
    replacements: list[Expression] = []
    at_root = rule.apply(expression, assumptions)
    if at_root is not None:
        replacements.append(at_root)
    descendants = children(expression)
    for index, child in enumerate(descendants):
        for replacement in _rewrite_everywhere(child, rule, assumptions):
            updated = list(descendants)
            updated[index] = replacement
            replacements.append(rebuild(expression, tuple(updated)))
    return tuple(replacements)
