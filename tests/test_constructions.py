"""Numerical checks for the pure-EML handoff builders.

Sample points respect the float64 viability windows documented in
``docs/handoff.md``: the encodings are exact, but their towers overflow
binary64 outside small ranges, and that behavior is itself part of the
verified handoff record.
"""

import math

import pytest

from eml2math import Variable, constructions, decompile, evaluate
from eml2math.ast import Constant
from eml2math.evaluate import EvaluationError

A, B, S, T = Variable("a"), Variable("b"), Variable("s"), Variable("t")


def _close(actual: float, expected: float, tolerance: float = 1e-9) -> bool:
    return abs(actual - expected) <= tolerance * max(1.0, abs(expected))


def test_exp_ln_and_constants() -> None:
    assert _close(evaluate(constructions.exp(T), {"t": 2.0}), math.exp(2.0))
    assert _close(evaluate(constructions.ln(T), {"t": 3.0}), math.log(3.0))
    assert _close(evaluate(constructions.e()), math.e)
    assert evaluate(constructions.zero()) == 0.0
    assert _close(evaluate(constructions.half()), 0.5)


def test_ln_domain_is_positive_reals() -> None:
    with pytest.raises(EvaluationError):
        evaluate(constructions.ln(T), {"t": -1.0})
    with pytest.raises(EvaluationError):
        evaluate(constructions.ln(Constant(0.0)))


def test_splitter_is_at_least_one() -> None:
    for s in (-6.0, -1.0, 0.0, 1.0, 4.0):
        value = evaluate(constructions.q(S), {"s": s})
        assert _close(value, math.exp(s) - s)
        assert value >= 1.0


def test_total_addition_on_a_grid() -> None:
    for a in (-4.0, -1.0, 0.0, 1.5, 3.0, 6.0):
        for b in (-5.0, -0.5, 0.0, 2.25, 5.0):
            got = evaluate(constructions.add(A, B), {"a": a, "b": b})
            assert _close(got, a + b), (a, b, got)


def test_add_one_liner_matches_add() -> None:
    got = evaluate(constructions.add_one_liner(A, B), {"a": 1.5, "b": -2.25})
    assert got == -0.75


def test_negation_and_subtraction() -> None:
    for t in (-3.0, 0.0, 2.5):
        assert _close(evaluate(constructions.neg(T), {"t": t}), -t)
    for a, b in ((3.5, -1.25), (-2.0, -4.5), (0.0, 6.0)):
        assert _close(evaluate(constructions.sub(A, B), {"a": a, "b": b}), a - b)
    # The tower form is exact but loses ~0.434 * exp(a) digits, and its
    # interior ADD(Q(a), b) caps float64 viability near Q(a) <= 6.5.
    got = evaluate(constructions.sub_tower(A, B), {"a": 1.5, "b": 0.75})
    assert _close(got, 0.75, tolerance=2e-5)


def test_total_multiplication_covers_all_signs() -> None:
    for x in (-0.6, -0.3, 0.0, 0.25, 0.6):
        for y in (-0.6, -0.3, 0.0, 0.25, 0.6):
            got = evaluate(constructions.mul(A, B), {"a": x, "b": y})
            assert _close(got, x * y, tolerance=1e-9), (x, y, got)


def test_division_powers_and_roots() -> None:
    for s, r in ((-1.0, 0.5), (0.5, 2.0), (1.5, 7.0)):
        assert _close(evaluate(constructions.divq(S, T), {"s": s, "t": r}), s / r)
    assert _close(evaluate(constructions.div(S, T), {"s": 0.3, "t": -1.0}), -0.3)
    assert _close(evaluate(constructions.power(A, B), {"a": 1.5, "b": 0.5}), 1.5**0.5)
    assert _close(evaluate(constructions.power(A, B), {"a": 0.7, "b": -0.6}), 0.7**-0.6)
    assert _close(evaluate(constructions.sqrt(Constant(2.0))), math.sqrt(2.0))
    assert _close(
        evaluate(constructions.logb(Constant(1.2), Constant(0.4))),
        math.log(1.2) / math.log(0.4),
        tolerance=1e-8,
    )


def test_reciprocal_window_is_negative_only() -> None:
    # Handoff R19: float64 inv is viable for NO positive argument, only a
    # narrow negative window; the natural domain is still exactly t != 0.
    for t in (-1.2, -1.0, -0.8):
        assert _close(evaluate(constructions.inv(T), {"t": t}), 1.0 / t)
    for t in (1.0, 0.5, -0.5):
        with pytest.raises(EvaluationError):
            evaluate(constructions.inv(T), {"t": t})


def test_analytic_extras() -> None:
    assert _close(evaluate(constructions.sigmoid(T), {"t": 1.0}), 1 / (1 + math.e**-1))
    assert _close(evaluate(constructions.gauss(T), {"t": 0.5}), math.exp(-0.25))


def test_lse_decompiles_to_a_smooth_max() -> None:
    tree = constructions.lse(A, B, Constant(3.0))
    readable = decompile(tree).expression
    got = evaluate(readable, {"a": 1.0, "b": 0.9})
    want = math.log(math.exp(3.0) + math.exp(2.7)) / 3.0
    assert _close(got, want)


def test_hyperbolics_are_exact_but_not_float64_viable() -> None:
    # cosh's interior DIVQ numerator is always >= 2, so exp(exp(numerator))
    # overflows binary64 for every t; decompiling first sidesteps the tower.
    references = {
        "cosh": (constructions.cosh(T), math.cosh(0.5)),
        "sinh": (constructions.sinh(T), math.sinh(0.5)),
        "tanh": (constructions.tanh(T), math.tanh(0.5)),
    }
    for name, (tree, expected) in references.items():
        with pytest.raises(EvaluationError):
            evaluate(tree, {"t": 0.5})
        readable = decompile(tree).expression
        assert _close(evaluate(readable, {"t": 0.5}), expected), name
