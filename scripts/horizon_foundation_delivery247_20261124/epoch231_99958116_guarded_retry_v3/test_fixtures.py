"""Offline acceptance tests. No output, host probes, binaries, mounts or services."""
from pathlib import Path
from unittest.mock import patch
import ast
import copy
import os
import runpy
import unittest

HERE=Path(__file__).resolve().parent
Q=runpy.run_path(str(HERE/'qualify.py'))
P=runpy.run_path(str(HERE/'prepare.py'))
R=runpy.run_path(str(HERE/'receipts.py'))
T=runpy.run_path(str(HERE/'test_parent_gate.py'))
A,M,H,W,G=Q['A'],Q['M'],Q['H'],R['W'],R['G']
pseudo=T['pseudo']


def matching(argv,ticks=4567):
    return dict(alive=True,start_ticks=ticks,cmdline=argv)


def sample(attest,path,steps):
    values=iter(steps)
    return attest(lambda:next(values),os.fsencode(path)+bytes([0]),5,clock=lambda:1,pause=lambda _:None)


def worker(p,pid,invocation,ns,scratch,scope,guard):
    source,route=W['policy'](p)
    meta=dict(device=60,inode=12,size=source['size'],mode=0o555,uid=1000,gid=1000,mtime_ns=20,ctime_ns=21)
    path=str(Path(route['probe_directory'])/'bound-worker/historical-worker')
    match=matching(os.fsencode(path)+bytes([0]))
    attestation=sample(W['await_exact_exec'],path,[matching(b''),match,match])
    return dict(schema='foundation-231-99958116-guarded-worker-copy-exec-v1',
                source_binding=source,source_mount_flags=['ro','nosuid','nodev','noexec'],worker_execution_route=route,
                producer_invocation=invocation,producer_pid=pid,unit=p['unit'],runner_plan_sha256=scope['sha256'],
                copy=dict(path=path,sha256=source['sha256'],identity=meta),copy_readback_sha256=source['sha256'],
                child_executable_identity=meta,child_pid=pid+1,child_start_ticks=4567,child_exec_attestation=attestation,
                child_parent_pid=pid,child_cgroup='0::/system.slice/'+p['unit'],producer_mount_namespace=ns,
                child_mount_namespace=ns,child_capabilities={k:0 for k in H['CAP_FIELDS']},child_uids=[1000]*4,
                child_gids=[1000]*4,child_groups=[],child_no_new_privileges=1,copy_mount=scratch,
                copy_mount_flags=scratch['flags'],stdin_bytes_sent=0,initialize_request_sent=False,replay_requested=False,
                returncode=0,stdout_bytes=0,stderr_bytes=0,child_reaped=True,elapsed_seconds=.025,
                guard_release=guard,publication_authorized=False,parent_confirmation=p['parent']['confirmation'],
                source_candidate=p['parent']['source'])


def fixture_pair():
    data=T['model']()
    history=R['HISTORY']['REFS']
    for ref in history.values():
        data.put(ref,M['bound'](ref))
    assert history==R['HISTORY']['validate'](data.read)
    recovery=A['REPAIR']
    for key in ('FAILED','PID1','REQUEST','SEAL'):
        r=recovery[key]
        data.put(r,M['bound'](r))
    binding=recovery['validate'](data.read)
    accepted=G['validate'](data.parent,data.read)
    old=data.read(history['scope'])['profile']
    scratch=dict(data.read(history['eof'])['ready']['scratch_mount'],target=str(M['ROOT']/'scratch'))
    members={name:M['sha'](file.read_bytes()) for name,file in A['paths'](P['TREE']).items()}
    controls={k:pseudo('/test/'+k) for k in ('native','collector','fleet')}
    release=dict(path='/test/release.json',sha256=G['ACCEPTED_RELEASE'])
    witness=accepted['admission_controller']
    refs={}
    for index,(phase,kit) in enumerate(M['KITS'].items()):
        positive=phase=='worker-eof'
        previous=refs.get('workerless')
        layout=M['layout'](phase,accepted)
        rows=M['sources'](layout)
        for i,(row,prior) in enumerate(zip(rows,old['file_bindings'],strict=True)):
            row.update({k:prior[k] for k in M['FIELDS']})
            if i>=4:
                row['inode']=10000+i
        p=M['layout_fields'](dict(layout,file_bindings=rows,worker_binding=rows[-1]))
        unit=p['unit']
        report=pseudo('/test/report.json')
        request=dict(schema='foundation-231-99958116-retry-namespace-request-v3',phase=phase,
                     layout=layout,history=history,recovery=binding,negative=previous,qualified_inputs=rows if positive else None,
                     parent_confirmation=data.parent,revision='b'*40,source_tree='/test/tree',operator_hashes=members,
                     report=report,release=release,active_controls=controls,parent_controls=A['PINS'],
                     admission_controller=witness,publication_authorized=False,replay_admitted=False)
        req=data.put(kit/'request.json',request)
        files=dict(members,**{'request.json':req['sha256']})
        if not positive:
            files.update({Path(e['copy']['path']).name:e['copy']['sha256'] for e in p['metadata_aliases']})
        seal=data.put(kit/'deployment-seal-receipt.json',dict(schema='jetstreamer-sealed-deployment-receipt-v1',
              destination=str(kit),members=[dict(name=k,sha256=v,mode='0444',bytes=1200) for k,v in files.items()],
              publication_authorized=False,replay_launch_authorized=False,r2_mutations=False,remote_mutations=False,
              sealer_sha256=P['SEALER_SHA']))
        pair=dict(scope_bindings=dict(controls,roster_release=release),peer264=dict(closed=witness['verified264']),
                  report=report,version=1048,publication_authorized=False)
        fit=dict(ram_bytes=M['RAM'],persistent_bytes=M['DISK'],cpus=[16,17],siblings=[80,81],
                 registered_controller_227=None,margins=dict(hard_ram=5,available_ram=5,disk=5))
        floor=512<<30
        mask=[set(range(128))]
        _,placement=recovery['fit_then_pin'](lambda:fit,lambda _:mask[0],lambda pid,cpus:mask.__setitem__(0,cpus),lambda:128)
        pricing=data.put(kit/'fit.json',dict(control_pair=pair,controller_placement=placement,recovery=binding,fit=fit,memory_bytes=M['RAM'],disk_bytes=M['DISK'],
                         minimum_free_bytes=floor,census=pseudo('/test/census-'+phase)))
        host=dict(device=4,inode=1)
        ns=dict(device=4,inode=20+index)
        root=[66305,500+index]
        scope=data.put(kit/'scope.json',dict(schema='foundation-231-99958116-retry-namespace-scope-v1',
                       host_mount_namespace=host,profile=p,boot_id=G['BOOT'],request=req,negative=previous,
                       root_identity=root,fit=pricing))
        iid=('c' if positive else 'd')*32
        gid=('e' if positive else 'f')*32
        pid=101+index*10
        mounts=[dict(mount_id=i+1,parent_id=50,device='259:1',root=r['path'],target=r['destination'],
                     flags=['ro','nosuid','nodev','noexec'],optional=[],filesystem='ext4',
                     source='/test/source',super_flags=['rw']) for i,r in enumerate(rows)]
        proof=data.put(kit/'bootstrap-proof/remount.json',dict(schema='foundation-231-99958116-private-bind-remount-v1',
                       host_mount_namespace=host,private_mount_namespace=ns,boot_id=G['BOOT'],before=mounts,
                       after=mounts,identities=[{k:r[k] for k in H['FIELD_NAMES']} for r in rows],
                       remount_flags=H['REMOUNT_FLAGS'],root_propagation_private=True,exec_child=None,pid=pid,
                       scope_sha256=scope['sha256'],invocation=iid))
        ready=dict(invocation=iid,pid=pid,scope_sha256=scope['sha256'],remount_proof=proof,
                   privileges_dropped=True,scratch_mount=scratch)
        plan=data.put(kit/'guard-plan.json',M['guard_plan'](phase,unit,kit,iid,floor))
        sample_doc=dict(schema='jetstreamer-horizon-standalone-guard-sample-v1',producer_invocation_id=iid,
                        producer=dict(invocation_id=iid,pid=pid,cgroup='/system.slice/'+unit),plan=plan['path'],
                        plan_sha256=plan['sha256'],guard_sha256=p['guard']['sha256'],producer_stop_enabled=True,
                        trip_reason=None,workers=[],root_physical_observation=dict(exceeds_budget=False),
                        root_physical_observation_error=None,worker_observation_error=None,r2_mutations=False,
                        remote_mutations=False,scratch_deleted=False,guard_invocation_id=gid)
        sample_ref=data.put(kit/('guard/sample-'+gid+'.json'),sample_doc)
        readable=data.put(dict(path=str(kit/'guard-proof-readable/sample.json'),sha256=sample_ref['sha256']),sample_doc)
        before=dict(device=66305,inode=600+index,size=1200,mtime_ns=1,ctime_ns=2,uid=0,gid=0,mode=0o600)
        transport=dict(schema='foundation-231-99958116-readable-guard-proof-v1',scope_sha256=scope['sha256'],
                       producer_invocation=iid,producer_pid=pid,original=sample_ref,readable=readable,
                       original_before_freeze=before,original_identity=dict(before,mode=0o400,ctime_ns=3),
                       readable_identity=dict(before,mode=0o440,gid=1000,inode=710+index),
                       original_directory_unchanged=True,publication_authorized=False)
        grant=data.put(kit/'release.json',dict(ready=ready,guard_copy=transport,guard_plan=plan))
        actors={k:dict(path=str(kit/name),sha256=members[name]) for k,name in
                [('runner','fixture.py'),('actor_views','actor_views.py'),('mount_helper','mount_namespace.py')]}
        output=dict(schema='foundation-231-99958116-retry-namespace-result-v1',invocation=iid,pid=pid,
                    unit=unit,phase=phase,scope=scope,parent=accepted,environment=p['environment'],
                    actor_views=actors['actor_views'],privileges_dropped=True,scratch_mount=scratch,
                    scratch_no_swap_bytes=M['SCRATCH'],parent_started=False,replay_started=False,
                    publication_authorized=False,worker_started=positive,guard_release=grant,remount_proof=proof)
        if positive:
            output.update(protocol_frames_sent=0,worker_exec_proof=worker(p,pid,iid,ns,scratch,scope,sample_ref))
        else:
            output.update(kernel_exec_denials=dict(node=13,worker=13))
        owner=dict(ActiveState='active',AllowedCPUs='16',ControlGroup='/system.slice/'+unit,
                   InvocationID=iid,MainPID=str(pid),MemoryMax=str(2<<30),MemorySwapMax='0')
        drain=dict(actors,schema='foundation-231-99958116-retry-namespace-drain-v3',phase=phase,unit=unit,
                   seal=seal,history=history,recovery=binding,prelaunch=R['ABSENT'],physical_closure=R['ABSENT'],
                   retained_root=dict(path=str(kit/'consumed-fixture-root'),device=root[0],inode=root[1]),
                   scope=scope,negative=previous,producer=owner,ready=ready,parent_confirmation=data.parent,
                   request=req,guard_invocation=gid,guard_plan=plan,guard_copy=transport,fit=pricing,
                   pid1_success_cursor='s=producer-'+phase,guard_pid1_success_cursor='s=guard-'+phase,
                   remount_proof=proof,release=grant,producer_drained=True,guard_drained=True,scratch_drained=True,
                   stdout=data.put(kit/'stdout',output),stderr=dict(path=str(kit/'stderr'),sha256=R['EMPTY_SHA']),
                   replay_admitted=False,publication_authorized=False)
        refs[phase]=data.put(kit/'verified-drain.json',drain)
    return data,refs


class Paired(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch('subprocess.Popen',side_effect=AssertionError('no process or compiler')):
            cls.data,cls.refs=fixture_pair()
        cls.neg=cls.data.read(cls.refs['workerless'])
        cls.eof=cls.data.read(cls.refs['worker-eof'])

    def test_both_new_phases_bind_history_and_each_other(self):
        with patch('subprocess.Popen',side_effect=AssertionError('no process or compiler')):
            for name,ref in self.refs.items():
                d=R['validate'](ref,self.data.read)
                self.assertEqual(d['phase'],name)
                self.assertEqual(len(d['history']),13)
                self.assertEqual(len(self.data.read(d['seal'])['members']),30 if name=='workerless' else 18)
        self.assertEqual(self.eof['negative'],self.refs['workerless'])
        self.assertNotEqual(self.eof['negative'],self.eof['history']['noexec'])
        self.assertNotEqual(self.eof['parent_confirmation'],self.eof['history']['profile'])
        self.assertNotEqual(self.eof['unit'],M['UNIT'])

    def test_guard_and_physical_closure_mutations(self):
        for d in (self.neg,self.eof):
            ref=self.refs[d['phase']]
            for which,keys,value in [
                    (ref,('prelaunch','consumers'),[101]),
                    (ref,('physical_closure','namespace_handles'),[1]),
                    (ref,('physical_closure','matching_mounts'),[1]),
                    (ref,('producer_drained',),False),
                    (ref,('guard_drained',),False),
                    (ref,('scratch_drained',),False),
                    (ref,('retained_root','inode'),2),
                    (ref,('producer','MemoryMax'),'0'),
                    (ref,('producer','MainPID'),'0'),
                    (ref,('pid1_success_cursor',),d['guard_pid1_success_cursor']),
                    (ref,('stderr','sha256'),'0'*64),
                    (d['fit'],('fit','margins','hard_ram'),-1),
                    (d['fit'],('fit','cpus'),[16,18]),
                    (d['fit'],('fit','siblings'),[79,80]),
                    (d['fit'],('fit','persistent_bytes'),1),
                    (d['fit'],('fit','registered_controller_227'),{}),
                    (d['fit'],('control_pair','peer264','closed'),{}),
                    (d['request'],('active_controls',),{}),
                    (d['request'],('parent_controls',),{}),
                    (d['request'],('revision',),'0'*40),
                    (d['request'],('publication_authorized',),True),
                    (d['request'],('history',),{}),
                    (d['seal'],('members',0,'mode'),'0666'),
                    (d['release'],('guard_copy','original_directory_unchanged'),False),
                    (d['guard_copy']['original'],('trip_reason',),'guard'),
                    (d['guard_copy']['readable'],('workers',),[[123,1]]),
                    (d['guard_copy']['original'],('plan_sha256',),'b'*64),
                    (d['guard_plan'],('unit',),M['UNIT']),
                    (d['guard_plan'],('maximum_root_physical_bytes',),1<<40)]:
                self.reject(which,keys,value)

    def reject(self,which,keys,value):
        def altered(ref):
            obj=self.data.read(ref)
            if which!=ref:
                return obj
            obj=copy.deepcopy(obj)
            row=obj
            for key in keys[:-1]:
                row=row[key]
            row[keys[-1]]=value
            return obj
        with self.subTest(name=which['path'],keys=keys),self.assertRaises((AssertionError,KeyError,TypeError)):
            R['validate'](self.refs['worker-eof'],altered)

    def test_scopes_remounts_and_producer_policy(self):
        d=self.eof
        for path,keys,new in [
                ('scope',('boot_id',),'invalid'),
                ('scope',('profile','environment','TMPDIR'),'/tmp'),
                ('scope',('profile','run_root'),R['HISTORY']['OLD_ROOT']),
                ('scope',('profile','node','sha256'),R['HISTORY']['OLD_NODE']),
                ('scope',('profile','file_bindings',3,'inode'),123),
                ('scope',('profile','file_bindings',11,'mode'),0o666),
                ('scope',('profile','file_bindings',-2,'gid'),0),
                ('scope',('profile','worker_binding','mode'),0o5555),
                ('remount_proof',('before',0,'target'),'/foreign'),
                ('remount_proof',('after',17,'flags'),['ro','nosuid','nodev']),
                ('remount_proof',('after',17,'optional'),['shared:8']),
                ('remount_proof',('private_mount_namespace','inode'),1),
                ('remount_proof',('exec_child',),{'pid':101}),
                ('remount_proof',('identities',2,'ctime_ns'),1),
                ('remount_proof',('pid',),11),
                ('stdout',('parent_started',),True),
                ('stdout',('replay_started',),True),
                ('stdout',('privileges_dropped',),False),
                ('stdout',('scratch_mount','flags'),['nosuid','rw','nodev','noexec']),
                ('stdout',('scratch_mount','super_flags'),['rw']),
                ('stdout',('scratch_no_swap_bytes',),64<<30),
                ('stdout',('protocol_frames_sent',),1),
                ('stdout',('worker_started',),False)]:
            self.reject(d[path],keys,new)
        self.reject(self.neg['stdout'],('kernel_exec_denials','worker'),1)
        self.reject(self.neg['stdout'],('worker_started',),True)
        self.reject(d['request'],('qualified_inputs',),[])
        self.reject(self.refs['worker-eof'],('negative',),self.neg['history']['noexec'])
        self.reject(self.neg['history']['incident'],('all_interrupted_drained',),False)

    def test_worker_eof_must_be_copied_identical_dropped_reaped(self):
        for keys,new in [
                (('stdin_bytes_sent',),1),(('initialize_request_sent',),True),(('replay_requested',),True),
                (('returncode',),1),(('stdout_bytes',),1),(('stderr_bytes',),1),(('child_reaped',),False),
                (('child_capabilities','CapBnd'),1),(('child_gids',),[0]*4),(('child_groups',),[1000]),
                (('child_parent_pid',),12),(('child_cgroup',),'foreign'),(('child_start_ticks',),124),
                (('child_mount_namespace','inode'),55),(('elapsed_seconds',),5.1),(('copy','identity','device'),8),
                (('child_exec_attestation','matched_observations'),[]),(('guard_release','path'),'/new'),
                (('source_binding','sha256'),'a'*64),(('copy_readback_sha256',),'a'*64),
                (('copy','path'),str(M['ROOT']/'bad-worker'))]:
            self.reject(self.eof['stdout'],('worker_exec_proof',)+keys,new)

    def test_only_empty_argv_can_wait_and_two_exact_samples_are_required(self):
        path='/test/historical-worker'
        argv=os.fsencode(path)+bytes([0])
        exact=matching(argv)
        blank=matching(b'')
        attested=sample(W['await_exact_exec'],path,[exact,blank,exact,exact])
        W['validate_attestation'](attested,path,4567)
        self.assertEqual(attested['empty_argv_observations'],1)
        for case in [[blank]*257,[matching(argv+b'extra')],[matching(argv[:-1])],
                     [exact,matching(argv,4568)],[dict(exact,alive=False)]]:
            with self.assertRaises(AssertionError):
                sample(W['await_exact_exec'],path,case)
        with self.assertRaises(TimeoutError):
            W['await_exact_exec'](lambda:exact,argv,5,clock=lambda:5,pause=lambda _:None)

    def test_rehearsal_placement_and_phase_order(self):
        for name,d in [('workerless',self.neg),('worker-eof',self.eof)]:
            cmd=P['command'](name,d['request']['sha256'],d['negative'])
            self.assertFalse(any('AllowedCPUs' in arg or 'CPUAffinity' in arg for arg in cmd))
            self.assertIn('--property=MemorySwapMax=0',cmd)
            self.assertIn('--property=MemoryMax=512M',cmd)
            self.assertIn(str(M['KITS'][name]/'qualify.py'),cmd)
            profile=self.data.read(d['scope'])['profile']
            settings=Q['settings'](profile)
            for value in ('Type=exec','PrivateNetwork=yes','PrivateMounts=yes','AllowedCPUs=16',
                          'MemoryMax=2G','MemorySwapMax=0','RuntimeMaxSec=90','Restart=no',
                          'NoNewPrivileges=yes','TemporaryFileSystem='+Q['V']['TMPFS']):
                self.assertIn(value,settings)
            exact=[r['destination'] for r in profile['file_bindings']]
            self.assertEqual(next(s.split('=',1)[1].split() for s in settings if s.startswith('NoExecPaths=')),exact)
            self.assertEqual(len(exact),18)
        for phase,negative in [('workerless',self.refs['workerless']),('worker-eof',None),
                               ('worker-eof',self.eof['history']['noexec'])]:
            with self.assertRaises((AssertionError,TypeError)):
                P['command'](phase,self.eof['request']['sha256'],negative)
        pair=dict(deadline='1970-01-01T00:30:00Z')
        self.assertEqual(A['window'](pair,1619),1800)
        for moment in (-1,1620,1800,1801):
            with self.assertRaises(AssertionError):
                A['window'](pair,moment)

    def test_bootstrap_credentials_and_production_scratch(self):
        status=dict(Uid='1000 '*4,Gid='1000 '*4,NoNewPrivs='1',Groups='',**{k:'0' for k in H['CAP_FIELDS']})
        H['assert_dropped_credentials'](status)
        for k in list(H['CAP_FIELDS'])+['Groups','Uid','Gid','NoNewPrivs']:
            with self.assertRaises(AssertionError):
                H['assert_dropped_credentials'](dict(status,**{k:'1' if k!='NoNewPrivs' else '0'}))
        self.assertEqual(Q['V']['SCRATCH'],M['ROOT']/'scratch')
        self.assertEqual(Q['V']['MOUNT_SHA'],M['MOUNT_SHA'])
        self.assertEqual(Q['V']['WORKER_SHA'],G['WORKER']['sha256'])
        self.assertEqual(Q['V']['WORKER'],M['environment']()['JETSTREAMER_HISTORICAL_WORKER_EPOCH231_CONTINUATION'])

    def test_old_method_preserved_and_probe_never_writes_child_stdin(self):
        def helper(source,name):
            return next(v for v in ast.parse(source.read_text()).body if isinstance(v,ast.FunctionDef) and v.name==name)
        self.assertEqual(ast.dump(helper(HERE/'fixture.py','deny')),ast.dump(helper(M['OLD']/'fixture.py','deny')))
        execution=helper(HERE/'worker_exec_probe.py','execute')
        calls=[ast.unparse(c.func) for c in ast.walk(execution) if isinstance(c,ast.Call)]
        self.assertEqual([c for c in calls if c.startswith('child.stdin.')],['child.stdin.close'])
        self.assertNotIn('child.communicate',calls)
        self.assertEqual(calls.count('subprocess.Popen'),1)
        self.assertEqual(M['sha']((M['OLD']/'mount_namespace.py').read_bytes()),M['MOUNT_SHA'])
        self.assertEqual(len(A['paths'](P['TREE'])),17)
        for k,v in A['PINS'].items():
            self.assertEqual(M['sha']((G['BUILD']/k).read_bytes()),v)


if __name__=='__main__':
    unittest.main()
