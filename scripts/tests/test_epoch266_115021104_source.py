from pathlib import Path
import runpy
import sys
import unittest
from unittest.mock import patch


SCRIPTS = Path(__file__).parents[1] / "horizon_foundation_delivery247_20261124"
with patch.object(sys, "path", [str(SCRIPTS), *sys.path]):
    SOURCE = runpy.run_path(str(SCRIPTS / "epoch266_115021104_source.py"))


class NextWindowSourceTest(unittest.TestCase):
    def test_reused_bootstrap_requires_exact_verified_predecessor(self):
        for window in (SOURCE["CURRENT"], SOURCE["FOLLOWING"], SOURCE["AFTER_115028054"], SOURCE["AFTER_115034707"]):
            with self.subTest(window=window.last_slot):
                self.check_predecessor(window)

    def check_predecessor(self, window):
        boot, closed = SOURCE["BOOTSTRAP"], window.previous_slot
        bootstrap = dict.fromkeys(SOURCE["CONSENSUS_FIELDS"], 1)
        bootstrap["slot"] = boot
        terminal = {"accounts_hash": "accounts", "finalized_blockhash": "block"}
        prior = {"bootstrap_checkpoint": bootstrap, "terminal": terminal}
        drain = {
            "schema": "foundation-epoch266-private-window-drain-v1",
            "guard_drained": True,
            "state": "local-segment-committed",
            "publication_authorized": False,
            "epoch": 266,
            "unit": window.replay_unit,
            "invocation_id": window.replay_invocation,
            "launch": {"path": "/example", "sha256": "a" * 64},
        }
        checkpoint = {
            "slot": closed, "slot_complete": True, "accounts_hash": "accounts",
            "last_blockhash": "block",
        }
        native = {
            **drain,
            "schema": "foundation-epoch266-private-window-terminal-evidence-v1",
            "producer_exit_status": 0,
            "first_slot": boot + 1, "last_slot": closed, "slot_count": closed - boot,
            "producer_drained": True,
            "native_manifest_complete_verified": True,
            "predecessor_consensus_fields_match": True,
            "bootstrap_checkpoint": bootstrap.copy(),
            "terminal_checkpoint": checkpoint,
        }
        verify = SOURCE["previous_checkpoint"]
        self.assertEqual(verify(prior, drain, native, window), checkpoint)
        with self.assertRaises(AssertionError):
            verify(prior, {**drain, "guard_drained": False}, native, window)
        with self.assertRaises(AssertionError):
            verify(prior, drain, {**native, "invocation_id": "0" * 32}, window)
        with self.assertRaises(AssertionError):
            verify(prior, drain, {**native, "terminal_checkpoint": {**checkpoint, "last_blockhash": "wrong"}}, window)
        with self.assertRaises(AssertionError):
            verify(prior, drain, {**native, "slot_count": closed - boot - 1}, window)

    def test_terminal_generation_is_exact_and_unique(self):
        slot = SOURCE["LAST"]
        name = f"114910768/hourly/snapshot-{slot}-ABCD.tar.zst"
        metadata = {
            "bucket": "mainnet-beta-ledger-us-ny5", "name": name, "generation": "1",
            "size": "12", "crc32c": "match", "md5Hash": "MD5", "etag": "ETag",
        }
        pin = {
            "uri": f"gs://{metadata['bucket']}/{name}#1",
            "length": 12, "generation": "1", "crc32c": "match", "md5": "MD5", "etag": "ETag",
        }
        row = {"url": pin["uri"], "metadata": metadata}
        bind = SOURCE["catalog_identity"]
        self.assertEqual(bind([row], pin, slot)["accounts_hash"], "ABCD")
        with self.assertRaises(AssertionError):
            bind([row, row], pin, slot)
        with self.assertRaises(AssertionError):
            bind([row], {**pin, "crc32c": "wrong"}, slot)


if __name__ == "__main__":
    unittest.main()
