"""Offline source and mocked-control tests. No real host controller is invoked."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
import ast,copy,hashlib,json,runpy,unittest
HERE=Path(__file__).resolve().parent
PROD=HERE.with_name('epoch231_99958116_production')
T=runpy.run_path(str(PROD/'test_rehearsal.py'));C=T['C'];R=T['R']

def definitions(name,**env):
    tree=ast.parse((HERE/name).read_text())
    selected=ast.Module(body=[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.Import,ast.ImportFrom))],type_ignores=[])
    result=dict(__name__='offline_controller_test',__file__=str(HERE/name),**env)
    exec(compile(selected,str(HERE/name),'exec'),result)
    return result

class Controller(unittest.TestCase):
    def test_donor_controls_and_single_capacity_delta(self):
        rows=json.loads((HERE/'donors.json').read_bytes())
        for name,row in rows.items():
            actual=(HERE/name).read_bytes();donor=Path(row['donor']).read_bytes()
            self.assertEqual(hashlib.sha256(donor).hexdigest(),row['donor_sha256'])
            self.assertEqual(hashlib.sha256(actual).hexdigest(),row['sha256'])
            if name=='controls/current_capacity.py':
                self.assertEqual(actual,donor.replace(b'set(cpus) == {0,1,2,3}',b'set(cpus) == {16,17,18,19,26,27}'))
            else:self.assertEqual(actual,donor)
        self.assertEqual(hashlib.sha256((HERE/'mount_namespace.py').read_bytes()).hexdigest(),C['MOUNT_HELPER_SHA'])
    def test_inherited_physical_closure_functions_unchanged(self):
        old=Path('/var/lib/jetstreamer/horizon231-99958116-parent-exec-view-dec12-v3/qualify.py').read_text()
        new=(HERE/'lifecycle.py').read_text()
        def functions(raw):return {n.name:ast.dump(n) for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef)}
        before,after=functions(old),functions(new)
        for name in ('empty_layout','freeze_guard','first_guard'):
            self.assertEqual(before[name],after[name],name)
        self.assertIn("I['props'](TIMER,['Id','ActiveState','Unit','InvocationID'])",new)
    def test_real_actor_and_environment_are_passed(self):
        calls=[];i={'run':lambda *a,**kw:calls.append((a,kw))}
        q=definitions('qualify.py',I=i,KIT=C['REHEARSAL'],UNIT=C['REHEARSAL_UNIT'])
        actor=C['ref'](C['STATE']/'production/startup.py','a'*64)
        scope=dict(properties={'MemoryMax':str(192<<30),'AllowedCPUs':'16-19'},actor=actor,
                   environment={'RAYON_NUM_THREADS':'4','TOKIO_WORKER_THREADS':'2'})
        sr=C['ref'](C['REHEARSAL']/'admitted/startup.json','b'*64)
        q['start'](scope,sr);self.assertEqual(len(calls),1)
        argv,kwargs=calls[0]
        self.assertEqual(argv[-5:],('/usr/bin/python3','-IB',actor['path'],'rehearsal-bootstrap','b'*64))
        self.assertIn('--property=MemoryMax='+str(192<<30),argv)
        self.assertIn('--setenv=RAYON_NUM_THREADS=4',argv)
        self.assertNotIn('--verify',argv)
    def test_owner_is_current_exact_invocation(self):
        row=dict(Id=C['REHEARSAL_UNIT'],InvocationID='b'*32,MainPID='42',ActiveState='active',
                 AllowedCPUs='16-19',MemoryMax=str(192<<30),MemorySwapMax='0',ControlGroup='/system.slice/'+C['REHEARSAL_UNIT'])
        i=dict(props=lambda unit,keys:dict(row),namespace=lambda path:dict(device=1,inode=2))
        q=definitions('qualify.py',I=i,UNIT=C['REHEARSAL_UNIT'])
        self.assertEqual(q['observed_owner']()['pid'],42)
        for name,value in [('Id','foreign'),('InvocationID','wrong'),('AllowedCPUs','16'),('MemoryMax','1'),('MemorySwapMax','1'),('ControlGroup','foreign')]:
            before=row[name];row[name]=value
            with self.assertRaises(AssertionError,msg=name):q['observed_owner']()
            row[name]=before
        row['MainPID']='0';self.assertIsNone(q['observed_owner']())
    def test_guard_protection_cannot_retire_before_closure(self):
        order=[];i=dict(closed=lambda u:True,run=lambda *a,**kw:order.append(('run',a)),until=lambda fn,t:fn(),
            no_consumers=lambda *a:(order.append(('physical',a)) or {'matching_mounts':[]}),
            props=lambda *a:dict(ActiveState='inactive',Job=''))
        fake=definitions('lifecycle.py',I=i,C=C,UNIT=C['REHEARSAL_UNIT'],GUARD=C['REHEARSAL_GUARD'],
                         TIMER=C['REHEARSAL_GUARD'].removesuffix('.service')+'.timer')
        fake['held_terminal']=lambda ready:None
        fake['timer_active']=lambda:dict(ActiveState='active',Unit=C['REHEARSAL_GUARD'])
        result=fake['physical_close'](dict(private_mount_namespace={'inode':2}),True)
        self.assertEqual([x[0] for x in order],['physical','run','physical'])
        self.assertLessEqual(result['producer_drained_monotonic_usec'],result['protection_retired_monotonic_usec'])
        order.clear()
        def refuse(*a):raise RuntimeError('physical namespace remains')
        i['no_consumers']=refuse
        with self.assertRaises(RuntimeError):fake['physical_close'](None,True)
        self.assertEqual(order,[])
    def test_acceptance_requires_independent_execution_evidence(self):
        source=(HERE/'qualify.py').read_text()
        tree=ast.parse(source);fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='qualify')
        text=ast.get_source_segment(source,fn)
        self.assertLess(text.index("R['finish']"),text.index("KIT/'accepted-actor.json'"))
        self.assertLess(text.index("L['physical_close']"),text.index("R['finish']"))
        self.assertIn('execution_evidence=evidence',text)
        self.assertIn("scope=scope_ref,attempt=attempt_ref,stderr=I['ref'](KIT/'stderr')",text)
        self.assertIn("source_containment=source_ref",text)
        self.assertNotIn('production_actor_qualified=True',text)
        self.assertNotIn("'231',str(C['ROOT']",source)
    def test_token_published_only_after_validation(self):
        source=(HERE/'qualify.py').read_text();tree=ast.parse(source)
        fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='token');text=ast.get_source_segment(source,fn)
        self.assertLess(text.index("R['guard_token']"),text.index('os.rename'))
        self.assertLess(text.index('guard-admission.pending'),text.index('os.rename'))
        self.assertIn("timer=L['timer_window'](8_000_000)",text)
    def test_request_and_mount_scope_are_not_replay_authority(self):
        prep=runpy.run_path(str(HERE/'prepare.py'))
        self.assertEqual(prep['RELEASE']['sha256'],'894c4c99dd33a66fdc932a989fe7a4cf4cebde3d35bdbae155fe2b798f64f76e')
        self.assertEqual(prep['KIT'],C['V']/'horizon231-99958116-production-actor-qualification-dec13-v3')
        self.assertEqual(set(prep['files']()),set(prep['FILES'])|{'controls/'+x for x in prep['CONTROLS']}|{'production/'+x for x in prep['ACTOR_NAMES']})
        for src in HERE.rglob('*.py'):ast.parse(src.read_text(),filename=str(src))
if __name__=='__main__':unittest.main()
