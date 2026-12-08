"""Admit the epoch 229 native roster and observer compiler against fresh owners."""
from contextlib import nullcontext
import fcntl
import json
import os
from pathlib import Path
import runpy
import sys
import time

BASE = Path('/var/lib/jetstreamer')
KIT = BASE/'horizon229-98977566-trace-linked-controls-v2'
FEEDBACK = BASE/'horizon229-98977566-trace-compiler-v1/controls/compiler-control.py'
OPS = runpy.run_path(str(FEEDBACK))
REF, BOUND, RUN, SHOW, SEAL = (OPS[k] for k in ('ref','bound','run','show','seal'))
UNIT = 'qa-foundation-229-98977566-trace-linked-controls-v2.service'
SCHEMA = 'foundation-epoch229-98977566-trace-linked-controls'
RUNTIME = 305


def finish():
    launch = REF(KIT/'launch.json'); started = BOUND(launch)
    owner = SHOW(UNIT,'ActiveState,ControlGroup,ExecMainStatus,MainPID,Result,Job')
    assert owner == dict(ActiveState='inactive',ControlGroup='',ExecMainStatus='0',MainPID='0',Result='success',Job=''), owner
    assert not (Path('/sys/fs/cgroup/system.slice')/UNIT).exists()
    invocation = started['owner']['InvocationID']
    row = json.loads(RUN('journalctl','-b','--no-pager','-n','1','-o','json','_PID=1','_UID=0',f'UNIT={UNIT}',
                         f'INVOCATION_ID={invocation}','MESSAGE_ID=7ad2d189f7e94e70a38c781354912448'))
    assert row['INVOCATION_ID']==invocation and row['UNIT']==UNIT
    ref = REF(KIT/'output/build.json');result = BOUND(ref)
    assert result['schema']==SCHEMA+'-result-v1' and result['invocation_id']==invocation
    assert result['admission']==started['admission'] and result['recipe']==REF(KIT/'recipe.json')
    assert set(result['artifacts'])=={'horizon-native262-foundation-roster','jetstreamer-r2'}
    assert all(REF(item['path'])==item for item in result['artifacts'].values())
    return SEAL(KIT/'verified-drain.json',dict(schema=SCHEMA+'-verified-drain-v1',build=ref,launch=launch,
                pid1_success_cursor=row['__CURSOR'],publication_authorized=False,replay_admitted=False))


def quote_or_admit(action, reference, parallel):
    release=BOUND(reference)
    assert release['publication_authorized'] is False
    OPS['checked_observer_release'](release)
    assert all(REF(release[name]['path'])==release[name] for name in ('roster','cadence_entry'))
    if not parallel:
        prior=OPS['window'](release,RUNTIME)
        out=BASE/f'horizon262-foundation-roster-229-98977566-linked-build-{time.time_ns()}'
        census=json.loads(RUN(release['roster']['path'],out,'--active-census',timeout=75))
        assert census==REF(out/'roster.json')
        roster=BOUND(census)
    recipe=REF(KIT/'recipe.json'); metadata=BOUND(recipe)
    builder=REF(KIT/'build.py')
    with (nullcontext() if parallel else (OPS['CONTROL']/'cycle.lock').open('rb')) as lock:
        if parallel:
            roster,owners,guards,support,sample=OPS['parallel_preparation'](release)
            census=None
        else:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            assert OPS['window'](release,RUNTIME)==prior and 0<=time.time()-roster['recorded_unix_seconds']<90
            owners,guards,support=OPS['current_owners'](roster)
            sample=None
        OPS['check_cpu'](owners,guards,support)
        admission=dict(schema=SCHEMA+'-admission-v1',unit=UNIT,recipe=recipe,builder=builder,release=reference,
                       revision=metadata['revision'],qualified_profile=metadata['qualified_profile'],census=census,
                       parallel_census=sample,
                       transient_cpus=[24,25],cpus=[24,25],memory_bytes=28<<30,home_bytes=256<<20,scratch_bytes=4<<30,
                       owners=owners,guards=guards,support=support,admission_issued=action=='admit',
                       replay_admitted=False,publication_authorized=False)
        fit=OPS['fit'](roster,dict(handback=str(KIT/'output'),admission=dict(handback_bytes=256<<20,memory_bytes=28<<30)),
                       owners,support,'parent')
        admission|=fit
        if action=='quote':
            return admission
        assert min(admission['margins'].values())>=0,admission['margins']
        assert not list((KIT/'output').iterdir())
        assert SHOW(UNIT,'LoadState,ActiveState,Job')==dict(LoadState='not-found',ActiveState='inactive',Job='')
        cadence=sample['cadence'] if parallel else None
        assert OPS['current_owners'](roster,parallel_cadence=cadence)==(owners,guards,support)
        request=SEAL(KIT/'admission.json',admission)
        props=['AllowedCPUs=24-25','CPUAffinity=24-25','MemoryMax=28G','MemorySwapMax=0',f'RuntimeMaxSec={RUNTIME}',
               'TasksMax=160','PrivateNetwork=yes','NoNewPrivileges=yes','ProtectSystem=strict','ProtectHome=read-only',
               'UMask=0077','KillMode=control-group','Restart=no','OOMPolicy=kill',
               'TemporaryFileSystem=/tmp:rw,nosuid,nodev,noswap,size=4G',f'ReadWritePaths={KIT}/output']
        args=['/usr/bin/python3','-IB',builder['path'],request['path'],request['sha256']]
        RUN('systemd-run','--quiet','--service-type=exec','--unit='+UNIT,*(f'--property={value}' for value in props),'--',*args)
        owner=SHOW(UNIT)
        assert (owner['ActiveState'],owner['Id'],owner['AllowedCPUs'],owner['MemoryMax'],owner['MemorySwapMax'])==(
            'active',UNIT,'24-25',str(28<<30),'0')
        assert owner['ControlGroup']=='/system.slice/'+UNIT and 'argv[]='+' '.join(args)+' ;' in SHOW(UNIT,'ExecStart')['ExecStart']
        return SEAL(KIT/'launch.json',dict(admission=request,owner=owner))


def main():
    assert os.geteuid()==0 and __debug__ and Path(__file__).resolve().parent==KIT
    action,*args=sys.argv[1:]
    parallel=bool(args and args[-1]=='--parallel-preparation')
    if parallel:
        args.pop()
    assert action in {'admit','quote','finish'} and len(args)==(0 if action=='finish' else 2)
    assert action!='finish' or not parallel
    os.umask(0o077)
    with (KIT/'controller.lock').open('ab') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        result=finish() if action=='finish' else quote_or_admit(action,dict(path=args[0],sha256=args[1]),parallel)
    print(json.dumps(result,sort_keys=True))


if __name__=='__main__':
    main()
