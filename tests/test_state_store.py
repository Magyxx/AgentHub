from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from orchestrator.state_store import SQLiteStateStore


class SQLiteStateStoreTest(unittest.TestCase):
    def test_round_trip_state(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            store = SQLiteStateStore(Path(temp_dir) / "state.db")
            store.save("req-1", {"request_id": "req-1", "value": 42})
            self.assertEqual(store.load("req-1"), {"request_id": "req-1", "value": 42})


if __name__ == "__main__":
    unittest.main()
