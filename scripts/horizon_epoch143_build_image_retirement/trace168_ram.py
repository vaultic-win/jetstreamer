"""Build the already sealed trace retirement source entirely on RAM inside the retained 167 envelope."""
import argparse
import fcntl
import hashlib
import json
import os
import runpy
import stat
import subprocess
import time
from pathlib import Path

RAM = Path('/run/horizon-168-closed-trace-compiler-v1')
SELF = RAM/'operator.py'
BASE = Path('/var/lib/jetstreamer/horizon_runtime_data')
STATE = BASE/'epoch168-closed-trace-retirement-20261129-v1'
OP = STATE/'operator-v1'
V1_SHA = 'a9357ebeaedb350efcffda867c23cfde9f6ebad9f0aa86350250d78e30afa800'
OP_SHA = '30191679910136f995e8862e61daf40b4474a6d7'
PRICE = BASE/'epoch169-from-73286733-20261129-v1/input-operator-v1/stage.py'
DONOR = BASE/'root-0156-build-image-retirement-review-20261129-v1/snapshot-inputs-operator-v2/dispatch_fallback168.py'
UNIT = 'horizon-168-closed-trace-ram-build-'
GIB, MIB = 1<<30, 1<<20
BUILD_RAM, CPU, RETAINED = 512*MIB, 500_000, 12*MIB


def need(ok, why):
    if not ok:
        raise ValueError(why)


def hashed(data):
    return hashlib.sha256(data).hexdigest()


def checked(path, sha=None):
    st=path.lstat()
    need(path.resolve(strict=True)==path and stat.S_ISREG(st.st_mode) and st.st_uid==0 and not st.st_mode&0o222 and st.st_nlink==1,
         'unsealed file '+str(path))
    data=path.read_bytes()
    need(sha is None or hashed(data)==sha, 'file changed '+str(path))
    return data


def state():
    RAM.mkdir(mode=0o700,exist_ok=True)
    st=RAM.lstat()
    need(RAM.resolve(strict=True)==RAM and st.st_uid==0 and stat.S_ISDIR(st.st_mode) and stat.S_IMODE(st.st_mode)==0o700
         and subprocess.check_output(['findmnt','-nro','FSTYPE','-T',str(RAM)],text=True).strip()=='tmpfs'
         and st.st_dev!=Path('/home/sol').stat().st_dev,'state must be root-only on RAM')


def save(path,data):
    if path.exists():
        need(checked(path)==data,'previous RAM receipt differs '+str(path))
        return
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o400)
    with os.fdopen(fd,'wb') as f:
        f.write(data);f.flush();os.fsync(f.fileno())


def tools():
    receipt=json.loads(checked(OP/'deployment-seal-receipt.json',V1_SHA))
    need(receipt['destination']==str(OP) and json.loads(checked(STATE/'SOURCE.json'))['commit']==OP_SHA,'different prepared source')
    for member in receipt['members']:
        checked(OP/member['name'],member['sha256'])
    v1=runpy.run_path(str(OP/'dispatch_fallback168.py'))
    api=v1['module'](PRICE,'33802a8957c544b1903aed2dbef670cd576b5202013d0fad1d6c661966f51d00')
    donor=v1['module'](DONOR,'0b584f51885789d8e2fae67776848fbe63463517dcec050e6eb4e9d82cf1879f')
    return v1,api,donor


def quote(v1,api):
    whole,ordinary=v1['funding'](api)
    shares=whole['closed_167_suballocations']
    free=shares['unassigned']
    pub=whole['publication167_allocation']
    phases=shares['phases']
    need(shares['native_drain']['sha256']=='84f37a4cb4886968c932b624b47a7863fde5b115eff2bbd11a4255f4c5f4bee9'
         and api['read'](shares['native_drain']) and shares['retained_tree_cap']==80*GIB
         and shares['retained_producer_ram']==42*GIB and shares['guard_ram_separate']==GIB
         and shares['ram_return_to_fleet']==32*GIB and shares['additional_home']==shares['additional_ram']==0
         and whole['epoch167_private_assembly']['phase']=='closed' and whole['private_verification167']['phase']=='closed'
         and whole['private_verification167']['reserved_scan_ram']==0
         and all(phases[k]['phase']=='terminal' for k in ('source_qualification','epoch168_classifier_build','checksum_read'))
         and whole['epoch157_lanej_rotation']['sublease']==dict(home_bytes=0,ram_bytes=0,cpu_micros_per_second=0)
         and pub['charged'] and pub['memory_max']==8*GIB and pub['cpu_micros_per_second']==2_000_000
         and not pub['resource_credit_bytes'] and free['home_bytes']==65_567_522_816
         and free['ram_bytes']==2*GIB and free['cpu_micros_per_second']==1_000_000,
         'different donor, downstream debit or competing reclamation')
    # This compiler cannot write HOME. Preserve every native guard and the
    # stricter current occupied/required margin; the ordinary start drawdown
    # estimate is reported separately and never becomes general credit.
    physical=ordinary['available_home']
    joint=whole['fifth162_simultaneous_runways']
    hard=max(whole['required_home'],whole['available_home']-whole['home_margin'],
             max(whole['observed_sibling_guard_floors'])+joint['total'],whole['guard_floor'],
             *[x for k,x in whole.items() if k.endswith('_joint_guard_requirement')])
    mem=next(int(l.split()[1])*1024 for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:'))
    tmp=os.statvfs(RAM)
    # RAM files persist until check/apply and are separately subtracted. Leave
    # all 167 publication, 172 verification and guard reservations in place.
    fit=whole['fits'] and physical>=hard and min(whole['available_ram'],mem)>=whole['required_ram'] and (
        free['ram_bytes']>=BUILD_RAM+RETAINED and free['cpu_micros_per_second']>=CPU
        and tmp.f_frsize*tmp.f_bavail>=RETAINED)
    return dict(fits=fit,provider=whole['package'],writer=whole['writer'],fleet=whole['fleet'],
                publication167=pub['owner'],drain=shares['native_drain'],unassigned=free,
                hard_floor=hard,physical_home=physical,new_home=0,build_ram=BUILD_RAM,retained_ram=RETAINED,
                cpu=CPU,ordinary_new_input_margin=ordinary['available_for_input'],drawdown=ordinary['drawdown'],
                available_ram=mem,all_guard_floors=whole['observed_sibling_guard_floors'],resource_credit_bytes=0)


def worker(v1,api,donor,unit,output):
    need(output.parent==RAM and output.name.isdecimal() and unit==UNIT+output.name+'.service','unbound RAM bundle')
    cg=Path('/sys/fs/cgroup/system.slice')/unit
    need(Path('/proc/self/cgroup').read_text().strip()=='0::/system.slice/'+unit and
         all((cg/k).read_text().strip()==v for k,v in {'memory.max':str(BUILD_RAM),'memory.swap.max':'0','cpu.max':'50000 100000','pids.max':'64'}.items()),
         'wrong bounded build cgroup')
    for path in ('/home/sol',str(STATE)):
        need(os.statvfs(path).f_flag&os.ST_RDONLY,'build can write a production filesystem')
    need(subprocess.check_output(['findmnt','-nro','FSTYPE','-T','/tmp'],text=True).strip()=='tmpfs'
         and os.statvfs('/tmp').f_blocks*os.statvfs('/tmp').f_frsize<=96*MIB,'unbounded compiler scratch')
    with api['LOCK'].open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        price=quote(v1,api)
        need(price['fits'],'retained sublease does not fit')
        fleet=api['read'](price['fleet']);timer=fleet['sole_next_timer']
        due=subprocess.check_output(['systemctl','show',timer,'-p','NextElapseUSecRealtime','--value'],text=True).strip()
        deadline=int(subprocess.check_output(['date','-u','-d',due,'+%s'],text=True))
        need(deadline-time.time()>110,'short window before the next cadence')
        command=v1['command'](api,donor)
        need(command[-2:]==['-o','/tmp/retire'],'unexpected build destination')
        booking=dict(quote=price,inputs=v1['inputs'](api,donor),argv=command,unit=unit,invocation=os.environ['INVOCATION_ID'])
        save(output/'booking.json',json.dumps(booking,sort_keys=True).encode())
        subprocess.run(command,check=True,timeout=85,env=dict(os.environ,TMPDIR='/tmp'),cwd='/tmp',pass_fds=(lock.fileno(),))
        binary=Path('/tmp/retire')
        need(0<binary.stat().st_size<=8*MIB and binary.read_bytes()[:4]==b'\x7fELF','unexpected executable')
        save(output/'retire',binary.read_bytes())
        save(output/'result.json',json.dumps(dict(unit=unit,invocation=booking['invocation'],size=binary.stat().st_size,
             executable=api['ref'](output/'retire'),booking=api['ref'](output/'booking.json')),sort_keys=True).encode())


def confirm(api,output):
    result=json.loads(checked(output/'result.json'))
    booking=api['read'](result['booking'])
    pid1=api['successful'](result['unit'])
    data=checked(output/'retire',result['executable']['sha256'])
    need(result['unit']==UNIT+output.name+'.service' and booking['unit']==result['unit']
         and result['invocation']==booking['invocation']==pid1['INVOCATION_ID'] and result['size']==len(data)
         and result['executable']['path']==str(output/'retire') and booking['quote']['fits'],'different build receipt')
    return data,result


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action',choices=('stage','price','build','worker','check','apply'))
    ap.add_argument('unit',nargs='?');ap.add_argument('output',nargs='?')
    args=ap.parse_args()
    need(os.geteuid()==0 and __debug__,'requires normal root interpreter')
    os.umask(0o077)
    if args.action=='stage':
        state()
        src=Path(__file__).resolve();root=src.parents[2]
        need(root/'scripts/horizon_epoch143_build_image_retirement/trace168_ram.py'==src,'stage from the source checkout')
        tracked=subprocess.check_output(['git','-C',str(root),'show','HEAD:'+str(src.relative_to(root))])
        need(src.read_bytes()==tracked,'uncommitted operator')
        tools()
        save(SELF,tracked)
        return dict(controller=str(SELF),sha256=hashed(tracked),source=V1_SHA)
    need(Path(__file__)==SELF,'run the staged RAM controller')
    state();checked(SELF)
    v1,api,donor=tools()
    if args.action=='price':
        return quote(v1,api)
    if args.action=='worker':
        return worker(v1,api,donor,args.unit,Path(args.output))
    receipt=RAM/'built.json'
    scheduler_lock = None
    if args.action=='build':
        scheduler_lock = SELF.open('rb')
        fcntl.flock(scheduler_lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
    if args.action=='build' and not receipt.exists():
        # Check before starting the service, then recheck while its cgroup owns
        # the lock. A retry first reconciles any already completed worker.
        for d in sorted(RAM.glob('[0-9]*'),reverse=True):
            unit=UNIT+d.name+'.service'
            status=subprocess.check_output(['systemctl','show',unit,'-p','ActiveState','--value'],text=True).strip()
            need(status in ('inactive','failed'),'earlier build still active')
            if (d/'result.json').is_file():
                _,result=confirm(api,d);save(receipt,json.dumps(result,sort_keys=True).encode());break
        if not receipt.exists():
            need(quote(v1,api)['fits'],'retained sublease does not fit')
            d=RAM/str(time.time_ns());d.mkdir(mode=0o700);unit=UNIT+d.name+'.service'
            props=['MemoryMax=512M','MemorySwapMax=0','CPUQuota=50%','CPUQuotaPeriodSec=100ms','TasksMax=64',
                   'RuntimeMaxSec=240','UMask=0077','PrivateNetwork=yes','ProtectSystem=strict','ProtectHome=read-only',
                   'ReadWritePaths='+str(d),'TemporaryFileSystem=/tmp:rw,nosuid,nodev,exec,noswap,size=96M,mode=1777',
                   'LimitCORE=0']
            subprocess.run(['systemd-run','--wait','--quiet','--pipe','--service-type=exec','--unit='+unit,
                            *['--property='+p for p in props],'--','/usr/bin/python3','-IB',str(SELF),
                            'worker',unit,str(d)],check=True)
            _,result=confirm(api,d);save(receipt,json.dumps(result,sort_keys=True).encode())
    result=json.loads(checked(receipt));output=Path(result['executable']['path']).parent
    need(output.parent==RAM and output.name.isdecimal(),'different bundle')
    data,actual=confirm(api,output);need(actual==result,'changed result')
    if args.action=='build':
        return result
    plan=OP/'anza_obsolete_168_trace_plan.json'
    # /run is noexec. Use an immutable in-memory copy whose SHA is checked
    # again by the native program when it opens /proc/self/exe.
    fd=os.memfd_create('horizon-retire-168',os.MFD_ALLOW_SEALING|getattr(os,'MFD_EXEC',0x10))
    with os.fdopen(os.dup(fd),'wb') as stream:stream.write(data)
    fcntl.fcntl(fd,fcntl.F_ADD_SEALS,fcntl.F_SEAL_SEAL|fcntl.F_SEAL_GROW|fcntl.F_SEAL_SHRINK|fcntl.F_SEAL_WRITE)
    argv=['horizon-retire-completed',str(plan),hashed(checked(plan)),result['executable']['sha256']]
    if args.action=='check':argv.append('--check-only')
    os.execve(fd,argv,os.environ)


if __name__=='__main__':
    print(json.dumps(main(),sort_keys=True),flush=True)
