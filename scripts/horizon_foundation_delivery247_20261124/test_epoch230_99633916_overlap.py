"""Check the exact epoch 230 post-PoH handoff without starting host work."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import epoch230_99633916_overlap as actor


class RetainedOverlap(unittest.TestCase):
    def setUp(self):
        self.poh = {
            "UNIT": "exact-verifier.service",
            "PLAN": {"path": "/exact/verify-plan", "sha256": "0" * 64},
            "INVOCATION": "1" * 32,
            "RESULT_SCHEMA": "exact-poh-completion",
            "POSITIONS": 30_833,
            "BLOCKS": 28_800,
        }
        self.closure = {"terminal": {"sha256": "2" * 64}, "archive": {"sha256": "3" * 64},
                        "manifest": {"sha256": "4" * 64}, "boot": "5" * 32}
        self.launch = {"owner": {"Id": self.poh["UNIT"], "InvocationID": "6" * 32},
                       "publication_authorized": False}
        self.drain = {
            "producer_terminal": self.closure["terminal"], "launch": {"sha256": "7" * 64},
            "full_poh_verified": True, "publication_authorized": False, "pid1_success_cursor": "cursor",
        }
        self.completion = {
            **self.closure, "schema": self.poh["RESULT_SCHEMA"], "epoch": 230, "preparation": self.poh["PLAN"],
            "launch": self.drain["launch"], "producer_invocation": self.poh["INVOCATION"],
            "verifier_invocation": self.launch["owner"]["InvocationID"], "positions": 30_833, "blocks": 28_800,
            "verified": True, "full_poh_verified": True, "publication_authorized": False,
        }
        self.admission = {"plan": self.poh["PLAN"], "closure": self.closure, "publication_authorized": False}

    def test_poh_rejects_short_or_foreign_invocation(self):
        def check():
            actor.validate_poh(self.poh, self.closure, self.drain, self.launch, self.completion, self.admission)

        check()
        for change in (
            {"positions": 22_820}, {"blocks": 21_200}, {"producer_invocation": "9" * 32},
            {"verifier_invocation": "9" * 32}, {"publication_authorized": True},
            {"archive": {"sha256": "9" * 64}}, {"manifest": {"sha256": "9" * 64}},
        ):
            with self.subTest(change=change), patch.dict(self.completion, change), self.assertRaises(AssertionError):
                check()
        with patch.dict(self.drain, pid1_success_cursor=""), self.assertRaises(AssertionError):
            check()

    def test_fit_charges_support_and_rejects_inherited_allocations(self):
        cap = {
            "fits": True, "protected_226_suffix_state": "verified-closed", "inherited_non_guard_disk_bytes": 0,
            "available_disk_bytes": actor.DISK + 21, "required_disk_bytes": 20,
            "host_total_memory_bytes": actor.RAM + 31, "required_hard_memory_bytes": 30,
            "available_memory_bytes": actor.RAM + 11, "required_remaining_memory_bytes": 10,
        }
        args = actor.DISK + 21, actor.RAM + 11, 1, 1
        self.assertEqual(actor.fit_margins(cap, *args), {"home": 0, "hard_ram": 0, "live_ram": 0})
        for change in (
            {"required_disk_bytes": 21}, {"required_hard_memory_bytes": 31},
            {"required_remaining_memory_bytes": 11}, {"inherited_non_guard_disk_bytes": 1},
            {"protected_226_suffix_state": "live"},
        ):
            with self.subTest(change=change), self.assertRaises(AssertionError):
                actor.fit_margins(cap | change, *args)

    def test_collector_rejects_foreign_prefix_or_verification(self):
        verification = {"path": "/exact/verification", "sha256": "8" * 64}
        prior = {"successor": {"sha256": "9" * 64}, "successor_verification": {"sha256": "a" * 64}}
        result = {
            "schema": actor.PREFIX + "-v1", "epoch": 230, "first": 99_603_084, "last": 99_625_903,
            "positions": 22_820, "blocks": 21_200, "successor": self.closure["terminal"],
            "successor_verification_drain": verification, "prior_comparison": actor.PRIOR_COMPARISON,
            "predecessor": prior["successor"], "predecessor_verification": prior["successor_verification"],
            "strict_overlap_accepted": True, "publication_authorized": False, "normalized_sha256": "b" * 64,
        }
        actor.validate_result(result, self.closure, verification, prior)
        for change in (
            {"positions": 30_833}, {"blocks": 28_800}, {"successor_verification_drain": {}},
            {"predecessor_verification": {}}, {"strict_overlap_accepted": False},
            {"publication_authorized": True},
        ):
            with self.subTest(change=change), self.assertRaises(AssertionError):
                actor.validate_result(result | change, self.closure, verification, prior)

    def test_missing_poh_and_duplicate_attempt_do_not_start_work(self):
        with TemporaryDirectory() as scratch:
            root = Path(scratch)
            def reference(path):
                return {"path": str(path)}

            helper = {"verify_owner": lambda *_: {"InvocationID": "c" * 32},
                      "reference": reference, "publish": None}
            with patch.multiple(actor, STATE=root, POH=root / "verification"):
                self.assertEqual(actor.dispatch(self.poh, helper)["state"], "waiting")
                (root / "verification").mkdir()
                (root / "verification/verified-drain.json").touch()
                (root / "admission.json").touch()
                with self.assertRaisesRegex(AssertionError, "existing comparison attempt"):
                    actor.dispatch(self.poh, helper)
                (root / "verified-drain.json").touch()
                self.assertEqual(actor.dispatch(self.poh, helper), reference(root / "verified-drain.json"))


if __name__ == "__main__":
    unittest.main()
