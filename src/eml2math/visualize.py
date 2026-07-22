"""Portable AST/DAG and rewrite-history visualizations without UI dependencies."""

from __future__ import annotations

from collections.abc import Iterable

from eml2math.ast import Constant, Expression, Function, Variable
from eml2math.core import children
from eml2math.rewrite import RewriteStep


def _label(expression: Expression) -> str:
    if isinstance(expression, Constant):
        return str(expression.value)
    if isinstance(expression, Variable):
        return expression.name
    if isinstance(expression, Function):
        return expression.name
    return type(expression).__name__


def to_mermaid(expression: Expression, *, dag: bool = False) -> str:
    """Return a Mermaid flowchart for an AST or structurally shared DAG."""
    lines = ["flowchart TD"]
    seen: dict[object, str] = {}
    counter = 0

    def visit(node: Expression) -> str:
        nonlocal counter
        key: object = node if dag else id(node)
        if key in seen:
            return seen[key]
        identifier = f"n{counter}"
        counter += 1
        seen[key] = identifier
        lines.append(f'  {identifier}["{_label(node)}"]')
        for child in children(node):
            child_id = visit(child)
            lines.append(f"  {identifier} --> {child_id}")
        return identifier

    visit(expression)
    return "\n".join(lines)


def to_graphviz(expression: Expression, *, dag: bool = False) -> str:
    """Return Graphviz DOT for integration with Graphviz renderers."""
    lines = ["digraph expression {", "  rankdir=TB;"]
    seen: dict[object, str] = {}
    counter = 0

    def visit(node: Expression) -> str:
        nonlocal counter
        key: object = node if dag else id(node)
        if key in seen:
            return seen[key]
        identifier = f"n{counter}"
        counter += 1
        seen[key] = identifier
        lines.append(f'  {identifier} [label="{_label(node)}"];')
        for child in children(node):
            child_id = visit(child)
            lines.append(f"  {identifier} -> {child_id};")
        return identifier

    visit(expression)
    lines.append("}")
    return "\n".join(lines)


def history_to_mermaid(steps: Iterable[RewriteStep]) -> str:
    """Return a linear graph of a simplification trace."""
    lines = ["flowchart LR"]
    for index, step in enumerate(steps):
        lines.append(f'  s{index}["{step.rule}"]')
        if index:
            lines.append(f"  s{index - 1} --> s{index}")
    return "\n".join(lines)
