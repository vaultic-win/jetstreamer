import unittest

import verification170_roster as scan


class Verification170Roster(unittest.TestCase):
    def setUp(self):
        self.status = scan.reservation({"scope": "scope", "deployment": "program"}, "/attempt", "booked")
        self.quote = dict(resource_credit_bytes=0, fits=True, required_home=100, required_ram=200,
                          home_margin=scan.EVIDENCE, ram_margin=scan.RAM)
        self.audits = dict.fromkeys(("active", "pending", "scanner", "private167", "reclamation157",
                                    "fifth162_capture"))
        self.audits[scan.FIELD] = self.status

    def test_reserves_only_its_own_evidence_and_memory_once(self):
        result = scan.account(self.quote, self.audits, self.status)
        self.assertTrue(result["fits"])
        self.assertEqual(result["home_margin"], 0)
        self.assertEqual(result["ram_margin"], 0)
        self.assertEqual(result["required_home"], 100 + scan.EVIDENCE)
        self.assertEqual(result["required_ram"], 200 + scan.RAM)
        self.assertEqual(result[scan.FIELD], self.status)
        with self.assertRaises(ValueError):
            scan.account(result, self.audits, self.status)

    def test_preserves_underfunding_and_refuses_sample_changes(self):
        self.quote["ram_margin"] -= 1
        self.assertFalse(scan.account(self.quote, self.audits, self.status)["fits"])
        with self.assertRaises(ValueError):
            scan.account(self.quote, self.audits, dict(self.status, phase="running"))

    def test_preserves_other_audit_owners_and_pending_audits(self):
        scan.exclusive(self.audits, self.status)
        for field in ("active", "pending", "scanner", "private167", "reclamation157", "fifth162_capture"):
            with self.subTest(field=field), self.assertRaises(ValueError):
                scan.exclusive(dict(self.audits, **{field: True}), self.status)
        audits = dict(self.audits, private_verification170=None)
        self.assertIs(scan.account(self.quote, audits, None), self.quote)


if __name__ == "__main__":
    unittest.main()
