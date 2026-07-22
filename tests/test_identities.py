from eml2math import EML, Exp, Function, Subtract, Variable
from eml2math.identities import eml_of_exp, unfold_eml


def test_named_identities() -> None:
    x, y = Variable("x"), Variable("y")
    expression = EML(x, Exp(y))
    assert eml_of_exp(expression) == Subtract(Exp(x), y)
    assert unfold_eml(expression) == Subtract(Exp(x), Function("log", Exp(y)))
