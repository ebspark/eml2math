from eml2math import (
    EML,
    Add,
    Exp,
    Multiply,
    Subtract,
    Variable,
    parse,
    simplify,
)
from eml2math.rewrite import RewriteRule, RuleRegistry
from eml2math.simplify import Simplifier


def test_eml_rewrites_to_readable_math() -> None:
    x, y = Variable("x"), Variable("y")
    assert simplify(EML(x, Exp(y))) == Subtract(Exp(x), y)
    assert simplify(EML(x, 1)) == Exp(x)


def test_constant_folding_neutral_rules_and_canonical_order() -> None:
    assert simplify(parse("(2 + 3) * 1 + 0")).value == 5
    assert simplify(parse("y + x")) == Add(Variable("x"), Variable("y"))


def test_common_factor() -> None:
    x, y, z = Variable("x"), Variable("y"), Variable("z")
    assert simplify(Add(Multiply(x, y), Multiply(x, z))) == Multiply(Add(y, z), x)


def test_custom_rule_registry() -> None:
    x, y = Variable("x"), Variable("y")
    registry = RuleRegistry()
    registry.register(
        RewriteRule(
            "replace-x",
            lambda expression: y if expression == x else None,
        )
    )
    assert Simplifier(registry=registry).simplify(x) == y
