"""Adopt the single successful inert producer after the final guard tick saw its exit."""
import argparse
import ctypes
import fcntl
import hashlib
import json
import os
from pathlib import Path
import runpy
import stat
import subprocess

V = Path('/var/lib/jetstreamer')
KIT = V/'horizon227-checkpoint-98257605-retained-fixture-tools-v1'
F = V/'horizon227-checkpoint-98257605-retained-startup-fixture-v1'
RETAIN = F/'postexit-adoption'
ROOT = Path('/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98257605-v1')
IID = '803f52970e3747dabb181ff95b32d49b'
FINAL = 'c65d5f77f03c4fd6810746e8fb0c7a32'
TIMER_IID = '0e2eadaa28664b648bea4b6c0add67fc'
BOOT = '6d947943ee2d44eaa0b5bf86f46c9f1f'
SUCCESS = '7ad2d189f7e94e70a38c781354912448'

def stamp(p):
    s=p.lstat()
    assert p.is_file() and p.resolve()==p and s.st_nlink==1
    return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,hashlib.sha256(p.read_bytes()).hexdigest()]

def journal(*matches):
    rows=subprocess.check_output(['/usr/bin/journalctl','--no-pager','-b','0','-o','json',*matches])
    out=[json.loads(line) for line in rows.splitlines()]
    assert out and all(v['_BOOT_ID']==BOOT for v in out)
    return out

def event(rows,message_id):
    items=[r for r in rows if r.get('MESSAGE_ID')==message_id]
    assert len(items)==1,(message_id,len(items))
    return items[0]

def verify_order(start_timer, samples, producer_exit, timer_stop, final_start, final_message, final_exit):
    assert samples and start_timer < min(samples) and max(samples) < producer_exit
    assert max(samples) < final_start < producer_exit < timer_stop < final_message < final_exit

def use_file(name,signature):
    p=ROOT/name;q=RETAIN/'original'/name
    assert int(p.exists())+int(q.exists())==1,(p,q)
    found=p if p.exists() else q
    assert stamp(found)==signature,found
    return found

def syncdir(path):
    fd=os.open(path,os.O_DIRECTORY|os.O_NOFOLLOW)
    try:os.fsync(fd)
    finally:os.close(fd)

def move(path,to):
    to.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    assert to.parent.resolve()==to.parent and path.resolve()==path
    rc=ctypes.CDLL(None,use_errno=True).renameat2(-100,os.fsencode(path),-100,os.fsencode(to),1)
    if rc:raise OSError(ctypes.get_errno(),'renameat2',str(path))
    syncdir(path.parent);syncdir(to.parent)

def publish_once(support,path,raw):
    if path.exists():
        assert path.lstat().st_uid==0 and not path.stat().st_mode&0o222 and path.read_bytes()==raw
        return support['ref'](path)
    return support['publish'](path,raw)

def doc(support,path,obj):
    return publish_once(support,path,(json.dumps(obj,sort_keys=True,indent=2)+'\n').encode())

def main():
    cli=argparse.ArgumentParser();cli.add_argument('mode',choices=['check','apply']);x=cli.parse_args()
    assert __debug__ and os.geteuid()==0
    os.umask(0o077)
    p=Path(__file__).with_name('postexit-pins.json')
    assert hashlib.sha256(p.read_bytes()).hexdigest()=='eca6af3b8cabead2daaa7af0373d3af73683ff851060255704839fb50254675a'
    pins=json.loads(p.read_bytes())
    assert hashlib.sha256((KIT/'startup-controller.py').read_bytes()).hexdigest()=='b4cd976863e1a7c302bdb12930fd3246c3e6a19ffce7d990cd4a52604e9a69f2'
    ctl=runpy.run_path(str(KIT/'startup-controller.py'))
    support=runpy.run_path(str(KIT/'fixture_support.py'));ref=support['ref']
    assert ref(ctl['HELPER'])['sha256']=='31ac82e5f96ad654a896247001e468921e248a45a7a30e171794613e169b5f0b'
    ops=runpy.run_path(str(ctl['HELPER']));unit=ctl['UNIT'];guard=ctl['GUARD_UNIT'];timer=ctl['TIMER']
    with (KIT/'controller.lock').open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        assert not (ctl['PROFILE']/'launch.json').exists() and not (ctl['PROFILE']/'admission.json').exists()
        assert Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')==BOOT
        for name,sig in pins['fixture'].items():assert stamp(F/name)==sig,name
        sources={n:use_file(n,sig) for n,sig in pins['root'].items()}
        assert {str(p.relative_to(ROOT)) for p in ROOT.rglob('*') if p.is_file()}=={n for n,p in sources.items() if p==ROOT/n}
        assets,draft,intent=ctl['checked_assets'](ops,support)
        fit=ops['bound'](ref(F/'fixture-fit.json'));layout=ops['bound'](ref(F/'fixture-layout.json'))
        assert fit['fixture_assets']==assets and fit['admission_issued'] and fit['replay_admitted'] is False
        assert fit['guard']==ctl['GUARD'] and min(fit['margins'].values())>=0
        assert layout['inputs']==intent['inputs'] and all(ctl['stamp'](Path(row['source']))==row['stamp'] for row in layout['inputs'])
        assert ctl['identity'](ROOT,False)==layout['root_identity'] and ctl['state_inventory'](ROOT)==layout['preserved_state']
        assert sources['output/finished'].read_bytes()==b'closed\n'
        assert ref(sources['ledger/historical-worker'])['sha256']==ref(KIT/'inert')['sha256']
        placeholders={str(Path(r['target']).relative_to(ROOT)) for r in layout['inputs'] if Path(r['target']).is_relative_to(ROOT)}
        assert set(sources)==placeholders|{'receipts/startup-ready.json','receipts/startup-consumed.json','ledger/historical-worker','output/finished'}
        assert all(sources[n].stat().st_size==0 and sources[n].stat().st_uid==0 for n in placeholders)
        ready=json.loads(sources['receipts/startup-ready.json'].read_bytes())
        consume=json.loads(sources['receipts/startup-consumed.json'].read_bytes())
        runner=ref(KIT/'epoch227_checkpoint_startup.py');issuer_ref=ref(KIT/'epoch227_split_startup.py');issuer=support['load_issuer']({'issuer':issuer_ref})
        plan_ref=ref(F/'guard-plan.json');plan=ops['bound'](plan_ref)
        assert plan['invocation_id']==IID and plan['unit']==unit and plan['worker_root']==str(ROOT)
        pub=F/'startup'/IID/'guard-sample.json';start=ops['bound'](ref(pub))
        ident={key:start['epoch227_startup'][key] for key in ('unit','producer_invocation_id','main_pid','main_pid_start_ticks','mount_namespace_inode','exec_main_start_monotonic_usec')}
        assert ready['unit']==unit and ready['producer_invocation_id']==IID and ready['worker_started'] is False and ready['sample_path']==str(pub)
        assert all(ready[k]==val for k,val in ident.items() if k!='exec_main_start_monotonic_usec')
        assert ready['runner_sha256']==runner['sha256'] and ready['runner_plan_sha256']==consume['plan']['sha256']
        assert consume=={'plan':ref(F/'runner-plan.json'),'sample':ref(pub)}
        live=ops['bound'](ref(F/'active-guard.json'));src=F/'guard-receipts'/('sample-'+start['guard_invocation_id']+'.json')
        assert ref(src)['sha256']==ref(pub)['sha256']
        assert src.read_bytes()==pub.read_bytes() and issuer.candidate_matches(start,ready,ident,plan,plan_ref,ctl['GUARD'],start['epoch227_startup']['observed_monotonic_usec'])
        cursor=ctl['producer_drained'](ops,IID)
        producer=journal('_PID=1',f'UNIT={unit}',f'INVOCATION_ID={IID}');ex=event(producer,SUCCESS)
        assert cursor==ex['__CURSOR']
        timer_events=journal('_PID=1',f'UNIT={timer}',f'INVOCATION_ID={TIMER_IID}')
        ts=event(timer_events,'39f53479d3a045ac8e11786248231fbf');te=event(timer_events,SUCCESS)
        guard_records={};sample_ends=[]
        for sample in sorted((F/'guard-receipts').glob('sample-*.json')):
            g=json.loads(sample.read_bytes());iid=g['guard_invocation_id']
            assert sample.name=='sample-'+iid+'.json' and g['producer_invocation_id']==IID and g['producer']['pid']==ident['main_pid']
            assert g['plan_sha256']==plan_ref['sha256'] and g['guard_sha256']==ctl['GUARD']['sha256']
            assert g['trip_reason'] is None and g['worker_observation_error'] is None and g['epoch227_split_storage']['error'] is None
            rows=journal('_PID=1',f'UNIT={guard}',f'INVOCATION_ID={iid}');success=event(rows,SUCCESS);sample_ends.append(int(success['__MONOTONIC_TIMESTAMP']))
            guard_records[iid]=rows
        assert len(guard_records)==7 and live['workers']==[[2329858,24]] and live['guard_invocation_id'] in guard_records
        assert ref(F/'guard-receipts'/('sample-'+live['guard_invocation_id']+'.json'))['sha256']==ref(F/'active-guard.json')['sha256']
        failed=journal('_PID=1',f'UNIT={guard}',f'INVOCATION_ID={FINAL}');stderr=journal(f'_SYSTEMD_INVOCATION_ID={FINAL}',f'_SYSTEMD_UNIT={guard}','_UID=0')
        assert len(stderr)==1 and stderr[0]['MESSAGE']=='guarded producer disappeared without a stop intent'
        first=event(failed,'7d4958e842da4a758f6c1cdc7b36dcc5');last=event(failed,'98e322203f7a4ed290d09fe03c09fe15')
        assert 'status=1/FAILURE' in last['MESSAGE'] and event(failed,'d9b373ed55a64feb8242e02dbe79a49c')['UNIT_RESULT']=='exit-code'
        mt=lambda row:int(row['__MONOTONIC_TIMESTAMP'])
        verify_order(mt(ts),sample_ends,mt(ex),mt(te),mt(first),mt(stderr[0]),mt(last))
        dead=ops['props'](guard,'ActiveState,MainPID,InvocationID,ControlGroup,ControlPID,Job')
        assert dead['MainPID']==dead['ControlPID']=='0' and dead['ControlGroup']==dead['Job']==''
        assert not (Path('/sys/fs/cgroup/system.slice')/guard).exists() and ops['props'](timer,'ActiveState,Job')=={'ActiveState':'inactive','Job':''}
        if dead['ActiveState']=='failed':assert dead['InvocationID']==FINAL
        else:assert dead['ActiveState']=='inactive' and (RETAIN/'journal.json').is_file()
        evidence=dict(guard_failed_iid=FINAL,producer=producer,timer=timer_events,successful_guards=guard_records,failed_guard=failed,failed_guard_stderr=stderr)
        release=dict(producer=ident,timer=dict(Id=timer,ActiveState='active',InvocationID=TIMER_IID,Triggers=guard),
            ready=dict(path=str(ROOT/'receipts/startup-ready.json'),sha256=ref(sources['receipts/startup-ready.json'])['sha256']),
            guard_plan=plan_ref,source_sample=ref(src),published_sample=ref(pub))
        if x.mode=='check':
            print(json.dumps(dict(producer=IID,producer_success=cursor,seven_samples=len(guard_records),guard_failed=FINAL,terminal_guard_stderr=stderr[0]['MESSAGE'],postexit_ms=(mt(stderr[0])-mt(ex))/1000,adoption_ready=True)))
            return
        RETAIN.mkdir(mode=0o700,exist_ok=True)
        proof=doc(support,RETAIN/'journal.json',evidence)
        if dead['ActiveState']=='failed':
            subprocess.run(['/usr/bin/systemctl','reset-failed',guard],check=True)
        ctl['assert_drained'](ops)
        for n,path in sources.items():
            if n in ('receipts/startup-ready.json','receipts/startup-consumed.json','output/finished'):
                publish_once(support,F/path.name,path.read_bytes())
            if path==ROOT/n:move(path,RETAIN/'original'/n)
            assert stamp(RETAIN/'original'/n)==pins['root'][n]
        if (ROOT/'receipts').exists():(ROOT/'receipts').rmdir();syncdir(ROOT)
        ctl['validate_home'](layout,ROOT)
        adopted=doc(support,RETAIN/'adopted.json',dict(journal=proof,source_inventory=pins,producer_iid=IID,terminal_guard_failure=FINAL,producer_pid1_success_cursor=cursor,original_seven_input_stamps_rechecked=True,producer_restarted=False))
        out=doc(support,F/'startup-fixture.json',dict(schema=ctl['PREFIX']+'-retained-startup-fixture-v1',runner_sha256=runner['sha256'],issuer_sha256=issuer_ref['sha256'],guard=ctl['GUARD'],fixture_drained=True,actual_historical_worker_started=False,initial_output_empty=True,invocation=IID,guard_plan=plan_ref,first_protected_worker=ref(F/'active-guard.json'),release=release,readonly_input_count=len(layout['inputs']),fixture_layout=ref(F/'fixture-layout.json'),original_run_root_reusable=True,fixture_fit=ref(F/'fixture-fit.json'),producer_pid1_success_cursor=cursor,postexit_guard_adoption=adopted))
        result=ctl['profile_from_fixture'](ops,support,out,draft,layout)
        print(json.dumps(dict(fixture=out,profile=result,adoption=adopted)))
if __name__=='__main__':main()
