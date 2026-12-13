"""Offline, bounded tests against E264 compiler metadata and committed source."""
import ast
import copy
import json
from pathlib import Path
import runpy
import unittest

HERE=Path(__file__).resolve().parent
O=runpy.run_path(str(HERE/'operators.py'))
K=O['K']
read=K['C']['bound']
BASE,PRIVATE,RESTORED=O['REVISIONS']


class Membership(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v1,cls.old,cls.sealed=K['prior']()
        cls.plan=read(O['PRIOR'])
        cls.orig={k:read(v) for k,v in cls.plan['accepted_controls'].items()}
        cls.values,cls.review=O['generate'](BASE,PRIVATE,RESTORED,RESTORED,O['PRIOR'])
        cls.prepared=json.loads(cls.values['prepared-kits.json'])
        cls.contract=json.loads(cls.values['contract.json'])

    def test_verified_receipt_and_unchanged_collector(self):
        self.assertEqual(self.contract['prior_plan'],O['PRIOR'])
        self.assertEqual(self.contract['history'],self.plan['control_drains'])
        self.assertEqual(self.contract['history']['collector']['acceptance']['sha256'],
            '6f773fc0a7d934ae7f93a3dd0dcd1bea1dbaad13617c3594146dcb6288e23a35')
        self.assertEqual(set(self.prepared),{'native','fleet'})
        self.assertEqual(self.review['prepared']['sha256'],
            '41a9c3e9635680e4ad1d41d4a954d4e5b8c60db63118e7f9d7893dec55a211b0')
        self.assertFalse(self.review['compiler_started'])
        for key,bad in [('control_drains',{}),('native_release',K['RELEASE']),('source_revision',PRIVATE),
                        ('replay_admitted',True),('publication_authorized',True)]:
            with self.assertRaises(AssertionError):
                O['prior_fields'](self.plan|{key:bad},self.v1,self.old,read)

    def test_exact_private_and_restored_union(self):
        maps={r:K['merge'](s['compiled_depfiles']) for r,s in self.prepared.items()}
        maps['collector']=self.orig['collector']['source_hashes']
        private,public=K['public_inputs'](self.contract,self.plan,maps)
        self.assertEqual(O['blobs'](PRIVATE,private),private)
        self.assertEqual(O['blobs'](RESTORED,public),public)
        self.assertEqual((len(private),len(public)),(898,967))
        for r,m in maps.items():
            old=self.orig[r]['source_hashes']
            self.assertEqual(m.keys(),old.keys())
            self.assertEqual({n for n in m if m[n]!=old[n]},set() if r=='collector' else K['CHANGED'])

    def test_verifier_source_private_public_and_original_must_all_match(self):
        actor=K['ACTOR']
        alias=self.contract['source_overlay']['paths'][actor]['compiled_copy']
        self.assertNotEqual(alias,actor)
        self.assertEqual(O['blobs'](RESTORED,[actor,alias]),{actor:K['ORIGINAL_ACTOR'],alias:O['CORRECTED'][actor]})
        for role in K['ROLES']:
            mapping=K['merge'](self.prepared[role]['compiled_depfiles'])
            self.assertEqual(mapping[actor],O['CORRECTED'][actor])
            for name in K['CHANGED']:
                with self.assertRaises(AssertionError):
                    K['expected_maps'](role,self.old[role]['compiled_depfiles'],mapping|{name:self.orig[role]['source_hashes'][name]})
        maps={r:K['merge'](s['compiled_depfiles']) for r,s in self.prepared.items()}
        maps['collector']=self.orig['collector']['source_hashes']
        bad=copy.deepcopy(self.contract)
        bad['source_overlay']['paths'][actor]['compiled_copy']=actor
        with self.assertRaises(AssertionError):
            K['public_inputs'](bad,self.plan,maps)

    def test_dispatch_actor_uses_private_map_and_public_alias(self):
        source=K['ACTOR']
        alias=self.contract['source_overlay']['paths'][source]['compiled_copy']
        code=O['git']('show',PRIVATE+':'+source).decode()
        original=O['git']('show',K['DONOR']+':'+source).decode()
        def functions(text):
            return {n.name:ast.unparse(n) for n in ast.parse(text).body if isinstance(n,ast.FunctionDef)}
        before,actual=functions(original),functions(code)
        self.assertEqual(before.keys(),actual.keys())
        self.assertEqual({k for k in actual if before[k]!=actual[k]},{'source_gate','dispatch'})
        self.assertEqual(actual['dispatch'],before['dispatch'].replace(repr(source),repr(alias)))
        self.assertIn("assert build['source_hashes'][ACTOR_SOURCE] == actor['sha256']",actual['verification_roster'])
        self.assertIn("control['source_gate']",actual['source_gate'])
        self.assertNotIn("e80923465f08e7f87b9eaebcfd30ba158f2421517060e5a16b3e8093acb5184a",code)
        self.assertIn('ACTOR_SOURCE = '+repr(source),ast.unparse(ast.parse(code)))

    def test_inverse_compiler_and_admission_diff(self):
        for role,prepared in self.prepared.items():
            original=K['donor_files'](role,self.sealed[role])
            prior=json.loads(original['sources.json'])
            updated=json.loads(self.values[role+'/sources.json'])
            self.assertEqual(updated,dict(prior,source_revision=PRIVATE,sources=updated['sources'],
                commands=[[a.replace(K['K']['TREE'],str(K['TREE'])) for a in cmd] for cmd in prior['commands']]))
            self.assertEqual(len(updated['commands']),3)
            self.assertEqual(len(updated['dependency_hashes']),34)
            self.assertEqual(self.values[role+'/account_controller.py'],original['account_controller.py'])
            build=self.values[role+'/build.py'].decode()
            admit=self.values[role+'/admit.py'].decode()
            for code in (build,admit):
                ast.parse(code)
                self.assertIn(K['kit'](role).name,code)
                self.assertIn(K['unit'](role),code)
                self.assertNotIn(K['K']['kit'](role).name,code)
            for old,new in ((K['K']['kit'](role).name,K['kit'](role).name),(K['K']['unit'](role),K['unit'](role))):
                build=K['once'](build,new,old)
                admit=K['once'](admit,new,old)
            admit=K['once'](admit,'264-114156709-membership-v3-'+role+'-compile-','264-114156709-v1-'+role+'-compile-')
            self.assertEqual(admit.encode(),original['admit.py'])
            build=K['once'](build,PRIVATE,K['DONOR'])
            build=K['once'](build,str(K['TREE']),K['K']['TREE'])
            build=K['once'](build,K['K']['coverage'](updated['sources']),K['K']['coverage'](prior['sources']))
            if role=='native':
                build=K['once'](build,K['additional'](prepared['additional_tests']),'')
            self.assertEqual(build.encode(),original['build.py'])

    def candidate(self,role):
        prior=copy.deepcopy(self.orig[role])
        deps=self.prepared[role]['compiled_depfiles']
        data=dict(prior,source_revision=PRIVATE,source_hashes=K['merge'](deps),per_depfile_source_hashes=deps)
        for row in self.prepared[role]['additional_tests']:
            name=row['name']
            data['additional_exact_tests'][name]='running 1 test\ntest '+name+' ... ok\n1 passed; 0 failed; 0 ignored'
        return data

    def test_template_selector_rejections(self):
        for role in K['ROLES']:
            actual=self.candidate(role)
            def check(body):
                K['acceptance'](role,body,self.prepared[role],self.orig[role])
            check(actual)
            for key,value in [('source_revision',K['DONOR']),('tests_passed',False),
                ('publication_authorized',True),('additional_exact_tests',{}),
                ('per_depfile_source_hashes',self.orig[role]['per_depfile_source_hashes']),
                ('source_hashes',self.orig[role]['source_hashes'])]:
                with self.assertRaises(AssertionError):
                    check(actual|{key:value})
            for selector in self.prepared[role]['additional_tests']:
                bad=copy.deepcopy(actual)
                bad['additional_exact_tests'][selector['name']]+='\nFAILED'
                with self.assertRaises(AssertionError):
                    check(bad)

    def test_registry_includes_every_qualified_selector(self):
        original=read(self.orig['fleet']['native_registry_test_prerequisite'])
        native=self.candidate('native')
        acceptance=K['pin'](K['kit']('native')/'accepted-build.json','3'*64)
        release=K['pin'](K['kit']('native')/'native-roster-release.json','4'*64)
        def run(old):
            return K['registry'](old,acceptance,native,release,self.prepared['native']['additional_tests'],PRIVATE)
        result=run(original)
        self.assertEqual(result['selectors'],original['selectors']+self.contract['source_overlay']['required_tests'])
        self.assertEqual(len(set(result['selectors'])),199)
        for key,value in [('native_release',release),('native_acceptance',acceptance),
                          ('selectors',original['selectors'][1:]),('fleet_test_execution_claimed',True)]:
            with self.assertRaises(AssertionError):
                run(original|{key:value})

    def test_shared_kit_control_mutations(self):
        for r in K['ROLES']:
            spec=json.loads(self.values[r+'/sources.json'])
            bad=spec['sources'].copy()
            name=next(k for k in self.orig[r]['source_hashes'] if k not in K['CHANGED'])
            bad[name]='0'*64
            with self.assertRaises(AssertionError):
                K['expected_maps'](r,self.old[r]['compiled_depfiles'],bad)
            with self.assertRaises(AssertionError):
                K['admission'](r,self.values[r+'/admit.py'])


if __name__=='__main__':
    unittest.main(verbosity=2)
