"""Optional symbolic and SMT proof backends with explicit proof status."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Any, Protocol

from eml2math.ast import (
    EML,
    Add,
    Constant,
    Divide,
    Expression,
    Multiply,
    Negate,
    Power,
    Subtract,
    Variable,
)
from eml2math.core import canonicalize


class ProofStatus(StrEnum):
    PROVED = "proved"
    DISPROVED = "disproved"
    INCONCLUSIVE = "inconclusive"
    UNSUPPORTED = "unsupported"


@dataclass(frozen=True, slots=True)
class ProofResult:
    """A backend-neutral theorem-proving outcome with an auditable message."""

    status: ProofStatus
    backend: str
    message: str


class Prover(Protocol):
    """Common protocol for structural, CAS, SMT, and future proof backends."""

    name: str

    def prove_equal(self, first: Expression, second: Expression) -> ProofResult:
        """Attempt to prove equality under the backend's declared fragment."""


@dataclass(frozen=True, slots=True)
class StructuralProver:
    """Prove equality only when conservative canonical forms are identical."""

    name: str = "structural"

    def prove_equal(self, first: Expression, second: Expression) -> ProofResult:
        if canonicalize(first) == canonicalize(second):
            return ProofResult(
                ProofStatus.PROVED, self.name, "canonical forms are identical"
            )
        return ProofResult(
            ProofStatus.INCONCLUSIVE, self.name, "canonical forms differ"
        )


@dataclass(frozen=True, slots=True)
class SymPyProver:
    """Use SymPy simplification when the optional dependency is installed."""

    name: str = "sympy"

    def prove_equal(self, first: Expression, second: Expression) -> ProofResult:
        try:
            import sympy  # type: ignore[import-untyped]

            from eml2math.parser import to_sympy
        except ImportError:
            return ProofResult(
                ProofStatus.UNSUPPORTED, self.name, "SymPy is not installed"
            )
        result = sympy.simplify(to_sympy(first) - to_sympy(second))
        if result == 0:
            return ProofResult(
                ProofStatus.PROVED, self.name, "SymPy simplified the difference to zero"
            )
        return ProofResult(ProofStatus.INCONCLUSIVE, self.name, f"residual: {result}")


@dataclass(frozen=True, slots=True)
class Z3Prover:
    """SMT proof backend for the polynomial/rational real-arithmetic fragment.

    EML, exp, log, and non-integer powers are deliberately rejected because Z3's
    standard real theory does not define them as decidable total operations.
    """

    name: str = "z3"

    def prove_equal(self, first: Expression, second: Expression) -> ProofResult:
        try:
            import z3  # type: ignore[import-not-found, import-untyped]
        except ImportError:
            return ProofResult(
                ProofStatus.UNSUPPORTED, self.name, "z3-solver is not installed"
            )
        symbols: dict[str, object] = {}
        try:
            first_z3 = _to_z3(first, z3, symbols)
            second_z3 = _to_z3(second, z3, symbols)
        except ValueError as exc:
            return ProofResult(ProofStatus.UNSUPPORTED, self.name, str(exc))
        solver = z3.Solver()
        solver.add(first_z3 != second_z3)
        result = solver.check()
        if result == z3.unsat:
            return ProofResult(
                ProofStatus.PROVED, self.name, "negated equality is unsatisfiable"
            )
        if result == z3.sat:
            return ProofResult(
                ProofStatus.DISPROVED, self.name, f"countermodel: {solver.model()}"
            )
        return ProofResult(
            ProofStatus.INCONCLUSIVE, self.name, "solver returned unknown"
        )


def _to_z3(expression: Expression, z3: Any, symbols: dict[str, Any]) -> Any:
    match expression:
        case Constant(value=value):
            return z3.RealVal(str(value))
        case Variable(name=name):
            return symbols.setdefault(name, z3.Real(name))
        case Negate(operand=operand):
            return -_to_z3(operand, z3, symbols)
        case Add(left=left, right=right):
            return _to_z3(left, z3, symbols) + _to_z3(right, z3, symbols)
        case Subtract(left=left, right=right):
            return _to_z3(left, z3, symbols) - _to_z3(right, z3, symbols)
        case Multiply(left=left, right=right):
            return _to_z3(left, z3, symbols) * _to_z3(right, z3, symbols)
        case Divide(left=left, right=right):
            return _to_z3(left, z3, symbols) / _to_z3(right, z3, symbols)
        case Power(left=left, right=Constant(value=value)) if (
            value.is_integer() and value >= 0
        ):
            return _to_z3(left, z3, symbols) ** int(value)
        case EML() | Power():
            raise ValueError(
                "Z3 backend does not support EML, transcendental, or non-integer powers"
            )
        case _:
            raise ValueError(f"Z3 backend does not support {type(expression).__name__}")
