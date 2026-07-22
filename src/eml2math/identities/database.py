"""Portable identity packs with provenance and verification metadata."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from enum import StrEnum
from pathlib import Path

from eml2math.ast import Expression
from eml2math.core import deserialize, fingerprint, serialize


class Confidence(StrEnum):
    """Evidence levels for identities contributed by users and researchers."""

    CONJECTURAL = "conjectural"
    NUMERICALLY_VERIFIED = "numerically_verified"
    PROVEN = "proven"


@dataclass(frozen=True, slots=True)
class Identity:
    """A documented expression equality and its scientific provenance."""

    name: str
    pattern: Expression
    replacement: Expression
    assumptions: tuple[str, ...] = ()
    proof: str | None = None
    verification: str | None = None
    confidence: Confidence = Confidence.CONJECTURAL
    source: str = "user-discovered"
    tags: tuple[str, ...] = ()

    @property
    def fingerprint(self) -> str:
        """Content-derived identifier for de-duplication and regression tests."""
        return fingerprint(self.pattern) + ":" + fingerprint(self.replacement)


@dataclass(slots=True)
class IdentityDatabase:
    """An in-memory collection with JSON pack import/export support."""

    identities: dict[str, Identity] = field(default_factory=dict)

    def add(self, identity: Identity) -> None:
        """Register a uniquely named identity."""
        if identity.name in self.identities:
            raise ValueError(f"Identity named {identity.name!r} already exists")
        self.identities[identity.name] = identity

    def lookup(self, expression: Expression) -> tuple[Identity, ...]:
        """Return identities whose canonical left side equals ``expression``."""
        target = fingerprint(expression)
        return tuple(
            identity
            for identity in self.identities.values()
            if fingerprint(identity.pattern) == target
        )

    def export_pack(self, path: str | Path) -> None:
        """Write a portable, versioned JSON identity pack."""
        records = []
        for identity in self.identities.values():
            record = asdict(identity)
            record["pattern"] = serialize(identity.pattern)
            record["replacement"] = serialize(identity.replacement)
            records.append(record)
        Path(path).write_text(
            json.dumps({"format": 1, "identities": records}, indent=2, sort_keys=True),
            encoding="utf-8",
        )

    @classmethod
    def import_pack(cls, path: str | Path) -> IdentityDatabase:
        """Load a pack created by :meth:`export_pack`."""
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        if payload.get("format") != 1:
            raise ValueError("Unsupported identity pack format")
        database = cls()
        for record in payload["identities"]:
            database.add(
                Identity(
                    name=record["name"],
                    pattern=deserialize(record["pattern"]),
                    replacement=deserialize(record["replacement"]),
                    assumptions=tuple(record.get("assumptions", ())),
                    proof=record.get("proof"),
                    verification=record.get("verification"),
                    confidence=Confidence(record.get("confidence", "conjectural")),
                    source=record.get("source", "user-discovered"),
                    tags=tuple(record.get("tags", ())),
                )
            )
        return database
