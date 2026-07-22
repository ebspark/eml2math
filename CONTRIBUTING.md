# Contributing to eml2math

Thanks for helping make EML tooling reliable and useful.

## Development setup

Use Python 3.12 or newer, then install the project with development tools:

```bash
python -m pip install -e '.[dev]'
```

Run the complete local gate before opening a pull request:

```bash
pytest
ruff check .
black --check .
```

## Design expectations

Keep AST nodes immutable and parser-independent. Add behaviour through small,
typed modules rather than coupling parsing, simplification, and rendering.
Rewrite rules must be mathematically exact over their stated real-domain
assumptions; avoid rules that silently broaden a domain (for example, `x / x`
is not universally `1`). Add direct tests and, where useful, a numerical
verification test for every identity.

Please keep public APIs documented, preserve the zero-runtime-dependency core,
and include a concise changelog note in the pull request description.
