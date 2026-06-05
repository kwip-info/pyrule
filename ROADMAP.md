# pyrule Roadmap

This roadmap keeps `pyrule` intentionally small: a production-grade authorization core for roles, permissions, subscription entitlements, and limits, plus enough documentation and packaging to make it usable without adopting a framework.

## Phase 1: Core Engine

Status: implemented.

- Framework-agnostic `AuthorizationEngine`.
- Structured `Decision` results with denial reasons.
- Declarative `Matrix` loading from dictionaries, JSON, and optional YAML.
- Permission metadata for required features and limits.
- Role grants with exact matches, `*`, and prefix wildcards such as `project.*`.
- Plan features and numeric limits, including `unlimited`.
- Runtime providers for actor roles, tenant plan selection, and usage.
- Unit coverage for parsing, validation, entitlement checks, limit checks, and `require()`.

## Phase 2: Rules

Status: implemented.

- First-class rule models for conditional checks attached to actions.
- Simple context predicates supplied by application code.
- Explicit and inspectable rule evaluation.
- Deterministic decision order:
  - unknown permission
  - role grant
  - feature entitlement
  - limit check
  - custom rules
- Denial metadata identifies the rule and predicate that blocked access.
- Tests cover allow rules, deny rules, missing predicates, wildcard rules, and rule validation.

API shape:

```python
matrix = Matrix.from_dict({
    "rules": [
        {
            "name": "project_scope_required",
            "action": "project.update",
            "require": "resource_in_scope",
        }
    ]
})

engine = AuthorizationEngine(
    matrix=matrix,
    role_provider=get_roles,
    plan_provider=get_plan,
    predicates={
        "resource_in_scope": lambda actor, scope, resource, context: (
            resource.tenant_id == scope.id
        ),
    },
)
```

Non-goal: building a full expression parser in this phase.

## Phase 3: Documentation

Status: implemented.

- Expanded `README.md` with:
  - installation
  - quick start
  - documentation index
  - project positioning
- Added a compact schema reference for:
  - `permissions`
  - `roles`
  - `plans`
  - `features`
  - `limits`
  - `rules`
- Added decision handling docs.
- Added rule docs with predicate behavior and evaluation order.
- Added examples for common SaaS cases:
  - free/pro/enterprise plans
  - seat limits
  - project limits
  - export feature gates
  - role-based billing access
- Added a short integration note for `pyscoped`:
  - `pyscoped` manages scope isolation.
  - `pyrule` evaluates what can happen inside that scope.

## Phase 4: Project Instructions

Status: implemented.

- Added `AGENTS.md` for general coding-agent instructions.
- Added `CLAUDE.md` for Claude-specific local workflow notes.
- Documented project expectations:
  - no proof-of-concept code
  - standard-library runtime by default
  - optional dependencies only where they buy clear value
  - tests required for behavioral changes
  - keep the core framework-agnostic
  - do not introduce persistence or web-framework adapters into the core package

## Phase 5: Packaging And Release Prep

Goal: make the package publishable and easy to consume.

- Confirm package metadata in `pyproject.toml`.
- Add license file.
- Add changelog.
- Add a minimal release checklist.
- Add CI for supported Python versions.
- Validate build output:

```bash
python3 -m build
python3 -m twine check dist/*
```

- Decide whether YAML support remains optional as `pyrule[yaml]`.
- Decide initial version target, likely `0.1.0`.

## Phase 6: Publish And Cross-Link

Goal: make the project available and position it clearly beside `pyscoped`.

- Push repository to GitHub.
- Publish package when ready.
- Add documentation links from the `pyscoped` site when useful.
- Positioning language:

> `pyscoped` isolates tenant and object context. `pyrule` evaluates roles, subscription entitlements, limits, and rules inside that context.

## Later, Only If Needed

These are useful but should not block the first usable release.

- CLI helpers:
  - `pyrule validate`
  - `pyrule explain`
  - `pyrule matrix`
- Framework adapters:
  - FastAPI dependency helper
  - Django decorator or middleware helper
  - SQLAlchemy usage-provider examples
- Stripe adapter examples for mapping subscriptions to plan names.
- Markdown matrix export for docs and admin review.
- Typed schema objects for generated documentation.

## Guardrails

- Keep the package small and boring.
- Prefer explicit Python callables over embedded mini-languages.
- Return structured decisions instead of hiding denial context.
- Keep billing entitlements separate from role permissions, but evaluate them in one check.
- Avoid persistence, background jobs, and framework coupling in the core.
