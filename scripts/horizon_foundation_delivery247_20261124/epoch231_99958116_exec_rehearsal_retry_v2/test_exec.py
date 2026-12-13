"""Offline models only. No real attempted execution, mount, service or census.

The read-only tests consume closed small metadata, Python sources and three
compiled Git inputs. All example future records stay in process memory.
"""
from copy import deepcopy
from pathlib import Path
import ast
import json
import os
import runpy
import unittest

HERE=Path(__file__).resolve().parent
Q=runpy.run_path(str(HERE/'qualify.py'))
P,X,C,N,R,L,M,H,S,E,A=(Q[k] for k in ('P','X','C','N','R','L','M','H','S','E','A'))
VIEW,REHEARSAL=C['PHASES']
REF=C['ref']
BAD=(AssertionError,ValueError,KeyError,TypeError)
REPORT=REF('/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1048/completion.json',
           '5203e88769cffecf9dbb94cb291181e9070bf5b66742d28978033c724a8947c0')


def binding(data):
    return C['sha'](C['encode'](data))


def historical_model():
    p,layout=X['prerequisites'](C['CONFIRMED'],C['NEGATIVE_DRAIN'],C['EOF_DRAIN'])
    result=M['bound'](C['EOF_DRAIN'])
    request=M['bound'](result['request'])
    assert request['layout']['parent']==layout['parent']
    return request,p


def priced(phase):
    budget=C['budget'](phase)
    fit=dict(cpus=budget['cpus'],siblings=budget['siblings'],ram_bytes=budget['ram_bytes'],
             persistent_bytes=budget['home_bytes'],margins=dict(hard_ram=1,available_ram=1,disk=1),
             registered_controller_227=None)
    return fit


def mount(row,n):
    dev=row['device']
    return dict(target=row['destination'],device=f"{os.major(dev)}:{os.minor(dev)}",
                mount_id=1000+n,flags=['ro','noexec'],optional=[])


def event(unit,iid):
    return dict(_PID='1',_UID='0',UNIT=unit,INVOCATION_ID=iid,_BOOT_ID=C['BOOT'].replace('-',''),
                MESSAGE=unit+': Deactivated successfully.',__CURSOR='s='+iid)


class Model:
    def __init__(self,old,p,source):
        self.data={}
        self.old=old
        self.p=p
        self.source=source
        self.hashes={n:C['sha'](f.read_bytes()) for n,f in X['paths'](P['TREE']).items()}
        self.node=dict(C['NODE'],destination=C['NODE']['path'],kind='node-exec',
                       **{k:p['readonly_bindings'][-2][k] for k in M['FIELDS']})
        self.node.update(inode=81111)
        self.meta=P['metadata'](self.hashes,p,source)
        for k,v in (('profile',p),('rejection_source',source),('image_plan',P['image'](p))):
            self.data[self.meta[k]['path']]=deepcopy(v)
        self.runtime=dict(metadata=self.seal(C['STATE'],{
            Path(self.meta[k]['path']).name:self.meta[k]['sha256']
            for k in ('profile','rejection_source','image_plan')}),
            production=self.seal(C['ACTORS'],self.meta['production_sources']))
        self.image=self.seal(C['STATE']/'images',{'jetstreamer-node':C['NODE_SHA']})
        self.refs={}
        self.requests={}
        self.scopes={}

    def seal(self,path,members):
        result=dict(schema='jetstreamer-sealed-deployment-receipt-v1',destination=str(path),
            sealer_sha256=C['SEALER_SHA'],publication_authorized=False,replay_launch_authorized=False,
            r2_mutations=False,remote_mutations=False,plan_sha256=self.meta['image_plan']['sha256'],
            members=[dict(name=n,sha256=d,bytes=1,mode='0555' if n=='jetstreamer-node' else '0444')
                     for n,d in members.items()])
        return self.save(path/'deployment-seal-receipt.json',result)

    def save(self,path,document):
        assert str(path) not in self.data
        self.data[str(path)]=deepcopy(document)
        return REF(path,binding(document))

    def read(self,reference):
        value=self.data[reference['path']]
        assert binding(value)==reference['sha256']
        return deepcopy(value)

    def check(self,phase,raw=C['STDERR'],reader=None):
        return E['check'](self.refs[phase],phase,self.requests[phase],self.p,self.node,reader or self.read,lambda _:raw)

    def add(self,phase):
        kit=C['KITS'][phase]
        unit=C['UNITS'][phase]
        guard=C['GUARDS'][phase]
        view=phase==VIEW
        phase_id=0 if view else 1
        iid='a'*32 if view else 'b'*32
        gid='c'*32 if view else 'd'*32
        pid=4242+phase_id
        old=self.old
        hashes=self.hashes
        release=old['release']
        budget=C['budget'](phase)
        helper_files=ast.parse((HERE.with_name(M['PARENT_PACKAGE'])/'qualification.py').read_text()).body
        helpers=next(ast.literal_eval(row.value) for row in helper_files if isinstance(row,ast.Assign)
                     and isinstance(row.targets[0],ast.Name) and row.targets[0].id=='FILES')
        helpers.update({'pricing.py':hashes['pricing6.py'],'current266.py':M['G']['HELPER_SHA']})
        r=dict(schema='foundation-231-99958116-retry-guarded-exec-request-v2',phase=phase,
            report=REPORT,history=old['history'],release=release,scope_confirmation=C['EVIDENCE'],
            revision=X['BASE'],operator_hashes=hashes,helpers={} if view else helpers,
            active_controls=old['active_controls'],admission_controller=old['admission_controller'],
            parent_view=None if view else self.refs[VIEW],parent_confirmation=C['CONFIRMED'],
            negative=self.p['workerless_fixture'],eof=self.p['zero_frame_eof_fixture'],
            prerequisite_hashes=X['PREREQUISITES'],budget=budget,publication_authorized=False,
            replay_admitted=False,**self.meta)
        self.requests[phase]=r
        request=self.save(kit/'request.json',r)
        ctl=self.seal(kit,hashes|r['helpers']|{'request.json':request['sha256']})
        stats=iter([82001,82002])
        def identity(path):
            return dict(device=66305,inode=next(stats),ctime_ns=1,mtime_ns=2,uid=0,gid=1000,mode=0o440,
                        size=len(C['encode'](self.data[path])))
        top=kit/'admitted'
        identity0=[66305,81000+phase_id]
        absent=self.save(top/'producer-absence.json',R['ABSENT'])
        closed=old['admission_controller']['verified264']
        source=self.save(top/'source-containment.json',dict(revision=r['revision'],current_tip=X['BASE'],
            operator_hashes=hashes,production_sources=r['production_sources'],runtime_seals=self.runtime,
            parent_confirmation=C['EVIDENCE'],verified264=closed,publication_authorized=False))
        cpus={0:set(range(128))}
        fit,place=Q['fit_then_pin'](phase,lambda:priced(phase),cpus.get,cpus.__setitem__,lambda:128)
        pair=dict(version=1048,report=REPORT,publication_authorized=False,peer264=dict(closed=closed),
                  scope_bindings=dict(old['active_controls'],roster_release=release))
        pricing=dict(fit=fit,controller_placement=place,budget=budget,control_pair=pair,minimum_free_bytes=100,
                     census=REF('/example/roster.json','1'*64))
        fit_ref=self.save(top/'full-roster-fit.json',pricing)
        s,sref=Q['assemble'](phase,self.p,self.node,request,r,absent,source,pricing,fit_ref,identity0,
            C['BOOT'],dict(device=4,inode=100),dict(device=4,inode=101),self.save,identity,self.read)
        self.scopes[phase]=s
        armed=dict(Id=guard.removesuffix('.service')+'.timer',Unit=guard,InvocationID='f'*32,ActiveState='active')
        escaped=''.join(c if c.isalnum() else '_'+format(ord(c),'02x') for c in armed['Id'])
        timer=dict(armed,observed_monotonic_usec=1000000,next_elapse_monotonic_usec=11000000,
            typed_deadline_reply='t 11000000',typed_deadline_query=['/usr/bin/busctl','get-property',
              'org.freedesktop.systemd1','/org/freedesktop/systemd1/unit/'+escaped,
              'org.freedesktop.systemd1.Timer','NextElapseUSecMonotonic'])
        plan=C['guard_plan'](phase,iid,100)
        gref=self.save(kit/'guard-plan.json',plan)
        sample=dict(schema='jetstreamer-horizon-standalone-guard-sample-v1',producer_invocation_id=iid,
            producer=dict(pid=pid,invocation_id=iid,cgroup='/system.slice/'+unit),guard_invocation_id=gid,
            plan=gref['path'],plan_sha256=gref['sha256'],guard_sha256=C['GUARD']['sha256'],
            producer_stop_enabled=True,trip_reason=None,workers=[],root_physical_observation=dict(exceeds_budget=False),
            root_physical_observation_error=None,worker_observation_error=None,r2_mutations=False,
            remote_mutations=False,scratch_deleted=False)
        sample_ref=self.save(kit/'guard'/('sample-'+gid+'.json'),sample)
        token=dict(schema='foundation-231-99958116-first-guard-token-v2',epoch=231,unit=unit,invocation_id=iid,
            admission=s['admission'],guard_timer=timer,next_guard_monotonic_usec=11000000,publication_authorized=False,
            completed_guard=dict(Id=guard,InvocationID=gid,Result='success',ExecMainStatus='0',MainPID='0',ActiveState='inactive'),
            guard_sample_readable=self.save(kit/'guard-proof-readable/sample.json',sample),
            guard_plan_readable=self.save(kit/'guard-proof-readable/plan.json',plan))
        grant=self.save(kit/'tokens'/iid/'guard-admission.json',token)
        private=dict(device=4,inode=200+phase_id)
        rows=s['profile']['file_bindings']
        before=[mount(row,i) for i,row in enumerate(rows)]
        old_mount=mount(self.node,len(rows))
        proof=dict(schema='foundation-231-99958116-private-bind-remount-v1',invocation=iid,pid=pid,
            scope_sha256=sref['sha256'],host_mount_namespace=s['host_mount_namespace'],private_mount_namespace=private,
            boot_id=C['BOOT'],remount_flags=H['REMOUNT_FLAGS'],root_propagation_private=True,
            before=before,after=[dict(row,flags=row['flags']+['nosuid','nodev']) for row in before],
            node_exec_mount_before=old_mount,node_exec_mount=dict(old_mount,flags=['ro','nodev','nosuid']),
            identities=[{k:row[k] for k in H['FIELD_NAMES']} for row in rows],
            guarded_token=grant,node_exec_binding=self.node,exec_child=None,
            scratch_mount=dict(target=str(C['ROOT']/'scratch'),filesystem='tmpfs',flags=['rw','nodev','nosuid'],
                               super_flags=['rw','noswap'],optional=[],mount_id=9999))
        proof_ref=self.save(kit/'bootstrap-proof'/(iid+'.json'),proof)
        observed=dict(schema='foundation-231-parent-parser-attempt-v2',phase=phase,scope_sha256=sref['sha256'],
            actor=s['actor'],profile=s['production_profile'],guarded_token=grant,argv=s['argv'],
            unit=unit,invocation_id=iid,pid=pid,private_mount_namespace=private,bootstrap_proof=proof_ref,
            node_exec_binding=self.node,privileges_dropped=True,source_mounts_noexec=True,same_pid_exec_attempted=True,
            replay_started=False,worker_started=False,publication_authorized=False)
        terminal=dict(Id=unit,LoadState='loaded',InvocationID=iid,ActiveState='active',SubState='exited',
            Result='success',MainPID='0',ControlPID='0',Job='',ExecMainPID=str(pid),ExecMainCode='1',
            ExecMainStatus='2',NRestarts='0')
        closed=dict(deadline_satisfied=True,guard_cadence_usec=10000000,final_stop_margin_usec=2000000,
            final_stop_started_monotonic_usec=3000000,producer_drained_monotonic_usec=4000000,
            protection_retired_monotonic_usec=5000000,actual_guard_deadline_usec=11000000,rows=R['ABSENT'],
            after_guard=R['ABSENT'],retained_terminal=terminal,armed_at_producer_drain=armed,
            pre_stop_timer=dict(timer,observed_monotonic_usec=2000000))
        owner=dict(Id=unit,InvocationID=iid,MainPID=str(pid),ActiveState='active',AllowedCPUs='16' if view else '16-19',
            MemoryMax=str(budget['producer_memory_bytes']),MemorySwapMax='0',ControlGroup='/system.slice/'+unit)
        guard_end=event(guard,gid)
        execution=dict(guard_invocation=gid,guard_sample=sample_ref,guard_journal=self.save(kit/'guard-pid1.json',[guard_end]),
            guard_plan=gref,guarded_token=grant,initial_guard_pid1=guard_end,producer_pid1=event(unit,iid),
            bootstrap_proof=proof_ref,physical_closure=self.save(kit/'physical-closure.json',closed),
            attempt=self.save(kit/'stdout',observed),stderr=REF(kit/'stderr',C['sha'](C['STDERR'])),
            terminal=self.save(kit/'terminal.json',terminal),invocation_id=iid,pid=pid,owner=owner,
            private_mount_namespace=private)
        retained=dict(device=identity0[0],inode=identity0[1],path=str(kit/'consumed-fixture-root'))
        result=Q['verdict'](phase,r,s,sref,request,self.node,fit_ref,retained,ctl,self.runtime,self.image,execution,R['ABSENT'])
        self.refs[phase]=self.save(E['target'](phase),result)
        return self.check(phase)


class TestExec(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        old,p=historical_model()
        parser=X['S']['from_git'](P['TREE'],C['CONFIRMED'])
        cls.model=Model(old,p,parser)
        for phase in C['PHASES']:
            cls.model.add(phase)

    def mutations(self,phase,name,*cases):
        original=self.model
        path=str(C['KITS'][phase]/name)
        for keys,bad in cases:
            called=[]
            def altered(ref):
                doc=original.read(ref)
                if ref['path']==path:
                    called.append(True)
                    obj=doc
                    for i in keys[:-1]:
                        obj=obj[i]
                    obj[keys[-1]]=bad
                return doc
            with self.subTest(phase=phase,record=name,keys=keys):
                with self.assertRaises(BAD):
                    original.check(phase,reader=altered)
                self.assertTrue(called)

    def test_offline_paired_reconstruction(self):
        m=self.model
        first,second=(m.check(phase) for phase in C['PHASES'])
        self.assertEqual(first['node_exec_binding'],second['node_exec_binding'])
        self.assertEqual(second['parent_view'],m.refs[VIEW])
        self.assertNotEqual(first['invocation_id'],second['invocation_id'])
        self.assertEqual(second['actor']['path'],str(C['ACTORS']/'startup.py'))
        self.assertEqual(first['actor']['path'],str(C['VIEW']/'view.py'))
        self.assertFalse(first['production_actor_qualified'])
        self.assertTrue(second['production_actor_qualified'])
        self.assertEqual(first['runtime_seals'],second['runtime_seals'])
        for phase in C['PHASES']:
            with self.assertRaises(AssertionError):
                m.check(phase,raw=C['STDERR']+b'other')

    def test_real_v3_noexec_and_eof_evidence(self):
        m=self.model
        self.assertEqual(m.meta['profile'],C['PROFILE'])
        self.assertEqual(m.meta['rejection_source'],C['PARSER'])
        for phase,pin in (('workerless',C['NEGATIVE_DRAIN']),('worker-eof',C['EOF_DRAIN'])):
            d=R['validate'](pin)
            self.assertEqual(d['phase'],phase)
            self.assertEqual(M['bound'](d['scope'])['profile']['file_bindings'],m.p['readonly_bindings'])
            self.assertEqual(M['bound'](d['request'])['revision'],X['BASE'])
        for pins in ((C['CONFIRMED'],C['EOF_DRAIN'],C['NEGATIVE_DRAIN']),
                     (C['CONFIRMED'],C['NEGATIVE_DRAIN'],dict(C['EOF_DRAIN'],sha256='1'*64))):
            with self.assertRaises(BAD):
                X['prerequisites'](*pins)

    def test_bound_donor_compiler_and_parser(self):
        m=self.model
        parent=m.old['layout']['parent']
        self.assertEqual(X['compiler'](parent,M['bound']),parent)
        C['rejection'](m.source,m.p)
        self.assertEqual(m.source['expected_exit_code'],2)
        for field in ('compiler_invocation','readback_invocation','confirmation_source','node','drain'):
            with self.assertRaises(BAD):
                X['compiler'](dict(parent,**{field:None}),M['bound'])
        for field in ('plan_opened','normal_initialization_reached','worker_started','replay_started','publication_authorized'):
            with self.assertRaises(BAD):
                C['rejection'](dict(m.source,**{field:True}),m.p)

    def test_eighteen_readonly_and_one_executable(self):
        m=self.model
        for name,count in ((VIEW,18),(REHEARSAL,20)):
            s=m.scopes[name]
            self.assertEqual(s['profile']['file_bindings'][:18],m.p['readonly_bindings'])
            self.assertEqual(len(s['profile']['file_bindings']),count)
            v=s['properties']
            self.assertIn('size=96G,noswap,nosuid,nodev,exec',v['TemporaryFileSystem'])
            self.assertEqual(v['AllowedCPUs'],'16' if name==VIEW else '16-19')
            self.assertEqual(v['MemoryMax'],str(C['budget'](name)['producer_memory_bytes']))
            self.assertEqual(v['MemorySwapMax'],'0')
            self.assertEqual(v['SuccessExitStatus'],'2')
            self.assertEqual(v['RuntimeMaxSec'],'90')
            self.assertEqual(v['MountFlags'],'private')
            self.assertEqual(v['RemainAfterExit'],'yes')
            for row in [*s['profile']['file_bindings'],m.node]:
                self.assertIn(row['destination'],v['NoExecPaths'].split())
                self.assertIn(row['path']+':'+row['destination'],v['BindReadOnlyPaths'].split())
        for change in (dict(uid=1000),dict(gid=0),dict(mode=0o550),dict(sha256=C['WORKER_SHA']),
                       dict(destination=m.p['worker']['path']),dict(inode=m.p['readonly_bindings'][-2]['inode'])):
            with self.assertRaises(BAD):
                N['node_view'](m.p,dict(m.node,**change))

    def test_all_intermediate_checkpoint_fields_are_fixed(self):
        for slot in range(4):
            for field in C['CHECKPOINT_FIELDS']:
                p=deepcopy(self.model.p)
                checkpoints=[*p['strict_overlap']['intermediate_checkpoints'],p['strict_overlap']['checkpoint']]
                checkpoints[slot][field]=None
                with self.assertRaises(BAD):
                    C['profile'](p)

    def test_no_production_authority(self):
        m=self.model
        for phase in C['PHASES']:
            s=m.scopes[phase]
            for change in (dict(argv=[m.node['path'],'231']),dict(mount_helper=m.node),dict(phase='production'),
                           dict(replay_admitted=True),dict(publication_authorized=True),dict(parent_view=m.refs[REHEARSAL])):
                with self.assertRaises(BAD):
                    S['authorize'](phase,dict(s,**change),m.p,m.read)
            with self.assertRaises(BAD):
                S['authorize']('production',s,m.p,m.read)
            with self.assertRaises(BAD):
                C['accepted']('production',m.check(phase),m.meta['profile'],m.node)
        self.mutations(REHEARSAL,'admitted/node_plan.json',
                       (['plan_opening_authorized'],True),(['worker'],m.node),(['replay_admitted'],True))

    def test_unchanged_prerequisites_and_only_cpu_constant(self):
        tree=P['TREE']
        paths=A['paths'](tree)
        self.assertEqual(len(paths),17)
        self.assertEqual({k:C['sha'](v.read_bytes()) for k,v in paths.items()},X['PREREQUISITES'])
        self.assertEqual(len(self.model.hashes),14)
        prior=HERE.with_name(M['PARENT_PACKAGE'])
        old,new=(p.read_bytes() for p in (prior/'pricing.py',HERE/'pricing6.py'))
        X['wider'](old,new)
        for bad in (old,new.replace(b'26,27',b'24,25'),new+b'\n',new.replace(b'==CPUS',b'<=CPUS')):
            with self.assertRaises(BAD):
                X['wider'](old,bad)
        self.assertEqual(len(self.model.requests[REHEARSAL]['helpers']),22)
        self.assertFalse(set(self.model.hashes)&self.model.requests[REHEARSAL]['helpers'].keys())
        self.assertEqual(X['PREREQUISITES']['mount_namespace.py'],C['MOUNT_SHA'])

    def test_controller_unrestricted_until_full_fit(self):
        for phase in C['PHASES']:
            required=C['budget'](phase)['cpus']
            cpu={0:set(range(128))}
            called=[]
            def price():
                called.append(cpu[0])
                return priced(phase)
            fit,w=Q['fit_then_pin'](phase,price,cpu.get,cpu.__setitem__,lambda:128)
            self.assertEqual(called,[set(range(128))])
            self.assertEqual(cpu[0],set(required))
            self.assertEqual(w['pinned_after_price'],required)
            self.assertEqual(fit['siblings'],[x+64 for x in required])
            self.assertFalse(any('CPUs' in x or 'Affinity' in x for x in P['command'](
                phase,self.model.check(phase)['request'])))
            with self.assertRaises(BAD):
                Q['fit_then_pin'](phase,price,cpu.get,cpu.__setitem__,lambda:128)
            self.assertEqual(len(called),1)
            cpu[0]=set(range(128))
            def stale():
                cpu[0]={0,1}
                return price()
            with self.assertRaises(BAD):
                Q['fit_then_pin'](phase,stale,cpu.get,cpu.__setitem__,lambda:128)
            self.assertEqual(cpu[0],{0,1})
            for change in (dict(cpus=[]),dict(siblings=[]),dict(ram_bytes=1),dict(persistent_bytes=1),
                           dict(margins={'disk':-1})):
                cpu[0]=set(range(128))
                with self.assertRaises(BAD):
                    Q['fit_then_pin'](phase,lambda:dict(priced(phase),**change),cpu.get,cpu.__setitem__,lambda:128)
                self.assertEqual(cpu[0],set(range(128)))

    def test_custody_and_price_drift(self):
        for phase in C['PHASES']:
            self.mutations(phase,'admitted/full-roster-fit.json',
                           (['controller_placement','fit_without_exclusions'],False),
                           (['controller_placement','before_and_after_price'],[16,17]),
                           (['fit','margins','hard_ram'],-1),(['fit','siblings'],[]),
                           (['budget','home_bytes'],1),(['control_pair','version'],1047),
                           (['control_pair','peer264','closed'],{}),
                           (['control_pair','scope_bindings','fleet'],{}))
            self.mutations(phase,'admitted/source-containment.json',(['revision'],'f'*40),
                           (['parent_confirmation','scope_confirm'],C['CONFIRM_SOURCE']),(['runtime_seals'],{}))
            self.mutations(phase,'admitted/producer-absence.json',(['namespace_handles'],[1]))
            self.mutations(phase,'deployment-seal-receipt.json',(['members',0,'mode'],'0644'),(['members'],[]))
            self.mutations(phase,'guard-pid1.json',([0,'_PID'],'2'),([0,'INVOCATION_ID'],'1'*32))
            self.mutations(phase,E['target'](phase).name,
                           (['owner','AllowedCPUs'],'80'),(['owner','MainPID'],'12'),
                           (['private_mount_namespace','inode'],800),
                           (['guard_kept_until_physical_drain'],False),(['parser_exit'],0))

    def test_guarded_deadline_and_held_actor(self):
        for phase in C['PHASES']:
            self.mutations(phase,'physical-closure.json',
                          (['guard_cadence_usec'],1),(['deadline_satisfied'],False),
                          (['final_stop_started_monotonic_usec'],9000001),
                          (['retained_terminal','ExecMainPID'],'1'),(['retained_terminal','ExecMainStatus'],'0'),
                          (['protection_retired_monotonic_usec'],11000000),(['after_guard','consumers'],[1]),
                          (['pre_stop_timer','typed_deadline_query'],[]),(['armed_at_producer_drain','InvocationID'],'a'*32))
            name=Path(self.model.check(phase)['guarded_token']['path']).relative_to(C['KITS'][phase])
            self.mutations(phase,name,(['completed_guard','Result'],'failed'),(['publication_authorized'],True),
                           (['guard_timer','typed_deadline_reply'],'t 0'),(['guard_timer','observed_monotonic_usec'],7000000))
            self.mutations(phase,'stdout',(['same_pid_exec_attempted'],False),(['privileges_dropped'],False),
                           (['worker_started'],True),(['argv'],['231']),(['pid'],3))

    def test_every_held_mount_rechecked(self):
        for phase in C['PHASES']:
            name=Path(self.model.check(phase)['bootstrap_proof']['path']).relative_to(C['KITS'][phase])
            self.mutations(phase,name,(['node_exec_mount','flags'],['ro','nodev','nosuid','noexec']),
                           (['node_exec_mount_before','flags'],['ro']),(['scratch_mount','super_flags'],['rw']),
                           (['guarded_token'],None),(['exec_child'],{}),(['pid'],4))
            for n in range(18 if phase==VIEW else 20):
                self.mutations(phase,name,(['after',n,'flags'],['ro','nodev','nosuid']),
                               (['identities',n,'uid'],1000))


if __name__=='__main__':
    unittest.main()
