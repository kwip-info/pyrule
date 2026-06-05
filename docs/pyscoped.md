# Using pyrule With pyscoped

`pyscoped` and `pyrule` solve adjacent problems.

`pyscoped` isolates tenant and object context. `pyrule` evaluates roles, subscription entitlements, limits, and rules inside that context.

In practice:

```python
tenant = current_tenant()
project = get_project()

engine.require(
    actor=current_user(),
    action="project.update",
    resource=project,
    scope=tenant,
)
```

A scoped application can pass the active tenant or object scope directly to `pyrule`:

```python
with scoped(tenant=tenant):
    engine.require(current_user(), "project.create", scope=tenant)
```

Recommended boundary:

- Let `pyscoped` decide what tenant or object context is active.
- Let `pyrule` decide whether the actor can perform the requested action in that context.
- Keep role lookups, plan lookups, and usage counts in host-application provider functions.

This keeps both libraries small and composable.
