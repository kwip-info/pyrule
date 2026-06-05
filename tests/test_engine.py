import unittest

from pyrule import AuthorizationEngine, Decision, DenialReason, Matrix, PermissionDenied


class AuthorizationEngineTests(unittest.TestCase):
    def matrix(self):
        return Matrix.from_dict(
            {
                "permissions": {
                    "project.create": {"limit": "projects.max"},
                    "project.read": {},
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
                    "enterprise": {
                        "features": {"export.csv": True},
                        "limits": {"projects.max": "unlimited"},
                    },
                },
            }
        )

    def test_allows_when_role_plan_and_limit_pass(self):
        engine = AuthorizationEngine(
            matrix=self.matrix(),
            role_provider=["admin"],
            plan_provider="pro",
            usage_provider=lambda key, actor, scope, resource, context: 12,
        )

        decision = engine.check("user-1", "project.create", scope="tenant-1")

        self.assertIsInstance(decision, Decision)
        self.assertTrue(decision.allowed)
        self.assertEqual(decision.roles, ("admin",))
        self.assertEqual(decision.plan, "pro")

    def test_denies_missing_permission(self):
        engine = AuthorizationEngine(
            matrix=self.matrix(),
            role_provider=["viewer"],
            plan_provider="pro",
        )

        decision = engine.check("user-1", "export.csv", scope="tenant-1")

        self.assertFalse(decision.allowed)
        self.assertEqual(decision.reason, DenialReason.MISSING_PERMISSION)

    def test_denies_missing_feature_entitlement(self):
        engine = AuthorizationEngine(
            matrix=self.matrix(),
            role_provider=["admin"],
            plan_provider="free",
        )

        decision = engine.check("user-1", "export.csv", scope="tenant-1")

        self.assertFalse(decision.allowed)
        self.assertEqual(decision.reason, DenialReason.FEATURE_NOT_ENTITLED)
        self.assertEqual(decision.feature, "export.csv")

    def test_denies_exhausted_limit(self):
        engine = AuthorizationEngine(
            matrix=self.matrix(),
            role_provider=["admin"],
            plan_provider="free",
            usage_provider=lambda key, actor, scope, resource, context: 3,
        )

        decision = engine.check("user-1", "project.create", scope="tenant-1")

        self.assertFalse(decision.allowed)
        self.assertEqual(decision.reason, DenialReason.LIMIT_EXCEEDED)
        self.assertEqual(decision.current, 3.0)
        self.assertEqual(decision.maximum, 3.0)

    def test_unlimited_limit_allows_without_usage_provider(self):
        engine = AuthorizationEngine(
            matrix=self.matrix(),
            role_provider=["admin"],
            plan_provider="enterprise",
        )

        decision = engine.check("user-1", "project.create", scope="tenant-1")

        self.assertTrue(decision.allowed)

    def test_unknown_permission_is_structured_denial(self):
        engine = AuthorizationEngine(
            matrix=self.matrix(),
            role_provider=["admin"],
            plan_provider="pro",
        )

        decision = engine.check("user-1", "billing.view", scope="tenant-1")

        self.assertFalse(decision.allowed)
        self.assertEqual(decision.reason, DenialReason.UNKNOWN_PERMISSION)

    def test_require_raises_permission_denied_with_decision(self):
        engine = AuthorizationEngine(
            matrix=self.matrix(),
            role_provider=["viewer"],
            plan_provider="pro",
        )

        with self.assertRaises(PermissionDenied) as raised:
            engine.require("user-1", "export.csv", scope="tenant-1")

        self.assertEqual(raised.exception.decision.reason, DenialReason.MISSING_PERMISSION)


if __name__ == "__main__":
    unittest.main()
