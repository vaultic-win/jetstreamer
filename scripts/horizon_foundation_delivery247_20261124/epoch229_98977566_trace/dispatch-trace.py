"""Start the prepared trace supervisor after the registered fleet gives a fresh fit."""
import fcntl
import json
import os
from pathlib import Path
import runpy
import time

BASE=Path('/var/lib/jetstreamer')
KIT=BASE/'horizon229-98977566-trace-fleet-v1'
OPS=runpy.run_path(str(BASE/'horizon229-98977566-trace-compiler-v1/controls/compiler-control.py'))
REF,BOUND,RUN,SHOW,SEAL=(OPS[k] for k in ('ref','bound','run','show','seal'))
UNIT='qa-229-hourly-98977566-disk-trace-controller-v1.service'
FLAG='--demotion229-window-98978468-bank98977566-trace-quote'
PHYSICAL=set(range(6))|{9,11,24,25}
PHYSICAL|={cpu+64 for cpu in PHYSICAL}


def main():
    assert __debug__ and os.geteuid()==0
    release_ref=REF(KIT/'acceptance.json');release=BOUND(release_ref)
    assert release['publication_authorized'] is release['admission_authorized'] is False
    assert REF(release['launcher']['path'])==release['launcher']==REF(KIT/'launch-trace.py')
    assert REF(release['roster']['path'])==release['roster'] and BOUND(release['qualification'])['same_cutoff_equivalent']
    before=OPS['window'](release,140)
    folder=BASE/f'horizon262-foundation-roster-229-98977566-controller-fit-{time.time_ns()}'
    quote=json.loads(RUN(release['roster']['path'],folder,FLAG,timeout=75));assert quote==REF(folder/'roster.json')
    doc=BOUND(quote);cap=doc['capacity'];terms=doc['epoch229_hourly_demotion_quote']
    assert terms['inputs']['scope']==release['scope'] and cap['fits'] and not doc['admission_issued']
    assert cap['candidate_disk_bytes']==(146<<30)+(256<<20) and cap['candidate_total_memory_bytes']==(131<<30)+(512<<20)
    with (OPS['CONTROL']/'cycle.lock').open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        assert OPS['window'](release,140)==before and 0<=time.time()-doc['recorded_unix_seconds']<90
        assert SHOW(UNIT,'LoadState,ActiveState,Job')==dict(LoadState='not-found',ActiveState='inactive',Job='')
        owners,guards,support=OPS['current_owners'](doc)
        for record in [*owners.values(),*guards.values(),*(row['owner'] for row in support.values())]:
            assert OPS['cpu_set'](record['AllowedCPUs']).isdisjoint(PHYSICAL),record
        for task in Path('/proc').glob('[0-9]*/task/[0-9]*'):
            try:
                mask=os.sched_getaffinity(int(task.name))
                assert len(mask)==os.cpu_count() or mask.isdisjoint(PHYSICAL) or not (task/'cmdline').read_bytes(),task
            except (FileNotFoundError,ProcessLookupError):
                pass
        supplemental_ram=sum(row['ram_bytes'] for row in support.values())
        supplemental_disk=sum(row['disk_bytes'] for row in support.values())
        fs=os.statvfs('/home/ubuntu');memory=next(int(line.split()[1])*1024 for line in Path('/proc/meminfo').read_text().splitlines() if line.startswith('MemAvailable:'))
        fit={'home_bytes':min(cap['available_disk_bytes'],fs.f_bavail*fs.f_frsize)-cap['required_disk_bytes']-supplemental_disk,
             'live_ram_bytes':min(cap['available_memory_bytes'],memory)-cap['required_remaining_memory_bytes']-supplemental_ram,
             'hard_ram_bytes':cap['host_total_memory_bytes']-cap['required_hard_memory_bytes']-supplemental_ram}
        assert min(fit.values())>=0,fit
        proof=SEAL(KIT/'controller-fit.json',dict(schema='foundation-epoch229-98977566-trace-controller-fit-v1',
                   release=release_ref,candidate_quote=quote,owners=owners,guard_bindings=guards,supplemental=support,
                   margins=fit,controller_cpu=9,publication_authorized=False))
        props=['AllowedCPUs=9','CPUAffinity=9','MemoryMax=2560M','MemorySwapMax=0','RuntimeMaxSec=24750',
               'KillMode=control-group','Restart=no','OOMPolicy=kill','NoNewPrivileges=yes','UMask=0077','StandardOutput=journal','StandardError=inherit']
        RUN('systemd-run','--quiet','--service-type=exec','--unit='+UNIT,*(f'--property={item}' for item in props),
            '--','/usr/bin/python3','-IB',release['launcher']['path'],'run')
        owner=SHOW(UNIT)
        assert (owner['ActiveState'],owner['AllowedCPUs'],owner['MemoryMax'],owner['MemorySwapMax'])==('active','9',str((2<<30)+(512<<20)),'0')
        started=SEAL(KIT/'controller-launch.json',dict(schema='foundation-epoch229-98977566-trace-controller-launch-v1',
                     fit=proof,owner=owner,publication_authorized=False))
    print(json.dumps(started,sort_keys=True))


if __name__=='__main__':
    main()
