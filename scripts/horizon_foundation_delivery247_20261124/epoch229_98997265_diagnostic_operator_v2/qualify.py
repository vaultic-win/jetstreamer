"""One exact native A+B admission and collection; no automatic retry."""
from contextlib import contextmanager
from pathlib import Path
import argparse,fcntl,json,os,re,runpy,stat,subprocess,time
HERE=Path(__file__).resolve().parent
H=runpy.run_path(str(HERE/'runtime.py'));C=H['C'];F=H['F'];E=H['E']
P=runpy.run_path(str(HERE/'fit.py'))
I=runpy.run_path(str(H['member']('operator_io.py')))
CHAIN=runpy.run_path(str(HERE/'chain.py'))
LEDGER=runpy.run_path(str(HERE/'ledger.py'))
PRIOR=runpy.run_path(str(HERE/'prior_failure.py'))
read,ref,put=H['read'],H['ref'],H['put']
FIXED=dict(Id=C['unit']('capture'),ActiveState='active',ControlPID='0',ControlGroup='/system.slice/'+C['unit']('capture'),
    AllowedCPUs='0-1',MemoryMax=str(512<<20),MemorySwapMax='0',TasksMax='96',NRestarts='0',Restart='no',KillMode='control-group',
    NoNewPrivileges='yes',LoadState='loaded',SubState='running',Job='',Result='success',Type='exec',UMask='0077',
    ProtectSystem='strict',ProtectHome='read-only',PrivateDevices='yes',PrivateNetwork='no',PrivateMounts='yes',
    OOMPolicy='kill',RestrictSUIDSGID='yes',LimitFSIZE=str(64<<20),ReadWritePaths=str(C['CONTROL']/'output'))
FIELDS=tuple(FIXED)+('MainPID','InvocationID','CPUAffinity','CapabilityBoundingSet','RuntimeMaxUSec','TemporaryFileSystem',
                     'ExecMainStartTimestampMonotonic','User','Group','ExecStart')


def properties():return F['properties']()


def command(admission):
    assert HERE==C['CONTROL'] and admission['path']==str(HERE/'admission.json')
    return ['/usr/bin/systemd-run','--quiet','--service-type=exec','--wait','--pipe','--unit='+C['unit']('capture'),
            *['--property='+x for x in properties()],'--',str(HERE/'diagnostic-ab'),'capture',admission['sha256']]


def seconds(value):
    if re.fullmatch('[0-9]+',value):return int(value)/1e6
    units={'us':1e-6,'ms':1e-3,'s':1,'min':60,'h':3600}
    terms=re.findall(r'([0-9]+(?:[.][0-9]+)?)(us|ms|s|min|h)',value)
    assert terms and ''.join(a+b for a,b in terms)==value.replace(' ','')
    return sum(float(a)*units[b] for a,b in terms)


def tmpfs_options(value):
    path,options=value.split(':',1);assert path=='/tmp'
    flags=set(options.split(','));flags.discard('rw')
    assert flags in ({'size=16M','noswap','nodev','nosuid','mode=1777'},
                     {'size=16777216','noswap','nodev','nosuid','mode=1777'})


def manager(row,admission):
    assert set(row)==set(FIELDS) and all(row[k]==v for k,v in FIXED.items())
    C['fixed'](row['InvocationID'],32);assert int(row['MainPID'])>1
    assert P['mask'](row['CPUAffinity'])=={0,1}
    assert row['CapabilityBoundingSet'].lower()=='cap_dac_read_search' and seconds(row['RuntimeMaxUSec'])==90
    assert row['User'] in ('','0','root') and row['Group'] in ('','0','root')
    assert int(row['ExecMainStartTimestampMonotonic'])>0
    tmpfs_options(row['TemporaryFileSystem'])
    prefix='{ path='+str(C['CONTROL']/'diagnostic-ab')+' ; argv[]='+str(C['CONTROL']/'diagnostic-ab')+' capture '+admission['sha256']+' ; ignore_errors=no ;'
    assert row['ExecStart'].startswith(prefix)
    return row


def inert(admission):
    row=I['props'](C['unit']('capture'),list(FIELDS))
    if row['LoadState']=='not-found' or row['ActiveState']=='activating' or row.get('Job'):return None
    return manager(row,admission)


def sandbox(pid):
    p=Path('/proc')/str(pid)
    rows=[x.split() for x in (p/'mountinfo').read_text().splitlines() if x.split()[4]=='/tmp']
    row,=rows;cut=row.index('-');assert row[cut+1]=='tmpfs'
    flags=set(row[5].split(','))|set(row[cut+3].split(','))
    assert {'rw','noswap','nodev','nosuid'}<=flags
    assert len(flags&{'size=16384k','size=16777216'})==1
    tmp=p/'root/tmp';fs=os.statvfs(tmp)
    assert fs.f_blocks*fs.f_frsize==16<<20 and stat.S_IMODE(tmp.stat().st_mode)==0o1777
    assert I['namespace'](p/'ns/net')==I['namespace']('/proc/1/ns/net')
    values=dict(x.split(':',1) for x in (p/'status').read_text().splitlines() if ':' in x)
    assert values['Uid'].split()==values['Gid'].split()==['0']*4
    assert int(values['CapEff'],16)==int(values['CapBnd'],16)==4 and values['NoNewPrivs'].strip()=='1'
    assert values['Umask'].strip()=='0077'
    cg=Path('/sys/fs/cgroup/system.slice')/C['unit']('capture')
    assert (cg/'memory.max').read_text().strip()==str(512<<20) and (cg/'memory.swap.max').read_text().strip()=='0'
    assert (cg/'pids.max').read_text().strip()=='96'
    return dict(tmpfs_bytes=16<<20,noswap=True,private_network=False,capability_mask=4)


def actor(owner,admission):
    manager(owner,admission);p=Path('/proc')/owner['MainPID']
    ticks=lambda:int((p/'stat').read_text().rsplit(') ',1)[1].split()[19])
    before=ticks()
    assert (p/'cgroup').read_text().strip()=='0::'+owner['ControlGroup'] and os.sched_getaffinity(int(p.name))=={0,1}
    assert (p/'exe').resolve(strict=True)==HERE/'diagnostic-ab' and ref(HERE/'diagnostic-ab')==read(admission)['self_binary']
    assert (p/'cmdline').read_bytes()==b'\0'.join(x.encode() for x in [str(HERE/'diagnostic-ab'),'capture',admission['sha256']])+b'\0'
    env=(p/'environ').read_bytes().split(b'\0')
    assert [x for x in env if x.startswith(b'INVOCATION_ID=')]==[('INVOCATION_ID='+owner['InvocationID']).encode()]
    namespace=I['namespace'](p/'ns/mnt');assert namespace!=I['namespace']('/proc/1/ns/mnt')
    start_mono=int(owner['ExecMainStartTimestampMonotonic'])/1e6
    assert 0<=start_mono-before/os.sysconf('SC_CLK_TCK')<3
    bounds=sandbox(int(p.name))
    assert ticks()==before>0 and inert(admission)==owner
    return dict(owner=owner,start_ticks=before,private_namespace=namespace,sandbox=bounds)


def service_start(owner,monotonic,realtime):
    start=int(owner['ExecMainStartTimestampMonotonic'])/1e6
    assert 0<=monotonic-start<12
    return int(realtime-(monotonic-start))


def unused():
    I['absent_units']([C['unit']('capture')]);assert I['closed'](E['UNITS']['build'])
    expected=set(H['MEMBERS'])|{'sources.json','diagnostic-ab','SHA256SUMS','deployment-seal-receipt.json','output'}
    assert {p.name for p in HERE.iterdir()}==expected
    H['output_identity']();assert not list((HERE/'output').iterdir())


def pending(plan):
    spec=H['sealed'](plan);unused();PRIOR['inspect'](I)
    assert ref(H['SEALER'])==C['pin'](H['SEALER'],H['SEALER_SHA'])
    evidence=P['report'](spec['report'],I['read']);C['window'](evidence['deadline'],time.time())
    publication=H['publication'](spec,True)
    compiler=CHAIN['inspect'](spec['compiler_acceptance']);assert compiler['artifact']==spec['artifact']
    assert ref(HERE/'diagnostic-ab')['sha256']==spec['artifact']['sha256']
    verified=P['checked_controls'](I)
    assert I['ref'](verified[1]['roster']['path'])==verified[1]['roster']
    C['window'](evidence['deadline'],time.time())
    return spec,publication,evidence,compiler,verified


def candidate(spec,plan,published,report,binding,census,fit,compiler):
    directory=H['output_identity']()
    fit_ref=put(HERE/'fresh-fit.json',dict(schema='foundation-229-98997265-ab-fresh-fit-v1',boot=P['BOOT'],
        report=spec['report'],evidence=report,census=binding,fit=fit,created=time.time(),native_release=P['RELEASE']))
    native=F['admission'](binary=ref(HERE/'diagnostic-ab'),compiler_acceptance=spec['compiler_acceptance'],executables=E['TOOLS'],
        report=spec['report'],fresh_fit=fit_ref,deadline=int(report['deadline']),output_device=directory['device'],output_inode=directory['inode'],revision=spec['revision'])
    admission=put(HERE/'admission.json',native)
    controller=put(HERE/'controller-admission.json',dict(schema='foundation-229-98997265-ab-controller-admission-v1',
        admission=admission,source=ref(HERE/'sources.json'),deployment_plan_sha=plan,seal=ref(HERE/'deployment-seal-receipt.json'),
        compiler=compiler,prior_inert_failure=PRIOR['inspect'](I),published=published,properties=properties(),output_directory=directory,created=time.time(),phase='A+B',
        source_qualified=False,replay_authorized=False,publication_authorized=False))
    return admission,controller


def authorize(spec,plan,published,report,binding,census,fit,admission,controller,argv,identities):
    owner=I['until'](lambda:inert(admission),10);current=actor(owner,admission)
    still_current(census,fit,'capture',owner);no_startups()
    assert PRIOR['inspect'](I)==read(controller)['prior_inert_failure']
    H['unchanged'](identities)
    assert I['read'](binding)==census and H['output_identity']()==read(controller)['output_directory']
    assert not list((HERE/'output').iterdir())
    P['confirm'](I,census,report,fit)
    assert actor(owner,admission)==current
    mono=time.monotonic();now=time.time();assert time.monotonic()-mono<0.05
    P['fresh'](census,report,now)
    start=service_start(owner,mono,now);issued=int(now)
    permit=F['permit'](admission_sha=admission['sha256'],invocation=owner['InvocationID'],pid=int(owner['MainPID']),
        ticks=current['start_ticks'],service_start=start,issued=issued,expires=start+90)
    assert permit['expires_unix_seconds']+150<read(admission)['cadence_deadline']
    launch=put(HERE/'controller-launch.json',dict(current,admission=admission,controller_admission=controller,argv=argv,
        authorized=now,permit=permit,service_clock=dict(monotonic=mono,realtime=now,exec_start_monotonic_usec=owner['ExecMainStartTimestampMonotonic'])))
    permit_ref=put(HERE/'launch.json',permit)
    H['unchanged'](identities)
    assert time.time()<issued+2 and I['props'](owner['Id'],['InvocationID','MainPID'])=={k:owner[k] for k in ('InvocationID','MainPID')}
    put(HERE/'launch.ready',b'')
    return launch,permit_ref


@contextmanager
def lease():
    with C['LOCK'].open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield

def running_units(text,exact,prefix):
    # The exact invocation-gated actor is included independently of global prefixes.
    # Global foreign owners retain their prior rejection behavior.
    found=set()
    for row in text.splitlines():
        if not row.strip():continue
        name=row.split()[0]
        if name==exact or name.startswith(prefix):found.add(name)
    return found


def still_current(census,fit,role,new_owner):
    """No widening after the fit. The inert interpreter is the only additional unit."""
    names=set(fit['owners'])|set(fit['guards'])|set(fit['auxiliary'])|{C['unit'](role)}
    prefix=('horizon-','epoch','foundation-','qa-','archive-','jetstreamer-','checkpoint-foundation-','gent-foundation')
    running=running_units(I['run']('systemctl','list-units','--type=service',
        '--state=running,activating','--plain','--no-pager','--no-legend'),C['unit'](role),prefix)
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


def record(path,value):
    if path.exists():
        existing=ref(path);assert read(existing)==value;return existing
    return put(path,value)


def finish(plan,exit_ref):
    spec=H['sealed'](plan);unit=C['unit']('capture')
    assert I['closed'](unit) and exit_ref==ref(HERE/'exit.json')
    exited=read(exit_ref);assert exited['unit']==unit and exited['exit']==0
    assert exited['stdout']==ref(HERE/'stdout.log') and exited['stderr']==ref(HERE/'stderr.log')
    admission=ref(HERE/'admission.json');a=read(admission)
    ctrl_ref=ref(HERE/'controller-admission.json');ctrl=read(ctrl_ref)
    launch_ref=ref(HERE/'controller-launch.json');launch=read(launch_ref)
    permit_ref=ref(HERE/'launch.json');permit=read(permit_ref)
    assert exited['admission']==ctrl['admission']==launch['admission']==admission
    assert exited['launch']==launch_ref and exited['permit']==permit_ref and launch['permit']==permit
    assert launch['controller_admission']==ctrl_ref and launch['argv']==command(admission)
    assert ctrl['deployment_plan_sha']==plan and ctrl['source']==ref(HERE/'sources.json') and ctrl['seal']==ref(HERE/'deployment-seal-receipt.json')
    assert ctrl['properties']==properties() and ctrl['phase']=='A+B'
    assert all(ctrl[k] is False for k in ('source_qualified','replay_authorized','publication_authorized'))
    fit_doc=read(a['fresh_fit']);assert a['fresh_fit']==ref(HERE/'fresh-fit.json')
    report=P['report'](spec['report'],I['read']);assert fit_doc['report']==spec['report'] and fit_doc['evidence']==report
    assert fit_doc['native_release']==P['RELEASE'] and fit_doc['boot']==P['BOOT']
    census=I['read'](fit_doc['census']);fit=fit_doc['fit']
    directory=ctrl['output_directory'];assert H['output_identity']()==directory
    expected=F['admission'](binary=ref(HERE/'diagnostic-ab'),compiler_acceptance=spec['compiler_acceptance'],executables=E['TOOLS'],
        report=spec['report'],fresh_fit=a['fresh_fit'],deadline=int(report['deadline']),output_device=directory['device'],output_inode=directory['inode'],revision=spec['revision'])
    assert a==expected
    owner=manager(launch['owner'],admission);iid=owner['InvocationID']
    clock=launch['service_clock']
    assert clock['exec_start_monotonic_usec']==owner['ExecMainStartTimestampMonotonic'] and clock['realtime']==launch['authorized']
    start=service_start(owner,clock['monotonic'],clock['realtime'])
    assert permit==F['permit'](admission_sha=admission['sha256'],invocation=iid,pid=int(owner['MainPID']),ticks=launch['start_ticks'],
        service_start=start,issued=int(launch['authorized']),expires=start+90)
    assert a['cadence_deadline']>permit['expires_unix_seconds']+150
    proof=I['success'](unit,iid,P['BOOT']);cursor=proof['__CURSOR'];when=int(proof['__REALTIME_TIMESTAMP'])/1e6
    assert fit_doc['created']<=ctrl['created']<=launch['authorized']<=when<=report['deadline']
    for t in (fit_doc['created'],launch['authorized']):P['fresh'](census,report,t)
    P['confirm'](I,census,report,fit,saved=True)
    compiler=CHAIN['inspect'](spec['compiler_acceptance']);assert compiler==ctrl['compiler']
    assert PRIOR['inspect'](I)==ctrl['prior_inert_failure']
    current_tip=H['publication'](spec)
    H['git'](Path(spec['tree']),'merge-base','--is-ancestor',ctrl['published'],current_tip)
    E['check_assets']()
    ledger,capture=LEDGER['success'](admission,permit,directory,H['raw'](exited['stdout']))
    assert capture['completed_at']<=when+1
    namespace=I['no_consumers'](HERE/'output',HERE/'private-tmpfs',launch['private_namespace'])
    assert I['closed'](unit)
    drain=record(HERE/'verified-drain.json',dict(schema='foundation-229-98997265-ab-drain-v1',unit=unit,boot=P['BOOT'],invocation_id=iid,
        launch=launch_ref,permit=permit_ref,exit=exit_ref,pid1_success=cursor,finished=when,physically_drained=True,namespace_drained=namespace))
    return record(HERE/'accepted-capture.json',dict(schema='foundation-229-98997265-ab-accepted-capture-v1',unit=unit,boot=P['BOOT'],
        invocation_id=iid,admission=admission,controller_admission=ctrl_ref,launch=launch_ref,permit=permit_ref,exit=exit_ref,
        compiler_acceptance=spec['compiler_acceptance'],prior_inert_failure=ctrl['prior_inert_failure'],source=ctrl['source'],report=spec['report'],artifact=ref(HERE/'diagnostic-ab'),
        capture=ledger['files']['capture.json'],ledger=ledger,verified_drain=drain,pid1_success=cursor,
        signature_to_trace_binding_proven=False,native_cause_proven=False,repair_selected=False,source_qualified=False,
        replay_authorized=False,publication_authorized=False,phase_c_or_d_executed=False))


def static_identities(spec,compiler,report,binding):
    paths=[HERE/n for n in (*H['MEMBERS'],'sources.json','deployment-seal-receipt.json','diagnostic-ab')]
    paths+=[Path(spec['tree'])/H['source_path'](n) for n in H['MEMBERS']]
    paths+=[Path(spec['tree'])/n for n in [E['RUST'],*E['POLICY']]]
    paths+=[Path(x['path']) for x in E['TOOLS'].values()]
    paths+=[Path(report[k]['path']) for k in ('completion','observer','fleet','plan','configuration')]+[Path(binding['path'])]
    return H['fingerprint'](paths)|compiler['identities']


def execute(plan):
    spec,published,evidence,compiler,verified=pending(plan)
    unit=C['unit']('capture');roster=verified[1]['roster']
    folder=C['V']/('horizon262-foundation-roster-229-98997265-ab-capture-'+str(time.time_ns()))
    assert not os.path.lexists(folder)
    binding=json.loads(I['run'](roster['path'],folder,'--active-census-ready-226',timeout=120))
    assert binding==C['pin'](folder/'roster.json',binding['sha256']);census=I['read'](binding)
    with lease():
        unused();no_startups()
        assert H['sealed'](plan)==spec and H['publication'](spec)==published
        H['unchanged'](compiler['identities']);E['check_assets']()
        fit=P['live'](I,census,evidence,verified)
        identities=static_identities(spec,compiler,evidence,binding)
        admission,controller=candidate(spec,plan,published,evidence,binding,census,fit,compiler)
        argv=command(admission)
        process=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        try:
            launch,permit=authorize(spec,plan,published,evidence,binding,census,fit,admission,controller,argv,identities)
        except BaseException as error:
            # No marker means the native actor remains inert and times out. Never retry.
            out,err=process.communicate(timeout=120)
            I['until'](lambda:I['closed'](unit),20)
            put(HERE/'startup-failure.json',dict(unit=unit,admission=admission,exit=process.returncode,error=str(error),
                stdout=put(HERE/'failed-stdout.log',out),stderr=put(HERE/'failed-stderr.log',err),
                ledger=LEDGER['take'](read(controller)['output_directory']),no_automatic_retry=True))
            raise
    print(json.dumps(dict(launch=launch,permit=permit,unit=unit,admission=admission)),flush=True)
    out,err=process.communicate(timeout=120)
    exit_ref=put(HERE/'exit.json',dict(unit=unit,exit=process.returncode,launch=launch,permit=permit,admission=admission,
        stdout=put(HERE/'stdout.log',out),stderr=put(HERE/'stderr.log',err)))
    I['until'](lambda:I['closed'](unit),20)
    with lease():
        if process.returncode:
            namespace=I['no_consumers'](HERE/'output',HERE/'private-tmpfs',read(launch)['private_namespace'])
            put(HERE/'retained-refusal.json',dict(unit=unit,exit=exit_ref,admission=admission,launch=launch,permit=permit,
                ledger=LEDGER['take'](read(controller)['output_directory']),namespace_drained=namespace,
                physically_drained=True,no_automatic_retry=True,source_qualified=False,replay_authorized=False,publication_authorized=False))
            raise RuntimeError('Native A+B refused; retained exact partial output and exit, no automatic retry')
        return finish(plan,exit_ref)


def main():
    assert __debug__ and os.getuid()==os.geteuid()==0
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--deployment-plan-sha',required=True)
    a.add_argument('--collect-exit-sha',help='Collect this exact saved successful exit; never relaunch')
    args=a.parse_args();plan=C['fixed'](args.deployment_plan_sha)
    if args.collect_exit_sha:
        with lease():result=finish(plan,C['pin'](HERE/'exit.json',args.collect_exit_sha))
    else:result=execute(plan)
    print(json.dumps(dict(acceptance=result,source_qualified=False,replay_authorized=False,publication_authorized=False)))


if __name__=='__main__':main()
