"""Offline rendering regressions; no observation, admission or compiler invocation."""
import ast
import copy
import hashlib
import json
from pathlib import Path
import re
import runpy
import subprocess
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
R = runpy.run_path(str(HERE/'render.py'))
ROOT = HERE.parents[3]
SOURCE = R['C']['CHECK']['SOURCE']
V = R['V']


def read(reference):
    path = Path(reference['path'])
    data = path.read_bytes()
    assert hashlib.sha256(data).hexdigest() == reference['sha256']
    return json.loads(data)


class RouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.stage = Path(cls.temp.name)
        cls.source = json.loads(SOURCE.read_bytes())
        cls.p = json.loads((V/'horizon229-98994104-retained-namespace-dec12-v1/runtime-proposal.json').read_bytes())
        cls.old = json.loads((ROOT/R['OLD']/'prepared/profile.json').read_text())
        cls.p['fixture_retirement'] = dict(path='/test/unrun-retirement',sha256='6'*64)
        cls.p['exact_disk_namespace_fixture'] = dict(path='/test/unrun-fixture',sha256='4'*64)
        cls.q = dict(profile=dict(path=str(R['STATE']/'profile.json'),sha256='a'*64),
                     fixture_output=dict(path='/test/unrun-result',sha256='b'*64))
        inputs = dict(preflight=dict(sha256='c'*64), assets=[dict(sha256='e'*64)])
        (cls.stage/'profile.json').write_text(json.dumps(cls.p))
        (cls.stage/'preflight.json').write_text(json.dumps(cls.q))
        (cls.stage/'disk_startup.py').write_bytes(R['C']['startup']('a'*64))
        cls.f = R['render'](ROOT,cls.stage,cls.p,cls.q,inputs,read(cls.p['compiler_drain']),cls.source)
        cls.rows = cls.f.rows
        cls.new = R['NEW']

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_all_source_parses(self):
        for path, text in self.rows.items():
            if path.suffix == '.py':
                ast.parse(text,filename=str(path))
            elif path.suffix == '.rs':
                subprocess.run(['rustfmt','--emit','stdout','--edition','2024','--config','skip_children=true'],input=text,
                               text=True,stdout=subprocess.DEVNULL,check=True)

    def test_accepted_receipts_and_causal_inputs(self):
        closed = self.source['closed_predecessor']
        scope = {'focused_229_quote':dict(predecessor_terminal=closed['terminal'],predecessor_poh_drain=closed['drain'])}
        ns = {'__file__':'/test/launch.py','__name__':'offline_test'}
        exec(compile(self.rows[self.new/'launch.py'],'/test/launch.py','exec'),ns)
        def reference(p):
            return dict(path=str(p),sha256=hashlib.sha256(Path(p).read_bytes()).hexdigest())
        ops=dict(bound=read,reference=reference,drained=lambda unit:None,props=lambda unit,fields:dict(ActiveState='inactive',Job=''))
        self.assertEqual(ns['require_turnover'](ops,scope),(closed['terminal'],closed['drain']))
        for key in ('predecessor_terminal','predecessor_poh_drain'):
            bad=copy.deepcopy(scope)
            bad['focused_229_quote'][key]['sha256']='f'*64
            with self.assertRaises(AssertionError):
                ns['require_turnover'](ops,bad)
        for k in ('second_causal_discriminator','third_causal_discriminator','fourth_causal_discriminator',
                  'bootstrap_bank_witness','bootstrap_custody'):
            self.assertEqual(self.p[k],self.old[k])
        seen=[]
        for ref in self.p['finalized_census_segments']:
            c=read(ref)
            slots=[]
            for r in c['ranges']:
                p=r['response']
                self.assertEqual(self.source['metadata_refs'][p['path']],p['sha256'])
                slots.extend(read(p)['result'])
            self.assertEqual(slots,sorted(set(slots)))
            self.assertEqual(len(slots),c['produced'])
            seen.append((c['positions'],len(slots),c['skipped']))
        self.assertEqual(seen,[(7741,7200,541),(7895,7300,595)])

    def test_route_selectors_and_registry(self):
        f=self.rows
        selectors=json.loads(f[self.new/'prepared/control-selectors.json'])
        rust='\n'.join(val for path,val in f.items() if path.suffix=='.rs')
        for kind in ('native','collector','fleet'):
            for row in selectors[kind]:
                name=row['selector'].split('::')[-1]
                funcs=list(re.finditer(r'fn '+re.escape(name)+r'\s*\(',rust))
                self.assertTrue(funcs,name)
                for func in funcs:
                    start=rust.rfind('#[test]',0,func.start())
                    self.assertEqual('#[ignore' in rust[start:func.start()],row['ignored'],name)
        r=R['G']
        self.assertIn('intermediate: &[(98_986_209, "historical checkpoint slot=98986209', f[r['H']/'hourly.rs'])
        self.assertIn('strict229_prefix::active(n)?',f[r['N'].with_suffix('.rs')])
        self.assertIn('retained229_98994104::preflight()',f[r['N']/'focused.rs'])
        self.assertIn('mod causal229_retained_poh;', f[r['H'].with_suffix('.rs')])
        self.assertIn('compare-retained229-98994104-strict-prefix',f[r['H'].parent/'main.rs'])
        self.assertIn('epoch229_98994104_retained/verify_private.py', f[r['N']/'verification_handoff.rs'])
        self.assertIn('EPOCH229_98986209_FOURTH_CAUSAL_DISK', f[r['H']/'hourly.rs'])
        self.assertIn('FOURTH_CAUSAL_DISK_229', f[r['N']/'focused.rs'])
        self.assertIn('FOURTH_CAUSAL_98986209_229_UNIT',f[r['F']])

    def test_compiler_kit_transformations(self):
        k=runpy.run_path(str(HERE/'prepare_kits.py'))
        selector=json.loads(self.rows[self.new/'prepared/control-selectors.json'])
        fleet=k['ADMITTER']
        aa=json.loads(k['load'](fleet/'deployment-seal-receipt.json',k['PINS']['fleet'][2]))
        admission=k['member'](fleet,aa,'admit.py').decode()
        for kind,(group,digest,sealsha) in k['PINS'].items():
            donor=V/f'horizon212-264-266-{group}-{kind}-build-dec12-v1'
            seal=json.loads(k['load'](donor/'deployment-seal-receipt.json',sealsha))
            k['load'](donor/'accepted-build.json',digest)
            tests=[dict(name=r['selector'],ignored=r['ignored']) for r in selector[kind]]
            script=k['build_text'](k['member'](donor,seal,'build.py').decode(),kind,tests,['/test/example'])
            ast.parse(script)
            self.assertTrue(all(r['name'] in script for r in tests))
            kit=V/k['GENERATION'].format(kind)
            unit,script=k['admit_text'](admission,kit,kind,'a'*40)
            namespace={'__name__':'static_kit'}
            exec(compile(script,'/test/admit.py','exec'),namespace)
            self.assertEqual((namespace['KIT'],namespace['UNIT'],namespace['CPUS']),(kit,unit,{38,39}))
            self.assertEqual(namespace['RELEASE'],V/k['GENERATION'].format('native')/'native-roster-release.json' if kind=='fleet' else k['RELEASE'])
            self.assertEqual(k['fn'](script,'live'),k['fn'](admission,'live'))

    def test_stage_rejects_wrong_digest_or_symlink(self):
        h=runpy.run_path(str(HERE/'stage_deployment.py'))
        p=self.stage/'staging-test'
        digest=h['freeze'](p,b'example')
        self.assertEqual(h['checked'](p,digest),b'example')
        with self.assertRaises(AssertionError):h['checked'](p,'f'*64)
        link=self.stage/'alias'
        link.symlink_to(p)
        with self.assertRaises(AssertionError):h['checked'](link,digest)

    def test_raw_and_normalized_strict_prefix_bounds(self):
        t=self.rows[R['G']['H']/'hourly229_98994104_retained.rs']
        for required in ('capture_bound_hourly_overlap(next, prior','before.range == (FIRST..SEAM + 1)',
                         'exact_checkpoint(','raw_bounds(','normalized::compare(','publication_authorized'):
            self.assertIn(required,t)

if __name__=='__main__':
    unittest.main()
