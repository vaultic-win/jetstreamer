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

    def test_actual_three_donor_schemas_match_transition_reconstruction(self):
        # Only specifically approved immutable small JSON metadata; no binaries,
        # source payloads, PID 1 calls, service state, fits or census are read.
        source=Path('/home/ubuntu/.jetstreamer-private/foundation212-264-266-joint-dispatch-control-v4-dec13/scripts/horizon_foundation_delivery247_20261124/joint_dispatch_212_264_266_v4/transition.py')
        raw=source.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),'9e47cb311ac4d005a64f2b25c449345a9aaae20b2f4b0c38162ecca0dbdfc5ea')
        tree=ast.parse(raw);fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='build_links')
        branch=next(n for n in fn.body if isinstance(n,ast.If) and ast.unparse(n.test)=="kind == 'collector'")
        assertion=next(n for n in branch.body if isinstance(n,ast.Assert) and isinstance(n.test,ast.Compare) and isinstance(n.test.left,ast.Name) and n.test.left.id=='b')
        expression=compile(ast.Expression(assertion.test.comparators[0]),str(source),'eval')
        m=definitions('controls.py')
        for kind in ('native','collector','fleet'):
            base=Path('/var/lib/jetstreamer')/('horizon266-115167580-controls-v1020-dec12-v1-'+kind)
            def ref(p):
                meta=p.lstat();self.assertEqual(meta.st_uid,0);self.assertFalse(meta.st_mode&0o222)
                raw=p.read_bytes();self.assertLess(len(raw),4<<20)
                return dict(path=str(p),sha256=hashlib.sha256(raw).hexdigest())
            def read(r):
                path=Path(r['path']);self.assertTrue(path.is_relative_to(base))
                self.assertEqual(ref(path),r);return json.loads(path.read_bytes())
            reference=ref(base/'accepted-build.json')
            self.assertEqual(reference['sha256'],dict(native='91df41ffff0ef85aa0fb0db06c8b88d8f9a8588ebbd8dc9714b50580845fd3a8',collector='1b2c760e426611e3dc043be3e2eaa6c35cc5dff16650e0cdd0d6cb73f5f0b75b',fleet='4566edd27d3221c53938c8ce63a6fed67e218ea99182ddceea59d2b503ee7f5d')[kind])
            accepted=read(reference)
            proof=read(accepted['native_build']);launch=read(accepted['launch'])
            drain_ref=ref(base/'verified-drain.json');drain=read(drain_ref)
            h=dict(bound=read,reference=ref,clean_success=Mock(return_value=drain['pid1_success']),drained=Mock())
            self.assertEqual(m['build_chain'](h,reference,accepted,'offline-schema-comparison',kind),drain_ref)
            if kind=='collector':
                refs={'output/build.json':accepted['native_build'],'launch.json':accepted['launch']}
                other=eval(expression,dict(proof=proof,refs=refs,iid=accepted['invocation_id'],drain=drain,BUILD=accepted['source_revision']))
                self.assertEqual(other,accepted)
                self.assertEqual(other,m['normalized_acceptance'](kind,proof,accepted['launch'],accepted['native_build'],accepted['pid1_success'],accepted['source_revision']))
                self.assertNotIn('admission',accepted)
                for key in ('source_inputs','per_depfile_source_inputs','tests','artifact','additional_exact_tests'):
                    bad=copy.deepcopy(proof);bad[key]={} if isinstance(bad[key],dict) else []
                    try:result=m['normalized_acceptance'](kind,bad,accepted['launch'],accepted['native_build'],accepted['pid1_success'],accepted['source_revision'])
                    except AssertionError:continue
                    self.assertNotEqual(result,accepted,key)
                for key in ('compiled_checkout','final_checkout','invocation_id'):
                    bad=copy.deepcopy(proof);bad[key]='0'*40
                    try:result=m['normalized_acceptance'](kind,bad,accepted['launch'],accepted['native_build'],accepted['pid1_success'],accepted['source_revision'])
                    except AssertionError:continue
                    self.assertNotEqual(result,accepted,key)
                with self.assertRaises((AssertionError,KeyError)):m['build_chain'](h,reference,accepted,'offline-schema-comparison','native')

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
        self.assertIn("monitor-hourly231-99958116-retained-terminal",src)
        self.assertIn('timeout_seconds=7200,memory_bytes=16<<30', (HERE/'prepare_verification.py').read_text())
    def test_pinned_v4_watcher_and_dispatch_sources(self):
        import subprocess
        repo=HERE.parents[2];controls=runpy.run_path(str(HERE/'controls.py'))
        self.assertEqual(controls['PRIVATE'],'cd11aaf27616d08e8a229750a4f1dc4b8e615c45')
        def source(path):
            return subprocess.check_output(['git','--no-replace-objects','-c','safe.directory='+str(repo),
                '-C',str(repo),'show',controls['PRIVATE']+':'+path])
        command='monitor-hourly231-99958116-retained-terminal'
        native=source('tools/singleton211-launch/src/native262/foundation_roster/focused.rs').decode()
        self.assertIn('monitor_command: "'+command+'"',native)
        self.assertIn('hourly.monitor_command',native)
        collector=source('tools/horizon266-overlap-compare/src/main_retained230_next.rs').decode()
        self.assertTrue(any(command in line and 'terminal::monitor_hourly231_99958116_retained(sha)' in line
                            for line in collector.splitlines()))
        self.assertIn("collector['path'],'"+command+"',registration['sha256']",(HERE/'launch.py').read_text())
        self.assertEqual(hashlib.sha256(source(controls['JOINT_SOURCE'])).hexdigest(),
                         'ca8f1bf1be3faad0667934769864ed2f011c03d3b49e85727af56c010a6621da')
        self.assertEqual(hashlib.sha256(source(controls['ENROLLMENT'])).hexdigest(),
                         'c005689553157f6c39889cd535bb852a18b5031f1efebd73e833e8e64b3b982d')
        self.assertEqual(controls['ENROLLMENT'],runpy.run_path(str(HERE/'prepare_verification.py'))['SOURCE'])
        self.assertEqual(T['OPERATOR'].name,'horizon231-99958116-retained-launcher-dec13-v4')
        self.assertTrue(controls['CONTROL_ROOT'].endswith('-dec13-v4-'))

    def test_poh_module_selectors_and_dispatcher_match_compiled_sources(self):
        import re,subprocess
        repo=HERE.parents[2]
        controls=runpy.run_path(str(HERE/'controls.py'))
        def source(path):
            return subprocess.check_output(['git','--no-replace-objects','-c','safe.directory='+str(repo),
                '-C',str(repo),'show',controls['PRIVATE']+':'+path],text=True)
        package=controls['ENROLLMENT'].removesuffix('verify_private.py')
        original=source(package.replace('_v4/','/')+'additional-tests.json')
        current=source(package+'additional-tests.json')
        old='terminal::hourly231_retained_99958116_poh::tests::'
        new='terminal::retained231_99958116_poh::tests::'
        self.assertEqual(original.count(old),7)
        prior=json.loads(original.replace(old,new))
        extra=dict(selector=new+'retained231_finalized_pair_rejects_identity_digest_and_file_drift',ignored=False)
        prior['roles']['collector'].insert(-1,extra)
        self.assertEqual(prior,json.loads(current))
        terminal='tools/horizon266-overlap-compare/src/'
        root=source(terminal+'terminal_retained230_next.rs')
        self.assertIn('#[path = "terminal/hourly231_retained_99958116_poh_v4.rs"]\npub(super) mod retained231_99958116_poh;',root)
        poh=source(terminal+'terminal/hourly231_retained_99958116_poh_v4.rs')
        self.assertIn('mod tests {',poh)
        found=re.findall(r'#\[test\]\s*(#\[ignore[^\]]*\]\s*)?fn (retained231_\w+)\(\)',poh)
        self.assertEqual([dict(selector=new+name,ignored=bool(ignore)) for ignore,name in found],
                         json.loads(current)['roles']['collector'][1:])
        registry=source('tools/singleton211-launch/src/native262/foundation_roster/verification_handoff.rs')
        actor=source(controls['JOINT_SOURCE'])
        self.assertIn(controls['JOINT_SOURCE'],actor)
        self.assertIn('for pin in ["joint_dispatch_212_264_266_v4/dispatch.py"',registry)
        self.assertNotIn('joint_dispatch_212_264_266_v3/dispatch.py',registry)

    def test_terminal_proof_is_bound_to_original_verifier_launch(self):
        sha='ae7ceba77ab60cd30d0f7d66505a8a4717ec324ff5edd328d0971ab689ad0fd1'
        self.assertEqual(hashlib.sha256((HERE/'terminal_dispatch.py').read_bytes()).hexdigest(),sha)
        m=definitions('controls.py',HERE=HERE)
        for e in ('212','264','266'):
            verifier=runpy.run_path(str(HERE/'terminal_dispatch.py'))
            launch=verifier['launch_ref'](e,'a'*64)
            row=dict(scope=reference('dispatch-scope.json'),installation=reference('installation.json'),terminal=launch)
            check=Mock(return_value=row)
            with patch.object(m['runpy'],'run_path',return_value={'check':check}):
                self.assertEqual(m['terminal_row'](e,launch),row)
                check.assert_called_once_with(e,launch)
                for bad in [dict(row,terminal=reference('other')),dict(row,proof=launch),
                            {k:v for k,v in row.items() if k!='scope'}]:
                    check.return_value=bad
                    with self.assertRaises(AssertionError):m['terminal_row'](e,launch)
            with self.assertRaises(AssertionError):m['terminal_row'](e,dict(launch,path='/tmp/foreign'))
        for bad in ('', '227', 264):
            with self.assertRaises(AssertionError):m['terminal_row'](bad,launch)
        for bad in [dict(launch,sha256='a'*63),dict(launch,path='relative'),dict(launch,override=True)]:
            with self.assertRaises(AssertionError):m['terminal_row']('264',bad)

    def test_v4_custody_pins_and_legacy_preservation(self):
        import subprocess
        repo=HERE.parents[2]
        controls=runpy.run_path(str(HERE/'controls.py'))
        def source(path):
            return subprocess.check_output(['git','--no-replace-objects','-c','safe.directory='+str(repo),
                '-C',str(repo),'show',controls['PRIVATE']+':'+path])
        rust=source('tools/horizon266-overlap-compare/src/terminal/hourly231_retained_99958116_poh_v4.rs')
        self.assertEqual(hashlib.sha256(rust).hexdigest(),'1708f15911ee29150093b51bb66dad18644eb0562e22d53fc88f762aec4ca04b')
        self.assertIn(b'51c5c37fc6316bcf175b96c6552c062c741f0dd3117c070bc7841638eb25dd02',rust)
        self.assertIn(b'FINALIZED_SEALED), FINALIZED_SHA, JSON_LIMIT, true',rust)
        self.assertIn(b'original == CAPTURE && sealed == SEAL && bytes == copy',rust)
        self.assertEqual(len(T['OPERATOR_FILES']),16)
        for filename in ('projection_v3.py','preflight.py','lifecycle.py','token.py','launch.py','fit.py'):
            self.assertEqual((HERE/filename).read_bytes(),(HERE.with_name('epoch231_99958116_launcher_v3')/filename).read_bytes())

    def test_guard_timer_signedness_deadline_and_owner(self):
        guard=C['GUARD_UNIT'];timer=guard.removesuffix('.service')+'.timer'
        row=dict(Id=timer,Unit=guard,InvocationID='b'*32,ActiveState='active')
        ops=dict(props=Mock(return_value=row),run=Mock(return_value='t 4000000'))
        life=definitions('lifecycle.py',TIMER=timer,GUARD=guard,I=ops)
        with patch('time.monotonic_ns',return_value=1_000_000_000):
            check=life['timer_window']
            value=check(1_500_000)
            self.assertEqual(value['next_elapse_monotonic_usec'],4_000_000)
            self.assertEqual(value['typed_deadline_reply'],'t 4000000')
            self.assertEqual(value['typed_deadline_query'][-1],'NextElapseUSecMonotonic')
            for raw in ('','4000000','s 3000000','t -1','t 1 2','t 999999','t 1000000','t 2000000','t 18446744073709551615'):
                ops['run'].return_value=raw
                with self.assertRaises(AssertionError,msg=raw):check(1_500_000)
            ops['run'].return_value='t 4000000'
            for key,v in (('InvocationID','c'*32),('Unit','other.service'),('Id','other.timer'),('ActiveState','failed')):
                ops['props'].side_effect=[row,dict(row,**{key:v})]
                with self.assertRaises(AssertionError):check(1_500_000)

    def test_guard_publication_rechecks_identity_and_time(self):
        timer=dict(InvocationID='a'*32,next_elapse_monotonic_usec=4_000_000,observed_monotonic_usec=1_000_000)
        ready=dict(invocation_id='e'*32,pid=111)
        sample_ref=dict(path=str(HERE/'token.py'),sha256=hashlib.sha256((HERE/'token.py').read_bytes()).hexdigest())
        for drift in ('timer','deadline','guard','ok'):
            updated=dict(timer)
            if drift=='timer':updated['InvocationID']='f'*32
            if drift=='deadline':updated['next_elapse_monotonic_usec']+=1
            window=Mock(side_effect=[timer,updated]);guard=dict(InvocationID='b'*32)
            calls=[]
            def save(path,value):
                calls.append(value)
                return dict(path=str(path),sha256=sample_ref['sha256'])
            io=dict(props=Mock(side_effect=[guard,guard if drift!='guard' else dict(InvocationID='c'*32)]),
                    mkdir=Mock(),save=save,read=Mock(return_value={}),ref=Mock())
            code=definitions('token.py',KIT=Path('/unavailable'),I=io,L={'timer_window':window},R={'guard_token':Mock()},GUARD='fixture.service',UNIT='fixture')
            with patch('time.monotonic_ns',return_value=1_000_000_000),patch('os.rename') as rename,patch('os.open',return_value=33),patch('os.fsync'),patch('os.close'):
                args=({},ready,{},sample_ref,{}, {})
                if drift=='ok':
                    code['token'](*args);rename.assert_called_once()
                else:
                    with self.assertRaises(AssertionError):code['token'](*args)
                    rename.assert_not_called()
                self.assertEqual(calls[1]['next_guard_monotonic_usec'],timer['next_elapse_monotonic_usec'])
                self.assertEqual(window.call_count,2)

    def test_source_parses_and_no_implicit_operations(self):
        for p in HERE.glob('*.py'):ast.parse(p.read_text(),filename=str(p))
        for name in ('contract.py','controls.py','launch.py','install_preflight.py','seal_release.py','finish_controls.py'):
            tree=ast.parse((HERE/name).read_text())
            for node in tree.body:
                if isinstance(node,ast.Expr) and isinstance(node.value,ast.Call):
                    self.fail('unconditional top-level call in '+name)

if __name__=='__main__':unittest.main()
