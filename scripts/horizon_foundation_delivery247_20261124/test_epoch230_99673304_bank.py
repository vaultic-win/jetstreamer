"""Exercise the successor Bank interface without a producer or admitted Bank invocation."""
import copy
import importlib.util
from pathlib import Path
import unittest

path = Path(__file__).with_name("epoch230_99673304_bank.py")
spec = importlib.util.spec_from_file_location("bank", path)
bank = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bank)


class SourceScopeTests(unittest.TestCase):
    def test_consensus_and_write_cursor_have_distinct_meanings(self):
        expected = dict(slot=99_665_644, bank_hash="bank", accounts_hash="accounts",
                        last_blockhash="block", capitalization=4, transaction_count=5,
                        tick_height=6, slot_complete=True, write_count=13, next_write_version=90)
        old = {"result": {"worker_handshake": {"backend_id": "solana-v1.6.20"}}}
        producer = {"invocation_id": bank.PRODUCER_IID,
                    "private_output": {"terminal_checkpoint": expected}}
        iid = "1" * 32
        result = dict(schema="foundation-historical-bootstrap-bank-probe-v1",
                      invocation_id=iid, worker_handshake=old["result"]["worker_handshake"],
                      reference=expected, replay_entries_processed=0, publication_authorized=False,
                      checkpoint=dict(expected, next_write_version=91, write_count=0),
                      comparison=dict(consensus_match=True,differing_consensus_fields=[],
                                      write_version_cursor_match=False))
        bank.compare(result,producer,old,iid)
        for key in bank.CONSENSUS:
            wrong=copy.deepcopy(result)
            wrong["checkpoint"][key]=None
            with self.subTest(key=key), self.assertRaises(AssertionError):
                bank.compare(wrong,producer,old,iid)
        for changes in (dict(invocation_id=bank.PRODUCER_IID),dict(replay_entries_processed=1)):
            with self.subTest(changes=changes), self.assertRaises(AssertionError):
                bank.compare(result | changes,producer,old,iid)

    def test_scope_is_the_adjacent_direct_ext4_handoff(self):
        self.assertEqual(bank.COLD+1,99_665_645)
        self.assertEqual(bank.END,99_673_304)
        self.assertEqual(bank.PRODUCER_IID,"9fc9b1d50ad1468b8f5a21b0016dfb42")
        self.assertIn("direct-bootstrap-intake",str(bank.CUSTODY))
        self.assertEqual(bank.OLD_SHA,"aa2e72fccd7dfc5ce32f1e8d2f8edeff6c167bf19b7840c5b9d80b4ff07a622c")


if __name__=="__main__":
    unittest.main()
