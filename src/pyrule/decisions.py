"""Structured authorization decisions."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Mapping, Optional


class DenialReason(str, Enum):
    UNKNOWN_PERMISSION = "unknown_permission"
    MISSING_PERMISSION = "missing_permission"
    UNKNOWN_ROLE = "unknown_role"
    UNKNOWN_PLAN = "unknown_plan"
    UNKNOWN_PREDICATE = "unknown_predicate"
    FEATURE_NOT_ENTITLED = "feature_not_entitled"
    LIMIT_EXCEEDED = "limit_exceeded"
    USAGE_UNAVAILABLE = "usage_unavailable"
    RULE_DENIED = "rule_denied"


@dataclass(frozen=True)
class Decision:
    """Result of an authorization check.

    `reason` is `None` for allowed decisions. Denials keep structured metadata
    so callers can produce upgrade prompts, admin-contact messages, or audit logs.
    """

    allowed: bool
    action: str
    reason: Optional[DenialReason] = None
    message: str = ""
    roles: tuple[str, ...] = ()
    plan: Optional[str] = None
    feature: Optional[str] = None
    limit: Optional[str] = None
    rule: Optional[str] = None
    predicate: Optional[str] = None
    current: Optional[float] = None
    maximum: Optional[float] = None
    metadata: Mapping[str, Any] = field(default_factory=dict)

    @classmethod
    def allow(
        cls,
        action: str,
        *,
        roles: tuple[str, ...] = (),
        plan: Optional[str] = None,
        metadata: Optional[Mapping[str, Any]] = None,
    ) -> "Decision":
        return cls(
            allowed=True,
            action=action,
            roles=roles,
            plan=plan,
            metadata=dict(metadata or {}),
        )

    @classmethod
    def deny(
        cls,
        action: str,
        reason: DenialReason,
        message: str,
        *,
        roles: tuple[str, ...] = (),
        plan: Optional[str] = None,
        feature: Optional[str] = None,
        limit: Optional[str] = None,
        rule: Optional[str] = None,
        predicate: Optional[str] = None,
        current: Optional[float] = None,
        maximum: Optional[float] = None,
        metadata: Optional[Mapping[str, Any]] = None,
    ) -> "Decision":
        return cls(
            allowed=False,
            action=action,
            reason=reason,
            message=message,
            roles=roles,
            plan=plan,
            feature=feature,
            limit=limit,
            rule=rule,
            predicate=predicate,
            current=current,
            maximum=maximum,
            metadata=dict(metadata or {}),
        )

    def __bool__(self) -> bool:
        return self.allowed
