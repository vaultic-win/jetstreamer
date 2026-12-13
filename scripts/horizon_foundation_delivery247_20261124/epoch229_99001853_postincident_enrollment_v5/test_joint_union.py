"""Test the independent V5 failure and active V5b lineage."""
from copy import deepcopy
from pathlib import Path
import json
import os
import runpy
import stat
import unittest

HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'joint_union.py'))
J,Q=M['J'],M['Q']


def read(item):
    p=Path(item['path'])
    st=p.lstat()
    assert p==p.resolve() and stat.S_ISREG(st.st_mode) and st.st_uid==0
    assert st.st_nlink==1 and not st.st_mode&0o222 and 0<st.st_size<=32<<20
    assert p.suffix=='.json'
    b=p.read_bytes()
    assert p.lstat()==st and Q['sha'](b)==item['sha256']
    return json.loads(b)


class Repair(unittest.TestCase):
    def test_four_inputs(self):
        source,overlay=J['render'](Q['PREFLIGHT']['sha256'])
        fixed,tag=M['repaired'](source,overlay)
        self.assertEqual({n for n in source if source[n]!=fixed[n]},set(Q['REPAIRS']))
        self.assertEqual(len(Q['REPAIRS']),4)
        for key,row in Q['REPAIRS'].items():
            self.assertEqual(Q['sha'](fixed[key].encode()),row['compiled_sha256'])
            self.assertEqual(tag['paths'][key],row)
            with self.assertRaises(AssertionError):
                M['repaired'](dict(source,**{key:source[key]+' '}),overlay)


@unittest.skipUnless(os.environ.get('RUN_AUTHORIZED_METADATA')=='1','sealed historical metadata only')
class History(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        prior,_,cls.policy=Q['previous'](Q['QUAL227'],read)
        cls.original=Q['failed_attempt'](read)
        builds={k:read(prior[k]) for k in Q['ROLES']}
        cls.maps,cls.overlay=M['extend_maps'](builds,Q['PREFLIGHT']['sha256'])
        cls.proof=M['public_inputs'](cls.maps,cls.overlay,cls.policy,Q['BASE_REV'],Q['PRIVATE_REV'],Q['RESTORED_REV'])

    def test_all_roles(self):
        Q['control_union'](self.proof,self.overlay,self.policy,read)
        for role,rows in self.maps.items():
            prev=self.original['roles'][role]
            old=Q['merge'](prev['compiled_depfiles'])
            new=Q['merge'](rows)
            self.assertEqual(set(old),set(new))
            self.assertEqual({k for k in old if old[k]!=new[k]},set() if role=='collector' else set(Q['REPAIRS']))
            self.assertEqual(prev['required_tests'],[[k['name'],k['ignored']] for k in self.overlay['selectors'][role]])

    def test_failed_attempt(self):
        for key,value in (('invocation_id','f'*32),('physically_drained',False),('output_empty',False),('tests',[])):
            def altered(item):
                x=read(item)
                if item==Q['FAILURE']:
                    x[key]=value
                return x
            with self.assertRaises(AssertionError):
                Q['failed_attempt'](altered)

    def test_no_substitution(self):
        for part,keys in [('supplemental_published',Q['SUPPLEMENTAL']),
                          ('aliases',Q['REPAIRS']),('failed_attempt',('path','sha256')),
                          ('published',[v['compiled_copy'] for v in Q['REPAIRS'].values()])]:
            for key in keys:
                changed=deepcopy(self.proof)
                changed[part][key]='f'*64
                with self.assertRaises(AssertionError):
                    Q['control_union'](changed,self.overlay,self.policy,read)
