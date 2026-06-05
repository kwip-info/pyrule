import json
import tempfile
import unittest
from pathlib import Path

from pyrule import Matrix, MatrixError, UNLIMITED


class MatrixTests(unittest.TestCase):
    def test_parses_compact_matrix_shapes(self):
        matrix = Matrix.from_dict(
            {
                "permissions": ["project.read", "project.update"],
                "roles": {"member": ["project.read"]},
                "plans": {"pro": {"limits": {"projects.max": None}}},
            }
        )

        self.assertEqual(matrix.permission("project.read").name, "project.read")
        self.assertEqual(matrix.role("member").grants, ("project.read",))
        self.assertIs(matrix.plan("pro").limits["projects.max"], UNLIMITED)

    def test_rejects_unknown_exact_role_grant(self):
        with self.assertRaises(MatrixError):
            Matrix.from_dict(
                {
                    "permissions": ["project.read"],
                    "roles": {"member": ["project.delete"]},
                }
            )

    def test_allows_prefix_wildcard_role_grant(self):
        matrix = Matrix.from_dict(
            {
                "permissions": ["project.read"],
                "roles": {"admin": ["project.*"]},
            }
        )

        self.assertTrue(matrix.grants_action("project.*", "project.delete"))

    def test_loads_json_file(self):
        data = {
            "permissions": {"export.csv": {"feature": "export.csv"}},
            "roles": {"admin": {"grants": ["export.csv"]}},
        }

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "matrix.json"
            path.write_text(json.dumps(data), encoding="utf-8")

            matrix = Matrix.from_file(path)

        self.assertEqual(matrix.permission("export.csv").feature, "export.csv")

    def test_rejects_negative_limit(self):
        with self.assertRaises(MatrixError):
            Matrix.from_dict({"plans": {"free": {"limits": {"seats.max": -1}}}})

    def test_parses_rules(self):
        matrix = Matrix.from_dict(
            {
                "permissions": ["project.update"],
                "rules": [
                    {
                        "name": "project_scope_required",
                        "action": "project.update",
                        "require": "resource_in_scope",
                        "deny_if": ["account_readonly"],
                    }
                ],
            }
        )

        rule = matrix.rules_for("project.update")[0]

        self.assertEqual(rule.name, "project_scope_required")
        self.assertEqual(rule.require, ("resource_in_scope",))
        self.assertEqual(rule.deny_if, ("account_readonly",))

    def test_rejects_duplicate_rule_names(self):
        with self.assertRaises(MatrixError):
            Matrix.from_dict(
                {
                    "permissions": ["project.update"],
                    "rules": [
                        {
                            "name": "project_scope_required",
                            "action": "project.update",
                            "require": "resource_in_scope",
                        },
                        {
                            "name": "project_scope_required",
                            "action": "project.update",
                            "require": "resource_in_scope",
                        },
                    ],
                }
            )


if __name__ == "__main__":
    unittest.main()
