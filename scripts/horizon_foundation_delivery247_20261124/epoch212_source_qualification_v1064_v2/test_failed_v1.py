"""Offline generation checks plus an optional seven-file E0618 metadata test."""
from copy import deepcopy
import json
import os
from pathlib import Path
import runpy
import unittest

HERE=Path(__file__).resolve().parent
T=runpy.run_path(str(HERE/'test_policy.py'))
TREE,E,H,M=(T[k] for k in ('TREE','E','H','M'))
V=E['FAIL']
SPEC=T['spec']()


class Generation(unittest.TestCase):
    def test_original_source_and_test_program_survive(self):
        rust=(TREE/E['RUST']).read_text()
        old=(TREE/V['RUST']).read_text()
        self.assertEqual(E['digest'](old.encode()),V['SOURCE'])
        self.assertEqual(E['digest'](rust.encode()),E['SOURCE_SHA'])
        self.assertEqual(old.splitlines()[3325].strip(),'let capture = bound;')
        self.assertEqual(old.splitlines()[3425].strip(),'let fresh = capture(&mut i, &basis, LAST, &retrieved, true)?;')
        self.assertNotIn('let capture =',rust)
        self.assertEqual(rust.count('self::capture(&mut i, &basis, LAST,'),2)
        self.assertIn('let joined = checked_join(&bound, &fresh)?;',rust)
        self.assertIn(E['FAILED_BUILD_V1']['sha256'],rust)
        start=rust.index('    #[test]\n    fn authenticated_capture_must_match_the_offline_capture(')
        end=rust.index('    #[test]',start+1)
        self.assertEqual(old.split('#[cfg(test)]')[-1],(rust[:start]+rust[end:]).split('#[cfg(test)]')[-1])

    def test_both_vectors_and_all_selectors(self):
        old=runpy.run_path(str(HERE.with_name('epoch212_source_qualification_v1063')/'compare.py'))
        before=old['recipes'](TREE,T['ALT'])['build']
        after=SPEC['recipes']['build']
        self.assertEqual(set(E['KITS'].values()).intersection(old['KITS'].values()),set())
        self.assertEqual(set(E['UNITS'].values()).intersection(old['UNITS'].values()),set())
        for mode in ('build','qualify'):
            self.assertEqual(str(E['KITS'][mode]),str(old['KITS'][mode]).replace('dec13-v1','dec13-v2'))
            self.assertEqual(E['UNITS'][mode],old['UNITS'][mode].replace('dec13-v1','dec13-v2'))
        for key in ('rustc','dependencies','basis','cwd','historical_scope','donor_recipe'):
            self.assertEqual(before[key],after[key])
        self.assertEqual(len(after['commands']),8)
        for prev,now in zip(before['commands'],after['commands'],strict=True):
            back=deepcopy(now)
            back['argv']=[arg.replace(E['RUST'],V['RUST']).replace(str(E['BUILD']),str(V['ROOT'])) for arg in now['argv']]
            if back['phase']=='tests':
                self.assertEqual((back['required_passed'],back['required_ignored']),(28,4))
                self.assertEqual(back['required_selectors'].pop(),'tests::authenticated_capture_must_match_the_offline_capture')
                back['required_passed']-=1
            self.assertEqual(prev,back)

    def test_render_without_staging(self):
        for mode in ('build','qualify'):
            x=T['spec'](mode)
            x.update(members={k:H['reference'](H['member'](k))['sha256'] for k in H['MEMBERS']},
                     report=T['pin']('/fixture-only'),capture=dict(rpc=E['RPC']))
            files,review=M['render'](x,Path('/fixture-only'))
            plan=json.loads(files['deployment-plan.json'])
            self.assertEqual(review['failed_build_v1'],V['FAILURE'])
            self.assertEqual(json.loads(files['sources.json'])['failed_build_v1'],V['FAILURE'])
            self.assertEqual(len(plan['members']),15)
            self.assertEqual(plan['destination'],str(E['KITS'][mode]))
            self.assertEqual({r['name'] for r in plan['members']},set(H['MEMBERS'])|{'sources.json'})
            for row in plan['members']:
                self.assertEqual(row['sha256'],E['digest'](files[row['name']]))
                self.assertEqual(row['mode'],0o444)


@unittest.skipUnless(os.environ.get('E212_APPROVED_V1_FAILURE')=='1','original V1 E0618 receipt and six named links only')
class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.drain,cls.docs=V['records'](E['stable'],E['identity'])

    def test_real_failure_and_refusals(self):
        for mode in ('build','qualify'):
            x=T['spec'](mode)
            E['failed_v1'](x)
            with self.assertRaises(AssertionError):
                E['failed_v1'](dict(x,failed_build_v1=E['PINS']['drain']))
        for key in ('accepted','production_replay','qualification','physically_drained','exit_code',
                    'unit','invocation_id','boot_id','admission','start','failure','failed_command','stderr','stdout'):
            data=deepcopy(self.drain)
            data[key]='wrong'
            with self.subTest(key=key),self.assertRaises(AssertionError):
                V['validate'](data,self.docs,SPEC['recipes'],E['RPC'],E['PINS'],E['EMPTY'],E['BUILD'])

    def test_semantic_mutations(self):
        for path in ('root/checks/0/cgroup_absent','root/checks/1/scan/consumers','root/checks/1/namespace/inode',
                     'root/checks/0/properties/MainPID','root/pid1/0/EXIT_STATUS','root/pid1/1/UNIT_RESULT',
                     'root/pid1/1/INVOCATION_ID','root/pid1/0/_PID','admission/report/sha256','admission/published',
                     'admission/fit/e229/state','admission/gcs','admission/prior_comparison','start/admission',
                     'start/start_ticks','start/owner/MainPID','failure/exit','failure/launch','failed_command/admission',
                     'failed_command/command/phase','failed_command/command/exit_code','failed_command/command/argv/1',
                     'failed_command/command/stdout','failed_command/rpc','stderr','stdout',
                     'recipes/build/commands/0/argv/0','recipes/build/commands/0/argv/-1'):
            data=deepcopy(dict(self.docs,root=self.drain,recipes=SPEC['recipes']))
            node=data
            keys=path.split('/')
            for key in keys[:-1]:
                node=node[int(key) if isinstance(node,list) else key]
            node[int(keys[-1]) if isinstance(node,list) else keys[-1]]='wrong'
            with self.subTest(path=path),self.assertRaises(AssertionError):
                V['validate'](data.pop('root'),data,data.pop('recipes'),E['RPC'],E['PINS'],E['EMPTY'],E['BUILD'])


if __name__=='__main__':
    unittest.main()
