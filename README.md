# EML Decompiler

## eml2math

`eml2math` is a dependency-light symbolic mathematics platform for the **EML**
operator `eml(x, y) = exp(x) - log(y)`. It parses EML and elementary
expressions into an immutable AST, applies conservative exact rewrites, and
provides canonical fingerprints, DAGs, identity packs, confidence verification,
search, numerical-risk analysis, and graph exports.

```python
from eml2math import parse, simplify, to_latex

tree = parse("eml(x, exp(y)) + 0")
result = simplify(tree)
print(to_latex(result))  # e^{x} - y
```

## Installation

```bash
pip install eml2math
```

For development, clone the repository and run `pip install -e '.[dev]'`.

## What it provides

- A hand-written, extensible recursive-descent parser with clear errors.
- Frozen, hashable AST classes that can be constructed without the parser.
- Canonical forms, structural fingerprints, complexity metrics, and DAG interning.
- A fixed-point simplifier with declarative rules, priorities, groups, conditions,
  domain assumptions, objective selection, safeguards, and rewrite tracing.
- Exact EML identities such as `eml(a, exp(b)) = exp(a) - b`.
- Versioned, provenance-aware JSON identity packs.
- Plain text, Unicode, LaTeX, Mermaid, and Graphviz output.
- Float, Decimal, symbolic, and interval-extension verification reports.
- Grammar-driven mathematical-LaTeX import, including nested fractions, roots,
  implicit multiplication, powers, and named operators.
- Bounded equality saturation, optional SymPy/Z3 proof adapters, and explicitly
  labelled numerical identity discovery.
- No runtime dependencies; Python 3.12+.

## API sketch

```python
from eml2math import EML, Exp, Variable, evaluate, parse, simplify, verify_equivalent

x = Variable("x")
expr = EML(x, Exp(Variable("y")))
assert simplify(expr) == Exp(x) - Variable("y")
assert evaluate(parse("eml(0, exp(-2))")) == 3.0
assert verify_equivalent(expr, simplify(expr), samples=20).equivalent
```

`verify_equivalent` samples only environments where both expressions are
defined; it is a useful test guard, not a proof of symbolic equivalence.

## The handoff dictionary and decompiler

The library ships the refereed EML construction dictionary — the proof that
`eml` plus the constant 1 generates every elementary exp-log operation — in
three layers: pure-EML builders (`eml2math.constructions`), a provenance-rich
identity pack (`eml2math.identities.handoff`), and a two-phase decompiler
that recognizes whole constructions before rule-level rewriting.

```python
from eml2math import Variable, constructions, decompile, to_text

x, y = Variable("x"), Variable("y")
tree = constructions.mul(x, y)          # ~500 nested eml calls, total on R^2
print(to_text(decompile(tree).expression))  # x * y
```

See [docs/handoff.md](docs/handoff.md) for the dictionary, the float64
viability windows, and the recognition-before-rewriting design.

## Architecture

`ast` is intentionally independent. `parser` only produces ASTs; `rewrite`
defines composable rules; `simplify` runs them to a fixed point; `printer` and
`verify` consume ASTs. This separation leaves room for differentiation,
integration, search, graphing, and alternative frontends without changing the
core representation.

See [docs/architecture.md](docs/architecture.md),
[docs/api.md](docs/api.md), [examples/basic.py](examples/basic.py), and the
[benchmark harness](benchmarks/basic.py). Use `python benchmarks/compare.py`
for direct, raw-EML, simplified, and optional SymPy evaluation comparisons.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md),
and [CHANGELOG.md](CHANGELOG.md). Please add tests for every parser
feature, identity, or printer rule. Custom identities should be exact and
specify their domain assumptions.

## License

MIT. See [LICENSE](LICENSE).
