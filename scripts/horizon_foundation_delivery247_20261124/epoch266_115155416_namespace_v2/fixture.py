"""Check the sealed generic epoch 266 node and private mounts; the execution scratch is kernel noexec."""
from pathlib import Path
from hashlib import file_digest
import datetime, fcntl, json, os, runpy, shutil, socket, stat, subprocess, sys, time

BASE=Path('/var/lib/jetstreamer')
KIT=BASE/'horizon266-115155416-retained-workerless-dec12-v2'
IMAGES=BASE/'horizon266-115121901-recorder-workerless-dec10-v1'
RUN=Path('/home/ubuntu/.jetstreamer-private/qualification-266-115155416-retained-v2')
UNIT='horizon-qualify-266-115155416-retained-namespace-dec12-v2.service'
GUARD=UNIT.replace('.service','-guard.service')
PRIOR=BASE/'horizon266-115133733-recorder-disk-v1/profile.json'
BUILD=BASE/'horizon266-115121901-generic-parent-cargo-dec10-v1/verified-drain.json'
CPU=60; GUARD_CPU=61
RELEASE=BASE/'horizon212-91671049-controls-dec12-v3-native/native-roster-release.json'
RELEASE_SHA='9cf744312d61411c613b9b4c05cbb29ee09f7e1f5e9074cca034e868cec6d7df'
FITTER=BASE/'horizon227-checkpoint-98257605-retained-fixture-tools-v1/fit.py'
FITTER_SHA='e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8'
PROJECTOR=BASE/'horizon212-91671049-controls-dec12-v3-native/account_controller.py'
PROJECTOR_SHA='8a3e00b47adfa83aa0bc4db34fca1c0c8898bef5b53cda0104ff813d296e60ab'

def inputs():
    return runpy.run_path(str(KIT/'namespace_inputs.py'))

def ref(p):
    p=Path(p)
    with p.open('rb') as f:return {'path':str(p),'sha256':file_digest(f,'sha256').hexdigest()}
def bound(r):
    assert r==ref(r['path']),r
    return json.loads(Path(r['path']).read_bytes())
def save(p,v,mode=0o440):
    with p.open('x') as f:
        os.fchmod(f.fileno(),mode)
        if os.geteuid()==0 and (os.fstat(f.fileno()).st_uid,os.fstat(f.fileno()).st_gid)!=(0,1000):os.fchown(f.fileno(),0,1000)
        json.dump(v,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
    directory=os.open(p.parent,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(directory)
    finally:os.close(directory)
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
def mounts():
    return runpy.run_path(str(KIT/'mount_namespace.py'))

def bootstrap(scope_hash):
    assert __debug__ and Path(__file__).resolve()==KIT/'fixture.py'
    assert ref(KIT/'scope.json')['sha256']==scope_hash
    scope=json.loads((KIT/'scope.json').read_bytes())
    assert scope['schema']=='foundation-266-recorder-workerless-namespace-v2'
    assert os.sched_getaffinity(0)=={CPU}
    assert Path('/proc/self/cgroup').read_text().strip()=='0::/system.slice/'+UNIT
    assert {i for _,i in socket.if_nameindex()}=={'lo'}
    helper=mounts()
    proof=helper['bootstrap'](scope,str(RUN))
    proof.update(scope_sha256=scope_hash,invocation=os.environ['INVOCATION_ID'],pid=os.getpid())
    save(KIT/'bootstrap-proof/remount.json',proof)
    # setpriv execs the same PID. The next phase refuses any residual privilege,
    # supplementary group or missing kernel no-new-privileges bit.
    argv=helper['drop_argv'](KIT/'fixture.py',scope_hash)
    os.execv(argv[0],argv)

def inside(scope_hash):
    assert ref(KIT/'scope.json')['sha256']==scope_hash
    scope=json.loads((KIT/'scope.json').read_bytes());d=scope['profile']
    helper=mounts()
    helper['assert_dropped_credentials'](helper['parse_status'](Path('/proc/self/status').read_text()))
    proof_ref=ref(KIT/'bootstrap-proof/remount.json');proof=bound(proof_ref)
    proof_stat=(KIT/'bootstrap-proof/remount.json').stat()
    assert (proof_stat.st_uid,proof_stat.st_gid,stat.S_IMODE(proof_stat.st_mode))==(0,1000,0o440)
    helper['validate_proof'](proof,scope,scope_hash,os.environ['INVOCATION_ID'],os.getpid(),helper['namespace_identity']())
    assert os.geteuid()==1000 and os.sched_getaffinity(0)=={CPU}
    assert Path('/proc/self/cgroup').read_text().strip()=='0::/system.slice/'+UNIT
    assert {i for _,i in socket.if_nameindex()}=={'lo'}
    group=Path('/sys/fs/cgroup/system.slice')/UNIT
    assert int((group/'memory.max').read_text())==2<<30 and int((group/'memory.swap.max').read_text())==0
    check=inputs()
    for row in [*d['readonly_bindings'],d['worker_binding']]:
        p=Path(row['destination'])
        check['validate_mount'](row,check['metadata'](p),flags(p))
        with p.open('rb') as readable:
            assert readable.fileno()>=0
    assert ref(KIT/'epoch-hashes.txt')==d['checkpoint_names']
    for sub in ('scratch','output','state'):
        assert {'rw','noexec'}<=flags(RUN/sub),(sub,flags(RUN/sub))
    w=RUN/'ledger/historical-worker'
    assert {'ro','noexec'}<=flags(w),flags(w)
    assert ref(w)['sha256']==d['worker']['sha256']
    assert ref(IMAGES/'node')['sha256']==d['node']['sha256']
    ready={'invocation':os.environ['INVOCATION_ID'],'scope_sha256':scope_hash,'pid':os.getpid(),'mount_namespace_inode':Path('/proc/self/ns/mnt').stat().st_ino,'remount_proof':proof_ref,'privileges_dropped':True}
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
    for text in ('bootstrap 115133733','115133734..=115155416','snapshot verification: 5 snapshot hash(es)','4 post-bootstrap checkpoint(s)','selected execution profile '+backend,'starting isolated solana-v1.8.11 worker '+str(w),'failed to spawn historical worker','Permission denied (os error 13)'):
        assert text in log,text
    attempts=[line for line in tr.splitlines() if 'execve("' in line and '/bound-worker/historical-worker"' in line]
    assert len(attempts)==1 and '= -1 EACCES' in attempts[0] and str(RUN/'scratch/.historical-runtime') in attempts[0],tr
    assert 'noexec' in flags(RUN/'scratch') and ref(w)['sha256']==d['worker']['sha256']
    print(json.dumps({'scope':scope_hash,'invocation':ready['invocation'],'exit':run.returncode,'capability':cap,'node_log':log,'worker_execve':attempts[0],
          'bound_worker_source_sha256':ref(w)['sha256'],'worker_exec_mount_noexec':True,'kernel_worker_execve_errno':'EACCES','worker_started':False,'remount_proof':proof_ref,'privileges_dropped':True}),flush=True)
def mask(s):
    out=set()
    for v in s.split(','):
        a,_,b=v.partition('-');out.update(range(int(a),int(b or a)+1))
    return out
def native_quote():
    assert ref(RELEASE)['sha256']==RELEASE_SHA
    image=bound(ref(RELEASE))['roster']
    assert ref(image['path'])==image
    path=BASE/f'horizon262-foundation-roster-266-retained-115155416-namespace-{time.time_ns()}'
    proof=json.loads(cmd([image['path'],path,'--active-census-ready-226'],90))
    bound(proof)
    return proof,ref(RELEASE)

def fit(proof,release):
    assert release==dict(path=str(RELEASE),sha256=RELEASE_SHA)
    basis=bound(proof)
    assert ref(FITTER)['sha256']==FITTER_SHA and ref(PROJECTOR)['sha256']==PROJECTOR_SHA
    fitter=runpy.run_path(str(FITTER))
    # This is the identical full fitter and registered-controller projection used
    # by the qualified E212 native build. Only the separately pinned roster is new.
    fitter['live'].__globals__['KIT']=FITTER.parent
    project=runpy.run_path(str(PROJECTOR))['projected']
    snapshot,initial=project(basis)
    assert snapshot['capacity']==basis['capacity']
    actual=fitter['live'](snapshot,KIT,{CPU,GUARD_CPU},3<<30,144<<20)
    assert project(basis)[1]==initial
    actual['registered_controller_227']=initial
    return dict(census=proof,release=release,margins=actual['margins'],held_ram_fit=actual,
                minimum_free_bytes=basis['capacity']['required_disk_bytes'],memory=3<<30,disk=144<<20)

def profile():
    check=inputs()
    binding=check['bound'](ref(KIT/'source-binding.json'))
    repair=check['validate_failure_binding'](check['bound'](ref(KIT/'failure-binding.json')))
    candidate=check['check_acceptance'](binding)
    check['validate_candidate'](candidate)
    check['read_closure'](candidate)
    for row in candidate['held_identities']:
        check['validate_identity'](row,check['metadata'](row['path']))
    for path,digest in candidate['metadata_refs'].items():
        assert check['reference'](path,immutable=False)[0]['sha256']==digest,path
    parent=bound(candidate['runtime_provenance']['build'])
    prior=BASE/'horizon266-115150480-retained-workerless-dec12-v1/scope.json'
    assert ref(prior)['sha256']=='92305a5d69455854c041a2b7dec268d780ee44fdc241a506e739926957f9a347'
    d=bound(ref(prior))['profile']
    old=d['run_root'];d['run_root']=str(RUN)
    rows=[]
    for original in candidate['held_identities']:
        row=dict(original)
        row['destination']=str(RUN/Path(original['destination']).relative_to(old))
        rows.append(row)
    # Preserve the qualified five common inputs plus the separate worker mount.
    assert len(d['readonly_bindings'])==5
    for old_row,row in zip(d['readonly_bindings'],rows[:5]):
        assert all(row[k]==(str(RUN/Path(v).relative_to(old)) if k=='destination' else v) for k,v in old_row.items())
    worker=rows[-1]
    assert worker['kind']=='worker' and worker['path']==str(IMAGES/'worker') and worker['destination']==str(RUN/'ledger/historical-worker')
    d['readonly_bindings']=rows[:5];d['worker_binding']=worker
    for field,image in [('parent','node'),('worker','worker')]:
        built=parent[field];deployed=candidate['runtime_provenance'][field]
        assert d[image]==built and ref(built['path'])==built
        assert ref(IMAGES/image)==deployed and deployed['sha256']==built['sha256']
    assert worker['sha256']==d['worker']['sha256']
    names=KIT/'epoch-hashes.txt';overlap=candidate['overlap']
    expected=[Path(rows[0]['path']).name,
              'snapshot-115139016-'+overlap['older_intermediate_checkpoint']['accounts_hash']+'.tar.zst',
              'snapshot-115143762-'+overlap['intermediate_checkpoint']['accounts_hash']+'.tar.zst',
              'snapshot-115150480-'+overlap['checkpoint']['accounts_hash']+'.tar.zst',
              Path(candidate['target_snapshot']['row']['metadata']['name']).name]
    assert names.read_text().splitlines()==expected
    assert ref(names)['sha256']==candidate['checkpoint_names']['sha256']=='8aafa09571afe6c6d4533f029824e4dd8289ab1c9ba16ec66b5e41cea8803f55'
    d['environment']={k:v.replace(old,str(RUN)) for k,v in d['environment'].items()}
    d['argv']=[v.replace(old,str(RUN)).replace('115150480.jet','115155416.jet') for v in d['argv']]
    assert d['argv'][6]=='--qualification-end-slot=115150480'
    d['argv'][5]='--epoch-hashes='+str(names)
    d['argv'][6]='--qualification-end-slot=115155416'
    assert d['argv'][7]=='--horizon-output='+str(RUN/'output/epoch-266-slots-115133734-115155416.jet')
    closed=candidate['closed_predecessor']
    d.update(source=binding['proposal'],source_acceptance=binding['acceptance'],last_slot=115155416,checkpoint_names=ref(names),
             predecessor_terminal=closed['terminal'],predecessor_poh=closed['drain'],reference=candidate['cursor_policy']['cold'],
             bootstrap_custody=candidate['bootstrap_custody'],overlap=overlap,target_provenance=candidate['target_snapshot']['authority'])
    d['namespace_repair']=ref(KIT/'failure-binding.json')
    assert repair['source_binding']==ref(BASE/'horizon266-115155416-retained-workerless-dec12-v1/source-binding.json')
    assert check['bound'](repair['source_binding'])==binding
    return d

def launch():
    assert os.geteuid()==0 and __debug__
    assert Path(__file__).resolve()==KIT/'fixture.py'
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
        check=inputs()
        for row in [*d['readonly_bindings'],d['worker_binding']]:
            check['validate_identity'](row,check['metadata'](row['path']))
        mkdir(RUN)
        for name in ['ledger','input','state','output','scratch','observer']:mkdir(RUN/name)
        mkdir(index,0o555,0,0);mkdir(index/'265',0o555,0,0);mkdir(index/'266',0o555,0,0)
        for row in d['readonly_bindings']:Path(row['destination']).touch(exist_ok=False,mode=0o400)
        inst.touch(exist_ok=False,mode=0o400);guarddir=KIT/'guard'
        mkdir(guarddir,0o700,0,0)
        mkdir(KIT/'bootstrap-proof',0o2750,0,1000)
        helper=mounts()
        host_namespace=helper['namespace_identity']('/proc/1/ns/mnt')
        assert host_namespace==helper['namespace_identity'](),'launcher is not in PID1 mount namespace'
        scope=save(KIT/'scope.json',{'schema':'foundation-266-recorder-workerless-namespace-v2','profile':d,
                   'host_mount_namespace':host_namespace,'boot_id':Path('/proc/sys/kernel/random/boot_id').read_text().strip()})
        binds=' '.join(f"{r['path']}:{r['destination']}" for r in d['readonly_bindings'])+' '+str(IMAGES/'worker')+':'+str(inst)
        settings=['Type=exec','RemainAfterExit=yes','User=0','Group=0','PrivateMounts=yes','CapabilityBoundingSet='+helper['CAPABILITY_NAMES'],'AmbientCapabilities='+helper['CAPABILITY_NAMES'],f'AllowedCPUs={CPU}',f'CPUAffinity={CPU}','MemoryMax=2G','MemorySwapMax=0','TasksMax=48','RuntimeMaxSec=90','KillMode=control-group','OOMPolicy=kill','PrivateNetwork=yes','NoNewPrivileges=yes','ProtectSystem=strict','ProtectHome=read-only',f'ReadWritePaths={RUN}/state {RUN}/scratch {RUN}/output {RUN}/observer {KIT}/bootstrap-proof',f'NoExecPaths={RUN} {RUN}/state {RUN}/scratch {RUN}/output {RUN}/observer {inst} /tmp /var/tmp '+ ' '.join(r['destination'] for r in d['readonly_bindings']),'PrivateDevices=yes',f'BindReadOnlyPaths={binds}','LimitFSIZE=16M','UMask=0077','Restart=no',f'StandardOutput=append:{KIT}/stdout',f'StandardError=append:{KIT}/stderr']
        try:
            systemd(UNIT,settings,['/usr/bin/python3','-IB',__file__,'bootstrap',scope['sha256']])
            rpath=RUN/'observer/ready.json';ready=until(lambda:json.loads(rpath.read_bytes()) if rpath.is_file() else None,15)
            owner=props(UNIT,['ActiveState','InvocationID','MainPID','AllowedCPUs','MemoryMax','MemorySwapMax','ControlGroup'])
            assert ready['privileges_dropped'] is True and ready['remount_proof']==ref(KIT/'bootstrap-proof/remount.json')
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
        proof=save(KIT/'verified-drain.json',dict(schema='foundation-266-retained-115155416-workerless-namespace-drain-v2',captured_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),source=b['source_revision'],fixture_scope=scope,parent=b['parent'],worker=b['worker'],producer=owner,guard_sample=ref(file),fit=admission,runner=ref(__file__),mount_helper=ref(KIT/'mount_namespace.py'),repair_binding=ref(KIT/'failure-binding.json'),remount_proof=ref(KIT/'bootstrap-proof/remount.json'),privileges_dropped=True,stdout=ref(KIT/'stdout'),stderr=ref(KIT/'stderr'),pid1_success_cursor=success[0]['__CURSOR'],fixture_drained=True,namespace_preflight_passed=True,worker_started=False,production_admitted=False,publication_authorized=False),0o400)
        print(json.dumps(proof))
if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='bootstrap':bootstrap(sys.argv[2])
    elif len(sys.argv)==3 and sys.argv[1]=='inside':inside(sys.argv[2])
    elif sys.argv[1:]==['qualify']:launch()
    else:raise SystemExit('qualify or bootstrap/inside SCOPE_SHA')
