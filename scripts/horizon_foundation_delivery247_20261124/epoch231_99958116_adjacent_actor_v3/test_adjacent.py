"""Small authentic receipts, local Git, and in-memory mutations only."""
from copy import deepcopy
from pathlib import Path
import os
import ast
import runpy
import unittest

HERE=Path(__file__).resolve().parent
TREE=HERE.parents[2]
Q=runpy.run_path(str(HERE/'qualify.py'))
F=runpy.run_path(str(HERE/'production_fields.py'))
C,N,P,X,M,A,J,S,E,L=(Q[k] for k in ('C','N','P','X','M','A','J','S','E','L'))
BAD=(KeyError,AssertionError,ValueError,TypeError)
R,H=Q['R'],Q['H']
REF=C['ref']
VIEW,PHASE=C['PHASES']
REPORT=J['V1050']
KIT=C['REHEARSAL']
STATE=C['STATE']
SYNTHETIC_TIME=90000


def ref(path,item):
    return C['ref'](path,C['sha'](C['encode'](item)))


def meta(r,i):
    return dict(r,kind='metadata',destination=r['path'],uid=0,gid=1000,mode=0o440,
                device=66305,inode=i,ctime_ns=111,mtime_ns=110,size=10)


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
    def __init__(self,fixture):
        self.data={}
        self.old=fixture.original
        self.p=fixture.p
        self.pair=fixture.real_pair()
        self.hashes={n:C['sha'](f.read_bytes()) for n,f in X['paths'](P['TREE']).items()}
        self.node=fixture.node
        self.meta={k:self.old[k] for k in ('profile','rejection_source','image_plan')}
        self.meta.update(production_sources=fixture.prod,previous_actor=C['ORIGINAL_ACCEPTED'],
                         parent_route=fixture.route,activation=fixture.binding)
        self.runtime=dict(metadata=fixture.old['runtime_seals']['metadata'],
                          production=self.seal(C['ACTORS'],fixture.prod))
        self.image=fixture.old['image_seal']
        self.refs={VIEW:C['VIEW_VERIFIED']}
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
        return ref(path,document)

    def read(self,reference):
        if reference['path'] not in self.data:
            return M['bound'](reference)
        value=self.data[reference['path']]
        assert ref(reference['path'],value)==reference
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
        j=J['module']()
        release=j['RELEASE']
        budget=C['budget'](phase)
        helpers=old['helpers']|{name:v[1] for name,v in J['HELPERS'].items()}
        r=dict(schema='foundation-231-99958116-retry-guarded-exec-request-v3',phase=phase,
            report=REPORT,history=old['history'],release=release,scope_confirmation=C['EVIDENCE'],
            revision=X['BASE'],operator_hashes=hashes,helpers={} if view else helpers,
            active_controls=j['BUILDS'],admission_controller=old['admission_controller'],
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
        source=self.save(top/'source-containment.json',dict(revision=r['revision'],current_tip=self.pair['original']['checked_source'],
            operator_hashes=hashes,production_sources=r['production_sources'],runtime_seals=self.runtime,
            parent_confirmation=C['EVIDENCE'],verified264=closed,publication_authorized=False))
        cpus={0:set(range(128))}
        fit,place=Q['fit_then_pin'](phase,lambda:priced(phase),cpus.get,cpus.__setitem__,lambda:128)
        pair=self.pair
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


class Adjacent(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p,cls.layout,cls.node,cls.original,cls.view,cls.old,cls.route=X['historical'](TREE)
        cls.prod={name:C['sha'](path.read_bytes()) for name,path in X['paths'](TREE).items() if name in C['ACTOR_FILES']}
        cls.j=J['module']()
        cls.binding=J['binding'](cls.j)

    def auth(self,alter_admission=None,alter_plan=None,alter_scope=None,alter_accepted=None,now=SYNTHETIC_TIME):
        # Model a future result in memory. No future acceptance is read from disk.
        p=self.p
        accepted=dict(self.old,schema='foundation-231-99958116-retry-exec-verdict-v3',unit=C['REHEARSAL_UNIT'],
                      guard_unit=C['REHEARSAL_GUARD'],actor=C['ref'](C['ACTORS']/'startup.py',self.prod['startup.py']),
                      previous_actor=C['ORIGINAL_ACCEPTED'],production_sources=self.prod,parent_route=self.route)
        if alter_accepted:accepted=alter_accepted(accepted)
        key=ref(KIT/'accepted-actor.json',accepted)
        a=F['admission'](p,key,ref(STATE/'preflight.json',1),ref(STATE/'release.json',2),
                         ref(STATE/'new-census.json',3),self.j['RELEASE'],J['V1050'],dict(epoch=231,state='missing'),
                         ref(STATE/'source.json',4),ref(STATE/'fit.json',5),8888888888,SYNTHETIC_TIME)
        if alter_admission:a=alter_admission(a)
        ar=ref(STATE/'admitted/admission.json',a)
        plan=C['node_plan'](p,ar,8888888888)
        if alter_plan:plan=alter_plan(plan)
        pr=ref(STATE/'admitted/node_plan.json',plan)
        s=F['startup'](p,accepted,a,ar,pr,[meta(ar,1),meta(pr,2)],123,124)
        if alter_scope:s=alter_scope(s)
        def reader(row):
            return {key['sha256']:accepted,ar['sha256']:a,pr['sha256']:plan}[row['sha256']]
        self.assertEqual(S['authorize']('production',s,p,reader,now),a)
        return s,a,plan

    def test_actual_receipts_and_all_five_compiled_sources(self):
        self.assertEqual(self.route['feature'],'epoch231-retained-99958116-diagnostic')
        self.assertEqual(self.old['parent_view'],C['VIEW_VERIFIED'])
        self.assertEqual(self.node,self.view['node_exec_binding'])
        self.assertEqual(len(set(self.route['compiled_files'])|set(X['S']['FILES'])),5)
        self.assertEqual(len(self.route['fields']),13)
        for field in self.route['compiled_files']:
            drain=M['bound'](C['DRAIN'])
            drain['native_registered_checkout_inputs'][field]='0'*64
            with self.assertRaises(BAD):
                X['compiler_route'](TREE,self.p,lambda r:drain if r==C['DRAIN'] else M['bound'](r))

    def real_pair(self):
        j=self.j
        b=self.binding
        read=M['bound']
        x=j['scope'](b,read)
        self.assertEqual(x['roster_release'],j['RELEASE'])
        doc=read(J['V1050'])
        cfg,obs=read(doc['configuration']),read(doc['observer'])
        k=j['K']
        live=j['A']['launch'](b['prior']['activation'],read,read(k['PEERS']['212'])['watcher'])
        rv=cfg['recovery_delivery256']['review']
        pair=dict(active212=live,active266=k['launch266'](read),peer264=k['peers'](read),delivery256=None,
             prior_scope=read(k['QUAL'])['scope_bindings'],prior_proof=cfg['joint_115174703']['review']['proof'],
             scope_bindings=x,proof=rv['proof'],switches=rv['peers'],completion253=None,roster=rv['artifacts']['native'],
             activation=b,publication_authorized=False,report=J['V1050'],original=dict(checked_source=rv['tip']))
        pair['peer_states']={e:j['lifecycle'](e,pair['active'+e],pair['switches'][e],read,None,None,
                                                   exists=lambda path:False) for e in ('212','266')}
        now=j['Q']['timestamp'](obs['recorded_at_utc'])
        pair.update(j['report_fields'](J['V1050'],b,pair,read,now))
        return pair

    def test_real_v1050_controls_and_paired_switches(self):
        pair=self.real_pair()
        j,b,read=self.j,self.binding,M['bound']
        doc=read(J['V1050'])
        rv=read(doc['configuration'])['recovery_delivery256']['review']
        now=j['Q']['timestamp'](pair['sampled_at_utc'])
        self.assertEqual(pair['version'],1050)
        self.assertEqual(j['archived'](pair,J['V1050'],b,read),b)
        J['fields'](j,J['V1050'],pair,b,rv['tip'])
        with self.assertRaises(BAD): J['binding'](j,None,'a'*64)
        with self.assertRaises(BAD): A['window'](pair,now+1620)
        with self.assertRaises(BAD): J['fields'](j,J['V1050'],dict(pair,version=1049),b,rv['tip'])

    def test_new_actors_and_retained_bytes(self):
        old=self.old['production_sources']
        self.assertEqual(set(old),set(self.prod))
        self.assertEqual({k for k in old if old[k]!=self.prod[k]},{'startup.py','contract.py'})
        self.assertEqual(len(X['paths'](TREE)),13)
        self.assertNotEqual(KIT,C['ORIGINAL_REHEARSAL'])
        self.assertEqual(C['ACTORS'],STATE/'production-v3')
        self.assertEqual(self.original['helpers']['pricing.py'],self.original['operator_hashes']['pricing6.py'])
        self.assertEqual(len(self.original['helpers']|J['HELPERS']),24)
        self.assertEqual(set(self.original['helpers']|J['HELPERS'])&X['paths'](TREE).keys(),set())
        for file in ('namespace.py','lifecycle.py'):
            self.assertEqual((HERE/file).read_bytes(),(X['OLD']/file).read_bytes())
        for path in HERE.glob('*.py'):ast.parse(path.read_text())

    def test_rehearsal_rejects_production(self):
        stored={}
        def save(path,document):
            r=ref(path,document)
            stored[str(path)]=document
            return r
        def read(r):
            return stored.get(r['path']) or M['bound'](r)
        rid=ref(KIT/'request.json',1)
        r=dict(previous_actor=C['ORIGINAL_ACCEPTED'],profile=C['PROFILE'],production_sources=self.prod,
               operator_hashes=self.prod,parent_view=C['VIEW_VERIFIED'],rejection_source=C['PARSER'],
               report=J['V1050'],budget=C['budget'](PHASE),release=self.j['RELEASE'])
        s,sr=Q['assemble'](PHASE,self.p,self.node,rid,r,ref(KIT/'absence.json',2),ref(KIT/'source.json',3),
                 dict(census=ref(KIT/'census.json',4)),ref(KIT/'fit.json',5),[1,2],C['BOOT'],123,124,save,
                 lambda path:{k:v for k,v in meta(ref(path,6),123).items() if k in N['FIELDS']},read)
        self.assertFalse(read(s['node_plan'])['plan_opening_authorized'])
        self.assertEqual(s['argv'],[C['NODE']['path'],C['PROBE']])
        self.assertEqual(read(sr),s)
        for case in (dict(argv=self.auth()[0]['argv']),dict(replay_admitted=True),dict(phase='production'),
                     dict(parent_view=C['ORIGINAL_ACCEPTED']),dict(previous_actor=C['VIEW_VERIFIED'])):
            with self.assertRaises(BAD):
                S['authorize'](PHASE,s|case,self.p,read)
        with self.assertRaises(BAD):S['authorize']('production',s,self.p,read)

    def test_complete_actual_production_predicate(self):
        s,a,plan=self.auth()
        self.assertEqual(a['schema'],'jetstreamer-epoch231-adjacent-admission-v1')
        self.assertEqual(set(plan),set(self.route['fields']))
        self.assertEqual(a['predecessor_verification'],plan['predecessor_verification'])
        self.assertEqual(len(s['profile']['file_bindings']),20)
        self.assertEqual(s['properties']['RuntimeMaxSec'],'32400')
        self.assertNotIn('SuccessExitStatus',s['properties'])
        self.assertEqual(s['argv'][:4],[C['NODE']['path'],'231',str(C['ROOT']/'ledger'),'--verify'])
        self.assertEqual(len(s['argv']),6)
        self.assertEqual(self.auth(now=SYNTHETIC_TIME+900)[1],a)
        for now in (SYNTHETIC_TIME-1,SYNTHETIC_TIME+901):
            with self.assertRaises(BAD):self.auth(now=now)

    def test_wrong_admissions(self):
        cases=dict(schema='jetstreamer-epoch231-hourly-admission-v1',epochs=[231,232],first_slot=1,
                   last_slot=C['LAST']-1,node_sha256='1'*64,worker_sha256='2'*64,scratch_mount_bytes=1,
                   hourly_source_sha256='3'*64,index_projection_sha256='4'*64,snapshot_sha256='5'*64,
                   predecessor_verification=C['ORIGINAL_ACCEPTED'],predecessor_terminal=C['VIEW_VERIFIED'],
                   producer_unit='other.service',run_root='/tmp',guard_unit=C['REHEARSAL_GUARD'],
                   previous_actor=C['VIEW_VERIFIED'],parent_view=C['ORIGINAL_ACCEPTED'],publication_authorized=True,
                   replay_admitted=False,admitted=False,minimum_free_bytes=0,recorded_unix_seconds=True,
                   complete_fleet_and_century_floor_bound=False,actual_guard_and_owner_qualified=False)
        for name,value in cases.items():
            with self.subTest(name=name),self.assertRaises(BAD):
                self.auth(alter_admission=lambda a:a|{name:value})

    def test_all_unknown_or_drifted_plan_fields(self):
        for key in C['FIELDS']|{'extra'}:
            with self.subTest(key=key),self.assertRaises(BAD):
                self.auth(alter_plan=lambda a:a|{key:None})
        for key in C['FIELDS']:
            with self.subTest(omitted=key),self.assertRaises(BAD):
                self.auth(alter_plan=lambda a:{n:v for n,v in a.items() if n!=key})

    def test_no_previous_or_unverified_actor(self):
        for case in (dict(actor=self.old['actor']),dict(accepted=False),dict(mounts_drained=False),
                     dict(unit=self.old['unit']),dict(replay_started=True),dict(schema=self.old['schema']),
                     dict(production_sources=self.old['production_sources'])):
            with self.assertRaises(BAD):self.auth(alter_accepted=lambda s:s|case)
        for case in (dict(argv=[C['NODE']['path'],C['PROBE']]),dict(replay_admitted=False),
                     dict(actor=self.old['actor']),dict(properties=self.p['properties'])):
            with self.assertRaises(BAD):self.auth(alter_scope=lambda s:s|case)

    def test_complete_guarded_chain_and_archived_fit(self):
        test=Model(self)
        result=test.add(PHASE)
        self.assertEqual(result['parent_route'],self.route)
        self.assertFalse(result['replay_admitted'])
        self.assertEqual(result['node_exec_binding'],self.node)
        self.assertEqual(result['previous_actor'],C['ORIGINAL_ACCEPTED'])
        for row,key,value in ((result['request'],'helpers',{}),(result['fit'],'minimum_free_bytes',0),
                              (result['scope'],'replay_admitted',True),(result['guarded_token'],'epoch',230),
                              (result['physical_closure'],'after_guard',{'still_live':True})):
            def altered(r):
                body=test.read(r)
                return body|{key:value} if r==row else body
            with self.subTest(key=key),self.assertRaises(BAD):test.check(PHASE,reader=altered)
        with self.assertRaises(BAD):test.check(PHASE,raw=b'unqualified')

    def test_cpu_and_memory(self):
        b=C['budget'](PHASE)
        self.assertEqual((b['cpus'],b['siblings']),([16,17,18,19,26,27],[80,81,82,83,90,91]))
        self.assertEqual((b['ram_bytes'],b['home_bytes']),(209916526592,26038239232))
        self.assertEqual(b['controller_bytes'],512<<20)
        allcpus=set(range(128))
        fit={k:b[k] for k in ('cpus','siblings','ram_bytes')}
        fit.update(persistent_bytes=b['home_bytes'],margins=dict(available_ram=1,hard_ram=1,disk=1))
        masks=[allcpus]
        _,placement=Q['fit_then_pin'](PHASE,lambda:fit,lambda _:masks[-1],lambda _,cpus:masks.append(cpus),lambda:128)
        self.assertEqual(placement['pinned_after_price'],b['cpus'])
        with self.assertRaises(BAD):
            Q['fit_then_pin'](PHASE,lambda:fit,lambda _:set(b['cpus']),None,lambda:128)


if __name__=='__main__':
    unittest.main()
