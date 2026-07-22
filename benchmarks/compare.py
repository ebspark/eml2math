"""Compare direct, raw-EML, simplified, and optional SymPy evaluation paths."""

from __future__ import annotations

import math
from dataclasses import dataclass
from timeit import timeit

from eml2math import EML, Exp, Variable, evaluate, simplify


@dataclass(frozen=True, slots=True)
class BenchmarkResult:
    """One evaluation path measured over the same deterministic workload."""

    name: str
    seconds: float


def run(number: int = 10_000) -> tuple[BenchmarkResult, ...]:
    """Measure direct math, raw EML evaluation, simplification, and SymPy if present."""
    x, y = Variable("x"), Variable("y")
    environment = {"x": 0.25, "y": -0.5}
    raw = EML(x, Exp(y))
    simplified = simplify(raw)
    results = [
        BenchmarkResult("direct", timeit(lambda: math.exp(0.25) + 0.5, number=number)),
        BenchmarkResult(
            "raw-eml", timeit(lambda: evaluate(raw, environment), number=number)
        ),
        BenchmarkResult(
            "simplified",
            timeit(lambda: evaluate(simplified, environment), number=number),
        ),
    ]
    try:
        from eml2math.parser import to_sympy

        sympy_expression = to_sympy(raw)
        results.append(
            BenchmarkResult(
                "sympy",
                timeit(
                    lambda: sympy_expression.evalf(subs={"x": 0.25, "y": -0.5}),
                    number=number,
                ),
            )
        )
    except ImportError:
        pass
    return tuple(results)


def main() -> None:
    for result in run():
        print(f"{result.name:>10}: {result.seconds:.3f}s / 10,000 runs")


if __name__ == "__main__":
    main()
