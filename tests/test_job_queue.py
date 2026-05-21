from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from orchestrator.job_queue import SQLiteJobQueue


class JobQueueTest(unittest.TestCase):
    def test_enqueue_claim_and_complete(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            queue = SQLiteJobQueue(Path(temp_dir) / "queue.db")
            job_id = queue.enqueue("default", {"task_id": "t1"})
            claimed = queue.claim_next("default")
            self.assertEqual(claimed["job_id"], job_id)
            self.assertEqual(claimed["payload"], {"task_id": "t1"})

            queue.complete(job_id, {"ok": True})

            self.assertEqual(queue.stats(), {"success": 1})


if __name__ == "__main__":
    unittest.main()
