"""Small saved receipts, Git blobs and pure compiler transformations only."""
from pathlib import Path
import ast
import copy
import json
import runpy
import unittest

HERE=Path(__file__).resolve().parent
O=runpy.run_path(str(HERE/'operators.py'))
K,Q=O['K'],O['Q']
read=K['C']['bound']
BASE,PRIVATE,RESTORED=O['REVISIONS']
TIP='ad8f40799ba98c285d229c3f27571215f9228e96'
BAD=(AssertionError,TypeError,ValueError,KeyError)
PREPARED='2f1501ca942a8a1de4b8e4f7750ac3578ed070ca3a2184ffd176d53126bb6627'


class Staged(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v3,cls.old,cls.sealed=K['prior']()
        cls.plan=read(O['PRIOR'])
        cls.orig={k:read(v) for k,v in cls.plan['accepted_controls'].items()}
        cls.values,cls.review=O['generate'](BASE,PRIVATE,RESTORED,RESTORED,O['PRIOR'])
        cls.prepared=json.loads(cls.values['prepared-kits.json'])
        cls.contract=json.loads(cls.values['contract.json'])
        cls.maps={r:K['merge'](s['compiled_depfiles']) for r,s in cls.prepared.items()}
        cls.maps['collector']=cls.orig['collector']['source_hashes']

    def test_receipts_and_unchanged_collector(self):
        self.assertEqual(self.contract['prior_plan'],O['PRIOR'])
        self.assertEqual(self.contract['history'],self.plan['control_drains'])
        self.assertEqual(self.contract['history']['collector']['acceptance']['sha256'],
            '6f773fc0a7d934ae7f93a3dd0dcd1bea1dbaad13617c3594146dcb6288e23a35')
        self.assertEqual(set(self.prepared),{'native','fleet'})
        self.assertEqual(self.review['prepared']['sha256'],PREPARED)
        self.assertFalse(self.review['compiler_started'])
        for key,bad in [('control_drains',{}),('native_release',K['L']['RELEASE']),('source_revision',PRIVATE),
                        ('replay_admitted',True),('publication_authorized',True),('superseded_controls',{})]:
            with self.assertRaises(BAD):
                O['prior_fields'](self.plan|{key:bad},self.v3,self.old,read)

    def test_private_restored_and_later_tip(self):
        self.assertEqual(O['current_paths'](self.contract,self.plan,self.maps,TIP,read),(899,969))
        private,public=O['public_inputs'](self.contract,self.plan,self.maps,read)
        self.assertEqual(public[K['ALIAS']],private[K['MODULE']])
        self.assertEqual(public[K['LEAF']],private[K['LEAF']])
        self.assertNotEqual(public[K['MODULE']],private[K['MODULE']])
        self.assertEqual(len(self.contract['source_overlay']['retained_aliases']),18)
        self.assertEqual(len(self.maps['collector']),159)
        for key,value in [('compiled_copy',K['MODULE']),('compiled_sha256','a'*64)]:
            broken=copy.deepcopy(self.contract)
            broken['source_overlay']['paths'][K['MODULE']][key]=value
            with self.assertRaises(BAD):O['public_inputs'](broken,self.plan,self.maps,read)

    def test_exact_depfile_extension(self):
        for role,row in self.prepared.items():
            spec=json.loads(self.values[role+'/sources.json'])
            original=self.old[role]['compiled_depfiles']
            for dep,prior in original.items():
                actual=row['compiled_depfiles'][dep]
                self.assertEqual(actual.keys()-prior.keys(),{K['LEAF']} if K['MODULE'] in prior else set())
                self.assertEqual({k for k in prior if prior[k]!=actual[k]},prior.keys()&{K['MODULE']})
            another=next(k for k in self.maps[role] if k not in (K['MODULE'],K['LEAF']))
            for change in ({another:'0'*64},{K['MODULE']:self.orig[role]['source_hashes'][K['MODULE']]}):
                with self.assertRaises(BAD):K['expected_maps'](role,original,spec['sources']|change)
            with self.assertRaises(BAD):K['expected_maps'](role,original,{k:v for k,v in spec['sources'].items() if k!=K['LEAF']})

    def test_selectors_and_ignored_fixture(self):
        overlay=self.contract['source_overlay']
        tests=self.prepared['native']['additional_tests']
        self.assertEqual(len(tests),18)
        self.assertEqual(self.prepared['fleet']['additional_tests'],[])
        ignored,=(r for r in tests if r['ignored'])
        self.assertEqual(ignored['name'],K['SELECTOR']+'retained_history_matches_actual_sealed_metadata')
        build=self.values['native/build.py'].decode()
        self.assertIn(K['additional']([ignored]),build)
        for key,bad in [('selectors',overlay['selectors'][:-1]),('required_tests',[]),
                        ('selectors',[dict(r,ignored=False) for r in overlay['selectors']])]:
            with self.assertRaises(BAD):K['tests']('native',overlay|{key:bad})

    def test_inverse_recipe(self):
        for role,row in self.prepared.items():
            old=K['donor_files'](role,self.sealed[role])
            spec=json.loads(self.values[role+'/sources.json'])
            prior=json.loads(old['sources.json'])
            self.assertEqual(spec,dict(prior,source_revision=PRIVATE,sources=spec['sources'],
                commands=[[a.replace(str(K['L']['TREE']),str(K['TREE'])) for a in cmd] for cmd in prior['commands']]))
            self.assertEqual((len(spec['commands']),len(spec['dependency_hashes'])),(3,34))
            self.assertEqual(self.values[role+'/account_controller.py'],old['account_controller.py'])
            build=self.values[role+'/build.py'].decode()
            admit=self.values[role+'/admit.py'].decode()
            for code in (build,admit):
                ast.parse(code)
                self.assertIn(K['kit'](role).name,code)
                self.assertIn(K['unit'](role),code)
                self.assertNotIn(K['L']['unit'](role),code)
            def depfiles(maps):
                return 'expected_joint='+repr({k:sorted(v) for k,v in sorted(maps.items())})
            for new,original in ((str(K['kit'](role)),str(K['L']['kit'](role))),
                                 (K['unit'](role),K['L']['unit'](role)),
                                 (str(K['TREE']),str(K['L']['TREE'])),(PRIVATE,K['DONOR']),
                                 (K['K']['coverage'](spec['sources']),K['K']['coverage'](prior['sources'])),
                                 (depfiles(row['compiled_depfiles']),depfiles(self.sealed[role]['compiled_depfiles']))):
                build=K['once'](build,new,original)
            if role=='native':build=K['once'](build,K['additional'](row['additional_tests']),'')
            self.assertEqual(build.encode(),old['build.py'])

    def test_admission_retains_fit_and_limits(self):
        for role,row in self.prepared.items():
            old=K['donor_files'](role,self.sealed[role])['admit.py'].decode()
            new=self.values[role+'/admit.py'].decode()
            for text in ['CPUS={8,9,10,11}','DURATION='+str(row['maximum_seconds']),'RAM=6<<30','DISK=128<<20',
                         'assert project(basis)[1]==initial',"fit=fitter['live'](snapshot,KIT,CPUS,RAM,DISK)",
                         'check_fitted(basis,fit,now,CPUS,RAM,DISK)','time_window(observer,now,DURATION)',
                         "q['report'](basis['completion'],links,metadata)","q['stage264'](basis,links['registration'],metadata)",
                         "incident['no_interrupted_owners']",K['PROJECTOR'],K['PARENT_SEAL']['sha256']]:
                self.assertIn(text,new)
            for r in K['helper_refs']().values():self.assertIn(r['sha256'],new)
            start="        selected=configuration['after227_controls']"
            end="        observer=json.loads"
            new=new[:new.index('        def immutable(item):')]+old[old.index(start):old.index(end)]+new[new.index(end):]
            for orig,replacement in ((K['L']['kit'](role).name,K['kit'](role).name),(K['L']['unit'](role),K['unit'](role)),
                ('264-114156709-membership-v3-'+role+'-compile-','253-staged-v2-'+role+'-compile-'),
                (K['L']['RELEASE']['path'],K['RELEASE']['path']),(K['L']['RELEASE']['sha256'],K['RELEASE']['sha256'])):
                new=K['once'](new,replacement,orig)
            self.assertEqual(new,old)

    def test_report_and_registration(self):
        report=K['pin'](Q['OBSERVATIONS']/'horizon-foundation-seven-lane-v1036/completion.json',
                        '2b86ed3fcdbf134202edc802a4c54e9e0ab65e06ac4b650ef75570f2b02d8318')
        initial=read(K['pin'](Q['PARENT'].parent/'admission.json',
                        '00973fba49bcf29d663ac4fef3d08906f1826e35dbf5e7265620a976ef5842da'))
        self.assertEqual(initial['report_completion'],report)
        when=Q['timestamp'](read(read(report)['observer'])['recorded_at_utc'])
        self.assertEqual(Q['report'](report,K['LINKS'],read,when),'2026-12-13T08:02:49Z')
        census=read(initial['census'])
        Q['stage264'](census,K['LINKS']['registration'],read)
        Q['INCIDENT']['census_absent'](census)
        for links in (K['LINKS']|dict(native=K['L']['NATIVE']),K['LINKS']|dict(release=K['L']['RELEASE'])):
            with self.assertRaises(BAD):Q['report'](report,links,read,when)
        with self.assertRaises(BAD):Q['report'](report,K['LINKS'],read,when+1800)
        with self.assertRaises(BAD):Q['stage264'](census|dict(owners={}),K['LINKS']['registration'],read)
        with self.assertRaises(BAD):Q['INCIDENT']['census_absent'](census|dict(active_delivery_253_launch=initial['census']))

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
        self.assertEqual(len(set(result['selectors'])),217)
        self.assertEqual(result['compiled_input_count'],354)
        for key,value in [('native_release',release),('native_acceptance',acceptance),
                          ('selectors',original['selectors'][1:]),('fleet_test_execution_claimed',True)]:
            with self.assertRaises(AssertionError):
                run(original|{key:value})


if __name__=='__main__':unittest.main()
