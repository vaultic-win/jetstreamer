"""Qualify the twelfth native route on an ordinary, independently funded core."""
import fcntl
import json
import os
from pathlib import Path
import runpy
import stat
import sys
import subprocess
import time

RT = Path('/var/lib/jetstreamer/horizon_runtime_data')
sys.path.insert(0, str(Path(__file__).resolve().parent))
from twelfth162_inputs import TWELFTH, input_funding
BASE = RT/'epoch162-twelfth-input-20261130-v1/native-fixture-v1'
FIXTURE = Path('/home/sol/.jetstreamer-private/epoch169-hourly-following-20261128.zkF2gkYX/guard-ext4.8nvy2mAN/fixture.ext4')
STAGE = RT/'epoch169-from-73293577-20261129-v1/input-operator-v1/stage.py'
import hashlib

def sha(p):
    with p.open('rb') as file:
        return hashlib.file_digest(file, 'sha256').hexdigest()

assert __debug__ and os.getuid() == 0 and sha(STAGE) == 'cb1c9faef264afc16914a1b82a523926e4af4d27d2ab912a4cf0af817e0017ea'
api = runpy.run_path(str(STAGE))
ref, save, read, need = (api[k] for k in ['ref','save','read','need'])
M = 1 << 20
plan = ref(BASE/'NATIVE_SOURCE_PLAN.json')
need(plan['sha256'] == '7647969169ed077280e3ba1fc275f4259d3258af810b302b80452bf32567b679','different compiler source plan')
source = read(plan)

def check_source():
    root = Path(source['source_path'])
    git = ['runuser','-u','sol','--','git','-C',str(root)]
    need(subprocess.run(git+['merge-base','--is-ancestor',source['source_revision'],'HEAD']).returncode==0 and
         not subprocess.check_output(git+['diff',source['source_revision'],'--',*source['compiled_inputs']]) and
         not subprocess.check_output(git+['status','--porcelain']), 'compiled source working tree changed')
    need(all(sha(root/name)==digest for name,digest in source['compiled_inputs'].items()) and
         sha(BASE/'build.py')==source['build']['sha256'],'native file changed')


def check_fixture():
    s=FIXTURE.lstat()
    need(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and (s.st_dev,s.st_ino,s.st_size,s.st_uid)==(64512,119275526,117440512,0) and
         s.st_blocks*512>=s.st_size and not subprocess.check_output(['losetup','-j',str(FIXTURE)]).strip() and
         subprocess.check_output(['blkid','-p','-s','UUID','-o','value',str(FIXTURE)],text=True).strip()=='be6425b1-c9d4-41d3-99d1-5b3a0a9fc5b4',
         'fixed-size fully allocated ext4 fixture is unavailable')


def run():
    os.umask(0o077)
    stamp=time.time_ns();unit=f'horizon-162-twelfth-native-{stamp}.service'
    with Path('/run/horizon-epoch171-to136-g1.operation.lock').open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        check_source();check_fixture()
        need(BASE.stat().st_dev == FIXTURE.stat().st_dev == Path("/home/sol").stat().st_dev,
             "fixture and outputs must stay on the campaign filesystem")
        complete = BASE / 'NATIVE_READ_COMPLETE.json'
        if complete.exists():
            receipt = ref(complete)
            done = read(receipt)
            built = read(done['result'])
            booking = read(done['booking'])
            need(done['source_revision'] == source['source_revision'] and booking['source'] == plan
                 and done['pid1'] == api['successful'](booking['unit'])
                 and built['invocation'] == done['pid1']['INVOCATION_ID']
                 and built['sources'] == source['compiled_inputs']
                 and set(built['outputs']) == {'guard', 'hold'}
                 and all(sha(BASE/'out'/name) == value for name,value in built['outputs'].items()),
                 'different retained native result')
            return receipt
        need(not list((BASE/'out').iterdir()),'native qualification output already exists')
        quote, q = input_funding(api, {"prior_held": TWELFTH.held}, previous=TWELFTH.previous,
                                 invocation=TWELFTH.invocation)
        # Replace the stream allowance with this compiler's independently bounded growth.
        caps = quote["caps"]
        margins = dict(home=quote["margins"]["home"] + caps["home"] - 128*M,
                       ram=quote["margins"]["ram"] + caps["ram"] - 736*M,
                       cpu=quote["margins"]["cpu"] + caps["cpu"] - 1_000_000)
        seconds = quote["observer_deadline"] - time.time()
        ok = q["ram_margin"] >= 0 and min(margins.values()) >= 0 and seconds > 160
        ticket = save(BASE/f"BOOKING_{stamp}.json", dict(
            unit=unit, source=plan, roster=save(BASE/f"ROSTER_{stamp}.json", q),
            price=quote["provider"], writer=quote["writer"], margins=margins,
            physical=quote["physical"], minimum_free_bytes=quote["floor"],
            memory_max=736*M, cpu_quota=1_000_000, maximum_retained_native_outputs=8*M,
            home_reservation=128*M, large_payload_home_growth=0, fixture_blocks_preallocated=True,
            fully_allocated_existing_ext4_fixture=str(FIXTURE), tmpfs_limit=128*M,
            ordinary_capacity_sufficient=ok, exclusive_lock_through_exit=True, borrowed_162_reserve=0,
            seconds_until_observer=seconds, fits=ok))
        print(json.dumps(dict(ticket=ticket,margins=margins,seconds=seconds,fits=ok)),flush=True)
        need(ok, "timing or whole-roster budget cannot fund qualification")
        props=['MemoryMax=736M','MemorySwapMax=0','CPUQuota=100%','TasksMax=64','RuntimeMaxSec=120s','TimeoutStopSec=15s','Restart=no',
               'ProtectSystem=strict','ProtectHome=read-only','PrivateDevices=yes','PrivateNetwork=yes','LimitCORE=0','UMask=0077','NoNewPrivileges=yes',
               'TemporaryFileSystem=/tmp:rw,nosuid,nodev,exec,noswap,size=128M,mode=1777','MountImages='+str(FIXTURE)+':/mnt:rw','ReadWritePaths='+str(BASE/'out')]
        subprocess.run(['systemd-run','--quiet','--wait','--service-type=exec','--unit='+unit,*['--property='+p for p in props],
                        '--','/usr/bin/python3','-IB',str(BASE/'build.py')],check=True)
        check_source();check_fixture()
        done=ref(BASE/'out/BUILD.json');d=read(done);pid1=api['successful'](unit)
        need(d['invocation']==pid1['INVOCATION_ID'] and d['sources']==source['compiled_inputs'] and d['outputs'].keys()=={'guard','hold'} and
             d['tests'].keys()=={'twelfth-gate-tests','twelfth-guard-tests'} and all(sha(BASE/'out'/name)==digest for name,digest in d['outputs'].items()) and
             sum(p.stat().st_size for p in (BASE/'out').iterdir())<8*M,'different native fixture output')
        return save(BASE/'NATIVE_READ_COMPLETE.json',dict(booking=ticket,result=done,pid1=pid1,source_revision=source['source_revision'],
             fixture_detached=True,retained_output_bytes=sum(p.stat().st_size for p in (BASE/'out').iterdir()),excluded_retired_epoch168_input_test=True))

if __name__=='__main__':print(json.dumps(run()),flush=True)
