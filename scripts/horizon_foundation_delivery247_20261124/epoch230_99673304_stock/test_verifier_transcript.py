"""Synthetic transcript tests derived from genuine source edges; no verification claim."""
import json
import hashlib
from pathlib import Path
import runpy
import unittest

ACTOR = Path(__file__).with_name("verify_private.py")
SOURCE = Path("/var/lib/jetstreamer/horizon230-99673304-next-source-dec10-v1/source-proposal.json")

class TranscriptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.actor = runpy.run_path(str(ACTOR))
        raw = SOURCE.read_bytes()
        assert hashlib.sha256(raw).hexdigest() == 'c08365132bc36a9fde0b05734a112d0a287ae96ed840542b0825b05d1c11d138'
        cls.source = json.loads(raw)
        s = cls.source
        first, last, boot = s["first_slot"], s["last_slot"], s["bootstrap_slot"]
        a, z = s["edges"][str(first)], s["edges"][str(last)]
        cls.text = f"""full PoH verify: epoch=230 slot_start={first} slot_count={s['positions']} buckets=64 threads=2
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
            ('blockhash=5sPKuR7RHbmqcLU3sFeZjneE3LL63LvwxGvKPbdGu2nP', 'blockhash=585wM28HhjXUMo5XWAHQfJ69v9WagRVMARXKUpkHxxDs'),
            ('parent_blockhash=FEstftu13iV5Y8ziXdRp6xjXUX3HQJ8HsesT2fPhc8Bz', 'parent_blockhash=AcYkzVPwxxEqYuVAbudbw7xMHVjoJiX6mCR8sx7yw55R'),
            ('parent_slot=99673303', 'parent_slot=99665643'),
            ('parent_slot=99665644', 'parent_slot=99657573'),
            ('slot_start=99665645', 'slot_start=99657574'),
            ('slot_count=7660', 'slot_count=8071'),
            ('  skipped slots: 460', '  skipped slots: 371'),
            ('  blocks: 7,200', '  blocks: 7,700'),
            ('all 7,200 blocks', 'all 7,700 blocks'),
            ('7,200 OK, 0 mismatched', '7,200 OK, 1 mismatched'),
            ('RESULT: OK:', 'RESULT: FAILED:'),
            ('CANONICAL TERMINAL OK:', 'CANONICAL TERMINAL FAILED:'),
            ('slot=99665644 blockhash=5RnP4tgWFkQpNGBH4E6DHgmtuioo7Px8Us4uXdnbrYf2', 'slot=99665644 blockhash=FOREIGN'),
        ]
        for old, new in mutations:
            with self.subTest(field=old):
                self.assertIn(old, self.text)
                with self.assertRaises((AssertionError, ValueError)):
                    self.actor['transcript'](self.text.replace(old, new))

if __name__ == '__main__':
    unittest.main()
