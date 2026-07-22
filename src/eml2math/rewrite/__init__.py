"""Composable exact rewrite rules."""

from eml2math.rewrite.declarative import (
    DeclarativeRule,
    Pattern,
    RewriteDirection,
    RewriteStep,
    RuleConflict,
    Wildcard,
    detect_conflicts,
    match,
    positive,
    substitute,
)
from eml2math.rewrite.rules import RewriteRule, RuleRegistry, default_rules

__all__ = [
    "DeclarativeRule",
    "Pattern",
    "RewriteDirection",
    "RewriteRule",
    "RewriteStep",
    "RuleConflict",
    "RuleRegistry",
    "Wildcard",
    "default_rules",
    "detect_conflicts",
    "match",
    "positive",
    "substitute",
]
