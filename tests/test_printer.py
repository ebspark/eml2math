from eml2math import Divide, Exp, Power, Variable, to_latex, to_text, to_unicode


def test_renderers() -> None:
    expression = Power(Variable("x"), 2) + Exp(Variable("y"))
    assert to_text(expression) == "x^2 + e^(y)"
    assert to_unicode(expression) == "x² + e^(y)"
    assert to_latex(expression) == "x^{2} + e^{y}"


def test_printer_preserves_nested_operation_grouping() -> None:
    expression = Divide(Variable("x") + 1, Variable("y") - 1)
    assert to_text(expression) == "(x + 1) / (y - 1)"
    assert to_latex(expression) == "\\frac{x + 1}{y - 1}"
