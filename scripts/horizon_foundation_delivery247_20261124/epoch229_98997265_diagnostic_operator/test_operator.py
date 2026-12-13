"""Pure synthetic tests. No services, host assets, report readback, compiler or network."""
from pathlib import Path
from copy import deepcopy
import ast,json,runpy,unittest
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;TREE=HERE.parents[2]
Q=runpy.run_path(str(HERE/'qualify.py'));H=Q['H'];C=Q['C'];E=Q['E'];F=Q['F']
M=runpy.run_path(str(HERE/'prepare.py'));L=Q['LEDGER'];CHAIN=Q['CHAIN']
DONOR=runpy.run_path(str(HERE.with_name('epoch229_98997265_diagnostic_compiler')/'test_compiler.py'))


def reference(p):return dict(path=str(p),sha256='a'*64)


class Operator(unittest.TestCase):
    def admission(self):
        return F['admission'](binary=reference(C['CONTROL']/'diagnostic-ab'),compiler_acceptance=reference(E['BUILD']/'accepted-build.json'),
            executables=E['TOOLS'],report=reference('/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1065/completion.json'),
            fresh_fit=reference(C['CONTROL']/'fresh-fit.json'),deadline=4000,output_device=66305,output_inode=123,revision='b'*40)
    def permit(self):return F['permit'](admission_sha='a'*64,invocation='c'*32,pid=23,ticks=50,service_start=1000,issued=1001,expires=1090)
    def manager(self):
        a=reference(C['CONTROL']/'admission.json')
        row=dict(Q['FIXED'],MainPID='23',InvocationID='c'*32,CPUAffinity='0-1',CapabilityBoundingSet='cap_dac_read_search',
            RuntimeMaxUSec='1min 30s',TemporaryFileSystem='/tmp:rw,size=16M,noswap,nodev,nosuid,mode=1777',
            ExecMainStartTimestampMonotonic='1000000000',User='',Group='',
            ExecStart='{ path='+str(C['CONTROL']/'diagnostic-ab')+' ; argv[]='+str(C['CONTROL']/'diagnostic-ab')+' capture '+a['sha256']+' ; ignore_errors=no ; start_time=synthetic ; }')
        return row,a
    def test_exact_original_admission_formatter(self):
        original=runpy.run_path(str(HERE.with_name('epoch229_98997265_diagnostic_ab')/'prepare.py'))
        a=self.admission()
        expected=original['admission'](binary=a['self_binary'],compiler_acceptance=a['compiler_acceptance'],executables=a['executables'],report=a['completion'],
            fresh_fit=a['fresh_fit'],deadline=a['cadence_deadline'],output_device=a['output_device'],output_inode=a['output_inode'],revision=a['source_revision'])
        self.assertEqual(a,expected);self.assertEqual(F['properties'](),original['properties']())
    def test_full_pricing_and_role_unmodified(self):
        original=HERE.with_name('epoch229_98997265_diagnostic_ab')
        for n in ('fit.py','role229.py','contract.py'):self.assertEqual((HERE/n).read_bytes(),(original/n).read_bytes())
        self.assertEqual((C['RAM'],C['WORK'],C['DISK'],C['LIMIT'],C['CUSTODY']),(512<<20,16<<20,64<<20,90,150))
    def test_effective_manager_all_properties(self):
        row,a=self.manager();self.assertEqual(Q['manager'](row,a),row)
        for key in Q['FIXED']:
            bad=dict(row);bad[key]='foreign'
            with self.assertRaises(AssertionError,msg=key):Q['manager'](bad,a)
        for key,value in [('CPUAffinity','0-2'),('CapabilityBoundingSet','cap_sys_admin'),('RuntimeMaxUSec','91s'),('User','ubuntu'),('Group','ubuntu'),('MainPID','0'),('InvocationID','0'*32),('ExecStart','/foreign')]:
            bad=dict(row);bad[key]=value
            with self.assertRaises(AssertionError,msg=key):Q['manager'](bad,a)
    def test_tmpfs_requires_exact_noswap_private_cap(self):
        Q['tmpfs_options']('/tmp:size=16M,noswap,nodev,nosuid,mode=1777')
        for value in ['/tmp:size=16M,nodev,nosuid,mode=1777','/tmp:size=17M,noswap,nodev,nosuid,mode=1777','/other:size=16M,noswap,nodev,nosuid,mode=1777']:
            with self.assertRaises(AssertionError):Q['tmpfs_options'](value)
    def test_service_start_is_measured(self):
        row,_=self.manager();self.assertEqual(Q['service_start'](row,1002.5,2002.5),2000)
        for mono in [999,1012]:
            with self.assertRaises(AssertionError):Q['service_start'](row,mono,2002.5)
    def test_permit_bounds(self):
        self.permit()
        for value in [dict(issued=1016),dict(expires=1070),dict(expires=1091),dict(pid=1),dict(ticks=0)]:
            kw=dict(admission_sha='a'*64,invocation='c'*32,pid=23,ticks=50,service_start=1000,issued=1001,expires=1090);kw.update(value)
            with self.assertRaises(AssertionError):F['permit'](**kw)
    def test_window_keeps_complete_headroom(self):
        C['window'](4000,3759)
        with self.assertRaises(AssertionError):C['window'](4000,3760)
    def test_render_is_pure_and_preserves_artifact(self):
        compiler=dict(acceptance=reference(E['BUILD']/'accepted-build.json'),artifact=reference(E['BUILD']/'output/diagnostic-ab'),source_revision='d'*40)
        spec=M['spec_for'](TREE,'b'*40,self.admission()['completion'],compiler)
        files,review=M['render'](spec,Path('/synthetic/new-stage'))
        self.assertFalse(review['actor_started']);self.assertEqual(review['compiler_acceptance'],compiler['acceptance'])
        plan=json.loads(files['deployment-plan.json']);artifact,=[r for r in plan['members'] if r['name']=='diagnostic-ab']
        self.assertEqual(artifact['source'],compiler['artifact']['path']);self.assertEqual(artifact['mode'],0o555)
        for n,b in files.items():
            if n.endswith('.py'):ast.parse(b)
    def fixture(self):
        permit=self.permit();a=reference(C['CONTROL']/'admission.json')
        names=L['BASE']|{f'public-key-0.der',f'signature-0.bin',f'signature-0-stdout.txt',f'signature-0-stderr.txt',f'signature-0-verification.json'}
        files={n:dict(reference(C['CONTROL']/'output'/n),bytes=10,identity=[1,2,10]) for n in names}
        capture=dict(schema='foundation-229-98997265-ab-capture-v1',admission_sha256=a['sha256'],permit=permit,
            old_invocation=L['OLD_IID'],old_unit=L['OLD_UNIT'],boot=H['BOOT'],slot=98997265,entry_from_parent=420,
            block_transaction_from_parent=438,instruction=0,completed_at=1020,verified_signatures=[dict(ordinal=0,signature=F['SIG'])],
            journal=files['journal.jsonl'],journal_review=files['journal-review.json'],rpc_response=files['rpc-response.json'],signed_wire=files['signed-transaction.bin'],
            program_ids=['Vote111111111111111111111111111111111111111'],instruction_accounts=[[1]],instruction_data_hex=['01'],header=[1,0,1])
        capture.update({k:False for k in L['DENIALS']})
        docs={n:{} for n in names if n.endswith('.json')};docs['capture.json']=capture
        docs['journal-intent.json']=dict(boot=H['BOOT'],invocation=L['OLD_IID'],unit=L['OLD_UNIT'],start_us=1797199609572874,end_us=1797199669629464,
            max_rows=64,raw_cap=2<<20,deadline_seconds=15,admission_sha256=a['sha256'],permit=permit)
        for n in ('journal-command.json','rpc-command.json','signature-0-verification.json'):docs[n]=dict(exit=0,limited=False,timed_out=False)
        docs['rpc-intent.json']=dict(url=F['URL'],request=files['rpc-request.json'],admission_sha256=a['sha256'],requests=1,retries=0,redirects=0,
            response_cap=256<<10,timeout_seconds=20,proxies=False,authorization_header=False)
        docs['rpc-request.json']=F['request']()
        docs['journal-review.json']=dict(signature_to_trace_binding_proven=False,canonical_parent_rows=1,parent_rows=1,rows=2,worker_rows=[{}],distinct_worker_messages=['synthetic'])
        return capture,a,permit,files,docs
    def test_complete_successful_output_joins(self):
        fixture=self.fixture();self.assertEqual(L['validate'](*fixture),fixture[0])
    def test_output_does_not_claim_cause_or_repair(self):
        for key in L['DENIALS']:
            args=deepcopy(self.fixture());args[0][key]=True
            with self.assertRaises(AssertionError):L['validate'](*args)
    def test_missing_foreign_or_changed_output_refused(self):
        for mutation in [lambda x:x[3].pop('signed-transaction.bin'),lambda x:x[3].update(foreign={}),
                         lambda x:x[0].update(old_invocation='f'*32),lambda x:x[0].update(completed_at=1091),
                         lambda x:x[0]['verified_signatures'][0].update(signature='foreign'),
                         lambda x:x[4]['rpc-command.json'].update(exit=1),lambda x:x[4]['rpc-intent.json'].update(retries=1),
                         lambda x:x[4]['journal-review.json'].update(canonical_parent_rows=2)]:
            args=deepcopy(self.fixture());mutation(args)
            with self.assertRaises(AssertionError):L['validate'](*args)
    def test_recursive_reference_custody(self):
        args=self.fixture();ref=args[3]['signed-message.bin'];L['bound_refs']({'nested':[ref]},args[3])
        changed=deepcopy(ref);changed['sha256']='f'*64
        with self.assertRaises(AssertionError):L['bound_refs']({'nested':[changed]},args[3])
    def chain_fixture(self):
        d=DONOR['Compiler']();spec,accepted=d.accepted();build=E['BUILD'];r=reference
        result={k:v for k,v in accepted.items() if k not in ('pid1_success','physically_drained')}
        result.update(source=r(build/'sources.json'),source_revision=spec['revision'],report=spec['report'],admission=r(build/'admission.json'),permit=r(build/'launch.json'))
        drain=dict(pid1_success='s=synthetic-only',unit=spec['unit'],exit=r(build/'exit.json'),build=r(build/'output/build.json'),launch=r(build/'launch.json'),
            invocation_id=accepted['invocation_id'],physically_drained=True,publication_authorized=False,namespace_drained=dict(matching_mounts=[],consumers=[],namespace_pids=[],namespace_handles=[]),finished=1020)
        accepted=dict(result,build=drain['build'],launch=drain['launch'],verified_drain=r(build/'verified-drain.json'),pid1_success=drain['pid1_success'],physically_drained=True)
        exited=dict(unit=spec['unit'],exit=0,admission=result['admission'],launch=drain['launch'],stdout=r(build/'stdout.log'),stderr=r(build/'stderr.log'))
        launch=dict(admission=result['admission'],owner=dict(InvocationID=accepted['invocation_id']),authorized=1001,start_ticks=5,private_namespace=dict(inode=7))
        admission=dict(deployment_plan_sha='e'*64,seal=r(build/'deployment-seal-receipt.json'),source=result['source'],actor=r(build/'actor.py'),
            compiler_acceptance=None,report=spec['report'],rpc=E['CAPTURES'],mode='build',unit=spec['unit'],ram_bytes=1<<30,persistent_bytes=128<<20,
            duration_seconds=120,publication_authorized=False,replay_admitted=False,source_qualified=False,private_tmpfs_in_memory=True,created=1000,evidence=dict(deadline=2000))
        return accepted,result,drain,exited,launch,admission,spec,'e'*64
    def test_actual_qualified_compiler_metadata_chain(self):
        b=E['BUILD'];qualified=json.loads((HERE/'qualified-compiler.json').read_bytes())
        def doc(n):
            path=b/n;ref=H['ref'](path)
            if n=='accepted-build.json':self.assertEqual(ref,qualified['acceptance'])
            if n=='verified-drain.json':self.assertEqual(ref,qualified['drain'])
            return H['read'](ref)
        accepted=doc('accepted-build.json');result=doc('output/build.json');drain=doc('verified-drain.json')
        spec=doc('sources.json');admission=doc('admission.json');launch=doc('launch.json');exited=doc('exit.json')
        CHAIN['links'](accepted,result,drain,exited,launch,admission,spec,admission['deployment_plan_sha'])
        self.assertEqual(accepted['artifact'],qualified['artifact'])
        self.assertEqual(spec['members'],json.loads((HERE/'compiler-members.json').read_bytes()))

    def test_whole_compiler_chain(self):
        with patch.dict(CHAIN['links'].__globals__,ref=reference):CHAIN['links'](*self.chain_fixture())
    def test_compiler_chain_rejects_dropped_links(self):
        for index,key,value in [(2,'physically_drained',False),(2,'namespace_drained',dict(consumers=[1])),(3,'exit',1),(4,'start_ticks',0),
                                (5,'private_tmpfs_in_memory',False),(1,'permit',dict(path='/foreign',sha256='a'*64)),(0,'tests_passed',False)]:
            args=deepcopy(self.chain_fixture());args[index][key]=value
            with patch.dict(CHAIN['links'].__globals__,ref=reference),self.assertRaises(AssertionError):CHAIN['links'](*args)
    def test_later_report_does_not_require_build_rerun(self):
        src=(HERE/'chain.py').read_text()
        self.assertIn("R['git'](Path(spec['tree']),'merge-base','--is-ancestor',admission['published'],current_tip)",src)
        self.assertNotIn("spec['report']==",src)
        self.assertIn("R['publication'](spec)",src)
    def test_release_and_saved_physical_checks_present(self):
        s=(HERE/'qualify.py').read_text()
        for text in ["P['confirm'](I,census,report,fit)","P['confirm'](I,census,report,fit,saved=True)","I['no_consumers']", "put(HERE/'launch.ready',b'')"]:self.assertIn(text,s)
        self.assertEqual(s.count("subprocess.Popen("),1)
        self.assertIn("--collect-exit-sha",s)


if __name__=='__main__':unittest.main()
