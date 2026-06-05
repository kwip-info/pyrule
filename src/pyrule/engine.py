"""Authorization decision engine."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any, Mapping, Optional, Protocol, Union

from .decisions import Decision, DenialReason
from .exceptions import PermissionDenied
from .matrix import Matrix
from .models import Plan, Rule, UNLIMITED


class RoleProvider(Protocol):
    def __call__(self, actor: Any, scope: Any) -> Iterable[str]:
        ...


class PlanProvider(Protocol):
    def __call__(self, scope: Any) -> Union[str, Plan, None]:
        ...


class UsageProvider(Protocol):
    def __call__(
        self,
        key: str,
        actor: Any,
        scope: Any,
        resource: Any,
        context: Mapping[str, Any],
    ) -> Union[int, float, None]:
        ...


class Predicate(Protocol):
    def __call__(
        self,
        actor: Any,
        scope: Any,
        resource: Any,
        context: Mapping[str, Any],
    ) -> bool:
        ...


class AuthorizationEngine:
    """Evaluate role permissions, plan entitlements, and usage limits."""

    def __init__(
        self,
        *,
        matrix: Matrix,
        role_provider: Union[RoleProvider, Iterable[str], None] = None,
        plan_provider: Union[PlanProvider, str, Plan, None] = None,
        usage_provider: Optional[UsageProvider] = None,
        predicates: Optional[Mapping[str, Predicate]] = None,
    ):
        self.matrix = matrix
        self._role_provider = role_provider
        self._plan_provider = plan_provider
        self._usage_provider = usage_provider
        self._predicates = dict(predicates or {})

    def check(
        self,
        actor: Any,
        action: str,
        resource: Any = None,
        *,
        scope: Any = None,
        context: Optional[Mapping[str, Any]] = None,
    ) -> Decision:
        context = dict(context or {})
        roles = self.roles_for(actor, scope)
        plan = self.plan_for(scope)
        plan_name = plan.name if plan else None

        if not self.matrix.is_known_permission(action):
            return Decision.deny(
                action,
                DenialReason.UNKNOWN_PERMISSION,
                f"Unknown permission '{action}'.",
                roles=roles,
                plan=plan_name,
            )

        unknown_roles = tuple(role for role in roles if self.matrix.role(role) is None)
        known_roles = tuple(role for role in roles if self.matrix.role(role) is not None)
        if roles and not known_roles:
            return Decision.deny(
                action,
                DenialReason.UNKNOWN_ROLE,
                "No assigned roles are defined in the matrix.",
                roles=roles,
                plan=plan_name,
                metadata={"unknown_roles": unknown_roles},
            )

        if not self._roles_grant(known_roles, action):
            return Decision.deny(
                action,
                DenialReason.MISSING_PERMISSION,
                f"Roles do not grant '{action}'.",
                roles=roles,
                plan=plan_name,
                metadata={"unknown_roles": unknown_roles},
            )

        permission = self.matrix.permission(action)
        if permission and permission.feature:
            feature_decision = self.entitled(
                scope,
                permission.feature,
                action=action,
                roles=roles,
                plan=plan,
            )
            if not feature_decision.allowed:
                return feature_decision

        if permission and permission.limit:
            limit_decision = self.check_limit(
                scope,
                permission.limit,
                actor=actor,
                resource=resource,
                action=action,
                roles=roles,
                plan=plan,
                context=context,
            )
            if not limit_decision.allowed:
                return limit_decision

        rule_decision = self.check_rules(
            actor,
            action,
            resource,
            scope=scope,
            context=context,
            roles=roles,
            plan=plan,
        )
        if not rule_decision.allowed:
            return rule_decision

        return Decision.allow(action, roles=roles, plan=plan_name)

    def can(
        self,
        actor: Any,
        action: str,
        resource: Any = None,
        *,
        scope: Any = None,
        context: Optional[Mapping[str, Any]] = None,
    ) -> bool:
        return self.check(
            actor,
            action,
            resource,
            scope=scope,
            context=context,
        ).allowed

    def require(
        self,
        actor: Any,
        action: str,
        resource: Any = None,
        *,
        scope: Any = None,
        context: Optional[Mapping[str, Any]] = None,
    ) -> Decision:
        decision = self.check(
            actor,
            action,
            resource,
            scope=scope,
            context=context,
        )
        if not decision.allowed:
            raise PermissionDenied(decision)
        return decision

    def entitled(
        self,
        scope: Any,
        feature: str,
        *,
        action: Optional[str] = None,
        roles: tuple[str, ...] = (),
        plan: Optional[Plan] = None,
    ) -> Decision:
        plan = plan if plan is not None else self.plan_for(scope)
        action = action or feature
        if plan is None:
            return Decision.deny(
                action,
                DenialReason.UNKNOWN_PLAN,
                "No plan is available for the current scope.",
                roles=roles,
                feature=feature,
            )
        if not plan.features.get(feature, False):
            return Decision.deny(
                action,
                DenialReason.FEATURE_NOT_ENTITLED,
                f"Plan '{plan.name}' does not include feature '{feature}'.",
                roles=roles,
                plan=plan.name,
                feature=feature,
            )
        return Decision.allow(action, roles=roles, plan=plan.name)

    def check_limit(
        self,
        scope: Any,
        key: str,
        *,
        current: Optional[Union[int, float]] = None,
        actor: Any = None,
        resource: Any = None,
        action: Optional[str] = None,
        roles: tuple[str, ...] = (),
        plan: Optional[Plan] = None,
        context: Optional[Mapping[str, Any]] = None,
    ) -> Decision:
        plan = plan if plan is not None else self.plan_for(scope)
        action = action or key
        if plan is None:
            return Decision.deny(
                action,
                DenialReason.UNKNOWN_PLAN,
                "No plan is available for the current scope.",
                roles=roles,
                limit=key,
            )

        maximum = plan.limits.get(key)
        if maximum is None:
            return Decision.deny(
                action,
                DenialReason.FEATURE_NOT_ENTITLED,
                f"Plan '{plan.name}' does not define limit '{key}'.",
                roles=roles,
                plan=plan.name,
                limit=key,
            )
        if maximum is UNLIMITED:
            return Decision.allow(action, roles=roles, plan=plan.name)

        if current is None:
            if self._usage_provider is None:
                return Decision.deny(
                    action,
                    DenialReason.USAGE_UNAVAILABLE,
                    f"No usage provider is configured for limit '{key}'.",
                    roles=roles,
                    plan=plan.name,
                    limit=key,
                    maximum=float(maximum),
                )
            current = self._usage_provider(
                key,
                actor,
                scope,
                resource,
                dict(context or {}),
            )
        if current is None:
            return Decision.deny(
                action,
                DenialReason.USAGE_UNAVAILABLE,
                f"Usage provider returned no value for limit '{key}'.",
                roles=roles,
                plan=plan.name,
                limit=key,
                maximum=float(maximum),
            )

        current_value = float(current)
        maximum_value = float(maximum)
        if current_value >= maximum_value:
            return Decision.deny(
                action,
                DenialReason.LIMIT_EXCEEDED,
                f"Limit '{key}' is exhausted for plan '{plan.name}'.",
                roles=roles,
                plan=plan.name,
                limit=key,
                current=current_value,
                maximum=maximum_value,
            )
        return Decision.allow(action, roles=roles, plan=plan.name)

    def check_rules(
        self,
        actor: Any,
        action: str,
        resource: Any = None,
        *,
        scope: Any = None,
        context: Optional[Mapping[str, Any]] = None,
        roles: tuple[str, ...] = (),
        plan: Optional[Plan] = None,
    ) -> Decision:
        plan_name = plan.name if plan else None
        for rule in self.matrix.rules_for(action):
            decision = self._evaluate_rule(
                rule,
                actor,
                action,
                resource,
                scope=scope,
                context=dict(context or {}),
                roles=roles,
                plan_name=plan_name,
            )
            if not decision.allowed:
                return decision
        return Decision.allow(action, roles=roles, plan=plan_name)

    def roles_for(self, actor: Any, scope: Any = None) -> tuple[str, ...]:
        provider = self._role_provider
        if provider is None:
            return ()
        if callable(provider):
            roles = provider(actor, scope)
        else:
            roles = provider
        return tuple(str(role) for role in roles)

    def plan_for(self, scope: Any = None) -> Optional[Plan]:
        provider = self._plan_provider
        if provider is None:
            if len(self.matrix.plans) == 1:
                return next(iter(self.matrix.plans.values()))
            return None
        selected = provider(scope) if callable(provider) else provider
        if selected is None:
            return None
        if isinstance(selected, Plan):
            return selected
        return self.matrix.plan(str(selected))

    def _roles_grant(self, roles: tuple[str, ...], action: str) -> bool:
        for role_name in roles:
            role = self.matrix.role(role_name)
            if role is None:
                continue
            for grant in role.grants:
                if self.matrix.grants_action(grant, action):
                    return True
        return False

    def _evaluate_rule(
        self,
        rule: Rule,
        actor: Any,
        action: str,
        resource: Any,
        *,
        scope: Any,
        context: Mapping[str, Any],
        roles: tuple[str, ...],
        plan_name: Optional[str],
    ) -> Decision:
        for predicate_name in rule.deny_if:
            predicate = self._predicates.get(predicate_name)
            if predicate is None:
                return self._missing_predicate_decision(
                    action,
                    rule,
                    predicate_name,
                    roles,
                    plan_name,
                )
            if predicate(actor, scope, resource, context):
                return Decision.deny(
                    action,
                    DenialReason.RULE_DENIED,
                    f"Rule '{rule.name}' denied '{action}'.",
                    roles=roles,
                    plan=plan_name,
                    rule=rule.name,
                    predicate=predicate_name,
                )

        for predicate_name in rule.require:
            predicate = self._predicates.get(predicate_name)
            if predicate is None:
                return self._missing_predicate_decision(
                    action,
                    rule,
                    predicate_name,
                    roles,
                    plan_name,
                )
            if not predicate(actor, scope, resource, context):
                return Decision.deny(
                    action,
                    DenialReason.RULE_DENIED,
                    f"Rule '{rule.name}' denied '{action}'.",
                    roles=roles,
                    plan=plan_name,
                    rule=rule.name,
                    predicate=predicate_name,
                )

        return Decision.allow(action, roles=roles, plan=plan_name)

    def _missing_predicate_decision(
        self,
        action: str,
        rule: Rule,
        predicate_name: str,
        roles: tuple[str, ...],
        plan_name: Optional[str],
    ) -> Decision:
        return Decision.deny(
            action,
            DenialReason.UNKNOWN_PREDICATE,
            f"Rule '{rule.name}' references unknown predicate '{predicate_name}'.",
            roles=roles,
            plan=plan_name,
            rule=rule.name,
            predicate=predicate_name,
        )
