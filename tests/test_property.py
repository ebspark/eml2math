"""Property and fuzz regression tests for the public expression contract."""

from __future__ import annotations

import math
import random
from contextlib import suppress

from hypothesis import given
from hypothesis import strategies as st

from eml2math import EML, Constant, Exp, evaluate, parse
from eml2math.parser import ParseError


@given(st.floats(min_value=-5, max_value=5, allow_nan=False, allow_infinity=False))
def test_eml_exp_identity_is_numerically_stable_for_finite_inputs(value: float) -> None:
    expression = EML(Constant(value), Exp(Constant(value / 2)))
    assert math.isclose(
        evaluate(expression), math.exp(value) - value / 2, rel_tol=1e-12, abs_tol=1e-12
    )


def test_parser_fuzz_never_leaks_unexpected_exceptions() -> None:
    randomizer = random.Random(0)
    alphabet = "emlxyz012+-*/^(),. @"
    for _ in range(500):
        source = "".join(
            randomizer.choice(alphabet) for _ in range(randomizer.randrange(40))
        )
        with suppress(ParseError):
            parse(source)
