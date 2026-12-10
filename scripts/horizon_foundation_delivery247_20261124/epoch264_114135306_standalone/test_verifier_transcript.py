"""Synthetic transcript tests derived from genuine source edges; no verification claim."""
import json
import hashlib
from pathlib import Path
import runpy
import unittest

ACTOR = Path(__file__).with_name("verify_private.py")
SOURCE = Path("/var/lib/jetstreamer/horizon264-114135306-next-source-dec10-v1/source-proposal.json")

class TranscriptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.actor = runpy.run_path(str(ACTOR))
        raw = SOURCE.read_bytes()
        assert hashlib.sha256(raw).hexdigest() == '6e928cfb3a292ccfa6b1dccf825fc6636cb61553bf5295df13255a0e47f1c6f3'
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
            ('blockhash=DriNgxdVTBhx29iKuCrwDfvjqdkArcqNj1medXCw1c9D', 'blockhash=Z4E5tukaUPj1aae4ZYA5K6d7urWenuKBsJLj1coNbpW'),
            ('parent_blockhash=BcnUiZF1wWNZQga1qwNDUDEBk5mDvHHizXqEFHdXQY2x', 'parent_blockhash=DBRDnDpP4yk3hj9HuYEqzWTtdS39Xd1kaJ7GJi9xoJwV'),
            ('parent_slot=114135305', 'parent_slot=114128535'),
            ('parent_slot=114128536', 'parent_slot=114114089'),
            ('slot_start=114128537', 'slot_start=114114090'),
            ('slot_count=6770', 'slot_count=7335'),
            ('  skipped slots: 470', '  skipped slots: 335'),
            ('  blocks: 6,300', '  blocks: 7,000'),
            ('all 6,300 blocks', 'all 7,000 blocks'),
            ('6,300 OK, 0 mismatched', '6,300 OK, 1 mismatched'),
            ('RESULT: OK:', 'RESULT: FAILED:'),
            ('CANONICAL TERMINAL OK:', 'CANONICAL TERMINAL FAILED:'),
            ('slot=114128536 blockhash=77UZQxn3VSBPdcsfPmhML15PjotZcWx9KJzF6w5eMuxG', 'slot=114128536 blockhash=FOREIGN'),
        ]
        for old, new in mutations:
            with self.subTest(field=old):
                self.assertIn(old, self.text)
                with self.assertRaises((AssertionError, ValueError)):
                    self.actor['transcript'](self.text.replace(old, new))

if __name__ == '__main__':
    unittest.main()
