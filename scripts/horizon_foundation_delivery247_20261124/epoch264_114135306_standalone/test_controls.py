"""Check the successor's startup and receipt seam without observing or starting services."""
import ast
import copy
import hashlib
import json
import os
from pathlib import Path
import runpy
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE = Path(__file__).parent
LAUNCH = runpy.run_path(str(HERE / 'launch.py'))

class Controls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = Path(os.environ.get('HORIZON264_PROFILE_TEST_PATH', LAUNCH['PROFILE']['path']))
        if not p.is_file():
            raise unittest.SkipTest('requires genuine sealed successor profile')
        assert hashlib.sha256(p.read_bytes()).hexdigest() == LAUNCH['PROFILE']['sha256']
        cls.profile = json.loads(p.read_bytes())
        source = ast.parse((HERE / 'disk_startup.py').read_text())
        names = {'UNIT','ROOT','STATE','GUARD','GUARD_SHA','PROFILE','PROFILE_SHA','GUARD_TIMER','STARTUP_SECONDS','HOME_CAP','NODE'}
        selected = [n for n in source.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id in names for t in n.targets) or isinstance(n, ast.FunctionDef) and n.name == 'scope']
        ns = {'Path': Path, 'native': SimpleNamespace(read_document=lambda *a: (LAUNCH['PROFILE'], cls.profile, b''))}
        exec(compile(ast.Module(body=selected,type_ignores=[]), 'startup-scope', 'exec'), ns)
        cls.startup = ns

    def test_startup_accepts_exact_profile_and_rejects_changed_scope(self):
        plan = LAUNCH['runner_plan'](self.profile, 1)
        self.startup['scope'](plan)
        for key, val in [('unit', LAUNCH['PREDECESSOR_UNIT']), ('profile', LAUNCH['PREFLIGHT']), ('minimum_free_bytes', 0), ('maximum_root_physical_bytes', 1), ('node_sha256', '0'*64), ('argv', [self.profile['node']['path']])]:
            with self.subTest(key=key), self.assertRaises(AssertionError):
                self.startup['scope'](plan | {key: val})

    def turnover(self, change=None):
        def reference(p):
            raw=Path(p).read_bytes()
            return {'path':str(p),'sha256':hashlib.sha256(raw).hexdigest()}
        def bound(ref):
            assert reference(ref['path']) == ref
            d=json.loads(Path(ref['path']).read_bytes())
            if change and ref == self.profile['bootstrap_bank_witness']:
                change(d)
            return d
        def props(unit,fields):
            return {k: ('inactive' if k=='ActiveState' else '0' if k in ('MainPID','ControlPID') else '') for k in fields.split(',')}
        return LAUNCH['require_turnover']({'reference':reference,'bound':bound,'props':props}, {'focused_264_quote':self.profile})

    def test_genuine_bank_and_predecessor_seam(self):
        self.turnover()

    def test_cold_cursor_must_match_the_genuine_profile(self):
        def change(d): d['result']['checkpoint']['next_write_version']+=1
        with self.assertRaises(AssertionError): self.turnover(change)

    def test_bank_must_be_drained(self):
        with self.assertRaises(AssertionError): self.turnover(lambda d:d.update(producer_drained=False))

    def test_bank_must_not_have_replayed(self):
        with self.assertRaises(AssertionError): self.turnover(lambda d:d['result'].update(replay_entries_processed=1))

    def test_verifier_pins_actual_terminal_and_counts(self):
        v=runpy.run_path(str(HERE/'verify_private.py'))
        source=json.loads(Path(v['PREP']).read_bytes())
        self.assertEqual((v['BOOT'],v['FIRST'],v['END']),(114128536,114128537,114135306))
        self.assertEqual((source['positions'],source['finalized_blocks'],source['skipped_slots']),(6770,6300,470))
        self.assertEqual(source['edges'][str(v['FIRST'])]['previousBlockhash'],v['ANCHOR'])
        self.assertEqual(source['edges'][str(v['END'])]['blockhash'],v['LAST_HASH'])
        self.assertEqual(source['input_metadata']['terminal']['accounts_hash'],v['ACCOUNTS'])
        self.assertEqual(v['BANK_SHA'],self.profile['bootstrap_bank_witness']['sha256'])
        self.assertEqual(v['PRIOR_SHA'],self.profile['predecessor_terminal']['sha256'])

class SourcePreparation(unittest.TestCase):
    def test_exact_source_edges_and_predecessor_pins(self):
        v=runpy.run_path(str(HERE/'verify_private.py'))
        raw=Path(v['PREP']).read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),v['PREP_SHA'])
        source=json.loads(raw)
        self.assertEqual((v['BOOT'],v['FIRST'],v['END']),(114128536,114128537,114135306))
        self.assertEqual((source['positions'],source['finalized_blocks'],source['skipped_slots']),(6770,6300,470))
        self.assertEqual(v['ANCHOR'],source['edges'][str(v['FIRST'])]['previousBlockhash'])
        self.assertEqual(v['LAST_HASH'],source['edges'][str(v['END'])]['blockhash'])
        self.assertEqual(v['ACCOUNTS'],source['input_metadata']['terminal']['accounts_hash'])
        prior=Path(v['PRIOR'])
        self.assertEqual(hashlib.sha256(prior.read_bytes()).hexdigest(),v['PRIOR_SHA'])
        terminal=json.loads(prior.read_bytes())
        self.assertEqual(terminal['private_output']['terminal_checkpoint']['next_write_version'],182940829740)
        self.assertEqual(terminal['invocation_id'],'eec444d1c1c14dfab5c7d8fc1191ea67')

    def test_qualified_fit_and_worker_checks_are_unchanged(self):
        donor=HERE.parent/'epoch264_114128536_standalone'
        def function(path,name):
            return next(n for n in ast.parse(path.read_text()).body if isinstance(n,ast.FunctionDef) and n.name==name)
        for filename,names in [('launch.py',('match_live','held_receiver_ram','exact_worker')),
                               ('verify_private.py',('held_receiver_ram','admission_census'))]:
            for name in names:
                with self.subTest(filename=filename,name=name):
                    self.assertEqual(ast.dump(function(HERE/filename,name)),ast.dump(function(donor/filename,name)))
        self.assertEqual(LAUNCH['PHYSICAL'],{*range(42,48),*range(106,112)})

    def test_held_ram_is_charged_without_double_counting_known_live_receivers(self):
        rows={'live':{'active':True,'application_ram_bytes':8<<30},
              'held':{'active':False,'application_ram_bytes':18<<30}}
        fake={'receivers':lambda:rows}
        with patch.object(runpy,'run_path',return_value=fake):
            for owners,expected in [({},26<<30),({'live':{}},18<<30),({'held':{}},26<<30)]:
                with self.subTest(owners=owners):
                    result,charged=LAUNCH['held_receiver_ram'](owners)
                    self.assertEqual(result,rows);self.assertEqual(charged,expected)

    def test_verifier_unit_templates_are_bounded_and_exact(self):
        p=runpy.run_path(str(HERE/'prepare_verification.py'))
        units=p['render']('a'*64)
        self.assertEqual(set(units),{p['DISPATCH'],p['COLLECT']})
        for text in units.values():
            for line in ('AllowedCPUs=47','MemoryMax=1G','MemorySwapMax=0','RuntimeMaxSec=180','PrivateNetwork=yes','Restart=no'):
                self.assertIn(line,text)
        self.assertIn('dispatch '+'a'*64,units[p['DISPATCH']])
        for digest in ('', 'a'*63, 'A'*64, 'z'*64):
            with self.subTest(digest=digest),self.assertRaises(ValueError):p['render'](digest)

if __name__=='__main__': unittest.main()
