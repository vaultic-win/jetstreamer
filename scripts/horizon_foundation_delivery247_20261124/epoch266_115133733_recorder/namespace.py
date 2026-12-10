"""Check the sealed generic epoch 266 node and private mounts; the execution scratch is kernel noexec."""
from pathlib import Path
from hashlib import file_digest
import datetime, fcntl, json, os, runpy, shutil, socket, stat, subprocess, sys, time

BASE=Path('/var/lib/jetstreamer')
KIT=BASE/'horizon266-115133733-recorder-workerless-dec10-v1'
IMAGES=BASE/'horizon266-115121901-recorder-workerless-dec10-v1'
RUN=Path('/home/ubuntu/.jetstreamer-private/qualification-266-115133733-recorder-v1')
UNIT='horizon-qualify-266-115133733-recorder-namespace-dec10-v1.service'
GUARD=UNIT.replace('.service','-guard.service')
PRIOR=BASE/'horizon266-115127248-recorder-disk-v1/profile.json'
BUILD=BASE/'horizon266-115121901-generic-parent-cargo-dec10-v1/verified-drain.json'
CPU=60; GUARD_CPU=61
def ref(p):
    p=Path(p)
    with p.open('rb') as f:return {'path':str(p),'sha256':file_digest(f,'sha256').hexdigest()}
def bound(r):
    assert r==ref(r['path']),r
    return json.loads(Path(r['path']).read_bytes())
def save(p,v,mode=0o440):
    with p.open('x') as f:
        os.fchmod(f.fileno(),mode)
        if os.geteuid()==0:os.fchown(f.fileno(),0,1000)
        json.dump(v,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
    return ref(p)
def cmd(argv,timeout=15):
    return subprocess.check_output([str(a) for a in argv],text=True,timeout=timeout).strip()
def props(u,keys):return dict(line.split('=',1) for line in cmd(['systemctl','show','-p',','.join(keys),u]).splitlines())
def until(fn,limit):
    deadline=time.monotonic()+limit
    while time.monotonic()<deadline:
        value=fn()
        if value:return value
        time.sleep(.2)
    raise TimeoutError(str(fn))
def mkdir(p, mode=0o700,uid=1000,gid=1000):
    p.mkdir(mode=mode);os.chown(p,uid,gid);os.chmod(p,mode)
def identity(p):
    s=Path(p).stat()
    return dict(device=s.st_dev,inode=s.st_ino,size=s.st_size,mtime_ns=s.st_mtime_ns,ctime_ns=s.st_ctime_ns)
def flags(p):return set(cmd(['findmnt','-T',p,'-n','-o','OPTIONS']).split(','))
def systemd(u,settings,argv,wait=False):
    cmd(['systemd-run','--quiet',*(['--wait'] if wait else []),'--unit='+u,*['--property='+v for v in settings],'--',*argv],timeout=30)
def inside(scope_hash):
    assert ref(KIT/'scope.json')['sha256']==scope_hash
    d=json.loads((KIT/'scope.json').read_bytes())['profile']
    assert os.geteuid()==1000 and os.sched_getaffinity(0)=={CPU}
    assert Path('/proc/self/cgroup').read_text().strip()=='0::/system.slice/'+UNIT
    assert {i for _,i in socket.if_nameindex()}=={'lo'}
    group=Path('/sys/fs/cgroup/system.slice')/UNIT
    assert int((group/'memory.max').read_text())==2<<30 and int((group/'memory.swap.max').read_text())==0
    for row in d['readonly_bindings']:
        p=Path(row['destination'])
        assert identity(p)=={k:row[k] for k in identity(p)} and 'ro' in flags(p),row['kind']
    for sub in ('scratch','output','state'):
        assert {'rw','noexec'}<=flags(RUN/sub),(sub,flags(RUN/sub))
    w=RUN/'ledger/historical-worker'
    assert {'ro','noexec'}<=flags(w),flags(w)
    assert ref(w)['sha256']==d['worker']['sha256']
    assert ref(IMAGES/'node')['sha256']==d['node']['sha256']
    ready={'invocation':os.environ['INVOCATION_ID'],'scope_sha256':scope_hash,'pid':os.getpid(),'mount_namespace_inode':Path('/proc/self/ns/mnt').stat().st_ino}
    save(RUN/'observer/ready.json',ready,0o400)
    until(lambda:(KIT/'release.json').is_file(),35)
    release=json.loads((KIT/'release.json').read_bytes())
    assert release['ready']==ready
    env=d['environment']; backend=d['backend']
    assert backend=='solana-v1.8.11' and d['node']['sha256']=='74025876e73cfaa97de9bc4672abc896d46ba10cd5d574da4ab548a97e307a51'
    cap={'runtime_profile':backend,'worker_sha256':ref(w)['sha256'],'worker_executable':str(w)}
    trace=RUN/'observer/exec.trace'
    run=subprocess.run(['/usr/bin/strace','-f','-qq','-e','trace=execve','-s','256','-o',str(trace),'--',*d['argv']],capture_output=True,timeout=45,text=True,env=env)
    log=run.stdout+run.stderr;tr=trace.read_text()
    assert run.returncode==1 and not list((RUN/'output').iterdir()),log
    for text in ('bootstrap 115127248','115127249..=115133733','snapshot verification: 2 snapshot hash(es)','selected execution profile '+backend,'starting isolated solana-v1.8.11 worker '+str(w),'failed to spawn historical worker','Permission denied (os error 13)'):
        assert text in log,text
    attempts=[line for line in tr.splitlines() if 'execve("' in line and '/bound-worker/historical-worker"' in line]
    assert len(attempts)==1 and '= -1 EACCES' in attempts[0] and str(RUN/'scratch/.historical-runtime') in attempts[0],tr
    assert 'noexec' in flags(RUN/'scratch') and ref(w)['sha256']==d['worker']['sha256']
    print(json.dumps({'scope':scope_hash,'invocation':ready['invocation'],'exit':run.returncode,'capability':cap,'node_log':log,'worker_execve':attempts[0],
          'bound_worker_source_sha256':ref(w)['sha256'],'worker_exec_mount_noexec':True,'kernel_worker_execve_errno':'EACCES','worker_started':False}),flush=True)
def mask(s):
    out=set()
    for v in s.split(','):
        a,_,b=v.partition('-');out.update(range(int(a),int(b or a)+1))
    return out
def native_quote():
    release=BASE/'horizon230-99665644-stock-native-build-dec10-v2/native-roster-release.json'
    assert ref(release)['sha256']=='f1336100ceb9e160d8414b01ae8b41aa27ad6fab47fdde5b7bad5dd63972dcd3'
    image=json.loads(release.read_bytes())['roster']
    assert ref(image['path'])==image
    path=BASE/f'horizon262-foundation-roster-266-recorder-namespace-{time.time_ns()}'
    proof=json.loads(cmd([image['path'],path,'--active-census-ready-226'],90)); c=bound(proof); cap=c['capacity']
    return proof,ref(release)
def fit(proof,release):
    c=bound(proof);cap=c['capacity']
    assert 0<=time.time()-c['recorded_unix_seconds']<90 and cap['fits'] and cap['protected_226_suffix_state']=='verified-closed'
    tested={CPU,GUARD_CPU,CPU+64,GUARD_CPU+64}
    for n in (CPU,GUARD_CPU):
        assert mask(Path(f'/sys/devices/system/cpu/cpu{n}/topology/thread_siblings_list').read_text().strip())=={n,n+64}
    names=cmd(['systemctl','list-units','--type=service','--state=running,activating','--no-legend','--plain','--no-pager']).splitlines()
    running={line.split()[0] for line in names if line.startswith(('horizon-','foundation-','qa-','jetstreamer-','archive-','epoch','checkpoint-','gent-foundation'))}
    guard_names=set()
    for g in c['periodic_guards'].values():
        assert props(g['timer'],['ActiveState','InvocationID','Unit'])==dict(ActiveState='active',InvocationID=g['timer_invocation_id'],Unit=g['unit'])
        assert tested.isdisjoint(mask(props(g['unit'],['AllowedCPUs'])['AllowedCPUs']))
        guard_names.add(g['unit'])
    aux_ram=aux_disk=0; aux=None
    assert running-guard_names==set(c['owners']),(running-guard_names,set(c['owners']))
    for u,o in c['owners'].items():
        actual=props(u,['ActiveState','InvocationID','MainPID','AllowedCPUs'])
        assert all(o['systemd'][k]==v for k,v in actual.items()) and tested.isdisjoint(mask(actual['AllowedCPUs']))
    for p in Path('/proc').glob('[0-9]*/task/[0-9]*'):
        try:
            av=os.sched_getaffinity(int(p.name))
            if len(av)!=os.cpu_count() and not tested.isdisjoint(av):assert not (p/'cmdline').read_bytes(),str(p)
        except (FileNotFoundError,ProcessLookupError):pass
    fs=os.statvfs(BASE); mem=int(next(l.split()[1] for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:')))*1024
    margins={'disk':min(fs.f_bavail*fs.f_frsize,cap['available_disk_bytes'])-cap['required_disk_bytes']-(144<<20)-aux_disk,'hard_ram':cap['host_total_memory_bytes']-cap['required_hard_memory_bytes']-(3<<30)-aux_ram,'available_ram':min(mem,cap['available_memory_bytes'])-cap['required_remaining_memory_bytes']-(3<<30)-aux_ram}
    assert min(margins.values())>=0 and c['filesystem_device']==KIT.stat().st_dev
    helper=BASE/'horizon229-98979572-parent-compiler-controls-dec10-v2/price-aux.py'
    assert ref(helper)['sha256']=='4cc7a5270da267975e7a938479dba63d4589fede5acfa975938088821b35033c'
    held=runpy.run_path(str(helper))['full'](c,{CPU,GUARD_CPU},3<<30,144<<20,KIT)
    return dict(census=proof,release=release,margins=held['margins'],held_ram_fit=held,minimum_free_bytes=cap['required_disk_bytes'],memory=3<<30,disk=144<<20)

def direct_bootstrap(custody, source):
    assert custody['producer_drained'] and custody['readback_drained'] and custody['single_copy']
    assert custody['source']['sha256']==source['sha256'] and bound(custody['source'])==bound(source)
    assert (custody['slot'],custody['generation'],custody['bytes'])==(115127248,1641767235435625,16442948464)
    assert custody['sha256']=='2bd187017ca8499a9cee5b5d04c2e28d5c1a47d1ecddeeccfbe42ea09e2d7c15'
    assert custody['crc32c_base64']=='copsSQ==' and custody['md5_base64']=='fe+NrQ9GlCJ/0C3mDx53Sg=='
    p=Path(custody['path']); st=p.lstat()
    assert p.resolve()==p and stat.S_ISREG(st.st_mode) and st.st_uid==0 and st.st_nlink==1 and not st.st_mode&0o222
    result=dict(custody,size=custody['bytes'])
    assert identity(p)=={k:result[k] for k in identity(p)}
    return result

def profile():
    assert ref(BUILD)['sha256']=='10debe44c78edf0dfe59995e27eb45484d6ba3bcd6b3b78c5f9a7b506e007075'
    assert ref(PRIOR)['sha256']=='f1d07147b633927c90cc758abbfefa09863dc38afc703b4b1c01e9b1edf77976'
    b=json.loads(BUILD.read_bytes());old=json.loads(PRIOR.read_bytes())
    bank=BASE/'horizon266-115133733-frozen-bank-dec10-v1/scope.json'
    assert ref(bank)['sha256']=='54f616e7d5407493cab8b67a1c6da88334fedfa91c46561cb9b02b8ad1c2c79e'
    baseline=json.loads(bank.read_bytes());refset=baseline['protected_inputs'];s=bound(refset['source'])
    assert (s['epoch'],s['bootstrap_slot'],s['first_slot'],s['last_slot'],s['finalized_blocks'],s['positions'],s['skipped_slots'])==(266,115127248,115127249,115133733,5700,6485,785)
    assert s['edges']['115127249']['previousBlockhash']==baseline['reference']['last_blockhash']==s['edges']['115127248']['blockhash']
    assert s['input_metadata']['bootstrap']['accounts_hash']==baseline['reference']['accounts_hash']
    assert bound(refset['drain'])['completion']==refset['completion'] and bound(refset['completion'])['full_poh_verified']
    bootstrap=direct_bootstrap(bound(refset['intake']), refset['source'])
    assert identity(bootstrap['path'])=={k:bootstrap[k] for k in identity(bootstrap['path'])}
    assert ref(b['parent']['path'])==b['parent'] and ref(b['worker']['path'])==b['worker']
    assert ref(s['checkpoint_names']['path'])==s['checkpoint_names']
    inst=RUN/'ledger/historical-worker'; index=RUN/'ledger/compact-indexes'
    first=dict(kind='bootstrap',path=bootstrap['path'],destination=str(RUN/'input'/Path(bootstrap['path']).name),sha256=bootstrap['sha256'],**identity(bootstrap['path']))
    bindings=[first]
    for row in old['readonly_bindings']:
        if row['kind'] in ('bootstrap','worker'):continue
        src=Path(row['path']); assert identity(src)=={k:row[k] for k in identity(src)},row
        bindings.append(dict(row,destination=str(RUN/Path(row['destination']).relative_to(old['run_root']))))
    assert [r['kind'] for r in bindings]==['bootstrap','index','index','index','genesis']
    env={k:v.replace(old['run_root'],str(RUN)) for k,v in old['environment'].items()}
    for k in ('JETSTREAMER_HISTORICAL_POH_THREADS','JETSTREAMER_REPLAY_THREADS','RAYON_NUM_THREADS','SOLANA_RAYON_THREADS','TOKIO_WORKER_THREADS'):env[k]='1'
    env.update(PATH='/usr/bin:/bin',HOME=str(RUN/'scratch'),JETSTREAMER_HISTORICAL_WORKER_V1_8_11=str(inst))
    output=RUN/'output/epoch-266-slots-115127249-115133733.jet'
    argv=[str(IMAGES/'node'),'266',str(RUN/'ledger'),'--verify','--snapshot-archive='+first['destination'],'--epoch-hashes='+s['checkpoint_names']['path'],'--qualification-end-slot=115133733','--horizon-output='+str(output),'--replay-scratch='+str(RUN/'scratch')]
    d=dict(schema='foundation-epoch266-successor-workerless-profile-v1',run_root=str(RUN),first_slot=s['first_slot'],last_slot=s['last_slot'],source=refset['source'],reference=baseline['reference'],bootstrap_custody=refset['intake'],
           predecessor_poh=refset['drain'],predecessor_terminal=refset['terminal'],checkpoint_names=s['checkpoint_names'],guard=old['guard'],readonly_bindings=bindings,readonly_directories=old['readonly_directories'],
           node=b['parent'],worker=b['worker'],parent_build=ref(BUILD),environment=env,argv=argv,backend='solana-v1.8.11',production_admitted=False,publication_authorized=False)
    return d

def launch():
    assert os.geteuid()==0 and __debug__
    assert Path(__file__).resolve()==KIT/'probe.py'
    assert not RUN.exists()
    d=profile(); b=bound(d['parent_build']); index=RUN/'ledger/compact-indexes'; inst=RUN/'ledger/historical-worker'
    for name in (UNIT,GUARD):
        assert props(name,['LoadState','ActiveState','Job'])==dict(LoadState='not-found',ActiveState='inactive',Job='')
    quote_args=native_quote()
    with (BASE/'horizon-seven-publication-controller-v222/cycle.lock').open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB); quote=fit(*quote_args)
        admission=save(KIT/'fit.json',quote)
        for k in ['node','worker']:
            src=IMAGES/k
            assert ref(src)['sha256']==d[k]['sha256'] and src.stat().st_uid==0 and src.stat().st_mode&0o222==0
        mkdir(RUN)
        for name in ['ledger','input','state','output','scratch','observer']:mkdir(RUN/name)
        mkdir(index,0o555,0,0);mkdir(index/'265',0o555,0,0);mkdir(index/'266',0o555,0,0)
        for row in d['readonly_bindings']:Path(row['destination']).touch(exist_ok=False,mode=0o400)
        inst.touch(exist_ok=False,mode=0o400);guarddir=KIT/'guard'
        mkdir(guarddir,0o700,0,0)
        scope=save(KIT/'scope.json',{'schema':'foundation-266-recorder-workerless-namespace-v1','profile':d})
        binds=' '.join(f"{r['path']}:{r['destination']}" for r in d['readonly_bindings'])+' '+str(IMAGES/'worker')+':'+str(inst)
        settings=['Type=exec','RemainAfterExit=yes','User=1000','Group=1000',f'AllowedCPUs={CPU}',f'CPUAffinity={CPU}','MemoryMax=2G','MemorySwapMax=0','TasksMax=48','RuntimeMaxSec=90','KillMode=control-group','OOMPolicy=kill','PrivateNetwork=yes','NoNewPrivileges=yes','ProtectSystem=strict','ProtectHome=read-only',f'ReadWritePaths={RUN}/state {RUN}/scratch {RUN}/output {RUN}/observer',f'NoExecPaths={RUN} {RUN}/state {RUN}/scratch {RUN}/output {RUN}/observer {inst} /tmp /var/tmp','PrivateDevices=yes',f'BindReadOnlyPaths={binds}','LimitFSIZE=16M','UMask=0077','Restart=no',f'StandardOutput=append:{KIT}/stdout',f'StandardError=append:{KIT}/stderr']
        try:
            systemd(UNIT,settings,['/usr/bin/python3','-IB',__file__,'inside',scope['sha256']])
            rpath=RUN/'observer/ready.json';ready=until(lambda:json.loads(rpath.read_bytes()) if rpath.is_file() else None,15)
            owner=props(UNIT,['ActiveState','InvocationID','MainPID','AllowedCPUs','MemoryMax','MemorySwapMax','ControlGroup'])
            assert owner['InvocationID']==ready['invocation'] and str(ready['pid'])==owner['MainPID'] and owner['ActiveState']=='active'
            plan=save(KIT/'guard-plan.json',dict(schema='jetstreamer-horizon-standalone-guard-plan-v1',unit=UNIT,invocation_id=ready['invocation'],filesystem='/home/ubuntu',minimum_free_bytes=quote['minimum_free_bytes'],worker_root=str(RUN),maximum_root_physical_bytes=64<<20,maximum_worker_vmas=3500000,receipt_directory=str(guarddir)))
            gr=d['guard'];gv=[gr['path'],plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',gr['sha256']]
            cmd(gv+['--validate-plan-only'])
            systemd(GUARD,['Type=exec',f'AllowedCPUs={GUARD_CPU}',f'CPUAffinity={GUARD_CPU}','MemoryMax=1G','MemorySwapMax=0','RuntimeMaxSec=20'],gv,wait=True)
            [file]=guarddir.glob('sample-*.json');sample=json.loads(file.read_bytes())
            assert sample['producer_invocation_id']==owner['InvocationID'] and sample['plan_sha256']==plan['sha256'] and sample['guard_sha256']==gr['sha256']
            assert sample['producer_stop_enabled'] and sample['trip_reason'] is None and sample['workers']==[] and not sample['root_physical_observation']['exceeds_budget']
            save(KIT/'release.json',dict(ready=ready,guard_sample=ref(file)))
            done=until(lambda:(r if (r:=props(UNIT,['SubState','ExecMainStatus','Result','InvocationID','MainPID']))['SubState'] in ('exited','failed','dead') else None),60)
            assert done==dict(SubState='exited',ExecMainStatus='0',Result='success',InvocationID=ready['invocation'],MainPID='0'),done
        finally:
            for unit in (UNIT,GUARD):
                if props(unit,['ActiveState'])['ActiveState']=='active':cmd(['systemctl','stop',unit])
        for unit in (UNIT,GUARD):
            assert props(unit,['MainPID','ControlPID','ControlGroup','Job'])==dict(MainPID='0',ControlPID='0',ControlGroup='',Job='')
            assert not Path('/sys/fs/cgroup/system.slice',unit).exists()
        pid1=[json.loads(line) for line in cmd(['journalctl','-b','--no-pager','-o','json','_PID=1','UNIT='+UNIT,'INVOCATION_ID='+owner['InvocationID']]).splitlines() if line]
        success=[row for row in pid1 if row.get('MESSAGE','').endswith('Deactivated successfully.')]
        assert len(success)==1,'exact fixture PID1 closure'
        observed=json.loads((KIT/'stdout').read_bytes())
        assert observed['invocation']==owner['InvocationID'] and observed['scope']==scope['sha256'] and observed['exit']!=0
        saved_root=RUN.stat();assert RUN.resolve()==RUN and saved_root.st_uid==1000 and not list((RUN/'output').iterdir())
        assert not any(str(RUN) in line.split()[4] for line in Path('/proc/self/mountinfo').read_text().splitlines())
        private_root=KIT/'consumed-fixture-root';assert not private_root.exists()
        RUN.rename(private_root)
        for stream in (KIT/'stdout',KIT/'stderr'):stream.chmod(0o400)
        proof=save(KIT/'verified-drain.json',dict(schema='foundation-266-successor-115133733-workerless-namespace-drain-v1',captured_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),source=b['source_revision'],fixture_scope=scope,parent=b['parent'],worker=b['worker'],producer=owner,guard_sample=ref(file),fit=admission,runner=ref(__file__),stdout=ref(KIT/'stdout'),stderr=ref(KIT/'stderr'),pid1_success_cursor=success[0]['__CURSOR'],fixture_drained=True,namespace_preflight_passed=True,worker_started=False,production_admitted=False,publication_authorized=False),0o400)
        print(json.dumps(proof))
if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='inside':inside(sys.argv[2])
    elif sys.argv[1:]==['qualify']:launch()
    else:raise SystemExit('qualify or inside SCOPE_SHA')
