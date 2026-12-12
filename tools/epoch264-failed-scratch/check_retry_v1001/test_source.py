"""Only test fixtures and fixed historical control receipts. No real dry or check phase."""
import ast
import copy
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import unittest

HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/'prepare.py'))
A=P['A'];R=P['R'];F=P['F']
TEST=runpy.run_path(str(HERE.parent/'review_retry_v1001/test_source.py'))
OLD=R['K']
DRY=dict(path=str(OLD/'control/proof/accepted.json'),sha256='a'*64)
BUILD=dict(path=str(OLD/'control/build/accepted.json'),sha256='b'*64)


def context(manifest):
    """Create a synthetic pair in memory. No future path is opened."""
    activation=manifest['controls_activation']
    manifest_ref=dict(path=str(OLD/'manifest.json'),sha256='c'*64)
    artifact=dict(path=str(OLD/'output/build/epoch264-reference-review'),sha256='d'*64)
    report=activation['accepted_report']
    selection=dict(release=activation['release'],drain='drain',artifact='artifact',report=report,compiled_source_count=709,
        fleet_acceptance=dict(sha256=activation['acceptances']['fleet']),build=dict(sha256=activation['acceptances']['native']))
    fit=dict(cpus=[0,1],siblings=[64,65],ram_bytes=2<<30,persistent_bytes=512<<20,held_and_auxiliary_ram_bytes=26<<30,registered_controller_227=None)
    boot='6d947943-ee2d-44ea-a0b5-bf86f46c9f1f'
    def ref(p):
        p=Path(p)
        if p==OLD/'manifest.json':return manifest_ref
        if str(p)==artifact['path']:return artifact
        return dict(path=str(p),sha256=hashlib.sha256(str(p).encode()).hexdigest())
    rows={manifest_ref['path']:manifest,report['path']:dict(controls=dict(native=selection['build'],fleet=selection['fleet_acceptance']))}
    def bind(p,value):
        rows[str(p)]=value
        return ref(p)
    def phase(name):
        unit=f'qa-foundation-264-114149276-original-reference-{name}-dec12-v3.service'
        iid=('1' if name=='proof' else '2')*32
        base=OLD/'control'/name
        a=dict(phase=name,unit=unit,boot_id=boot,invocation_id=iid,manifest=manifest_ref,
            artifact=artifact,compiler_release=A['TURNOVER'],bytes_retired=0,disposition_authorized=False,publication_authorized=False,
            physical_drain=dict(ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job=''),
            pid1_success=dict(_PID='1',UNIT=unit,INVOCATION_ID=iid,_BOOT_ID=F['BOOT'],__CURSOR='synthetic',MESSAGE=unit+': Deactivated successfully.'))
        if name=='build':
            a['tests_passed']=manifest['recipe']['tests']
        ad=dict(phase=name,unit=unit,manifest=manifest_ref,selection=copy.deepcopy(selection),fit=copy.deepcopy(fit),
            census='census',duration_seconds=780 if name=='proof' else 240,
            compiler_release=A['TURNOVER'],actor=dict(path=str(OLD/'actor.py'),sha256=manifest['member_hashes']['actor.py']),
            reported_bytes_retired=0,publication_authorized=False,ram_bytes=2<<30,persistent_bytes=512<<20,
            acceptance=BUILD if name=='proof' else None)
        admission=bind(base/'admission.json',ad)
        owner=dict(InvocationID=iid,ControlGroup='/system.slice/'+unit,MainPID='55',AllowedCPUs='0-1',MemoryMax=str(2<<30),MemorySwapMax='0')
        launch=bind(base/'launch.json',dict(owner=owner,unit=unit,admission=admission,phase=name,proof_plan=None))
        bind(base/'release.json',dict(launch=launch,invocation_id=iid))
        result=dict(copy.deepcopy(a),main_pid=55,admission=admission,launch=launch,max_memory_bytes=2<<30,max_swap_bytes=0,
                    selection=copy.deepcopy(selection),census='census',fit=copy.deepcopy(fit))
        a['result']=bind(OLD/'output'/name/'result.json',result)
        if name=='proof':
            result['acceptance']=BUILD
            classifications={};acceptances=[]
            for i in range(4):
                value=dict(scope='accounts-state/'+str(i),candidate_files=[67202,67497,67788,67760][i],
                    leaf_allocated_bytes=[93725028352,95080955904,93756968960,94143647744][i],ledger_sha256='e'*64,
                    bytes_retired=0,payloads_opened=False,consumers_scanned=False,disposition_authorized=False)
                classifications[str(i)]=value
                accepted=Path(manifest['original_compiler_acceptance']['path']).parents[1]/f'classify-{i}/accepted.json'
                acceptances.append(dict(shard=i,acceptance=bind(accepted,dict(classification=copy.deepcopy(value)))))
            plan=dict(classifier_build=manifest['original_compiler_acceptance'],admission=admission,independent_staging='stage',classifications=acceptances)
            plan_ref=bind(base/'proof-plan.json',plan)
            a['proof_plan']=rows[launch['path']]['proof_plan']=result['proof_plan']=plan_ref
            a['dry_review']=dict(schema='foundation-264-original-dry-reference-evidence-v1',boot_id=boot,selected_shards=list(range(4)),
                retained_passes=1,retained_input_bytes_rehashed=26961723602,failed_invocation=A['IID'],bytes_retired=0,
                disposition_authorized=False,publication_authorized=False,classification_results=classifications,
                admission=admission,census='census',plan=plan_ref,independent_staging='stage',live_observations=dict(exact_units=list(A['UNITS'])))
            result['dry_review']=copy.deepcopy(a['dry_review'])
        return a
    rows[DRY['path']]=phase('proof');rows[BUILD['path']]=phase('build')
    return {'bound':lambda r:rows[r['path']],'ref':ref},rows


class Checker(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.act=TEST['fixture']()[-1]
        b,prior,old=R['previous']()
        cls.prior=prior;cls.old=old
        members=R['package'](old,cls.act)
        cls.history=F['evidence']()
        cls.m=dict(prior,source_revision='f'*40,controls_activation=cls.act,prior_failure=cls.history,
            native_release=cls.act['release'],prior_reference_build=F['ref']('build'),prior_reference_manifest=F['ref']('manifest'),
            source_hashes=R['source_paths'](prior),compiler_release=A['TURNOVER'],prior_proof_reused=False,
            recipe=R['recipe'](members,prior,cls.act,TEST['T']['receipt']),
            member_hashes={n:hashlib.sha256(body.encode()).hexdigest() for n,body in members.items()})
        cls.members=P['dry_generation'](prior,old,cls.history,cls.m)
        c,r=context(cls.m)
        proof=A['prior'](c,DRY,BUILD)
        cls.pins=A['bindings'](proof,r[BUILD['path']],cls.m)
        shared=HERE.parents[1]/'epoch230-failed-scratch/src'
        cls.out=P['render'](members,(shared/'retire.rs').read_text(),(shared/'consumers.rs').read_text(),DRY,BUILD,cls.pins)
        cls.recipe=P['compiler_recipe'](cls.out,cls.m,TEST['T']['receipt'])

    def test_rendered_bindings_require_actual_v3_paths(self):
        env={'__name__':'test'}
        exec(self.out['authority.py'],env)
        c,r=context(self.m)
        self.assertIs(env['prior'](c,DRY,BUILD),r[DRY['path']])
        for ref,phase in [(DRY,'proof'),(BUILD,'build')]:
            for bad in (dict(ref,path=ref['path'].replace('-v3','-v2')),dict(ref,sha256=A['BAD_BUILD']),dict(ref,sha256='f'*64)):
                with self.assertRaises(AssertionError):env['reference'](bad,phase)
        for k in ('proof_iid','build_iid'):
            for s in A['PRIOR_IIDS']:
                with self.assertRaises(AssertionError):P['pins_ok'](DRY,BUILD,self.pins|{k:s})

    def test_synthetic_dry_proof_and_build_must_agree(self):
        for phase in ('proof','build'):
            for key,value in [('ad/fit/cpus',[20,21]),('ad/fit/siblings',[84,85]),('ad/fit/registered_controller_227',{}),
                             ('ad/selection/compiled_source_count',704),('ad/selection/release',{}),('ad/selection/build',{}),
                             ('ad/manifest',{}),('ad/duration_seconds',60),('launch/owner/InvocationID',A['VETO']),
                             ('launch/owner/AllowedCPUs','20-21'),('receipt/invocation_id',A['PRIOR_IIDS'][1]),
                             ('receipt/unit','v2'),('receipt/pid1_success/_PID','123'),('receipt/physical_drain/MainPID','3'),
                             ('receipt/publication_authorized',True),('result/bytes_retired',1),('result/max_swap_bytes',1),
                             ('result/selection/compiled_source_count',0),('release/invocation_id',A['VETO'])]:
                c,r=context(copy.deepcopy(self.m))
                base=OLD/'control'/phase
                change={'ad':r[str(base/'admission.json')],'launch':r[str(base/'launch.json')],
                        'receipt':r[str(base/'accepted.json')],'result':r[str(OLD/'output'/phase/'result.json')],
                        'release':r[str(base/'release.json')]}
                obj=change
                for k in key.split('/')[:-1]:obj=obj[k]
                obj[key.split('/')[-1]]=value
                with self.subTest(phase=phase,key=key),self.assertRaises(AssertionError):A['prior'](c,DRY,BUILD)

    def test_incomplete_or_altered_dry_evidence_refused(self):
        for key,value in [('selected_shards',[0,1,2]),('failed_invocation',A['VETO']),('retained_passes',2),
                          ('retained_input_bytes_rehashed',0),('live_observations',dict(exact_units=A['UNITS'][:-1])),
                          ('publication_authorized',True),('disposition_authorized',True),('bytes_retired',1)]:
            c,r=context(copy.deepcopy(self.m))
            r[DRY['path']]['dry_review'][key]=value
            with self.subTest(key=key),self.assertRaises(AssertionError):A['prior'](c,DRY,BUILD)
        for key,value in [('prior_failure',{}),('prior_reference_build',{}),('prior_proof_reused',True),('source_hashes',{}),
                          ('member_hashes',{}),('native_release',{}),('compiler_donor',{}),('original_compiler_acceptance',{})]:
            with self.subTest(key=key),self.assertRaises(AssertionError):
                P['dry_generation'](self.prior,self.old,self.history,self.m|{key:value})

    def test_newer_reports_only_on_the_same_control_pair(self):
        pair=copy.deepcopy(self.act)
        pair['accepted_report']['path']=pair['accepted_report']['path'].replace('v1001','v1002')
        P['pair_matches'](self.act,pair)
        for field in ('acceptances','inputs','drains'):
            bad=copy.deepcopy(pair);bad[field]['native']='f'*64
            with self.assertRaises(AssertionError):P['pair_matches'](self.act,bad)
        pair['accepted_report']['path']=pair['accepted_report']['path'].replace('v1002','v1000')
        with self.assertRaises(AssertionError):P['pair_matches'](self.act,pair)

    def test_parser_and_native_test_union(self):
        for n,src in self.out.items():
            if n.endswith('.py'):ast.parse(src,filename=n)
            else:
                subprocess.run(['/home/ubuntu/.cargo/bin/rustfmt','--edition','2024','--emit','stdout','--config','skip_children=true'],
                               check=True,input=src.encode(),capture_output=True)
        self.assertEqual(len(self.recipe['commands']),26)
        self.assertEqual(len(self.recipe['tests']),24)
        self.assertEqual(sum('--ignored' in v for v in self.recipe['commands']),3)
        native=''.join(body for n,body in self.out.items() if n.endswith('.rs'))
        for selector in self.recipe['tests']:self.assertIn('fn '+selector.split('::')[-1]+'(',native)
        self.assertNotIn('@ACTUAL_',native)
        self.assertNotIn('original-reference-review-dec12-v2',native)
        self.assertIn('original-reference-review-dec12-v3',self.out['checked.rs'])
        self.assertIn('original-shard-ledger-check-dec12-v4.service',self.out['scan.rs'])
        self.assertIn('v3_bindings(&a, &b)?;',self.out['checked.rs'])

    def test_per_scope_operator_gates_unchanged(self):
        previous=(HERE.parent/'check/authority.py').read_text()
        current=(HERE/'authority.py').read_text()
        self.assertEqual(previous[previous.index('def facts('):previous.index('def validate(')],
                         current[current.index('def facts('):current.index('def validate(')])
        self.assertEqual(previous[previous.index('def verify('):],current[current.index('def verify('):])
        self.assertIn("review['independent_staging']!=data['independent_staging']",self.out['authority.py'])
        self.assertIn("manifest['dry_v3_bindings']==DRY_BINDINGS",self.out['authority.py'])
        self.assertIn("C['runpy'].run_path(str(kit/'authority.py'))['verify']",self.out['admit.py'])

    def test_identity_fit_and_no_disposition(self):
        self.assertEqual(self.out['scan.rs'].replace('original-shard-ledger-check-dec12-v4.service','original-reference-proof-dec12-v3.service'),self.members['scan.rs'])
        for n in ('failure.py','placement.py','fit.py','qualified_release.py','reproduction.rs','evidence.rs','kernel_view.rs'):
            self.assertEqual(self.out[n],self.members[n])
        for text in ['AllowedCPUs=0-1','CPUAffinity=0-1','[64,65]','[0,1]','--check-authorities','duration=240','time.time()+duration+90']:
            self.assertIn(text,self.out['admit.py'])
        self.assertNotIn('else 780',self.out['admit.py'])
        native=''.join(body for n,body in self.out.items() if n.endswith('.rs'))
        for cmd in ('libc::renameat','libc::unlink','mod retire;', 'libc::mkdirat','fn apply(', 'fn quarantine(', 'unpacked_reproduction'):
            self.assertNotIn(cmd,native)
        d=self.out['driver.rs']
        self.assertIn('control/check/check-plan.json',d)
        self.assertEqual(d.count('reproduction::retained()?;'),1)
        self.assertEqual(d.count('checked_classification(i,'),2)
        for marker in ('let _cycle = lock(CYCLE)?;', 'let _local = lock(LOCAL)?;','checked::base(&plan,boot,&scopes)?;'):
            self.assertIn(marker,d)
        self.assertLess(d.index('scan::gates(ids,'),d.index('pending.persist('))
        self.assertLess(d.index('staging_before == staging('),d.index('pending.persist('))
        self.assertEqual(self.out['checked.rs'].count('libc::linkat('),1)
        self.assertIn('operator_review(digest, i, 64236678, 64237245)',self.out['checked.rs'])


if __name__=='__main__':unittest.main()
