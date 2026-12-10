import fcntl,hashlib,json,os,subprocess,sys,time
from pathlib import Path
S=Path('/var/lib/jetstreamer/horizon229-98986209-trace-preparation-v1')
B=S.parent
profile_path=S/'source-profile.json'
profile=json.loads(profile_path.read_bytes())
release=B/'horizon264-114114098-recovery-controls-dec10-v2/native-roster-release.json'
roster=Path(json.loads(release.read_bytes())['roster']['path'])
LOCK=B/'horizon-seven-publication-controller-v222/cycle.lock'
unit='foundation-229-98986209-trace-workerless-mount-v1.service'
comp='qa-foundation-230-99641735-cargo-parent-dec10-v2.service'
def runner(*args,timeout=30):
    return subprocess.check_output(args,text=True,timeout=timeout).strip()
def ref(path):
    with Path(path).open('rb') as f:
        return {'path':str(path),'sha256':hashlib.file_digest(f,'sha256').hexdigest()}
def put(path,data,group=0):
    with path.open('x') as f:
        os.fchown(f.fileno(),0,group)
        os.fchmod(f.fileno(),0o440 if group else 0o400)
        json.dump(data,f,sort_keys=True,indent=2)
        f.write('\n');f.flush();os.fsync(f.fileno())
    return ref(path)
def props(name,*fields):
    return dict(line.split('=',1) for line in runner('/usr/bin/systemctl','show',name,'-p',','.join(fields)).splitlines())
def mask(s):
    out=set()
    for part in s.split(','):
        a,_,b=part.partition('-')
        out.update(range(int(a),int(b or a)+1))
    return out
assert os.geteuid()==0
assert ref(release)['sha256']=='bb9aab1d6ed43c87d2e48ac51fd5ca9c75f83ba47fb247d91cfefdfff5b3ab0b'
assert ref(roster)==json.loads(release.read_bytes())['roster']
d=B/f'horizon262-foundation-roster-229-workerless-{time.time_ns()}'
cap_ref=json.loads(runner(str(roster),str(d),'--active-census-ready-226',timeout=120))
assert cap_ref==ref(d/'roster.json')
native=json.loads((d/'roster.json').read_bytes())
cap=native['capacity']
assert cap['fits'] and cap['protected_226_suffix_state']=='verified-closed'
fields=('ActiveState','MainPID','InvocationID','AllowedCPUs')
with LOCK.open('rb') as lock:
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    assert 0<=time.time()-native['recorded_unix_seconds']<90
    for name,row in native['owners'].items():
        actual=props(name,*fields)
        assert all(row['systemd'][key]==value for key,value in actual.items())
        assert {20,84}.isdisjoint(mask(actual['AllowedCPUs']))
    guard_units=set()
    for guard in native['periodic_guards'].values():
        assert props(guard['timer'],'ActiveState','InvocationID','Unit')=={
           'ActiveState':'active','InvocationID':guard['timer_invocation_id'],'Unit':guard['unit']}
        assert {20,84}.isdisjoint(mask(props(guard['unit'],'AllowedCPUs')['AllowedCPUs']))
        guard_units.add(guard['unit'])
    supplement={}
    current=props(comp,*fields,'MemoryMax','MemorySwapMax')
    if current['ActiveState'] in ('active','activating'):
        compiler=B/'horizon230-99641735-parent-cargo-dec10-v2'
        launch=ref(compiler/'launch.json')
        l=json.loads((compiler/'launch.json').read_bytes())
        a=json.loads((compiler/'admission.json').read_bytes())
        assert l['admission']==ref(compiler/'admission.json') and l['owner']['InvocationID']==current['InvocationID']
        assert {20,84}.isdisjoint(mask(current['AllowedCPUs'])) and current['MemorySwapMax']=='0'
        supplement[comp]={'owner':current,'binding':launch,'disk':a.get('incremental_disk_bytes',12<<30)}
    names=runner('/usr/bin/systemctl','list-units','--type=service','--state=running,activating',
                 '--no-legend','--plain','--no-pager')
    prefixes=('horizon-','foundation-','qa-','jetstreamer-','archive-','epoch','checkpoint-','gent-foundation')
    live={line.split()[0] for line in names.splitlines() if line.startswith(prefixes)}
    assert live-guard_units==native['owners'].keys()|supplement.keys(),(live,native['owners'].keys()|supplement.keys())
    for task in Path('/proc').glob('[0-9]*/task/[0-9]*'):
        try:
            cpuset=os.sched_getaffinity(int(task.name))
            assert len(cpuset)==os.cpu_count() or {20,84}.isdisjoint(cpuset) or not (task/'cmdline').read_bytes(),task
        except (FileNotFoundError,ProcessLookupError):
            continue
    extra=sum(int(v['owner']['MemoryMax']) for v in supplement.values())
    assert cap['required_hard_memory_bytes']+extra+(1<<30)<cap['host_total_memory_bytes']
    assert cap['required_remaining_memory_bytes']+extra+(1<<30)<cap['available_memory_bytes']
    disk=os.statvfs(S)
    assert cap['required_disk_bytes']+sum(v['disk'] for v in supplement.values())+(128<<20) < min(
        cap['available_disk_bytes'],disk.f_bavail*disk.f_frsize)
    assert props(unit,'ActiveState','MainPID','Job')=={'ActiveState':'inactive','MainPID':'0','Job':''}
    production=Path(profile['run_root'])
    root=Path(str(production)+'-fixture-v2')
    root.mkdir(mode=0o700)
    os.chown(root,1000,1000)
    for name in ('ledger','state','output','scratch'):
        p=root/name
        p.mkdir(mode=0o700)
        os.chown(p,1000,1000)
    binds=[]
    for change in profile['readonly_bindings']:
        row=dict(change)
        dest=root/Path(row['destination']).relative_to(production)
        if not dest.parent.exists():
            dest.parent.mkdir(mode=0o755,parents=True,exist_ok=True)
        dest.touch(mode=0o400,exist_ok=False)
        row['destination']=str(dest)
        binds.append(row)
    argv=[x.replace(str(production),str(root)) for x in profile['argv']]
    env={k:v.replace(str(production),str(root)) for k,v in profile['environment'].items()}
    env['JETSTREAMER_HISTORICAL_WORKER_V1_6_20']=str(root/'worker-intentionally-absent')
    scoped=put(S/'fixture-plan.json',{'root':str(root),'argv':argv,'environment':env,'layout':profile['ext4_layout_helper'],
        'bindings':binds,'candidate_source_profile':ref(profile_path),'native_census':cap_ref,'supplemental':supplement,
        'publication_authorized':False,'production_admitted':False},group=1000)
    for name in ('fixture.stdout', 'fixture.stderr'):
        (S/name).touch(mode=0o600,exist_ok=False)
    settings=['User=ubuntu','Group=ubuntu','AllowedCPUs=20','CPUAffinity=20','MemoryMax=1G','MemorySwapMax=0',
        'PrivateNetwork=yes','PrivateTmp=yes','ProtectSystem=strict','ProtectHome=read-only','NoNewPrivileges=yes',
        'LimitFSIZE=2M','LimitCORE=0','TasksMax=48','RuntimeMaxSec=45','Restart=no',f'ReadWritePaths={root}',
        'NoExecPaths=/','ExecPaths=/usr /lib /lib64 '+profile['node']['path'],
        'BindReadOnlyPaths='+' '.join(f"{v['path']}:{v['destination']}" for v in binds),
        'ReadOnlyPaths='+str(root/'ledger/compact-indexes'),
        f'StandardOutput=append:{S}/fixture.stdout',f'StandardError=append:{S}/fixture.stderr']
    p=subprocess.run(['/usr/bin/systemd-run','--quiet','--wait','--unit='+unit,
        *('--property='+v for v in settings),'/usr/bin/python3','-IB',str(S/'workerless.py')],
        text=True,capture_output=True,timeout=60)
    if p.returncode:
        print((S/'fixture.stdout').read_text()[-4000:],(S/'fixture.stderr').read_text()[-2400:],file=sys.stderr)
        p.check_returncode()
result=json.loads((S/'fixture.stdout').read_bytes())
assert result['worker_intentionally_absent']==env['JETSTREAMER_HISTORICAL_WORKER_V1_6_20']
assert props(unit,'ActiveState','MainPID','ControlGroup','Job')=={'ActiveState':'inactive','MainPID':'0','ControlGroup':'','Job':''}
events=runner('/usr/bin/journalctl','-b','--no-pager','-u',unit,'-n','15','-o','json')
success=[row for line in events.splitlines() if (row:=json.loads(line)).get('_PID')=='1'
         and row.get('INVOCATION_ID')==result['invocation_id'] and 'Deactivated successfully' in row.get('MESSAGE','')]
assert len(success)==1
for name in ('fixture.stdout', 'fixture.stderr'):
    log = S/name
    os.chmod(log,0o400)
    with log.open('rb') as stream:
        os.fsync(stream.fileno())
print(json.dumps(put(S/'mounts-verified-drain.json',{'schema':'foundation-epoch229-98986209-workerless-drain-v1',
   'source_profile':ref(profile_path),'scope':scoped,'probe':ref(S/'fixture.stdout'),'success_cursor':success[0]['__CURSOR'],
   'invocation_id':result['invocation_id'],'namespace_verified':True,'fixture_drained':True,'worker_started':False,
   'publication_authorized':False,'production_admitted':False})),flush=True)
