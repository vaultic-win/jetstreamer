"""Metadata-only fixtures. No system manager, kernel, reader, data or cache operations."""
from contextlib import contextmanager
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
import hashlib
import json
import os
import runpy
import unittest

HERE=Path(__file__).resolve().parent
A=runpy.run_path(str(HERE/'phase227.py'))
for key in ('BOOT','SUCCESS','FAILED','REG','SWITCH','OLD','PRODUCER','CTRL','IID','OWNER','CONTROL_IID',
            'RAM','DISK','VIEWS','STATE','OUTPUT','PROFILE','CONTROLLER','CANONICAL','LAST','ACCOUNTS','pin'):
    globals()[key]=A[key]


def tag(path):
    return hashlib.sha256(str(path).encode()).hexdigest()


def owner(unit,iid,admin=False):
    return dict(Id=unit,InvocationID=iid,MainPID='789',ControlGroup='/system.slice/'+unit,
        ActiveState='active',AllowedCPUs='45' if admin else '38-39',MemoryMax=str(1<<30 if admin else RAM),MemorySwapMax='0')


def manager(unit,iid,message=SUCCESS):
    return dict(UNIT=unit,INVOCATION_ID=iid,_PID='1',_UID='0',_BOOT_ID=BOOT,MESSAGE_ID=message,
        __CURSOR='cursor-'+iid,EXIT_STATUS='1' if message==FAILED else '0')


def standby(unit):
    return dict(Id=unit,ActiveState='inactive',MainPID='0',ControlGroup='',InvocationID='',Job='')


class Fixture:
    def put(self,path,doc,sha=None):
        path=str(path)
        r=pin(path,sha or tag(path))
        self.files[path]=(r,doc)
        return r

    def read(self,r):
        ref,doc=self.files[r['path']]
        assert r==ref
        return doc

    def __init__(self,phase='strict',sample_live=True):
        self.files={}
        self.capture=A['capture']
        self.cut=dict(registration=REG,producer=IID,controller=CONTROL_IID,live=sample_live,observed={})
        self.census=dict(owners={},verification_handoffs={},checkpoint_227_controllers=[],
           periodic_guards={'231':{}},capacity=dict(verification_handoff_disk_bytes=0,checkpoint_227_controller_memory_bytes=0))
        self.states={u:standby(u) for u in A['TRACKED']|{A['GUARD']}}
        self.io=dict(exists=lambda p:str(p) in self.files,read=self.read,closed=lambda u:True,
            identity=lambda p:dict(uid=0,mode=0o400,size=1),pid1=lambda u,tag,b:[manager(u,tag,FAILED)],
            ref=lambda p:self.files[str(p)][0],
            props=lambda u,ks:({k:self.states[u][k] for k in ks} if u!=A['TIMER'] else dict(ActiveState='inactive',Job='')))
        self.put(REG['path'],dict(controller_launch=CONTROLLER,invocation_id=IID,profile=PROFILE),REG['sha256'])
        self.put(CONTROLLER['path'],dict(owner=owner(CTRL,CONTROL_IID,True)),CONTROLLER['sha256'])
        self.old=dict(scopes={})
        self.new=dict(old_installation=OLD,scopes={})
        self.put(OLD['path'],self.old,OLD['sha256'])
        self.put(SWITCH['path'],self.new,SWITCH['sha256'])
        passed=phase!='failed-replay'
        self.t=dict(schema='foundation-epoch227-checkpoint-98265248-terminal-v1',epoch=227,unit=PRODUCER,invocation_id=IID,
          launch=REG,producer_drained=True,guard_drained=True,guard_drain=dict(ActiveState='inactive',MainPID='0',ControlGroup='',Job=''),
          exit_status=0 if passed else 1,terminal_checkpoint_verified=passed,publication_authorized=False,protective_stop=None,
          terminal_accounts_hash=ACCOUNTS if passed else None,terminal_blockhash=LAST if passed else None,
          private_output=pin(OUTPUT,tag(OUTPUT)) if passed else None,
          pid1=self.put(STATE/'pid1.jsonl',[manager(PRODUCER,IID,SUCCESS if passed else FAILED)]))
        self.term=self.put(STATE/'terminal.json',self.t)
        if sample_live:self.census['closed_epoch227_checkpoint']=self.term
        if not passed:return
        self.closed=dict(boot_id=BOOT,prior_full_poh=A['PRIOR'],prior_poh_drain=A['PRIOR_DRAIN'],terminal=self.term,producer_launch=REG,pid1_success={PRODUCER:'cursor-'+IID,CTRL:'control'},
             archive=self.t['private_output']|dict(identity={'inode':12}),manifest=pin(str(OUTPUT)+'.segment.json','c'*64))
        if phase=='failed-dispatch':
            self.failure(VIEWS['poh']['dispatch'],'2'*32)
            return
        self.full=self.add('poh',None,phase)
        if self.full and phase!='pending':self.final=self.add('strict',self.full,phase)

    def failure(self,unit,iid):
        self.states[unit].update(ActiveState='failed',InvocationID=iid)

    def add(self,name,full,stage):
        p=VIEWS[name]
        loc=p['old']
        worker=pin(loc/'verify-private.py',A['WORKER'])
        reader=pin('/reader',tag(name))
        scope=dict(worker_unit=p['unit'],handback_unit=p['dispatch'],collection_unit=p['collect'],
                   phase=name,producer_launch=REG,publication_authorized=False)
        o=self.put(loc/'dispatch-scope.json',dict(scope,actor=worker,guarded_replay_profile=PROFILE,controller_invocation=CONTROL_IID,
             producer_boot_id=BOOT,memory_bytes=RAM,evidence_bytes=DISK,timeout_seconds=p['timeout'],
             verifier_cpus=[38,39],admin_cpu=45,reader=reader))
        actor=pin(p['new']/'verify-private.py',A['ACTOR'])
        n=self.put(p['new']/'dispatch-scope.json',dict(scope,worker_scope=o,actor=actor,worker_actor=worker,installation=OLD))
        self.old['scopes'][name]=o
        self.new['scopes'][name]=n
        dispatch_iid=('2' if name=='poh' else '4')*32
        dispatch=self.put(p['new']/f'dispatch-{dispatch_iid}.json',dict(installation=SWITCH,actor=actor,scope=n,closure=self.closed,
                publication_authorized=False,owner=owner(p['dispatch'],dispatch_iid,True)))
        adm=self.put(loc/'admission.json',dict(scope=o,actor=worker,verifier=reader,dispatch=dispatch,closure=self.closed,
            terminal=self.term,full_poh=full,publication_authorized=False,fit=dict(memory_bytes=RAM,evidence_bytes=DISK,
            margins=dict(hard=1,available=2,disk=3))))
        iid=('3' if name=='poh' else '5')*32
        unit=p['unit']
        live=owner(unit,iid)
        launch=self.put(loc/'launch.json',dict(admission=adm,owner=deepcopy(live),publication_authorized=False))
        if stage==name:
            self.states[unit]=dict(live)
            self.census['owners'][unit]=dict(systemd=live,memory_current_bytes=1024,process_start_ticks=1789)
            self.census['verification_handoffs'][unit]=adm
            self.census['capacity']['verification_handoff_disk_bytes']=DISK
            return
        if stage=='failed-'+name:
            self.failure(unit,iid)
            return
        done=dict(terminal=self.term,launch=launch,producer_invocation=IID,verifier_invocation=iid,
                  verified=True,full_poh_verified=True,publication_authorized=False)
        if name=='poh':
            done.update(schema='foundation-epoch227-adjacent-private-verification-completion-v1',epoch=227,
                 positions=47893,blocks=44900,skipped_slots=2993,terminal_blockhash=LAST,archive=self.closed['archive'],
                 manifest=self.closed['manifest'],verifier=reader)
            complete=self.put(loc/'completion.json',done)
            complete=self.put(CANONICAL,done,complete['sha256'])
        else:
            self.put(loc/'comparison-plan.json',dict(schema='foundation-epoch227-98265248-retained-overlap-plan-v7',
             producer_invocation=IID,launch_sha256=REG['sha256'],terminal_sha256=self.term['sha256'],
             verification_sha256=full['completion']['sha256'],verification_drain_sha256=full['drain']['sha256'],
             producer_boot_id=BOOT,publication_authorized=False))
            result=self.put(loc/'result.json',dict(schema='foundation-epoch227-98265248-retained-overlap-v7',epoch=227,
             successor_invocation=IID,strict_overlap_accepted=True,first_slot=98217356,last_slot=98257605,
             positions=40250,blocks=37800,skips=2450,full_positions=47893,full_blocks=44900,full_skips=2993,
             raw_write_versions=dict(start=112109474228,end=112232703399),successor_terminal=self.term,
             predecessor_verification=A['PRIOR'],predecessor_drain=A['PRIOR_DRAIN'],
             successor_verification=full['completion'],successor_drain=full['drain'],normalized_sha256='1'*64,
             normalization_authorized=False,publication_authorized=False))
            done.update(schema='foundation-epoch227-98265248-full-and-strict-completion-v1',full_poh=full,
                 strict_overlap_verified=True,normalization_authorized=False,strict_overlap=result,
                 overlap_positions=40250,overlap_blocks=37800,overlap_skipped_slots=2450)
            complete=self.put(loc/'completion.json',done)
        pid1=self.put(loc/'pid1.jsonl',[manager(unit,iid)])
        drain=self.put(loc/'verified-drain.json',dict(launch=launch,completion=complete,verifier_invocation=iid,
                boot_id=BOOT,verifier_drained=True,guarded_producer_closed=True,publication_authorized=False,
                pid1=pid1,pid1_success_cursor='cursor-'+iid))
        return dict(completion=complete,drain=drain)

    def evaluate(self,saved=None):
        with patch.dict(self.capture.__globals__,events=lambda io,r:self.read(r),start_ticks=lambda pid:1789):
            return self.capture(self.io,self.census,self.cut,saved)


ERR=(AssertionError,KeyError,ValueError)


class Phase(unittest.TestCase):
    def test_live_and_closed(self):
        for phase in ('poh','strict','verified-drained','failed-replay','failed-poh','failed-strict','failed-dispatch'):
            f=Fixture(phase)
            before=deepcopy(f.census)
            proof=f.evaluate()
            self.assertEqual(f.census,before)
            self.assertEqual(proof['phase'],'failed-verification' if phase in ('failed-poh','failed-strict','failed-dispatch') else phase)
            self.assertEqual(proof['publication_authorized'],False)
            self.assertEqual(proof,f.evaluate(proof))
            if phase=='poh':
                with self.assertRaises(AssertionError):A['issuable'](proof)
            else:A['issuable'](proof)
        with self.assertRaises(ERR):Fixture('pending').evaluate()

    def test_projection_only_after_terminal(self):
        for sampled in (False,True):
            f=Fixture(sample_live=sampled)
            proof=f.evaluate()
            pins={'231':{},'256':{}}
            if sampled:pins[PRODUCER]=OWNER
            def check():return A['pins'](f.census,dict(e227=f.cut),proof,dict(pins))
            self.assertEqual(set(check()),{'231','256'})
            f.census['closed_epoch227_checkpoint']=REG
            with self.assertRaises(ERR):check()
        f=Fixture('failed-replay')
        del f.files[str(STATE/'terminal.json')]
        with self.assertRaises(ERR):f.evaluate()

    def test_synthetic_issue_replayed_after_closure(self):
        f=Fixture('strict')
        prior=f.evaluate()
        closed=Fixture('verified-drained')
        f.files=closed.files
        self.assertEqual(f.evaluate(prior),prior)
        with self.assertRaises(ERR):f.evaluate()
        f.census['owners'][VIEWS['strict']['unit']]['systemd']['InvocationID']='7'*32
        with self.assertRaises(ERR):f.evaluate(prior)

    def test_manager_and_guard_drift(self):
        for name,field,value in ((CTRL,'ActiveState','active'),(PRODUCER,'InvocationID','e'*32),
                              (A['GUARD'],'MainPID','98'),(VIEWS['poh']['collect'],'ControlGroup','/wrong'),
                              (VIEWS['strict']['dispatch'],'Job','1')):
            f=Fixture()
            f.states[name][field]=value
            with self.assertRaises(ERR):f.evaluate()
        f=Fixture()
        f.io['closed']=lambda u:False
        with self.assertRaises(ERR):f.evaluate()
        f=Fixture()
        f.cut['observed'][VIEWS['poh']['unit']]='1'*32
        with self.assertRaises(ERR):f.evaluate()

    def test_reject_inconsistent_native_debits(self):
        p=VIEWS['strict']
        for key,value in [('checkpoint_227_controllers',[{}]),('active_diagnostic_227_registration',REG),
                          ('verification_handoffs',{}),('active_overlap_227_launch',REG),
                          ('periodic_guards',{'227':{}})]:
            f=Fixture()
            f.census[key]=value
            with self.assertRaises(ERR):f.evaluate()
        for key,value in [('verification_handoff_disk_bytes',0),('checkpoint_227_controller_memory_bytes',512<<20)]:
            f=Fixture()
            f.census['capacity'][key]=value
            with self.assertRaises(ERR):f.evaluate()
        for field,value in [('AllowedCPUs','38-40'),('MemoryMax','0'),('MemorySwapMax','1'),('MainPID','0'),
                            ('ControlGroup',''),('InvocationID',IID),('ActiveState','inactive')]:
            f=Fixture()
            f.census['owners'][p['unit']]['systemd'][field]=value
            with self.assertRaises(ERR):f.evaluate()

    def test_guard_record_and_current_worker(self):
        f=Fixture('failed-replay')
        f.t['guard_drain']['ActiveState']='failed'
        self.assertEqual(f.evaluate()['phase'],'failed-replay')
        for key,value in [('MainPID','1'),('Job','pending'),('ControlGroup','/unit'),('ActiveState','active')]:
            bad=Fixture('failed-replay')
            bad.t['guard_drain'][key]=value
            with self.assertRaises(ERR):bad.evaluate()
        good=Fixture()
        good.t['guard_drain']['ActiveState']='failed'
        with self.assertRaises(ERR):good.evaluate()
        for phase in ('poh','strict'):
            f=Fixture(phase)
            proof=f.evaluate()
            u=VIEWS[phase]['unit']
            f.states[u]['InvocationID']='9'*32
            with self.assertRaises(ERR):f.evaluate()
            self.assertEqual(f.evaluate(proof),proof)
            f=Fixture(phase)
            ticks=iter([1789,1790])
            with patch.dict(A['current_worker'].__globals__,start_ticks=lambda pid:next(ticks)):
                with self.assertRaises(ERR):A['current_worker'](f.io,f.census,u)

    def test_forged_terminal(self):
        for key,x in [('invocation_id','2'*32),('terminal_accounts_hash','x'),('launch',SWITCH),('guard_drained',False),
                      ('exit_status',1),('private_output',None),('protective_stop',SWITCH),('producer_drained',False),
                      ('terminal_blockhash','x'),('publication_authorized',True)]:
            f=Fixture()
            f.t[key]=x
            with self.assertRaises(ERR):f.evaluate()
        f=Fixture()
        f.read(f.t['pid1'])[0]['_UID']='1000'
        with self.assertRaises(ERR):f.evaluate()
        f=Fixture('failed-replay')
        f.t['terminal_checkpoint_verified']=True
        with self.assertRaises(ERR):f.evaluate()

    def test_dispatch_and_worker_lineage(self):
        for key,path,value in [('old','controller_invocation',IID),('old','reader',OLD),
                ('new','actor',OLD),('new','worker_scope',SWITCH),('new','installation',REG),
                ('dispatch','installation',OLD),('dispatch','actor',REG),('launch','admission',SWITCH),
                ('admission','actor',SWITCH),('admission','full_poh',None),('admission','terminal',REG)]:
            f=Fixture()
            refs=f.evaluate()['refs']
            f.read(refs['strict_'+key])[path]=value
            with self.assertRaises(ERR):f.evaluate()

    def test_strict_and_full_receipt_linkage(self):
        for key,path,value in [('strict_plan','verification_sha256','1'*64),
           ('strict_drain','completion',REG),('strict_drain','verifier_drained',False),
           ('strict_result','predecessor_verification',REG),('strict_result','predecessor_drain',SWITCH),
           ('strict_result','positions',47893),('strict_result','skips',0),('strict_result','normalization_authorized',True),
           ('strict_completion','overlap_blocks',0),('strict_completion','verifier_invocation','7'*32),
           ('poh_completion','positions',40250),('poh_completion','skipped_slots',0),
           ('poh_completion','verified',False),('poh_drain','pid1_success_cursor','x')]:
            f=Fixture('verified-drained')
            refs=f.evaluate()['refs']
            f.read(refs[key])[path]=value
            with self.assertRaises(ERR):f.evaluate()

    @unittest.skipUnless(os.getenv('ARCHIVED_1065')=='1','Optional named static cut with synthetic observer')
    def test_archive(self):
        root=Path('/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1065')
        def load(n):return json.loads((root/n).read_bytes())
        cfg,plan,fleet=map(load,('reporting-config.json','fleet-plan.json','fleet.json'))
        actor=cfg[A['KEY']]['review']['claim']
        fake=dict(range='227-227',producer_unit=PRODUCER,expected_producer_invocation_id=IID,
                  status='observed',observation=dict(invocation_binding_stable=True))
        obs=dict(diagnostic_replays=[fake])
        self.assertTrue(A['report'](cfg,plan,obs,fleet,actor)['live'])
        closed=deepcopy(fleet)
        closed['active']=[x for x in closed['active'] if x['epoch']!=227]
        row,=[x for x in closed['diagnostics'] if x['epoch']==227]
        row['live']=False
        for u in (PRODUCER,CTRL):closed['unit_census'][u].update(standby(u))
        row['unit']=dict(closed['unit_census'][PRODUCER])
        fake['status']='unavailable'
        self.assertFalse(A['report'](cfg,plan,obs,closed,actor)['live'])
        fake['expected_producer_invocation_id']='1'*32
        with self.assertRaises(ERR):A['report'](cfg,plan,obs,closed,actor)


if __name__=='__main__':unittest.main()
