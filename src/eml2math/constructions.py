"""Pure-EML builders for the verified handoff construction dictionary.

Every function returns a tree whose only operation nodes are ``EML``
applications over the caller's subexpressions and the literal constants ``0``
and ``1`` — the "math2eml" compiler direction.  The formulas are transcribed
from the refereed EML research handoff (2026-07-22), which established that
``eml(x, y) = exp(x) - log(y)`` together with the seed constant 1 generates
exactly the real elementary exp-log functions.

Numerical warning: the encodings are algebraically exact but route through
exponential towers, so float64 evaluation is viable only on small windows
(roughly ``a <= 6.5`` for :func:`add`, ``|x|, |y| <= 0.7`` for :func:`mul`,
and :func:`inv` works for **no** positive argument, only ``t`` in about
``[-1.3, -0.75]``).  Use :func:`eml2math.decompile.decompile` to recover the
readable form instead of evaluating deep trees numerically.

Structural warning: builders share subtrees by reference, so the in-memory
objects stay small while the *tree expansion* explodes — ``tanh`` expands to
tens of millions of tree nodes.  Unmemoized tree walks such as
``eml2math.core.complexity``, ``serialize``, and ``fingerprint`` are
infeasible on the largest compositions (``tanh``, ``logb``, ``lse``);
``decompile`` itself is safe because recognition collapses the tree first.
"""

from __future__ import annotations

from eml2math.ast import EML, Constant, Expression
from eml2math.ast.nodes import ExpressionLike, coerce

__all__ = [
    "add",
    "add_one_liner",
    "cosh",
    "div",
    "divq",
    "dpos",
    "e",
    "exp",
    "gauss",
    "half",
    "inv",
    "ln",
    "logb",
    "lse",
    "mul",
    "neg",
    "power",
    "ppos",
    "q",
    "sigmoid",
    "sinh",
    "sqrt",
    "sub",
    "sub_tower",
    "tanh",
    "zero",
]

_ZERO = Constant(0.0)
_ONE = Constant(1.0)


def exp(t: ExpressionLike) -> Expression:
    """``exp(t)`` as ``eml(t, 1)`` — one call."""
    return EML(coerce(t), _ONE)


def e() -> Expression:
    """The constant ``e`` as ``eml(1, 1)``."""
    return EML(_ONE, _ONE)


def zero() -> Expression:
    """``0`` from the seed 1 alone: ``eml(1, eml(eml(1, 1), 1))``.

    This 3-call bootstrap is the provably unique minimal construction of zero.
    The other builders use the literal constant ``0`` (the handoff's shared
    precomputed-constants convention); this term documents how it is earned.
    """
    return EML(_ONE, EML(EML(_ONE, _ONE), _ONE))


def ln(t: ExpressionLike) -> Expression:
    """``log(t)`` for ``t > 0`` via the 3-call bootstrap.

    ``eml(0, t) = 1 - log(t)``, then ``eml(., 1) = e/t``, then closing the
    loop recovers ``log(t)``; the natural domain is exactly ``t > 0``.
    """
    t = coerce(t)
    return EML(_ZERO, EML(EML(_ZERO, t), _ONE))


def q(s: ExpressionLike) -> Expression:
    """The positive splitter ``Q(s) = exp(s) - s >= 1`` as a 2-call term.

    ``s = exp(s) - Q(s)`` writes every real as a difference of two strictly
    positive quantities; this is the load-bearing lemma behind every total
    operation below.
    """
    s = coerce(s)
    return EML(s, EML(s, _ONE))


def add(a: ExpressionLike, b: ExpressionLike) -> Expression:
    """Total addition: ``a + b = exp(a) - ((exp(a) - a) - b)`` — 9 calls.

    Provably minimal; every interior logarithm argument is strictly positive
    for all real inputs, so the term is total on the plane.
    """
    a, b = coerce(a), coerce(b)
    return EML(a, exp(EML(ln(q(a)), exp(b))))


def neg(t: ExpressionLike) -> Expression:
    """Total negation: ``-t = 1 - (1 + t)`` — 11 calls."""
    return EML(_ZERO, exp(add(_ONE, coerce(t))))


def sub(a: ExpressionLike, b: ExpressionLike) -> Expression:
    """Total subtraction as ``add(a, neg(b))`` — the numerically kind form."""
    return add(coerce(a), neg(b))


def sub_tower(a: ExpressionLike, b: ExpressionLike) -> Expression:
    """Subtraction via ``exp(a) - (Q(a) + b)`` — fewer calls, explosive numerics.

    Exact, but evaluation loses about ``0.434 * exp(a)`` decimal digits;
    prefer :func:`sub` for anything numerical.
    """
    a = coerce(a)
    return EML(a, exp(add(q(a), coerce(b))))


def ppos(p: ExpressionLike, r: ExpressionLike) -> Expression:
    """``p * r`` for strictly positive ``p, r`` via ``exp(log p + log r)``."""
    return exp(add(ln(p), ln(r)))


def mul(x: ExpressionLike, y: ExpressionLike) -> Expression:
    """Total multiplication by splitting both factors into positives.

    With ``A = exp(x)``, ``B = Q(x)``, ``C = exp(y)``, ``D = Q(y)`` (all
    strictly positive), ``x*y = (AC + BD) - (AD + BC)``.
    """
    x, y = coerce(x), coerce(y)
    a, b_, c, d = exp(x), q(x), exp(y), q(y)
    return sub(add(ppos(a, c), ppos(b_, d)), add(ppos(a, d), ppos(b_, c)))


def dpos(p: ExpressionLike, r: ExpressionLike) -> Expression:
    """``p / r`` for strictly positive ``p, r`` via ``exp(log p - log r)``."""
    return exp(sub(ln(p), ln(r)))


def divq(s: ExpressionLike, r: ExpressionLike) -> Expression:
    """``s / r`` for any real ``s`` and ``r > 0``: ``(A+B)/r - 2B/r``."""
    s = coerce(s)
    a, b_ = exp(s), q(s)
    return sub(dpos(add(a, b_), r), dpos(add(b_, b_), r))


def inv(t: ExpressionLike) -> Expression:
    """``1 / t`` with natural domain exactly ``t != 0`` via ``t / (t * t)``.

    The total :func:`mul` is essential here: encoding ``t**2`` as
    ``exp(2 log t)`` would silently collapse the domain to ``t > 0``.
    """
    t = coerce(t)
    return divq(t, mul(t, t))


def div(s: ExpressionLike, t: ExpressionLike) -> Expression:
    """``s / t`` with natural domain exactly ``t != 0``."""
    return mul(coerce(s), inv(t))


def power(a: ExpressionLike, b: ExpressionLike) -> Expression:
    """``a ** b`` for ``a > 0`` via ``exp(b * log(a))``."""
    return exp(mul(coerce(b), ln(a)))


def half() -> Expression:
    """The exact constant ``1/2`` as ``divq(1, 1 + 1)``."""
    return divq(_ONE, add(_ONE, _ONE))


def sqrt(a: ExpressionLike) -> Expression:
    """``sqrt(a)`` for ``a > 0`` as ``a ** (1/2)``."""
    return power(a, half())


def cosh(t: ExpressionLike) -> Expression:
    """``cosh(t)`` as ``(exp(t) + exp(-t)) / 2``."""
    t = coerce(t)
    return divq(add(exp(t), exp(neg(t))), add(_ONE, _ONE))


def sinh(t: ExpressionLike) -> Expression:
    """``sinh(t)`` as ``cosh(t) - exp(-t)`` — avoids halving a signed value."""
    t = coerce(t)
    return sub(cosh(t), exp(neg(t)))


def tanh(t: ExpressionLike) -> Expression:
    """``tanh(t)`` as ``sinh(t) / cosh(t)``.

    Build-only in float64: the interior reciprocal of ``cosh >= 1`` sits in
    the empty float64 window, so evaluate this tree at high precision only.
    """
    t = coerce(t)
    return div(sinh(t), cosh(t))


def sigmoid(t: ExpressionLike) -> Expression:
    """``1 / (1 + exp(-t))``."""
    return divq(_ONE, add(_ONE, exp(neg(t))))


def gauss(t: ExpressionLike) -> Expression:
    """``exp(-t**2)``."""
    t = coerce(t)
    return exp(neg(mul(t, t)))


def logb(a: ExpressionLike, b: ExpressionLike) -> Expression:
    """``log(a) / log(b)`` — the base-``b`` logarithm."""
    return div(ln(a), ln(b))


def lse(a: ExpressionLike, b: ExpressionLike, k: ExpressionLike) -> Expression:
    """Smooth max for ``k > 0``: ``log(exp(k*a) + exp(k*b)) / k``.

    Within ``log(2)/k`` of ``max(a, b)``; the interior :func:`divq` requires
    the sharpness parameter ``k`` to be strictly positive.
    """
    k = coerce(k)
    return divq(ln(add(exp(mul(k, a)), exp(mul(k, b)))), k)


def add_one_liner(a: ExpressionLike, b: ExpressionLike) -> Expression:
    """The 15-call addition whose only leaves are ``a``, ``b``, and literal 1.

    Identical function to :func:`add`, but the constant 0 is spelled out via
    the :func:`zero` bootstrap instead of a literal, exactly as in the
    handoff's fully-expanded one-liner.
    """
    a, b = coerce(a), coerce(b)
    z = zero()
    inner = EML(z, EML(EML(z, EML(a, EML(a, _ONE))), _ONE))
    return EML(a, EML(EML(inner, EML(b, _ONE)), _ONE))
