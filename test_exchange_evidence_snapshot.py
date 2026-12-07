import hashlib
import tempfile
import unittest
from pathlib import Path
from g23_simulation_exchange_contract import _read_json_snapshot

class EvidenceSnapshotTests(unittest.TestCase):
    def test_exact_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "record.json"
            raw = b'{"value": 1}\r\n'
            p.write_bytes(raw)
            value, digest = _read_json_snapshot(p)
            self.assertEqual(value, {"value": 1})
            self.assertEqual(digest, hashlib.sha256(raw).hexdigest())

    def test_duplicate(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "record.json"
            p.write_bytes(b'{"value":1,"value":2}')
            with self.assertRaises(ValueError):
                _read_json_snapshot(p)
