"""Offline ownership, planning and conditional R2 status fixtures."""

from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
import os
import unittest

import foundation_periodic_status as status


class MemoryR2:
    """A status-only mock that models ETag transitions and conditional failures."""

    def __init__(self, old=None, sidecar_at=None, mismatch=False):
        self.body = old
        self.etag = '"' + ("a" if old is not None else "b") * 32 + '"'
        self.calls = []
        self.puts = []
        self.sidecar_at = sidecar_at
        self.heads = 0
        self.mismatch = mismatch

    def call(self, operation, key, *args, absent_ok=False):
        self.calls.append((operation, key, args))
        if operation == "head-object":
            assert key == "epoch-212.jet.sha256" and absent_ok
            self.heads += 1
            return {} if self.heads == self.sidecar_at else None
        assert key == "epoch-212.epoch-status.json"
        if operation == "get-object":
            if args[0] == "--range":
                if self.body is None:
                    return None
                raw = self.body
            else:
                assert args[:2] == ("--if-match", self.etag)
                raw = b"changed" if self.mismatch else self.body
            Path(args[-1]).write_bytes(raw)
            return {"ETag": self.etag, "ContentLength": len(raw)}
        assert operation == "put-object"
        expected = ("--if-match", self.etag) if self.body is not None else ("--if-none-match", "*")
        assert args[:2] == expected
        self.puts.append(args)
        self.body = Path(args[3]).read_bytes()
        self.etag = '"' + "f" * 32 + '"'
        return {"ETag": self.etag}


class StatusTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime.now(UTC).replace(microsecond=0)
        self.owner = {"Id": "real.service", "InvocationID": "a" * 32, "MainPID": "15"}
        self.wanted = status.task(
            212, "replay", 123, self.now - timedelta(seconds=100), self.now, self.now,
            {"replay": 20, "archive_close": 20, "readback": 20, "sidecar": 10},
            {"owner": self.owner}, lambda: None,
        )
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def test_wire_is_exact_and_stages_forecast_through_sidecar(self):
        report = self.wanted["wire"]
        self.assertEqual(set(report), status.STATUS_FIELDS)
        self.assertEqual(report["estimated_remaining_millis"], 70_000)
        self.assertEqual(report["elapsed_execution_millis"], 100_000)
        with self.assertRaises(AssertionError):
            status.wire(173, "replay", 0, self.now, self.now, self.now, {"replay": 1})

    def test_create_uses_conditional_put_and_validates_readback_bytes(self):
        client = MemoryR2()
        result = status.refresh(client, self.root, self.wanted, {})
        self.assertEqual(result["outcome"], "refreshed")
        self.assertEqual(client.puts[0][:2], ("--if-none-match", "*"))
        self.assertEqual(json.loads(client.body), self.wanted["wire"])
        self.assertEqual((self.root / "212/readback.json").read_bytes(), client.body)

    def test_endpoint_with_bucket_prefix_is_normalized_to_account_root(self):
        origin = "https://example.r2.cloudflarestorage.com"
        environment = {"HORIZON_S3_ENDPOINT": f"{origin}/{status.BUCKET}",
                       "HORIZON_ACCESS_KEY_ID": "fixture", "HORIZON_SECRET_ACCESS_KEY": "fixture"}
        with patch.dict(os.environ, environment, clear=True):
            self.assertEqual(status.R2().endpoint, origin)
            with patch.dict(os.environ, HORIZON_S3_ENDPOINT=f"{origin}/other"):
                with self.assertRaises(AssertionError):
                    status.R2()

    def test_replaces_older_version_using_observed_etag(self):
        old = self.wanted["wire"] | {"sampled_at_utc": status.canonical(self.now - timedelta(seconds=60))}
        client = MemoryR2(json.dumps(old).encode())
        status.refresh(client, self.root, self.wanted, {})
        self.assertEqual(client.puts[0][:2], ("--if-match", '"' + "a" * 32 + '"'))

    def test_sidecar_arrival_prevents_status_write(self):
        client = MemoryR2(sidecar_at=2)
        result = status.refresh(client, self.root, self.wanted, {})
        self.assertEqual(result["outcome"], "sidecar appeared before status PUT")
        self.assertEqual(client.puts, [])

    def test_foreign_owner_and_newer_remote_report_are_preserved(self):
        def changed_owner():
            raise status.OwnerChanged("new native invocation")

        client = MemoryR2()
        with self.assertRaises(status.OwnerChanged):
            status.refresh(client, self.root, self.wanted | {"recheck": changed_owner}, {})
        self.assertEqual(client.puts, [])
        newer = self.wanted["wire"] | {"sampled_at_utc": status.canonical(self.now + timedelta(seconds=1))}
        client = MemoryR2(json.dumps(newer).encode())
        child = self.root / "duplicate"
        child.mkdir()
        self.assertIn("newer", status.refresh(client, child, self.wanted, {})["outcome"])
        self.assertEqual(client.puts, [])

    def test_wrong_authenticated_readback_is_not_completion(self):
        client = MemoryR2(mismatch=True)
        with self.assertRaises(AssertionError):
            status.refresh(client, self.root, self.wanted, {})
        self.assertFalse((self.root / "212/completion.json").exists())

    def test_native_current_bound_status_wins(self):
        proof = {"authenticated_exact_byte_readback": True, "intent": "intent", "readback": "body"}
        records = {"proof": proof, "intent": {"owner": self.owner}, "body": self.wanted["wire"]}
        with patch.object(status, "bound", side_effect=lambda ref, **_: records[ref]):
            self.assertTrue(status.native_status_matches("proof", self.wanted))
            records["intent"] = {"owner": self.owner | {"InvocationID": "f" * 32}}
            self.assertFalse(status.native_status_matches("proof", self.wanted))

    def test_ready_native_and_other_ranges_skip_local_actor(self):
        fleet = {"active": [
            {"epoch": 173, "phase": "diagnostic-qualification"},
            {"epoch": 212, "phase": "diagnostic-qualification"},
            {"epoch": 230, "phase": "replay"},
        ]}
        inventory = {212: {"sidecar_sha256": "a" * 64}, 296: {"sidecar_sha256": "b" * 64}}
        with patch.object(status, "replay_task", side_effect=AssertionError("called")):
            tasks, notes = status.plan_tasks(fleet, {}, inventory, {"212": {}}, self.now, self.now)
        self.assertEqual(tasks, {})
        self.assertIn("sidecar", notes[212])
        self.assertIn("native", notes[230])

    def test_stale_incident_uses_accepted_inventory_without_delete(self):
        stale = {"key": "epoch-228.epoch-status.json", "etag": "etag", "sha256": "1" * 64,
                 "classification": "stale-or-orphaned", "current_eta_valid": False,
                 "payload": {"epoch": 228}}
        fleet = {"epochs": [{"epoch": 228, "status": stale}, {"epoch": 173, "status": stale}]}
        incident = status.old_status_incidents(fleet, {}, {}, self.now)
        self.assertEqual(set(incident), {228})
        self.assertEqual(incident[228]["etag"], "etag")

    def test_expired_repair_and_other_owner_are_ignored(self):
        self.root.joinpath("repairs.json").touch()
        row = {"epoch": 229, "started_at_utc": status.canonical(self.now - timedelta(seconds=20)),
               "observed_at_utc": status.canonical(self.now - timedelta(seconds=10)),
               "review_at_utc": status.canonical(self.now), "state": "repairing",
               "operator_owner": "Foundation", "active_work": "exact repair",
               "evidence": {"path": "fixture", "sha256": "a" * 64}, "owner": self.owner}
        plan = {"schema": "foundation-live-status-repair-assessments-v1",
                "publication_authorized": False, "repairs": [row]}
        with (patch.object(status, "REPAIRS", self.root / "repairs.json"),
              patch.object(status, "provenance", return_value=("ref", plan)),
              patch.object(status, "bound", return_value={"publication_authorized": False}),
              patch.object(status, "live_owner", side_effect=status.OwnerChanged("old builder"))):
            self.assertEqual(status.repair_tasks(self.now, self.now, set()), {})
            row["review_at_utc"] = status.canonical(self.now + timedelta(seconds=60))
            self.assertEqual(status.repair_tasks(self.now, self.now, set()), {})


if __name__ == "__main__":
    unittest.main()
