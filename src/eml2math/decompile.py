"""Recognize verified EML constructions and rewrite them to readable math.

Decompilation runs in two phases.  First, *recognition* matches whole
handoff-dictionary constructions (see :mod:`eml2math.identities.handoff`)
against the raw tree, largest patterns first, so a 500-call multiplication
collapses to ``x * y`` in one step before its interior is disturbed.  Second,
a *simplification* pass extends the conservative default rules with exact
inverse and cancellation rewrites so hand-written or partially recognized
EML still reduces to elementary form.

Recognition happens before any local rewriting on purpose: bottom-up
simplification would rewrite a construction's interior and destroy the
literal pattern the dictionary needs to see.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from eml2math.assumptions import Assumptions
from eml2math.ast import (
    EML,
    Add,
    Constant,
    Divide,
    Exp,
    Expression,
    Log,
    Multiply,
    Negate,
    Subtract,
    Variable,
    walk,
)
from eml2math.core import children, complexity, rebuild
from eml2math.identities import Identity, IdentityDatabase
from eml2math.identities.handoff import handoff_database
from eml2math.rewrite import (
    DeclarativeRule,
    RewriteRule,
    RewriteStep,
    RuleRegistry,
    Wildcard,
    default_rules,
    positive,
)
from eml2math.rewrite.declarative import Bindings, Condition
from eml2math.simplify import Simplifier

_POSITIVITY_ASSUMPTION = re.compile(r"^(\w+) > 0$")

__all__ = [
    "DecompilationResult",
    "decompile",
    "decompiler_rules",
    "recognition_rules",
]


@dataclass(frozen=True, slots=True)
class DecompilationResult:
    """Readable expression plus the recognition and simplification traces."""

    expression: Expression
    recognized: tuple[RewriteStep, ...]
    simplified: tuple[RewriteStep, ...]


def _wildcardify(expression: Expression) -> Expression:
    """Turn every variable leaf into a matcher wildcard of the same name."""
    if isinstance(expression, Variable):
        return Wildcard(expression.name)
    descendants = children(expression)
    if not descendants:
        return expression
    return rebuild(expression, tuple(_wildcardify(child) for child in descendants))


def _assumption_guard(identity: Identity) -> Condition | None:
    """Reject a match whose bindings provably violate a recorded assumption.

    Only literal ``Constant`` bindings can be judged without a proof engine;
    symbolic bindings still match, which is the documented widening policy.
    """
    constrained = [
        matched.group(1)
        for assumption in identity.assumptions
        if (matched := _POSITIVITY_ASSUMPTION.match(assumption)) is not None
    ]
    if not constrained:
        return None

    def condition(bindings: Bindings, _: Assumptions) -> bool:
        for name in constrained:
            bound = bindings.get(name)
            if isinstance(bound, Constant) and bound.value <= 0:
                return False
        return True

    return condition


def recognition_rules(
    database: IdentityDatabase,
) -> tuple[DeclarativeRule, ...]:
    """Compile identities into wildcard rules, largest EML pattern first.

    Ordering by descending EML count is load-bearing: a construction's
    pattern must win before the smaller constructions it contains are
    replaced out from under it.  Note the sort computes ``complexity`` of
    every pattern; custom databases with extremely large shared-subtree
    patterns (for example a full ``constructions.tanh`` tree) will be slow
    here because tree walks expand shared nodes.
    """
    ranked = sorted(
        database.identities.values(),
        key=lambda identity: (-complexity(identity.pattern).eml_count, identity.name),
    )
    return tuple(
        DeclarativeRule(
            name=identity.name,
            pattern=_wildcardify(identity.pattern),
            replacement=_wildcardify(identity.replacement),
            condition=_assumption_guard(identity),
            description=identity.proof or "",
        )
        for identity in ranked
    )


def _recognize(
    expression: Expression,
    rules: tuple[DeclarativeRule, ...],
    steps: list[RewriteStep],
) -> Expression:
    """One top-down pass; children of a replacement are scanned in the same pass."""
    for rule in rules:
        candidate = rule.apply(expression)
        if candidate is not None:
            steps.append(RewriteStep(rule.name, expression, candidate))
            expression = candidate
            break
    descendants = children(expression)
    if not descendants:
        return expression
    return rebuild(
        expression, tuple(_recognize(child, rules, steps) for child in descendants)
    )


def _expand_constant_eml(expression: Expression) -> Expression | None:
    # eml(c, y) with numeric c is always the readable exp(c) - log(y).
    match expression:
        case EML(left=Constant() as left, right=right):
            return Subtract(Exp(left), Log(right))
        case _:
            return None


def _multiply_by_reciprocal(expression: Expression) -> Expression | None:
    # x * (1/y) -> x/y, both operand orders; domains agree (y != 0).
    match expression:
        case Multiply(left=left, right=Divide(left=Constant(value=1.0), right=right)):
            return Divide(left, right)
        case Multiply(left=Divide(left=Constant(value=1.0), right=right), right=left):
            return Divide(left, right)
        case _:
            return None


def _addends(expression: Expression) -> list[Expression]:
    """Left-to-right terms of an Add spine, iteratively (deep spines are legal)."""
    stack, terms = [expression], []
    while stack:
        node = stack.pop()
        if isinstance(node, Add):
            stack.append(node.right)
            stack.append(node.left)
        else:
            terms.append(node)
    return terms


def _subtract_right_spine(expression: Expression) -> Expression | None:
    # x - (y + z) -> (x - y) - z and x - (y - z) -> (x - y) + z, applied to
    # the whole right-hand spine in ONE rewrite so an n-term sum costs one
    # fixed-point iteration instead of n (which would exhaust the limit).
    match expression:
        case Subtract(left=result, right=Add() as right):
            for term in _addends(right):
                result = Subtract(result, term)
            return result
        case Subtract(left=first, right=Subtract(left=second, right=third)):
            return Add(Subtract(first, second), third)
        case _:
            return None


def _divide_common_factor(expression: Expression) -> Expression | None:
    # t / (t*y) -> 1/y (and the mirrored product order).  For the in-repo
    # use inv(t) = t/t^2 the domains agree exactly (t != 0 on both sides);
    # for y != t this erases t and widens the domain at t = 0, following the
    # documented Multiply(x, 0) -> 0 erasure precedent.
    match expression:
        case Divide(left=left, right=Multiply(left=first, right=second)) if (
            left == first
        ):
            return Divide(Constant(1.0), second)
        case Divide(left=left, right=Multiply(left=first, right=second)) if (
            left == second
        ):
            return Divide(Constant(1.0), first)
        case _:
            return None


_X, _Y, _Z = Wildcard("x"), Wildcard("y"), Wildcard("z")


def decompiler_rules() -> tuple[RewriteRule | DeclarativeRule, ...]:
    """The default conservative rules plus decompilation rewrites.

    The inverse and associativity rewrites are value-exact everywhere the
    input is defined.  The cancellation rewrites (``subtract-self``,
    ``cancel-added-*``, ``divide-common-factor``) erase a subexpression and
    may therefore widen the domain, following the stock
    ``Multiply(x, 0) -> 0`` erasure precedent.
    """
    return (
        *default_rules(),
        RewriteRule("eml-constant-left", _expand_constant_eml),
        DeclarativeRule("log-of-exp", Log(Exp(_X)), _X),
        DeclarativeRule(
            "exp-of-log",
            Exp(Log(_X)),
            _X,
            condition=positive("x"),
            description="exp(log x) = x whenever x is provably positive",
        ),
        RewriteRule("subtract-right-spine", _subtract_right_spine),
        DeclarativeRule("subtract-self", Subtract(_X, _X), Constant(0.0)),
        DeclarativeRule("zero-minus", Subtract(Constant(0.0), _X), Negate(_X)),
        DeclarativeRule("add-negated-right", Add(_X, Negate(_Y)), Subtract(_X, _Y)),
        DeclarativeRule("add-negated-left", Add(Negate(_X), _Y), Subtract(_Y, _X)),
        DeclarativeRule("cancel-added-right", Subtract(Add(_X, _Y), _Y), _X),
        DeclarativeRule("cancel-added-left", Subtract(Add(_X, _Y), _X), _Y),
        RewriteRule("multiply-by-reciprocal", _multiply_by_reciprocal),
        RewriteRule("divide-common-factor", _divide_common_factor),
    )


def decompile(
    expression: Expression,
    *,
    database: IdentityDatabase | None = None,
    assumptions: Assumptions | None = None,
    max_rounds: int = 64,
    max_iterations: int = 100,
) -> DecompilationResult:
    """Rewrite an EML tree to readable elementary form with a full trace.

    ``database`` defaults to the handoff dictionary; pass a custom database
    to recognize project-specific constructions as well.  ``max_iterations``
    is forwarded to the simplification phase for unusually deep results.

    Recognition is staged: constant-replacement identities (the ``zero``
    bootstrap) run to a fixed point first, so a construction spelled with
    bootstrapped constants becomes literal before the larger patterns that
    contain those constants are attempted.  Without this stage, one pass
    could rewrite a construction's fixed interior with smaller identities
    and orphan the enclosing pattern.  A constant identity whose own pattern
    is embedded in another pattern's fixed interior (``eml-e``'s
    ``eml(1, 1)`` appears inside every negation) is excluded from the
    bootstrap stage for exactly the same reason.
    """
    if database is None:
        database = handoff_database()
    rules = recognition_rules(database)
    patterns = {
        name: identity.pattern for name, identity in database.identities.items()
    }
    interior = {
        node
        for pattern in patterns.values()
        for node in walk(pattern)
        if node is not pattern
    }
    constant_rules = tuple(
        rule
        for rule in rules
        if isinstance(rule.replacement, Constant)
        and patterns[rule.name] not in interior
    )
    recognized: list[RewriteStep] = []
    for stage_rules in (constant_rules, rules):
        for _ in range(max_rounds):
            already = len(recognized)
            expression = _recognize(expression, stage_rules, recognized)
            if len(recognized) == already:
                break
    simplifier = Simplifier(
        registry=RuleRegistry(decompiler_rules()),
        max_iterations=max_iterations,
        assumptions=assumptions if assumptions is not None else Assumptions(),
    )
    result = simplifier.simplify_with_trace(expression)
    return DecompilationResult(result.expression, tuple(recognized), result.steps)
