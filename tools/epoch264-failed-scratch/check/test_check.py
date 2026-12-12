"""Synthetic/source tests only; no future E264 receipt is read or claimed as accepted."""
import ast
import copy
import hashlib
import runpy
import subprocess
import unittest
from pathlib import Path

HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/'prepare.py'))
A,R=P['A'],P['R']
DRY=dict(path=str(A['OLD']/'control/proof/accepted.json'),sha256='a'*64)
BUILD=A['BUILD_REF']

def source():
    activation=runpy.run_path(str(HERE.parent/'review_placement_v997/test_activation.py'))['synthetic']()
    members=P['PLACEMENT']['render'](activation)
    shared=HERE.parents[1]/'epoch230-failed-scratch/src'
    return members,P['render'](members,(shared/'retire.rs').read_text(),(shared/'consumers.rs').read_text(),DRY,BUILD)

def synthetic_prior():
    manifest_ref=A['MANIFEST_REF']
    classifier={'path':'/fixture/control/build/accepted.json','sha256':'c'*64}
    manifest=dict(source_revision=A['DRY_REV'],actual_e212_compiler_release_required=True,original_compiler_acceptance=classifier,native_release=P['ACTIVATION']['RELEASE'],schema='foundation-264-original-reference-review-build-v1',recipe=dict(tests=list(R['NATIVE_TESTS'])))
    def phase(name):
        unit=f'qa-foundation-264-114149276-original-reference-{name}-dec12-v2.service'
        iid='1'*32 if name=='proof' else '2'*32
        return dict(phase=name,unit=unit,boot_id='synthetic-boot',invocation_id=iid,manifest=manifest_ref,
            artifact=A['ARTIFACT'],compiler_release=A['TURNOVER'],bytes_retired=0,
            disposition_authorized=False,publication_authorized=False,
            physical_drain=dict(ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job=''),
            pid1_success=dict(_PID='1',UNIT=unit,INVOCATION_ID=iid,_BOOT_ID='syntheticboot',__CURSOR='synthetic',MESSAGE=unit+': Deactivated successfully.'))
    a,b=phase('proof'),phase('build');b['tests_passed']=list(R['NATIVE_TESTS'])
    counts=[67202,67497,67788,67760];sizes=[93725028352,95080955904,93756968960,94143647744]
    a['dry_review']=dict(schema='foundation-264-original-dry-reference-evidence-v1',boot_id='synthetic-boot',selected_shards=list(range(4)),
        retained_passes=1,retained_input_bytes_rehashed=26961723602,failed_invocation=A['IID'],bytes_retired=0,
        disposition_authorized=False,publication_authorized=False,
        classification_results={str(i):dict(scope=f'accounts-state/{i}',candidate_files=counts[i],leaf_allocated_bytes=sizes[i],ledger_sha256='e'*64,
          bytes_retired=0,payloads_opened=False,consumers_scanned=False,disposition_authorized=False) for i in range(4)})
    def ref(p):
        return manifest_ref if p==A['OLD']/'manifest.json' else dict(path=str(p),sha256='c'*64)
    a['proof_plan']=ref(A['OLD']/'control/proof/proof-plan.json')
    a['result']=ref(A['OLD']/'output/proof/result.json')
    b['result']=ref(A['OLD']/'output/build/result.json')
    d=a['dry_review']
    d.update(plan=a['proof_plan'],admission=ref(A['OLD']/'control/proof/admission.json'),census='fixture',independent_staging='fixture')
    ad=dict(acceptance=BUILD,manifest=manifest_ref,compiler_release=A['TURNOVER'],unit=a['unit'],phase='proof',census='fixture',
            selection=dict(build='build',drain='drain',artifact='artifact',compiled_source_count=704,release=manifest['native_release'],fleet_acceptance={'sha256':P['ACTIVATION']['ACCEPTED']['fleet']}),
            fit=dict(cpus=[20,21],siblings=[84,85],registered_controller_227=None))
    res=dict(ad,artifact=a['artifact'],boot_id=a['boot_id'],invocation_id=a['invocation_id'],admission=d['admission'],proof_plan=a['proof_plan'],dry_review=d)
    res['fit']=copy.deepcopy(ad['fit']);res['selection']=copy.deepcopy(ad['selection'])
    old=dict(invocation_id=b['invocation_id'],artifact=A['ARTIFACT'],selection=copy.deepcopy(ad['selection']))
    plan=dict(classifier_build=classifier,admission=d['admission'],independent_staging='fixture',classifications=[])
    refs={b['result']['path']:old,DRY['path']:a,BUILD['path']:b,manifest_ref['path']:manifest,d['admission']['path']:ad,a['proof_plan']['path']:plan,a['result']['path']:res}
    for i in range(4):
        v=ref(f'/fixture/control/classify-{i}/accepted.json')
        plan['classifications'].append(dict(shard=i,acceptance=v))
        refs[v['path']]=dict(classification=copy.deepcopy(d['classification_results'][str(i)]))
    ctx={'bound':lambda ref:refs[ref['path']], 'ref':ref}
    return ctx,a,b,manifest

class SourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.members,cls.out=source()

    def test_source_only_requires_both_actual_receipt_arguments(self):
        self.assertIsNone(A['DRY']);self.assertIsNone(A['DRY_BUILD'])
        text=(HERE/'prepare.py').read_text()
        for arg in ('--dry-proof','--dry-build'):
            self.assertIn("parser.add_argument('"+arg+"',required=True,nargs=2)",text)
        self.assertNotIn('9ebbce71',self.out['checked.rs'])
        self.assertNotIn('@ACTUAL_E264',self.out['checked.rs'])
        self.assertIn('const DRY_SHA: &str = "'+'a'*64+'";',self.out['checked.rs'])
        self.assertIn('const DRY_BUILD_SHA: &str = "'+BUILD['sha256']+'";',self.out['checked.rs'])
        for phase,ref in [('proof',DRY),('build',BUILD)]:
            A['reference'](ref,phase)
            for bad in (None,{},dict(ref,path='/foreign'),dict(ref,sha256='pending'),dict(ref,sha256='G'*64)):
                with self.assertRaises((AssertionError,TypeError)):A['reference'](bad,phase)

    def test_compiler_vectors_and_every_native_selector(self):
        old={};exec(self.members['common.py'],old)
        deps=old['PUBLISHED']/'target/release/deps'
        donor=dict(dependency_hashes={str(deps/('lib'+n+'-synthetic.rlib')):'x' for n in ('anyhow','libc','serde','serde_json','sha2','tempfile')},compiler=dict(path='/synthetic-rustc',sha256='y'))
        previous=dict(recipe=old['compiler_vectors'](donor),compiler_donor='synthetic-donor')
        recipe=P['compiler_recipe'](self.out,previous,lambda ref:donor)
        self.assertEqual(recipe['tests'],list(R['NATIVE_TESTS']+P['TESTS']))
        self.assertEqual(len(recipe['tests']),23);self.assertEqual(len(recipe['commands']),25)
        native=''.join(v for n,v in self.out.items() if n.endswith('.rs'))
        for selector in recipe['tests']:self.assertIn('fn '+selector.split('::')[-1]+'(',native)

    def test_parser_and_inherited_identity_sources(self):
        for name,body in self.out.items():
            if name.endswith('.py'):ast.parse(body,filename=name)
            else:subprocess.run(['/home/ubuntu/.cargo/bin/rustfmt','--edition','2024','--emit','stdout','--config','skip_children=true'],input=body.encode(),capture_output=True,check=True)
        for name in ('evidence.rs','reproduction.rs','kernel_view.rs'):
            self.assertEqual(self.out[name],self.members[name])
        self.assertEqual(hashlib.sha256(self.out['kernel_view.rs'].encode()).hexdigest(),R['KERNEL_SHA'])
        self.assertIn('"exact_units":ORIGINAL_UNITS',self.out['scan.rs'])

    def test_only_numeric_check_and_metadata_publication(self):
        native=''.join(body for n,body in self.out.items() if n.endswith('.rs'))
        for command in ('libc::renameat','libc::unlink','mod retire;', 'libc::mkdirat','fn apply(', 'fn quarantine(', 'unpacked_reproduction'):
            self.assertNotIn(command,native)
        d=self.out['driver.rs'];self.assertIn('args[0] == "check"',d)
        self.assertIn('control/check/check-plan.json',d)
        self.assertEqual(d.count('reproduction::retained()?;'),1)
        self.assertEqual(d.count('checked_classification(i,'),2)
        for marker in ('let _cycle = lock(CYCLE)?;', 'let _local = lock(LOCAL)?;','checked::base(&plan,boot,&scopes)?;'):
            self.assertIn(marker,d)
        self.assertLess(d.index('scan::gates(ids,'),d.index('pending.persist('))
        self.assertLess(d.index('staging_before == staging('),d.index('pending.persist('))
        self.assertEqual(self.out['checked.rs'].count('libc::linkat('),1)
        self.assertIn('s.put("ledger.json", &bytes)?;',self.out['checked.rs'])
        self.assertIn('s.json(&check_name, &result)?;',self.out['checked.rs'])
        self.assertIn('operator_review(digest, i, 64236678, 64237245)',self.out['checked.rs'])
        self.assertNotIn('577092',self.out['checked.rs'])

    def test_budget_and_effective_roles(self):
        env={};exec(self.out['common.py'],env)
        self.assertEqual((env['PHASES'],env['CPUS'],env['RAM'],env['DISK']),(('build','check'),{20,21},2<<30,512<<20))
        ad=self.out['admit.py']
        for marker in ('duration=240','time.time()+duration+90',"fit['siblings']==[84,85]",'ProtectSystem=strict','ProtectHome=read-only',
                       "writable+' '+'"+str(A['OUT'])+"'",'CAP_DAC_READ_SEARCH CAP_SYS_PTRACE','--check-authorities'):
            self.assertIn(marker,ad)
        self.assertNotIn('else 780',ad)
        self.assertIn("row=capture([str(artifact),'check',plan['path'],plan['sha256']]",self.out['actor.py'])
        for k in ('ledger_device','ledger_inode','ledger_bytes','ledger_mtime_ns','ledger_ctime_ns','check_review','accepted_dry_build'):
            self.assertIn(k,self.out['finish.py'])
        self.assertIn('reproduction_stamps()? == reproduction',self.out['driver.rs'])

    def test_actual_receipt_validator_rejects_synthetic_mutations(self):
        ctx,a,b,m=synthetic_prior();A['prior'](ctx,DRY,BUILD)
        mutations=[(a,'bytes_retired',1),(a,'disposition_authorized',True),(b,'tests_passed',[]),(b,'boot_id','foreign'),
                   (a['pid1_success'],'INVOCATION_ID','foreign'),(b['physical_drain'],'MainPID','1'),
                   (a['dry_review'],'retained_input_bytes_rehashed',20859659246),(a['dry_review'],'selected_shards',[0,1,2,4]),
                   (a['dry_review'],'failed_invocation','foreign'),(a['dry_review']['classification_results']['0'],'candidate_files',0)]
        for target,key,bad in mutations:
            old=copy.deepcopy(target[key]);target[key]=bad
            with self.assertRaises(AssertionError):A['prior'](ctx,DRY,BUILD)
            target[key]=old

    def test_scope_review_mutations(self):
        now=1800000000;stage={'path':'synthetic-stage','sha256':'s'};roster={'path':'synthetic-census','sha256':'c'};exe='f'*64;ledger='e'*64
        r=dict(schema='foundation-264-original-failed-scratch-review-v1',scope='accounts-state/0',run_root=A['RUN'],original_iid=A['IID'],
               run_inode=64236678,work_inode=64237245,target_inode=A['TARGETS'][0],boot_id='synthetic-boot',scope_ledger_sha256=ledger,
               qualified_binary_sha256=exe,recorded_unix_seconds=now-10,check_only=True,disposition_authorized=False,publication_authorized=False,
               reproduction_review=DRY,accepted_owner_roster=roster,staged_launch_review=stage,**dict.fromkeys(A['FLAGS'],True))
        def validate(value):A['facts'](value,0,'synthetic-boot',exe,stage,roster,ledger,now,DRY)
        validate(r)
        bad=dict(original_iid='foreign',boot_id='foreign',run_inode=0,work_inode=0,target_inode=0,scope='unpacked/accounts',
                 scope_ledger_sha256='bad',qualified_binary_sha256='bad',recorded_unix_seconds=now-1800,disposition_authorized=True,
                 publication_authorized=True,checked_review_sha256='h',retirement_authorized_ledger_sha256=ledger,check_only=False,
                 accepted_owner_roster=DRY,staged_launch_review=DRY,reproduction_review=stage,**dict.fromkeys(A['FLAGS'],False))
        for key,value in bad.items():
            with self.subTest(key=key),self.assertRaises(AssertionError):validate(dict(r,**{key:value}))
        with self.assertRaises(AssertionError):validate(dict(r,recorded_unix_seconds=now+1))

if __name__=='__main__':unittest.main()
