"""Check the sealed generic epoch 266 node and private mounts; the execution scratch is kernel noexec."""
from pathlib import Path
from hashlib import file_digest
import datetime, fcntl, json, os, runpy, shutil, socket, stat, subprocess, sys, time

BASE=Path('/var/lib/jetstreamer')
KIT=BASE/'horizon266-115150480-retained-workerless-dec12-v1'
IMAGES=BASE/'horizon266-115121901-recorder-workerless-dec10-v1'
RUN=Path('/home/ubuntu/.jetstreamer-private/qualification-266-115150480-retained-v1')
UNIT='horizon-qualify-266-115150480-retained-namespace-dec12-v1.service'
GUARD=UNIT.replace('.service','-guard.service')
PRIOR=BASE/'horizon266-115133733-recorder-disk-v1/profile.json'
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
        assert identity(p)=={k:row[k] for k in identity(p)} and {'ro','noexec'}<=flags(p),row['kind']
        with p.open('rb') as readable:
            assert readable.fileno()>=0
    assert ref(KIT/'epoch-hashes.txt')==d['checkpoint_names']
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
    for text in ('bootstrap 115133733','115133734..=115150480','snapshot verification: 4 snapshot hash(es)','3 post-bootstrap checkpoint(s)','selected execution profile '+backend,'starting isolated solana-v1.8.11 worker '+str(w),'failed to spawn historical worker','Permission denied (os error 13)'):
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
    release=BASE/'horizon212-264-266-corrective-native-build-dec12-v1/native-roster-release.json'
    assert ref(release)['sha256']=='f68f2f1e571c92634e232f990469570f02c0435e485d2443cbe5c61d0c285e16'
    image=json.loads(release.read_bytes())['roster']
    assert ref(image['path'])==image
    path=BASE/f'horizon262-foundation-roster-266-recorder-namespace-{time.time_ns()}'
    proof=json.loads(cmd([image['path'],path,'--active-census-ready-226'],90)); c=bound(proof); cap=c['capacity']
    return proof,ref(release)
def fit(proof,release):
    c=bound(proof)
    helper=BASE/'horizon229-98994104-parent-build-dec12-v1/controls/fit.py'
    assert ref(helper)['sha256']=='417f404d6579e39df405a5f51a7b007dbeb38ad591d0ba29edf1024193a57f50'
    fitter=runpy.run_path(str(helper))
    assert ref(fitter['RELEASE'])==release
    actual=fitter['live'](c,KIT,{CPU,GUARD_CPU},3<<30,144<<20)
    return dict(census=proof,release=release,margins=actual['margins'],held_ram_fit=actual,
                minimum_free_bytes=c['capacity']['required_disk_bytes'],memory=3<<30,disk=144<<20)

def held_identity(row):
    p=Path(row['path'])
    st=p.lstat(); expected=row['fingerprint']
    assert p.resolve()==p and stat.S_ISREG(st.st_mode)
    assert dict(bytes=st.st_size,device=st.st_dev,inode=st.st_ino,
                ctime_ns=st.st_ctime_ns,mtime_ns=st.st_mtime_ns)==expected['identity'],p
    assert (st.st_mode,st.st_uid,st.st_gid,st.st_nlink)==tuple(expected[k] for k in ('mode','uid','gid','nlink')),p

def validate_closure(closed, overlap):
    required={'terminal': {'path': '/var/lib/jetstreamer/horizon266-115143762-retained-disk-dec11-v1/terminal.json', 'sha256': '20e14785155cd8ef095a74113f831d7423d261e823d080208878a492d5a022c2'}, 'completion': {'path': '/var/lib/jetstreamer/horizon266-115143762-retained-private-verification-v1/completion.json', 'sha256': '98bec4abe427eb58472f0a2ac05686f8f9f9447e6c3c6fbfe22b03f5cfe0205d'}, 'strict_overlap': {'path': '/var/lib/jetstreamer/horizon266-115143762-retained-private-verification-v1/strict-overlap.json', 'sha256': 'c0050c8ca6fd4fdbe112f31fb85ecbb5ca84126ee2eb5f0a1ffeac34b5091287'}, 'full_poh': {'path': '/var/lib/jetstreamer/horizon266-115143762-retained-private-verification-v1/poh-completion.json', 'sha256': 'd29091a32fd85c8f3bcebdd34c10e3cf80acf2823b3333140e15b4ff249c3eac'}, 'drain': {'path': '/var/lib/jetstreamer/horizon266-115143762-retained-private-verification-v1/verified-drain.json', 'sha256': '4048f21e2b03bb6f951e6df5d9730ebb61b0342be0c26fd9905b596cd906914d'}}
    assert all(closed[k]==v for k,v in required.items())
    terminal=bound(closed['terminal']);full=bound(closed['full_poh']);strict=bound(closed['strict_overlap'])
    complete=bound(closed['completion']);drain=bound(closed['drain'])
    assert drain['completion']==closed['completion'] and drain['launch']==complete['launch']==full['launch']
    assert drain['verifier_invocation']==complete['verifier_invocation']==full['verifier_invocation']=='3b6cb6a68d504db6b2345c135ab64d32'
    assert strict['successor_invocation']==terminal['invocation_id']==full['producer_invocation']==complete['producer_invocation']=='f728a5ed4df04679a59d938e4eeb4f7c'
    assert strict['successor_full_poh']==closed['full_poh'] and complete['strict_overlap']==closed['strict_overlap']
    assert strict['strict_overlap_accepted'] and full['full_poh_verified'] and complete['strict_overlap_verified'] and drain['guarded_producer_closed']
    assert overlap['all_ten_checkpoint_fields_required'] and overlap['strict_comparison_required']
    assert overlap['checkpoint']==terminal['private_output']['terminal_checkpoint']=={'accounts_hash': 'FGGSPiTbwXNWZS9ZBrx1NJuMRZnpe3gu3GqYVf88GXYo', 'bank_hash': 'G6BALiQeQYhXYfQM6Q1ZBbk1PEmEyva1mK5YMZNngPoz', 'capitalization': 512822599087768694, 'last_blockhash': 'GPnruXAywSCFNQSgdj3oLfCTVeHRsGTLXbduvrTwyQ3L', 'next_write_version': 188224526877, 'slot': 115143762, 'slot_complete': True, 'tick_height': 7369200832, 'transaction_count': 50034614610, 'write_count': 1603}
    assert overlap['intermediate_checkpoint']=={'accounts_hash': 'EXpr8NDEmUqwqofAJym25nvkvyZrmwt5i1k2PHideb6N', 'bank_hash': 'G1q6zgK3DtCYeu4sFioNGwy5zfhxhW1bTBVwL9SRw9NY', 'capitalization': 512822608603743859, 'last_blockhash': 'CAySg74t9gpKMGcsj5Z3jUnJKVzAdvwQFoZnDMjJT7JY', 'next_write_version': 188211659243, 'slot': 115139016, 'slot_complete': True, 'tick_height': 7368897088, 'transaction_count': 50031845814, 'write_count': 2793}
    assert (overlap['first'],overlap['last'],overlap['positions'],overlap['blocks'],overlap['skips'])==(115133734,115143762,10029,7400,2629)

def profile():
    binding=bound(ref(KIT/'source-binding.json'))
    accepted=BASE/'horizon266-115150480-retained-source-build-dec12-v1/accepted-build.json'
    assert binding['schema']=='foundation-266-115150480-fixture-source-binding-v1'
    assert binding['acceptance']==ref(accepted)
    proof=bound(binding['acceptance']); source=proof['proposal']
    assert source==binding['proposal'] and source['path']==str(accepted.parent/'output/source-candidate.json')
    assert proof['build_checkout_revision']=='7ed7ee0f64e40dd3946593793e034c8731c78db4'
    assert proof['tests_passed'] and proof['actual_source_validation_succeeded']
    assert proof['cgroup_drained'] and proof['pid1_success'] and proof['normal_test_count']==12
    candidate=bound(source)
    assert candidate['schema']=='foundation-266-115150480-retained-source-candidate-v1'
    assert (candidate['bootstrap_slot'],candidate['first_slot'],candidate['last_slot'],candidate['positions'],candidate['blocks'],candidate['skips'])==(115133733,115133734,115150480,16747,13200,3547)
    assert candidate['recorded_first_slot']==candidate['first_slot'] and candidate['overlap']['positions']==10029
    assert candidate['source_inputs']=={'path': '/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/266-next-115150480/retained-source-v1/source-inputs.json', 'sha256': 'ad95f08b2256763195f6ebab56a70e277f3f97bf38ce71b07238197c19cd95ac'}
    assert candidate['cursor_policy']['normalize'] is False and candidate['cursor_policy']['historical_delta_may_be_applied'] is False
    for r in candidate['held_identities']:
        held_identity(r)
    for path,digest in candidate['metadata_refs'].items():
        assert ref(path)['sha256']==digest,path
    closed=candidate['closed_predecessor']
    validate_closure(closed,candidate['overlap'])
    parent=bound(candidate['runtime_provenance']['build'])
    prior=BASE/'horizon266-115143762-retained-workerless-dec11-v2/scope.json'
    assert ref(prior)['sha256']=='a54a99ebbe4a6614e80c586b4ec7484d1d80465a6b20facf1e09f57d8a5b6dae'
    d=bound(ref(prior))['profile']
    old=d['run_root'];d['run_root']=str(RUN)
    for row in d['readonly_bindings']:
        row['destination']=str(RUN/Path(row['destination']).relative_to(old))
        assert identity(row['path'])=={k:row[k] for k in identity(row['path'])}
    assert len(d['readonly_bindings'])==5
    for field,image in [('parent','node'),('worker','worker')]:
        built=parent[field]
        deployed=candidate['runtime_provenance'][field]
        assert d[image]==built and ref(built['path'])==built
        assert ref(IMAGES/image)==deployed and deployed['sha256']==built['sha256']
    names=KIT/'epoch-hashes.txt'
    expected=[Path(d['readonly_bindings'][0]['path']).name,
              'snapshot-115139016-'+candidate['overlap']['intermediate_checkpoint']['accounts_hash']+'.tar.zst',
              'snapshot-115143762-'+candidate['overlap']['checkpoint']['accounts_hash']+'.tar.zst',
              Path(candidate['target_snapshot']['row']['metadata']['name']).name]
    assert names.read_text().splitlines()==expected
    d['environment']={k:v.replace(old,str(RUN)) for k,v in d['environment'].items()}
    d['argv']=[v.replace(old,str(RUN)).replace('115143762.jet','115150480.jet') for v in d['argv']]
    assert d['argv'][6]=='--qualification-end-slot=115143762'
    d['argv'][5]='--epoch-hashes='+str(names)
    d['argv'][6]='--qualification-end-slot=115150480'
    d.update(source=source,source_acceptance=ref(accepted),last_slot=115150480,checkpoint_names=ref(names),
             predecessor_terminal=closed['terminal'],predecessor_poh=closed['drain'],reference=candidate['cursor_policy']['cold'],
             bootstrap_custody=candidate['bootstrap_custody'],overlap=candidate['overlap'],target_provenance=candidate['target_snapshot']['authority'])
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
        mkdir(RUN)
        for name in ['ledger','input','state','output','scratch','observer']:mkdir(RUN/name)
        mkdir(index,0o555,0,0);mkdir(index/'265',0o555,0,0);mkdir(index/'266',0o555,0,0)
        for row in d['readonly_bindings']:Path(row['destination']).touch(exist_ok=False,mode=0o400)
        inst.touch(exist_ok=False,mode=0o400);guarddir=KIT/'guard'
        mkdir(guarddir,0o700,0,0)
        scope=save(KIT/'scope.json',{'schema':'foundation-266-recorder-workerless-namespace-v1','profile':d})
        binds=' '.join(f"{r['path']}:{r['destination']}" for r in d['readonly_bindings'])+' '+str(IMAGES/'worker')+':'+str(inst)
        settings=['Type=exec','RemainAfterExit=yes','User=1000','Group=1000',f'AllowedCPUs={CPU}',f'CPUAffinity={CPU}','MemoryMax=2G','MemorySwapMax=0','TasksMax=48','RuntimeMaxSec=90','KillMode=control-group','OOMPolicy=kill','PrivateNetwork=yes','NoNewPrivileges=yes','ProtectSystem=strict','ProtectHome=read-only',f'ReadWritePaths={RUN}/state {RUN}/scratch {RUN}/output {RUN}/observer',f'NoExecPaths={RUN} {RUN}/state {RUN}/scratch {RUN}/output {RUN}/observer {inst} /tmp /var/tmp '+ ' '.join(r['destination'] for r in d['readonly_bindings']),'PrivateDevices=yes',f'BindReadOnlyPaths={binds}','LimitFSIZE=16M','UMask=0077','Restart=no',f'StandardOutput=append:{KIT}/stdout',f'StandardError=append:{KIT}/stderr']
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
        proof=save(KIT/'verified-drain.json',dict(schema='foundation-266-retained-115150480-workerless-namespace-drain-v1',captured_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),source=b['source_revision'],fixture_scope=scope,parent=b['parent'],worker=b['worker'],producer=owner,guard_sample=ref(file),fit=admission,runner=ref(__file__),stdout=ref(KIT/'stdout'),stderr=ref(KIT/'stderr'),pid1_success_cursor=success[0]['__CURSOR'],fixture_drained=True,namespace_preflight_passed=True,worker_started=False,production_admitted=False,publication_authorized=False),0o400)
        print(json.dumps(proof))
if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='inside':inside(sys.argv[2])
    elif sys.argv[1:]==['qualify']:launch()
    else:raise SystemExit('qualify or inside SCOPE_SHA')
