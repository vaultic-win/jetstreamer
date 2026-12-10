"""Synthetic transcript tests derived from genuine source edges; no verification claim."""
import json
import hashlib
from pathlib import Path
import runpy
import unittest

ACTOR = Path(__file__).with_name("verify_private.py")
SOURCE = Path("/var/lib/jetstreamer/horizon264-114128536-next-source-dec10-v1/source-proposal.json")

class TranscriptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.actor = runpy.run_path(str(ACTOR))
        raw = SOURCE.read_bytes()
        assert hashlib.sha256(raw).hexdigest() == 'ea0add97da06a99ac679881709c740845d8cc3fb1ceeb6d4fb2f910608f0aad7'
        cls.source = json.loads(raw)
        s = cls.source
        first, last, boot = s["first_slot"], s["last_slot"], s["bootstrap_slot"]
        a, z = s["edges"][str(first)], s["edges"][str(last)]
        cls.text = f"""full PoH verify: epoch=264 slot_start={first} slot_count={s['positions']} buckets=64 threads=2
  slots (blk+skipped): {s['positions']:,}
  slot frames visited: {s['positions']:,}
  blocks: {s['finalized_blocks']:,}
  skipped slots: {s['skipped_slots']:,}
  chain anchor:        slot={boot} blockhash={s['edges'][str(boot)]['blockhash']}
  first block: slot={first} parent_slot={a['parentSlot']} parent_blockhash={a['previousBlockhash']} blockhash={a['blockhash']}
  last block: slot={last} parent_slot={z['parentSlot']} parent_blockhash={z['previousBlockhash']} blockhash={z['blockhash']}
  blockhash chain intact across all {s['finalized_blocks']:,} blocks
  PoH recompute: {s['finalized_blocks']:,} OK, 0 mismatched
RESULT: OK: every block's PoH recomputes
CANONICAL TERMINAL OK: expected slot={last} blockhash={z['blockhash']}
"""

    def test_actual_source_edges_are_accepted_by_production_predicate(self):
        self.actor['transcript'](self.text)

    def test_each_foreign_edge_count_and_completion_is_rejected(self):
        mutations = [
            ('blockhash=CpRDwx9YuLxbVfM1stGkeBAzRnqugarZwrg6gPuf4jHx', 'blockhash=Z4E5tukaUPj1aae4ZYA5K6d7urWenuKBsJLj1coNbpW'),
            ('parent_blockhash=4UV9pXdYS8jLvbAkJHBMKNmU3XLm5tq1cnEje3KhbFWX', 'parent_blockhash=DBRDnDpP4yk3hj9HuYEqzWTtdS39Xd1kaJ7GJi9xoJwV'),
            ('parent_slot=114128535', 'parent_slot=114121423'),
            ('parent_slot=114121424', 'parent_slot=114114089'),
            ('slot_start=114121425', 'slot_start=114114090'),
            ('slot_count=7112', 'slot_count=7335'),
            ('  skipped slots: 412', '  skipped slots: 335'),
            ('  blocks: 6,700', '  blocks: 7,000'),
            ('all 6,700 blocks', 'all 7,000 blocks'),
            ('6,700 OK, 0 mismatched', '6,700 OK, 1 mismatched'),
            ('RESULT: OK:', 'RESULT: FAILED:'),
            ('CANONICAL TERMINAL OK:', 'CANONICAL TERMINAL FAILED:'),
            ('slot=114121424 blockhash=AJ4FKuD8tyze7qrPKiCNoxnnZ314LV7GWLVZFZLQgvDm', 'slot=114121424 blockhash=FOREIGN'),
        ]
        for old, new in mutations:
            with self.subTest(field=old):
                self.assertIn(old, self.text)
                with self.assertRaises((AssertionError, ValueError)):
                    self.actor['transcript'](self.text.replace(old, new))

if __name__ == '__main__':
    unittest.main()
