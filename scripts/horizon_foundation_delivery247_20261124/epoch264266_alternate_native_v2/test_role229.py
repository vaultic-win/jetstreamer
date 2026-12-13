"""Synthetic cut tests and an optional nine-record immutable metadata audit. No live calls."""
from copy import deepcopy
from pathlib import Path
import ast
import hashlib
import runpy
import unittest
import os

HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/'fit.py'))
R=P['ROLE']
U,W,D,V,C,S,G,T=(R[k] for k in ('PRODUCER','WATCHER','DISPATCH','WORKER','COLLECT','STRICT','GUARD','TIMER'))
A,B=R['STATE'],R['VERIFY']
REG=P['REGS']['229']
BOOT=P['BOOT']
TAG={U:R['TAG'],W:R['WATCH_TAG']}
CPUS={U:'0-5',W:'7',D:'7',V:'0-1',C:'7',S:'0-1'}
RAM={U:192,W:2,D:1,V:5,C:1,S:6}


def owner(u):
    return dict(Id=u,MainPID=R['SEEN'][u]['pid'],ControlGroup='/system.slice/'+u,InvocationID=TAG[u],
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
    claim=dict(registration=REG,manager=owner(W),watcher=R['REFS']['watcher'],
               claim=dict(unit=U,invocation_id=TAG[U],main_pid=1330286,process_start_ticks=32134479))
    diag=dict(unit=rows[U],live=role==U,launch_invocation_id=TAG[U],
              launch_receipt=REG['path'],launch_receipt_sha256=REG['sha256'])
    when='2026-12-13T22:02:58Z' if role==U else '2026-12-13T22:32:58Z'
    if role is None:
        rows[U].update(ActiveState='failed',Result='exit-code',ExecMainStatus='1',InvocationID=TAG[U])
    return [f,dict(diagnostic_replays=[sample],recorded_at_utc=when),dict(tracked_units=list(R['TRACKED'])),claim,diag,REG]


def fixture(role):
    """Exercise the complete accepted-cut parser with no production reads."""
    number=1063 if role==U else 1064
    folder=P['R']/f'horizon-foundation-seven-lane-v{number}'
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
    when=obs['recorded_at_utc']
    next_time='2026-12-13T22:32:58Z' if role==U else '2026-12-13T23:02:58Z'
    obs.update(recorded_at_utc=when,cadence=dict(routine_minimum_interval_enforced=True,minimum_interval_seconds=1800,
        observation_reason='routine',effective_not_before_utc=when,
        next_routine_observation_not_before_utc=next_time))
    observed=put(P['R']/f'horizon-resume-observer-20261120-v{number}.json',obs)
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
        tag={'227':'a'*32,'229':TAG[U],'231':'c'*32}[e]
        unit=U if e=='229' else 'example-epoch'+e+'.service'
        pid=1330286 if e=='229' else int(e)
        doc=dict(unit=unit,invocation_id=tag,main_pid=pid,process_start_ticks=32134479 if e=='229' else 700)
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


def model(phase=U):
    report,read,_,_=fixture(phase)
    evidence=P['report'](report,read)
    census=dict(recorded_unix_seconds=evidence['sample']+800,owners={name:{} for name in evidence['pinned'] if name!=U},
        verification_handoffs={},periodic_guards={'227':{},'231':{}},capacity=dict(required_disk_bytes=99999))
    proof=dict(cut=evidence['e229'],role=None,state='failed-terminal',refs=deepcopy(R['REFS']))
    return evidence,census,proof


def simulated_io():
    state={name:True for name in R['CLOSED']}
    props={n:dict(ActiveState='inactive',InvocationID='') for n in (U,W,T)}
    props[U].update(ActiveState='failed',InvocationID=TAG[U])
    props[T]['Job']=''
    files=set()
    io=dict(closed=state.__getitem__,props=lambda name,keys:props[name],exists=files.__contains__)
    return state,props,files,io


class RoleChecks(unittest.TestCase):
    def test_historical_and_closed_report_membership(self):
        for phase in (U,None):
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

    def test_each_epoch_requires_its_missing_inventory_and_exact_role(self):
        # Model the per-kit epoch selection used by each sealed contract.
        contract=P['report'].__globals__['C']
        original=contract['EPOCH']
        try:
            for epoch in (264,266):
                contract['EPOCH']=epoch
                for phase in (U,None):
                    done,read,fleet,_=fixture(phase)
                    result=P['report'](done,read)
                    self.assertEqual(result['e229'],R['observed'](*history(phase)))
                    self.assertEqual(len(result['pinned']),4 if phase==U else 3)
                    chosen,=[x for x in fleet['inventory']['entries'] if x['epoch']==epoch]
                    chosen['state']='present'
                    with self.assertRaises(AssertionError):P['report'](done,read)
        finally:
            contract['EPOCH']=original

    def test_historical_and_future_stale_or_foreign_roles(self):
        for phase in (U,None):
            for pos,key in ((1,'diagnostic_replays'),(2,'tracked_units'),(3,'registration'),(4,'live'),(4,'launch_invocation_id')):
                args=history(phase)
                args[pos][key]=[]
                with self.assertRaises((AssertionError,ValueError)):R['observed'](*args)
            for name in R['TRACKED']:
                args=history(phase)
                args[0]['unit_census'][name]['MainPID']='70'
                with self.assertRaises(AssertionError):R['observed'](*args)
            for time in ('2026-12-13T21:32:58Z','2026-12-13T22:07:49Z','2026-12-13T22:32:57Z'):
                args=history(phase)
                args[1]['recorded_at_utc']=time
                with self.assertRaises(AssertionError):R['observed'](*args)
        args=history(None)
        args[0]['unit_census'][U]['InvocationID']='e'*32
        with self.assertRaises(AssertionError):R['observed'](*args)

    def test_historical_pin_can_retire_only_once(self):
        for phase in (U,None):
            e,c,f=model(phase)
            before=deepcopy((e,c,f))
            self.assertEqual(set(R['pins'](c,e,f)),set(c['owners']))
            self.assertEqual((e,c,f),before)
            for key in R['REFS']:
                bad=deepcopy(f)
                bad['refs'][key]['sha256']='e'*64
                with self.assertRaises(AssertionError):R['pins'](c,e,bad)
            for key in e['pinned']:
                bad=deepcopy(e)
                del bad['pinned'][key]
                with self.assertRaises((KeyError,AssertionError)):R['pins'](c,bad,f)
        e,c,f=model()
        e['pinned'][U]['ticks']+=1
        with self.assertRaises(AssertionError):R['pins'](c,e,f)

    def test_no_stale_owner_no_extra_guard_no_handoff(self):
        for phase in (U,None):
            e,c,f=model(phase)
            for name in [*R['CLOSED'],'horizon-qualify-229-foreign.service','epoch229-foreign.service']:
                for field in ('owners','verification_handoffs'):
                    bad=deepcopy(c)
                    bad[field][name]={}
                    with self.assertRaises(AssertionError):R['pins'](bad,e,f)
            for mutation in (dict(active_diagnostic_229_registration=REG),dict(recorded_unix_seconds=1797199669),
                dict(periodic_guards={'227':{},'229':{},'231':{}}),dict(periodic_guards={'227':{}}),
                dict(periodic_guards={'231':{}})):
                with self.assertRaises(AssertionError):R['pins'](dict(c,**mutation),e,f)

    def test_physical_and_no_verification_checks(self):
        state,props,files,io=simulated_io()
        R['absent'](io)
        for name in state:
            state[name]=False
            with self.assertRaises(AssertionError):R['absent'](io)
            state[name]=True
        for name in props:
            old=props[name]['InvocationID']
            props[name]['InvocationID']='f'*32
            with self.assertRaises(AssertionError):R['absent'](io)
            props[name]['InvocationID']=old
        for path in R['FORBIDDEN']:
            files.add(path)
            with self.assertRaises(AssertionError):R['absent'](io)
            files.clear()

    def test_derivative_changes_only_role_hooks(self):
        source=(HERE.parent/'epoch230_99695961_matrix_v1059/pricing.py').read_bytes()
        self.assertEqual(hashlib.sha256(source).hexdigest(),'c16e4869dbb9b80fe3d685ad82bca2e04717b7804df80b773683d3a818b10e62')
        source=source.replace(b"x['epoch']==230",b"x['epoch']==C['EPOCH']")
        self.assertEqual(hashlib.sha256(source).hexdigest(),'906d488d72f4c4e2adf86745832d398d55bdb8f7b1829e2efcb4b6d19e0d2c0b')
        self.assertEqual(source,(HERE.parent/'epoch264266_compact_diagnosis/fit.py').read_bytes())
        result=R['derivative'](source)
        self.assertEqual(result,(HERE/'fit.py').read_bytes())
        def fn(data,key):
            return ast.dump(next(node for node in ast.parse(data).body if getattr(node,'name',None)==key))
        for key in ('membership','checked_controls','fresh','mask'):
            self.assertEqual(fn(source,key),fn(result,key))
        a,b=(x[x.index(b"    cap=census['capacity']"):x.index(b"def fresh(")] for x in (source,result))
        self.assertEqual(a,b)


@unittest.skipUnless(os.environ.get('E229_APPROVED_POLICY')=='1','named nine completed records only')
class ApprovedRole(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.io=runpy.run_path(str(HERE.parent/'epoch231_99958116_launcher_v4/operator_io.py'))
        cls.data=R['static'](cls.io,P)

    def test_genuine_failed_terminal_and_cross_links(self):
        self.assertEqual(len(self.data),9)
        R['check'](self.data,P)
        for key,fields in (('terminal',('private_output','unit','guard_drained','producer_drained','producer_pid','boot_id','state')),
                           ('exit',('launch','producer_invocation','producer_pid','properties','schema','boot_id')),
                           ('registration',('unit','main_pid','process_start_ticks','guard_plan','invocation_id')),
                           ('guard',('unit','invocation_id','maximum_root_physical_bytes','receipt_directory')),
                           ('watcher',('artifact','registration','unit')),
                           ('scope',('actor','producer','verification_roster','verifier_cpus','roster_release')),
                           ('installation',('scope','release','verification_release','strict_automatic')),
                           ('verification',('actor','producer_release','native_release')),
                           ('release',('qualified_controls','native_release'))):
            for field in fields:
                bad=deepcopy(self.data)
                bad[key][field]=True if bad[key][field] is None else None
                with self.assertRaises((AssertionError,KeyError,TypeError),msg=field):R['check'](bad,P)

    def test_static_plus_simulated_absence_and_saved_result(self):
        data=self.data
        row=dict(data['registration'],dispatch_release=P['SETUP'],qualified_controls=P['Q'])
        for phase in (U,None):
            e,c,f=model(phase)
            state,props,files,simulated=simulated_io()
            # Only the fixed record reads are real. All live manager checks use the fake functions.
            io=dict(simulated,identity=self.io['identity'],read=self.io['read'])
            bound=R['bind'](io,P,row,data['watcher'],c,e['e229'])
            self.assertEqual(bound,f)
            self.assertEqual(R['bind'](self.io,P,row,data['watcher'],c,e['e229'],bound),f)
            state[U]=False
            with self.assertRaises(AssertionError):R['bind'](io,P,row,data['watcher'],c,e['e229'])

    def test_immutable_metadata_not_substitutable(self):
        for key,(path,*_) in R['FILES'].items():
            for field in ('uid','size','mode','gid'):
                def identity(target):
                    row=self.io['identity'](target)
                    return dict(row,**{field:1}) if path==target else row
                with self.assertRaises(AssertionError):R['static'](dict(identity=identity,read=self.io['read']),P)


if __name__=='__main__':
    unittest.main()
