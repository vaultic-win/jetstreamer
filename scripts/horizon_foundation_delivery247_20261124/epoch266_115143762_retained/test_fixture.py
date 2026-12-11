import copy
from pathlib import Path
import runpy
import unittest

HERE = Path(__file__).resolve().parent
OPS = runpy.run_path(str(HERE / "fixture.py"))

class RetainedNamespaceTest(unittest.TestCase):
    def test_actual_source_and_mounts(self):
        profile = OPS["profile"]
        profile.__globals__["KIT"] = HERE
        value = profile()
        self.assertEqual((value["first_slot"],value["last_slot"]), (115133734,115143762))
        self.assertEqual(value["overlap"]["positions"], 5283)
        self.assertEqual(value["reference"]["next_write_version"], 188195934302)
        self.assertEqual(value["reference"]["write_count"], 0)
        self.assertTrue(value["argv"][7].endswith("115133734-115143762.jet"))
        self.assertEqual(len(value["readonly_bindings"]), 5)
        self.assertFalse(value["production_admitted"])
        self.assertFalse(value["publication_authorized"])

    def test_changed_closed_archive_identity_rejected(self):
        candidate=OPS["bound"]({"path":"/var/lib/jetstreamer/horizon266-115143762-retained-source-build-dec11-v2/output/source-candidate.json","sha256":"8a283ddf581659e74e6bc911c93ab7ba2de3b1f10b0ccf907d1b1ab4568307ee"})
        row=candidate["held_identities"][0]
        for key in row["fingerprint"]["identity"]:
            with self.subTest(key=key), self.assertRaises(AssertionError):
                changed=copy.deepcopy(row)
                changed["fingerprint"]["identity"][key]+=1
                OPS["held_identity"](changed)

if __name__=="__main__":
    unittest.main()
