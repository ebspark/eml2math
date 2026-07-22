"""Tiny repeatable timing harness for parser and simplifier changes."""

from __future__ import annotations

from timeit import timeit

from eml2math import parse, simplify

SOURCE = "eml(eml(x, exp(y)), exp(eml(z, exp(w)))) + (x * y + x * z)"
TREE = parse(SOURCE)


def main() -> None:
    parse_seconds = timeit(lambda: parse(SOURCE), number=10_000)
    simplify_seconds = timeit(lambda: simplify(TREE), number=10_000)
    print(f"parse:    {parse_seconds:.3f}s / 10,000 runs")
    print(f"simplify: {simplify_seconds:.3f}s / 10,000 runs")


if __name__ == "__main__":
    main()
