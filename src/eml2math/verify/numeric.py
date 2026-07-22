"""Randomized numerical checks for proposed rewrites."""

from __future__ import annotations

import math
import random
from collections.abc import Mapping
from dataclasses import dataclass

from eml2math.ast import Expression
from eml2math.evaluate import EvaluationError, evaluate, variables


@dataclass(frozen=True, slots=True)
class VerificationResult:
    equivalent: bool
    valid_samples: int
    attempted_samples: int
    maximum_error: float
    counterexample: Mapping[str, float] | None = None


def verify_equivalent(
    original: Expression,
    candidate: Expression,
    *,
    samples: int = 100,
    tolerance: float = 1e-9,
    seed: int | None = 0,
    sample_limit: float = 3.0,
) -> VerificationResult:
    """Probabilistically check two real expressions on jointly valid samples.

    A result with no valid samples is rejected. Relative and absolute error are
    combined as ``abs(a-b) <= tolerance * max(1, abs(a), abs(b))``.
    """
    if samples <= 0 or tolerance < 0 or sample_limit <= 0:
        raise ValueError("samples, tolerance, and sample_limit must be positive")
    names = tuple(sorted(set(variables(original)) | set(variables(candidate))))
    rng = random.Random(seed)
    valid = 0
    maximum_error = 0.0
    attempts = 0
    max_attempts = samples * 20
    while valid < samples and attempts < max_attempts:
        attempts += 1
        env = {name: rng.uniform(-sample_limit, sample_limit) for name in names}
        try:
            left, right = evaluate(original, env), evaluate(candidate, env)
        except EvaluationError:
            continue
        if not isinstance(left, float) or not isinstance(right, float):
            continue
        if not math.isfinite(left) or not math.isfinite(right):
            continue
        error = abs(left - right)
        maximum_error = max(maximum_error, error)
        valid += 1
        if error > tolerance * max(1.0, abs(left), abs(right)):
            return VerificationResult(False, valid, attempts, maximum_error, env)
    return VerificationResult(valid == samples, valid, attempts, maximum_error)
