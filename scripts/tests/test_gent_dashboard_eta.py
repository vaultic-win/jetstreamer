import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest


SOURCE = Path(__file__).parents[1] / "horizon_foundation_delivery247_20261124" / "gent_dashboard.py"
SPEC = importlib.util.spec_from_file_location("gent_dashboard", SOURCE)
DASHBOARD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(DASHBOARD)


class DiagnosticReplayEtaTest(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(TemporaryDirectory())
        self.root = Path(directory)
        timestamp = "2026-11-30T15:17:11Z"
        self.sample = DASHBOARD.datetime.fromisoformat(timestamp)
        self.producer = {"Id": "producer.service", "InvocationID": "a" * 32, "MainPID": "101",
                         "ActiveState": "active", "SubState": "running"}
        self.payload = {"sampled_at_utc": timestamp, "epoch": 271, "phase": "replay",
                        "estimated_remaining_millis": 120_000}
        self.readback = self.seal("readback.json", self.payload)
        self.status = {"key": "epoch-271.epoch-status.json", "etag": "abc", "payload": self.payload,
                       "sha256": self.readback["sha256"], "current_eta_valid": False,
                       "sample_matches_observer": True}
        self.fleet = {"sampled_at_utc": timestamp, "epochs": [{"epoch": 271, "status": self.status}],
                      "active": [{"epoch": 271, "phase": "diagnostic-qualification",
                                  "producer": self.producer}]}
        self.expected = [{"epoch": 271, "eta": "2026-11-30T15:19:11+00:00"}]

    def seal(self, name, data):
        raw = json.dumps(data).encode()
        path = self.root / name
        path.write_bytes(raw)
        return {"path": str(path), "sha256": DASHBOARD.sha(raw)}

    def receipts(self, owner, *, etag='"abc"', authenticated=True):
        payload = self.seal("payload.json", self.payload)
        intent = self.seal("intent.json", {"key": self.status["key"], "payload": payload,
                                           "owner": owner})
        completion = self.seal("completion.json", {"key": self.status["key"], "intent": intent,
                                                   "readback": self.readback, "etag": etag,
                                                   "authenticated_exact_byte_readback": authenticated})
        return {"271": completion}

    def test_exact_live_diagnostic_receipt_supplies_eta(self):
        self.assertEqual(DASHBOARD.eta_rows(self.fleet, self.sample, self.receipts(self.producer)),
                         self.expected)

    def test_replaced_owner_stale_sample_and_unmatched_readback_do_not_supply_eta(self):
        for owner, etag, authenticated in (
                (dict(self.producer, InvocationID="b" * 32), '"abc"', True),
                (dict(self.producer, MainPID="102"), '"abc"', True),
                (self.producer, '"wrong"', True), (self.producer, '"abc"', False)):
            with self.subTest(owner=owner, etag=etag, authenticated=authenticated):
                receipts = self.receipts(owner, etag=etag, authenticated=authenticated)
                self.assertEqual(DASHBOARD.eta_rows(self.fleet, self.sample, receipts), [])

        self.fleet["sampled_at_utc"] = "2026-11-30T15:17:12Z"
        self.assertEqual(DASHBOARD.eta_rows(self.fleet, self.sample, self.receipts(self.producer)), [])

    def test_ordinary_valid_eta_needs_no_diagnostic_receipt(self):
        self.status["current_eta_valid"] = True
        self.assertEqual(DASHBOARD.eta_rows(self.fleet, self.sample, {}), self.expected)
