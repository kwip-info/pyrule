"""Exception types for pyrule."""

from __future__ import annotations

from .decisions import Decision


class PyRuleError(Exception):
    """Base class for pyrule exceptions."""


class MatrixError(PyRuleError, ValueError):
    """Raised when a matrix cannot be parsed or validated."""


class PermissionDenied(PyRuleError, PermissionError):
    """Raised by `AuthorizationEngine.require` when a decision denies access."""

    def __init__(self, decision: Decision):
        self.decision = decision
        super().__init__(decision.message or f"Permission denied: {decision.action}")
