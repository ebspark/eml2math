"""Build handoff constructions in pure EML and decompile them back."""

from eml2math import Variable, constructions, decompile, to_text

a, b, t = Variable("a"), Variable("b"), Variable("t")

for name, tree in (
    ("ln(t)", constructions.ln(t)),
    ("a + b", constructions.add(a, b)),
    ("-t", constructions.neg(t)),
    ("a * b", constructions.mul(a, b)),
    ("1 / t", constructions.inv(t)),
    ("a ^ b", constructions.power(a, b)),
    ("sigmoid", constructions.sigmoid(t)),
):
    result = decompile(tree)
    print(
        f"{name:>8}  <-  {len(result.recognized)} recognitions, "
        f"{len(result.simplified)} rewrites  ->  {to_text(result.expression)}"
    )
