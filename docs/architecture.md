# Architecture

`eml2math` separates mathematical data from every operation performed on it.
The AST is immutable and parser-independent; all higher layers consume and
produce the same terms. This prevents an early convenience feature from
becoming a permanent research constraint.

```mermaid
flowchart LR
  Source["Text / LaTeX / SymPy"] --> Parser
  Parser --> AST["Immutable AST"]
  AST --> Core["Canonicalizer + fingerprint + metrics"]
  Core --> DAG["Hash-consed DAG"]
  AST --> Rewrite["Rules / assumptions / trace"]
  Rewrite --> Identity["Identity packs"]
  Rewrite --> Verify["Confidence verification"]
  AST --> Search["Search + similarity"]
  AST --> Render["Printers + graph exports"]
  Plugin["Plugins"] --> Parser
  Plugin --> Rewrite
  Plugin --> Render
```

## Core representation

Frozen dataclasses give structural equality and hashing. `canonicalize` applies
only safe structural normalization: recursively canonical children, flatten
associative `Add`/`Multiply`, sort by a stable semantic key, then rebuild. It
does not distribute or assume domains, so its BLAKE2 fingerprint is appropriate
for caches, identity packs, and reproducible experiment data—not as a general
algebraic equivalence oracle.

`ExpressionDag` hash-conses trees into a DAG when object reuse matters. The AST
remains simple and persistent; DAG ownership is explicit, avoiding hidden
global interning and making memory lifetime predictable.

## Rewriting and simplification

Imperative `RewriteRule`s remain available for complex algorithms.
`DeclarativeRule` adds serializable wildcard patterns, priorities, groups,
conditions, bidirectionality, conflict diagnostics, and trace records. A
`Simplifier` has a bounded fixed-point loop and cycle detection. Its objective
is explicit (`canonical`, node count, EML count, evaluation cost, readability,
or numerical stability), so future saturation/e-graph optimizers can share the
same public target vocabulary.

Assumptions are separate from nodes. This protects expressions from accidental
global domain claims and permits future solvers, interval engines, or theorem
provers to provide richer proofs of positivity and nonzero-ness.

## Identity and verification layers

Identity packs use versioned JSON and record assumptions, proof text,
verification notes, confidence, source, tags, and a content fingerprint.
Verification reports combine structural canonical checks, floating-point random
samples, Decimal probes, and an interval extension point. A report distinguishes
inconclusive symbolic non-matches from numerical counterexamples.

## Extension strategy

Plugins receive a `PluginRegistry` rather than package-global mutable state.
They can register rules, identities, parsers, printers, optimizers, searches,
and visualizers. This leaves room for SymPy adapters, ML-guided search,
automatic identity discovery, e-graphs, SMT/SAT backends, proof producers, and
interactive renderers without coupling them to the dependency-free core.

## Research roadmap

The current platform deliberately provides interfaces before speculative heavy
engines: equality saturation can implement an optimizer; theorem provers can
implement a verifier; graph UIs can consume Mermaid/DOT exports; and symbolic
regression can produce normal ASTs plus identity-pack candidates. This keeps
experimental work composable and reproducible.

## Advanced backends

The LaTeX importer now has its own recursive grammar rather than translating
text into the ordinary parser. It supports nested fractions, implicit products,
grouping, powers, roots, logarithm bases, common elementary functions, spacing
commands, and `\operatorname{eml}`. It intentionally parses *mathematical
LaTeX*, not arbitrary TeX macros, layouts, or document commands; those belong
in a future TeX frontend plugin.

The interval backend computes conservative hulls for arithmetic, EML, powers,
absolute value, roots, hyperbolic/inverse functions, and non-monotone `sin`,
`cos`, and `tan`. Disconnected results are represented by a safe hull; a range
that crosses a tangent pole is `[-∞, ∞]`.

`EGraph` is a bounded equality-saturation backend over declarative rules.
`StructuralProver`, `SymPyProver`, and `Z3Prover` share a proof protocol; the
Z3 adapter is deliberately restricted to decidable algebraic real arithmetic.
`discover_identities` only creates numerically verified candidates, preserving
the distinction between discovery and proof.
