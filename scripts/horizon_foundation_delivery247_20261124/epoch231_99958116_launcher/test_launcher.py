"""Offline launcher contracts and failure sequences. No host probes or launches."""
from pathlib import Path
from unittest.mock import Mock,patch
import ast,copy,hashlib,json,runpy,unittest
HERE=Path(__file__).resolve().parent
T=runpy.run_path(str(HERE/'contract.py'));C=T['C']
D=runpy.run_path(str(HERE.with_name('epoch231_99958116_production')/'test_contract.py'))

def definitions(name,**env):
    tree=ast.parse((HERE/name).read_text())
    selected=ast.Module(body=[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.Import,ast.ImportFrom))],type_ignores=[])
    result=dict(__name__='offline_launcher_test',__file__=str(HERE/name),**env)
    exec(compile(selected,str(HERE/name),'exec'),result)
    return result

def reference(name):return dict(path=str(C['STATE']/name),sha256=hashlib.sha256(name.encode()).hexdigest())
def fixture():
    p=D['profile']();pf=reference('production-preflight.json');actor=reference('production/startup.py')
    accepted=dict(production_actor_qualified=True,accepted=True,replay_started=False,actor=actor,
        profile=C['PROFILE'],guarded_profile=p['lifecycle'],node_exec_binding=D['node_binding']())
    preflight=dict(profile=C['PROFILE'],production_namespace_qualification=reference('accepted-actor.json'))
    quote=dict(capacity=dict(guard_floor_bytes=1<<30,candidate_total_memory_bytes=T['RAM'],candidate_disk_bytes=T['DISK']),focused_231_quote=dict(preflight=pf))
    remote=dict(epoch=231,state='missing')
    a=T['admission'](p,pf,preflight,reference('release.json'),reference('quote.json'),quote,remote,
                     reference('source.json'),reference('fit.json'),'f'*32,1797120000)
    ar=reference('admitted/admission.json');nr=reference('admitted/node_plan.json')
    bindings=[dict(path=r['path'],destination=r['path'],kind='metadata',sha256=r['sha256'],device=1,inode=n,
                   size=2000,mtime_ns=1,ctime_ns=1,uid=0,gid=1000,mode=0o440) for n,r in enumerate((ar,nr),10)]
    return p,pf,preflight,quote,remote,a,ar,nr,accepted,actor,bindings

class Launcher(unittest.TestCase):
    def test_exact_admission_and_compiled_node_plan(self):
        p,pf,preflight,q,remote,a,ar,nr,accepted,actor,bindings=fixture()
        self.assertEqual(a['schema'],'jetstreamer-epoch231-adjacent-admission-v1')
        self.assertEqual((a['first_slot'],a['last_slot']),(99919375,99958116))
        self.assertTrue(a['actual_guard_and_owner_qualified']);self.assertFalse(a['publication_authorized'])
        plan=T['node_plan'](p,ar,a)
        self.assertEqual(set(plan),set(p['node_plan_inputs'])|{'schema','producer_unit','run_root','node_sha256','admission','minimum_free_bytes'})
        self.assertEqual(plan['worker'],p['worker'])
        for field,value in [('candidate_total_memory_bytes',192<<30),('candidate_disk_bytes',20<<30),('guard_floor_bytes',0)]:
            bad=copy.deepcopy(q);bad['capacity'][field]=value
            with self.assertRaises(ValueError):T['admission'](p,pf,preflight,ar,nr,bad,remote,ar,ar,'b'*32,1)
        for bad in ({'epoch':230,'state':'missing'},{'epoch':231,'state':'ready-pair'}):
            with self.assertRaises(ValueError):T['admission'](p,pf,preflight,ar,nr,q,bad,ar,ar,'b'*32,1)
    def test_normal_actor_exact_argv_and_twenty_views(self):
        p,pf,preflight,q,remote,a,ar,nr,accepted,actor,bindings=fixture()
        s=T['startup'](p,accepted,actor,{'path':'helper','sha256':C['MOUNT_HELPER_SHA']},ar,a,nr,bindings,'b'*32,{'inode':1},{'inode':2})
        self.assertEqual(s['argv'],[p['node']['path'],'231',str(C['ROOT']/'ledger'),'--verify',
            '--checkpoint-continuation-plan='+nr['path'],'--checkpoint-continuation-plan-sha256='+nr['sha256']])
        self.assertEqual(s['profile']['file_bindings'][:18],p['readonly_bindings'])
        self.assertEqual(len(s['profile']['file_bindings']),20)
        self.assertEqual(s['properties']['MemoryMax'],str(192<<30))
        self.assertEqual(s['properties']['AllowedCPUs'],'16-19')
        self.assertIn('size=96G,noswap',s['properties']['TemporaryFileSystem'])
        self.assertIn(s['node_exec_binding']['path'],s['properties']['NoExecPaths'].split())
        for k,v in [('production_actor_qualified',False),('replay_started',True),('accepted',False),('actor',ar),('guarded_profile',{})]:
            with self.subTest(k=k),self.assertRaises((ValueError,KeyError)):
                T['startup'](p,accepted|{k:v},actor,{'sha256':C['MOUNT_HELPER_SHA']},ar,a,nr,bindings,'b'*32,{}, {})
    def test_registration_requires_real_owned_process(self):
        p,*_=fixture();owner=dict(Id=C['UNIT'],InvocationID='a'*32,MainPID='42',ActiveState='active',AllowedCPUs='16-19',MemoryMax=str(192<<30),MemorySwapMax='0')
        proof=reference('bootstrap-proof/'+owner['InvocationID']+'.json');ref=reference('test')
        def record(row):return T['registration'](p,row,ref,ref,ref,ref,ref,ref,ref,proof,ref)
        r=record(owner);self.assertEqual(r['kind'],'epoch231-private-hourly-checkpoint');self.assertEqual(r['startup_bootstrap_proof'],proof)
        for field,value in [('Id','foreign'),('InvocationID','foreign'),('MainPID','0'),('ActiveState','inactive'),('AllowedCPUs','16-18'),('MemoryMax','1'),('MemorySwapMax','1')]:
            with self.subTest(field=field),self.assertRaises((ValueError,KeyError)):record(owner|{field:value})
    def test_failure_cannot_claim_replay_did_not_start_after_token(self):
        for token,node in [(None,False),(reference('token'),False),(reference('token'),True)]:
            f=T['failure_state'](None,reference('scope'),reference('admission'),token,node,RuntimeError('fixture'))
            self.assertEqual(f['replay_may_have_started'],token is not None)
            self.assertEqual(f['node_exec_observed'],node);self.assertTrue(f['admission_issued'])
            self.assertNotIn('replay_admitted',f)
        f=T['failure_state'](None,reference('scope'),reference('admission'),None,False,RuntimeError('atomic publish return failed'),True)
        self.assertTrue(f['replay_may_have_started']);self.assertFalse(f['guard_token_publication_confirmed'])
    def test_current_owner_rejects_changed_properties(self):
        row=dict(Id=C['UNIT'],InvocationID='a'*32,MainPID='42',ActiveState='active',AllowedCPUs='16-19',
            MemoryMax=str(192<<30),MemorySwapMax='0',ControlGroup='/system.slice/'+C['UNIT'],ControlPID='0')
        mod=definitions('launch.py',I=dict(props=lambda *a:dict(row),namespace=lambda x:dict(inode=1)),UNIT=C['UNIT'],OWNER='fields')
        self.assertEqual(mod['actor_owner']()['pid'],42)
        for k,v in [('Id','foreign'),('InvocationID','x'),('AllowedCPUs','16'),('MemoryMax','2'),('MemorySwapMax','1'),('ControlGroup','bad'),('ControlPID','1')]:
            before=row[k];row[k]=v
            with self.subTest(k=k),self.assertRaises(AssertionError):mod['actor_owner']()
            row[k]=before
    def test_physical_closure_precedes_guard_retirement(self):
        calls=[]
        i=dict(closed=lambda _:True,run=lambda *a,**kw:calls.append(('run',a)),until=lambda f,t:f(),
            no_consumers=lambda *a:(calls.append(('consumers',a)) or {}),props=lambda *a:dict(ActiveState='inactive',Job=''))
        m=definitions('lifecycle.py',I=i,C=C,UNIT=C['UNIT'],GUARD=C['GUARD_UNIT'],TIMER='fixture.timer')
        m['timer_active']=lambda:dict(ActiveState='active',Unit=C['GUARD_UNIT'])
        closed=m['physical_close'](dict(private_mount_namespace={'inode':1}),True)
        self.assertEqual([a[0] for a in calls],['consumers','run','consumers'])
        self.assertLessEqual(closed['producer_drained_monotonic_usec'],closed['protection_retired_monotonic_usec'])
        calls.clear();i['no_consumers']=Mock(side_effect=RuntimeError('retained namespace'))
        with self.assertRaises(RuntimeError):m['physical_close'](None,True)
        self.assertEqual(calls,[])
    def test_build_chain_requires_actual_pid1_and_all_references(self):
        base=Path('/offline/native');r=lambda n:dict(path=str(base/n),sha256=hashlib.sha256(n.encode()).hexdigest())
        build=dict(invocation_id='a'*32,admission=r('admission.json'),artifact=r('binary'),source_revision='b'*40,tests_passed=True,publication_authorized=False)
        accepted=build|dict(launch=r('launch.json'),native_build=r('output/build.json'),pid1_success='s=actual')
        launch=dict(admission=r('admission.json'),owner=dict(InvocationID='a'*32,ControlGroup='/system.slice/build.service',MainPID='42'))
        admission=dict(unit='build.service',publication_authorized=False)
        drain=dict(unit='build.service',invocation_id='a'*32,launch=r('launch.json'),build=r('output/build.json'),physically_drained=True,publication_authorized=False,pid1_success='s=actual')
        docs={str(base/'launch.json'):launch,str(base/'output/build.json'):build,str(base/'admission.json'):admission,str(base/'verified-drain.json'):drain}
        h=dict(bound=lambda ref:copy.deepcopy(docs[ref['path']]),reference=lambda path:r(Path(path).name),
            clean_success=Mock(return_value='s=actual'),drained=Mock())
        m=definitions('controls.py');ref=r('accepted-build.json')
        self.assertEqual(m['build_chain'](h,ref,accepted,'c'*32),r('verified-drain.json'))
        h['clean_success'].assert_called_with('build.service','a'*32,'c'*32);h['drained'].assert_called_with('build.service')
        for doc,key,value in [(launch['owner'],'InvocationID','f'*32),(launch['owner'],'ControlGroup','foreign'),(build,'tests_passed',False),
                              (drain,'physically_drained',False),(drain,'invocation_id','f'*32),(drain,'pid1_success','s=foreign'),(admission,'publication_authorized',True)]:
            before=copy.deepcopy(doc[key]);doc[key]=value
            with self.subTest(key=key),self.assertRaises(AssertionError):m['build_chain'](h,ref,accepted,'c'*32)
            doc[key]=before
        h['clean_success'].return_value='s=foreign'
        with self.assertRaises(AssertionError):m['build_chain'](h,ref,accepted,'c'*32)
        h['clean_success'].return_value='s=actual';h['drained'].side_effect=AssertionError('running')
        with self.assertRaises(AssertionError):m['build_chain'](h,ref,accepted,'c'*32)
    def test_start_failure_closes_before_any_terminal_watcher(self):
        p,pf,preflight,q,remote,a,ar,nr,accepted,actor,bindings=fixture()
        from types import SimpleNamespace
        ready=dict(pid=42,invocation_id='a'*32,private_mount_namespace={'inode':2})
        for fail in ('guard_start','token','native_exec'):
            calls=[];saved={}
            def save(path,body,*args):
                saved[str(path)]=copy.deepcopy(body)
                return dict(path=str(path),sha256=hashlib.sha256(str(path).encode()).hexdigest())
            io=dict(namespace=lambda _:dict(inode=1),save=save,identity=lambda _:dict(device=1,inode=3,size=20,mtime_ns=1,ctime_ns=1,uid=0,gid=1000,mode=0o440),
                run=lambda *args,**kw:calls.append(('run',args)),until=lambda f,t:f(),success=lambda *a:None,closed=lambda _:True)
            life=dict(guard_start=lambda *a:None,first_guard=lambda:(reference('sample'),dict(guard_invocation_id='c'*32)),
                physical_close=lambda *args:(calls.append(('close',args)) or {'physically_drained':True}))
            token={'token':lambda *a:reference('token')}
            m=definitions('launch.py',T=T,C=C,I=io,L=life,F={'check_fit':lambda *a,**kw:{}},TOKEN=token,
                STATE=C['STATE'],ROOT=C['ROOT'],UNIT=C['UNIT'],GUARD=C['GUARD_UNIT'],WATCHER=C['WATCHER'])
            m['Path']=lambda _:SimpleNamespace(read_text=lambda:'b'*32)
            m['ops']=lambda:{};m['directories']=lambda:None;m['actor_owner']=lambda:ready
            m['actual_node']=Mock(side_effect=RuntimeError('native exec fixture'))
            if fail=='guard_start':life['guard_start']=Mock(side_effect=RuntimeError('guard fixture'))
            if fail=='token':token['token']=Mock(side_effect=RuntimeError('token return fixture'))
            release=dict(retained231_99958116=dict(mount_helper={'path':'helper','sha256':C['MOUNT_HELPER_SHA']}))
            with self.subTest(fail=fail),self.assertRaises(RuntimeError):
                m['start'](reference('release'),release,p,pf,preflight,accepted,{'actor':actor},reference('quote'),q,remote)
            failure=saved[str(C['STATE']/'failed-startup.json')]['failure']
            self.assertEqual(failure['replay_may_have_started'],fail!='guard_start')
            self.assertEqual([x[0] for x in calls],['run','close'])
            self.assertIn('bootstrap',calls[0][1]);self.assertTrue(calls[-1][1][1])
            self.assertNotIn(str(C['STATE']/'cadence-registration.json'),saved)

    def test_no_replace_install_fails_before_host_call_for_wrong_destination(self):
        m=definitions('install_preflight.py',CUSTODY=C['STATE']/'preflight-custody-dec13-v1',STATE=C['STATE'],NAMES=('production-preflight.json','fresh-terminal-metadata.json'))
        with patch.object(m['ctypes'],'CDLL',side_effect=RuntimeError('must not execute')) as call:
            for source,dest in [(Path('/wrong'),C['STATE']/'production-preflight.json'),
                (m['CUSTODY']/'production-preflight.json',C['STATE']/'wrong'),
                (m['CUSTODY']/'production-preflight.json',C['STATE']/'fresh-terminal-metadata.json')]:
                with self.assertRaises(AssertionError):m['rename_no_replace'](source,dest)
            call.assert_not_called()
    def test_deployment_coverage_and_frozen_actor_unchanged(self):
        m=runpy.run_path(str(HERE/'prepare_deployment.py'))
        self.assertEqual(set(m['RUNTIME']),set(T['OPERATOR_FILES']))
        self.assertEqual(set(T['OPERATOR_FILES']),{p.name for p in HERE.glob('*.py')} - {'test_launcher.py'})
        import subprocess
        repo=HERE.parents[2]
        for name in m['PRODUCTION']:
            expected=subprocess.check_output(['git','-c','safe.directory='+str(repo),'-C',str(repo),'show',
                '1170b252196153ae2a96c48c34351769e29671ef:scripts/horizon_foundation_delivery247_20261124/epoch231_99958116_production/'+name])
            self.assertEqual((T['PRODUCTION']/name).read_bytes(),expected)
    def test_automatic_handoff_keeps_full_and_strict_limits(self):
        v=runpy.run_path(str(HERE/'prepare_verification.py'));units=v['render']('a'*64)
        self.assertEqual(set(units),{T['DISPATCH'],T['COLLECTION']})
        self.assertIn('dispatch '+'a'*64,units[T['DISPATCH']]);self.assertIn(' collect',units[T['COLLECTION']])
        src=(HERE/'launch.py').read_text();self.assertIn("OnSuccess=T['DISPATCH']",src)
        self.assertIn("monitor-retained231-99958116-terminal",src)
        self.assertIn('timeout_seconds=7200,memory_bytes=16<<30', (HERE/'prepare_verification.py').read_text())
    def test_source_parses_and_no_implicit_operations(self):
        for p in HERE.glob('*.py'):ast.parse(p.read_text(),filename=str(p))
        for name in ('contract.py','controls.py','launch.py','install_preflight.py','seal_release.py','finish_controls.py'):
            tree=ast.parse((HERE/name).read_text())
            for node in tree.body:
                if isinstance(node,ast.Expr) and isinstance(node.value,ast.Call):
                    self.fail('unconditional top-level call in '+name)

if __name__=='__main__':unittest.main()
