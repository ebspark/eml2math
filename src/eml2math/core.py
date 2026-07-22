"""Canonical representation, deterministic fingerprints, and complexity data.

This module deliberately has no parser or rewrite dependency.  It is the
stable boundary for storage, caches, identity packs, and future e-graph work.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from hashlib import blake2b
from typing import cast

from eml2math.ast import (
    EML,
    Add,
    Binary,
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

__all__ = [
    "Complexity",
    "canonicalize",
    "children",
    "complexity",
    "deserialize",
    "expression_key",
    "fingerprint",
    "rebuild",
    "serialize",
]


@dataclass(frozen=True, slots=True)
class Complexity:
    """Structural metrics used by optimizers, benchmarks, and research tools."""

    node_count: int
    unique_node_count: int
    eml_count: int
    depth: int
    estimated_evaluation_cost: float


_COSTS = {
    Constant: 0.0,
    Variable: 0.0,
    Add: 1.0,
    Subtract: 1.0,
    Multiply: 1.2,
    Divide: 2.0,
    Power: 8.0,
    Negate: 0.2,
    EML: 22.0,
    Function: 10.0,
}


def children(expression: Expression) -> tuple[Expression, ...]:
    """Return immediate children without exposing AST implementation details."""
    match expression:
        case Binary(left=left, right=right):
            return left, right
        case Negate(operand=operand) | Function(argument=operand):
            return (operand,)
        case _:
            return ()


def rebuild(expression: Expression, descendants: tuple[Expression, ...]) -> Expression:
    """Recreate an expression with replacement children."""
    match expression, descendants:
        case Binary(), (left, right):
            return type(expression)(left, right)
        case Negate(), (operand,):
            return Negate(operand)
        case Function(name=name), (argument,):
            return Function(name, argument)
        case _, ():
            return expression
        case _:
            raise ValueError("Incorrect child count for expression")


def expression_key(expression: Expression) -> tuple[object, ...]:
    """Produce a stable total ordering key independent of dataclass ``repr``."""
    match expression:
        case Constant(value=value):
            return ("constant", value.hex())
        case Variable(name=name):
            return ("variable", name)
        case Function(name=name, argument=argument):
            return ("function", name, expression_key(argument))
        case Negate(operand=operand):
            return ("negate", expression_key(operand))
        case Binary(left=left, right=right):
            return (
                type(expression).__name__.lower(),
                expression_key(left),
                expression_key(right),
            )
        case _:
            raise TypeError(f"Unknown expression type: {type(expression).__name__}")


def _flatten(
    expression: Expression, node_type: type[Add] | type[Multiply]
) -> list[Expression]:
    if isinstance(expression, node_type):
        return _flatten(expression.left, node_type) + _flatten(
            expression.right, node_type
        )
    return [expression]


def _fold(node_type: type[Add] | type[Multiply], terms: list[Expression]) -> Expression:
    result = terms[0]
    for term in terms[1:]:
        result = node_type(result, term)
    return result


def canonicalize(expression: Expression) -> Expression:
    """Normalize child order and associativity for commutative core operations.

    It intentionally does not distribute, cancel, or make domain-sensitive
    algebraic assumptions.  Consequently it is suitable as a cache key and
    deterministic identity-pack representation.
    """
    descendants = tuple(canonicalize(child) for child in children(expression))
    expression = rebuild(expression, descendants)
    if isinstance(expression, (Add, Multiply)):
        node_type = type(expression)
        terms = [canonicalize(term) for term in _flatten(expression, node_type)]
        terms.sort(key=expression_key)
        return _fold(node_type, terms)
    return expression


def serialize(expression: Expression) -> dict[str, object]:
    """Create a JSON-safe, versionable structural representation."""
    expression = canonicalize(expression)
    match expression:
        case Constant(value=value):
            return {"kind": "constant", "value": value.hex()}
        case Variable(name=name):
            return {"kind": "variable", "name": name}
        case Function(name=name, argument=argument):
            return {"kind": "function", "name": name, "argument": serialize(argument)}
        case Negate(operand=operand):
            return {"kind": "negate", "operand": serialize(operand)}
        case Binary(left=left, right=right):
            return {
                "kind": type(expression).__name__.lower(),
                "left": serialize(left),
                "right": serialize(right),
            }
        case _:
            raise TypeError(f"Unknown expression type: {type(expression).__name__}")


def deserialize(payload: dict[str, object]) -> Expression:
    """Restore an AST from :func:`serialize` output.

    The payload format is intentionally small and stable enough for identity
    packs; unknown node kinds are rejected rather than guessed.
    """
    kind = payload["kind"]
    if kind == "constant":
        return Constant(float.fromhex(str(payload["value"])))
    if kind == "variable":
        return Variable(str(payload["name"]))
    if kind == "function":
        argument = cast(dict[str, object], payload["argument"])
        return Function(str(payload["name"]), deserialize(argument))
    if kind == "negate":
        operand = cast(dict[str, object], payload["operand"])
        return Negate(deserialize(operand))
    node_types: dict[str, type[Binary]] = {
        "add": Add,
        "subtract": Subtract,
        "multiply": Multiply,
        "divide": Divide,
        "power": Power,
        "eml": EML,
    }
    try:
        node_type = node_types[str(kind)]
        left = cast(dict[str, object], payload["left"])
        right = cast(dict[str, object], payload["right"])
        return node_type(deserialize(left), deserialize(right))
    except KeyError as exc:
        raise ValueError(f"Unknown expression payload kind: {kind!r}") from exc


def fingerprint(expression: Expression, *, digest_size: int = 16) -> str:
    """Return a deterministic BLAKE2 structural fingerprint.

    This is a content identifier, not a proof that two arbitrary expressions
    are algebraically equivalent.
    """
    payload = json.dumps(serialize(expression), sort_keys=True, separators=(",", ":"))
    return blake2b(payload.encode("utf-8"), digest_size=digest_size).hexdigest()


def complexity(expression: Expression) -> Complexity:
    """Measure tree size, DAG size, EML count, depth, and rough runtime cost."""
    seen: set[Expression] = set()

    def visit(node: Expression) -> tuple[int, int, float]:
        child_values = [visit(child) for child in children(node)]
        return (
            1 + sum(value[0] for value in child_values),
            1 + max((value[1] for value in child_values), default=0),
            _COSTS[type(node)] + sum(value[2] for value in child_values),
        )

    def count_eml(node: Expression) -> int:
        seen.add(node)
        return int(isinstance(node, EML)) + sum(
            count_eml(child) for child in children(node)
        )

    nodes, depth, cost = visit(expression)
    eml_count = count_eml(expression)
    return Complexity(nodes, len(seen), eml_count, depth, cost)
