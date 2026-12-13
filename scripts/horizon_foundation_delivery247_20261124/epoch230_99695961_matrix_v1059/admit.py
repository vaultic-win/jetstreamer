"""One matrix role per explicit invocation. No publication or replay operations."""
from contextlib import contextmanager
from pathlib import Path
import argparse
import fcntl
import json
import os
import runpy
import subprocess
import time

HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'contract.py'))
P=runpy.run_path(str(HERE/'pricing.py'))
I=runpy.run_path(str((HERE if HERE==C['CONTROL'] else HERE.with_name('epoch231_99958116_launcher_v4'))/'operator_io.py'))
ROLES=C['ROLES']
V=C['V']
FIELDS=('Id','ActiveState','MainPID','ControlPID','InvocationID','ControlGroup','AllowedCPUs','MemoryMax',
        'MemorySwapMax','TasksMax','NRestarts','Restart','KillMode','NoNewPrivileges','LoadState','SubState','Job','Result')
MAX_OUTPUT=1<<20


def save(path,data):
    return I['save'](path,data,0o400,0)


def once(path,data):
    if os.path.lexists(path):
        ref=I['ref'](path)
        assert I['read'](ref)==data and I['identity'](path)['mode']==0o400
        return ref
    return save(path,data)


@contextmanager
def lease():
    with C['LOCK'].open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield


def properties():
    return ['User=ubuntu','Group=ubuntu','AllowedCPUs='+C['MASK'],'CPUAffinity='+C['MASK'],
        'MemoryMax='+str(C['RAM']),'MemorySwapMax=0','TasksMax=160','RuntimeMaxSec='+str(C['LIMIT']),
        'UMask=0077','NoNewPrivileges=yes','ProtectSystem=strict','ProtectHome=read-only',
        'PrivateNetwork=yes','PrivateDevices=yes','CapabilityBoundingSet=','Restart=no',
        'KillMode=control-group','OOMPolicy=kill','RestrictSUIDSGID=yes','LimitFSIZE=2147483648',
        'TemporaryFileSystem=/work:size='+str(C['WORK'])+',noswap,nodev,nosuid,mode=0700,uid=1000,gid=1000']


def command(role,admission):
    assert admission==C['pin'](C['state'](role)/'admission.json',admission['sha256'])
    return ['/usr/bin/systemd-run','--quiet','--service-type=exec','--wait','--pipe',
        '--unit='+C['unit'](role),*['--property='+opt for opt in properties()],
        '--setenv=FOUNDATION_BUILD_ADMISSION_SHA256='+admission['sha256'],'--','/usr/bin/python3','-IB',
        str(C['CONTROL']/'build.py'),role]


def manager(role,row):
    unit=C['unit'](role)
    assert row.keys()==set(FIELDS)
    assert row['Id']==unit and row['ControlGroup']=='/system.slice/'+unit
    assert C['fixed'](row['InvocationID'],32) and int(row['MainPID'])>1 and row['ControlPID']=='0'
    assert (row['ActiveState'],row['LoadState'],row['SubState'],row['Job'])==('active','loaded','running','')
    assert row['NRestarts']=='0' and row['Result']=='success' and row['Restart']=='no'
    assert row['KillMode']=='control-group' and row['NoNewPrivileges']=='yes'
    assert row['AllowedCPUs']==C['MASK'] and row['TasksMax']=='160'
    assert row['MemoryMax']==str(C['RAM']) and row['MemorySwapMax']=='0'
    return row


def inert(role):
    p=I['props'](C['unit'](role),list(FIELDS))
    if p['LoadState']=='not-found' or p['ActiveState']=='activating' or p.get('Job'):return None
    return manager(role,p)


def actor(role,owner):
    assert manager(role,owner)==owner
    p=Path('/proc')/owner['MainPID']
    ticks=lambda:int((p/'stat').read_text().rsplit(') ',1)[1].split()[19])
    before=ticks()
    assert (p/'cgroup').read_text().strip()=='0::'+owner['ControlGroup']
    assert os.sched_getaffinity(int(p.name))==set(C['CPUS'])
    assert (p/'exe').resolve(strict=True)==Path('/usr/bin/python3').resolve(strict=True)
    assert (p/'cmdline').read_bytes()==b'\0'.join(v.encode() for v in
        ('/usr/bin/python3','-IB',str(HERE/'build.py'),role))+b'\0'
    uid=next(x.split()[1:] for x in (p/'status').read_text().splitlines() if x.startswith('Uid:'))
    assert uid==['1000']*4
    namespace=I['namespace'](p/'ns/mnt')
    assert namespace!=I['namespace']('/proc/1/ns/mnt')
    assert ticks()==before>0 and inert(role)==owner
    return dict(owner=owner,start_ticks=before,private_namespace=namespace)


def still_current(census,fit,role,new_owner):
    """No widening after the fit. The inert interpreter is the only additional unit."""
    names=set(fit['owners'])|set(fit['guards'])|set(fit['auxiliary'])|{C['unit'](role)}
    prefix=('horizon-','epoch','foundation-','qa-','archive-','jetstreamer-','checkpoint-foundation-','gent-foundation')
    running={r.split()[0] for r in I['run']('systemctl','list-units','--type=service',
        '--state=running,activating','--plain','--no-pager','--no-legend').splitlines() if r.startswith(prefix)}
    assert C['unit'](role) in running and running<=names
    owners=dict(census['owners'])
    controller,=census['checkpoint_227_controllers']
    owners[P['CTRL']]=dict(systemd=controller,process_start_ticks=fit['registered_controller_227']['process_start_ticks'])
    assert set(owners)==set(fit['owners'])
    for unit,entry in owners.items():
        s=entry['systemd']
        keys=['Id','InvocationID','MainPID','ControlGroup','ActiveState','AllowedCPUs','MemoryMax','MemorySwapMax']
        assert I['props'](unit,keys)=={k:s[k] for k in keys}
        assert int((Path('/proc')/s['MainPID']/'stat').read_text().rsplit(') ',1)[1].split()[19])==entry['process_start_ticks']
    for g in census['periodic_guards'].values():
        assert I['props'](g['timer'],['ActiveState','InvocationID','Unit'])==dict(
            ActiveState='active',InvocationID=g['timer_invocation_id'],Unit=g['unit'])
        assert C['PHYSICAL'].isdisjoint(P['mask'](I['props'](g['unit'],['AllowedCPUs'])['AllowedCPUs']))
    for tid in Path('/proc').glob('[0-9]*/task/[0-9]*'):
        try:
            mask=os.sched_getaffinity(int(tid.name))
            if len(mask)==128 or mask.isdisjoint(C['PHYSICAL']) or not (tid/'cmdline').read_bytes():continue
            assert tid.name==new_owner['MainPID'] and mask==set(C['CPUS'])
            assert (tid/'cgroup').read_text().strip()=='0::'+new_owner['ControlGroup']
        except (FileNotFoundError,ProcessLookupError):
            continue
    cap=census['capacity']
    mem=int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))*1024
    fs=os.statvfs(C['ROOT'])
    required=cap['required_remaining_memory_bytes']+C['RAM']+fit['held_and_auxiliary_ram_bytes']
    disk=cap['required_disk_bytes']+C['DISK']+fit['extra_266_disk']
    assert min(mem,cap['available_memory_bytes'])>=required
    assert min(fs.f_bavail*fs.f_frsize,cap['available_disk_bytes'])>=disk


def check_result(role,catalogue,files,proof,admission,permit,owner,values):
    rec=catalogue['roles'][role]
    assert C['scope'](files)==rec['source_manifest']
    assert proof['schema']=='foundation-e230-test-result-v1' and proof['policy']==C['POLICY']
    assert proof['role_contract']==rec and proof['role']==role and proof['unit']==owner['Id']==C['unit'](role)
    assert proof['invocation_id']==owner['InvocationID'] and proof['pid']==int(owner['MainPID'])
    assert proof['admission']==admission and proof['authorization']==permit
    assert proof['rustc']==C['RUST'] and proof['toolchain']==catalogue['toolchain']
    assert proof['materialized_files']==len(files)
    material={r['file']:r['sha256'] for r in files}|rec['overlay']
    assert len(material)==len(files)+1 and proof['materialized_tree']==C['digest'](C['encode'](material))
    assert C['fixed'](proof['test_executable_sha256']) and C['fixed'](proof['stderr_sha256'])
    assert type(proof['exit_code']) is int and proof['exit_code']==0 and 0<proof['elapsed_ns']<C['LIMIT']*10**9
    raw=proof['stdout'].encode()
    assert C['digest'](raw)==proof['stdout_sha256'] and proof['synthetic']==list(values(raw,role==ROLES[-1]))
    return raw


def accepted(role,control,*,finish=False):
    """Reconstruct authorization, child result and PID 1 success from actual immutable records."""
    binding,binding_ref,seal_ref=control
    folder=C['state'](role)
    ref,read=I['ref'],I['read']
    unit=C['unit'](role)
    assert I['closed'](unit)
    entry=ref(folder/'admission.json')
    a=read(entry)
    assert a['schema']=='foundation-e230-native-matrix-admission-v1' and a['binding']==binding_ref and a['seal']==seal_ref
    assert a['policy']==C['POLICY'] and a['unit']==unit and a['role']==role and a['boot']==P['BOOT']
    assert a['catalog']==binding['catalog']==C['EXPECTED_CATALOG'] and a['properties']==properties()
    assert a['source_revision']==C['REVS'][role] and a['native_release']==P['RELEASE']
    census=read(a['census'])
    report=P['report'](a['report']['completion'],read)
    assert report==a['report']
    P['reconcile'](census,a['fit'],report)
    permit=ref(folder/'start.json')
    v=read(permit)
    assert v['unit']==unit and v['admission']==entry and v['argv']==command(role,entry)
    assert v['private_namespace']['inode']>0 and v['start_ticks']>0
    assert a['created']<=v['authorized']
    for when in (a['created'],v['authorized']):P['fresh'](census,report,when)
    owner=manager(role,v['owner'])
    transcript=ref(folder/'output.json')
    result=read(transcript,limit=MAX_OUTPUT)
    catalogue=C['manifest'](lambda p:read(ref(p)))
    files=read(ref(HERE/(a['source_revision']+'.json')))
    raw=check_result(role,catalogue,files,result,entry,permit,owner,
        runpy.run_path(str(HERE/'native_review.py'))['values'])
    exit_ref=ref(folder/'exit.json')
    status=read(exit_ref)
    assert status['unit']==unit and status['exit']==0 and status['admission']==entry
    assert status['output']==transcript and status['stderr']==ref(folder/'stderr.log')
    iid=owner['InvocationID']
    cursor=I['success'](unit,iid,a['boot'])
    exited=int(cursor['__REALTIME_TIMESTAMP'])/1e6
    assert v['authorized']<=exited<=report['deadline'] and I['closed'](unit)
    assert cursor['__CURSOR']
    drain=dict(unit=unit,boot=a['boot'],invocation_id=iid,admission=entry,start=permit,
        pid1_success_cursor=cursor['__CURSOR'],exit=exit_ref,finished=exited,
        physical_drain=True,private_tmpfs_inside_dead_unit=True,policy=C['POLICY'])
    def record(name,value):
        file=folder/name
        if finish:return once(file,value)
        f=ref(file)
        assert read(f)==value
        return f
    closed=record('verified-drain.json',drain)
    acceptance=dict(schema='foundation-e230-native-role-accepted-v1',unit=unit,role=role,
        invocation_id=iid,operator=binding['operator_revision'],role_contract=result['role_contract'],
        test_executable_sha256=result['test_executable_sha256'],transcript=transcript,
        source_revision=a['source_revision'],accepted_tests=result['role_contract']['tests'],
        tests_passed=True,synthetic=result['synthetic'],drain=closed,policy=C['POLICY'])
    return record('accepted.json',acceptance),raw,iid


def prerequisites(role,control):
    before=ROLES[:ROLES.index(role)]
    return {k:accepted(k,control)[0] for k in before}


def pending(role,control,report_ref):
    assert not os.path.lexists(C['state'](role))
    assert not any(os.path.lexists(C['state'](r)) for r in ROLES[ROLES.index(role)+1:])
    assert not os.path.lexists(C['ROOT']/'comparison.json')
    previous=prerequisites(role,control)
    I['absent_units']([C['unit'](role)])
    report=P['report'](report_ref,I['read'])
    C['window'](report['deadline'],time.time())
    verified=P['checked_controls'](I)
    assert I['ref'](verified[1]['roster']['path'])==verified[1]['roster']
    C['tools'](C['manifest'](lambda p:I['read'](I['ref'](p))))
    C['window'](report['deadline'],time.time())
    return previous,report,verified


def execute(role,ref,control):
    previous,report,verified=pending(role,control,ref)
    folder=C['state'](role)
    roster=verified[1]['roster']
    scratch=V/('horizon262-foundation-roster-'+C['SERIES']+'-'+role+'-'+str(time.time_ns()))
    assert not os.path.lexists(scratch)
    native=json.loads(I['run'](roster['path'],scratch,'--active-census-ready-226',timeout=120))
    assert native==C['pin'](scratch/'roster.json',native['sha256'])
    census=I['read'](native)
    with lease():
        assert C['envelope'](HERE,I,owner=True)==control and previous==prerequisites(role,control)
        I['absent_units']([C['unit'](role)])
        fit=P['live'](I,census,report,verified)
        I['mkdir'](folder,mode=0o755)
        unit=C['unit'](role)
        admission=dict(schema='foundation-e230-native-matrix-admission-v1',role=role,unit=unit,
            binding=control[1],seal=control[2],catalog=C['EXPECTED_CATALOG'],source_revision=C['REVS'][role],
            native_release=P['RELEASE'],census=native,fit=fit,report=report,policy=C['POLICY'],
            properties=properties(),prior=previous,boot=P['BOOT'],created=time.time())
        P['fresh'](census,report,admission['created'])
        # Only the root actor can write here. The unit reads the admission and waits for the second receipt.
        entry=I['save'](folder/'admission.json',admission,0o440,1000)
        argv=command(role,entry)
        process=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        try:
            holder=I['until'](lambda:inert(role),20)
            checked=actor(role,holder)
            still_current(census,fit,role,holder)
            assert actor(role,holder)==checked and I['read'](native)==census
            assert P['report'](ref,I['read'])==report
            now=time.time()
            P['fresh'](census,report,now)
            I['save'](folder/'start.json',dict(checked,admission=entry,unit=unit,authorized=now,argv=argv),0o440,1000)
        except BaseException:
            # Without the permit the child has a bounded inert wait and cannot start Cargo.
            out,err=process.communicate(timeout=C['LIMIT']+120)
            save(folder/'startup-failure.json',dict(unit=unit,admission=entry,exit=process.returncode,
                stdout=save(folder/'failed-stdout.log',out),stderr=save(folder/'failed-stderr.log',err)))
            raise
    print(json.dumps(dict(unit=unit,invocation=holder['InvocationID'],admission=entry)),flush=True)
    out,err=process.communicate(timeout=C['LIMIT']+120)
    assert len(out)<=MAX_OUTPUT and len(err)<=MAX_OUTPUT
    output=save(folder/'output.json',out)
    exit_row=save(folder/'exit.json',dict(unit=unit,exit=process.returncode,admission=entry,
        output=output,stderr=save(folder/'stderr.log',err)))
    assert process.returncode==0,exit_row
    with lease():
        assert C['envelope'](HERE,I,owner=True)==control
        return accepted(role,control,finish=True)[0]


def compare(control):
    results={role:accepted(role,control) for role in ROLES}
    assert len({record[2] for record in results.values()})==3
    for i,r in enumerate(ROLES):
        a=I['read'](I['ref'](C['state'](r)/'admission.json'))
        assert a['prior']=={k:results[k][0] for k in ROLES[:i]}
    comparison=runpy.run_path(str(HERE/'native_review.py'))['compare']({r:record[1] for r,record in results.items()})
    return once(C['ROOT']/'comparison.json',dict(schema='foundation-e230-matrix-comparison-v1',
        binding=control[1],catalog=C['EXPECTED_CATALOG'],acceptances={r:x[0] for r,x in results.items()},
        comparison=comparison,policy=C['POLICY']))


def main():
    assert os.getuid()==os.geteuid()==0 and HERE==C['CONTROL']
    args=argparse.ArgumentParser()
    mode=args.add_subparsers(dest='action',required=True)
    for name in ('check','run'):
        sub=mode.add_parser(name)
        sub.add_argument('role',choices=ROLES)
        sub.add_argument('completion')
        sub.add_argument('sha')
    mode.add_parser('finish').add_argument('role',choices=ROLES)
    mode.add_parser('compare')
    x=args.parse_args()
    control=C['envelope'](HERE,I,owner=True)
    if x.action in ('check','run'):
        reference=C['pin'](x.completion,x.sha)
        if x.action=='check':
            prior,cut,_=pending(x.role,control,reference)
            result=dict(prior=prior,report=cut,compiler_started=False,census_started=False)
        else:result=execute(x.role,reference,control)
    else:
        with lease():
            if x.action=='compare':result=compare(control)
            else:
                prerequisites(x.role,control)
                result=accepted(x.role,control,finish=True)[0]
    print(json.dumps(result,sort_keys=True))


if __name__=='__main__':main()
