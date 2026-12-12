"""Check the successor enrollment using genuine closed evidence without admitting work."""
from pathlib import Path
import ast
import json
import re
import runpy
import unittest

HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'controls.py'))
class Successor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if (HERE/'launch.py').is_file():
            paths=[C['N']/'foundation_roster.rs',C['N']/'foundation_roster/focused.rs',C['C']/'main.rs',C['C']/'terminal/hourly.rs',C['C']/'terminal/hourly264_114149276.rs',C['F']]
            cls.files={p:(C['TREE']/p).read_text() for p in paths}
            cls.files.update({p:p.read_text() for p in HERE.glob('*.py')})
        else:
            cls.files=C['enroll']({})
        cls.find=staticmethod(lambda name:next(v for p,v in cls.files.items() if p.name==name))
    def test_historical_routes_remain(self):
        for name in ('foundation_roster.rs','focused.rs','hourly.rs','focused_foundation.rs','main.rs'):
            new=self.find(name)
            for n in ('114141852','114149276'):
                self.assertIn(n,new)
        for name in ('launch.py','disk_startup.py','seal_dispatch.py','verify_private.py','prepare_verification.py'):
            ast.parse(self.find(name))
    def test_counts_do_not_rewrite_unrelated_paths(self):
        path = "/var/lib/jetstreamer/horizon229-98947168-scratch96-guard-v1/guard"
        self.assertEqual(C["substitutions"](f"716 {path}", {"716":"1040"}), f"1040 {path}")
        self.assertIn(f'GUARD = "{path}"', self.find("disk_startup.py"))

    def test_matches_acceptance_and_placement(self):
        actor=self.find('launch.py')
        self.assertIn('114141852-retained-disk-v1/terminal.json',actor)
        self.assertIn('114135306-frozen-bank-dec10-v1.service',actor)
        self.assertIn('CPUAffinity="0-5"',actor)
        self.assertIn('CPUAffinity=7',actor)
        self.assertIn(C['sha'](HERE/'account_controller.py'),actor)
        self.assertIn(C['sha'](HERE/'account_controller.py'),self.find('verify_private.py'))
        self.assertIn('control_memory()',self.find('foundation_roster.rs'))
    def test_raw_seams_and_output_coverage(self):
        state=json.loads((C['OLD_STATE']/'terminal.json').read_bytes())
        checkpoint=state['private_output']['terminal_checkpoint']
        hourly=self.find('hourly.rs')
        for k in ('slot','bank_hash','accounts_hash','next_write_version','write_count','last_blockhash','capitalization','transaction_count','tick_height'):
            self.assertIn(str(checkpoint[k]),hourly)
        body=self.find('hourly264_114149276.rs')
        self.assertIn('successor.intermediate.len() == 2',body)
        self.assertIn('successor.intermediate[0] == prior.intermediate[0]',body)
        for item in ('183_010_474_163','"raw_write_translation"] == false','"positions":20740','"positions":13316','"positions":7424','&& before.versions.next_raw == after.versions.next_raw','changed during overlap'):
            self.assertIn(item,body)
    def test_namespace_and_source(self):
        f=runpy.run_path(str(C['NS']/'fixture.py'))
        p=json.loads((C['NS']/'prospective-inputs.json').read_bytes())
        src=f['retained_source'](p)
        self.assertEqual(src['full'],dict(positions=20740,blocks=19700,skips=1040,indexed_bytes=22880728035))
        self.assertEqual(src['closure_binding']['sha256'],C['sha'](src['closure_binding']['path']))
        self.assertEqual(src['overlap']['positions'],13316)
        self.assertEqual(src['new']['positions'],7424)
        for key in ('source_acceptance','predecessor_terminal','previous_profile','predecessor_full_poh_drain'):
            with self.subTest(key=key):
                wrong=dict(p);wrong[key]=p['node']
                with self.assertRaises((AssertionError,KeyError,ValueError)):
                    f['retained_source'](wrong)
if __name__=='__main__':
    unittest.main()
