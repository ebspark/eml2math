from eml2math import (
    Add,
    Divide,
    Exp,
    Multiply,
    Power,
    Subtract,
    Variable,
    constructions,
    decompile,
    evaluate,
    parse,
    to_latex,
    to_text,
    to_unicode,
)


def test_renderers() -> None:
    expression = Power(Variable("x"), 2) + Exp(Variable("y"))
    assert to_text(expression) == "x^2 + e^(y)"
    assert to_unicode(expression) == "x² + e^(y)"
    assert to_latex(expression) == "x^{2} + e^{y}"


def test_printer_preserves_nested_operation_grouping() -> None:
    expression = Divide(Variable("x") + 1, Variable("y") - 1)
    assert to_text(expression) == "(x + 1) / (y - 1)"
    assert to_latex(expression) == "\\frac{x + 1}{y - 1}"


def test_right_nested_non_associative_operands_reparse_to_the_same_value() -> None:
    x, y, z = Variable("x"), Variable("y"), Variable("z")
    environment = {"x": 7.0, "y": 4.0, "z": 2.0}
    cases = (
        Subtract(x, Subtract(y, z)),
        Subtract(x, Add(y, z)),
        Divide(x, Divide(y, z)),
        Divide(x, Multiply(y, z)),
        Power(Power(x, y), z),
    )
    for expression in cases:
        printed = to_text(expression)
        reparsed = evaluate(parse(printed), environment)
        assert reparsed == evaluate(expression, environment), printed


def test_decompiled_tanh_prints_faithfully() -> None:
    expression = decompile(constructions.tanh(Variable("t"))).expression
    reparsed = evaluate(parse(to_text(expression)), {"t": 0.5})
    assert abs(reparsed - evaluate(expression, {"t": 0.5})) < 1e-12
