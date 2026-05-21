from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from orchestrator.permissions import PermissionEngine, load_permission_policy


class PermissionEngineTests(unittest.TestCase):
    def test_default_policy_denies_env_reads(self) -> None:
        engine = PermissionEngine()

        self.assertEqual("deny", engine.can_read(".env"))
        self.assertEqual("deny", engine.can_read("app/.env.local"))
        self.assertEqual("allow", engine.can_read("README.md"))

    def test_edit_is_limited_to_allowed_files(self) -> None:
        engine = PermissionEngine()

        self.assertEqual(
            "allow",
            engine.can_edit("src/app.py", allowed_files=["src/app.py"]),
        )
        self.assertEqual(
            "deny",
            engine.can_edit("src/other.py", allowed_files=["src/app.py"]),
        )
        self.assertEqual(
            "deny",
            engine.can_edit(".env", allowed_files=[".env"]),
        )

    def test_mcp_and_bash_decisions(self) -> None:
        engine = PermissionEngine()

        self.assertEqual("allow", engine.can_call_mcp("db_read.select_sample"))
        self.assertEqual("ask", engine.can_call_mcp("db_write.update"))
        self.assertEqual("allow", engine.can_run_bash("git status --short"))
        self.assertEqual("ask", engine.can_run_bash("git commit -m test"))

    def test_external_directory_defaults_to_ask_outside_workspace(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            engine = PermissionEngine(workspace_root=root)

            self.assertEqual("allow", engine.can_access_external_directory(root / "file.txt"))
            self.assertEqual("ask", engine.can_access_external_directory(root.parent / "elsewhere"))

    def test_project_policy_file_loads_over_defaults(self) -> None:
        policy = load_permission_policy("projects/jiyuju/permission_policy.json")
        engine = PermissionEngine(policy)

        self.assertEqual("deny", engine.can_read(".env"))
        self.assertEqual("ask", engine.can_call_mcp("feishu.submit_approved_records_to_main_table"))


if __name__ == "__main__":
    unittest.main()
