# pyrule Roadmap

This roadmap keeps `pyrule` intentionally small: a production-grade authorization core for roles, permissions, subscription entitlements, and limits, plus optional integration guidance for common host frameworks.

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

## Phase 5: Packaging And Release

Status: implemented.

- Package metadata is defined in `pyproject.toml`.
- The package has been published.
- A GitHub release exists.
- YAML support remains optional through `pyrule[yaml]`.
- Positioning language:

> `pyscoped` isolates tenant and object context. `pyrule` evaluates roles, subscription entitlements, limits, and rules inside that context.

## Phase 6: Framework Integration Examples

Goal: show how applications can wire `pyrule` into common frameworks without coupling the runtime core to those frameworks.

- Add a FastAPI example that demonstrates:
  - constructing an `AuthorizationEngine`
  - resolving actor and scope from request dependencies
  - returning structured denial responses from `Decision`
  - keeping database/session logic in the application layer
- Add a Django example that demonstrates:
  - view-level authorization checks
  - mapping request user and tenant context into providers
  - handling `PermissionDenied` or denied `Decision` results
- Add a SQLAlchemy usage-provider example that demonstrates:
  - counting current usage for a plan limit
  - passing host-owned context into `usage_provider`
  - avoiding any persistence dependency in `src/pyrule`

## Phase 7: Subscription Integration Examples

Goal: document how billing products map into `pyrule` plans without making billing a role-permission concern.

- Add a Stripe mapping example for resolving subscription state into plan names.
- Show how entitlements remain plan features and limits inside the matrix.
- Document failure behavior for missing plans, inactive subscriptions, and unknown billing state.

## Later, Only If Needed

These are useful but should not expand the core until there is clear demand.

- CLI helpers:
  - `pyrule validate`
  - `pyrule explain`
  - `pyrule matrix`
- Markdown matrix export for docs and admin review.
- Typed schema objects for generated documentation.

## Guardrails

- Keep the package small and boring.
- Prefer explicit Python callables over embedded mini-languages.
- Return structured decisions instead of hiding denial context.
- Keep billing entitlements separate from role permissions, but evaluate them in one check.
- Avoid persistence, background jobs, and framework coupling in the core.
- Keep framework adapters and examples outside `src/pyrule` unless the project intentionally adopts optional extras.
