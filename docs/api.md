# API reference

`parse(source: str) -> Expression` parses EML, arithmetic, parentheses,
numbers, variables, `exp`, `log`/`ln`, and a small elementary function set.
`parse_latex` is a grammar-driven mathematical-LaTeX importer with nested
fractions, grouping, implicit products, powers, roots, function notation, and
operator names; `from_sympy` and `to_sympy` are optional adapters.
`parse_with_diagnostics` returns structured locations suitable for editors.

`simplify(expression)` applies the default fixed-point rules. Create a
`Simplifier(registry=..., assumptions=..., target=...)` to use custom rules,
domain knowledge, optimization targets, and auditable rewrite traces.

`canonicalize`, `fingerprint`, `complexity`, and `ExpressionDag` provide the
stable representation services used by databases and optimizers. `to_text`,
`to_unicode`, `to_latex`, `to_mermaid`, and `to_graphviz` render expressions.
`verify` produces a multi-mode confidence report, while `verify_equivalent`
retains the fast random numerical check.

Advanced APIs include `EGraph.saturate`/`extract`, `StructuralProver`,
`SymPyProver`, `Z3Prover`, and `discover_identities`. These report bounded,
backend-specific evidence—never an unstated universal proof.

AST classes include `Constant`, `Variable`, `Add`, `Subtract`, `Multiply`,
`Divide`, `Power`, `Negate`, `EML`, and `Function`; `Exp` and `Log` are
convenience constructors.
