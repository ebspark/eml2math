from eml2math import EML, Exp, Variable, verify_equivalent


def test_verifier_accepts_exact_identity() -> None:
    x, y = Variable("x"), Variable("y")
    result = verify_equivalent(EML(x, Exp(y)), Exp(x) - y, samples=25)
    assert result.equivalent
    assert result.valid_samples == 25


def test_verifier_rejects_non_identity() -> None:
    x = Variable("x")
    result = verify_equivalent(Exp(x), x, samples=20)
    assert not result.equivalent
    assert result.counterexample is not None
