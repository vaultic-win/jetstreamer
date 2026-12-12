"""Read only existing small JSON metadata and source. All proof inputs are synthetic."""
import copy
import hashlib
from pathlib import Path
import runpy
import unittest

HERE=Path(__file__).resolve().parent
T=runpy.run_path(str(HERE/'test_check.py'))
P,A=T['P'],T['A']
DRY,BUILD=T['DRY'],T['BUILD']
receipt=runpy.run_path(str(HERE.parent/'review_placement_v997/test_metadata.py'))['receipt']


class Transition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build=receipt(BUILD)
        cls.manifest=receipt(A['MANIFEST_REF'])
        cls.members=P['reproduce'](cls.manifest)
        cls.shared=HERE.parents[1]/'epoch230-failed-scratch/src'
        cls.out=P['render'](cls.members,(cls.shared/'retire.rs').read_text(),
                            (cls.shared/'consumers.rs').read_text(),DRY,BUILD)
        cls.recipe=P['compiler_recipe'](cls.out,cls.manifest,receipt)

    def test_accepted_dry_build_and_exact_inputs(self):
        b,m=self.build,self.manifest
        A['phase'](b,'build')
        self.assertEqual(b['manifest'],A['MANIFEST_REF'])
        self.assertEqual(b['compiler_release'],A['TURNOVER'])
        self.assertEqual(b['artifact'],A['ARTIFACT'])
        self.assertEqual(b['tests_passed'],list(P['R']['NATIVE_TESTS']))
        self.assertEqual(m['recipe']['tests'],b['tests_passed'])
        self.assertEqual(len(self.members),14)
        for n,s in self.members.items():
            self.assertEqual(hashlib.sha256(s.encode()).hexdigest(),m['member_hashes'][n])
        for n,h in m['source_hashes'].items():
            self.assertEqual(hashlib.sha256((P['TREE']/n).read_bytes()).hexdigest(),h,n)

    def test_actual_e230_metadata_store_lineage(self):
        reference=P['reference_checker']()
        for name,sha in [('retire.rs',P['STORE_SHA']),('consumers.rs',P['CONSUMER_SHA'])]:
            key=str((self.shared/name).relative_to(P['TREE']))
            self.assertEqual(reference['source_hashes'][key],sha)

    def test_inherit_real_commands_and_controls(self):
        old=self.manifest['recipe']
        self.assertEqual(len(self.recipe['commands']),25)
        self.assertEqual(self.recipe['tests'],old['tests']+list(P['TESTS']))
        self.assertEqual(len(set(self.recipe['tests'])),23)
        self.assertEqual(sum('--ignored' in row for row in self.recipe['commands']),3)
        for n in ('compiler','dependencies'):
            self.assertEqual(self.recipe[n],old[n])
        self.assertEqual(len(self.out),16)
        for name in ('fit.py','qualified_release.py','placement.py','kernel_view.rs','reproduction.rs','evidence.rs'):
            self.assertEqual(self.out[name],self.members[name])
        for name in ('driver.rs','scan.rs','admit.py','actor.py','finish.py','common.py'):
            self.assertNotIn(A['OLD'].name,self.out[name])
            self.assertNotIn('original-reference-proof-dec12-v2.service',self.out[name])
        self.assertIn('--compiler-release',self.out['admit.py'])
        self.assertIn("['turnover'](C,ad['compiler_release'])",self.out['actor.py'])
        self.assertIn("accepted=dict(compiler_release=result['compiler_release']",self.out['finish.py'])

    def test_control_rollback_and_partial_replacement_refused(self):
        cases=[('source_revision','different'),('native_release',{}),
               ('member_hashes/placement.py','b'*64),('member_hashes/actor.py','c'*64),
               ('controls_activation/registry',{}),('controls_activation/minimum_report_version',997),
               ('controls_activation/acceptances/native','d'*64),
               ('controls_activation/acceptances/fleet','e'*64),
               ('controls_activation/complete_actual_builds',False)]
        for field,value in cases:
            m=copy.deepcopy(self.manifest)
            target=m
            for key in field.split('/')[:-1]:target=target[key]
            target[field.split('/')[-1]]=value
            with self.subTest(field=field),self.assertRaises(AssertionError):P['reproduce'](m)

    def test_proof_digest_and_receipt_identity(self):
        for kind,row in [('proof',DRY),('build',BUILD)]:
            for altered in (dict(row,path=row['path'].replace('dec12-v2','dec12-v1')),
                            dict(row,sha256='0'*64),dict(row,sha256='F'*64),dict(row,phase=kind),
                            BUILD if kind=='proof' else DRY):
                with self.subTest(kind=kind,ref=altered),self.assertRaises(AssertionError):
                    A['reference'](altered,kind)
        for kind,sha in [('proof',BUILD['sha256']),('build','f'*64)]:
            with self.assertRaises(AssertionError):
                A['reference'](dict(DRY if kind=='proof' else BUILD,sha256=sha),kind)

    def test_synthetic_proof_admission_and_result_must_match(self):
        ctx,a,b,m=T['synthetic_prior']()
        self.assertIs(A['prior'](ctx,DRY,BUILD),a)
        ad=ctx['bound'](a['dry_review']['admission'])
        result=ctx['bound'](a['result'])
        plan=ctx['bound'](a['proof_plan'])
        changes=[(a,'compiler_release',{}),(b,'compiler_release',{}),(a,'artifact',{}),
            (m,'actual_e212_compiler_release_required',False),(m,'source_revision','prior'),
            (ad,'acceptance',DRY),(ad,'manifest',{}),(ad,'phase','build'),
            (ad['selection'],'fleet_acceptance',{'sha256':'a'*64}),
            (ad['fit'],'cpus',[32,33]),(ad['fit'],'siblings',[96,97]),
            (ad['fit'],'registered_controller_227',{}),(result,'invocation_id','3'*32),
            (result,'compiler_release',{}),(result,'proof_plan',{}),(result,'census','foreign'),
            (result,'admission',{}),(result,'dry_review',{}),(plan,'independent_staging','other'),
            (ctx['bound'](b['result'])['selection'],'artifact','foreign'),(plan,'classifier_build',{}),
            (plan,'classifications',list(reversed(plan['classifications']))),
            (ctx['bound'](plan['classifications'][0]['acceptance']),'classification',{})]
        for target,key,value in changes:
            orig=target[key]
            target[key]=value
            with self.subTest(key=key),self.assertRaises(AssertionError):A['prior'](ctx,DRY,BUILD)
            target[key]=orig
        a['invocation_id']=a['pid1_success']['INVOCATION_ID']=result['invocation_id']=b['invocation_id']
        with self.assertRaises(AssertionError):A['prior'](ctx,DRY,BUILD)

    def test_fresh_owner_review_is_required(self):
        refs={'owner':{'schema':'foundation-active-capacity-census-v1'},
              'staging':dict(boot_id='s',current_report='r',native_release='n',owner_invocations={'id':'1'*32},
                  inventory={'native_owner_guard_auxiliary_and_retained_mounts':dict(sources=['source'])}),
              'source':dict(source_census='owner',owner_invocations={'id':'1'*32},boot_id='s',report='r',native_release='n')}
        def verify():A['reviewed_owner']({'bound':refs.__getitem__},'staging','owner')
        verify()
        for field in refs['source']:
            orig=refs['source'][field]
            refs['source'][field]='foreign'
            with self.subTest(field=field),self.assertRaises(AssertionError):verify()
            refs['source'][field]=orig


if __name__=='__main__':unittest.main()
