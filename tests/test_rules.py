import unittest
from types import SimpleNamespace

from pyrule import AuthorizationEngine, DenialReason, Matrix, MatrixError


class RuleTests(unittest.TestCase):
    def matrix(self, rules):
        return Matrix.from_dict(
            {
                "permissions": ["project.update", "project.delete", "billing.view"],
                "roles": {"admin": ["project.*", "billing.view"]},
                "plans": {"pro": {}},
                "rules": rules,
            }
        )

    def engine(self, matrix, predicates):
        return AuthorizationEngine(
            matrix=matrix,
            role_provider=["admin"],
            plan_provider="pro",
            predicates=predicates,
        )

    def test_required_predicate_allows_when_true(self):
        matrix = self.matrix(
            [
                {
                    "name": "project_scope_required",
                    "action": "project.update",
                    "require": "resource_in_scope",
                }
            ]
        )
        engine = self.engine(
            matrix,
            {
                "resource_in_scope": lambda actor, scope, resource, context: (
                    resource.tenant_id == scope.id
                )
            },
        )

        decision = engine.check(
            "user-1",
            "project.update",
            resource=SimpleNamespace(tenant_id="tenant-1"),
            scope=SimpleNamespace(id="tenant-1"),
        )

        self.assertTrue(decision.allowed)

    def test_required_predicate_denies_when_false(self):
        matrix = self.matrix(
            [
                {
                    "name": "project_scope_required",
                    "action": "project.update",
                    "require": "resource_in_scope",
                }
            ]
        )
        engine = self.engine(
            matrix,
            {
                "resource_in_scope": lambda actor, scope, resource, context: (
                    resource.tenant_id == scope.id
                )
            },
        )

        decision = engine.check(
            "user-1",
            "project.update",
            resource=SimpleNamespace(tenant_id="tenant-2"),
            scope=SimpleNamespace(id="tenant-1"),
        )

        self.assertFalse(decision.allowed)
        self.assertEqual(decision.reason, DenialReason.RULE_DENIED)
        self.assertEqual(decision.rule, "project_scope_required")
        self.assertEqual(decision.predicate, "resource_in_scope")

    def test_deny_if_predicate_blocks_when_true(self):
        matrix = self.matrix(
            [
                {
                    "name": "readonly_accounts_cannot_delete",
                    "action": "project.delete",
                    "deny_if": "readonly_account",
                }
            ]
        )
        engine = self.engine(
            matrix,
            {"readonly_account": lambda actor, scope, resource, context: True},
        )

        decision = engine.check("user-1", "project.delete", scope="tenant-1")

        self.assertFalse(decision.allowed)
        self.assertEqual(decision.reason, DenialReason.RULE_DENIED)
        self.assertEqual(decision.rule, "readonly_accounts_cannot_delete")

    def test_missing_predicate_is_structured_denial(self):
        matrix = self.matrix(
            [
                {
                    "name": "project_scope_required",
                    "action": "project.update",
                    "require": "resource_in_scope",
                }
            ]
        )
        engine = self.engine(matrix, {})

        decision = engine.check("user-1", "project.update", scope="tenant-1")

        self.assertFalse(decision.allowed)
        self.assertEqual(decision.reason, DenialReason.UNKNOWN_PREDICATE)
        self.assertEqual(decision.rule, "project_scope_required")
        self.assertEqual(decision.predicate, "resource_in_scope")

    def test_prefix_wildcard_rule_applies_to_matching_actions(self):
        matrix = self.matrix(
            [
                {
                    "name": "all_projects_require_scope",
                    "action": "project.*",
                    "require": "resource_in_scope",
                }
            ]
        )
        engine = self.engine(
            matrix,
            {"resource_in_scope": lambda actor, scope, resource, context: False},
        )

        decision = engine.check("user-1", "project.delete", scope="tenant-1")

        self.assertFalse(decision.allowed)
        self.assertEqual(decision.rule, "all_projects_require_scope")

    def test_matrix_rejects_rule_with_unknown_exact_permission(self):
        with self.assertRaises(MatrixError):
            self.matrix(
                [
                    {
                        "name": "unknown_action_rule",
                        "action": "project.archive",
                        "require": "anything",
                    }
                ]
            )


if __name__ == "__main__":
    unittest.main()
