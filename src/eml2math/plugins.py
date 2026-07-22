"""Small plugin protocol that keeps optional research features out of core."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Protocol

from eml2math.identities import Identity
from eml2math.rewrite import DeclarativeRule, RewriteRule, RuleRegistry


class Plugin(Protocol):
    """A plugin contributes capabilities through a stable registration hook."""

    name: str

    def register(self, registry: PluginRegistry) -> None:
        """Register capabilities without mutating package-global state."""


@dataclass(slots=True)
class PluginRegistry:
    """Dependency-injection container for optional EML ecosystem extensions."""

    rewrites: RuleRegistry = field(default_factory=RuleRegistry)
    identities: list[Identity] = field(default_factory=list)
    parsers: dict[str, Callable[..., object]] = field(default_factory=dict)
    printers: dict[str, Callable[..., str]] = field(default_factory=dict)
    optimizers: dict[str, Callable[..., object]] = field(default_factory=dict)
    search_algorithms: dict[str, Callable[..., object]] = field(default_factory=dict)
    visualizers: dict[str, Callable[..., str]] = field(default_factory=dict)

    def add_rule(self, rule: RewriteRule | DeclarativeRule) -> None:
        """Register an extension rewrite rule."""
        self.rewrites.register(rule)

    def add_identity(self, identity: Identity) -> None:
        """Register an extension identity."""
        self.identities.append(identity)


def load(plugin: Plugin, registry: PluginRegistry | None = None) -> PluginRegistry:
    """Load one explicit plugin; entry-point discovery remains optional future work."""
    target = registry or PluginRegistry()
    plugin.register(target)
    return target
