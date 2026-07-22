"""The refereed EML construction dictionary as a portable identity pack.

Each identity pairs a pure-EML construction from :mod:`eml2math.constructions`
with its readable elementary form.  The equalities were proved and
adversarially refereed in the EML research handoff (2026-07-22) and machine
verified by a float64 suite plus a 3000-significant-digit mpmath suite; the
proof fields cite the handoff's identity labels (W1, S1, B1--B5, A1--A10).

Every equality holds on the EML pattern's natural domain, recorded in
``assumptions``.  Where the elementary replacement is defined more widely
(for example ``divq`` requires ``r > 0`` while ``s / r`` only needs
``r != 0``), rewriting the literal EML tree to the replacement preserves the
values everywhere the original was defined.
"""

from __future__ import annotations

import math
from pathlib import Path

from eml2math import constructions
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
    Power,
    Subtract,
    Variable,
)
from eml2math.identities.database import Confidence, Identity, IdentityDatabase

_SOURCE = "EML research handoff, EB + Claude session 2026-07-22 (EML_HANDOFF.md)"
_VERIFICATION = (
    "float64 suite within its viability window plus 3000-significant-digit "
    "mpmath suite, all PASS; independently re-derived by adversarial referees"
)


def _identity(
    name: str,
    pattern: Expression,
    replacement: Expression,
    *,
    proof: str,
    assumptions: tuple[str, ...] = (),
    tags: tuple[str, ...] = (),
) -> Identity:
    return Identity(
        name=name,
        pattern=pattern,
        replacement=replacement,
        assumptions=assumptions,
        proof=proof,
        verification=_VERIFICATION,
        confidence=Confidence.PROVEN,
        source=_SOURCE,
        tags=("eml-handoff", *tags),
    )


def handoff_identities() -> tuple[Identity, ...]:
    """Return the handoff dictionary; pattern variables are match slots."""
    a, b = Variable("a"), Variable("b")
    s, t = Variable("s"), Variable("t")
    x, y = Variable("x"), Variable("y")
    p, r = Variable("p"), Variable("r")
    return (
        _identity(
            "eml-w1",
            EML(Log(p), Exp(b)),
            Subtract(p, b),
            assumptions=("p > 0",),
            proof=(
                "W1: eml(log p, exp b) = exp(log p) - log(exp b) = p - b, the "
                "primitive (positive) - (real) subtraction shape."
            ),
            tags=("workhorse",),
        ),
        _identity(
            "eml-exp",
            constructions.exp(t),
            Exp(t),
            proof="B5: eml(t, 1) = exp(t) - log(1) = exp(t); total.",
        ),
        Identity(
            name="eml-e",
            pattern=constructions.e(),
            replacement=Constant(math.e),
            proof="B5 at t = 1: eml(1, 1) = e.",
            verification=(
                "exact as mathematics; the stored replacement is the float64 "
                "nearest to e, so the literal record agrees to ~16 digits only"
            ),
            confidence=Confidence.PROVEN,
            source=_SOURCE,
            tags=("eml-handoff",),
        ),
        _identity(
            "eml-zero",
            constructions.zero(),
            Constant(0.0),
            proof=(
                "B4: eml(1, eml(eml(1,1),1)) = e - log(exp(e)) = 0; the unique "
                "minimal 3-call construction of zero from the seed 1 (R12)."
            ),
        ),
        _identity(
            "eml-b1",
            EML(Constant(0.0), t),
            Subtract(Constant(1.0), Log(t)),
            assumptions=("t > 0",),
            proof="B1: eml(0, t) = exp(0) - log(t) = 1 - log(t).",
        ),
        _identity(
            "eml-ln",
            constructions.ln(t),
            Log(t),
            assumptions=("t > 0",),
            proof=(
                "B3 bootstrap: eml(0,t) = 1 - log t, then eml(., 1) = e/t, then "
                "eml(0, e/t) = log t; natural domain exactly t > 0; provably "
                "minimal at 3 calls (R13)."
            ),
        ),
        _identity(
            "eml-q",
            constructions.q(s),
            Subtract(Exp(s), s),
            proof=(
                "S1/S2: eml(s, eml(s,1)) = exp(s) - log(exp(s)) = exp(s) - s, "
                "and exp(s) - s >= 1 > 0 for every real s (positive splitting)."
            ),
            tags=("splitter",),
        ),
        _identity(
            "eml-add",
            constructions.add(a, b),
            Add(a, b),
            proof=(
                "A1: a + b = exp(a) - ((exp(a) - a) - b); both subtractions are "
                "W1 shapes and every interior log argument is strictly positive "
                "for all real a, b, so the term is total; exactly minimal at 9 "
                "calls (R14)."
            ),
        ),
        _identity(
            "eml-neg",
            constructions.neg(t),
            Negate(t),
            proof="A2: -t = 1 - (1 + t) via the B1 shape over add(1, t); total.",
        ),
        _identity(
            "eml-sub",
            constructions.sub(a, b),
            Subtract(a, b),
            proof="A4: a - b = a + (-b); total and numerically kind.",
        ),
        _identity(
            "eml-sub-tower",
            constructions.sub_tower(a, b),
            Subtract(a, b),
            proof=(
                "A3: a - b = exp(a) - ((exp(a) - a) + b); exact but loses about "
                "0.434 * exp(a) decimal digits when evaluated."
            ),
        ),
        _identity(
            "eml-ppos",
            constructions.ppos(p, r),
            Multiply(p, r),
            assumptions=("p > 0", "r > 0"),
            proof="A6: p * r = exp(log p + log r) on the positive quadrant.",
        ),
        _identity(
            "eml-dpos",
            constructions.dpos(p, r),
            Divide(p, r),
            assumptions=("p > 0", "r > 0"),
            proof="A7: p / r = exp(log p - log r) on the positive quadrant.",
        ),
        _identity(
            "eml-mul",
            constructions.mul(x, y),
            Multiply(x, y),
            proof=(
                "A5: with A = exp(x), B = exp(x) - x, C = exp(y), D = exp(y) - y "
                "(all strictly positive), x*y = (AC + BD) - (AD + BC); total on "
                "the plane, verified on the full sign grid."
            ),
        ),
        _identity(
            "eml-divq",
            constructions.divq(s, r),
            Divide(s, r),
            assumptions=("r > 0",),
            proof=(
                "A8: s / r = (A + B)/r - 2B/r with A = exp(s), B = exp(s) - s, "
                "for every real s and r > 0."
            ),
        ),
        _identity(
            "eml-pow",
            constructions.power(a, b),
            Power(a, b),
            assumptions=("a > 0",),
            proof="A10: a ** b = exp(b * log a) for a > 0 and every real b.",
        ),
    )


def handoff_database() -> IdentityDatabase:
    """Build the in-memory handoff identity database."""
    database = IdentityDatabase()
    for identity in handoff_identities():
        database.add(identity)
    return database


def handoff_pack_path() -> Path:
    """Location of the shipped JSON pack generated from this module."""
    return Path(__file__).resolve().parent / "packs" / "eml_handoff.json"


def export_handoff_pack(path: str | Path | None = None) -> Path:
    """Write the JSON pack artifact; returns the path written."""
    target = Path(path) if path is not None else handoff_pack_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    handoff_database().export_pack(target)
    return target
