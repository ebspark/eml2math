"""Exact decompilation outcomes for the handoff constructions."""

import math

import pytest

from eml2math import (
    Add,
    Assumptions,
    Constant,
    Divide,
    Exp,
    Log,
    Multiply,
    Negate,
    Power,
    Subtract,
    Variable,
    constructions,
    decompile,
    parse,
    recognition_rules,
)
from eml2math.ast import Expression
from eml2math.core import complexity
from eml2math.identities import IdentityDatabase
from eml2math.identities.handoff import handoff_database

A, B, S, T = Variable("a"), Variable("b"), Variable("s"), Variable("t")


def test_bootstrap_constructions_decompile_exactly() -> None:
    assert decompile(constructions.exp(T)).expression == Exp(T)
    assert decompile(constructions.ln(T)).expression == Log(T)
    assert decompile(constructions.q(S)).expression == Subtract(Exp(S), S)
    assert decompile(constructions.zero()).expression == Constant(0.0)
    assert decompile(constructions.e()).expression == Constant(math.e)


def test_field_arithmetic_decompiles_exactly() -> None:
    assert decompile(constructions.add(A, B)).expression == Add(A, B)
    assert decompile(constructions.neg(T)).expression == Negate(T)
    assert decompile(constructions.sub(A, B)).expression == Subtract(A, B)
    assert decompile(constructions.sub_tower(A, B)).expression == Subtract(A, B)
    assert decompile(constructions.mul(A, B)).expression == Multiply(A, B)
    assert decompile(constructions.divq(S, T)).expression == Divide(S, T)
    assert decompile(constructions.power(A, B)).expression == Power(A, B)


def test_compositions_decompile_without_dedicated_identities() -> None:
    # inv and div have no pack entry; they resolve through eml-mul/eml-divq
    # recognition plus the exact cancellation rules.
    assert decompile(constructions.inv(T)).expression == Divide(Constant(1.0), T)
    assert decompile(constructions.div(S, T)).expression == Divide(S, T)
    assert decompile(constructions.half()).expression == Constant(0.5)
    assert decompile(constructions.sqrt(A)).expression == Power(A, Constant(0.5))
    assert decompile(constructions.sigmoid(T)).expression == Divide(
        Constant(1.0), Add(Constant(1.0), Exp(Negate(T)))
    )
    assert decompile(constructions.gauss(T)).expression == Exp(Negate(Multiply(T, T)))


def test_one_liner_bootstraps_then_recognizes_add() -> None:
    result = decompile(constructions.add_one_liner(A, B))
    assert result.expression == Add(A, B)
    assert any(step.rule == "eml-zero" for step in result.recognized)
    assert any(step.rule == "eml-add" for step in result.recognized)


def test_nested_one_liners_decompile_exactly() -> None:
    nested = constructions.add_one_liner(constructions.add_one_liner(A, B), S)
    assert decompile(nested).expression == Add(Add(A, B), S)


def test_traces_name_the_identities() -> None:
    result = decompile(constructions.mul(A, B))
    assert [step.rule for step in result.recognized] == ["eml-mul"]
    assert result.simplified == ()


def test_recognition_order_is_largest_first() -> None:
    rules = recognition_rules(handoff_database())
    database = handoff_database()
    counts = [
        complexity(database.identities[rule.name].pattern).eml_count for rule in rules
    ]
    assert counts == sorted(counts, reverse=True)


def test_workhorse_shape_from_source_text() -> None:
    result = decompile(parse("eml(log(x), exp(y))"))
    assert result.expression == Subtract(Variable("x"), Variable("y"))


def test_exp_of_log_is_gated_on_positivity() -> None:
    expression = parse("exp(log(x))")
    assert decompile(expression).expression == expression
    proven = decompile(expression, assumptions=Assumptions(positive=frozenset({"x"})))
    assert proven.expression == Variable("x")


def test_hand_written_ln_bootstrap_decompiles_by_rules_alone() -> None:
    # An empty database disables recognition entirely, so the rule path
    # (eml-constant-left, inverses, subtraction chains) must land on log(t)
    # on its own.
    result = decompile(parse("eml(0, eml(eml(0, t), 1))"), database=IdentityDatabase())
    assert result.expression == Log(T)
    assert result.recognized == ()
    assert any(step.rule == "eml-constant-left" for step in result.simplified)


def test_deep_subtracted_sums_do_not_exhaust_iterations() -> None:
    right_nested: Expression = Variable("v0")
    left_nested: Expression = Variable("v0")
    for index in range(1, 300):
        term = Variable(f"v{index}")
        right_nested = Add(term, right_nested)
        left_nested = Add(left_nested, term)
    for spine in (right_nested, left_nested):
        result = decompile(Subtract(Variable("x"), spine))
        assert isinstance(result.expression, Expression)


def test_negative_constant_power_neither_matches_nor_crashes() -> None:
    # The eml-pow identity assumes a > 0; a literal violating constant must
    # not be recognized into Power(-2, 0.5), and nothing may crash.
    tree = constructions.power(Constant(-2.0), Constant(0.5))
    result = decompile(tree)
    assert not any(step.rule == "eml-pow" for step in result.recognized)
    assert result.expression != Power(Constant(-2.0), Constant(0.5))


def test_cli_decompile_flag(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from eml2math import cli

    monkeypatch.setattr("sys.argv", ["eml2math", "eml(log(x), exp(y))", "--decompile"])
    cli.main()
    assert capsys.readouterr().out.strip() == "x - y"
