import math

import pytest

from eml2math import EvaluationError, evaluate, parse, variables


def test_evaluate_eml_and_function_composition() -> None:
    assert evaluate(parse("eml(0, exp(-2))")) == 3
    assert math.isclose(evaluate(parse("sin(pi / 2)")), 1.0)


def test_evaluate_reports_invalid_real_domains() -> None:
    with pytest.raises(EvaluationError):
        evaluate(parse("log(-1)"))
    with pytest.raises(EvaluationError):
        evaluate(parse("x"))


def test_variables_are_unique_and_stable() -> None:
    assert variables(parse("z + x * z + y")) == ("x", "y", "z")
