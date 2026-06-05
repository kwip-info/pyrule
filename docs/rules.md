# Rules

Rules add application-specific conditions without creating a custom policy language.

The matrix declares rule names, actions, and predicate names. The application provides Python callables for those predicates.

## Evaluation Order

`AuthorizationEngine.check()` evaluates in this order:

1. Unknown permission.
2. Role grant.
3. Required feature.
4. Required limit.
5. Rules.

Rules run only after the actor has the role grant and the subscription gates pass.

## Predicate Signature

Predicates receive:

```python
def predicate(actor, scope, resource, context):
    return True
```

- `actor`: the user or service trying to act.
- `scope`: the tenant, account, organization, or object scope.
- `resource`: the target object, if any.
- `context`: request-specific data supplied to `check()`.

## Require Rules

`require` predicates must return `True`.

```python
matrix = Matrix.from_dict({
    "permissions": ["project.update"],
    "roles": {"admin": ["project.update"]},
    "rules": [
        {
            "name": "project_scope_required",
            "action": "project.update",
            "require": "resource_in_scope",
        }
    ],
})
```

## Deny Rules

`deny_if` predicates deny when they return `True`.

```python
matrix = Matrix.from_dict({
    "permissions": ["project.delete"],
    "roles": {"admin": ["project.delete"]},
    "rules": [
        {
            "name": "readonly_accounts_cannot_delete",
            "action": "project.delete",
            "deny_if": "account_readonly",
        }
    ],
})
```

## Register Predicates

```python
engine = AuthorizationEngine(
    matrix=matrix,
    role_provider=get_roles,
    predicates={
        "resource_in_scope": lambda actor, scope, resource, context: (
            resource.tenant_id == scope.id
        ),
        "account_readonly": lambda actor, scope, resource, context: (
            context.get("readonly", False)
        ),
    },
)
```

## Missing Predicates

If a rule references a predicate that was not supplied, access is denied with `unknown_predicate`. This makes configuration errors fail closed.
