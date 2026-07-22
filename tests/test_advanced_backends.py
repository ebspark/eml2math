from __future__ import annotations

import math

from eml2math import EML, Add, Constant, Exp, Function, Variable
from eml2math.discovery import discover_identities
from eml2math.egraph import EGraph
from eml2math.parser import parse_latex
from eml2math.proving import ProofStatus, StructuralProver, SymPyProver
from eml2math.rewrite import DeclarativeRule, Wildcard
from eml2math.simplify import OptimizationTarget
from eml2math.verify import Interval, interval_evaluate


def test_latex_parser_handles_nested_math_grammar() -> None:
    x, y = Variable("x"), Variable("y")
    assert parse_latex(r"\frac{\sin^2{x}}{1+\sqrt[3]{y}}")
    assert parse_latex(r"\left(x+y\right)z") == (x + y) * Variable("z")
    assert parse_latex(r"\operatorname{eml}(x,\exp{y})") == EML(x, Exp(y))
    assert parse_latex(r"\log_{2}{x}") == Function("log", x) / Function(
        "log", Constant(2)
    )


def test_interval_backend_encloses_non_monotone_and_discontinuous_functions() -> None:
    environment = {"x": Interval(-math.pi, math.pi)}
    sine = interval_evaluate(Function("sin", Variable("x")), environment)
    cosine = interval_evaluate(Function("cos", Variable("x")), environment)
    tangent = interval_evaluate(Function("tan", Variable("x")), environment)
    assert sine.lower <= -1 <= sine.upper and sine.lower <= 1 <= sine.upper
    assert cosine.lower <= -1 <= cosine.upper and cosine.lower <= 1 <= cosine.upper
    assert tangent.lower == -math.inf and tangent.upper == math.inf
    assert interval_evaluate(Variable("x") ** 2, environment) == Interval(0, math.pi**2)


def test_egraph_extracts_a_lower_eml_equivalent() -> None:
    x, y = Variable("x"), Variable("y")
    a, b = Wildcard("a"), Wildcard("b")
    rule = DeclarativeRule("eml-exp", EML(a, Exp(b)), Exp(a) - b)
    original = EML(x, Exp(y))
    graph = EGraph()
    result = graph.saturate((original,), (rule,))
    assert result.saturated
    assert graph.equivalent(original, Exp(x) - y)
    assert graph.extract(original, OptimizationTarget.EML_COUNT) == Exp(x) - y


def test_proof_and_discovery_backends_are_explicit_about_evidence() -> None:
    x = Variable("x")
    assert StructuralProver().prove_equal(x + 1, 1 + x).status is ProofStatus.PROVED
    assert SymPyProver().prove_equal(x + 1, 1 + x).status is ProofStatus.PROVED
    discovered = discover_identities((x, Add(x, Constant(0))), samples=12)
    assert discovered[0].identity.confidence.value == "numerically_verified"
