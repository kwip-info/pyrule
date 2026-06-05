# Decisions

Every access check returns a `Decision`.

```python
from pyrule import DenialReason

decision = engine.check(user, "export.csv", resource=report, scope=tenant)
```

Allowed decisions have `allowed=True` and no denial reason:

```python
if decision.allowed:
    export_report()
```

Denied decisions include structured fields:

```python
if not decision.allowed:
    audit_log(
        action=decision.action,
        reason=decision.reason,
        role_names=decision.roles,
        plan=decision.plan,
        feature=decision.feature,
        limit=decision.limit,
        rule=decision.rule,
        predicate=decision.predicate,
    )
```

## Denial Reasons

- `unknown_permission`: the action is not declared in the matrix.
- `missing_permission`: the actor's roles do not grant the action.
- `unknown_role`: the actor only has role names that are not defined in the matrix.
- `unknown_plan`: no plan is available for a feature or limit check.
- `feature_not_entitled`: the plan does not include a required feature or limit.
- `limit_exceeded`: current usage is greater than or equal to the plan limit.
- `usage_unavailable`: a required limit could not be checked.
- `unknown_predicate`: a rule references a predicate not supplied to the engine.
- `rule_denied`: a rule predicate blocked access.

## Raising On Denial

Use `require()` when denial should raise:

```python
from pyrule import PermissionDenied

try:
    engine.require(user, "project.update", resource=project, scope=tenant)
except PermissionDenied as exc:
    decision = exc.decision
    handle_denial(decision)
```

## UI Handling

Structured reasons let product code choose the right message.

```python
decision = engine.check(user, "export.csv", scope=tenant)

if decision.allowed:
    show_export_button()
elif decision.reason == DenialReason.FEATURE_NOT_ENTITLED:
    show_upgrade_prompt()
elif decision.reason == DenialReason.MISSING_PERMISSION:
    show_contact_admin_message()
```
