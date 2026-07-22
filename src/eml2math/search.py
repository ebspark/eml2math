"""Lightweight structural search primitives for identity and discovery tools."""

from __future__ import annotations

from dataclasses import dataclass

from eml2math.ast import Expression
from eml2math.core import children, fingerprint
from eml2math.identities import Identity, IdentityDatabase
from eml2math.rewrite import Pattern, match


def find_subtrees(expression: Expression, pattern: Pattern) -> tuple[Expression, ...]:
    """Return every subtree that matches a declarative pattern."""
    matches: list[Expression] = []

    def visit(node: Expression) -> None:
        if match(pattern, node) is not None:
            matches.append(node)
        for child in children(node):
            visit(child)

    visit(expression)
    return tuple(matches)


def similarity(first: Expression, second: Expression) -> float:
    """Compute Jaccard similarity over structural fingerprints of subtrees."""

    def features(expression: Expression) -> set[str]:
        result = {fingerprint(expression)}
        for child in children(expression):
            result |= features(child)
        return result

    first_features, second_features = features(first), features(second)
    return len(first_features & second_features) / len(first_features | second_features)


@dataclass(frozen=True, slots=True)
class KnownForm:
    """An identity candidate ranked by its structural similarity to a query."""

    identity: Identity
    score: float


def nearest_known_forms(
    expression: Expression, database: IdentityDatabase, limit: int = 10
) -> tuple[KnownForm, ...]:
    """Rank known identities by similarity of their left-hand patterns."""
    ranked = [
        KnownForm(identity, similarity(expression, identity.pattern))
        for identity in database.identities.values()
    ]
    return tuple(
        sorted(ranked, key=lambda item: (-item.score, item.identity.name))[:limit]
    )
