"""Static receipt tests. No systemd, target paths, mounted files or generated roles."""
from copy import deepcopy
from datetime import datetime,timezone
from hashlib import sha256
from pathlib import Path
import runpy
import unittest

C=runpy.run_path(str(Path(__file__).resolve().with_name('current227.py')))
R=C['R']
FAIL=(AssertionError,ValueError,TypeError,KeyError,IndexError)
ref=lambda p:R['pin'](p,sha256(str(p).encode()).hexdigest())


def model():
    registered=C['SPLIT_LAUNCH']
    iid,pid,ticks=C['SPLIT_PRODUCER']
    wp,start=C['SPLIT_WORKER']
    root,visible,state,unit=R['ROOT'],C['SPLIT_VISIBLE'],R['STATE'],R['PRODUCER']
    alias=ref(state/'private-alias.json')
    log=dict(path=str(state/'replay.log'),device=12,inode=51)
    program=ref('/actor/node');worker=ref('/actor/worker')
    plan=ref(state/'guard-plan.json')
    claim=dict(unit=unit,run_root=str(root),profile=C['PROFILE227'],main_pid=pid,invocation_id=iid,
               process_start_ticks=ticks,guard_plan=plan,append_log=log,private_alias=alias,
               executable=program,argv=[program['path']],terminal_slot=98265248)
    profile=dict(node=program,worker=worker,run_root=str(root),visible_root=str(visible),argv=claim['argv'])
    cut=1800000000
    when=datetime.fromtimestamp(cut,timezone.utc).isoformat()
    err=f'expected exactly one historical-worker beneath {root}, found 0'
    sample=dict(range='227-227',producer_unit=unit,scratch_path=str(root),expected_producer_invocation_id=iid,
                status='unavailable',observation=None,error=err)
    obs=dict(recorded_at_utc=when,diagnostic_replays=[sample])
    report=ref('/model/completion.json')
    receipt=ref('/model/joined-227.json')
    split=dict(scope=dict(unit=unit,main_pid=pid,invocation_id=iid))
    guard=dict(maximum_worker_vmas=3000,receipt_directory=str(state/'guard-receipts'),epoch227_split_storage=split)
    docs={registered['path']:deepcopy(claim),report['path']:dict(split_worker_evidence=receipt),
          C['PROFILE227']['path']:profile,plan['path']:guard,
          alias['path']:dict(main_pid=pid,anchor=dict(visible=str(visible),backing=str(root)))}
    guards=[]
    for tag,delta in [('a',-2),('b',4)]:
        key=tag*32
        r=ref(state/'guard-receipts'/('sample-'+key+'.json'))
        guards.append(r)
        docs[r['path']]=dict(schema='jetstreamer-horizon-standalone-guard-sample-v1',guard_invocation_id=key,
              plan=plan['path'],plan_sha256=plan['sha256'],epoch227_split_storage=dict(binding=deepcopy(split),error=None),
              worker_observation_error=None,trip_reason=None,root_physical_observation_error=None,
              recorded_unix_seconds=cut+delta,workers=[[wp,12]],producer_invocation_id=iid,
              producer=dict(pid=pid,invocation_id=iid,active='active',sub='running',restarts=0,cgroup='/system.slice/'+unit))
    proof=dict(schema='foundation-227-split-log-and-guard-join-v1',native_error=err,launch=registered,
        observed_at=when,invocation=iid,main_pid=pid,worker_pid=wp,worker_start_ticks=start,worker_sha256=worker['sha256'],
        guard_receipts=guards,alias=alias,append_log=log,prefix_bytes=1000,prefix_sha256='f'*64,
        points=[[(cut-90)*1000000,98217400,98265248,1.3],[(cut-7)*1000000,98217460,98265248,1.3]],
        archive=str(root/'output/epoch-227-through-98265248.jet'),device=12,inode=34,
        worker=str(visible/'scratch/.historical-runtime/jetstreamer-historical-parent-ABC123/bound-worker/historical-worker'))
    docs[receipt['path']]=proof
    owner=dict(Id=unit,InvocationID=iid,MainPID=str(pid),ActiveState='active',SubState='running',NRestarts='0')
    row=dict(epoch=227,phase='diagnostic-qualification',ordinary_replay_claim=False,scratch_path=str(root),
             scope_first_epoch=227,scope_last_epoch=227,producer=owner,launch_receipt=registered['path'],
             launch_receipt_sha256=registered['sha256'])
    status=dict(epoch=227,live=True,launch_invocation_id=iid,launch_receipt=registered['path'],
                launch_receipt_sha256=registered['sha256'])
    fleet=dict(diagnostics=[status],active=[row],unit_census={unit:deepcopy(owner)})
    fplan=dict(diagnostics=[dict(epoch=227,unit=unit,invocation_id=iid,launch_receipt=registered)],
               gates={'227':dict(evidence=[registered])})
    cfg={C['KEY']:dict(activation=dict(registration=registered),review=dict(claim=claim,shared=[registered]))}
    read=lambda r:docs[r['path']]
    def check(r=receipt):
        C['report_fleet227'](cfg,fplan,obs,fleet,report,r,read,read)
    return check,docs,proof,sample,owner,fleet,fplan


class Evidence(unittest.TestCase):
    def test_keeps_unavailable_and_exact_owner(self):
        check,docs,proof,sample,owner,fleet,fplan=model()
        before=deepcopy((docs,sample,fleet))
        check()
        self.assertEqual(before,(docs,sample,fleet))

    def test_unknown_unavailability_missing_or_wrong_binding(self):
        check,docs,proof,sample,*_=model()
        for r in (None,ref('/elsewhere/joined-227.json'),ref('/model/foreign.json')):
            with self.assertRaises(FAIL):check(r)
        for key,value in [('producer_unit','other'),('scratch_path','/temporary'),('error','other'),('observation',{}),
                          ('expected_producer_invocation_id','e'*32),('status','observed')]:
            check,_,_,sample,*_=model()
            sample[key]=value
            with self.subTest(key=key),self.assertRaises(FAIL):check()

    def test_worker_alias_progress_and_guard_drift(self):
        for k,v in [('invocation','d'*32),('worker','/foreign'),('main_pid',3),('worker_pid',7),
                    ('worker_start_ticks',8),('worker_sha256','0'*64),('prefix_bytes',0),('prefix_sha256','0'*64),
                    ('device',0),('inode',0),('archive','/wrong'),('observed_at','2026-12-10T00:00:00Z')]:
            check,docs,proof,*_=model()
            proof[k]=v
            with self.subTest(field=k),self.assertRaises(FAIL):check()
        for i in range(2):
            for key,v in [('workers',[]),('trip_reason','cap'),('recorded_unix_seconds',1800000000),
                          ('producer_invocation_id','1'*32),('plan_sha256','a'*64)]:
                check,docs,proof,*_=model()
                docs[proof['guard_receipts'][i]['path']][key]=v
                with self.subTest(key=key,i=i),self.assertRaises(FAIL):check()
        for index,value in [(0,1800000001000000),(1,98217400),(2,98265249),(3,float('inf'))]:
            check,_,proof,*_=model()
            proof['points'][1][index]=value
            with self.assertRaises(FAIL):check()

    def test_fleet_identity_and_evidence_still_mandatory(self):
        for i in range(5):
            check,docs,proof,sample,owner,fleet,plan=model()
            if i==0:owner['MainPID']='3'
            if i==1:fleet['diagnostics'][0]['live']=False
            if i==2:plan['gates']['227']['evidence']=[]
            if i==3:plan['diagnostics'][0]['invocation_id']='b'*32
            if i==4:fleet['active'][0]['ordinary_replay_claim']=True
            with self.assertRaises(FAIL):check()


if __name__=='__main__':unittest.main()
