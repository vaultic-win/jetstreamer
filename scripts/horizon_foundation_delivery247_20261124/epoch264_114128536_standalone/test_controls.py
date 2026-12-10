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

    def test_cold_cursor_must_not_be_normalized_to_retained(self):
        def change(d): d['result']['checkpoint']['next_write_version']=d['result']['reference']['next_write_version']
        with self.assertRaises(AssertionError): self.turnover(change)

    def test_bank_must_be_drained(self):
        with self.assertRaises(AssertionError): self.turnover(lambda d:d.update(producer_drained=False))

    def test_bank_must_not_have_replayed(self):
        with self.assertRaises(AssertionError): self.turnover(lambda d:d['result'].update(replay_entries_processed=1))

    def test_verifier_pins_actual_terminal_and_counts(self):
        v=runpy.run_path(str(HERE/'verify_private.py'))
        source=json.loads(Path(v['PREP']).read_bytes())
        self.assertEqual((v['BOOT'],v['FIRST'],v['END']),(114121424,114121425,114128536))
        self.assertEqual((source['positions'],source['finalized_blocks'],source['skipped_slots']),(7112,6700,412))
        self.assertEqual(source['edges'][str(v['FIRST'])]['previousBlockhash'],v['ANCHOR'])
        self.assertEqual(source['edges'][str(v['END'])]['blockhash'],v['LAST_HASH'])
        self.assertEqual(source['input_metadata']['terminal']['accounts_hash'],v['ACCOUNTS'])
        self.assertEqual(v['BANK_SHA'],self.profile['bootstrap_bank_witness']['sha256'])
        self.assertEqual(v['PRIOR_SHA'],self.profile['predecessor_terminal']['sha256'])

if __name__=='__main__': unittest.main()
