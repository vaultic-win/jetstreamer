"""Admit one E212 reader comparison or authenticated qualification under a fresh V5b fit and verify its exact exit and artifacts."""
from contextlib import contextmanager
from pathlib import Path
import argparse
import fcntl
import json
import os
import runpy
import subprocess
import time

HERE = Path(__file__).resolve().parent
H = runpy.run_path(str(HERE/'runtime.py'))
P = runpy.run_path(str(HERE/'fit.py'))
C = P['C']
E = H['C']
I = runpy.run_path(str(H['member']('operator_io.py')))
A = runpy.run_path(str(HERE/'actor.py'))
read, ref, put = H['bound'], H['reference'], H['put']
FIELDS=('Id','ActiveState','MainPID','ControlPID','InvocationID','ControlGroup','AllowedCPUs','MemoryMax',
        'MemorySwapMax','TasksMax','NRestarts','Restart','KillMode','NoNewPrivileges','LoadState','SubState','Job','Result')


@contextmanager
def lease():
    with C['LOCK'].open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield


def properties():
    return ['AllowedCPUs='+C['MASK'],'CPUAffinity=20 21','MemoryMax='+str(C['RAM']),
        'MemorySwapMax=0','TasksMax=96','RuntimeMaxSec='+str(C['LIMIT']),
        'UMask=0077','NoNewPrivileges=yes','ProtectSystem=strict','ProtectHome=read-only',
        'PrivateNetwork=yes','PrivateDevices=yes','CapabilityBoundingSet=CAP_DAC_READ_SEARCH CAP_SYS_PTRACE',
        'Restart=no','KillMode=control-group','OOMPolicy=kill','RestrictSUIDSGID=yes','LimitFSIZE=33554432',
        'TemporaryFileSystem=/tmp:size='+str(C['RAM'])+',noswap,nodev,nosuid,mode=1777',
        'ReadWritePaths='+str(HERE/'output')]


def command(mode, admission):
    assert HERE==C['CONTROL']==E['KITS'][mode]
    assert admission==C['pin'](HERE/'admission.json',admission['sha256'])
    return ['/usr/bin/systemd-run','--quiet','--service-type=exec','--wait','--pipe',
        '--unit='+C['unit'](mode),*['--property='+opt for opt in properties()],
        '--setenv=FOUNDATION_BUILD_ADMISSION_SHA256='+admission['sha256'],'--','/usr/bin/python3','-IB',
        str(HERE/'actor.py')]


def manager(role,row):
    unit=C['unit'](role)
    assert row.keys()==set(FIELDS)
    assert row['Id']==unit and row['ControlGroup']=='/system.slice/'+unit
    assert C['fixed'](row['InvocationID'],32) and int(row['MainPID'])>1 and row['ControlPID']=='0'
    assert (row['ActiveState'],row['LoadState'],row['SubState'],row['Job'])==('active','loaded','running','')
    assert row['NRestarts']=='0' and row['Result']=='success' and row['Restart']=='no'
    assert row['KillMode']=='control-group' and row['NoNewPrivileges']=='yes'
    assert row['AllowedCPUs']==C['MASK'] and row['TasksMax']=='96'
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
        ('/usr/bin/python3','-IB',str(HERE/'actor.py')))+b'\0'
    uid=next(x.split()[1:] for x in (p/'status').read_text().splitlines() if x.startswith('Uid:'))
    assert uid==['0']*4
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


def no_startups():
    for name in ('foundation231-99958116-retained-startup-dec13-v1.scope',
                 'foundation231-99958116-retained-startup-width-dec13-v1.scope',
                 'foundation231-99958116-retained-startup-width-dec13-v2.scope',
                 'foundation229-99001853-retained-disk-startup-v1.scope'):
        p=I['props'](name,['ActiveState','Job','ControlGroup'])
        assert p['ActiveState'] in ('inactive','failed') and not p['Job'] and not p['ControlGroup']


def unused(unit):
    I['absent_units']([unit])
    expected=set(H['MEMBERS'])|{'sources.json','SHA256SUMS','deployment-seal-receipt.json','output'}
    assert {p.name for p in HERE.iterdir()}==expected
    out=HERE/'output'
    assert out.resolve(strict=True)==out and out.stat().st_uid==0 and not list(out.iterdir())
    assert out.stat().st_mode & 0o7777==0o700


def pending(plan_sha):
    assert HERE in E['KITS'].values()
    spec=H['sealed'](HERE,plan_sha)
    assert spec['ram']==C['RAM'] and spec['disk']==C['DISK'] and spec['seconds']==C['LIMIT']
    assert spec['cpus']==C['CPUS'] and ref(H['SEALER'])==C['pin'](H['SEALER'],H['SEALER_SHA'])
    unused(spec['unit'])
    evidence=P['report'](spec['report'],I['read'])
    C['window'](evidence['deadline'],time.time())
    published=H['publication'](spec,True)
    H['prior'](spec,True)
    verified=P['checked_controls'](I)
    roster=verified[1]['roster']
    assert I['ref'](roster['path'])==roster
    A['recheck'](spec)
    C['window'](evidence['deadline'],time.time())
    return spec,published,evidence,verified


def candidate(spec,plan_sha,published,report,binding,census,fit):
    entry=dict(schema='foundation-e212-reader-policy-offline-admission-v2',mode=spec['mode'],
        unit=spec['unit'],source=ref(HERE/'sources.json'),actor=ref(HERE/'actor.py'),deployment_plan_sha=plan_sha,
        seal=ref(HERE/'deployment-seal-receipt.json'),report=spec['report'],evidence=report,rpc=E['RPC'],
        properties=properties(),native_release=P['RELEASE'],boot=P['BOOT'],published=published,
        census=binding,fit=fit,created=time.time(),headers=spec['headers'],original_failure=E['FAILURES'],
        alternate=spec['alternate'],prior_diagnostic=E['DIAGNOSTIC'],prior_comparison=E['PINS'],failed_build_v1=E['FAILED_BUILD_V1'],
        compiler_acceptance=spec['compiler_acceptance'],gcs=spec['gcs'],
        duration_seconds=spec['seconds'],ram_bytes=spec['ram'],persistent_bytes=spec['disk'],
        private_tmpfs_in_memory=True,source_qualified=False,publication_authorized=False,replay_admitted=False)
    P['fresh'](census,report,entry['created'])
    return put(HERE/'admission.json',entry)


def authorize(spec,plan_sha,published,report,binding,census,fit,admission,argv):
    mode=spec['mode']
    owner=I['until'](lambda:inert(mode),15)
    current=actor(mode,owner)
    still_current(census,fit,mode,owner)
    no_startups()
    assert H['sealed'](HERE,plan_sha)==spec and H['publication'](spec)==published
    H['prior'](spec,True)
    assert I['read'](binding)==census and P['report'](spec['report'],I['read'])==report
    P['confirm'](I,census,report,fit)
    assert actor(mode,owner)==current
    now=time.time()
    P['fresh'](census,report,now)
    launch=put(HERE/'launch.json',dict(current,unit=spec['unit'],admission=admission,authorized=now,argv=argv))
    # A separate empty marker lets the child open only a fully written, synced launch record.
    put(HERE/'launch.ready',b'')
    return launch


def finish(plan_sha,exit_ref):
    spec=H['sealed'](HERE,plan_sha)
    mode,unit=spec['mode'],spec['unit']
    assert I['closed'](unit) and exit_ref==ref(HERE/'exit.json')
    exited=read(exit_ref)
    assert exited['unit']==unit and exited['exit']==0
    assert exited['stdout']==ref(HERE/'stdout.log') and exited['stderr']==ref(HERE/'stderr.log')
    launch_ref=ref(HERE/'launch.json')
    launch=read(launch_ref)
    admission=ref(HERE/'admission.json')
    a=read(admission)
    assert a['unit']==unit==launch['unit'] and a['deployment_plan_sha']==plan_sha
    assert a['native_release']==P['RELEASE'] and a['boot']==P['BOOT'] and a['properties']==properties()
    assert a['source']==ref(HERE/'sources.json') and a['actor']==ref(HERE/'actor.py')
    assert a['report']==spec['report'] and a['rpc']==E['RPC'] and a['publication_authorized'] is False
    assert a['headers']==spec['headers'] and a['original_failure']==E['FAILURES']
    assert a['alternate']==spec['alternate'] and a['prior_diagnostic']==E['DIAGNOSTIC']
    assert a['schema']=='foundation-e212-reader-policy-offline-admission-v2'
    assert a['failed_build_v1']==spec['failed_build_v1']==E['FAILED_BUILD_V1']
    assert a['mode']==mode and a['prior_comparison']==E['PINS']
    assert a['compiler_acceptance']==spec['compiler_acceptance'] and a['gcs']==spec['gcs']
    assert launch['admission']==exited['admission']==admission and launch['argv']==command(mode,admission)
    assert exited['launch']==launch_ref and launch['start_ticks']>0 and launch['private_namespace']['inode']>0
    owner=manager(mode,launch['owner'])
    iid=owner['InvocationID']
    assert iid!=E['FAIL']['IID']
    proof=I['success'](unit,iid,a['boot'])
    cursor=proof['__CURSOR']
    when=int(proof['__REALTIME_TIMESTAMP'])/1e6
    assert cursor.startswith('s=') and a['created']<=launch['authorized']<=when<=a['evidence']['deadline']
    census=I['read'](a['census'])
    report=P['report'](spec['report'],I['read'])
    assert report==a['evidence']
    for timestamp in [a['created'],launch['authorized']]:
        P['fresh'](census,report,timestamp)
    P['confirm'](I,census,report,a['fit'],saved=True)
    H['prior'](spec,True)
    A['recheck'](spec)
    build_ref=ref(HERE/'output/build.json')
    result=read(build_ref)
    artifacts=A['inspect_output'](spec,result['command_results'])
    assert result==A['result_record'](spec,result['command_results'],artifacts,admission,iid,launch_ref)
    assert H['publication'](spec)==a['published'] and I['closed'](unit)
    namespace_drained=I['no_consumers'](HERE/'output',HERE/'private-tmpfs',launch['private_namespace'])
    assert namespace_drained==E['EMPTY']
    if mode=='qualify':
        E['authenticate'](Path(spec['tree']),spec['gcs'])
    drain=put(HERE/'verified-drain.json',dict(unit=unit,boot=a['boot'],invocation_id=iid,exit=exit_ref,
        launch=launch_ref,build=build_ref,pid1_success=cursor,finished=when,physically_drained=True,namespace_drained=namespace_drained,
        publication_authorized=False))
    accepted=dict(result,build=build_ref,launch=launch_ref,verified_drain=drain,
                  pid1_success=cursor,physically_drained=True)
    E['accepted_build'](accepted,spec)
    return put(HERE/'accepted-build.json',accepted)


def execute(plan_sha):
    spec,published,evidence,verified=pending(plan_sha)
    mode,unit=spec['mode'],spec['unit']
    roster=verified[1]['roster']
    folder=C['V']/('horizon262-foundation-roster-212-source-policy-v2-'+mode+'-'+str(time.time_ns()))
    assert not os.path.lexists(folder)
    binding=json.loads(I['run'](roster['path'],folder,'--active-census-ready-226',timeout=120))
    assert binding==C['pin'](folder/'roster.json',binding['sha256'])
    census=I['read'](binding)
    with lease():
        unused(unit)
        no_startups()
        assert H['sealed'](HERE,plan_sha)==spec and H['publication'](spec)==published
        H['prior'](spec,True)
        fit=P['live'](I,census,evidence,verified)
        admission=candidate(spec,plan_sha,published,evidence,binding,census,fit)
        argv=command(mode,admission)
        process=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        try:
            launch=authorize(spec,plan_sha,published,evidence,binding,census,fit,admission,argv)
        except BaseException:
            # Without the marker the bounded inert process cannot execute a command.
            out,err=process.communicate(timeout=C['LIMIT']+60)
            put(HERE/'startup-failure.json',dict(unit=unit,admission=admission,exit=process.returncode,
                stdout=put(HERE/'failed-stdout.log',out),stderr=put(HERE/'failed-stderr.log',err)))
            raise
    print(json.dumps(dict(launch=launch,unit=unit,admission=admission)),flush=True)
    out,err=process.communicate(timeout=C['LIMIT']+60)
    exit_ref=put(HERE/'exit.json',dict(unit=unit,exit=process.returncode,launch=launch,admission=admission,
        stdout=put(HERE/'stdout.log',out),stderr=put(HERE/'stderr.log',err)))
    I['until'](lambda:I['closed'](unit),20)
    assert process.returncode==0,exit_ref
    with lease():
        return finish(plan_sha,exit_ref)


def main():
    assert __debug__ and os.getuid()==os.geteuid()==0
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--deployment-plan-sha',required=True)
    parser.add_argument('--collect-exit-sha',help='Collect an existing exit record without launching a service')
    args=parser.parse_args()
    plan=C['fixed'](args.deployment_plan_sha)
    if args.collect_exit_sha:
        exit_ref=C['pin'](HERE/'exit.json',args.collect_exit_sha)
        with lease():
            accepted=finish(plan,exit_ref)
    else:
        accepted=execute(plan)
    result=read(accepted)
    print(json.dumps(dict(acceptance=accepted,proposal=result['proposal'],artifact=result['artifact'],
        source_qualified=result['source_qualified'],replay_admitted=False,publication_authorized=False)))


if __name__=='__main__':
    main()
