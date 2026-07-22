# Generated API reference

## `eml2math`

### `Add`

Add(left: 'Expression', right: 'Expression')

### `Assumptions`

Known real-domain facts, designed to grow without changing AST nodes.

### `canonicalize`

Normalize child order and associativity for commutative core operations.

### `common_subexpressions`

Return structural occurrence counts for repeated subexpressions.

### `Complexity`

Structural metrics used by optimizers, benchmarks, and research tools.

### `complexity`

Measure tree size, DAG size, EML count, depth, and rough runtime cost.

### `ConfidenceReport`

Evidence from one or more verification modes, never a proof by default.

### `Constant`

A finite or floating-point numerical literal.

### `constructions`

Pure-EML builders for the verified handoff construction dictionary.

### `DecompilationResult`

Readable expression plus the recognition and simplification traces.

### `decompile`

Rewrite an EML tree to readable elementary form with a full trace.

### `decompiler_rules`

The default conservative rules plus decompilation rewrites.

### `Divide`

Divide(left: 'Expression', right: 'Expression')

### `DiscoveryCandidate`

A numerically supported, explicitly non-proven identity proposal.

### `discover_identities`

Find numerically equivalent pairs in a finite candidate pool.

### `EML`

The EML operator: ``exp(left) - log(right)``.

### `EGraph`

An equality graph over immutable AST alternatives.

### `EvaluationError`

Raised when an expression is outside the real evaluator's domain.

### `Exp`

Construct ``exp(argument)``.

### `ExpressionDag`

Own an intern pool so structurally equal nodes use one object identity.

### `fingerprint`

Return a deterministic BLAKE2 structural fingerprint.

### `Function`

An elementary function with one argument.

### `handoff_database`

Build the in-memory handoff identity database.

### `handoff_identities`

Return the handoff dictionary; pattern variables are match slots.

### `Log`

Construct ``log(argument)``.

### `Multiply`

Multiply(left: 'Expression', right: 'Expression')

### `Negate`

Negate(operand: 'Expression')

### `OptimizationTarget`

The conservative objective used to select a local rewrite.

### `ParseError`

Raised when source text is not in the EML expression grammar.

### `Power`

Power(left: 'Expression', right: 'Expression')

### `ProofResult`

A backend-neutral theorem-proving outcome with an auditable message.

### `ProofStatus`

Enum where members are also (and must be) strings

### `RewriteRule`

A named local transformation; returning ``None`` means no match.

### `RuleRegistry`

An ordered, user-extensible set of rewrite rules.

### `SimplificationError`

Raised when a user rule creates a rewrite cycle or exceeds the limit.

### `SimplificationResult`

Final expression plus an auditable sequence of rewrite steps.

### `Simplifier`

Apply ordered local rewrites bottom-up until the tree is stable.

### `SaturationResult`

Outcome and resource usage of a bounded equality-saturation run.

### `StructuralProver`

Prove equality only when conservative canonical forms are identical.

### `Subtract`

Subtract(left: 'Expression', right: 'Expression')

### `SymPyProver`

Use SymPy simplification when the optional dependency is installed.

### `Variable`

A named symbolic input.

### `VerificationResult`

VerificationResult(equivalent: 'bool', valid_samples: 'int', attempted_samples: 'int', maximum_error: 'float', counterexample: 'Mapping[str, float] | None' = None)

### `evaluate`

Evaluate an expression over real numbers.

### `parse`

Parse an EML/elementary expression into an immutable AST.

### `parse_latex`

Parse nested mathematical LaTeX into an EML AST.

### `parse_with_diagnostics`

Parse source without forcing interactive clients to catch exceptions.

### `recognition_rules`

Compile identities into wildcard rules, largest EML pattern first.

### `simplify`

Simplify with the built-in exact rule set.

### `to_latex`

Render an expression as a LaTeX math fragment.

### `to_text`

Render an expression in portable ASCII mathematical notation.

### `to_unicode`

Render an expression with Unicode superscript integers where possible.

### `variables`

Return variable names in stable lexical order.

### `verify`

Collect complementary verification evidence in a confidence report.

### `verify_equivalent`

Probabilistically check two real expressions on jointly valid samples.

### `Z3Prover`

SMT proof backend for the polynomial/rational real-arithmetic fragment.

## `eml2math.ast`

### `Add`

Add(left: 'Expression', right: 'Expression')

### `Binary`

Binary(left: 'Expression', right: 'Expression')

### `Constant`

A finite or floating-point numerical literal.

### `Divide`

Divide(left: 'Expression', right: 'Expression')

### `EML`

The EML operator: ``exp(left) - log(right)``.

### `Exp`

Construct ``exp(argument)``.

### `Expression`

Base class for an immutable symbolic expression.

### `Function`

An elementary function with one argument.

### `Log`

Construct ``log(argument)``.

### `Multiply`

Multiply(left: 'Expression', right: 'Expression')

### `Negate`

Negate(operand: 'Expression')

### `Power`

Power(left: 'Expression', right: 'Expression')

### `Subtract`

Subtract(left: 'Expression', right: 'Expression')

### `Variable`

A named symbolic input.

### `walk`

Yield an expression and all descendants in preorder.

## `eml2math.constructions`

### `add`

Total addition: ``a + b = exp(a) - ((exp(a) - a) - b)`` — 9 calls.

### `add_one_liner`

The 15-call addition whose only leaves are ``a``, ``b``, and literal 1.

### `cosh`

``cosh(t)`` as ``(exp(t) + exp(-t)) / 2``.

### `div`

``s / t`` with natural domain exactly ``t != 0``.

### `divq`

``s / r`` for any real ``s`` and ``r > 0``: ``(A+B)/r - 2B/r``.

### `dpos`

``p / r`` for strictly positive ``p, r`` via ``exp(log p - log r)``.

### `e`

The constant ``e`` as ``eml(1, 1)``.

### `exp`

``exp(t)`` as ``eml(t, 1)`` — one call.

### `gauss`

``exp(-t**2)``.

### `half`

The exact constant ``1/2`` as ``divq(1, 1 + 1)``.

### `inv`

``1 / t`` with natural domain exactly ``t != 0`` via ``t / (t * t)``.

### `ln`

``log(t)`` for ``t > 0`` via the 3-call bootstrap.

### `logb`

``log(a) / log(b)`` — the base-``b`` logarithm.

### `lse`

Smooth max for ``k > 0``: ``log(exp(k*a) + exp(k*b)) / k``.

### `mul`

Total multiplication by splitting both factors into positives.

### `neg`

Total negation: ``-t = 1 - (1 + t)`` — 11 calls.

### `power`

``a ** b`` for ``a > 0`` via ``exp(b * log(a))``.

### `ppos`

``p * r`` for strictly positive ``p, r`` via ``exp(log p + log r)``.

### `q`

The positive splitter ``Q(s) = exp(s) - s >= 1`` as a 2-call term.

### `sigmoid`

``1 / (1 + exp(-t))``.

### `sinh`

``sinh(t)`` as ``cosh(t) - exp(-t)`` — avoids halving a signed value.

### `sqrt`

``sqrt(a)`` for ``a > 0`` as ``a ** (1/2)``.

### `sub`

Total subtraction as ``add(a, neg(b))`` — the numerically kind form.

### `sub_tower`

Subtraction via ``exp(a) - (Q(a) + b)`` — fewer calls, explosive numerics.

### `tanh`

``tanh(t)`` as ``sinh(t) / cosh(t)``.

### `zero`

``0`` from the seed 1 alone: ``eml(1, eml(eml(1, 1), 1))``.

## `eml2math.core`

### `Complexity`

Structural metrics used by optimizers, benchmarks, and research tools.

### `canonicalize`

Normalize child order and associativity for commutative core operations.

### `children`

Return immediate children without exposing AST implementation details.

### `complexity`

Measure tree size, DAG size, EML count, depth, and rough runtime cost.

### `deserialize`

Restore an AST from :func:`serialize` output.

### `expression_key`

Produce a stable total ordering key independent of dataclass ``repr``.

### `fingerprint`

Return a deterministic BLAKE2 structural fingerprint.

### `rebuild`

Recreate an expression with replacement children.

### `serialize`

Create a JSON-safe, versionable structural representation.

## `eml2math.dag`

### `ExpressionDag`

Own an intern pool so structurally equal nodes use one object identity.

### `common_subexpressions`

Return structural occurrence counts for repeated subexpressions.

## `eml2math.decompile`

### `DecompilationResult`

Readable expression plus the recognition and simplification traces.

### `decompile`

Rewrite an EML tree to readable elementary form with a full trace.

### `decompiler_rules`

The default conservative rules plus decompilation rewrites.

### `recognition_rules`

Compile identities into wildcard rules, largest EML pattern first.

## `eml2math.parser`

### `ParseDiagnostic`

Structured parser failure suitable for editors and language servers.

### `ParseError`

Raised when source text is not in the EML expression grammar.

### `from_sympy`

Convert common SymPy expression objects without importing SymPy at runtime.

### `parse`

Parse an EML/elementary expression into an immutable AST.

### `parse_latex`

Parse nested mathematical LaTeX into an EML AST.

### `parse_with_diagnostics`

Parse source without forcing interactive clients to catch exceptions.

### `to_sympy`

Export to SymPy; EML is represented by its defining elementary form.

## `eml2math.rewrite`

### `DeclarativeRule`

A serializable rewrite relation with priority and optional assumptions.

### `Pattern`

Type alias.

### `RewriteDirection`

Enum where members are also (and must be) strings

### `RewriteRule`

A named local transformation; returning ``None`` means no match.

### `RewriteStep`

One auditable simplification event.

### `RuleConflict`

A conservative indication that two rules may compete at the same root.

### `RuleRegistry`

An ordered, user-extensible set of rewrite rules.

### `Wildcard`

A named placeholder in a declarative expression pattern.

### `default_rules`

Return the conservative built-in rewrite sequence.

### `detect_conflicts`

Report equal left-side patterns with incompatible replacements.

### `match`

Match a pattern and return consistent wildcard bindings, if any.

### `positive`

Build a reusable condition requiring one wildcard to be positive.

### `substitute`

Instantiate a replacement pattern from matcher bindings.

## `eml2math.simplify`

### `OptimizationTarget`

The conservative objective used to select a local rewrite.

### `SimplificationError`

Raised when a user rule creates a rewrite cycle or exceeds the limit.

### `SimplificationResult`

Final expression plus an auditable sequence of rewrite steps.

### `Simplifier`

Apply ordered local rewrites bottom-up until the tree is stable.

### `simplify`

Simplify with the built-in exact rule set.

## `eml2math.identities`

### `Confidence`

Evidence levels for identities contributed by users and researchers.

### `Identity`

A documented expression equality and its scientific provenance.

### `IdentityDatabase`

An in-memory collection with JSON pack import/export support.

### `eml_of_exp`

Apply ``eml(a, exp(b)) = exp(a) - b`` when its pattern is present.

### `unfold_eml`

Expand an EML node to its defining elementary expression.

## `eml2math.verify`

### `ConfidenceReport`

Evidence from one or more verification modes, never a proof by default.

### `Interval`

Closed real interval used for coarse deterministic domain checks.

### `VerificationMode`

Verification backends currently provided by the dependency-free core.

### `VerificationResult`

VerificationResult(equivalent: 'bool', valid_samples: 'int', attempted_samples: 'int', maximum_error: 'float', counterexample: 'Mapping[str, float] | None' = None)

### `interval_evaluate`

Evaluate a conservative real interval, including trigonometric ranges.

### `verify`

Collect complementary verification evidence in a confidence report.

### `verify_equivalent`

Probabilistically check two real expressions on jointly valid samples.
