"""Public API for EML parsing, symbolic simplification, and rendering."""

from eml2math import constructions
from eml2math.assumptions import Assumptions
from eml2math.ast import (
    EML,
    Add,
    Constant,
    Divide,
    Exp,
    Function,
    Log,
    Multiply,
    Negate,
    Power,
    Subtract,
    Variable,
)
from eml2math.core import Complexity, canonicalize, complexity, fingerprint
from eml2math.dag import ExpressionDag, common_subexpressions
from eml2math.decompile import (
    DecompilationResult,
    decompile,
    decompiler_rules,
    recognition_rules,
)
from eml2math.discovery import DiscoveryCandidate, discover_identities
from eml2math.egraph import EGraph, SaturationResult
from eml2math.evaluate import EvaluationError, evaluate, variables
from eml2math.identities.handoff import handoff_database, handoff_identities
from eml2math.parser import ParseError, parse, parse_latex, parse_with_diagnostics
from eml2math.printer import to_latex, to_text, to_unicode
from eml2math.proving import (
    ProofResult,
    ProofStatus,
    StructuralProver,
    SymPyProver,
    Z3Prover,
)
from eml2math.rewrite import RewriteRule, RuleRegistry
from eml2math.simplify import (
    OptimizationTarget,
    SimplificationError,
    SimplificationResult,
    Simplifier,
    simplify,
)
from eml2math.verify import (
    ConfidenceReport,
    VerificationResult,
    verify,
    verify_equivalent,
)

__all__ = [
    "Add",
    "Assumptions",
    "canonicalize",
    "common_subexpressions",
    "Complexity",
    "complexity",
    "ConfidenceReport",
    "Constant",
    "constructions",
    "DecompilationResult",
    "decompile",
    "decompiler_rules",
    "Divide",
    "DiscoveryCandidate",
    "discover_identities",
    "EML",
    "EGraph",
    "EvaluationError",
    "Exp",
    "ExpressionDag",
    "fingerprint",
    "Function",
    "handoff_database",
    "handoff_identities",
    "Log",
    "Multiply",
    "Negate",
    "OptimizationTarget",
    "ParseError",
    "Power",
    "ProofResult",
    "ProofStatus",
    "RewriteRule",
    "RuleRegistry",
    "SimplificationError",
    "SimplificationResult",
    "Simplifier",
    "SaturationResult",
    "StructuralProver",
    "Subtract",
    "SymPyProver",
    "Variable",
    "VerificationResult",
    "evaluate",
    "parse",
    "parse_latex",
    "parse_with_diagnostics",
    "recognition_rules",
    "simplify",
    "to_latex",
    "to_text",
    "to_unicode",
    "variables",
    "verify",
    "verify_equivalent",
    "Z3Prover",
]
