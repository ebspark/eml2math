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

    @property
    def contains_zero(self) -> bool:
        """Whether zero belongs to this closed interval."""
        return self.lower <= 0 <= self.upper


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
    """Evaluate a conservative real interval, including trigonometric ranges.

    Functions with disconnected ranges are enclosed in one conservative hull.
    A tangent interval containing a pole becomes ``[-inf, inf]``; this preserves
    soundness while exposing the loss of useful precision to callers.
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
        case Function(name=name, argument=argument):
            return _interval_function(name, interval_evaluate(argument, environment))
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
        case Divide(left=left, right=right):
            numerator, denominator = interval_evaluate(
                left, environment
            ), interval_evaluate(right, environment)
            if denominator.contains_zero:
                return Interval(-math.inf, math.inf)
            reciprocal = Interval(1 / denominator.upper, 1 / denominator.lower)
            return _multiply_intervals(numerator, reciprocal)
        case Power(left=left, right=right):
            base, exponent = interval_evaluate(left, environment), interval_evaluate(
                right, environment
            )
            return _power_intervals(base, exponent)
        case _:
            raise ValueError(
                f"Interval backend does not support {type(expression).__name__}"
            )


def _multiply_intervals(first: Interval, second: Interval) -> Interval:
    values = (
        first.lower * second.lower,
        first.lower * second.upper,
        first.upper * second.lower,
        first.upper * second.upper,
    )
    return Interval(min(values), max(values))


def _interval_function(name: str, value: Interval) -> Interval:
    if name == "sqrt":
        if value.lower < 0:
            raise ValueError("sqrt interval crosses its real domain boundary")
        return Interval(math.sqrt(value.lower), math.sqrt(value.upper))
    if name == "abs":
        return Interval(
            0 if value.contains_zero else min(abs(value.lower), abs(value.upper)),
            max(abs(value.lower), abs(value.upper)),
        )
    if name in {"sin", "cos"}:
        function = math.sin if name == "sin" else math.cos
        period_start = math.pi / 2 if name == "sin" else 0.0
        values = [function(value.lower), function(value.upper)]
        first = math.ceil((value.lower - period_start) / math.pi)
        last = math.floor((value.upper - period_start) / math.pi)
        for index in range(first, last + 1):
            values.append(function(period_start + index * math.pi))
        return Interval(min(values), max(values))
    if name == "tan":
        first_pole = math.ceil((value.lower - math.pi / 2) / math.pi)
        last_pole = math.floor((value.upper - math.pi / 2) / math.pi)
        if first_pole <= last_pole:
            return Interval(-math.inf, math.inf)
        return Interval(math.tan(value.lower), math.tan(value.upper))
    monotone = {
        "sinh": math.sinh,
        "tanh": math.tanh,
        "asin": math.asin,
        "atan": math.atan,
        "asinh": math.asinh,
    }
    if name in monotone:
        if name == "asin" and (value.lower < -1 or value.upper > 1):
            raise ValueError("asin interval crosses its real domain boundary")
        return Interval(monotone[name](value.lower), monotone[name](value.upper))
    if name == "cosh":
        values = [math.cosh(value.lower), math.cosh(value.upper)]
        if value.contains_zero:
            values.append(1.0)
        return Interval(min(values), max(values))
    if name == "acos":
        if value.lower < -1 or value.upper > 1:
            raise ValueError("acos interval crosses its real domain boundary")
        return Interval(math.acos(value.upper), math.acos(value.lower))
    if name == "acosh":
        if value.lower < 1:
            raise ValueError("acosh interval crosses its real domain boundary")
        return Interval(math.acosh(value.lower), math.acosh(value.upper))
    if name == "atanh":
        if value.lower <= -1 or value.upper >= 1:
            raise ValueError("atanh interval crosses its real domain boundary")
        return Interval(math.atanh(value.lower), math.atanh(value.upper))
    raise ValueError(f"Interval backend does not support function {name!r}")


def _power_intervals(base: Interval, exponent: Interval) -> Interval:
    if exponent.lower == exponent.upper and exponent.lower.is_integer():
        power = int(exponent.lower)
        if power < 0 and base.contains_zero:
            return Interval(-math.inf, math.inf)
        values = [base.lower**power, base.upper**power]
        if power % 2 == 0 and base.contains_zero:
            values.append(0.0)
        return Interval(min(values), max(values))
    if base.lower <= 0:
        raise ValueError("non-integer interval powers require a positive base interval")
    values = [
        base.lower**exponent.lower,
        base.lower**exponent.upper,
        base.upper**exponent.lower,
        base.upper**exponent.upper,
    ]
    return Interval(min(values), max(values))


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
