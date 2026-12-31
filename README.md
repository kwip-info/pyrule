[![KWIP · pyrule · Authorization decisions in Python](https://kwip.info/cards/pyrule.png?v=5690595a8c1e)](https://kwip.info/work/pyrule/)

# pyrule

**Two people try to create a project. Both are denied. What should the application tell each one?**

A viewer needs permission. An administrator whose team is already at its limit needs more capacity. `pyrule` evaluates roles, plan features, quotas and application rules in one call and returns a structured decision that explains the outcome.

[Python authorization with roles and usage limits](https://kwip.info/work/pyrule/) · [Trevor Ewert on LinkedIn](https://www.linkedin.com/in/trevor-ewert/) · [MIT license](LICENSE)

## Install

Use Python 3.9 or newer. The distribution is named `pyscoped-rules` and the Python import is `pyrule`. From a fresh virtual environment, install from source.

```bash
git clone https://github.com/kwip-info/pyrule.git
cd pyrule
python3 -m pip install -e .
```

YAML matrix files are optional:

```bash
python3 -m pip install -e ".[yaml]"
```

## Quick Start

Run the block below in a Python session. These fictional providers look up roles by user and team. In a real application the host supplies trusted identity, membership, usage and plan data.

```python
from types import SimpleNamespace
from pyrule import AuthorizationEngine, DenialReason, Matrix

matrix = Matrix.from_dict({
    "permissions": {
        "project.create": {"limit": "projects.max"},
        "project.read": {},
        "project.update": {},
        "export.csv": {"feature": "export.csv"},
    },
    "roles": {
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
    },
    "rules": [
        {
            "name": "project_scope_required",
            "action": "project.*",
            "require": "resource_in_scope",
        },
    ],
})

tenant = SimpleNamespace(id="studio", plan="free", projects=3)
memberships = {("alex", "studio"): ["viewer"], ("jo", "studio"): ["admin"]}

engine = AuthorizationEngine(
    matrix=matrix,
    role_provider=lambda actor, scope: memberships.get((actor, scope.id), []),
    plan_provider=lambda scope: scope.plan,
    usage_provider=lambda key, actor, scope, resource, context: scope.projects,
    predicates={
        "resource_in_scope": lambda actor, scope, resource, context: (
            resource is None or resource.tenant_id == scope.id
        ),
    },
)

viewer = engine.check("alex", "project.create", scope=tenant)
admin = engine.check("jo", "project.create", scope=tenant)
assert viewer.reason == DenialReason.MISSING_PERMISSION
assert admin.reason == DenialReason.LIMIT_EXCEEDED

tenant.projects = 2
assert engine.check("jo", "project.create", scope=tenant).allowed
```

The third check succeeds because the administrator has permission and the team has room for another project. The check reads usage. The host application remains responsible for reserving capacity and committing the change.

## Documentation

- [Quick Start](docs/quickstart.md)
- [Matrix Schema](docs/schema.md)
- [Decisions](docs/decisions.md)
- [Rules](docs/rules.md)
- [SaaS Examples](docs/saas-examples.md)
- [Using pyrule With pyscoped](docs/pyscoped.md)

## Core Ideas

- Permissions describe actions such as `project.create` or `export.csv`.
- Roles grant permissions to actors inside a scope.
- Plans grant subscription features and numeric limits to a tenant or account.
- Rules apply host-application predicates after the basic role, feature, and limit checks pass.
- Decisions keep structured denial reasons for UI, logs, and audits.

## Runtime Dependencies

The core package uses the Python standard library. YAML support is optional through the `yaml` extra.

## Testing

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3 -m unittest discover -s tests
```
