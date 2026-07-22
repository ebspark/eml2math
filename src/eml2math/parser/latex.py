"""Grammar-driven importer for conventional LaTeX mathematical expressions.

The parser targets mathematical LaTeX rather than arbitrary TeX documents: it
handles nested fractions, grouping, implicit products, powers/subscripts,
elementary functions, operator names, and EML notation without a TeX runtime.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass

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
from eml2math.parser.core import ParseError

_TOKEN = re.compile(
    r"\s*(?:"
    r"(?P<command>\\[A-Za-z]+|\\[,!;: ])|"
    r"(?P<number>(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)|"
    r"(?P<name>[A-Za-z_]\w*)|"
    r"(?P<operator>[+\-*/^_{}(),\[\]])"
    r")"
)
_IGNORED = frozenset({r"\,", r"\!", r"\;", r"\:", r"\ ", r"\left", r"\right"})
_FUNCTIONS = frozenset(
    {
        "exp",
        "log",
        "ln",
        "sin",
        "cos",
        "tan",
        "sqrt",
        "abs",
        "sinh",
        "cosh",
        "tanh",
        "asin",
        "acos",
        "atan",
        "asinh",
        "acosh",
        "atanh",
    }
)


@dataclass(frozen=True, slots=True)
class LatexToken:
    """One normalized math-mode token plus its source offset."""

    value: str
    position: int


def _tokenize(source: str) -> list[LatexToken]:
    tokens: list[LatexToken] = []
    position = 0
    while position < len(source):
        if source[position:].isspace():
            break
        match = _TOKEN.match(source, position)
        if match is None:
            invalid = position
            while invalid < len(source) and source[invalid].isspace():
                invalid += 1
            message = (
                f"Unsupported LaTeX character at position {invalid}: "
                f"{source[invalid]!r}"
            )
            raise ParseError(
                message,
                invalid,
            )
        value = (
            match.group("command")
            or match.group("number")
            or match.group("name")
            or match.group("operator")
        )
        position = match.end()
        if value in {r"\cdot", r"\times"}:
            value = "*"
        if value not in _IGNORED:
            tokens.append(LatexToken(value, match.start()))
    tokens.append(LatexToken("<end>", position))
    return tokens


class _LatexParser:
    def __init__(self, source: str) -> None:
        self.tokens = _tokenize(source)
        self.index = 0

    @property
    def current(self) -> LatexToken:
        return self.tokens[self.index]

    def consume(self, expected: str | None = None) -> LatexToken:
        token = self.current
        if expected is not None and token.value != expected:
            message = (
                f"Expected {expected!r} at position {token.position}, "
                f"got {token.value!r}"
            )
            raise ParseError(
                message,
                token.position,
            )
        self.index += 1
        return token

    def parse(self) -> Expression:
        expression = self.sum()
        if self.current.value != "<end>":
            message = (
                f"Unexpected LaTeX token {self.current.value!r} "
                f"at position {self.current.position}"
            )
            raise ParseError(
                message,
                self.current.position,
            )
        return expression

    def sum(self) -> Expression:
        expression = self.product()
        while self.current.value in {"+", "-"}:
            operator = self.consume().value
            expression = (
                Add(expression, self.product())
                if operator == "+"
                else Subtract(expression, self.product())
            )
        return expression

    def product(self) -> Expression:
        expression = self.unary()
        while True:
            if self.current.value in {"*", "/"}:
                operator = self.consume().value
                expression = (
                    Multiply(expression, self.unary())
                    if operator == "*"
                    else Divide(expression, self.unary())
                )
            elif self._starts_primary(self.current.value):
                expression = Multiply(expression, self.unary())
            else:
                return expression

    @staticmethod
    def _starts_primary(value: str) -> bool:
        return (
            value in {"(", "{"}
            or value.startswith("\\")
            or value[:1].isalpha()
            or value[:1].isdigit()
            or value.startswith(".")
        )

    def unary(self) -> Expression:
        if self.current.value == "+":
            self.consume()
            return self.unary()
        if self.current.value == "-":
            self.consume()
            return Negate(self.unary())
        return self.power()

    def power(self) -> Expression:
        expression = self.primary()
        while self.current.value == "^":
            self.consume("^")
            expression = Power(expression, self.group_or_primary())
        return expression

    def group_or_primary(self) -> Expression:
        if self.current.value == "{":
            self.consume("{")
            expression = self.sum()
            self.consume("}")
            return expression
        return self.primary()

    def _read_operator_name(self) -> str:
        self.consume("{")
        parts: list[str] = []
        while self.current.value != "}":
            if self.current.value == "<end>":
                raise ParseError("Unclosed operator name", self.current.position)
            parts.append(self.consume().value.lstrip("\\"))
        self.consume("}")
        return "".join(parts)

    def _function(self, name: str) -> Expression:
        if name == "ln":
            name = "log"
        base: Expression | None = None
        if name == "log" and self.current.value == "_":
            self.consume("_")
            base = self.group_or_primary()
        exponent: Expression | None = None
        if self.current.value == "^":
            self.consume("^")
            exponent = self.group_or_primary()
        argument = (
            self.group_or_primary()
            if self.current.value in {"{", "("}
            else self.unary()
        )
        if name == "eml":
            if not isinstance(argument, _CommaPair):
                raise ParseError(
                    "eml requires two comma-separated arguments", self.current.position
                )
            return EML(argument.left, argument.right)
        if name not in _FUNCTIONS:
            raise ParseError(f"Unknown LaTeX function {name!r}", self.current.position)
        result: Expression = Function(name, argument)
        if base is not None:
            result = Divide(result, Function("log", base))
        return result if exponent is None else Power(result, exponent)

    def primary(self) -> Expression:
        token = self.current
        if token.value == "(":
            self.consume("(")
            expression = self.sum_or_pair(")")
            self.consume(")")
            return expression
        if token.value == "{":
            self.consume("{")
            expression = self.sum_or_pair("}")
            self.consume("}")
            return expression
        if token.value.startswith("\\"):
            command = self.consume().value[1:]
            if command == "frac":
                numerator, denominator = (
                    self.group_or_primary(),
                    self.group_or_primary(),
                )
                return Divide(numerator, denominator)
            if command == "sqrt":
                index: Expression | None = None
                if self.current.value == "[":
                    self.consume("[")
                    index = self.sum()
                    self.consume("]")
                argument = self.group_or_primary()
                return (
                    Function("sqrt", argument)
                    if index is None
                    else Power(argument, Divide(Constant(1), index))
                )
            if command == "operatorname":
                return self._function(self._read_operator_name())
            if command == "pi":
                return Constant(math.pi)
            if command in {"mathrm", "text"}:
                name = self._read_operator_name()
                return Constant(math.e) if name == "e" else Variable(name)
            return self._function(command)
        if token.value[0].isdigit() or token.value.startswith("."):
            self.consume()
            return Constant(float(token.value))
        if token.value[0].isalpha() or token.value.startswith("_"):
            name = self.consume().value
            if name == "e":
                return Constant(math.e)
            return Variable(name)
        raise ParseError(
            f"Expected LaTeX expression at position {token.position}", token.position
        )

    def sum_or_pair(self, terminator: str) -> Expression:
        first = self.sum()
        if self.current.value != ",":
            return first
        self.consume(",")
        second = self.sum()
        if self.current.value == "," or self.current.value != terminator:
            raise ParseError(
                "Only two arguments are supported in this context",
                self.current.position,
            )
        return _CommaPair(first, second)


@dataclass(frozen=True, slots=True)
class _CommaPair(Expression):
    """Internal parser sentinel for function argument pairs."""

    left: Expression
    right: Expression


def parse_latex(source: str) -> Expression:
    """Parse nested mathematical LaTeX into an EML AST.

    Supported grammar includes `\\frac`, braces and parentheses, implicit
    multiplication, powers, logarithm bases, elementary functions, `\\pi`,
    `\\operatorname{eml}(a,b)`, and common spacing/size commands.
    """
    if not source.strip():
        raise ParseError("LaTeX expression is empty")
    return _LatexParser(source).parse()
