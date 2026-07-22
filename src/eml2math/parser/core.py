"""Tokenize and parse EML expressions with a recursive-descent grammar."""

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

_TOKEN = re.compile(
    r"\s*(?:(?P<number>(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)|(?P<name>[A-Za-z_]\w*)|(?P<op>[+\-*/^(),]))"
)
_KNOWN_UNARY = frozenset(
    {
        "exp",
        "log",
        "ln",
        "sin",
        "cos",
        "tan",
        "asin",
        "acos",
        "atan",
        "sinh",
        "cosh",
        "tanh",
        "asinh",
        "acosh",
        "atanh",
        "sqrt",
        "abs",
    }
)


class ParseError(ValueError):
    """Raised when source text is not in the EML expression grammar."""

    def __init__(self, message: str, position: int | None = None) -> None:
        super().__init__(message)
        self.position = position


@dataclass(frozen=True, slots=True)
class Token:
    value: str
    position: int


def _tokenize(source: str) -> list[Token]:
    result: list[Token] = []
    pos = 0
    while pos < len(source):
        if source[pos:].isspace():
            break
        match = _TOKEN.match(source, pos)
        if match is None:
            invalid = pos
            while invalid < len(source) and source[invalid].isspace():
                invalid += 1
            raise ParseError(
                f"Unexpected character at position {invalid}: {source[invalid]!r}",
                invalid,
            )
        value = match.group("number") or match.group("name") or match.group("op")
        result.append(Token(value, pos))
        pos = match.end()
    result.append(Token("<end>", pos))
    return result


class _Parser:
    def __init__(self, source: str) -> None:
        self.tokens = _tokenize(source)
        self.index = 0

    @property
    def current(self) -> Token:
        return self.tokens[self.index]

    def consume(self, expected: str | None = None) -> Token:
        token = self.current
        if expected is not None and token.value != expected:
            message = (
                f"Expected {expected!r} at position {token.position}, "
                f"got {token.value!r}"
            )
            raise ParseError(message)
        self.index += 1
        return token

    def parse(self) -> Expression:
        expression = self.sum()
        if self.current.value != "<end>":
            message = (
                f"Unexpected token {self.current.value!r} "
                f"at position {self.current.position}"
            )
            raise ParseError(message)
        return expression

    def sum(self) -> Expression:
        expression = self.product()
        while self.current.value in {"+", "-"}:
            operator = self.consume().value
            right = self.product()
            expression = (
                Add(expression, right)
                if operator == "+"
                else Subtract(expression, right)
            )
        return expression

    def product(self) -> Expression:
        expression = self.unary()
        while self.current.value in {"*", "/"}:
            operator = self.consume().value
            right = self.unary()
            expression = (
                Multiply(expression, right)
                if operator == "*"
                else Divide(expression, right)
            )
        return expression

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
        if self.current.value == "^":
            self.consume()
            return Power(expression, self.unary())
        return expression

    def primary(self) -> Expression:
        token = self.current
        if token.value == "(":
            self.consume("(")
            expression = self.sum()
            self.consume(")")
            return expression
        if token.value[0].isdigit() or token.value.startswith("."):
            self.consume()
            return Constant(float(token.value))
        if token.value[0].isalpha() or token.value.startswith("_"):
            name = self.consume().value
            if self.current.value != "(":
                return {"pi": Constant(math.pi), "e": Constant(math.e)}.get(
                    name, Variable(name)
                )
            self.consume("(")
            arguments = [self.sum()]
            while self.current.value == ",":
                self.consume(",")
                arguments.append(self.sum())
            self.consume(")")
            if name.lower() == "eml":
                if len(arguments) != 2:
                    raise ParseError(
                        f"eml expects 2 arguments at position {token.position}"
                    )
                return EML(arguments[0], arguments[1])
            if name.lower() == "ln":
                name = "log"
            if name not in _KNOWN_UNARY or len(arguments) != 1:
                message = (
                    f"Unknown function or wrong arity: {name!r} "
                    f"at position {token.position}"
                )
                raise ParseError(message)
            return Function(name, arguments[0])
        raise ParseError(
            f"Expected expression at position {token.position}, got {token.value!r}"
        )


def parse(source: str) -> Expression:
    """Parse an EML/elementary expression into an immutable AST."""
    if not source.strip():
        raise ParseError("Expression is empty")
    return _Parser(source).parse()
