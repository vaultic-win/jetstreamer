"""Read-only source and prior receipt tests. Never execute a service, compiler, or resource check."""
import ast
import copy
from pathlib import Path
import json
import runpy
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'launch.py'))
Q=M['Q']
R=json.loads((HERE/'recipe.json').read_bytes())
GET=lambda p:json.loads((HERE/p).read_bytes())


class Qualification(unittest.TestCase):
    def test_receipt_and_vector_regressions(self):
        # Retained file-operation simulations are deliberately not invoked here.
        for file,cls,methods in (
            ('test_metadata.py','Contract',('test_actual_command_and_overlay_contract',
             'test_command_mutations_fail','test_overlay_rejects_dependency_drift',
             'test_observation_window_requires_full_build_and_custody_allowance')),
            ('test_artifact_custody.py','ArtifactCustody',('test_receipt_accepts_honest_distinct_companion',
             'test_receipt_rejects_missing_or_mutated_stdio_binding'))):
            case=runpy.run_path(str(HERE/file))[cls]()
            for method in methods:
                with self.subTest(method=method):
                    getattr(case,method)()

    def test_recipe_matches_actual_predecessor_and_staged_candidate(self):
        donor=Q['bound'](M['DONOR'])
        old=Q['bound'](donor['receipt'])
        self.assertEqual(donor['worker']['sha256'],M['OLD_WORKER'])
        self.assertTrue(set(old['native_test_selectors'])<set(R['test_selectors']))
        self.assertEqual(len(set(R['test_selectors'])-set(old['native_test_selectors'])),5)
        old_cmds=[r['argv'] for r in old['command_results']]
        new_cmds=[a for a in R['argv'] if a[1]=='build' or a[-4] in old['native_test_selectors']]
        self.assertEqual([[arg.replace('window-98994104-bank98989414','window-98994104-bank98989675')
                           for arg in cmd] for cmd in old_cmds],new_cmds)
        spec=runpy.run_path(str(HERE.parent/'epoch229_98989676_candidate/prepare.py'))
        wr,_=spec['recipe_inputs']()
        for k in ('argv','test_selectors','toolchain','command_scopes','environment','artifact_contract','dependency_test_overlay'):
            self.assertEqual(wr[k],R[k])
        self.assertEqual([s['file'] for s in GET('worker-sources.json')],[s['file'] for s in spec['ledgers']()[0]])
        self.assertEqual(len(GET('worker-sources.json')),291)

    def test_preserved_source_bridge(self):
        items=Q['bridge']()
        self.assertEqual(len(items),9)
        for p,r in items.items():
            self.assertEqual(r['published'],Q['REL']+'/candidate-bytes/'+p+'.blob')
            self.assertEqual(Q['sha']((Q['REPO']/r['published']).read_bytes()),r['compiled'])
            self.assertNotEqual(r['original'],r['compiled'])
        Q['blobs'](Q['SOURCE'],{p:r['compiled'] for p,r in items.items()})
        Q['blobs'](Q['BASE'],{p:r['original'] for p,r in items.items()})
        Q['blobs'](Q['SOURCE'],{r['file']:r['sha256'] for r in GET('worker-sources.json')})
        Q['blobs'](Q['git']('rev-parse','origin/account-updates').decode().strip(),{p:r['original'] for p,r in items.items()})

    def test_actual_build_metadata_only(self):
        # Static fixture. Skip only executable opens and actual live PID 1 verification.
        original=Q['file']
        def metadata_only(r):
            path=Path(r['path'])
            if path.parent.name=='output' and path.suffix!='.json':
                return path
            return original(r)
        calls=[]
        with patch.dict(Q['controls'].__globals__,file=metadata_only):
            tip=Q['git']('rev-parse','origin/account-updates').decode().strip()
            proof,release=Q['controls'](tip,success=lambda *args:calls.append(args))
        self.assertEqual(proof['checked_prior_inputs'],823)
        self.assertEqual(release['build'],Q['ACCEPTED']['native'])
        self.assertEqual(len(calls),3)

    def test_recent_report_rejects_wrong_pair_and_timing(self):
        ref=dict(path=str(Q['DIAGNOSTICS']/'horizon-foundation-seven-lane-v1001/completion.json'),
                 sha256='9ab3c3eeb254b85ea39a7664cb27b905ffe03f2a01bae361fed0ce71c1cfc9f2')
        c=Q['bound'](ref)
        obs=Q['bound'](c['observer'])
        fleet=Q['bound'](c['fleet'])
        def verify(c,obs,fleet):
            return Q['report_fields'](ref,c,obs,fleet,Q['ACCEPTED'],2e9)
        self.assertEqual(verify(c,obs,fleet),'2026-12-12T13:48:24Z')
        for fn in (lambda c,o,f:c['controls'].pop('fleet'),
                   lambda c,o,f:c['controls']['native'].update(sha256='0'*64),
                   lambda c,o,f:c['controls']['fleet'].update(path='/tmp/foreign'),
                   lambda c,o,f:f.update(last_epoch=299),
                   lambda c,o,f:f.update(observer_sha256='a'*64),
                   lambda c,o,f:o['cadence'].update(observation_reason='event'),
                   lambda c,o,f:o['cadence'].update(minimum_interval_seconds=3600),
                   lambda c,o,f:o['cadence'].update(next_routine_observation_not_before_utc='2026-12-12T14:48:24Z')):
            args=copy.deepcopy((c,obs,fleet))
            fn(*args)
            with self.assertRaises(AssertionError):
                verify(*args)

    def test_delivery_is_an_exact_overlay_only(self):
        for k in ('native','fleet'):
            old=Q['bound'](Q['ACCEPTED'][k])
            module,actor='b'*64,'c'*64
            def upgrade(d):
                return d|{Q['MODULE']:module,Q['ACTOR']:actor} if Q['MODULE'] in d else d
            current=copy.deepcopy(old)
            current['source_hashes']=upgrade(current['source_hashes'])
            current['per_depfile_source_hashes']={p:upgrade(d) for p,d in current['per_depfile_source_hashes'].items()}
            if k=='native':
                for name in Q['ADDITIONAL']:
                    current['additional_exact_tests'][name]=f'running 1 test\ntest {name} ... ok\ntest result: ok. 1 passed; 0 failed; 0 ignored;'
            Q['upgraded'](k,old,current,module,actor)
            for fn in (lambda b:b['additional_exact_tests'].popitem(),
                       lambda b:b['source_hashes'].update(foreign='d'*64),
                       lambda b:b['source_hashes'].pop(Q['ACTOR']),
                       lambda b:b['per_depfile_source_hashes'].popitem(),
                       lambda b:b['source_hashes'].update({Q['MODULE']:'e'*64})):
                mutated=copy.deepcopy(current)
                fn(mutated)
                with self.assertRaises(AssertionError):
                    Q['upgraded'](k,old,mutated,module,actor)

    def test_static_placement_and_parser(self):
        for path in HERE.glob('*.py'):
            ast.parse(path.read_bytes())
        self.assertEqual(M['REPO'],HERE.parents[2])
        self.assertEqual(M['REV'],R['commit'])
        self.assertEqual(R['proposal']['logical_cpu_ids'],[0,1,2,3])
        self.assertEqual(R['proposal']['physical_siblings'],[64,65,66,67])
        self.assertTrue(all(cmd[cmd.index('--jobs')+1]=='2' for cmd in R['argv']))
        text=(HERE/'launch.py').read_text()
        for setting in ('AllowedCPUs=0-3','CPUAffinity=0-3','RuntimeMaxSec=1440','MemorySwapMax=0','MemoryMax=24G'):
            self.assertIn(setting,text)
        self.assertEqual(R['locked_cache']['registry_archives'],300)
        self.assertEqual(Q['ref'](Path('/var/lib/jetstreamer/horizon227-checkpoint-98257605-retained-fixture-tools-v1/fit.py'))['sha256'],
            'e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8')
        self.assertEqual(Q['ref'](Path(Q['RELEASE']['path']).with_name('account_controller.py'))['sha256'],
            '2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994')


if __name__=='__main__':
    unittest.main()
