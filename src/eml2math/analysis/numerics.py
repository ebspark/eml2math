"""Conservative numerical-risk heuristics for planning evaluators."""

from __future__ import annotations

from dataclasses import dataclass

from eml2math.ast import EML, Expression, Function, Subtract
from eml2math.core import children


@dataclass(frozen=True, slots=True)
class NumericalRisk:
    """Heuristic risk indicators; scores are guides, not formal bounds."""

    overflow_risk: float
    underflow_risk: float
    cancellation_risk: float
    stability_score: float
    notes: tuple[str, ...]


def analyze_numerics(expression: Expression) -> NumericalRisk:
    """Estimate double-precision hazards from structure alone.

    Exact range analysis depends on variable domains, so this intentionally
    reports conservative structural warnings rather than invented guarantees.
    """
    exponential_depth = 0
    eml_count = 0
    cancellation = 0.0
    notes: list[str] = []

    def visit(node: Expression, exp_depth: int) -> None:
        nonlocal exponential_depth, eml_count, cancellation
        if isinstance(node, EML):
            eml_count += 1
            cancellation = max(cancellation, 0.65)
            notes.append(
                "EML subtracts exp(x) and log(y); near the zero curve it can cancel"
            )
        if isinstance(node, Function) and node.name == "exp":
            exp_depth += 1
            exponential_depth = max(exponential_depth, exp_depth)
        if isinstance(node, Subtract):
            cancellation = max(cancellation, 0.35)
        for child in children(node):
            visit(child, exp_depth)

    visit(expression, 0)
    overflow = min(1.0, 0.12 * exponential_depth + 0.04 * eml_count)
    underflow = min(1.0, 0.08 * exponential_depth + 0.03 * eml_count)
    if exponential_depth >= 3:
        notes.append("nested exponentials can exceed binary64 range with modest inputs")
    if not notes:
        notes.append("no major structural EML numerical hazard detected")
    stability = max(0.0, 1.0 - max(overflow, underflow, cancellation))
    return NumericalRisk(
        overflow, underflow, cancellation, stability, tuple(dict.fromkeys(notes))
    )
