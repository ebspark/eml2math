import math

import pytest

from eml2math import EML, Add, Function, ParseError, Power, Variable, parse


def test_parser_handles_eml_arithmetic_and_precedence() -> None:
    assert parse("eml(x, y) + 2 * z") == Add(
        EML(Variable("x"), Variable("y")), parse("2 * z")
    )
    assert parse("x^y^z") == Power(Variable("x"), Power(Variable("y"), Variable("z")))


def test_parser_handles_function_composition_and_constants() -> None:
    assert parse("exp(ln(x))") == Function("exp", Function("log", Variable("x")))
    assert parse("pi").value == math.pi


@pytest.mark.parametrize("source", ["", "eml(x)", "unknown(x)", "x + @"])
def test_parser_rejects_invalid_input(source: str) -> None:
    with pytest.raises(ParseError):
        parse(source)
