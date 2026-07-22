"""Command-line entry point for quick EML decompilation."""

from __future__ import annotations

import argparse

from eml2math import decompile, parse, simplify, to_latex, to_text, to_unicode


def main() -> None:
    parser = argparse.ArgumentParser(description="Simplify an EML expression.")
    parser.add_argument("expression")
    parser.add_argument(
        "--format", choices=("text", "unicode", "latex"), default="text"
    )
    parser.add_argument(
        "--decompile",
        action="store_true",
        help="recognize verified handoff constructions before simplifying",
    )
    args = parser.parse_args()
    tree = parse(args.expression)
    expression = decompile(tree).expression if args.decompile else simplify(tree)
    print(
        {"text": to_text, "unicode": to_unicode, "latex": to_latex}[args.format](
            expression
        )
    )


if __name__ == "__main__":
    main()
