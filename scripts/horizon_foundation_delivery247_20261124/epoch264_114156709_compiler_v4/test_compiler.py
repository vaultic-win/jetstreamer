"""Offline receipt joins only. Synthetic future receipts never authorize work."""
from pathlib import Path
from unittest.mock import patch
import ast,copy,hashlib,json,runpy,unittest
HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'contract.py'));P=runpy.run_path(str(HERE/'prepare.py'));B=runpy.run_path(str(HERE/'build.py'))

def fixture(registered=False,enrolled=False):
    docs={}
    def real(r):
        path=Path(r['path']);raw=path.read_bytes()
        assert hashlib.sha256(raw).hexdigest()==r['sha256'] and path.stat().st_uid==0 and not path.stat().st_mode&0o222
        v=json.loads(raw);docs[r['path']]=v;return v
    def actual(path):
        raw=Path(path).read_bytes();r=C['pin'](path,hashlib.sha256(raw).hexdigest());real(r);return r
    builds=C['BUILDS'];drains={}
    for role,ref in builds.items():
        b=real(ref);real(b['launch']);real(b['native_build']);real(docs[b['launch']['path']]['admission'])
        drains[role]=actual(Path(ref['path']).parent/'verified-drain.json')
    for name in ('PREPARED','REVIEW','SEALED','PREVIOUS','RELEASE','NATIVE_RELEASE','DENIAL','HANDOFF'):real(C[name])
    release=docs[C['RELEASE']['path']];receipts={}
    for epoch,row in release['joint_dispatches'].items():
        real(row['scope']);real(row['installation']);receipts[epoch]=copy.deepcopy(row)
    packet=dict(builds=builds,review=dict(builds=builds,drains=drains,terminal_refs={}),registrations={},receipts=receipts)
    folder='/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1028/'
    ref=C['pin'](folder+'completion.json','a'*64);configref=C['pin'](folder+'reporting-config.json','b'*64);fleetref=C['pin'](folder+'fleet.json','c'*64)
    report=dict(controls=builds,configuration=configref,fleet=fleetref)
    config=dict(previous_completion=C['PREVIOUS'],after231_dispatches=packet,live_diagnostics={},**{r+'_acceptance':v for r,v in builds.items()})
    fleet=dict(schema='jetstreamer-horizon-campaign-fleet-v1',first_epoch=201,last_epoch=300,publication_authorized=False,active=[])
    docs.update({ref['path']:report,configref['path']:config,fleetref['path']:fleet})
    spec=dict(schema='foundation-264-source-compiler-v4-inputs-v1',mode='compile',report=ref,dispatch_release=C['RELEASE'],native_release=C['NATIVE_RELEASE'],registration231=None,denial231=C['DENIAL'],cpus=[8,9],ram_bytes=1<<30,persistent_bytes=128<<20,duration_seconds=120,publication_authorized=False,
        source_tree=str(HERE.parents[2]),operator_hashes={n:hashlib.sha256((HERE/n).read_bytes()).hexdigest() for n in P['FILES']})
    if registered:
        registration=C['pin'](C['E231']/'cadence-registration.json','d'*64);producer=C['pin'](C['E231']/('producer-release-'+'e'*64+'.json'),'e'*64);admission=C['pin'](C['E231']/'admitted/admission.json','f'*64)
        spec.update(registration231=registration,denial231=None)
        docs[registration['path']]=dict(epoch=231,kind='epoch231-private-hourly-checkpoint',unit=C['UNIT231'],profile=C['PROFILE231'],dispatch_release=C['RELEASE'],canonical_epoch_publication_authorized=False,invocation_id='1'*32,main_pid=999,producer_control_release=producer,admission=admission)
        docs[producer['path']]=dict(schema='foundation-231-99958116-width-producer-release-v1',verification_release=C['RELEASE'],original_collector=builds['collector'],source_revision='e52553e48fd3be46d680eee16fdfed5a1753b62f')
        docs[admission['path']]=dict(dispatch_release=C['RELEASE'],producer_control_release=producer,profile=C['PROFILE231'],admitted=True)
        if enrolled:
            packet['registrations']={'231':registration};packet['receipts']['231']=dict(registration=registration,release=C['RELEASE']);config['live_diagnostics']['231']=registration
            fleet['active']=[dict(epoch=231,launch_receipt=registration['path'],launch_receipt_sha256=registration['sha256'],producer=dict(Id=C['UNIT231'],InvocationID='1'*32,ActiveState='active'))]
    return spec,docs,lambda r:copy.deepcopy(docs[r['path']])

class Compiler(unittest.TestCase):
    def test_exact_v4_cohort_with_verified_absence(self):
        s,d,read=fixture();x=C['cohort'](s,read);self.assertIsNone(x['registration']);self.assertEqual(x['builds'],C['BUILDS'])
    def test_genuine_accepted_v1028_cohort(self):
        s,_,_=fixture();s['report']=C['pin']('/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1028/completion.json','7380e6cd5fc55a51f54cda1e72e3a77094e17e25a30e0460dfe5bf7aff801ba5')
        H=runpy.run_path(str(HERE/'common.py'));value=C['cohort'](s,H['bound'])
        self.assertIsNone(value['registration']);self.assertEqual(value['fleet']['sampled_at_utc'],'2026-12-13T03:18:02Z')
    def test_registered_and_post_observation_enrollment(self):
        for enrolled in (False,True):
            s,d,read=fixture(True,enrolled);self.assertEqual(C['cohort'](s,read)['registration']['invocation_id'],'1'*32)
    def test_genuine_v2_release_and_registration_never_execute_operational_checks(self):
        H=runpy.run_path(str(HERE/'common.py'));fn=H['current_release'];realmodule=H['module']
        for registered in (False,True):
            s,_,_=fixture();s['report']=C['pin']('/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1028/completion.json','7380e6cd5fc55a51f54cda1e72e3a77094e17e25a30e0460dfe5bf7aff801ba5')
            if registered:s.update(registration231=C['pin'](C['E231']/'cadence-registration.json','7936ac98654034c32d46d28507ffcb72cb81c888199e573a79f2824c23d729c8'),denial231=None)
            proof=C['cohort'](s,H['bound']);calls=[]
            def onlypure(path,digest):
                self.assertEqual(path,C['WIDTH']/'width_contract.py');self.assertEqual(digest,C['WIDTH_PARSER_SHA'])
                calls.append(path.name);return realmodule(path,digest)
            with patch.dict(fn.__globals__,module=onlypure),patch('subprocess.run',side_effect=AssertionError('no process')),patch('subprocess.check_output',side_effect=AssertionError('no host check')):
                self.assertEqual(fn(proof,s),C['WIDTH_RELEASE'])
            self.assertEqual(calls,['width_contract.py'])
            if registered:self.assertEqual(proof['registration']['invocation_id'],'14166ff3fae64a5ebde694fc14d613bf')
    def test_foreign_width_pair_or_preserved_release_is_rejected(self):
        H=runpy.run_path(str(HERE/'common.py'));fn=H['current_release'];read=H['bound']
        old=read(C['RELEASE']);s=dict(dispatch_release=C['RELEASE']);proof=dict(release=old,registration=None)
        for key,value in [('verification_release',C['NATIVE_RELEASE']),('operator_revision','0'*40),('producer_builds',C['BUILDS'])]:
            def mutated(r):
                v=read(r)
                if r==C['WIDTH_RELEASE']:v=copy.deepcopy(v);v[key]=value
                return v
            with patch.dict(fn.__globals__,bound=mutated),self.assertRaises(AssertionError):fn(proof,s)
    def test_exact_triggered_e264_metadata_proof_and_foreign_iid_rejection(self):
        path=Path('/home/ubuntu/.jetstreamer-private/foundation231-producer-width-v2-root-dec13')/C['WIDTH_PACKAGE']/'after_trigger.py'
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),C['AFTER_TRIGGER_SHA'])
        helper=runpy.run_path(str(path));H=runpy.run_path(str(HERE/'common.py'))
        release=H['bound'](C['RELEASE']);row=release['joint_dispatches']['264'];scope=H['bound'](row['scope'])
        bases=dict(NEW=Path(row['scope']['path']).parent,STATE=C['V']/'horizon264-114149276-retained-private-verification-v3',RUNTIME=C['V']/'horizon264-114149276-retained-disk-v3')
        refs={k:C['pin'](bases[root]/name,digest) for k,(root,name,digest) in helper['PINS'].items()}
        values={k:H['bound'](r) for k,r in refs.items()}
        helper['evidence'](scope,row['scope'],row['installation'],refs,values)
        bad=copy.deepcopy(values);bad['launch']['owner']['InvocationID']='0'*32
        with self.assertRaises(AssertionError):helper['evidence'](scope,row['scope'],row['installation'],refs,bad)
    def test_old_or_mixed_census_refused(self):
        for path in ('/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1027/completion.json','/foreign/completion.json'):
            s,d,read=fixture();s['report']['path']=path
            with self.assertRaises(AssertionError):C['cohort'](s,read)
        s,d,read=fixture();d[s['report']['path']]['controls']=d[C['PREVIOUS']['path']]['controls']
        with self.assertRaises(AssertionError):C['cohort'](s,read)
    def test_role_build_drain_and_selectors_refused(self):
        for role in C['ROLES']:
            for field,value in [('tests_passed',False),('source_revision','0'*40),('invocation_id','0'*32)]:
                s,d,read=fixture();d[C['BUILDS'][role]['path']][field]=value
                with self.subTest(role=role,field=field),self.assertRaises(AssertionError):C['cohort'](s,read)
            s,d,read=fixture();b=d[C['BUILDS'][role]['path']];b['additional_exact_tests'][next(iter(b['additional_exact_tests']))]='running 0 tests'
            with self.assertRaises(AssertionError):C['cohort'](s,read)
            s,d,read=fixture();ref=d[d[s['report']['path']]['configuration']['path']]['after231_dispatches']['review']['drains'][role];d[ref['path']]['physically_drained']=False
            with self.assertRaises(AssertionError):C['cohort'](s,read)
    def test_exact_denial_and_no_unregistered_live_owner(self):
        s,d,read=fixture();d[C['DENIAL']['path']]['admission_issued']=True
        with self.assertRaises(AssertionError):C['cohort'](s,read)
        s,d,read=fixture();f=d[d[s['report']['path']]['fleet']['path']];f['active']=[dict(epoch=231,producer=dict(Id=C['UNIT231'],ActiveState='active'))]
        with self.assertRaises(AssertionError):C['cohort'](s,read)
    def test_wrong_enrolled_iid_and_producer_release_refused(self):
        s,d,read=fixture(True,True);r=d[s['registration231']['path']];r['invocation_id']='2'*32
        with self.assertRaises(AssertionError):C['cohort'](s,read)
        s,d,read=fixture(True,False);r=d[s['registration231']['path']];d[r['producer_control_release']['path']]['verification_release']=C['NATIVE_RELEASE']
        with self.assertRaises(AssertionError):C['cohort'](s,read)
    def test_resource_envelopes_and_cpu_pairs_are_exact(self):
        for key,value in [('cpus',[8,8]),('cpus',[64,65]),('ram_bytes',512<<20),('duration_seconds',121),('persistent_bytes',1)]:
            s,d,read=fixture();s[key]=value
            with self.subTest(key=key),self.assertRaises(AssertionError):C['cohort'](s,read)
    def test_compile_recipe_uses_all_eleven_selectors(self):
        recipe=P['source_recipe'](HERE.parents[2],'compile');self.assertEqual(len(recipe['commands']),4)
        command=recipe['commands'][1];self.assertEqual(len(command['required_selectors']),11)
        output='\n'.join('test '+n+' ... ok' for n in command['required_selectors'])+'\ntest result: ok. 11 passed; 0 failed; 0 ignored;'
        B['validate_tests'](output,command['required_selectors'])
        for bad in (output.replace('11 passed','10 passed'),output.replace(' ... ok',' ... ignored',1)):
            with self.assertRaises(AssertionError):B['validate_tests'](bad,command['required_selectors'])
        self.assertEqual(recipe['commands'][-1]['argv'],[str(C['KIT']/'output/source'),'prepare',str(C['KIT']/'output/static-source.json')])
    def test_render_is_inert_and_sealer_cli_is_exact(self):
        s,d,read=fixture()
        with patch('subprocess.run',side_effect=AssertionError('no execution')),patch('subprocess.check_output',side_effect=AssertionError('no execution')):
            values,review=P['render'](s,Path('/offline/new-stage'),read)
        for name,body in values.items():
            if name.endswith('.py'):ast.parse(body,filename=name)
        self.assertFalse(review['compiler_started']);self.assertIn("'--plan-sha256',PLAN,'--self-sha256',SHA",values['seal.py'].decode())
    def test_close_recipe_is_a_separate_late_service(self):
        r=lambda p:C['pin'](p,'a'*64)
        accepted=dict(mode='compile',tests_passed=True,metadata_qualification_succeeded=True,normal_test_count=11,source_sha256=C['SOURCE_SHA'],physically_drained=True,pid1_success='s=actual',artifact=r(C['KIT']/'output/source'),proposal=r(C['KIT']/'output/static-source.json'))
        recipe=P['source_recipe'](HERE.parents[2],'close',accepted,r('/exact/closure.json'))
        self.assertEqual(recipe['commands'][0]['argv'][1],'close');self.assertEqual(recipe['commands'][0]['argv'][-1],str(C['CLOSE']/'output/source-candidate.json'))
        self.assertNotEqual(C['UNITS']['compile'],C['UNITS']['close'])
        for key in ('tests_passed','physically_drained'):
            bad=dict(accepted,**{key:False})
            with self.assertRaises(AssertionError):P['source_recipe'](HERE.parents[2],'close',bad,r('/exact/closure.json'))
    def test_full_fitter_and_all_startup_controllers_are_retained(self):
        f=(HERE/'fit.py').read_text();a=(HERE/'admit.py').read_text()
        self.assertIn('e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8',f)
        self.assertIn("['live'](projected,kit,set(cpus),ram,disk)",f)
        self.assertIn('foundation231-99958116-retained-startup-width-dec13-v1.scope',a)
        self.assertIn('foundation231-99958116-retained-startup-width-dec13-v2.scope',a)
        self.assertIn('foundation231-99958116-retained-startup-dec13-v1.scope',a)
        self.assertNotIn("pop(",f)
    def test_fresh_census_binds_report_and_exact_registered_process(self):
        F=runpy.run_path(str(HERE/'fit.py'));report=C['PREVIOUS']
        census=dict(completion=report,active_hourly_231_registration=None,owners={})
        F['enrollment'](census,None,None,report)
        H=runpy.run_path(str(HERE/'common.py'));r=C['pin'](C['E231']/'cadence-registration.json','7936ac98654034c32d46d28507ffcb72cb81c888199e573a79f2824c23d729c8');doc=H['bound'](r)
        census.update(active_hourly_231_registration=r,owners={doc['unit']:dict(systemd=dict(InvocationID=doc['invocation_id'],MainPID=str(doc['main_pid'])),process_start_ticks=doc['process_start_ticks'])})
        F['enrollment'](census,doc,r,report)
        for key,value in [('completion',C['RELEASE']),('active_hourly_231_registration',None)]:
            bad=copy.deepcopy(census);bad[key]=value
            with self.assertRaises(AssertionError):F['enrollment'](bad,doc,r,report)
        bad=copy.deepcopy(census);bad['owners'][doc['unit']]['process_start_ticks']+=1
        with self.assertRaises(AssertionError):F['enrollment'](bad,doc,r,report)
        with self.assertRaises(AssertionError):F['enrollment'](census,None,None,report)
    def test_growth_budget_does_not_reserve_closed_work_or_duplicate_inputs(self):
        b=json.loads((HERE/'growth-budget-v2.json').read_bytes())
        self.assertFalse(b['reserved']);self.assertFalse(b['current_fit']);self.assertFalse(b['current_limit_changed'])
        self.assertEqual(b['reclamation_credited_bytes'],0);self.assertEqual(b['shared_held_inputs_incremental_bytes'],0)
        self.assertEqual(b['actual_predecessor_terminal_slot'],114149276)
        self.assertEqual(b['new_tail_increment_bytes'],144781329887)
        self.assertEqual(b['full_successor_latest_slope_bytes'],641315413483)
        self.assertEqual(b['retained_current_archive_and_manifest_bytes'],9467465579)
        for option in b['options']:
            self.assertEqual(option['candidate_incremental_home_bytes'],(option['tree_gib']+10)*(1<<30)+(128<<20))
            self.assertEqual(option['known_overlap_after_verified_scratch_retirement_bytes'],option['candidate_incremental_home_bytes']+b['retained_current_archive_and_manifest_bytes']+b['shared_held_readonly_logical_bytes']+b['old_metadata_allowance_bytes'])
    def test_real_terminal_v3_literal_rejects_prior_schema(self):
        source=(HERE.parents[2]/C['SOURCE']).read_text()
        closure=source.split('fn closure(')[1].split('const HISTORY:')[0]
        self.assertIn('foundation-epoch264-114149276-retained-disk-terminal-v3',closure)
        self.assertNotIn('foundation-epoch264-114149276-retained-disk-terminal-v1',closure)
        self.assertIn('assert!(check(&old_schema).is_err())',source)
    def test_argument_modes_are_exclusive(self):
        parser=P['parser']();base=['review','--mode','compile','--report','/x','a'*64,'--dispatch-release','/r','b'*64,'--native-release','/n','c'*64,'--source-tree','/source','--published-revision','d'*40,'--cpus','8','9','--stage','/stage']
        self.assertTrue(parser.parse_args(base+['--absent231']).absent231)
        self.assertEqual(parser.parse_args(base+['--registration231','/reg','e'*64]).registration231,['/reg','e'*64])

if __name__=='__main__':unittest.main()
