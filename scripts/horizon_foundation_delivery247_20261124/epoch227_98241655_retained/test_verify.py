"""Exercise the epoch 227 private handoff's positive and fail-closed checks."""

import copy
import unittest

import verify


class CheckpointHandoff(unittest.TestCase):
    def setUp(self):
        self.launch = {"path": "/fixture/launch.json", "sha256": verify.LAUNCH_SHA}
        self.terminal = {
            "schema": f"foundation-epoch227-checkpoint-{verify.LAST}-terminal-v1",
            "epoch": 227, "unit": verify.PRODUCER, "invocation_id": verify.INVOCATION,
            "launch": self.launch, "exit_status": 0, "terminal_checkpoint_verified": True,
            "producer_drained": True, "guard_drained": True, "protective_stop": None,
            "publication_authorized": False, "terminal_accounts_hash": verify.TERMINAL_ACCOUNTS,
            "terminal_blockhash": verify.TERMINAL_BLOCK,
            "private_output": {"path": str(verify.ARCHIVE), "sha256": "a" * 64},
        }
        bootstrap = {name: index for index, name in enumerate(verify.BOOTSTRAP_FIELDS)}
        bootstrap.update(slot=verify.BOOTSTRAP, slot_complete=True, write_count=0)
        self.profile = {"worker": {"sha256": "b" * 64}}
        self.prior = {"bootstrap": bootstrap}
        self.manifest = {
            "epoch": 227, "output_slot_start": verify.FIRST, "output_slot_count": verify.POSITIONS,
            "archive_sha256": "a" * 64, "worker_executable_sha256": "b" * 64, "bootstrap_archive_sha256": None,
            "bootstrap": copy.deepcopy(bootstrap), "runtime": {
                "runtime_profile": "solana-v1.6.25", "runtime_admission": "candidate", "genesis_hash": verify.GENESIS,
            }, "terminal": {"slot": verify.LAST, "accounts_hash": verify.TERMINAL_ACCOUNTS,
                            "last_blockhash": verify.TERMINAL_BLOCK, "slot_complete": True},
        }

    def test_terminal_requires_exact_success_and_drain(self):
        verify.validate_terminal(self.terminal, self.launch)
        for change in ({"invocation_id": "0" * 32}, {"exit_status": 1}, {"guard_drained": False},
                       {"protective_stop": {"reason": "fixture"}}, {"terminal_accounts_hash": "other"},
                       {"publication_authorized": True}, {"launch": {"sha256": "wrong"}}):
            with self.subTest(change=change), self.assertRaises(AssertionError):
                verify.validate_terminal(self.terminal | change, self.launch)

    def test_manifest_requires_full_range_and_lineage(self):
        verify.validate_manifest(self.manifest, self.terminal, self.profile, self.prior)
        for field, value in (("output_slot_count", verify.POSITIONS - 1), ("archive_sha256", "c" * 64),
                             ("worker_executable_sha256", "c" * 64), ("output_slot_start", verify.FIRST + 1)):
            with self.subTest(field=field), self.assertRaises(AssertionError):
                verify.validate_manifest(self.manifest | {field: value}, self.terminal, self.profile, self.prior)
        changed = copy.deepcopy(self.manifest)
        changed["bootstrap"]["bank_hash"] = "other"
        with self.assertRaises(AssertionError):
            verify.validate_manifest(changed, self.terminal, self.profile, self.prior)

    def test_transcript_requires_full_poh_and_terminal_anchor(self):
        transcript = (
            "  slots (blk+skipped): 24,300\n  slot frames visited: 24,300\n  blocks: 22,800\n"
            "  PoH recompute: 22,800 OK, 0 mismatched\nRESULT: OK: every block's PoH recomputes\n"
            f"CANONICAL TERMINAL OK: expected slot={verify.LAST} blockhash={verify.TERMINAL_BLOCK}\n"
        )
        verify.exact_poh(transcript)
        for old, new in (("24,300", "24,299"), ("22,800", "22,799"), ("0 mismatched", "1 mismatched"),
                         (verify.TERMINAL_BLOCK, "other"), ("CANONICAL TERMINAL OK", "TERMINAL CHECK SKIPPED")):
            with self.subTest(old=old), self.assertRaises(AssertionError):
                verify.exact_poh(transcript.replace(old, new))
