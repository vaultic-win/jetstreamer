"""No disk receipts, process reads or authority. All role changes use synthetic controls."""
from copy import deepcopy
from pathlib import Path
import ast
import hashlib
import runpy
import unittest

HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/'fit.py'))
R=P['ROLE']
U,W,D,V,C,S,G,T=(R[k] for k in ('PRODUCER','WATCHER','DISPATCH','WORKER','COLLECT','STRICT','GUARD','TIMER'))
A,B=R['STATE'],R['VERIFY']
REG=P['REGS']['229']
BOOT=P['BOOT']
TAG={u:str(i+1)*32 for i,u in enumerate((U,W,D,V,C,S))}
CPUS={U:'0-5',W:'7',D:'7',V:'0-1',C:'7',S:'0-1'}
RAM={U:192,W:2,D:1,V:5,C:1,S:6}


def owner(u):
    return dict(Id=u,MainPID='10'+TAG[u][0],ControlGroup='/system.slice/'+u,InvocationID=TAG[u],
                Job='',LoadState='loaded',ActiveState='active',SubState='running',Result='success',
                NRestarts='0',MemoryMax=str(RAM[u]<<30),MemorySwapMax='0',AllowedCPUs=CPUS[u])


def reference(p):
    return dict(path=str(p),sha256=hashlib.sha256(str(p).encode()).hexdigest())


def history(role):
    active={U,W} if role==U else {role} if role else set()
    rows={k:owner(k) if k in active else dict(Id=k,ActiveState='inactive',MainPID='0') for k in R['TRACKED']}
    f=dict(unit_census=rows,active=[dict(epoch=229)] if role==U else [])
    sample=dict(range='229-229',status='observed' if role==U else 'unavailable',producer_unit=U,
                expected_producer_invocation_id=TAG[U],observation=dict(invocation_binding_stable=True))
    claim=dict(registration=REG,manager=owner(W),claim=dict(unit=U,invocation_id=TAG[U],main_pid=101))
    diag=dict(unit=rows[U],live=role==U,launch_invocation_id=TAG[U],
              launch_receipt=REG['path'],launch_receipt_sha256=REG['sha256'])
    return [f,dict(diagnostic_replays=[sample]),dict(tracked_units=list(R['TRACKED'])),claim,diag,REG]


class Model:
    def __init__(self,phase,previous='auto'):
        if previous=='auto': previous=C if phase==C else U
        self.docs={}
        self.pid1={u:'s=cursor-'+TAG[u] for u in TAG}
        self.drained={u:True for u in [*TAG,G]}
        self.cut=R['observed'](*history(previous))
        self.row=dict(unit=U,invocation_id=TAG[U],main_pid=101,qualified_controls=P['Q'],dispatch_release=P['SETUP'])
        self.watch=dict(registration=REG,unit=W,watcher=owner(W),artifact=reference('/collector'))
        self.timer=dict(ActiveState='inactive',InvocationID='',Job='')
        self.io=dict(read=lambda r:self.docs[Path(r['path'])],exists=self.docs.__contains__,ref=reference,
            identity=lambda path:dict(uid=0,mode=0o400,size=1000),closed=self.drained.__getitem__,
            props=lambda name,keys:self.timer,
            success=lambda name,tag,boot:dict(__CURSOR=self.pid1[name] if tag==TAG[name] and boot==BOOT else ''))
        self.census=c=dict(owners={},periodic_guards={'227':{},'231':{}},verification_handoffs={},
                           capacity=dict(verification_handoff_disk_bytes=0,required_disk_bytes=200<<30))
        if phase==U:
            c.update(active_diagnostic_229_registration=REG)
            c['periodic_guards']['229']={}
            for k in (U,W):
                c['owners'][k]=dict(systemd=owner(k),process_start_ticks=430)
            return
        if phase in R['LATER']:
            _,_,disk,path=R['LATER'][phase]
            c['owners'][phase]=dict(systemd=owner(phase),process_start_ticks=608,memory_current_bytes=112000)
            c['verification_handoffs'][phase]=reference(path)
            c['capacity']['verification_handoff_disk_bytes']=disk
            self.drained[phase]=False
        def add(path,**record):
            self.docs[path]=record
            return reference(path)
        producer=dict(Id=U,InvocationID=TAG[U],ExecMainPID='101',Result='success',ExecMainStatus='0')
        ex=add(A/'exit/pid1-exit.json',launch=REG,producer_invocation=TAG[U],producer_pid=101,boot_id=BOOT,properties=producer)
        art=dict(native_manifest_complete_verified=True,independent_full_poh_verified=False,
                 archive=reference(R['ARCHIVE']),manifest=reference(R['ARCHIVE']+'.segment.json'))
        fail=phase=='failed'
        term=add(A/'terminal.json',schema='foundation-epoch229-99001853-retained-disk-terminal-v5',epoch=229,unit=U,
            invocation_id=TAG[U],launch=REG,producer_drained=True,guard_drained=True,publication_authorized=False,
            producer=producer,producer_pid=101,boot_id=BOOT,pid1_exit=ex,timer=dict(Id=T,**self.timer),
            guard=dict(Id=G,ActiveState='inactive'),state='failed-needs-repair' if fail else 'checkpoint-verified',
            failure='failed' if fail else None,bootstrap_slot=98978468,first_recorded_slot=98978469,
            last_slot=99001853,recorded_positions=23385,private_output=None if fail else art)
        if fail:return
        actor=dict(path=str(B/'verify-private.py'),sha256=R['ACTOR'])
        reader=dict(path='/reader',sha256=R['READER'])
        release=reference(B/'verification-release.json')
        native=P['ACCEPTED']['native']
        scope=add(B/'dispatch-scope.json',schema='foundation-epoch229-99001853-private-verification-scope-v5',
            producer=U,guarded_replay_profile=P['PEER']['PROFILE'],actor=actor,reader=reader,verification_roster=native,
            handback_unit=D,collection_unit=C,verifier_cpus=[0,1],publication_authorized=False,roster_release=release)
        self.docs[Path(P['INST']['path'])]=dict(scope=scope)
        closure=dict(terminal=term,registration=REG,watcher=P['WATCH']['229'],
                     pid1_success={k:self.pid1[k] for k in (U,W)})
        dispatch=add(B/('dispatch-'+TAG[D]+'.json'),scope=scope,closure=closure,actor=actor,owner=owner(D),
                     publication_authorized=False)
        admission=add(B/'admission.json',scope=scope,terminal=term,actor=actor,verifier=reader,closure=closure,dispatch=dispatch,
            fit=dict(memory_bytes=5<<30,evidence_bytes=64<<20,roster_release=release,verification_roster=native),
            publication_authorized=False)
        launch=add(B/'launch.json',admission=admission,owner=owner(V),terminal=term)
        if phase==V:return
        completed=add(B/'completion.json',schema='foundation-epoch229-99001853-retained-independent-private-poh-v5',
            launch=launch,terminal=term,reader=reader,producer_invocation=TAG[U],verifier_invocation=TAG[V],
            full_poh_verified=True,publication_authorized=False,archive=art['archive'],manifest=art['manifest'],
            positions=23385,blocks=21800,skipped_slots=1585)
        if phase==C:return
        drain=add(B/'verified-drain.json',completion=completed,launch=launch,verifier_invocation=TAG[V],
            pid1_success_cursor=self.pid1[V],guarded_producer_closed=True,publication_authorized=False)
        if phase=='done':return
        sp=add(A/'strict-overlap-plan.json',schema='foundation-229-99001853-retained-strict-prefix-plan-v5',epoch=229,
            strict_overlap_required=True,history_exception_allowed=False,publication_authorized=False,
            memory_bytes=6<<30,evidence_bytes=64<<20,cpus=[0,1],siblings=[64,65],maximum_seconds=1800,
            source=R['SOURCE'],collector=self.watch['artifact'],dispatch_release=P['SETUP'],registration=REG,
            terminal=term,completion=completed,drain=drain)
        sl=add(A/'strict-launch.json',owner=owner(S),plan=sp,boot=BOOT,publication_authorized=False)
        if phase==S:return
        result=dict(plan=sp,successor=term,successor_drain=drain,positions=15636,blocks=14500,skips=1136,
                    strict_overlap_accepted=True,publication_authorized=False)
        add(A/'strict-overlap-verified-drain.json',launch=sl,pid1_success_cursor=self.pid1[S],result=result,
            strict_overlap_verified=True,publication_authorized=False)

    def check(self,saved=None):
        proof=R['bind'](self.io,P,self.row,self.watch,self.census,self.cut,saved)
        if saved is not None:assert proof==saved
        pinned={U:dict(iid=TAG[U],pid='101',ticks=430)} if U in self.cut['active'] else {}
        active=R['pins'](self.census,dict(pinned=pinned,e229=self.cut),proof)
        assert set(active)==({proof['role']} if proof['role'] else set())
        return proof


def fixture(role):
    """Exercise the complete accepted-cut parser with no production reads."""
    folder=P['R']/'horizon-foundation-seven-lane-v9999'
    records={}
    def put(path,doc):
        ref=reference(path) if isinstance(path,Path) else path
        records[ref['path']]=(ref,doc)
        return ref
    def read(ref):
        expected,doc=records[ref['path']]
        assert expected==ref
        return doc
    fleet,obs,plan,claim,diagnostic,_=history(role)
    when='2030-01-01T10:00:00+00:00'
    obs.update(recorded_at_utc=when,cadence=dict(routine_minimum_interval_enforced=True,minimum_interval_seconds=1800,
        observation_reason='routine',effective_not_before_utc=when,
        next_routine_observation_not_before_utc='2030-01-01T10:30:00+00:00'))
    observed=put(P['R']/'horizon-resume-observer-20261120-v9999.json',obs)
    plan.update(observer=observed,diagnostics=[],gates={})
    bound=put(folder/'fleet-plan.json',plan)
    fleet.update(sampled_at_utc=when,producer_mutations=False,remote_mutations=False,publication_authorized=False,
        first_epoch=201,last_epoch=300,
        inventory=dict(anomalies=0,entries=[dict(epoch=i,state='missing') for i in range(201,301)]),
        observer_receipt=observed['path'],observer_sha256=observed['sha256'],plan=bound['path'],plan_sha256=bound['sha256'],
        diagnostics=[],active=[])
    review=dict(qualified=P['Q'],transition=P['TRANSITION'],release=P['RELEASE'],publication_authorized=False,
                builds=P['ACCEPTED'],proof=dict(checked_tip='aaa'),tip='aaa',
                original227=dict(registration=P['REGS']['227']),claims={})
    for e,reg in P['REGS'].items():
        tag={'227':'a','229':'1','231':'c'}[e]*32
        unit=U if e=='229' else 'example-epoch'+e+'.service'
        pid=101 if e=='229' else int(e)
        doc=dict(unit=unit,invocation_id=tag,main_pid=pid,process_start_ticks=700)
        put(reg,doc)
        if e in P['WATCH']:
            review['claims'][e]=dict(claim=doc,registration=reg,watcher=P['WATCH'][e],manager=owner(W))
        plan['diagnostics'].append(dict(epoch=int(e),unit=unit,launch_receipt=reg,invocation_id=tag))
        plan['gates'][e]=dict(evidence=[reg])
        manager=fleet['unit_census'].setdefault(unit,dict(Id=unit,MainPID=str(pid),InvocationID=tag,NRestarts='0'))
        live=e!='229' or role==U
        ref=dict(epoch=int(e),launch_receipt=reg['path'],launch_receipt_sha256=reg['sha256'])
        fleet['diagnostics'].append(dict(ref,unit=manager,launch_invocation_id=tag,live=live))
        if live:
            fleet['active'].append(dict(ref,producer=manager,phase='diagnostic-qualification'))
    delivered=dict(Id='test-delivery-256.service',MainPID='666',InvocationID='f'*32)
    put(P['HAND'],dict(owner=delivered,process_start_ticks=960))
    fleet['active'].append(dict(epoch=256,live=True,ordinary_replay_claim=False,evidence=[None,P['HAND']],
        expected_invocation_id=delivered['InvocationID'],unit=delivered))
    cfg={P['JOINT']:dict(review=review),'live_diagnostics':P['REGS']}
    cfg.update({k+'_acceptance':v for k,v in P['ACCEPTED'].items()})
    done=put(folder/'completion.json',dict(controls=P['ACCEPTED'],archive_publications=[],observer=observed,
             fleet=put(folder/'fleet.json',fleet),configuration=put(folder/'reporting-config.json',cfg)))
    return done,read,fleet,plan


class RoleChecks(unittest.TestCase):
    def test_bound_successor_states_keep_full_census(self):
        for phase,label in [(U,'replay'),('failed','failed-terminal'),(V,'full-poh-running'),
                            (C,'collecting'),('done','full-poh-drained'),(S,'strict-running'),
                            ('compared','strict-drained')]:
            m=Model(phase)
            before=deepcopy(m.census)
            proof=m.check()
            self.assertEqual(proof['state'],label)
            self.assertEqual(before,m.census)
            self.assertEqual(m.check(proof),proof)

    def test_cut_identities(self):
        for phase in (U,V,C,S,None):
            R['observed'](*history(phase))
        for phase in (V,C,S):
            m=Model(phase,phase)
            m.check()
            c=m.census['owners'][phase]['systemd']
            c['MainPID']='10'
            with self.assertRaises(AssertionError):m.check()
        for x,y in ((C,V),(S,C),(S,V),(S,'done'),(V,'failed'),(None,U),(U,C)):
            with self.assertRaises(AssertionError):Model(y,x).check()

    def test_dispatch_and_topology_drift(self):
        for phase in (V,C,S):
            m=Model(phase)
            c=m.census
            entry=c['owners'][phase]
            for row,bad in [(entry,dict(process_start_ticks=0,memory_current_bytes=20<<30)),
                            (entry['systemd'],dict(MemoryMax='10',MemorySwapMax='1',ControlGroup='',AllowedCPUs='20-21',
                             InvocationID=TAG[U],MainPID='3',Id=S if phase!=S else V,ActiveState='inactive',NRestarts='1')),
                            (c['capacity'],dict(verification_handoff_disk_bytes=1)),
                            (c,dict(active_diagnostic_229_registration=REG,verification_handoffs={},
                                    periodic_guards={'227':{},'229':{},'231':{}}))]:
                for key,value in bad.items():
                    old=row.get(key)
                    row[key]=value
                    with self.assertRaises(AssertionError,msg=key):m.check()
                    row[key]=old
            for name in [D,W,U,G,'foundation-229-unknown.service']:
                c['owners'][name]={}
                with self.assertRaises(AssertionError):m.check()
                del c['owners'][name]
            c['verification_handoffs'][phase]=dict(reference(R['LATER'][phase][-1]),sha256='f'*64)
            with self.assertRaises(AssertionError):m.check()

    def test_closure_missing_or_forged(self):
        for phase in (V,C,S,'compared'):
            for path in list(Model(phase).docs):
                m=Model(phase)
                del m.docs[path]
                with self.assertRaises((AssertionError,KeyError)):m.check()
        for p,keys in [(A/'terminal.json',('boot_id','launch','unit','guard_drained','producer_drained','producer_pid','epoch','recorded_positions')),
                       (B/'admission.json',('actor','scope','terminal','verifier','publication_authorized')),
                       (B/'completion.json',('launch','reader','full_poh_verified','positions','blocks','skipped_slots','manifest')),
                       (B/'verified-drain.json',('completion','verifier_invocation','guarded_producer_closed','pid1_success_cursor')),
                       (A/'strict-overlap-plan.json',('collector','source','strict_overlap_required','completion','history_exception_allowed')),
                       (A/'strict-launch.json',('plan','boot','publication_authorized')),
                       (A/'strict-overlap-verified-drain.json',('launch','strict_overlap_verified','pid1_success_cursor'))]:
            for key in keys:
                m=Model('compared')
                m.docs[p][key]=None
                with self.assertRaises((AssertionError,KeyError,TypeError),msg=key):m.check()

    def test_current_and_saved_roles_are_distinct(self):
        m=Model(V)
        proof=m.check()
        for name in (U,W,S,D,G,C):
            m.drained[name]=False
            with self.assertRaises(AssertionError):m.check()
            m.drained[name]=True
        m.timer['ActiveState']='active'
        with self.assertRaises(AssertionError):m.check()
        # Reader may have finished during the candidate. Preserve original launch and role.
        m=Model('done')
        m.census=Model(V).census
        self.assertEqual(m.check(proof),proof)
        with self.assertRaises(AssertionError):m.check()
        proof['refs']['launch']['sha256']='7'*64
        with self.assertRaises(AssertionError):m.check(proof)

    def test_report_rejects_unknown_lineage_or_cut(self):
        for pos,key in ((1,'diagnostic_replays'),(2,'tracked_units'),(3,'registration'),(4,'live'),(4,'launch_invocation_id')):
            args=history(V)
            args[pos][key]=[]
            with self.assertRaises((AssertionError,ValueError)):R['observed'](*args)
        args=history(V)
        args[0]['unit_census'][D]=owner(D)
        with self.assertRaises(AssertionError):R['observed'](*args)

    def test_complete_report_parser_and_membership(self):
        for phase in (U,D,V,C,S,None):
            done,read,fleet,plan=fixture(phase)
            result=P['report'](done,read)
            self.assertEqual(result['e229'],R['observed'](*history(phase)))
            self.assertEqual(len(result['pinned']),4 if phase==U else 3)
            self.assertEqual(result['deadline']-result['sample'],1800)
            plan['gates']['229']['evidence'].clear()
            with self.assertRaises(AssertionError):P['report'](done,read)
            plan['gates']['229']['evidence'].append(REG)
            fleet['active'].pop()
            with self.assertRaises(AssertionError):P['report'](done,read)

    def test_cut_replay_cannot_substitute_another_guard_or_predecessor(self):
        for phase in (U,V,'done',S):
            model=Model(phase)
            role=model.check()
            before=deepcopy(model.census)
            for key in ('227','231'):
                model.census['periodic_guards'].pop(key)
                with self.assertRaises(AssertionError):model.check()
                model.census=deepcopy(before)
            if phase!=U:
                model.census['periodic_guards']['229']={}
                with self.assertRaises(AssertionError):model.check()
            model.census=deepcopy(before)
            self.assertEqual(role,model.check())
            if phase==U:continue
            for key in ('producer_invocation','launch','boot_id','producer_pid'):
                ex=model.docs[A/'exit/pid1-exit.json']
                old=ex[key]
                ex[key]=None
                with self.assertRaises(AssertionError):model.check()
                ex[key]=old

    def test_derivative_is_exact_and_does_not_relax_resource_arithmetic(self):
        source=(HERE.parent/'epoch230_99695961_matrix_v1059/pricing.py').read_bytes()
        source=source.replace(b"x['epoch']==230",b"x['epoch']==C['EPOCH']")
        self.assertEqual(source,(HERE.parent/'epoch264266_compact_diagnosis/fit.py').read_bytes())
        result=R['derivative'](source)
        self.assertEqual(result,(HERE/'fit.py').read_bytes())
        def fn(data,key):
            return ast.dump(next(node for node in ast.parse(data).body if getattr(node,'name',None)==key))
        for key in ('membership','checked_controls','fresh','mask'):
            self.assertEqual(fn(source,key),fn(result,key))
        a,b=(x[x.index(b"    cap=census['capacity']"):x.index(b"def fresh(")] for x in (source,result))
        self.assertEqual(a,b)


if __name__=='__main__':
    unittest.main()
