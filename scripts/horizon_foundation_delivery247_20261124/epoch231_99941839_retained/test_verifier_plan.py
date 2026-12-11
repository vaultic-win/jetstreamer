"""Exercise the real read-only verifier plan against the accepted admin6 runtime.

No fits, payload reads, services, mutation of receipts or mocked semantic gate.
The retained dispatch is an exact input fixture, not a new admission.
"""
import copy
from pathlib import Path
import runpy
import subprocess
import unittest

HERE = Path(__file__).resolve().parent
SOURCE = "scripts/horizon_foundation_delivery247_20261124/epoch231_99941839_retained/verify_private.py"
BASE = "edc56227ae1b4e5e00de88e64a8ba1b1ac5d691c"
RELEASE_SHA = "397b9f80d9f3ee17efa21ab4abacbce958a4561e1bfa9ed8561c99a4ab266b7e"
PROFILE_SHA = "008bbedcd906ac680fab03f2ed9cbb96422d441f37d3195e0089c0228de95151"
OLD_PROFILE_SHA = "8e5483b90cd1ae12e90c15ef53057bfd617bc094cc5a9f6aac23dd5f8cfd3cab"

class VerifierPlan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.actor = runpy.run_path(str(HERE / "verify_private.py"))
        path = cls.actor["RUNTIME"] / ("dispatch-release-" + RELEASE_SHA + ".json")
        cls.release = cls.actor["pinned"](path, RELEASE_SHA)

    def test_genuine_admin6_plan_runs_the_production_source_gate(self):
        result = self.actor["plan"](release=copy.deepcopy(self.release))
        self.assertEqual(result["source_gate"]["profile"]["sha256"], PROFILE_SHA)
        self.assertEqual(result["source_gate"]["profile"], self.actor["ref"](self.actor["RUNTIME"] / "profile.json"))
        self.assertEqual(result["argv"][-2:], ["99941839", self.actor["LAST_HASH"]])
        self.assertGreater(result["compiled_paths"], 0)

    def test_original_qualified_actor_reproduces_stale_profile_failure(self):
        original = self.actor["git"]("show", BASE + ":" + SOURCE)
        namespace = dict(__name__="retained_old_verifier", __file__=str(HERE / "verify_private.py"))
        exec(compile(original, "accepted-admin9-actor", "exec"), namespace)
        with self.assertRaises(AssertionError):
            namespace["plan"](release=copy.deepcopy(self.release))

    def test_production_plan_rejects_old_profile_in_release(self):
        changed = copy.deepcopy(self.release)
        changed["retained231_99941839"]["profile"]["sha256"] = OLD_PROFILE_SHA
        with self.assertRaises(AssertionError):
            self.actor["plan"](release=changed)

    def test_production_plan_rejects_foreign_profile_path(self):
        changed = copy.deepcopy(self.release)
        changed["retained231_99941839"]["profile"]["path"] += ".foreign"
        with self.assertRaises(AssertionError):
            self.actor["plan"](release=changed)

if __name__ == "__main__":
    unittest.main()
