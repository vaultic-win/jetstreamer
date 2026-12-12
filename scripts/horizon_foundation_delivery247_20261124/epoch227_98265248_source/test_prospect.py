import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gcs_metadata import FIELDS, read_bound, select
from prospect import END, NO_WORKER, START, compare_restore, index_span, seam

CID = "01711220" + "11" * 32


def checkpoint():
    return dict(slot=START-1, bank_hash="6zeeqoEHvLu55jeyZKVyJFcVt1WDcofEmL4tjgaeXBcj",
                accounts_hash="F9sQNVgngxte3e1CQT4GuecPYeTKM4rF1GZQeUh8roCs",
                last_blockhash="AVqobLi8bFSFg5QTr1tafgkvpQxfGeUSEthp2NVyBPwW",
                capitalization=5, transaction_count=2, tick_height=10, slot_complete=True,
                write_count=7, next_write_version=13)


def row(slot, generation):
    values = dict.fromkeys(FIELDS, "fixture")
    values.update(bucket="mainnet-beta-ledger-us-ny5", generation=generation,
                  name=f"98063464/hourly/snapshot-{slot}-fixture.tar.zst")
    return {"metadata": values, "url": f"gs://{values['bucket']}/{values['name']}#{generation}"}


class EvidenceTests(unittest.TestCase):
    def test_exact_and_nearest_generation(self):
        rows = [row(START-1, "1632781196622567"), row(END, "1632781182437991")]
        self.assertEqual(set(select(rows)), {START-1, END})
        for inputs in (rows + [row(START+12, "1")], rows + [rows[0]],
                       [rows[0], row(END, "999")], [row(START, "1"), rows[1]]):
            with self.assertRaises((AssertionError, KeyError)):
                select(inputs)

    def test_bound_receipts_reject_substitution(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "receipt"
            p.write_text("{}\n")
            with self.assertRaises(ValueError):
                read_bound(p, "0" * 64)

    def test_exact_predecessor_offset_and_target_census(self):
        prev = (START-1, 100, 6, CID)
        rows = [[START, 106, 5, CID], [START+2, 111, 10, CID]]
        targets = [START, START+2]
        self.assertEqual(index_span(prev, rows, targets), (106, 121))
        for bad in ([[START, 105, 6, CID], rows[1]], [rows[0], [START+2, 112, 9, CID]],
                    [rows[0]], [rows[0], [START+2, 111, 0, CID]],
                    [rows[0], [START+2, 111, 10, "ff"*36]]):
            with self.assertRaises(AssertionError):
                index_span(prev, bad, targets)

    def test_height_and_hash_are_separate_seam_checks(self):
        prior = dict(blockhash="a", blockHeight=14)
        first = dict(parentSlot=START-1, previousBlockhash="a", blockHeight=15)
        end = dict(blockHeight=16)
        seam(prior, first, end, 2)
        for changes in (dict(previousBlockhash="b"), dict(parentSlot=START-2), dict(blockHeight=16)):
            with self.assertRaises(AssertionError):
                seam(prior, first | changes, end, 2)
        with self.assertRaises(AssertionError):
            seam(prior, first, end, 3)

    def test_restart_reports_local_cursor_independently(self):
        prior = checkpoint()
        native = prior | {"write_count": 0}
        self.assertEqual(compare_restore(prior, native, 13), "consensus_and_raw_cursor_match")
        self.assertEqual(compare_restore(prior, native | {"next_write_version": 18}, 18),
                         "consensus_matches_independent_raw_domains")
        with self.assertRaises(ValueError):
            compare_restore(prior, native | {"next_write_version": 18}, 13)
        with self.assertRaises(ValueError):
            compare_restore(prior, prior, 13)

    def test_hashes_census_and_filename_cannot_supply_a_bank(self):
        prior = checkpoint()
        native = prior | {"write_count": 0}
        for bad in (dict(accounts_hash=prior["last_blockhash"]), dict(bank_hash=prior["accounts_hash"]),
                    dict(last_blockhash=prior["bank_hash"]), dict(transaction_count=3),
                    dict(slot_complete=False), dict(slot=END), dict(capitalization=True)):
            with self.assertRaises(ValueError):
                compare_restore(prior, native | bad, 13)
        with self.assertRaises(ValueError):
            compare_restore({"accounts_hash": prior["accounts_hash"]}, native, 13)
        self.assertIsNone(NO_WORKER["restored_direct_bank"])
        self.assertIsNone(NO_WORKER["current_native_terminal"])
        self.assertIsNone(NO_WORKER["current_full_verification"])
        self.assertIsNone(NO_WORKER["current_strict_overlap"])
        self.assertFalse(NO_WORKER["admitted"])


if __name__ == "__main__":
    unittest.main()
