"""Layered verification reports for exact and numerical EML identities."""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, localcontext
from enum import StrEnum

from eml2math.ast import (
    EML,
    Add,
    Constant,
    Divide,
    Expression,
    Function,
    Multiply,
    Negate,
    Power,
    Subtract,
    Variable,
)
from eml2math.core import canonicalize
from eml2math.verify.numeric import VerificationResult, verify_equivalent


class VerificationMode(StrEnum):
    """Verification backends currently provided by the dependency-free core."""

    SYMBOLIC = "symbolic"
    FLOAT = "float"
    ARBITRARY_PRECISION = "arbitrary_precision"
    INTERVAL = "interval"


@dataclass(frozen=True, slots=True)
class ConfidenceReport:
    """Evidence from one or more verification modes, never a proof by default."""

    equivalent: bool
    confidence: float
    modes: Mapping[VerificationMode, str]
    numeric: VerificationResult | None = None


@dataclass(frozen=True, slots=True)
class Interval:
    """Closed real interval used for coarse deterministic domain checks."""

    lower: float
    upper: float

    def __post_init__(self) -> None:
        if self.lower > self.upper:
            raise ValueError("Interval lower bound must not exceed upper bound")


def _decimal_evaluate(
    expression: Expression, environment: Mapping[str, Decimal]
) -> Decimal:
    match expression:
        case Constant(value=value):
            return Decimal.from_float(value)
        case Variable(name=name):
            return environment[name]
        case Negate(operand=operand):
            return -_decimal_evaluate(operand, environment)
        case EML(left=left, right=right):
            return (
                _decimal_evaluate(left, environment).exp()
                - _decimal_evaluate(right, environment).ln()
            )
        case Function(name="exp", argument=argument):
            return _decimal_evaluate(argument, environment).exp()
        case Function(name="log", argument=argument):
            return _decimal_evaluate(argument, environment).ln()
        case Function(name="sqrt", argument=argument):
            return _decimal_evaluate(argument, environment).sqrt()
        case Function(name="abs", argument=argument):
            return abs(_decimal_evaluate(argument, environment))
        case Add(left=left, right=right):
            return _decimal_evaluate(left, environment) + _decimal_evaluate(
                right, environment
            )
        case Subtract(left=left, right=right):
            return _decimal_evaluate(left, environment) - _decimal_evaluate(
                right, environment
            )
        case Multiply(left=left, right=right):
            return _decimal_evaluate(left, environment) * _decimal_evaluate(
                right, environment
            )
        case Divide(left=left, right=right):
            return _decimal_evaluate(left, environment) / _decimal_evaluate(
                right, environment
            )
        case Power(left=left, right=right):
            return _decimal_evaluate(left, environment) ** _decimal_evaluate(
                right, environment
            )
        case _:
            raise InvalidOperation(f"Decimal backend does not support {expression!r}")


def _high_precision_check(
    original: Expression, candidate: Expression, precision: int
) -> bool:
    from eml2math.evaluate import variables

    names = set(variables(original)) | set(variables(candidate))
    environment = {name: Decimal("1.25") for name in names}
    try:
        with localcontext() as context:
            context.prec = precision
            left = _decimal_evaluate(original, environment)
            right = _decimal_evaluate(candidate, environment)
            return abs(left - right) <= Decimal(10) ** (-(precision - 8))
    except (ArithmeticError, InvalidOperation, KeyError):
        return False


def interval_evaluate(
    expression: Expression, environment: Mapping[str, Interval]
) -> Interval:
    """Evaluate a conservative interval for monotone core EML operations.

    Non-monotone functions are intentionally rejected until a dedicated
    interval backend is installed through the plugin interface.
    """
    match expression:
        case Constant(value=value):
            return Interval(value, value)
        case Variable(name=name):
            return environment[name]
        case Negate(operand=operand):
            result = interval_evaluate(operand, environment)
            return Interval(-result.upper, -result.lower)
        case Function(name="exp", argument=argument):
            result = interval_evaluate(argument, environment)
            return Interval(math.exp(result.lower), math.exp(result.upper))
        case Function(name="log", argument=argument):
            result = interval_evaluate(argument, environment)
            if result.lower <= 0:
                raise ValueError("log interval crosses its real domain boundary")
            return Interval(math.log(result.lower), math.log(result.upper))
        case EML(left=left, right=right):
            left_range, right_range = interval_evaluate(
                left, environment
            ), interval_evaluate(right, environment)
            if right_range.lower <= 0:
                raise ValueError("EML second argument interval crosses zero")
            return Interval(
                math.exp(left_range.lower) - math.log(right_range.upper),
                math.exp(left_range.upper) - math.log(right_range.lower),
            )
        case Add(left=left, right=right):
            first, second = interval_evaluate(left, environment), interval_evaluate(
                right, environment
            )
            return Interval(first.lower + second.lower, first.upper + second.upper)
        case Subtract(left=left, right=right):
            first, second = interval_evaluate(left, environment), interval_evaluate(
                right, environment
            )
            return Interval(first.lower - second.upper, first.upper - second.lower)
        case Multiply(left=left, right=right):
            first, second = interval_evaluate(left, environment), interval_evaluate(
                right, environment
            )
            values = (
                first.lower * second.lower,
                first.lower * second.upper,
                first.upper * second.lower,
                first.upper * second.upper,
            )
            return Interval(min(values), max(values))
        case _:
            raise ValueError(
                f"Interval backend does not support {type(expression).__name__}"
            )


def verify(
    original: Expression,
    candidate: Expression,
    *,
    modes: tuple[VerificationMode, ...] = (
        VerificationMode.SYMBOLIC,
        VerificationMode.FLOAT,
        VerificationMode.ARBITRARY_PRECISION,
    ),
    samples: int = 100,
    precision: int = 50,
) -> ConfidenceReport:
    """Collect complementary verification evidence in a confidence report."""
    evidence: dict[VerificationMode, str] = {}
    numeric: VerificationResult | None = None
    successes = 0
    failures = 0
    for mode in modes:
        if mode is VerificationMode.SYMBOLIC:
            passed = canonicalize(original) == canonicalize(candidate)
            evidence[mode] = (
                "canonical forms match"
                if passed
                else "inconclusive: canonical forms differ"
            )
        elif mode is VerificationMode.FLOAT:
            numeric = verify_equivalent(original, candidate, samples=samples)
            passed = numeric.equivalent
            evidence[mode] = f"{numeric.valid_samples}/{samples} valid float samples"
        elif mode is VerificationMode.ARBITRARY_PRECISION:
            passed = _high_precision_check(original, candidate, precision)
            evidence[mode] = (
                f"{precision}-digit decimal probe"
                if passed
                else "decimal probe differed"
            )
        else:
            passed = None
            evidence[mode] = (
                "interval mode requires explicit intervals via interval_evaluate"
            )
        if passed is True:
            successes += 1
        elif passed is False and mode is not VerificationMode.SYMBOLIC:
            failures += 1
    equivalent = failures == 0 and successes > 0
    return ConfidenceReport(
        equivalent, successes / len(modes) if modes else 0.0, evidence, numeric
    )
