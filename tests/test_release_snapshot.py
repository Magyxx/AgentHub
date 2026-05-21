from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from orchestrator.release_snapshot import ReleaseSnapshotPreparer


class ReleaseSnapshotTests(unittest.TestCase):
    def test_prepare_writes_snapshot_files_without_git_mutation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            output_root = Path(tmp) / "release-snapshots"
            preparer = ReleaseSnapshotPreparer(output_root)

            snapshot = preparer.prepare("rc-test")

            self.assertEqual("rc-test", snapshot["version"])
            self.assertFalse(snapshot["auto_push"])
            self.assertTrue((output_root / "rc-test" / "release_snapshot.json").exists())
            self.assertTrue((output_root / "rc-test" / "commit_message.txt").exists())
            loaded = json.loads((output_root / "rc-test" / "release_snapshot.json").read_text(encoding="utf-8"))
            self.assertEqual("pending", loaded["user_approval_status"])
            self.assertTrue(preparer.validate()["ok"])


if __name__ == "__main__":
    unittest.main()
