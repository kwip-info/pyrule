"""Public API for pyrule."""

from .decisions import Decision, DenialReason
from .engine import AuthorizationEngine
from .exceptions import MatrixError, PermissionDenied, PyRuleError
from .matrix import Matrix
from .models import Permission, Plan, Role, Rule, UNLIMITED, Unlimited

__all__ = [
    "AuthorizationEngine",
    "Decision",
    "DenialReason",
    "Matrix",
    "MatrixError",
    "Permission",
    "PermissionDenied",
    "Plan",
    "PyRuleError",
    "Role",
    "Rule",
    "UNLIMITED",
    "Unlimited",
]
