"""Sealed historical metadata, projected E212 sources and synthetic mutations only."""
import ast
import copy
import hashlib
import json
import runpy
import subprocess
import unittest
from pathlib import Path

HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/'prepare.py'))
T=runpy.run_path(str(HERE.parent/'check_placement_212/test_source.py'))
F=R['F']
A=R['A']


def fixture():
    inputs=T['fixture']()
    inputs[-1]['minimum_report_version']=1001
    report=inputs[-1]['accepted_report']
    report['path']=report['path'].replace('v1000/', 'v1001/')
    return inputs


class Retry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows={n:F['read'](n) for n in F['PINS']}
        cls.build,cls.prior,cls.old=R['previous']()
        cls.pair=fixture()
        cls.a=cls.pair[-1]
        cls.out=R['package'](cls.old,cls.a)

    def test_actual_failed_chain(self):
        rows=self.rows
        self.assertEqual(F['validate'](rows),F['evidence']())
        self.assertEqual(len(rows),15)
        self.assertEqual(rows['failure']['invocation_id'],'d3c669cf9cd04a60855e04287dd84b8c')
        self.assertEqual(rows['build']['artifact'], R['P']['A']['ARTIFACT'])
        self.assertEqual(rows['capture']['failed_slot'],98989676)
        self.assertEqual(rows['terminal']['producer_drained'],True)
        for key,digest in [('failure','1f0a40f654ba232025f8afc5edd1e850e1fd752038e2c5d3df0d57113fbe97a6'),
                           ('capture','b4f7f36742791fe1e75559c24bbb9e4daf76af8327f4184d3019403fe6c6e0b2')]:
            self.assertEqual(F['ref'](key)['sha256'],digest)

    def test_false_drain_and_evidence_rejected(self):
        for path,value in [('failure/drained',False),('failure/proof_accepted',True),('failure/publication_authorized',True),
                           ('failure/final/ControlGroup','busy'),('failure/final/MainPID','1'),('failure/bytes_retired',1),
                           ('failure/admission',{}),('admission/fit/cpus',[0,1]),('admission/acceptance',{}),('plan/admission',{}),
                           ('launch/owner/InvocationID','f'*32),('launch/owner/MainPID','4'),('stderr',b''),('stdout',b'{}'),
                           ('release/launch',{}),('journal',[]),('waiter',[]),('capture/verification_launched',True),
                           ('capture/dispatcher/Job','job'),('terminal/producer_drained',False),('terminal/guard_drained',False),
                           ('terminal/guard/ControlPID','1'),('terminal/timer/ActiveState','active'),('exit/producer_pid',1)]:
            rows=copy.deepcopy(self.rows)
            obj=rows
            for k in path.split('/')[:-1]: obj=obj[k]
            obj[path.split('/')[-1]]=value
            with self.subTest(path=path),self.assertRaises(AssertionError):F['validate'](rows)

    def test_reproduces_full_source_without_scanner_exceptions(self):
        self.assertEqual(len(self.out),15)
        for n,src in self.out.items():
            if n.endswith('.py'):
                ast.parse(src,filename=n)
                continue
            undo=src.replace(str(R['K']),str(R['OLD'])).replace(R['NEW_UNIT'],R['OLD_UNIT'])
            self.assertEqual(undo,self.old[n])
            subprocess.run(['/home/ubuntu/.cargo/bin/rustfmt','--edition','2024','--emit','stdout','--config','skip_children=true'],
                           check=True,input=src.encode(),capture_output=True)
        scan=self.out['scan.rs']
        self.assertEqual(scan.count(R['NEW_UNIT']),1)
        self.assertIn('[RUN, STATE].iter().chain(ORIGINAL_UNITS.iter())',scan)
        self.assertIn('process command references original {}',scan)
        self.assertNotIn('3070544',scan)
        self.assertEqual(self.out['actor.py'],self.old['actor.py'])
        self.assertIn('assert snapshot is census and witness is None',self.out['fit.py'])
        self.assertIn("admission['cpus'] == [20, 21]",self.out['placement.py'])

    def test_all_vectors_are_preserved(self):
        commands=R['recipe'](self.out,self.prior,self.a,T['receipt'])
        self.assertEqual(len(commands['commands']),21)
        self.assertEqual(sum('--ignored' in row for row in commands['commands']),3)
        self.assertEqual(len(commands['dependencies']),6)
        for part in ('admit.py','fit.py','common.py'):
            normalized=self.out[part].replace(' ','')
            self.assertNotIn('20-21',normalized)
            self.assertNotIn('[84,85]',normalized)
        self.assertEqual(self.out['admit.py'].count('0-1'),3)
        self.assertIn('[64, 65]',self.out['fit.py'])

    def test_report_floor_and_real_control_projection(self):
        rows,builds,prior,old,gate,a=self.pair
        A['packet_fields'](rows,a['revision'])
        A['retained_pair'](rows,builds,prior,old,gate)
        A['validate'](a)
        for n in ('qualified_release.py','placement.py'):
            self.assertIn('int(match[1]) >= 1001',self.out[n])
        for k in ('v999','v1000'):
            bad=copy.deepcopy(a)
            bad['accepted_report']['path']=a['accepted_report']['path'].replace('v1001',k)
            with self.assertRaises(AssertionError):R['package'](self.old,bad)
        for k,v in [('minimum_report_version',1000),('source_maps',{}),('release',A['OLD']['RELEASE']),
                    ('registry',A['OLD']['REGISTRY']),('acceptances',A['OLD']['ACCEPTED'])]:
            with self.assertRaises(AssertionError):R['package'](self.old,a|{k:v})
        self.assertEqual(self.out,R['package'](self.old,json.loads(json.dumps(a,sort_keys=True))))

    def test_review_template_requires_manual_judgement(self):
        m=runpy.run_path(str(HERE/'inspect264.py'))
        names=('report','owner_checks','prior-owners','lineage','retry_source','activation')
        t=m['template']({'selected_temporary_shards':[dict(shard=i,acceptance={}) for i in range(4)]},
            {'native_release':self.a['release']},{k:{'path':k,'sha256':'synthetic'} for k in names},110,100)
        self.assertIsNone(t['owner_invocations'])
        self.assertTrue(all(v['unresolved'] and v['conclusion'] is None for v in t['inventory'].values()))
        with self.assertRaises(AssertionError):m['validate'](t,t,120)

    def test_protected_sources(self):
        for n,digest in R['source_paths'](self.prior).items():
            self.assertEqual(hashlib.sha256((R['TREE']/n).read_bytes()).hexdigest(),digest,n)


if __name__ == '__main__':unittest.main()
