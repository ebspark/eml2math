"""Unit tests for the structural positivity and nonzero provers."""

from eml2math import Add, Divide, Exp, Multiply, Power, Subtract, Variable
from eml2math.assumptions import Assumptions
from eml2math.ast import Constant, Function

POSITIVE_X = Assumptions(positive=frozenset({"x"}))


def test_splitter_shape_is_provably_positive() -> None:
    s = Add(Variable("u"), Variable("v"))
    assert Assumptions().proves_positive(Subtract(Exp(s), s))
    assert not Assumptions().proves_positive(Subtract(Exp(s), Variable("u")))


def test_positive_closure_under_arithmetic() -> None:
    x, e = Variable("x"), Exp(Variable("t"))
    assert POSITIVE_X.proves_positive(Add(x, e))
    assert POSITIVE_X.proves_positive(Multiply(x, e))
    assert POSITIVE_X.proves_positive(Divide(e, x))
    assert POSITIVE_X.proves_positive(Power(x, Variable("t")))
    assert POSITIVE_X.proves_positive(Function("sqrt", x))
    assert Assumptions().proves_positive(Function("cosh", Variable("t")))
    assert not Assumptions().proves_positive(Add(Variable("y"), e))
    assert not Assumptions().proves_positive(Power(Variable("y"), Constant(2.0)))


def test_nonzero_falls_back_to_positivity() -> None:
    assert Assumptions().proves_nonzero(Subtract(Exp(Variable("s")), Variable("s")))
    assert Assumptions().proves_nonzero(Constant(-3.0))
    assert not Assumptions().proves_nonzero(Variable("y"))


def test_non_finite_constants_are_never_certified() -> None:
    for value in (float("nan"), float("inf"), float("-inf")):
        assert not Assumptions().proves_positive(Constant(value))
        assert not Assumptions().proves_nonzero(Constant(value))
