"""Pure registry composition and optional hash-pinned historical metadata checks."""
from pathlib import Path
import ast
import copy
import json
import os
import runpy
import subprocess
import unittest

HERE=Path(__file__).resolve().parent
F=runpy.run_path(str(HERE/'preflight.py'))
R=runpy.run_path(str(HERE/'render.py'))
D=R['D']
K=R['K']
M=F['M']
N=R['N']
C=F['C']
PIN='65fb085f2bc9eae936fa420fc0b9d6be322392e548bdc3c151d4de870bc64e2f'
ACCEPTED='3070b24df3896994e3b025f4e2f1d54ce5013264153fe8f16ea4794476431d42'
CLOSED='a6e5e4799d9797a3d2e75cf84ac77aa931ceaced751fa4635fa655863248ae7f'
BEFORE=C['ref']('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/256-delivery-recovery-dec13-v1/source-policy.json',
        '2bc6b2b4328fe5b0fe99d13a33030c6dd32d86606c5ee2b38c2fb4d59041c27f')


def model():
    # E256 receipts are genuine. Extend in memory to test the E227 layout only.
    # These dictionaries are not admissions or acceptance records.
    values,old=D['composed']()
    J=runpy.run_path(str(HERE.with_name('epoch229_after256_v1049')/'current256.py'))
    peers={row['source'] for row in D['generated']().values()}
    earlier=runpy.run_path(str(HERE.with_name('epoch227_98265248_combined_controls_v1')/'prepare_contract.py'))
    maps={}
    builds={}
    for role,pin in J['BUILDS'].items():
        oldbuild=M['bound'](pin)
        dep=K['DEPFILES'][role]
        rows={}
        for leaf,prior in oldbuild[dep].items():
            paths=prior.keys()|K['DEPS'][role][leaf]|(peers if leaf in (K['LIB'],'roster-tests.d') else set())
            rows[leaf]={p:R['sha'](values[p].encode()) if p in values else prior[p] for p in paths}
        maps[role]=rows
        tests=oldbuild['additional_exact_tests'].keys()|{t['name'] for t in old['selectors'][role]}
        builds[role]={dep:rows,'source_hashes':K['merge'](rows),'additional_exact_tests':{t:None for t in tests}}
    compiled,aliases,published=earlier['public_inputs'](maps,old,M['bound'](BEFORE))
    return builds,dict(schema='foundation-227-98265248-after256-joint-source-policy-v1',
                       compiled_unique=len(compiled),aliases=aliases,published=published)


class Overlay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source,cls.overlay=R['render'](PIN)
        cls.before,cls.old=D['composed']()

    def test_only_exact_registry_paths_change(self):
        self.assertEqual(self.source.keys()-self.before.keys(),R['ADDED'])
        self.assertEqual({p for p,b in self.before.items() if b!=self.source[p]},R['CHANGED'])
        self.assertEqual(len(R['ADDED']),4)
        self.assertEqual(len(R['CHANGED']),7)
        for key,value in self.old['paths'].items():
            self.assertEqual(self.overlay['retained_aliases'][value['compiled_copy']],value['compiled_sha256'])
        for name,item in self.overlay['paths'].items():
            self.assertEqual(item['compiled_sha256'],R['sha'](self.source[name].encode()))

    def test_v7_and_retained_peers_and_delivery_unchanged(self):
        for item in D['generated']().values():
            self.assertEqual(item['actor'],self.source[item['source']].encode())
        for p in D['R']['EXTRA']:
            self.assertEqual(self.before[p],self.source[p])
        for role,items in self.old['selectors'].items():
            self.assertEqual(self.overlay['selectors'][role][:len(items)],items)
        self.assertFalse(self.overlay['production_admitted'])
        self.assertFalse(self.overlay['native_compiled'])

    def test_preflight_and_actor_are_separate(self):
        self.assertEqual({p for p,v in self.source.items() if PIN in v},{N['MODULE'],R['A']['FLEET']})
        self.assertIn(C['ADJACENT'],self.source[N['MODULE']])
        self.assertIn(C['PLAN'],self.source[N['MODULE']])
        self.assertIn(F['ACTOR']['sha256'],self.source[R['A']['FLEET']])
        self.assertEqual(json.loads(self.source[N['PROFILE']]),C['profile'](json.loads(self.source[N['PROFILE']])))
        for bad in ('','0'*64,'a'*63,'a'*65,'a'*63+'F'):
            with self.assertRaises(AssertionError):
                R['render'](bad)

    def test_rendered_source_parse_without_compilation(self):
        formatter='/home/ubuntu/.rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin/rustfmt'
        for p in R['ADDED']|R['CHANGED']:
            source=self.source[p]
            if p.endswith('.rs'):
                proc=subprocess.run([formatter,'--edition','2024','--config','skip_children=true','--emit','stdout'],
                      input=source.encode(),stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
                self.assertEqual(proc.returncode,0,(p,proc.stderr.decode()))
            if p.endswith('.py'):ast.parse(source)


@unittest.skipUnless(os.getenv('METADATA_V1051')=='1','requires authorized historical evidence')
class Prior(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.builds,cls.policy=model()
        cls.maps,cls.overlay=R['extend_maps'](cls.builds,PIN)

    def test_actual_v3_preflight(self):
        pre,current,*_=F['inputs'](ACCEPTED)
        self.assertEqual(F['receipt'](C['STATE']/'preflight.json',pre)['sha256'],PIN)
        self.assertEqual(current['physical_closure'],C['ref'](C['REHEARSAL']/'physical-closure.json',CLOSED))
        self.assertEqual(pre['terminal_metadata']['sha256'],F['FRESH']['sha256'])
        self.assertFalse(pre['replay_admitted'])
        self.assertFalse(pre['publication_authorized'])

    def test_rehearsal_cannot_be_substituted(self):
        def wrong(ref):
            value=M['bound'](ref)
            if ref['sha256']==ACCEPTED:value['previous_actor']=C['VIEW_VERIFIED']
            return value
        with self.assertRaises(AssertionError):F['inputs'](ACCEPTED,wrong)

    def test_earlier_940_and_published_sources(self):
        self.assertEqual([len(K['merge'](self.maps[r])) for r in R['roles']],[383,176,752])
        p=R['public_inputs'](self.maps,self.overlay,self.policy,'a'*40,'b'*40,'c'*40)
        self.assertEqual((p['compiled_unique'],len(p['published'])),(940,1054))
        self.assertTrue(self.policy['published'].items()<=p['published'].items())
        self.assertTrue(M['bound'](BEFORE)['published'].items()<=p['published'].items())
        self.assertFalse(p['admission_issued'])

    def test_earlier_registry_drift_is_rejected(self):
        bad=copy.deepcopy(self.builds)
        bad['native'][K['DEPFILES']['native']][K['LIB']][N['ROSTER']]='1'*64
        with self.assertRaises(AssertionError):R['extend_maps'](bad,PIN)
        bad=copy.deepcopy(self.policy)
        name=next(iter(self.overlay['retained_aliases']))
        bad['published'][name]='1'*64
        with self.assertRaises(AssertionError):R['public_inputs'](self.maps,self.overlay,bad,'a'*40,'b'*40,'c'*40)


if __name__=='__main__':unittest.main()
