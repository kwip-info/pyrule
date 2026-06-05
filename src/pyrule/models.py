"""Core value objects for permissions, roles, plans, and limits."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping, Optional, Union

LimitValue = Union[int, float, "Unlimited"]


@dataclass(frozen=True)
class Unlimited:
    """Sentinel value for plan limits that do not cap usage."""

    def __repr__(self) -> str:
        return "UNLIMITED"

    def __str__(self) -> str:
        return "unlimited"


UNLIMITED = Unlimited()


@dataclass(frozen=True)
class Permission:
    name: str
    description: str = ""
    feature: Optional[str] = None
    limit: Optional[str] = None
    metadata: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Role:
    name: str
    grants: tuple[str, ...] = ()
    description: str = ""
    metadata: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Plan:
    name: str
    features: Mapping[str, bool] = field(default_factory=dict)
    limits: Mapping[str, LimitValue] = field(default_factory=dict)
    description: str = ""
    metadata: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Rule:
    name: str
    action: str
    require: tuple[str, ...] = ()
    deny_if: tuple[str, ...] = ()
    description: str = ""
    metadata: Mapping[str, Any] = field(default_factory=dict)
