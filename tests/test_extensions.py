from __future__ import annotations

import sys

import pytest

from eml2math import (
    EML,
    Add,
    Constant,
    Divide,
    Exp,
    Function,
    Multiply,
    Negate,
    Power,
    Subtract,
    Variable,
)
from eml2math.assumptions import Assumptions
from eml2math.cli import main
from eml2math.core import deserialize, rebuild, serialize
from eml2math.identities import Identity, IdentityDatabase
from eml2math.parser import from_sympy, to_sympy
from eml2math.plugins import PluginRegistry, load
from eml2math.search import find_subtrees, nearest_known_forms, similarity
from eml2math.verify import Interval, VerificationMode, interval_evaluate, verify


def test_assumption_proofs_are_conservative() -> None:
    assumptions = Assumptions(positive=frozenset({"p"}), nonzero=frozenset({"n"}))
    assert assumptions.proves_positive(Constant(1))
    assert assumptions.proves_positive(Variable("p"))
    assert assumptions.proves_positive(Exp(Variable("x")))
    assert not assumptions.proves_positive(Variable("x"))
    assert assumptions.proves_nonzero(Constant(1))
    assert assumptions.proves_nonzero(Variable("n"))
    assert assumptions.proves_nonzero(Variable("p"))
    assert not assumptions.proves_nonzero(Constant(0))


def test_core_serialization_handles_every_builtin_node() -> None:
    x, y = Variable("x"), Variable("y")
    expressions = (
        Constant(1.5),
        x,
        Function("sin", x),
        Negate(x),
        Add(x, y),
        Subtract(x, y),
        Multiply(x, y),
        Divide(x, y),
        Power(x, y),
        EML(x, Exp(y)),
    )
    for expression in expressions:
        assert deserialize(serialize(expression)) == expression
    with pytest.raises(ValueError):
        deserialize({"kind": "future-node"})
    with pytest.raises(ValueError):
        rebuild(x, (y,))


def test_search_and_plugin_registration() -> None:
    x, y = Variable("x"), Variable("y")
    expression = (x + y) * (x + y)
    assert find_subtrees(expression, x + y) == (x + y, x + y)
    assert similarity(expression, expression) == 1.0
    database = IdentityDatabase()
    identity = Identity("candidate", x + y, y + x)
    database.add(identity)
    assert nearest_known_forms(expression, database)[0].identity == identity

    class ExamplePlugin:
        name = "example"

        def register(self, registry: PluginRegistry) -> None:
            registry.parsers["example"] = lambda: expression
            registry.printers["example"] = lambda _: "example"
            registry.add_identity(identity)

    registry = load(ExamplePlugin())
    assert registry.parsers["example"]() == expression
    assert registry.identities == [identity]


def test_interval_backend_and_confidence_modes() -> None:
    x, y = Variable("x"), Variable("y")
    environment = {"x": Interval(0, 0), "y": Interval(0, 0)}
    assert interval_evaluate(EML(x, Exp(y)), environment) == Interval(1, 1)
    assert interval_evaluate((x + y) * (x - y), environment) == Interval(0, 0)
    assert interval_evaluate(Function("log", Exp(x)), environment) == Interval(0, 0)
    with pytest.raises(ValueError):
        interval_evaluate(Function("log", x), {"x": Interval(-1, 1)})
    report = verify(
        EML(x, Exp(y)),
        Exp(x) - y,
        modes=(VerificationMode.FLOAT, VerificationMode.ARBITRARY_PRECISION),
        samples=5,
    )
    assert report.equivalent and report.confidence == 1.0


def test_sympy_adapter_and_cli(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    sympy = pytest.importorskip("sympy")
    expression = sympy.exp(sympy.Symbol("x")) + sympy.Symbol("y")
    assert from_sympy(expression)
    assert str(to_sympy(EML(Variable("x"), Exp(Variable("y")))))
    monkeypatch.setattr(
        sys, "argv", ["eml2math", "eml(x, exp(y))", "--format", "latex"]
    )
    main()
    assert capsys.readouterr().out.strip() == "e^{x} - y"
