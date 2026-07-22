from eml2math import Constant, Variable


def test_ast_is_immutable_and_supports_python_operators() -> None:
    x = Variable("x")
    assert x + 1 == x + Constant(1)
    assert hash(x) == hash(Variable("x"))
