# Changelog

All notable changes follow [Keep a Changelog](https://keepachangelog.com/) and
this project follows [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- Research-platform foundations: canonical fingerprints, hash-consed DAGs,
  complexity metrics, declarative rules, identity packs, confidence reports,
  numerical-risk analysis, search, visualizations, and explicit plugins.
- Grammar-driven mathematical-LaTeX importer, non-monotone interval arithmetic,
  bounded equality saturation, proof/SMT backend protocol, and conservative
  automatic identity discovery.
- The refereed EML handoff dictionary: pure-EML builders
  (`eml2math.constructions`), a proven identity pack with domain assumptions
  and provenance (`eml2math.identities.handoff` plus a generated JSON pack),
  a two-phase decompiler (`eml2math.decompile`) that recognizes whole
  constructions before conservative rewriting, structural positivity proofs
  for the splitter lemma `exp(s) - s >= 1`, and a `--decompile` CLI flag.

### Fixed

- `evaluate` now raises `EvaluationError` for a negative base with a
  fractional exponent instead of silently returning a complex number
  (which also crashed constant folding with a raw `TypeError`).
- The text/unicode printers parenthesize right-nested operands of the
  non-associative `-` and `/` (and a `Power` base that is itself a power),
  so printed output re-parses to the same value.
- `verify_equivalent` treats non-float evaluation results as invalid
  samples instead of crashing.
- `sympy` joined the `dev` extra so the documented development install
  runs the full test suite on a fresh machine.

## [0.1.0] - 2026-07-22

### Added

- Initial EML parser, immutable AST, conservative simplifier, printers,
  numerical verifier, CLI, documentation, and CI.
