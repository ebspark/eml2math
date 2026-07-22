"""Numerical equivalence checking."""

from eml2math.verify.advanced import (
    ConfidenceReport,
    Interval,
    VerificationMode,
    interval_evaluate,
    verify,
)
from eml2math.verify.numeric import VerificationResult, verify_equivalent

__all__ = [
    "ConfidenceReport",
    "Interval",
    "VerificationMode",
    "VerificationResult",
    "interval_evaluate",
    "verify",
    "verify_equivalent",
]
