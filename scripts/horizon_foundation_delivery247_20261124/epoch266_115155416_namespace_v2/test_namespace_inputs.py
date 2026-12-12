"""Pure synthetic rejection tests; none of these documents authorizes operation."""
from pathlib import Path
import copy, runpy, unittest

M=runpy.run_path(str(Path(__file__).with_name('namespace_inputs.py')))

def ref(path):return dict(path=str(path),sha256='a'*64)

def cp(slot,cursor=188195934302):
    return dict(slot=slot,bank_hash='test-bank',accounts_hash='test-accounts',last_blockhash='test-block',capitalization=1,transaction_count=2,tick_height=3,slot_complete=True,next_write_version=cursor,write_count=0)

def candidate():
    cold=cp(115133733);older=cp(115139016,188211659243);middle=cp(115143762,188224526877);seam=cp(115150480,188224526878)
    return dict(schema='foundation-266-115155416-retained-source-candidate-v1',bootstrap_slot=115133733,first_slot=115133734,recorded_first_slot=115133734,last_slot=115155416,positions=21683,blocks=17200,skips=4483,
        overlap=dict(first=115133734,last=115150480,positions=16747,blocks=13200,skips=3547,all_ten_checkpoint_fields_required=True,strict_comparison_required=True,comparison_scope='all 16747 overlap positions and every archive record field',checkpoint=seam,intermediate_checkpoint=middle,older_intermediate_checkpoint=older),
        cursor_policy=dict(normalize=False,historical_delta_may_be_applied=False,cold=cold,seam=seam,intermediate=middle,older_intermediate=older),source_inputs=copy.deepcopy(M['PLAN']),new_segment_first_slot=115150481,
        new_segment=dict(first=115150481,last=115155416,positions=4936,blocks=4000,skips=936),new_snapshot_payload_bytes=0,archive_payload_read=False,snapshot_payload_read=False,
        current_replay_verified=False,strict_overlap_verified=False,new_runtime_qualified=False,replay_admitted=False,publication_authorized=False,
        held_identities=[dict(path='/synthetic/'+str(i),kind=k) for i,k in enumerate(['bootstrap','index','index','index','genesis','worker'])])

def closure(c):
    closed={k:ref('/synthetic/'+k) for k in ('terminal','full_poh','strict_overlap','completion','drain','archive','manifest')};c['closed_predecessor']=closed
    invocation=M['PRODUCER'];verifier='b'*32;launch=ref('/synthetic/launch')
    t=dict(schema='foundation-epoch266-115150480-retained-disk-terminal-v1',unit='horizon-qualify-266-115150480-retained-disk-v1.service',launch=copy.deepcopy(M['REGISTRATION']),state='checkpoint-verified',failure=None,producer_drained=True,guard_drained=True,producer=dict(Result='success',ExecMainStatus='0'),bootstrap_slot=115133733,first_recorded_slot=115133734,last_slot=115150480,recorded_positions=16747,invocation_id=invocation,publication_authorized=False,
        private_output=dict(archive=closed['archive'],manifest=closed['manifest'],bootstrap_checkpoint=c['cursor_policy']['cold'],terminal_checkpoint=c['cursor_policy']['seam']))
    f=dict(schema='foundation-epoch266-115150480-independent-private-poh-v1',producer_invocation=invocation,verifier_invocation=verifier,full_poh_verified=True,positions=16747,blocks=13200,skipped_slots=3547,launch=launch,terminal=closed['terminal'],archive=closed['archive'],manifest=closed['manifest'],publication_authorized=False)
    s=dict(schema='foundation-epoch266-115150480-strict-retained-overlap-v1',successor_invocation=invocation,successor_full_poh=closed['full_poh'],strict_overlap_accepted=True,first_slot=115133734,last_slot=115143762,positions=10029,blocks=7400,skipped_slots=2629,raw_write_start=188195934302,raw_write_end_exclusive=188224526877,normalized_sha256='c'*64,successor=closed['terminal'],successor_archive=closed['archive'],publication_authorized=False)
    complete=dict(f,schema='foundation-epoch266-115150480-independent-private-full-and-overlap-v1',full_poh=closed['full_poh'],strict_overlap=closed['strict_overlap'],strict_overlap_verified=True,overlap_positions=10029)
    d=dict(verifier_invocation=verifier,completion=closed['completion'],launch=launch,guarded_producer_closed=True,pid1_success_cursor='s=synthetic-only',publication_authorized=False)
    return dict(terminal=t,full_poh=f,strict_overlap=s,completion=complete,drain=d)

def accepted():
    proposal=ref(M['COMPILER']/'output/source-candidate.json')
    output=proposal['sha256']+' '+proposal['path']+'\n'
    tests='\n'.join('test tests::'+n+' ... ok' for n in M['TESTS'])+'\n6 passed; 0 failed; 0 ignored;'
    b=dict(invocation_id='d'*32,proposal=proposal,command_results=[dict(phase=p,exit_code=0,stdout=output if p=='actual-source-validation' else '') for p in ('test-compile','tests','source-compile','actual-source-validation')])
    a=dict(b,schema='foundation-266-115155416-retained-source-build-v1',build_checkout_revision=M['SOURCE_REV'],source_hashes={M['SOURCE_PATH']:M['SOURCE_SHA']},cgroup_drained=True,pid1_success='s=synthetic-only',actual_source_validation_succeeded=True,tests_passed=True,normal_test_count=6,publication_authorized=False,test_output=tests,actual_source_validation_output=output)
    return a,b,dict(owner=dict(InvocationID=b['invocation_id']))

class Inputs(unittest.TestCase):
    def reject(self,fn,*args):
        with self.assertRaises((AssertionError,KeyError,TypeError,ValueError)):fn(*args)

    def test_candidate_accepts_exact_retained_counts_and_rejects_scope_drift(self):
        c=candidate();M['validate_candidate'](c)
        for key in ('bootstrap_slot','first_slot','recorded_first_slot','last_slot','positions','blocks','skips','new_segment_first_slot'):
            other=copy.deepcopy(c);other[key]+=1;self.reject(M['validate_candidate'],other)
        for key in ('positions','blocks','skips','first','last'):
            other=copy.deepcopy(c);other['overlap'][key]+=1;self.reject(M['validate_candidate'],other)

    def test_candidate_rejects_cursor_translation_missing_checkpoint_and_authority(self):
        c=candidate()
        for key in M['CHECKPOINT']:
            other=copy.deepcopy(c);del other['cursor_policy']['seam'][key];self.reject(M['validate_candidate'],other)
        for key in ('normalize','historical_delta_may_be_applied'):
            other=copy.deepcopy(c);other['cursor_policy'][key]=True;self.reject(M['validate_candidate'],other)
        for key in ('current_replay_verified','strict_overlap_verified','new_runtime_qualified','replay_admitted','publication_authorized'):
            other=copy.deepcopy(c);other[key]=True;self.reject(M['validate_candidate'],other)
        other=copy.deepcopy(c);other['cursor_policy']['cold']['next_write_version']+=1;self.reject(M['validate_candidate'],other)
        other=copy.deepcopy(c);other['held_identities'][-1]=other['held_identities'][0];self.reject(M['validate_candidate'],other)

    def test_all_six_identity_fields_and_each_promised_mount_flag_are_required(self):
        row=dict(device=66305,inode=6292479,size=6491264,ctime_ns=1,mtime_ns=2,uid=0,gid=1000,mode=0o550)
        M['validate_mount'](row,row,M['REQUIRED_FLAGS'])
        for key in M['FIELDS']:
            changed=dict(row);changed[key]+=1;self.reject(M['validate_mount'],row,changed,M['REQUIRED_FLAGS'])
        for flag in M['REQUIRED_FLAGS']:
            self.reject(M['validate_mount'],row,row,M['REQUIRED_FLAGS']-{flag})
        bad=dict(row,mode=0o750);self.reject(M['validate_mount'],bad,bad,M['REQUIRED_FLAGS'])

    def test_build_rejects_foreign_source_missing_real_validation_and_unclosed_owner(self):
        a,b,l=accepted();M['validate_acceptance'](a,b,l)
        for key,value in [('build_checkout_revision','0'*40),('source_hashes',{}),('cgroup_drained',False),('pid1_success',''),('actual_source_validation_succeeded',False),('tests_passed',False),('normal_test_count',12),('publication_authorized',True),('actual_source_validation_output','')]:
            other=copy.deepcopy(a);other[key]=value;self.reject(M['validate_acceptance'],other,b,l)
        for name in M['TESTS']:
            other=copy.deepcopy(a);other['test_output']=other['test_output'].replace('test tests::'+name+' ... ok','');self.reject(M['validate_acceptance'],other,b,l)
        other=copy.deepcopy(l);other['owner']['InvocationID']='e'*32;self.reject(M['validate_acceptance'],a,b,other)

    def test_real_closure_relationships_reject_partial_or_foreign_evidence(self):
        c=candidate();docs=closure(c);M['validate_closure'](c,docs)
        mutations=[('terminal','launch',ref('/foreign')),('terminal','invocation_id','e'*32),('terminal','producer_drained',False),('terminal','recorded_positions',10029),('full_poh','full_poh_verified',False),('full_poh','positions',16746),('strict_overlap','strict_overlap_accepted',False),('strict_overlap','raw_write_end_exclusive',188224526878),('strict_overlap','normalized_sha256','Z'*64),('completion','strict_overlap_verified',False),('completion','overlap_positions',16747),('drain','guarded_producer_closed',False),('drain','verifier_invocation','f'*32),('drain','pid1_success_cursor','')]
        for doc,key,value in mutations:
            changed=copy.deepcopy(docs);changed[doc][key]=value;self.reject(M['validate_closure'],c,changed)
        for name in docs:
            changed=copy.deepcopy(docs);changed[name]['publication_authorized']=True;self.reject(M['validate_closure'],c,changed)
        changed=copy.deepcopy(docs);changed['terminal']['private_output']['terminal_checkpoint']['next_write_version']+=1;self.reject(M['validate_closure'],c,changed)

    def test_fit_uses_current_native_and_identical_full_projection_without_resource_calls(self):
        import types
        fixture=runpy.run_path(str(Path(__file__).with_name('fixture.py')))
        fn=fixture['fit'];g=fn.__globals__
        basis=dict(capacity=dict(required_disk_bytes=123),owners={'E231':'preserved'})
        receipt=dict(path=str(g['RELEASE']),sha256=g['RELEASE_SHA'])
        calls=[];state={'changed':False}
        def project(c):
            self.assertIs(c,basis);calls.append('project')
            return dict(c),dict(controller='registered',version=2 if state['changed'] and calls.count('project')>1 else 1)
        def live(snapshot,kit,cpu,ram,disk):
            self.assertEqual(snapshot,basis);self.assertEqual(cpu,{60,61})
            self.assertEqual((ram,disk),(3<<30,144<<20));calls.append('live')
            return dict(margins={'disk':1,'hard_ram':2,'available_ram':3})
        def fake_ref(path):
            return dict(path=str(path),sha256=g['FITTER_SHA'] if path==g['FITTER'] else g['PROJECTOR_SHA'])
        g['bound']=lambda r:basis
        g['ref']=fake_ref
        g['runpy']=types.SimpleNamespace(run_path=lambda p: {'live':live} if p==str(g['FITTER']) else {'projected':project})
        result=fn(ref('/synthetic/census'),receipt)
        self.assertEqual(calls,['project','live','project'])
        self.assertEqual(result['release'],receipt)
        self.assertEqual(result['held_ram_fit']['registered_controller_227'],dict(controller='registered',version=1))
        self.reject(fn,ref('/synthetic/census'),dict(receipt,sha256='0'*64))
        calls.clear();state['changed']=True
        self.reject(fn,ref('/synthetic/census'),receipt)

class FailureProvenance(unittest.TestCase):
    def test_failure_capture_requires_bound_invocation_scope_stderr_and_pid1(self):
        import hashlib
        validate=M['validate_failure_capture'];g=validate.__globals__
        original=g['FAILED_STDERR'];synthetic='synthetic failure, never operational evidence'
        g['FAILED_STDERR']=dict(path=original['path'],sha256=hashlib.sha256(synthetic.encode()).hexdigest())
        unit='horizon-qualify-266-115155416-retained-namespace-dec12-v1.service';iid='ea85e4bf60864f0ebb01bf7e1ffb6150'
        row=dict(_PID='1',UNIT=unit,INVOCATION_ID=iid,__CURSOR='s=synthetic-only',_BOOT_ID='a'*32)
        capture=dict(iid=iid,unit=unit,scope=M['FAILED_SCOPE']['sha256'],original_stderr_path=original['path'],original_stderr_sha256=g['FAILED_STDERR']['sha256'],stderr=synthetic,
                     pid1=[dict(row),dict(row,EXIT_CODE='exited',EXIT_STATUS='1'),dict(row,UNIT_RESULT='exit-code')])
        try:
            validate(capture)
            for field,value in [('iid','b'*32),('unit','foreign.service'),('scope','c'*64),('stderr','wrong'),('original_stderr_sha256','d'*64),('pid1',[])]:
                changed=copy.deepcopy(capture);changed[field]=value
                with self.assertRaises(AssertionError):validate(changed)
            for field,value in [('_PID','2'),('INVOCATION_ID','e'*32),('UNIT','foreign'),('__CURSOR',''),('_BOOT_ID','different')]:
                changed=copy.deepcopy(capture);changed['pid1'][0][field]=value
                with self.assertRaises(AssertionError):validate(changed)
            changed=copy.deepcopy(capture);changed['pid1'][1]['EXIT_STATUS']='0'
            with self.assertRaises(AssertionError):validate(changed)
        finally:g['FAILED_STDERR']=original

    def test_failure_binding_rejects_changed_old_evidence_before_read(self):
        validate=M['validate_failure_binding'];g=validate.__globals__;original=g['reference']
        def no_read(*args,**kwargs):raise RuntimeError('unexpected evidence read')
        g['reference']=no_read
        try:
            binding=M['failure_binding']()
            for key in ('old_kit_preserved','old_run_root_preserved','source_recompiled','namespace_qualified'):
                changed=copy.deepcopy(binding);changed[key]=not changed[key]
                with self.assertRaises(AssertionError):validate(changed)
            for key in ('failed_scope','failed_stderr','source_binding','failure_capture'):
                changed=copy.deepcopy(binding);changed[key]['sha256']='0'*64
                with self.assertRaises(AssertionError):validate(changed)
        finally:g['reference']=original

if __name__=='__main__':unittest.main()
