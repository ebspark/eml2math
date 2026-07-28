"""Expand any exp-log AST into pure EML — the receipt for the notation.

The library and searcher write functions in readable elementary notation
(``+``, ``*``, ``exp``, ``ln``, constants); the claim licensing that
shorthand is the handoff theorem: eml + seed 1 generates the whole
exp-log class.  :func:`expand` makes the claim mechanical, rewriting an
arbitrary tree over that notation into a term whose only operation nodes
are ``EML`` applications over variables and the literal constants 0/1,
via the verified construction dictionary in
:mod:`eml2math.constructions`.

Constants are realized exactly: every finite IEEE double is a dyadic
rational ``p / 2**k``, so it expands as a double-and-add binary
construction of ``p`` divided (``divq``) by one of ``2**k`` — ``O(bits)``
eml calls for any float, with ``e`` recognized as ``eml(1, 1)``.

Expansions share subtrees by reference (the constructions convention):
in-memory terms stay small while the mathematical tree explodes, so all
walks here are memoized, and :func:`expanded_calls` returns the full
tree-expansion call count as an exact (often astronomically large)
integer.
"""

from __future__ import annotations

import math

from eml2math import constructions as c
from eml2math.ast import (
    EML,
    Add,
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

__all__ = ["expand", "is_pure_eml", "unique_calls", "expanded_calls"]

_ZERO = Constant(0.0)
_ONE = Constant(1.0)

_FUNCTIONS = {
    "exp": c.exp,
    "log": c.ln,
    "sqrt": c.sqrt,
}


def _integer(n: int) -> Expression:
    """``n >= 1`` by binary double-and-add from the seed 1."""
    tree = _ONE
    for bit in bin(n)[3:]:
        tree = c.add(tree, tree)
        if bit == "1":
            tree = c.add(tree, _ONE)
    return tree


def _constant(value: float) -> Expression:
    if value == 0.0:
        return _ZERO
    if value == 1.0:
        return _ONE
    if value == math.e:
        return c.e()
    if value < 0.0:
        return c.neg(_constant(-value))
    if not math.isfinite(value):
        raise ValueError(f"No eml realization for non-finite constant {value}")
    numerator, denominator = value.as_integer_ratio()
    tree = _integer(numerator)
    if denominator > 1:
        tree = c.divq(tree, _integer(denominator))
    return tree


def expand(expression: Expression) -> Expression:
    """Rewrite to pure EML over variables and the literal constants 0/1."""
    memo: dict[int, Expression] = {}

    def go(node: Expression) -> Expression:
        cached = memo.get(id(node))
        if cached is not None:
            return cached
        match node:
            case Variable():
                result: Expression = node
            case Constant(value=value):
                result = _constant(value)
            case EML(left=left, right=right):
                result = EML(go(left), go(right))
            case Negate(operand=operand):
                result = c.neg(go(operand))
            case Add(left=left, right=right):
                result = c.add(go(left), go(right))
            case Subtract(left=left, right=right):
                result = c.sub(go(left), go(right))
            case Multiply(left=left, right=right):
                result = c.mul(go(left), go(right))
            case Divide(left=left, right=right):
                result = c.div(go(left), go(right))
            case Power(left=left, right=right):
                result = c.power(go(left), go(right))
            case Function(name=name, argument=argument) if name in _FUNCTIONS:
                result = _FUNCTIONS[name](go(argument))
            case _:
                raise ValueError(
                    f"No eml realization for {type(node).__name__}"
                )
        memo[id(node)] = result
        return result

    return go(expression)


def is_pure_eml(expression: Expression) -> bool:
    """Only EML nodes, variables, and the literal constants 0/1."""
    seen: set[int] = set()
    stack = [expression]
    while stack:
        node = stack.pop()
        if id(node) in seen:
            continue
        seen.add(id(node))
        match node:
            case EML(left=left, right=right):
                stack.append(left)
                stack.append(right)
            case Variable():
                pass
            case Constant(value=value):
                if value not in (0.0, 1.0):
                    return False
            case _:
                return False
    return True


def unique_calls(expression: Expression) -> int:
    """Distinct EML applications in the shared-subtree term (DAG size)."""
    seen: set[int] = set()
    count = 0
    stack = [expression]
    while stack:
        node = stack.pop()
        if id(node) in seen:
            continue
        seen.add(id(node))
        if isinstance(node, EML):
            count += 1
            stack.append(node.left)
            stack.append(node.right)
    return count


def expanded_calls(expression: Expression) -> int:
    """EML applications in the fully written-out tree (exact big integer)."""
    memo: dict[int, int] = {}

    def go(node: Expression) -> int:
        cached = memo.get(id(node))
        if cached is not None:
            return cached
        if isinstance(node, EML):
            result = 1 + go(node.left) + go(node.right)
        else:
            result = 0
        memo[id(node)] = result
        return result

    return go(expression)
