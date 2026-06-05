"""Matrix parsing and validation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping, Optional

from .exceptions import MatrixError
from .models import Permission, Plan, Role, Rule, UNLIMITED, LimitValue


class Matrix:
    """Declarative authorization matrix.

    A matrix contains the static product definitions: known permissions, roles,
    and subscription plans. Runtime actor roles, tenant plan selection, and usage
    are supplied to `AuthorizationEngine` by providers.
    """

    def __init__(
        self,
        *,
        permissions: Optional[Mapping[str, Permission]] = None,
        roles: Optional[Mapping[str, Role]] = None,
        plans: Optional[Mapping[str, Plan]] = None,
        rules: Optional[tuple[Rule, ...]] = None,
    ):
        self.permissions = dict(permissions or {})
        self.roles = dict(roles or {})
        self.plans = dict(plans or {})
        self.rules = tuple(rules or ())
        self._validate()

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Matrix":
        if not isinstance(data, Mapping):
            raise MatrixError("Matrix data must be a mapping.")

        return cls(
            permissions=_parse_permissions(data.get("permissions", {})),
            roles=_parse_roles(data.get("roles", {})),
            plans=_parse_plans(data.get("plans", {})),
            rules=_parse_rules(data.get("rules", ())),
        )

    @classmethod
    def from_json(cls, path: str | Path) -> "Matrix":
        with Path(path).open("r", encoding="utf-8") as handle:
            return cls.from_dict(json.load(handle))

    @classmethod
    def from_yaml(cls, path: str | Path) -> "Matrix":
        try:
            import yaml  # type: ignore
        except ImportError as exc:
            raise MatrixError("YAML loading requires installing pyrule[yaml].") from exc

        with Path(path).open("r", encoding="utf-8") as handle:
            data = yaml.safe_load(handle)
        return cls.from_dict(data or {})

    @classmethod
    def from_file(cls, path: str | Path) -> "Matrix":
        resolved = Path(path)
        suffix = resolved.suffix.lower()
        if suffix == ".json":
            return cls.from_json(resolved)
        if suffix in {".yaml", ".yml"}:
            return cls.from_yaml(resolved)
        raise MatrixError(f"Unsupported matrix file extension: {resolved.suffix}")

    def permission(self, action: str) -> Optional[Permission]:
        return self.permissions.get(action)

    def role(self, name: str) -> Optional[Role]:
        return self.roles.get(name)

    def plan(self, name: str) -> Optional[Plan]:
        return self.plans.get(name)

    def rules_for(self, action: str) -> tuple[Rule, ...]:
        return tuple(rule for rule in self.rules if self.grants_action(rule.action, action))

    def is_known_permission(self, action: str) -> bool:
        if not self.permissions:
            return True
        return action in self.permissions

    def grants_action(self, grant: str, action: str) -> bool:
        if grant == "*":
            return True
        if grant.endswith(".*"):
            prefix = grant[:-1]
            return action.startswith(prefix)
        return grant == action

    def _validate(self) -> None:
        for role in self.roles.values():
            for grant in role.grants:
                if grant == "*" or grant.endswith(".*"):
                    continue
                if self.permissions and grant not in self.permissions:
                    raise MatrixError(
                        f"Role '{role.name}' grants unknown permission '{grant}'."
                    )
        for rule in self.rules:
            if rule.action == "*" or rule.action.endswith(".*"):
                continue
            if self.permissions and rule.action not in self.permissions:
                raise MatrixError(
                    f"Rule '{rule.name}' references unknown permission '{rule.action}'."
                )


def _parse_permissions(raw: Any) -> dict[str, Permission]:
    if raw is None:
        return {}
    if isinstance(raw, (list, tuple, set)):
        return {str(name): Permission(name=str(name)) for name in raw}
    if not isinstance(raw, Mapping):
        raise MatrixError("'permissions' must be a mapping or list.")

    permissions: dict[str, Permission] = {}
    for name, value in raw.items():
        permission_name = str(name)
        if value is None:
            value = {}
        if isinstance(value, str):
            value = {"description": value}
        if not isinstance(value, Mapping):
            raise MatrixError(f"Permission '{permission_name}' must be a mapping.")
        metadata = dict(value.get("metadata", {}))
        permissions[permission_name] = Permission(
            name=permission_name,
            description=str(value.get("description", "")),
            feature=_optional_string(value.get("feature")),
            limit=_optional_string(value.get("limit")),
            metadata=metadata,
        )
    return permissions


def _parse_roles(raw: Any) -> dict[str, Role]:
    if raw is None:
        return {}
    if not isinstance(raw, Mapping):
        raise MatrixError("'roles' must be a mapping.")

    roles: dict[str, Role] = {}
    for name, value in raw.items():
        role_name = str(name)
        if isinstance(value, (list, tuple, set)):
            value = {"grants": list(value)}
        if value is None:
            value = {}
        if not isinstance(value, Mapping):
            raise MatrixError(f"Role '{role_name}' must be a mapping or list.")
        grants = tuple(str(grant) for grant in value.get("grants", ()))
        roles[role_name] = Role(
            name=role_name,
            grants=grants,
            description=str(value.get("description", "")),
            metadata=dict(value.get("metadata", {})),
        )
    return roles


def _parse_plans(raw: Any) -> dict[str, Plan]:
    if raw is None:
        return {}
    if not isinstance(raw, Mapping):
        raise MatrixError("'plans' must be a mapping.")

    plans: dict[str, Plan] = {}
    for name, value in raw.items():
        plan_name = str(name)
        if value is None:
            value = {}
        if not isinstance(value, Mapping):
            raise MatrixError(f"Plan '{plan_name}' must be a mapping.")

        features = {
            str(feature): bool(enabled)
            for feature, enabled in dict(value.get("features", {})).items()
        }
        limits = {
            str(limit): _parse_limit(limit, maximum)
            for limit, maximum in dict(value.get("limits", {})).items()
        }
        plans[plan_name] = Plan(
            name=plan_name,
            features=features,
            limits=limits,
            description=str(value.get("description", "")),
            metadata=dict(value.get("metadata", {})),
        )
    return plans


def _parse_rules(raw: Any) -> tuple[Rule, ...]:
    if raw is None:
        return ()
    if not isinstance(raw, (list, tuple)):
        raise MatrixError("'rules' must be a list.")

    rules: list[Rule] = []
    seen_names: set[str] = set()
    for index, value in enumerate(raw):
        if not isinstance(value, Mapping):
            raise MatrixError(f"Rule at index {index} must be a mapping.")

        name = str(value.get("name") or f"rule_{index + 1}")
        if name in seen_names:
            raise MatrixError(f"Duplicate rule name '{name}'.")
        seen_names.add(name)

        action = value.get("action")
        if not action:
            raise MatrixError(f"Rule '{name}' requires an action.")

        require = _parse_predicate_list(value.get("require", ()), name, "require")
        deny_if = _parse_predicate_list(value.get("deny_if", ()), name, "deny_if")
        if not require and not deny_if:
            raise MatrixError(f"Rule '{name}' must define require or deny_if.")

        rules.append(
            Rule(
                name=name,
                action=str(action),
                require=require,
                deny_if=deny_if,
                description=str(value.get("description", "")),
                metadata=dict(value.get("metadata", {})),
            )
        )
    return tuple(rules)


def _parse_predicate_list(raw: Any, rule_name: str, field_name: str) -> tuple[str, ...]:
    if raw is None:
        return ()
    if isinstance(raw, str):
        return (raw,)
    if not isinstance(raw, (list, tuple, set)):
        raise MatrixError(f"Rule '{rule_name}' field '{field_name}' must be a string or list.")
    return tuple(str(item) for item in raw)


def _parse_limit(name: object, value: Any) -> LimitValue:
    if isinstance(value, str) and value.lower() == "unlimited":
        return UNLIMITED
    if value is None:
        return UNLIMITED
    if isinstance(value, bool):
        raise MatrixError(f"Limit '{name}' must be numeric or unlimited.")
    if isinstance(value, (int, float)):
        if value < 0:
            raise MatrixError(f"Limit '{name}' cannot be negative.")
        return value
    raise MatrixError(f"Limit '{name}' must be numeric or unlimited.")


def _optional_string(value: Any) -> Optional[str]:
    if value is None:
        return None
    return str(value)
