"""Generate compact API documentation from public-module docstrings."""

from __future__ import annotations

import importlib
import inspect
from pathlib import Path

MODULES = (
    "eml2math",
    "eml2math.ast",
    "eml2math.constructions",
    "eml2math.core",
    "eml2math.dag",
    "eml2math.decompile",
    "eml2math.parser",
    "eml2math.rewrite",
    "eml2math.simplify",
    "eml2math.identities",
    "eml2math.verify",
)


def main() -> None:
    lines = ["# Generated API reference", ""]
    for name in MODULES:
        module = importlib.import_module(name)
        lines.extend((f"## `{name}`", ""))
        for public_name in getattr(module, "__all__", ()):
            value = getattr(module, public_name)
            summary = inspect.getdoc(value) or "No documentation supplied."
            lines.extend((f"### `{public_name}`", "", summary.split("\n\n")[0], ""))
    Path("docs/reference.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
