# Claude Notes

Use these notes when working on `pyrule` with Claude or another coding agent that reads Claude-style project instructions.

## Default Workflow

1. Inspect the current files before editing.
2. Keep changes scoped to the requested phase or bug.
3. Prefer small, production-grade increments over broad rewrites.
4. Run the test command before handing work back.
5. Summarize changed files and verification results.

## Test Command

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3 -m unittest discover -s tests
```

Use `python3`; this environment may not have `python` on `PATH`.

## Design Preferences

- Keep `pyrule` boring and explicit.
- Do not build a policy expression parser unless the roadmap is intentionally changed.
- Do not couple the package to Django, FastAPI, Flask, SQLAlchemy, Stripe, or `pyscoped`.
- Framework and billing-system examples belong in docs or later adapters, not in the core.
- Prefer immutable value objects for parsed matrix data.
- Prefer structured failure modes through `Decision` and `DenialReason`.

## Current Architecture

- `Matrix` parses and validates static definitions.
- `AuthorizationEngine` evaluates runtime providers against the matrix.
- `Decision` communicates allow/deny results.
- Host applications provide:
  - `role_provider`
  - `plan_provider`
  - `usage_provider`
  - named rule predicates

## Documentation Expectations

Update docs when changing public behavior:

- `README.md` for high-level usage.
- `docs/schema.md` for matrix shape.
- `docs/decisions.md` for decision fields or denial reasons.
- `docs/rules.md` for rule evaluation.
- `docs/saas-examples.md` for product-oriented examples.
- `docs/pyscoped.md` only for integration positioning.

## Things To Avoid

- POC scaffolding.
- Hidden global state.
- Required runtime dependencies without a clear reason.
- Persistence or database assumptions.
- Web-framework-specific objects in the core API.
- Silent allow behavior when configuration is missing. Configuration errors should fail closed.
