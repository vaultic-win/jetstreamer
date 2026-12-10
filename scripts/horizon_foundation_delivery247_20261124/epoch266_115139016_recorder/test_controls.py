"""Metadata-only tests; no producer, census, archive reader or payload scan."""
import ast
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import runpy
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE=Path(__file__).parent
LAUNCH=runpy.run_path(str(HERE/'launch.py'))
VERIFY=runpy.run_path(str(HERE/'verify_private.py'))
STAGE=Path(os.environ.get('FOUNDATION266_PROFILE_STAGE','/var/lib/jetstreamer/horizon266-115139016-recorder-disk-v1'))

def startup_scope(profile):
    tree=ast.parse((HERE/'disk_startup.py').read_text())
    nodes=[n for n in tree.body if isinstance(n,ast.Assign) and all(isinstance(t,ast.Name) and t.id.isupper() for t in n.targets)]
    nodes += [n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='scope']
    context={'Path':Path,'native':SimpleNamespace(read_document=lambda path,owner:(LAUNCH['PROFILE'],profile,b''))}
    exec(compile(ast.Module(body=nodes,type_ignores=[]),'disk_startup.py','exec'),context)
    return context['scope']

class Controls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile=json.loads((STAGE/'profile.json').read_text())
        assert hashlib.sha256((STAGE/'profile.json').read_bytes()).hexdigest()==LAUNCH['PROFILE']['sha256']
        cls.source=VERIFY['pinned'](VERIFY['PREP'],VERIFY['PREP_SHA'])

    def transcript(self):
        v=VERIFY;s=self.source
        out=[f"full PoH verify: epoch=266 slot_start={v['FIRST']} slot_count={v['POSITIONS']} buckets=2 threads=2",
             f"  slots (blk+skipped): {v['POSITIONS']:,}",f"  slot frames visited: {v['POSITIONS']:,}",
             f"  blocks:              {v['BLOCKS']:,}",f"  skipped slots:       {v['SKIPS']:,}",
             f"chain anchor:        slot={v['BOOT']} blockhash={v['ANCHOR']}"]
        for label,slot in [('first',v['FIRST']),('last',v['END'])]:
            edge=s['edges'][str(slot)]
            out.append(f"  {label} block: slot={slot} parent_slot={edge['parentSlot']} parent_blockhash={edge['previousBlockhash']} blockhash={edge['blockhash']}")
        out += [f"  blockhash chain intact across all {v['BLOCKS']:,} blocks",f"  PoH recompute: {v['BLOCKS']:,} OK, 0 mismatched",
                "RESULT: OK: every block's PoH recomputes",f"CANONICAL TERMINAL OK: expected slot={v['END']} blockhash={v['LAST_HASH']}"]
        return '\n'.join(out)+'\n'

    def test_production_transcript_matches_actual_source_edges(self):
        VERIFY['transcript'](self.transcript())
        self.assertEqual((VERIFY['POSITIONS'],VERIFY['BLOCKS'],VERIFY['SKIPS']),(5283,4000,1283))
        self.assertEqual(self.source['edges'][str(VERIFY['END'])]['parentSlot'],115139011)

    def test_production_transcript_rejects_stale_or_foreign_values(self):
        raw=self.transcript();first=self.source['edges'][str(VERIFY['FIRST'])];last=self.source['edges'][str(VERIFY['END'])]
        changes=[('slot_start=115133734','slot_start=115127249'),('slot_count=5283','slot_count=6485'),
                 ('5,283','6,485'),('4,000','5,700'),('1,283','785'),('parent_slot=115139011','parent_slot=115139015'),
                 (first['blockhash'],'bad-first'),(last['previousBlockhash'],'bad-parent'),
                 (VERIFY['ANCHOR'],'bad-anchor'),(VERIFY['LAST_HASH'],'bad-terminal'),
                 ('RESULT: OK:', 'RESULT: FAIL:'),('0 mismatched','1 mismatched')]
        for before,after in changes:
            with self.subTest(before=before):
                self.assertIn(before,raw)
                with self.assertRaises((AssertionError,ValueError)):VERIFY['transcript'](raw.replace(before,after))
        with self.assertRaises((AssertionError,ValueError)):
            VERIFY['transcript'](raw+'  blocks: 4,000\n')

    def test_startup_scope_uses_real_profile_and_rejects_six_mutations(self):
        scope=startup_scope(self.profile);plan=LAUNCH['runner_plan'](self.profile,1)
        self.assertEqual(scope(plan)[3],self.profile)
        for key,value in [('unit',LAUNCH['PREDECESSOR_UNIT']),('profile',LAUNCH['PREFLIGHT']),('minimum_free_bytes',0),
                          ('maximum_root_physical_bytes',1),('node_sha256','0'*64),('argv',[self.profile['node']['path']])]:
            with self.subTest(key=key):
                with self.assertRaises(AssertionError):scope(plan|{key:value})

    def test_held_ram_charges_inactive_and_unknown_without_double_charging(self):
        rows={'known':{'active':True,'application_ram_bytes':7},'unknown':{'active':True,'application_ram_bytes':11},'held':{'active':False,'application_ram_bytes':13}}
        for m in (LAUNCH,VERIFY):
            with patch.object(runpy,'run_path',return_value={'receivers':lambda:deepcopy(rows)}):
                actual,total=m['held_receiver_ram']({'known':{},'held':{}})
            self.assertEqual(actual,rows);self.assertEqual(total,24)

    def test_actual_reader_plan_uses_staged_profile_and_canonical_references(self):
        fn=VERIFY['plan'];g=fn.__globals__;original_ref=g['ref'];original_pinned=g['pinned']
        def stage_ref(path):
            path=Path(path)
            if path.parent==VERIFY['RUNTIME'] and (STAGE/path.name).is_file():
                return {'path':str(path),'sha256':hashlib.sha256((STAGE/path.name).read_bytes()).hexdigest()}
            return original_ref(path)
        def stage_pinned(path,digest):
            path=Path(path)
            if path.parent==VERIFY['RUNTIME'] and (STAGE/path.name).is_file():
                self.assertEqual(stage_ref(path)['sha256'],digest)
                return json.loads((STAGE/path.name).read_text())
            return original_pinned(path,digest)
        with patch.dict(g,{'ref':stage_ref,'pinned':stage_pinned}):
            result=fn()
        self.assertEqual(result['reader']['sha256'],'123872884e702f43e6f756842aa84e6fdb47547e53fb5f4d56697c877338242a')
        self.assertEqual(result['argv'][-3:],['--expected-terminal','115139016',VERIFY['LAST_HASH']])
        self.assertTrue(result['compiled_paths'])

    def test_previous_closure_counts_and_current_bank_are_distinct(self):
        p=self.profile;c=json.loads((STAGE/'bootstrap-continuity.json').read_text())
        prev=VERIFY['bound'](p['predecessor_completion']);bank=VERIFY['pinned'](VERIFY['BANK'],VERIFY['BANK_SHA'])
        self.assertEqual((prev['positions'],prev['blocks'],prev['skipped_slots']),(6485,5700,785))
        self.assertEqual((p['expected_positions'],p['expected_poh_blocks']),(5283,4000))
        self.assertEqual(c['raw_cursor_difference'],4557591)
        self.assertEqual(bank['result']['checkpoint']['next_write_version'],188195934302)
        self.assertFalse(c['normalized_archive_join_verified'])

if __name__=='__main__':unittest.main()
