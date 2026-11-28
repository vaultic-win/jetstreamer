"""Reconcile the original 172 timer's automatic stop, preserving the historical observation as such."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import runpy
import stat
import subprocess
import tempfile

BASE = Path('/var/lib/jetstreamer/horizon_runtime_data/epoch172-current-delivery-20261121-v1')
PACKAGE = BASE/'closure-tools'
TERMINAL = '0bca5a556a2a6e4f0673bc889c3d0bdf89f8d3bde8871ed851facc947021d085'
ARGV = '485a87012acf96a0523fa931415525b53bce6aec71d6adfb8f93ea3dd0a8e45e'
SEAL = '0f06f5b8d2c10a0d83a0e30ab850567a97fd58b1852e5b7302450473cbfeee71'
TIMES = (4246379354754, 4246379363520, 4246379363602)
SUCCESS = '7ad2d189f7e94e70a38c781354912448'
STOPPED = '9d1aaa27d60140bd96365438aad20286'
SCHEMA = 'horizon-172-original-propagated-guard-stop-v1'


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def runtime():
    seal = PACKAGE/'deployment-seal-receipt.json'
    raw = seal.read_bytes()
    need(hashlib.sha256(raw).hexdigest()==SEAL, 'foreign closure package')
    members = {m['name']:m['sha256'] for m in json.loads(raw)['members']}
    for name in ('closure.py','closure172.py'):
        p = PACKAGE/name
        st = p.lstat()
        need(p.resolve(strict=True)==p and stat.S_ISREG(st.st_mode) and st.st_uid==0 and st.st_nlink==1
             and not st.st_mode&0o222 and hashlib.sha256(p.read_bytes()).hexdigest()==members[name], 'different installed reader')
    module = runpy.run_path(str(PACKAGE/'closure172.py'))
    return module['guard'], module['shared']


def journal(unit, iid, boot):
    cmd = ['/usr/bin/journalctl','-b',boot,'-q','--no-pager','-o','json','_PID=1','_UID=0','UNIT='+unit,'INVOCATION_ID='+iid]
    return [json.loads(line) for line in subprocess.check_output(cmd,timeout=20).splitlines()]


def events(guard, producer, timer, stopped, admitted):
    boot = Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
    rows = (producer,timer,stopped)
    expected = ((guard.producer_unit,guard.producer_id,SUCCESS),(guard.guard_timer,guard.guard_timer_id,SUCCESS),
                (guard.guard_timer,guard.guard_timer_id,STOPPED))
    for row,(unit,iid,kind),time in zip(rows,expected,TIMES,strict=True):
        need((row['UNIT'],row['INVOCATION_ID'],row['MESSAGE_ID'])==(unit,iid,kind) and row['_PID']=='1' and row['_UID']=='0'
             and row['_BOOT_ID']==boot and int(row['__MONOTONIC_TIMESTAMP'])==time, 'foreign terminal event')
    need(all(producer[k]==v for k,v in admitted.items()) and all(
        int(a['__SEQNUM']) < int(b['__SEQNUM']) and int(a['__REALTIME_TIMESTAMP']) <= int(b['__REALTIME_TIMESTAMP'])
        and a['__SEQNUM_ID']==b['__SEQNUM_ID'] for a,b in zip(rows,rows[1:])) and len({r['__CURSOR'] for r in rows})==3,
        'incorrect terminal ordering or committed producer')
    keep = ('UNIT','INVOCATION_ID','MESSAGE_ID','MESSAGE','__MONOTONIC_TIMESTAMP','__REALTIME_TIMESTAMP','__SEQNUM_ID','__SEQNUM','__CURSOR','_UID','_PID','_BOOT_ID')
    return [{k:row[k] for k in keep} for row in rows]


def drained(guard, shared):
    names = (guard.producer_unit,guard.guard_timer,guard.guard_service)
    rows = [shared['drained'](name) for name in names]
    for name,row in zip(names,rows,strict=True):
        need(row['LoadState']=='not-found' and row['ActiveState']=='inactive' and not row['InvocationID']
             and not (Path('/sys/fs/cgroup/system.slice')/name).exists(), 'expected original unit to be absent')
    return rows


def evidence(guard,shared):
    binding=guard.committed()
    document=shared['document']
    term,term_ref=document(BASE/'TERMINAL_SUCCESS.json',0o400,TERMINAL)
    live,live_ref=document(BASE/'LIVE.json',0o600,guard.witness_hash)
    need(binding['terminal']==term_ref and binding['live']==live_ref, 'different current producer')
    before=live['native']['timer']
    guard.expected_timer(before)
    argv,argref=document(guard.admission_root/'GUARD_ARGV.json',0o444,ARGV)
    required=('--unit='+guard.guard_timer.removesuffix('.timer'),'--timer-property=Requisite='+guard.producer_unit,
              '--timer-property=StopPropagatedFrom='+guard.producer_unit,'--timer-property=After='+guard.producer_unit)
    need(all(argv.count(word)==1 for word in required),'admitted guard lacked exact stop propagation')
    sample,sref=document(Path(live['protection']['path']),0o600,live['protection']['sha256'])
    need(sref==live['protection'] and sample['producer_invocation_id']==guard.producer_id and sample['trip_reason'] is None
         and sample['plan_sha256']==live['actual_guard_plan']['sha256']
         and sample['recorded_unix_seconds']<=datetime.fromisoformat(live['recorded_at']).timestamp()
         <int(term['manager_terminal']['__REALTIME_TIMESTAMP'])/1e6,'foreign historical protection sample')
    terminal=term['manager_terminal'];boot=terminal['_BOOT_ID']
    producer,=[r for r in journal(guard.producer_unit,guard.producer_id,boot) if r['__CURSOR']==terminal['__CURSOR']]
    timer_rows=journal(guard.guard_timer,guard.guard_timer_id,boot)
    timer,=[r for r in timer_rows if r.get('MESSAGE_ID')==SUCCESS]
    stopped,=[r for r in timer_rows if r.get('MESSAGE_ID')==STOPPED]
    ordered=events(guard,producer,timer,stopped,terminal)
    return binding,before,dict(schema=SCHEMA,historical_timer_source=live_ref,historical_timer_field='native.timer',
        historical_timer_recorded_at=live['recorded_at'],historical_guard_sample=sref,admitted_guard_argv=argref,
        ordered_pid1_events=ordered,mechanism='systemd StopPropagatedFrom',present_native_drain=drained(guard,shared),
        resource_credit_bytes=0,reservation_ending_bytes=0,producer_mutations=False,unit_operations=[])


def adopt(guard, shared, facts, qualification):
    binding,before,trace=facts
    state=drained(guard,shared)
    now=datetime.now(timezone.utc)
    if guard.intent_path.exists():
        earlier,_=shared['document'](guard.intent_path,0o400)
        created=earlier['reconciliation_intent_recorded_utc']
    else:
        created=now.isoformat()
    recorded_at=datetime.fromisoformat(created)
    need(recorded_at.tzinfo is not None and int(trace['ordered_pid1_events'][-1]['__REALTIME_TIMESTAMP'])/1e6
         <=recorded_at.timestamp()<=now.timestamp(),'reconciliation time precedes native stop')
    intent=dict(binding=binding,before=before,schema=SCHEMA,operation='reconcile-already-propagated-stop',
                reconciliation_intent_recorded_utc=created,
                before_source='historical admitted timer snapshot',evidence=trace,qualification=qualification)
    ir=shared['once'](guard.intent_path,intent)
    need(binding==guard.committed() and state==drained(guard,shared),'terminal or drained units changed')
    done=shared['once'](guard.completion_path,dict(binding=binding,intent=ir,after=state[1:],producer_after=state[0],
        schema=SCHEMA,operation='observed-automatic-drain',qualification=qualification,resource_credit_bytes=0,
        reservation_ending_bytes=0,unit_operations=[]))
    need(guard.inspect()['guard_retirement']==done,'installed consumer rejected reconciliation')
    return done


def qualify(guard,shared,facts):
    binding,before,trace=facts
    event=trace['ordered_pid1_events']
    failures=[]
    for idx,field,value in [(1,'INVOCATION_ID',guard.producer_id),(2,'_BOOT_ID','0'*32),(2,'__MONOTONIC_TIMESTAMP','1'),
                            (0,'_PID','2'),(1,'__SEQNUM',event[0]['__SEQNUM'])]:
        altered=deepcopy(event);altered[idx][field]=value
        try:events(guard,*altered,{k:v for k,v in event[0].items() if k!='MESSAGE'})
        except ValueError as error:failures.append(str(error))
        else:raise ValueError('bad event accepted: '+field)
    with tempfile.TemporaryDirectory(prefix='horizon-172-closure-',dir='/run') as scratch:
        fixture=guard._replace(terminal_root=Path(scratch))
        ref=adopt(fixture,shared,facts,{'fixture':True})
        need(adopt(fixture,shared,facts,{'fixture':True})==ref,'fixture reconciliation was not idempotent')
    return dict(fixture_consumer='installed FullGuard.inspect',identical_retry=True,negative_cases=failures,
                terminal=binding['terminal'],package_sha256=SEAL)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('check','adopt'))
    args=parser.parse_args()
    os.umask(0o077)
    need(os.geteuid()==0,'root required')
    guard,shared=runtime()
    with (BASE/'terminal-guard-retirement.lock').open('a+b') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        facts=evidence(guard,shared)
        qa=qualify(guard,shared,facts)
        if args.action=='check':return qa
        path=Path(__file__).resolve()
        repo=path.parents[3]
        git=['git','-c','safe.directory='+str(repo),'-C',str(repo)]
        rev=subprocess.check_output(git+['rev-parse','HEAD'],text=True).strip()
        subprocess.run(git+['merge-base','--is-ancestor',rev,'origin/account-updates'],check=True)
        need(subprocess.check_output(git+['show',rev+':'+str(path.relative_to(repo))])==path.read_bytes(),'unpublished recovery')
        qualification=shared['once'](BASE/'ORIGINAL_GUARD_PROPAGATION_QUALIFIED.json',dict(qa,source_commit=rev,
            source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),native_evidence=facts[2]))
        return dict(guard_retirement=adopt(guard,shared,facts,qualification),qualification=qualification,revision=rev)

if __name__=='__main__':
    print(json.dumps(main(),sort_keys=True))
