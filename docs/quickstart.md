# Quick Start

This guide shows the smallest useful `pyrule` setup: roles, a subscription plan, one usage limit, one feature entitlement, and one rule.

## Define A Matrix

```python
from pyrule import Matrix

matrix = Matrix.from_dict({
    "permissions": {
        "project.create": {"limit": "projects.max"},
        "project.read": {},
        "project.update": {},
        "export.csv": {"feature": "export.csv"},
    },
    "roles": {
        "owner": {"grants": ["*"]},
        "admin": {"grants": ["project.*", "export.csv"]},
        "viewer": {"grants": ["project.read"]},
    },
    "plans": {
        "free": {
            "features": {"export.csv": False},
            "limits": {"projects.max": 3},
        },
        "pro": {
            "features": {"export.csv": True},
            "limits": {"projects.max": 50},
        },
        "enterprise": {
            "features": {"export.csv": True},
            "limits": {"projects.max": "unlimited"},
        },
    },
    "rules": [
        {
            "name": "project_scope_required",
            "action": "project.*",
            "require": "resource_in_scope",
        }
    ],
})
```

## Create An Engine

```python
from pyrule import AuthorizationEngine, DenialReason

def get_roles(actor, scope):
    return actor.roles_for(scope)

def get_plan(scope):
    return scope.plan_name

def get_usage(key, actor, scope, resource, context):
    if key == "projects.max":
        return scope.project_count
    return None

def resource_in_scope(actor, scope, resource, context):
    return resource is None or resource.tenant_id == scope.id

engine = AuthorizationEngine(
    matrix=matrix,
    role_provider=get_roles,
    plan_provider=get_plan,
    usage_provider=get_usage,
    predicates={"resource_in_scope": resource_in_scope},
)
```

## Check Access

```python
decision = engine.check(user, "project.create", scope=tenant)

if decision.allowed:
    create_project()
elif decision.reason == DenialReason.LIMIT_EXCEEDED:
    show_limit_message(decision.maximum)
elif decision.reason == DenialReason.MISSING_PERMISSION:
    show_contact_admin_message()
```

Use `require()` when denial should raise:

```python
engine.require(user, "project.update", resource=project, scope=tenant)
```

`require()` raises `PermissionDenied`, and the original `Decision` is available as `exc.decision`.
