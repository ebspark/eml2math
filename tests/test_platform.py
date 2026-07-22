from pathlib import Path

from eml2math import EML, Exp, Variable, canonicalize, complexity, fingerprint
from eml2math.analysis import analyze_numerics
from eml2math.dag import ExpressionDag, common_subexpressions
from eml2math.identities import Confidence, Identity, IdentityDatabase
from eml2math.parser import parse_latex, parse_with_diagnostics
from eml2math.rewrite import DeclarativeRule, Wildcard, detect_conflicts
from eml2math.simplify import Simplifier
from eml2math.verify import VerificationMode, verify
from eml2math.visualize import history_to_mermaid, to_graphviz, to_mermaid


def test_canonical_fingerprint_dag_and_metrics() -> None:
    x, y = Variable("x"), Variable("y")
    assert canonicalize(y + x) == canonicalize(x + y)
    assert fingerprint(y + x) == fingerprint(x + y)
    repeated = (x + y) * (x + y)
    dag = ExpressionDag()
    shared = dag.build(repeated)
    assert shared.left is shared.right
    assert common_subexpressions(repeated)[x + y] == 2
    assert complexity(repeated).node_count == 7


def test_declarative_rules_trace_and_conflicts() -> None:
    x, y = Variable("x"), Variable("y")
    a, b = Wildcard("a"), Wildcard("b")
    identity = DeclarativeRule("eml-exp", EML(a, Exp(b)), Exp(a) - b)
    assert identity.apply(EML(x, Exp(y))) == Exp(x) - y
    simplifier = Simplifier()
    result = simplifier.simplify_with_trace(EML(x, Exp(y)))
    assert result.expression == Exp(x) - y
    assert result.steps
    conflict = DeclarativeRule("other", EML(a, Exp(b)), x)
    assert detect_conflicts((identity, conflict))[0].first == "eml-exp"


def test_identity_pack_and_searchable_metadata(tmp_path: Path) -> None:
    x, y = Variable("x"), Variable("y")
    identity = Identity(
        "eml-exp",
        EML(x, Exp(y)),
        Exp(x) - y,
        confidence=Confidence.PROVEN,
        source="definition",
    )
    database = IdentityDatabase()
    database.add(identity)
    path = tmp_path / "identities.json"
    database.export_pack(path)
    restored = IdentityDatabase.import_pack(path)
    assert restored.lookup(EML(x, Exp(y)))[0].name == "eml-exp"


def test_interchange_diagnostics_verification_analysis_and_visualization() -> None:
    x, y = Variable("x"), Variable("y")
    expression = EML(x, Exp(y))
    assert parse_latex(r"\frac{x}{y} + \ln(z)")
    _, diagnostic = parse_with_diagnostics("x + @")
    assert diagnostic is not None and diagnostic.column == 5
    report = verify(expression, Exp(x) - y, samples=8)
    assert report.equivalent
    assert report.modes[VerificationMode.SYMBOLIC].startswith("inconclusive")
    assert analyze_numerics(expression).cancellation_risk > 0
    assert "flowchart" in to_mermaid(expression)
    assert "digraph" in to_graphviz(expression)
    assert "flowchart" in history_to_mermaid(
        Simplifier().simplify_with_trace(expression).steps
    )
