"""Build and qualify the inventory-priced epoch 170 guard from its previously sealed Rust recipe."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from following_prepare import ROOT, git, need, read, reference, save, seal
from physical170_price import calculate

REPO = HERE.parents[1]
BASE = ROOT/'epoch170-from-73794079-ram-20261128-v1'
FOURTH = BASE/'retry-v4'
OUT = BASE/'physical-guard-qualification-v1'
LOCK = Path('/run/horizon-epoch171-to136-g1.operation.lock')
SERIAL = '/run/lock/horizon-epoch140-suffix-compiler.lock'
IID = '4d114377d85b4a24b697c2fde843aa75'
GUARD = 'scripts/horizon_cold166_20261120_v1/guard/guard_main.rs'
RECIPE = {'path': str(BASE/'static-v1/BUILD.json'), 'sha256':'edcee0de148c481930ad1d9d32be7b7b61b6e14b5100b2482af9f327539c6891'}
PREVIOUS = {'path':str(FOURTH/'ACTUAL_GUARD_PLAN.json'), 'sha256':'e8d6d84a542ec4558296affc9194564218eac2a28217c556e06ac839728fb4c0'}
FEATURE = 'feature="epoch170-from-73794079-physical"'
NATIVE = ROOT/'epoch169-from-73286733-20261129-v1/input-operator-v1/stage.py'
CAPACITY = ROOT/'epoch143-fifth-hourly-20261129-v1/parent-operator-v4/compiler_funding.py'
M = 1<<20


def original_and_revision():
    prior = read(RECIPE)
    revision = git(REPO, 'rev-parse', 'HEAD').decode().strip()
    git(REPO, 'merge-base','--is-ancestor',revision,'origin/account-updates')
    for key, digest in prior['externs'].items():
        need(reference(key)['sha256']==digest, 'changed Rust linkage '+key)
    for path in (Path(__file__), REPO/GUARD):
        need(git(REPO, 'show',revision+':'+str(path.relative_to(REPO))) == path.read_bytes(),
             'unpublished epoch 170 guard source '+str(path))
    return prior, revision


def worker(folder, booking):
    ticket = read(booking)
    prior, revision = original_and_revision()
    need(ticket['driver']==reference(__file__) and ticket['recipe']==RECIPE and ticket['revision']==revision
         and ticket['out']==str(folder) and folder.parent==OUT, 'different build booking')
    group = Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().removeprefix('0::/')
    need(group.name==ticket['unit'] and [(group/k).read_text().strip() for k in ('memory.max','memory.swap.max','cpu.max','pids.max')]
         ==[str(768*M),'0','50000 100000','96'], 'different build envelope')
    cmds, sources, tests = [], {}, []
    for name in ('guard-tests','guard'):
        cmd, = (v.copy() for v in prior['commands'] if v[-1]=='/tmp/'+name)
        old, = (i for i,p in enumerate(cmd) if p.endswith('/'+GUARD))
        need(reference(cmd[0])['sha256']==prior['compiler']
             and [cmd[i+1] for i,item in enumerate(cmd) if item=='--cfg']
             ==['feature="root-budget-fd"','feature="epoch170-checkpoint-continuation"'], 'wrong Rust guard recipe')
        cmd[old] = str(REPO/GUARD)
        cmd[-2:-2] = ['--cfg',FEATURE]
        subprocess.run(cmd,cwd='/tmp',check=True)
        cmds.append(cmd)
        for entry in Path('/tmp',name+'.d').read_text().splitlines()[0].partition(': ')[2].split():
            path = Path(entry).resolve(strict=True)
            rel = str(path.relative_to(REPO))
            need(path.read_bytes()==git(REPO,'show',revision+':'+rel), 'changed Rust input '+rel)
            sources[rel] = reference(path)['sha256']
        if name=='guard-tests':
            with tempfile.TemporaryDirectory(dir=folder) as tmp:
                job = subprocess.run(['/usr/bin/prlimit','--fsize=1099511627776:1099511627776','--',cmd[-1],'--test-threads=1'],
                     env=dict(os.environ,TMPDIR=tmp),cwd=tmp,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
            text=job.stdout
            (folder/'guard-tests.log').write_text(text)
            job.check_returncode()
            need('test century_reserve_counts_each_ready_pair_once ... ok' in text and '0 failed;' in text,
                 'missing native archive inventory test')
            tests = [line for line in text.splitlines() if line.startswith('test result: ')]
        else:
            shutil.copyfile(cmd[-1],folder/'guard')
            (folder/'guard').chmod(0o555)
    return save(folder/'BUILD.json',dict(invocation=os.environ['INVOCATION_ID'],unit=ticket['unit'],booking=booking,
        source_commit=revision,inputs=sources,commands=cmds,compiler=prior['compiler'],externs=prior['externs'],
        tests=tests,test_log=reference(folder/'guard-tests.log'),guard=reference(folder/'guard'),previous_recipe=RECIPE))


def qualify(build, inventory, floor):
    receipt=read(build)
    old=read(PREVIOUS)
    need(old['invocation_id']==IID and old['maximum_root_physical_bytes']==(8<<30)-(64<<20), 'different unarmed predecessor')
    valid=dict(old,minimum_free_bytes=floor,archive_inventory=inventory)
    cases={'exact':valid,'missing-inventory':old,'wrong-digest':dict(valid,archive_inventory=dict(inventory,sha256='0'*64)),
           'other-root':dict(valid,worker_root='/home/sol'), 'wrong-cap':dict(valid,maximum_root_physical_bytes=8<<30),
           'wrong-floor':dict(valid,minimum_free_bytes=floor-1)}
    root=Path(build['path']).parent
    results=[]
    for name,row in cases.items():
        pin=save(root/(name+'.json'),row)
        argv=[receipt['guard']['path'],pin['path'],'--plan-sha256',pin['sha256'],'--self-sha256',receipt['guard']['sha256'],'--validate-plan-only']
        p=subprocess.run(argv,capture_output=True,text=True,timeout=15)
        need((p.returncode==0)==(name=='exact'), 'guard plan '+name+' returned '+str(p.returncode)+': '+p.stderr[-1200:])
        if name=='exact':
            answer=json.loads(p.stdout)
            need(answer['validated'] and answer['resource_samples_taken']==0,'native validation sampled the producer')
        results.append(dict(name=name,plan=pin,exit=p.returncode,stdout=p.stdout,stderr=p.stderr))
    return save(root/'SCOPE_TESTS.json',dict(build=build,inventory=inventory,previous=PREVIOUS,cases=results))


def run():
    prior, revision = original_and_revision()
    need(reference(NATIVE)['sha256']=='33802a8957c544b1903aed2dbef670cd576b5202013d0fad1d6c661966f51d00'
         and reference(CAPACITY)['sha256']=='118ead9bb1464230a9fe9d4223b8328657c23809cc6fe1b43082d03f5b57e0bf','changed capacity adapters')
    with LOCK.open('rb') as lock, open(SERIAL,'rb') as compiler:
        fcntl.flock(lock,fcntl.LOCK_EX)
        fcntl.flock(compiler,fcntl.LOCK_EX|fcntl.LOCK_NB)
        api=runpy.run_path(str(NATIVE))
        helper=runpy.run_path(str(CAPACITY))
        out=OUT/'tools-v1'
        if out.exists():
            pin=reference(out/'deployment-seal-receipt.json')
            need(api['package'](out)==pin and read(reference(out/'SCOPE_TESTS.json'))['previous']==PREVIOUS,
                 'different completed physical guard')
            return pin
        q,r=helper['current'](api,0 if (ROOT/'epoch143-fifth-hourly-20261129-v1/parent-build-v1/compiler.ext4').exists() else 6<<30)
        row=q['hourly170_from_73794079_accounting']
        need(row['actor']['phase']=='terminal' and row['actor']['invocation']==IID and row['producer_booking_reused']
             and row['home_growth']==8<<30 and row['actor']['release'] is None,'different consumed epoch 170 booking')
        price=calculate(q,candidate=16*M,bounded_seconds=185)
        margins=dict(cpu=r['cpu_after_other_bookings']-500_000,ram=min(r['ram_after_other_bookings'],q['ram_margin'])-768*M,home=price['margin'])
        print(json.dumps(dict(margins=margins,range_floor=price['guard_floor'],peer_floor=price['live_floor'])),flush=True)
        need(min(margins.values())>=0,'guard build does not fit')
        OUT.mkdir(mode=0o700,exist_ok=True)
        stamp=time.time_ns()
        folder=OUT/str(stamp)
        folder.mkdir(mode=0o700)
        unit=f'horizon-170-physical-guard-build-{stamp}.service'
        ticket=save(folder/'BOOKING.json',dict(unit=unit,out=str(folder),revision=revision,driver=reference(__file__),recipe=RECIPE,
            physical=price,roster=save(folder/'ROSTER.json',q),margins=margins,previous_plan=PREVIOUS))
        props=['CPUQuota=50%','CPUQuotaPeriodSec=100ms','MemoryMax=768M','MemorySwapMax=0','TasksMax=96',
               'RuntimeMaxSec=180s','TimeoutStopSec=5s','KillMode=control-group','Restart=no','NoNewPrivileges=yes',
               'PrivateNetwork=yes','PrivateDevices=yes','ProtectHome=read-only','ProtectSystem=strict','Nice=15',
               'UMask=0077','LimitCORE=0','TemporaryFileSystem=/tmp:rw,noswap,mode=1777,size=128M','ReadWritePaths='+str(folder)]
        subprocess.run(['/usr/bin/systemd-run','--quiet','--wait','--pipe','--service-type=exec','--unit='+unit,
            *['--property='+p for p in props],'--','/usr/bin/python3','-IB',__file__,'worker',ticket['path'],ticket['sha256']],check=True)
        build=reference(folder/'BUILD.json')
        report=read(build)
        end=api['successful'](unit)
        need(end['INVOCATION_ID']==report['invocation'] and report['booking']==ticket,'different guard build exit')
        qa=qualify(build,price['inventory']['inventory'],price['guard_floor'])
        save(folder/'COMPLETE.json',dict(build=build,tests=qa,native_exit=end))
        return seal(out,{name:(folder/name,0o555 if name=='guard' else 0o444)
            for name in ('guard','BUILD.json','SCOPE_TESTS.json','COMPLETE.json','guard-tests.log')},OUT/'SEAL_PLAN.json')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('build','worker'))
    parser.add_argument('ticket',nargs='*')
    args=parser.parse_args()
    need(os.geteuid()==0 and __debug__,'use the native controller')
    os.umask(0o022)
    if args.action=='worker':
        pin=dict(zip(('path','sha256'),args.ticket,strict=True))
        result=worker(Path(pin['path']).parent,pin)
    else:
        result=run()
    print(json.dumps(result),flush=True)

