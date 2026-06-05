# Agent Instructions

This repository is intentionally small. Treat changes as production work, not prototypes.

## Project Shape

- Package source lives in `src/pyrule`.
- Tests live in `tests`.
- User-facing docs live in `README.md` and `docs/`.
- Planning notes live in `ROADMAP.md`.

## Core Boundaries

- Keep the runtime core framework-agnostic.
- Do not add persistence, background jobs, web middleware, or web-framework adapters to `src/pyrule`.
- Keep role lookup, plan lookup, usage counting, and predicates supplied by host-application providers.
- Keep billing entitlements separate from role permissions, but evaluate them through one decision path.
- Prefer explicit Python callables over embedded mini-languages.
- Return structured decisions; do not replace denial detail with bare booleans.

## Dependency Policy

- The core runtime should use the Python standard library by default.
- Optional dependencies are acceptable only when they buy clear value and stay behind extras.
- YAML support should remain optional through `pyrule[yaml]`.
- Do not introduce a required test runner unless the project intentionally adopts one.

## Quality Bar

- Do not submit proof-of-concept code.
- Keep APIs small, typed, and predictable.
- Preserve deterministic authorization behavior.
- Add tests for behavioral changes.
- Update docs when public API or matrix schema behavior changes.
- Avoid unrelated refactors while implementing a requested phase or fix.

## Test Command

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3 -m unittest discover -s tests
```

The `PYTHONDONTWRITEBYTECODE=1` flag avoids creating `__pycache__` files during local verification.

## Useful Local Checks

```bash
git status --short
rg --files
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3 -m unittest discover -s tests
```

## Release Work

Before release-oriented changes, verify:

- `pyproject.toml` metadata is current.
- `README.md` describes the supported API accurately.
- `docs/schema.md` matches the matrix parser.
- Tests cover any newly documented behavior.
- Build and package checks are covered by the release checklist once it exists.
