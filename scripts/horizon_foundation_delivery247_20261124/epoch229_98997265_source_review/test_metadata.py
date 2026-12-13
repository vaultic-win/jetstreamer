"""Offline rejection tests on copies of already approved fixed metadata only."""
from copy import deepcopy
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("review", Path(__file__).with_name("check_metadata.py"))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

class Review(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r, cls.docs = m.load()

    def test_exact_failure_stays_unproven(self):
        x = m.check(self.r, self.docs)
        self.assertTrue(x["passed"])
        self.assertIsNone(x["verified_achieved_endpoint"])
        self.assertFalse(x["repair_selected"])

    def reject(self, doc, key, value):
        ds = deepcopy(self.docs)
        ds[doc][key] = value
        with self.assertRaises(ValueError):
            m.check(self.r, ds)

    def test_foreign_invocation(self):
        self.reject("registration", "invocation_id", "0" * 32)

    def test_foreign_parent(self):
        self.reject("exit", "producer_pid", 1330287)

    def test_foreign_signature(self):
        self.reject("cause", "message", self.docs["cause"]["message"].replace(self.r["failure"]["signature"], "foreign"))

    def test_adjacent_slot_not_assumed(self):
        self.reject("cause", "slot", 98997264)

    def test_undrained_guard(self):
        self.reject("terminal", "guard_drained", False)

    def test_synthetic_output_rejected(self):
        self.reject("terminal", "private_output", {"verified": True})

    def test_prior_repair_not_dropped(self):
        self.reject("profile", "causal_repairs_preserved", self.docs["profile"]["causal_repairs_preserved"][:-1])

    def test_new_exception_not_assumed(self):
        self.reject("profile", "required_signed_repair_count", 22)

    def test_planned_endpoint_not_achieved(self):
        self.reject("profile", "causal_proof_complete", True)

    def test_checkpoint_cursor_not_changed(self):
        x = deepcopy(self.docs["profile"]["retained_checkpoints"])
        x[1]["next_write_version"] += 1
        self.reject("profile", "retained_checkpoints", x)

    def test_no_program_attribution_without_wire(self):
        r = deepcopy(self.r)
        r["unknown"]["instruction_program"] = "Vote111111111111111111111111111111111111111"
        with self.assertRaises(ValueError):
            m.check(r, self.docs)

    def test_no_review_as_replay_admission(self):
        r = deepcopy(self.r)
        r["current_authority"]["replay"] = True
        with self.assertRaises(ValueError):
            m.check(r, self.docs)

if __name__ == "__main__":
    unittest.main()
