"""Independently read the sealed fifth prefix after its exact producer and guard have drained."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
import sixth143_inputs as intake
from sixth143_inputs import BASE, IID, MIB, PAIR, adapter, need, quote, read, reference, save, sources

VALIDATOR=Path('/usr/local/lib/jetstreamer/horizon-epoch157-retained-prefix-validator-20261021-v1/jetstreamer-qualification-verify')
VALIDATOR_SHA='b075d4548224cd3ca01f6f7bb441d835b7db4dd769136065d0b516fdeceac582'
WORKER='2cca500106d274ebfbbc8c5bfa0e6e8343cd5e41003f9e82c93282800732d8c8'
BOOT=61_808_486
LAST=61_818_362
REPORT = f'epoch143-through-{LAST}.validation.json'
SUCCESS='7ad2d189f7e94e70a38c781354912448'


def plan():
    pair,bootstrap=sources()
    launch=read(pair['preceding_interface']); armed=read(pair['preceding_exit_capture'])
    owner=read(pair['preceding_owner']); archive=Path(launch['prepared_output_file'])
    need(armed['bindings']['actor']==pair['preceding_owner'] and armed['bindings']['contract']==pair['preceding_interface']
         and armed['producer']['Id']==owner['unit']==launch['unit'] and armed['producer']['InvocationID']==IID
         and (launch['bootstrap_slot'],launch['start_slot'],launch['last_slot'])==(BOOT,BOOT+1,LAST)
         and launch['terminal_generation']==bootstrap['generation'] and launch['terminal_accounts_hash'] in bootstrap['name']
         and archive.parent==Path(launch['private_run']) and archive.name==f'epoch-143-through-{LAST}.jet'
         and launch['worker']['sha256']==WORKER and reference(VALIDATOR)['sha256']==VALIDATOR_SHA
         and not launch['archive_publication_authorized'], 'unbound fifth epoch 143 qualification scope')
    return dict(schema='horizon-143-fifth-prefix-independent-reader-plan-v1',pair=PAIR,
        producer=pair['preceding_owner'],invocation=IID,scope=pair['preceding_interface'],native_hook=pair['preceding_exit_capture'],
        exit_path=str(Path(pair['preceding_exit_capture']['path']).with_name('PID1_EXIT.json')),
        validator=reference(VALIDATOR),worker=launch['worker'],archive=str(archive),
        manifest=str(archive.with_suffix('.jet.segment.json')),guard_timer=launch['guard_timer'],
        span=[BOOT+1,LAST],runtime_profile='solana-v1.4.25',publication_authorized=False,resource_credit_bytes=0)


def drained(unit,slice_name="system.slice"):
    keys='Id,ActiveState,ControlGroup,MainPID,ControlPID,Job'
    raw=subprocess.check_output(['systemctl','show','--all','-p',keys,unit],text=True,timeout=12)
    state=dict(s.split('=',1) for s in raw.splitlines())
    need(state['Id']==unit and state['ActiveState'] in ('inactive','failed') and not state['Job']
         and not state.get('ControlGroup') and state.get('MainPID','0')==state.get('ControlPID','0')=='0'
         and not Path('/sys/fs/cgroup',slice_name,unit).exists(),'undrained '+unit)
    return state


def journal(entries):
    raw=subprocess.check_output(['journalctl','-q','--no-pager','-o','json',*entries],text=True,timeout=25)
    return [json.loads(line) for line in raw.splitlines()]


def closed(scope):
    armed=read(scope['native_hook']); actor=read(scope['producer']); launch=read(scope['scope'])
    unit=actor['unit']; boot=actor['boot_id'].replace('-','')
    need(Path(scope['exit_path']).is_file(),'fifth replay has no native exit receipt yet')
    raw=reference(Path(scope['exit_path'])); native=read(raw); monitor=native['monitor']
    need(native['schema']=='horizon-143-fifth-hourly-manager-exit-v1' and native['producer']==scope['producer']
         and native['operator']==armed['operator'] and native['progress']==armed['bindings']['progress']
         and native['handler']==armed['handlers']['success']['Id'] and not native['archive_publication_authorized']
         and monitor['MONITOR_UNIT']==unit and monitor['MONITOR_INVOCATION_ID']==IID
         and monitor['MONITOR_SERVICE_RESULT']=='success' and monitor['MONITOR_EXIT_CODE']=='exited'
         and monitor['MONITOR_EXIT_STATUS']=='0','predecessor did not record a successful native exit')
    manager,=journal(['_PID=1','_UID=0','_BOOT_ID='+boot,'UNIT='+unit,'INVOCATION_ID='+IID,'MESSAGE_ID='+SUCCESS])
    event,=journal(['_BOOT_ID='+boot,'_SYSTEMD_UNIT='+unit,'_SYSTEMD_INVOCATION_ID='+IID,'_PID='+str(actor['producer_pid']),
                    '--grep=epoch 143 private hourly continuation invocation '+IID+' closed at slot '+str(LAST)+':'])
    need(event['MESSAGE'].endswith(scope['manifest']) and int(event['__MONOTONIC_TIMESTAMP'])<=int(manager['__MONOTONIC_TIMESTAMP']),
         'different producer close journal')
    units=[drained(s) for s in [unit,scope['guard_timer'],scope['guard_timer'].replace('.timer','.service')]]
    archive=Path(scope['archive']);segment=Path(scope['manifest'])
    identities=[]
    for p in (archive,segment):
        st=p.lstat()
        need(p.resolve()==p and stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_uid==1001 and st.st_gid==1003
             and stat.S_IMODE(st.st_mode)==0o600 and st.st_size>0,'foreign retained artifact '+str(p))
        identities.append(dict(device=st.st_dev,inode=st.st_ino,mtime_ns=st.st_mtime_ns,bytes=st.st_size))
    body=read(reference(segment))
    need(body['epoch']==143 and body['bootstrap']['slot']==BOOT and body['terminal']['slot']==LAST
         and body['terminal']['accounts_hash']==launch['terminal_accounts_hash']
         and body['worker_executable_sha256']==WORKER and body['output_slot_start']==BOOT+1 and body['output_slot_count']==LAST-BOOT
         and re.fullmatch('[0-9a-f]{64}',body['archive_sha256']) and
         not os.path.lexists(str(archive)+'.sha256'),'different predecessor range, terminal, worker or artifact class')
    return dict(native=raw,manager=manager,close_event=event,units=units,archive_identity=identities[0],
                manifest_identity=identities[1],manifest=reference(segment),archive_sha256=body['archive_sha256'])


def command(scope,root,unit):
    projection=root/'projection'; original=Path(scope['archive']); manifest=Path(scope['manifest'])
    archive=projection/original.name; sidecar=projection/manifest.name; result=root/REPORT
    return ['systemd-run','--quiet','--wait','--pipe','--service-type=exec','--slice=horizonaudit.slice','--unit='+unit,
        '--property=RuntimeMaxSec=180','--property=TimeoutStopSec=15','--property=Restart=no','--property=MemoryMax=512M',
        '--property=MemorySwapMax=0','--property=CPUQuota=50%','--property=TasksMax=32','--property=PrivateMounts=yes',
        '--property=ProtectSystem=strict','--property=ProtectHome=read-only','--property=PrivateTmp=yes','--property=PrivateNetwork=yes',
        '--property=NoNewPrivileges=yes','--property=ReadWritePaths='+str(root),'--setenv=RAYON_NUM_THREADS=1',
        f'--property=BindReadOnlyPaths={original}:{archive}',f'--property=BindReadOnlyPaths={manifest}:{sidecar}',
        '--',str(VALIDATOR),str(archive),'--private-root='+str(projection),'--expected-epoch=143',
        f'--expected-bootstrap-slot={BOOT}',f'--expected-output-start-slot={BOOT+1}',f'--expected-terminal-slot={LAST}',
        '--expected-runtime-profile=solana-v1.4.25','--expected-worker-sha256='+WORKER,'--receipt='+str(result)]


def attest(scope, closure, root, intent):
    booked=read(intent); unit=booked['unit']; api=adapter()
    event=api['successful'](unit)
    need(event['UNIT']==unit and event['MESSAGE_ID']==SUCCESS and closed(scope)==closure,'predecessor or reader changed')
    drained(unit,'horizonaudit.slice')
    report=reference(root/REPORT); body=read(report)
    archive=Path(scope['archive']); manifest=Path(scope['manifest'])
    checks={ 'schema':'jetstreamer-focused-qualification-artifact-validation-v1','validation':'pass','epoch':143,
        'bootstrap_slot':BOOT,'terminal_slot':LAST,'output_slot_start':BOOT+1,'output_slot_count':LAST-BOOT,
        'worker_executable_sha256':WORKER,'runtime_profile':'solana-v1.4.25','archive_bytes':closure['archive_identity']['bytes'],
        'archive_sha256':closure['archive_sha256'],'canonical_checksum_sidecar_absent':True,
        'archive':str(root/'projection'/archive.name),'manifest':str(root/'projection'/manifest.name),
        'manifest_bytes':closure['manifest_identity']['bytes']}
    need(all(body[k]==v for k,v in checks.items()) and booked['command']==command(scope,root,unit)
         and booked['closure']==closure and booked['scope']==scope,'independent verifier returned a different prefix')
    return save(BASE/'FIFTH_PREFIX_ACCEPTANCE.json',dict(schema='horizon-143-private-fifth-hourly-independent-acceptance-v1',
         epoch=143,producer_invocation_id=IID,archive=dict(path=str(archive),sha256=body['archive_sha256']),
         archive_bytes=body['archive_bytes'],segment_manifest=closure['manifest'],terminal_slot=LAST,output_slot_start=BOOT+1,
         output_slot_count=LAST-BOOT,terminal=closure['native'],reader_invocation_id=event['INVOCATION_ID'],
         reader_terminal_cursor=event['__CURSOR'],independent_validation=report,verification_intent=intent,reader_drained=True,
         verifier=scope['validator'],publication_authorized=False,resource_credit_bytes=0))


def verify(scope):
    closure=closed(scope)
    api=adapter(); complete=BASE/'FIFTH_PREFIX_ACCEPTANCE.json'
    with api['LOCK'].open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if complete.exists():
            previous=read(reference(complete)); intent=previous['verification_intent']
            return attest(scope,closure,Path(intent['path']).parent,intent)
        for p in sorted(BASE.glob('fifth-prefix-reader-*/INTENT.json')):
            root=p.parent
            if (root/REPORT).exists():
                return attest(scope,closure,root,reference(p))
        q,roster=quote(api,80*MIB,512*MIB,500_000,time_needed=240,closed_prefix=closure)
        need(q['fits'],'independent reader would exceed the current fleet or cadence window')
        stamp=time.time_ns(); root=BASE/f'fifth-prefix-reader-{stamp}'
        root.mkdir(mode=0o700); projection=root/'projection'; projection.mkdir(mode=0o700)
        for source in (Path(scope['archive']),Path(scope['manifest'])):
            (projection/source.name).touch(mode=0o400,exist_ok=False)
        unit=f'horizon-validate-143-fifth-hourly-{stamp}.service'; args=command(scope,root,unit)
        intent=save(root/'INTENT.json',dict(unit=unit,scope=scope,closure=closure,quote=q,command=args,
                    roster=save(root/'ROSTER.json',roster),exclusive_lock_through_exit=True))
        subprocess.run(args,check=True,timeout=215)
        return attest(scope,closure,root,intent)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('plan','verify'))
    mode=parser.parse_args().mode; os.umask(0o077); scope=plan()
    result=save(BASE/'FIFTH_PREFIX_READER_PLAN.json',scope) if mode=='plan' else verify(scope)
    print(json.dumps(result,sort_keys=True))
