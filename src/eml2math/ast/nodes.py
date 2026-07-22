"""The parser-independent immutable expression tree used by eml2math."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from numbers import Real


class Expression:
    """Base class for an immutable symbolic expression."""

    def __add__(self, other: ExpressionLike) -> Expression:
        return Add(self, coerce(other))

    def __radd__(self, other: ExpressionLike) -> Expression:
        return Add(coerce(other), self)

    def __sub__(self, other: ExpressionLike) -> Expression:
        return Subtract(self, coerce(other))

    def __rsub__(self, other: ExpressionLike) -> Expression:
        return Subtract(coerce(other), self)

    def __mul__(self, other: ExpressionLike) -> Expression:
        return Multiply(self, coerce(other))

    def __rmul__(self, other: ExpressionLike) -> Expression:
        return Multiply(coerce(other), self)

    def __truediv__(self, other: ExpressionLike) -> Expression:
        return Divide(self, coerce(other))

    def __rtruediv__(self, other: ExpressionLike) -> Expression:
        return Divide(coerce(other), self)

    def __pow__(self, other: ExpressionLike) -> Expression:
        return Power(self, coerce(other))

    def __neg__(self) -> Expression:
        return Negate(self)


type ExpressionLike = Expression | Real


def coerce(value: ExpressionLike) -> Expression:
    """Convert a Python real number to a symbolic constant."""
    if isinstance(value, Expression):
        return value
    if isinstance(value, Real):
        return Constant(float(value))
    raise TypeError(f"Cannot use {type(value).__name__} as an expression")


@dataclass(frozen=True, slots=True)
class Constant(Expression):
    """A finite or floating-point numerical literal."""

    value: float

    def __post_init__(self) -> None:
        object.__setattr__(self, "value", float(self.value))


@dataclass(frozen=True, slots=True)
class Variable(Expression):
    """A named symbolic input."""

    name: str

    def __post_init__(self) -> None:
        if not self.name or not self.name.isidentifier():
            raise ValueError(f"Invalid variable name: {self.name!r}")


@dataclass(frozen=True, slots=True)
class Negate(Expression):
    operand: Expression

    def __post_init__(self) -> None:
        object.__setattr__(self, "operand", coerce(self.operand))


@dataclass(frozen=True, slots=True)
class Binary(Expression):
    left: Expression
    right: Expression

    def __post_init__(self) -> None:
        object.__setattr__(self, "left", coerce(self.left))
        object.__setattr__(self, "right", coerce(self.right))


@dataclass(frozen=True, slots=True)
class Add(Binary):
    pass


@dataclass(frozen=True, slots=True)
class Subtract(Binary):
    pass


@dataclass(frozen=True, slots=True)
class Multiply(Binary):
    pass


@dataclass(frozen=True, slots=True)
class Divide(Binary):
    pass


@dataclass(frozen=True, slots=True)
class Power(Binary):
    pass


@dataclass(frozen=True, slots=True)
class EML(Binary):
    """The EML operator: ``exp(left) - log(right)``."""


@dataclass(frozen=True, slots=True)
class Function(Expression):
    """An elementary function with one argument.

    The core evaluator accepts a deliberately small whitelist; custom consumers
    may give other names their own semantics.
    """

    name: str
    argument: Expression

    def __post_init__(self) -> None:
        object.__setattr__(self, "argument", coerce(self.argument))


def Exp(argument: ExpressionLike) -> Function:
    """Construct ``exp(argument)``."""
    return Function("exp", coerce(argument))


def Log(argument: ExpressionLike) -> Function:
    """Construct ``log(argument)``."""
    return Function("log", coerce(argument))


def walk(expression: Expression) -> Iterator[Expression]:
    """Yield an expression and all descendants in preorder."""
    yield expression
    match expression:
        case Negate(operand=operand) | Function(argument=operand):
            yield from walk(operand)
        case Binary(left=left, right=right):
            yield from walk(left)
            yield from walk(right)
