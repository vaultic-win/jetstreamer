"""One stock diagnostic worker per explicit invocation. No publication or replay operations."""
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
BASE=C['ACTIVE']
T=C['T']
E=runpy.run_path(str(BASE/'evidence.py'))
P=runpy.run_path(str(C['PREVIOUS']/'fit.py'))
I=runpy.run_path(str((BASE if C['DEPLOYED'] else HERE.with_name('epoch231_99958116_launcher_v4'))/'operator_io.py'))
assert C['ROOT']!=P['C']['ROOT']
for key in ('MASK','PHYSICAL','CPUS','RAM','DISK','CUSTODY'):
    assert P['C'][key]==C[key]
P['C'].update(ROOT=C['ROOT'],LIMIT=C['LIMIT'],window=C['window'])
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
        'MemoryMax='+str(C['SERVICE_RAM']),'MemorySwapMax=0','TasksMax=160','RuntimeMaxSec='+str(C['LIMIT']),
        'UMask=0077','NoNewPrivileges=yes','ProtectSystem=strict','ProtectHome=read-only',
        'PrivateNetwork=yes','PrivateDevices=yes','CapabilityBoundingSet=','Restart=no',
        'KillMode=control-group','OOMPolicy=kill','RestrictSUIDSGID=yes','LimitFSIZE=2147483648',
        'TemporaryFileSystem=/work:size='+str(C['WORK'])+',noswap,nodev,nosuid,mode=0700,uid=1000,gid=1000',T['TMPFS']]


def command(role,admission):
    assert admission==C['pin'](C['state'](role)/'admission.json',admission['sha256'])
    return ['/usr/bin/systemd-run','--quiet','--service-type=exec','--wait','--pipe',
        '--unit='+C['unit'](role),*['--property='+opt for opt in properties()],
        '--setenv=FOUNDATION_BUILD_ADMISSION_SHA256='+admission['sha256'],'--','/usr/bin/python3','-IB',
        str(C['CONTROL']/'build.py'),role]


def runtime(unit,run):
    """Get the exact unsigned microsecond value, independent of localized time text."""
    assert unit==C['unit']('worker')
    escaped=''.join(c if c.isalnum() else '_'+format(ord(c),'02x') for c in unit)
    row=run('/usr/bin/busctl','--system','get-property','org.freedesktop.systemd1',
        '/org/freedesktop/systemd1/unit/'+escaped,'org.freedesktop.systemd1.Service','RuntimeMaxUSec')
    assert row=='t '+str(C['LIMIT']*1_000_000)
    return C['LIMIT']*1_000_000


def manager(role,row):
    unit=C['unit'](role)
    assert row.keys()==set(FIELDS)
    assert row['Id']==unit and row['ControlGroup']=='/system.slice/'+unit
    assert C['fixed'](row['InvocationID'],32) and int(row['MainPID'])>1 and row['ControlPID']=='0'
    assert (row['ActiveState'],row['LoadState'],row['SubState'],row['Job'])==('active','loaded','running','')
    assert row['NRestarts']=='0' and row['Result']=='success' and row['Restart']=='no'
    assert row['KillMode']=='control-group' and row['NoNewPrivileges']=='yes'
    assert row['AllowedCPUs']==C['MASK'] and row['TasksMax']=='160'
    assert row['MemoryMax']==str(C['SERVICE_RAM']) and row['MemorySwapMax']=='0'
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
    outer=T['host']()
    tmp=T['mount'](owner['MainPID'],empty=True)
    assert T['private'](tmp,namespace,outer) and ticks()==before and inert(role)==owner
    return dict(owner=owner,start_ticks=before,private_namespace=namespace,trace_mount=tmp,host_directory=outer)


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


def check_result(role,catalogue,files,proof,admission,permit,owner,values,data):
    rec=catalogue['roles'][role]
    assert C['scope'](files)==rec['source_manifest']
    assert proof['schema']=='foundation-e230-stock-worker-result-v3' and proof['policy']==C['POLICY']
    assert proof['role_contract']==rec and proof['role']==role and proof['unit']==owner['Id']==C['unit'](role)
    assert proof['invocation_id']==owner['InvocationID'] and proof['pid']==int(owner['MainPID'])
    assert proof['admission']==admission and proof['authorization']==permit
    assert proof['rustc']==C['RUST'] and proof['toolchain']==catalogue['toolchain']
    assert proof['materialized_files']==len(files)==175
    material={r['file']:r['sha256'] for r in files}
    assert proof['materialized_tree']==C['digest'](C['encode'](material))
    assert proof['test_tree']==C['digest'](C['encode'](material|rec['test_only']))
    assert 0<proof['elapsed_ns']<C['LIMIT']*10**9
    assert 0<len(data)<=C['MAX_WORKER'] and data.startswith(b'\x7fELF')
    assert C['BACKEND'].encode() in data and C['digest'](data)!=C['OLD_WORKER']
    saved=proof['retained_identity']
    assert proof['retained']==C['pin'](Path('/work/retained')/C['WORKER'],C['digest'](data))
    assert saved['size']==len(data) and (saved['uid'],saved['gid'],saved['mode'])==(1000,1000,0o500)
    assert min(saved[k] for k in ('device','inode','mtime_ns','ctime_ns'))>0
    records=proof['commands']
    assert [x['argv'] for x in records]==rec['argv']
    for i,row in enumerate(records):
        assert type(row['exit_code']) is int and row['exit_code']==0
        assert C['fixed'](row['stderr_sha256'])
        log=row['stdout']
        assert len(log.encode())<=65536 and C['digest'](log.encode())==row['stdout_sha256']
        if i==0:assert not log
        elif i==len(records)-2:assert list(values(log.encode(),False))==E['SYNT']
        else:
            selector=C['STDIO'] if i==len(records)-1 else C['UNIT_TESTS'][i-1]
            lines=log.splitlines()
            assert [t for t in lines if t.startswith('test ') and not t.startswith('test result:')]==['test '+selector+' ... ok']
            summary,=[t for t in lines if t.startswith('test result:')]
            assert summary.startswith('test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; ')
    return C['digest'](data)


def split(raw):
    header,separator,data=raw.partition(b'\n')
    assert separator and 0<len(header)<MAX_OUTPUT and 0<len(data)<=C['MAX_WORKER']
    result=json.loads(header)
    assert header==json.dumps(result,sort_keys=True).encode()
    assert C['digest'](data)==result['retained']['sha256']
    return header,data


def retain(folder,binary,finish):
    dest=folder/'retained'
    plan=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(dest),
              members=[dict(name=C['WORKER'],source=binary['path'],sha256=binary['sha256'],mode='0555')])
    path=folder/'handback-plan.json'
    r=once(path,plan) if finish else I['ref'](path)
    assert I['read'](r)==plan
    sealer=C['SEALER']
    assert I['ref'](sealer)==C['pin'](sealer,C['SEALER_HASH'])
    if finish and not os.path.lexists(dest):
        subprocess.run([sealer,path,'--plan-sha256',r['sha256'],'--self-sha256',C['SEALER_HASH']],check=True)
    seal=I['ref'](dest/'deployment-seal-receipt.json')
    actual=I['read'](seal)
    assert actual['schema']=='jetstreamer-sealed-deployment-receipt-v1'
    assert actual['sealer_sha256']==C['SEALER_HASH'] and actual['plan_sha256']==r['sha256']
    assert actual['destination']==str(dest)
    assert all(actual[k] is False for k in ('replay_launch_authorized','publication_authorized','remote_mutations','r2_mutations'))
    assert {p.name for p in dest.iterdir()}=={C['WORKER'],'deployment-seal-receipt.json','SHA256SUMS'}
    member,=actual['members']
    artifact=I['ref'](dest/C['WORKER'])
    ident=I['identity'](artifact['path'])
    assert (member['name'],member['mode'],member['sha256'])==(C['WORKER'],'0555',binary['sha256'])
    assert artifact['sha256']==binary['sha256'] and member['bytes']==ident['size']
    assert (ident['uid'],ident['gid'],ident['mode'])==(0,0,0o555)
    return dict(binary=artifact,identity=ident,seal=seal,plan=r)


def accepted(role,control,*,finish=False):
    """Reconstruct authorization, child result and PID 1 success from actual immutable records."""
    binding,binding_ref,seal_ref=control
    assert binding['evidence']==E['actual'](I['read'])
    folder=C['state'](role)
    ref,read=I['ref'],I['read']
    unit=C['unit'](role)
    assert I['closed'](unit)
    entry=ref(folder/'admission.json')
    a=read(entry)
    assert a['schema']=='foundation-e230-stock-worker-admission-v3' and a['binding']==binding_ref and a['seal']==seal_ref
    assert a['clock']==C['before'](I)
    assert a['prior']==E['CONTEXT']
    assert a['policy']==C['POLICY'] and a['unit']==unit and a['role']==role and a['boot']==P['BOOT']
    assert a['catalog']==binding['catalog']==C['EXPECTED_CATALOG'] and a['properties']==properties()
    assert a['source_revision']==C['REVS'][role] and a['native_release']==P['RELEASE']
    census=read(a['census'])
    report=P['report'](a['report']['completion'],read)
    assert report==a['report']
    P['confirm'](I,census,report,a['fit'],saved=True)
    permit=ref(folder/'start.json')
    v=read(permit)
    assert v['unit']==unit and v['admission']==entry and v['argv']==command(role,entry)
    assert v['private_namespace']['inode']>0 and v['start_ticks']>0
    assert v['runtime_max_usec']==C['LIMIT']*1_000_000
    assert a['created']<=v['authorized']
    for when in (a['created'],v['authorized']):P['fresh'](census,report,when)
    owner=manager(role,v['owner'])
    transcript=ref(folder/'output.json')
    result=read(transcript,limit=MAX_OUTPUT)
    catalogue=C['manifest'](lambda p:read(ref(p)))
    files=read(ref(BASE/(a['source_revision']+'.json')))
    binary=ref(folder/'candidate.bin')
    ident=I['identity'](binary['path'])
    assert (ident['uid'],ident['gid'],ident['mode'])==(0,0,0o400) and 0<ident['size']<=C['MAX_WORKER']
    data=Path(binary['path']).read_bytes()
    assert ref(binary['path'])==binary and I['identity'](binary['path'])==ident
    artifact_sha=check_result(role,catalogue,files,result,entry,permit,owner,
        runpy.run_path(str(BASE/'native_review.py'))['values'],data)
    assert artifact_sha==binary['sha256']
    assert a['clock']==binding['prerequisites'] and v['host_directory']==a['host_directory']==T['host']()
    review=runpy.run_path(str(BASE/'native_review.py'))
    values=review['values'](result['commands'][14]['stdout'].encode(),False)
    proof=T['validate'](result['trace'],v,(BASE/'signed-review.json').read_bytes(),review['T'],values)
    assert proof['synthetic_store']==E['SYNT']
    exit_ref=ref(folder/'exit.json')
    status=read(exit_ref)
    assert status['unit']==unit and status['exit']==0 and status['admission']==entry
    assert status['binary']==binary and status['output']==transcript and status['stderr']==ref(folder/'stderr.log')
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
    assert not (Path('/proc')/owner['MainPID']).exists() and I['closed'](unit)
    empty=I['no_consumers'](T['ROOT'],T['TRACE'],v['private_namespace'])
    assert T['host']()==v['host_directory']
    drain.update(private_trace_unmounted=True,namespace_scan=empty,trace_mount=v['trace_mount'])
    closed=record('verified-drain.json',drain)
    retained=retain(folder,binary,finish)
    acceptance=dict(schema='foundation-e230-stock-worker-accepted-v3',unit=unit,role=role,
        invocation_id=iid,operator=binding['operator_revision'],role_contract=result['role_contract'],
        transcript=transcript,source_revision=a['source_revision'],artifact=retained,
        accepted_tests=result['role_contract']['tests'],tests_passed=True,drain=closed,policy=C['POLICY'],clock=a['clock'],
        evidence=E['CONTEXT'],backend=C['BACKEND'],parent_qualified=False,
        synthetic_trace=proof,previous_failure=binding['prerequisites']['failure'],original=binding['original'],
        tests_executed_by_unit=unit)
    return record('accepted.json',acceptance)


def prerequisites(role,control):
    before=ROLES[:ROLES.index(role)]
    assert not before and control[0]['evidence']==E['actual'](I['read'])
    return E['CONTEXT']


def pending(role,control,report_ref):
    assert not os.path.lexists(C['state'](role))
    assert not any(os.path.lexists(C['state'](r)) for r in ROLES[ROLES.index(role)+1:])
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
    clock=C['before'](I)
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
        admission=dict(schema='foundation-e230-stock-worker-admission-v3',role=role,unit=unit,
            binding=control[1],seal=control[2],catalog=C['EXPECTED_CATALOG'],source_revision=C['REVS'][role],
            native_release=P['RELEASE'],census=native,fit=fit,report=report,policy=C['POLICY'],
            properties=properties(),clock=clock,host_directory=T['host'](),prior=previous,boot=P['BOOT'],created=time.time())
        P['fresh'](census,report,admission['created'])
        # Only the root actor can write here. The unit reads the admission and waits for the second receipt.
        entry=I['save'](folder/'admission.json',admission,0o440,1000)
        argv=command(role,entry)
        process=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        try:
            holder=I['until'](lambda:inert(role),20)
            checked=actor(role,holder)
            checked['runtime_max_usec']=runtime(unit,I['run'])
            still_current(census,fit,role,holder)
            assert actor(role,holder)|dict(runtime_max_usec=runtime(unit,I['run']))==checked and I['read'](native)==census
            assert P['report'](ref,I['read'])==report
            assert T['host']()==checked['host_directory']==admission['host_directory']
            assert C['F']['closed'](I)==clock['failure']
            assert T['mount'](holder['MainPID'],empty=True)==checked['trace_mount']
            P['confirm'](I,census,report,fit)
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
    assert len(out)<=MAX_OUTPUT+C['MAX_WORKER'] and len(err)<=MAX_OUTPUT
    if process.returncode!=0:
        detail=save(folder/'failure.json',dict(unit=unit,exit=process.returncode,admission=entry,
            stdout=save(folder/'failed-stdout.log',out),stderr=save(folder/'failed-stderr.log',err)))
        raise RuntimeError(str(detail))
    header,data=split(out)
    binary=save(folder/'candidate.bin',data)
    output=save(folder/'output.json',header)
    exit_row=save(folder/'exit.json',dict(unit=unit,exit=process.returncode,admission=entry,
        output=output,binary=binary,stderr=save(folder/'stderr.log',err)))
    assert process.returncode==0,exit_row
    with lease():
        assert C['envelope'](HERE,I,owner=True)==control
        return accepted(role,control,finish=True)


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
    x=args.parse_args()
    C['before'](I)
    control=C['envelope'](HERE,I,owner=True)
    if x.action in ('check','run'):
        reference=C['pin'](x.completion,x.sha)
        if x.action=='check':
            prior,cut,_=pending(x.role,control,reference)
            result=dict(prior=prior,report=cut,compiler_started=False,census_started=False)
        else:result=execute(x.role,reference,control)
    else:
        with lease():
            prerequisites(x.role,control)
            result=accepted(x.role,control,finish=True)
    print(json.dumps(result,sort_keys=True))


if __name__=='__main__':main()
