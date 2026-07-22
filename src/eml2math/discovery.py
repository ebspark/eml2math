"""Conservative numerical identity discovery over candidate expression pools."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from itertools import combinations

from eml2math.ast import Expression
from eml2math.identities import Confidence, Identity
from eml2math.verify import verify_equivalent


@dataclass(frozen=True, slots=True)
class DiscoveryCandidate:
    """A numerically supported, explicitly non-proven identity proposal."""

    identity: Identity
    valid_samples: int
    maximum_error: float


def discover_identities(
    expressions: Iterable[Expression],
    *,
    samples: int = 100,
    tolerance: float = 1e-9,
    source: str = "automatic-discovery",
) -> tuple[DiscoveryCandidate, ...]:
    """Find numerically equivalent pairs in a finite candidate pool.

    Results are labelled ``NUMERICALLY_VERIFIED`` rather than proven.  Callers
    should route candidates through a proof backend or human review before
    adding them to trusted identity packs.
    """
    candidates: list[DiscoveryCandidate] = []
    unique = tuple(dict.fromkeys(expressions))
    for first, second in combinations(unique, 2):
        result = verify_equivalent(first, second, samples=samples, tolerance=tolerance)
        if result.equivalent:
            name = f"discovered-{len(candidates) + 1}"
            identity = Identity(
                name,
                first,
                second,
                verification=(
                    f"{result.valid_samples}/{samples} random float samples; "
                    f"max error {result.maximum_error:.3g}"
                ),
                confidence=Confidence.NUMERICALLY_VERIFIED,
                source=source,
            )
            candidates.append(
                DiscoveryCandidate(identity, result.valid_samples, result.maximum_error)
            )
    return tuple(candidates)
