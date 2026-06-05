# SaaS Examples

These examples show common product gates that fit `pyrule`.

## Free, Pro, Enterprise

```python
matrix = Matrix.from_dict({
    "permissions": {
        "project.create": {"limit": "projects.max"},
        "project.read": {},
        "member.invite": {"limit": "seats.max"},
        "export.csv": {"feature": "export.csv"},
        "audit_log.view": {"feature": "audit_logs"},
    },
    "roles": {
        "owner": ["*"],
        "admin": ["project.*", "member.invite", "export.csv"],
        "viewer": ["project.read"],
    },
    "plans": {
        "free": {
            "features": {"export.csv": False, "audit_logs": False},
            "limits": {"projects.max": 3, "seats.max": 1},
        },
        "pro": {
            "features": {"export.csv": True, "audit_logs": True},
            "limits": {"projects.max": 50, "seats.max": 10},
        },
        "enterprise": {
            "features": {"export.csv": True, "audit_logs": True},
            "limits": {"projects.max": "unlimited", "seats.max": "unlimited"},
        },
    },
})
```

## Seat Limits

```python
def get_usage(key, actor, scope, resource, context):
    if key == "seats.max":
        return scope.active_member_count
    if key == "projects.max":
        return scope.project_count
    return None

from pyrule import DenialReason

decision = engine.check(admin, "member.invite", scope=tenant)

if decision.reason == DenialReason.LIMIT_EXCEEDED:
    show_seat_limit_message(decision.current, decision.maximum)
```

## Feature Gates

```python
decision = engine.check(user, "export.csv", scope=tenant)

if decision.reason == DenialReason.FEATURE_NOT_ENTITLED:
    show_upgrade_prompt("CSV export is available on Pro.")
```

## Billing Access

Keep billing permissions role-based, separate from subscription features.

```python
matrix = Matrix.from_dict({
    "permissions": ["billing.view", "billing.update"],
    "roles": {
        "owner": ["billing.*"],
        "billing_admin": ["billing.view", "billing.update"],
        "member": [],
    },
})
```

## Readonly Subscription State

Use a rule for operational state that is not exactly a role or plan feature.

```python
matrix = Matrix.from_dict({
    "permissions": ["project.create"],
    "roles": {"admin": ["project.create"]},
    "rules": [
        {
            "name": "past_due_accounts_are_readonly",
            "action": "project.create",
            "deny_if": "account_past_due",
        }
    ],
})

engine = AuthorizationEngine(
    matrix=matrix,
    role_provider=get_roles,
    predicates={
        "account_past_due": lambda actor, scope, resource, context: (
            scope.subscription_status == "past_due"
        ),
    },
)
```
