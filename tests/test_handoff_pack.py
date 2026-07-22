"""Provenance, numerical verification, and round-trip of the handoff pack."""

from pathlib import Path

from eml2math.identities import Confidence, IdentityDatabase
from eml2math.identities.handoff import (
    handoff_database,
    handoff_identities,
    handoff_pack_path,
)
from eml2math.verify import verify_equivalent

# (samples, sample_limit) respecting each construction's float64 window.
_WINDOWS = {
    "eml-mul": (25, 0.6),
    "eml-pow": (10, 0.65),
}
_DEFAULT_WINDOW = (30, 2.5)


def test_pack_contents_and_provenance() -> None:
    identities = handoff_identities()
    assert len(identities) == 16
    for identity in identities:
        assert identity.confidence is Confidence.PROVEN
        assert identity.proof
        assert identity.verification
        assert "eml-handoff" in identity.tags
    by_name = {identity.name: identity for identity in identities}
    for restricted in ("eml-b1", "eml-ln", "eml-w1", "eml-divq", "eml-pow"):
        assert by_name[restricted].assumptions, restricted


def test_identities_verify_numerically() -> None:
    for identity in handoff_identities():
        samples, limit = _WINDOWS.get(identity.name, _DEFAULT_WINDOW)
        report = verify_equivalent(
            identity.pattern,
            identity.replacement,
            samples=samples,
            sample_limit=limit,
            tolerance=1e-6,
        )
        assert report.equivalent, (identity.name, report)


def test_pack_round_trip(tmp_path: Path) -> None:
    database = handoff_database()
    target = tmp_path / "pack.json"
    database.export_pack(target)
    restored = IdentityDatabase.import_pack(target)
    original = {identity.fingerprint for identity in database.identities.values()}
    loaded = {identity.fingerprint for identity in restored.identities.values()}
    assert loaded == original


def test_shipped_pack_matches_source() -> None:
    shipped = IdentityDatabase.import_pack(handoff_pack_path())
    source = handoff_database()
    assert {name for name in shipped.identities} == {name for name in source.identities}
    for name, identity in source.identities.items():
        assert shipped.identities[name].fingerprint == identity.fingerprint
