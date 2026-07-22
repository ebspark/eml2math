"""Hash-consed DAG construction for sharing equal subexpressions."""

from __future__ import annotations

from dataclasses import dataclass, field

from eml2math.ast import Expression
from eml2math.core import children, rebuild

__all__ = ["ExpressionDag", "common_subexpressions"]


@dataclass(slots=True)
class ExpressionDag:
    """Own an intern pool so structurally equal nodes use one object identity."""

    _pool: dict[Expression, Expression] = field(default_factory=dict)

    def intern(self, expression: Expression) -> Expression:
        """Return the shared equivalent node, recursively interning descendants."""
        rebuilt = rebuild(
            expression, tuple(self.intern(child) for child in children(expression))
        )
        return self._pool.setdefault(rebuilt, rebuilt)

    def build(self, expression: Expression) -> Expression:
        """Alias for :meth:`intern`, convenient at public call sites."""
        return self.intern(expression)

    @property
    def node_count(self) -> int:
        """Number of unique nodes currently interned by this DAG."""
        return len(self._pool)


def common_subexpressions(expression: Expression) -> dict[Expression, int]:
    """Return structural occurrence counts for repeated subexpressions."""
    counts: dict[Expression, int] = {}

    def visit(node: Expression) -> None:
        counts[node] = counts.get(node, 0) + 1
        for child in children(node):
            visit(child)

    visit(expression)
    return {node: count for node, count in counts.items() if count > 1}
