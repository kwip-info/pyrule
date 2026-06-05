# Matrix Schema

A matrix is a dictionary, JSON file, or YAML file with up to four top-level sections:

```python
{
    "permissions": {},
    "roles": {},
    "plans": {},
    "rules": [],
}
```

## Permissions

Permissions are action names. They can be declared as a list:

```python
{
    "permissions": ["project.read", "project.update"]
}
```

Or as a mapping with metadata:

```python
{
    "permissions": {
        "project.create": {
            "description": "Create a project inside a tenant.",
            "limit": "projects.max",
        },
        "export.csv": {
            "feature": "export.csv",
        },
    }
}
```

Supported permission fields:

- `description`: optional human-readable text.
- `feature`: optional plan feature required before the action can proceed.
- `limit`: optional plan limit checked before the action can proceed.
- `metadata`: optional application-owned mapping.

## Roles

Roles map names to granted permissions.

```python
{
    "roles": {
        "owner": {"grants": ["*"]},
        "admin": {"grants": ["project.*", "member.invite"]},
        "viewer": {"grants": ["project.read"]},
    }
}
```

Compact list syntax is also supported:

```python
{
    "roles": {
        "viewer": ["project.read"]
    }
}
```

Grant patterns:

- `project.read`: exact permission.
- `project.*`: prefix wildcard.
- `*`: all permissions.

When permissions are declared, exact role grants must reference known permissions. Wildcard grants are validated at decision time.

## Plans

Plans define subscription features and limits.

```python
{
    "plans": {
        "free": {
            "features": {"export.csv": False},
            "limits": {"projects.max": 3, "seats.max": 1},
        },
        "pro": {
            "features": {"export.csv": True},
            "limits": {"projects.max": 50, "seats.max": 10},
        },
        "enterprise": {
            "features": {"export.csv": True},
            "limits": {"projects.max": "unlimited", "seats.max": "unlimited"},
        },
    }
}
```

Limit values must be non-negative numbers, `None`, or `"unlimited"`. `None` is treated as unlimited.

## Rules

Rules attach named predicates to actions.

```python
{
    "rules": [
        {
            "name": "project_scope_required",
            "action": "project.*",
            "require": "resource_in_scope",
        },
        {
            "name": "readonly_accounts_cannot_update",
            "action": "project.update",
            "deny_if": ["account_readonly"],
        },
    ]
}
```

Supported rule fields:

- `name`: unique rule name. If omitted, `rule_1`, `rule_2`, and so on are assigned.
- `action`: exact action, `*`, or prefix wildcard such as `project.*`.
- `require`: predicate name or list of predicate names that must return `True`.
- `deny_if`: predicate name or list of predicate names that deny when they return `True`.
- `description`: optional human-readable text.
- `metadata`: optional application-owned mapping.

Rules intentionally reference predicates by name. The application supplies the predicate callables to `AuthorizationEngine`.
