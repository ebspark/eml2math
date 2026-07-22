# The handoff dictionary and the decompiler

The EML research handoff (2026-07-22) proved that ``eml(x, y) = exp(x) - log(y)``
plus the seed constant 1 generates exactly the real elementary exp-log
functions, and recorded an explicit, machine-verified construction for each
elementary operation.  This library ships that dictionary in three layers.

## Builders — `eml2math.constructions`

`constructions` is the compiler direction ("math2eml"): every function returns
a pure-EML tree over your subexpressions and the literals 0 and 1.

```python
from eml2math import Variable, constructions, evaluate

tree = constructions.add(Variable("a"), Variable("b"))  # 9 eml calls, total
assert evaluate(tree, {"a": 1.5, "b": -2.25}) == -0.75
```

Available: `exp`, `ln`, `q` (the positive splitter `exp(s) - s`), `add`,
`neg`, `sub`, `sub_tower`, `ppos`, `dpos`, `mul`, `divq`, `inv`, `div`,
`power`, `half`, `sqrt`, `cosh`, `sinh`, `tanh`, `sigmoid`, `gauss`, `logb`,
`lse`, plus the constants `e()` and `zero()` and the fully expanded
`add_one_liner`.

**Float64 windows.**  The encodings are exact but tower-shaped.  Rough
viability limits for `evaluate`: `add`/`sub` need `a <= 6.5`; `mul` needs
`|x|, |y| <= 0.7`; `divq(s, r)` needs `exp(s) <= 6.5`; `inv` works for *no*
positive argument and only around `t in [-1.3, -0.75]`; `cosh`, `sinh`, and
`tanh` cannot be evaluated in float64 at any point because their interior
DIVQ numerator is always at least 2.  Decompile first — the readable form
evaluates everywhere.

## The identity pack — `eml2math.identities.handoff`

Sixteen refereed identities (`eml-w1`, `eml-exp`, `eml-e`, `eml-zero`,
`eml-b1`, `eml-ln`, `eml-q`, `eml-add`, `eml-neg`, `eml-sub`,
`eml-sub-tower`, `eml-ppos`, `eml-dpos`, `eml-mul`, `eml-divq`, `eml-pow`)
with proof citations, domain assumptions, and verification provenance.
`handoff_database()` builds the in-memory database; a generated JSON pack is
shipped at `identities/packs/eml_handoff.json`.

## The decompiler — `eml2math.decompile`

```python
from eml2math import Variable, constructions, decompile, to_text

tree = constructions.mul(Variable("x"), Variable("y"))  # ~500 eml calls
result = decompile(tree)
assert to_text(result.expression) == "x * y"
```

`decompile` first *recognizes* whole dictionary constructions against the raw
tree, largest patterns first — recognition must run before local rewriting,
which would otherwise destroy the pattern's interior.  A second pass then
applies the conservative default rules plus exact inverse/cancellation
rewrites (`log(exp x) = x`, subtraction-chain normalization, and
`exp(log x) = x` gated on provable positivity, including the splitter lemma
`exp(s) - s >= 1`).  Both phases are traced in the returned
`DecompilationResult`.

Compositions decompile without dedicated identities: `inv(t) = t / t**2`
resolves through `eml-mul` and `eml-divq` recognition plus cancellation to
`1 / t`, and `sigmoid(t)` becomes `1 / (1 + e^(-t))`.

From the command line (the full 9-call addition construction):

```bash
eml2math --decompile "eml(a, eml(eml(eml(0, eml(eml(0, eml(a, eml(a, 1))), 1)), eml(b, 1)), 1))"
# a + b
```
