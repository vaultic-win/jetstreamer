"""Run the separate E227 guarded private-copy EOF check after measured denial."""
from pathlib import Path
from hashlib import file_digest
import argparse, datetime, fcntl, json, os, re, runpy, socket, stat, subprocess, sys, time

BASE=Path('/var/lib/jetstreamer')
CODE=BASE/'horizon227-98265248-retained-worker-eof-tools-dec13-v5-after212v2'
KIT=BASE/'horizon227-98265248-retained-worker-eof-dec13-v5'
RUN=Path('/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98265248-v5-worker-eof')
UNIT='horizon-qualify-227-98265248-retained-worker-eof-dec13-v5.service'
GUARD=UNIT.replace('.service','-guard.service')
CPU=38
GUARD_CPU=41

def ref(p):
    p=Path(p)
    with p.open('rb') as f:return {'path':str(p),'sha256':file_digest(f,'sha256').hexdigest()}
def bound(r):
    assert r==ref(r['path']),r
    return json.loads(Path(r['path']).read_bytes())
def save(p,v,mode=0o440):
    # The remount helper has no CAP_CHOWN. Its one directory uses setgid 1000.
    tmp=p.with_name(f'.new-{os.getpid()}-{p.name}')
    with tmp.open('x') as f:
        if os.geteuid()==0 and os.fstat(f.fileno()).st_gid!=1000 and mode==0o440:
            os.fchown(f.fileno(),0,1000)
        json.dump(v,f,indent=2);f.write('\n');f.flush()
        os.fchmod(f.fileno(),mode);os.fsync(f.fileno())
    import ctypes
    libc=ctypes.CDLL(None,use_errno=True)
    rc=libc.renameat2(-100,os.fsencode(tmp),-100,os.fsencode(p),1)
    if rc:
        err=ctypes.get_errno()
        raise OSError(err,os.strerror(err),str(p))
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
    return runpy.run_path(str(CODE/'mount_namespace.py'))

def bootstrap(scope_hash):
    assert __debug__ and Path(__file__).resolve()==CODE/'fixture_eof.py'
    assert ref(KIT/'scope.json')['sha256']==scope_hash
    scope=json.loads((KIT/'scope.json').read_bytes())
    assert scope['schema']=='foundation-227-98265248-eof-namespace-v2'
    assert os.sched_getaffinity(0)=={CPU}
    assert Path('/proc/self/cgroup').read_text().strip()=='0::/system.slice/'+UNIT
    assert {i for _,i in socket.if_nameindex()}=={'lo'}
    helper=mounts()
    runpy.run_path(str(CODE/'host_namespace.py'))['fields'](scope['host_controller'],scope['boot_id'],scope['host_mount_namespace'],time.time_ns())
    proof=helper['bootstrap'](scope,str(RUN))
    proof.update(scope_sha256=scope_hash,invocation=os.environ['INVOCATION_ID'],pid=os.getpid())
    save(KIT/'bootstrap-proof/remount.json',proof)
    # setpriv execs the same PID. The next phase refuses any residual privilege,
    # supplementary group or missing kernel no-new-privileges bit.
    argv=helper['drop_argv'](CODE/'fixture_eof.py',scope_hash)
    os.execv(argv[0],argv)

def inside(scope_hash):
    assert __debug__ and Path(__file__).resolve()==CODE/'fixture_eof.py'
    assert ref(KIT/'scope.json')['sha256']==scope_hash
    scope=json.loads((KIT/'scope.json').read_bytes());d=scope['profile']
    assert scope['schema']=='foundation-227-98265248-eof-namespace-v2'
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
    for row in [*d['readonly_bindings'],d['worker_binding']]:
        p=Path(row['destination'])
        helper['exact_metadata'](row)
        assert helper['REQUIRED_FLAGS']<=flags(p)
        with p.open('rb') as readable:
            assert readable.fileno()>=0
    names=next(x for x in d['readonly_bindings'] if x['kind']=='checkpoint_names')
    assert ref(names['destination'])['sha256']==names['sha256']
    manifest=next(x for x in d['readonly_bindings'] if x['kind']=='predecessor_manifest')
    assert ref(manifest['destination'])['sha256']==manifest['sha256']
    for sub in ('scratch','output','state'):
        assert {'rw','noexec'}<=flags(RUN/sub),(sub,flags(RUN/sub))
    w=RUN/'ledger/historical-worker'
    assert {'ro','noexec'}<=flags(w),flags(w)
    assert ref(w)['sha256']==d['worker']['sha256']
    assert ref(d['node']['path'])==d['node']
    ready={'invocation':os.environ['INVOCATION_ID'],'scope_sha256':scope_hash,'pid':os.getpid(),'mount_namespace_inode':Path('/proc/self/ns/mnt').stat().st_ino,'remount_proof':proof_ref,'privileges_dropped':True}
    save(RUN/'observer/ready.json',ready,0o400)
    until(lambda:(KIT/'release.json').is_file(),35)
    release=json.loads((KIT/'release.json').read_bytes())
    assert release['ready']==ready
    transport=runpy.run_path(str(CODE/'guard_proof.py'))
    sample=transport['readable'](release['guard_copy'],KIT,ready,scope_hash,UNIT,release['guard_plan'],d['guard'])
    assert release['guard_sample']==release['guard_copy']['original']
    assert sample['producer_invocation_id']==ready['invocation']
    assert 0<=time.time()-sample['recorded_unix_seconds']<18
    assert sample['maximum_root_physical_bytes']==64<<20 and sample['minimum_free_bytes']==scope['floor']
    assert sample['producer_stop_enabled'] and sample['trip_reason'] is None and sample['workers']==[]
    assert not sample['root_physical_observation']['exceeds_budget']
    import types
    probe=runpy.run_path(str(CODE/'worker_exec_probe.py'))
    assert ref(CODE/'worker_exec_probe.py')==d['worker_execution_route']['probe_helper']
    proof=probe['execute'](d,scope_hash,release['guard_sample'],types.SimpleNamespace(**helper))
    probe['validate_receipt'](proof,d,scope_hash,ready['invocation'],ready['pid'])
    assert not list((RUN/'output').iterdir())
    assert time.time()-sample['recorded_unix_seconds']<18
    assert proof['producer_mount_namespace']==helper['namespace_identity']()
    print(json.dumps(dict(scope=scope_hash,invocation=ready['invocation'],exit=0,worker_started=True,
        copied_worker_eof_qualified=True,producer_pid=ready['pid'],worker_exec_proof=proof,
        remount_proof=proof_ref,privileges_dropped=True,publication_authorized=False)),flush=True)

def native_quote(selected):
    release=selected['release']
    image=bound(release)['roster']
    assert ref(image['path'])==image
    path=BASE/f'horizon262-foundation-roster-227-98265248-worker-eof-{time.time_ns()}'
    receipt=json.loads(cmd([image['path'],path,'--active-census-ready-226'],100))
    assert receipt==ref(path/'roster.json')
    return receipt


def check_deadline(selected):
    assert time.time()+90+90<selected['deadline_unix'],'capture the next routine report'


def vacant():
    for unit in (UNIT,GUARD):
        assert props(unit,['LoadState','ActiveState','Job'])==dict(LoadState='not-found',ActiveState='inactive',Job='')
        assert not Path('/sys/fs/cgroup/system.slice',unit).exists()
    for p in (RUN,KIT):
        assert not os.path.lexists(p) and p.parent.resolve(strict=True)==p.parent


def pid1(unit,iid,boot):
    assert re.fullmatch('[0-9a-f]{32}',iid) and int(iid,16)
    rows=cmd(['journalctl','-b','--no-pager','-o','json','_PID=1','UNIT='+unit,'INVOCATION_ID='+iid])
    matches=[row for row in map(json.loads,rows.splitlines()) if row.get('MESSAGE')==unit+': Deactivated successfully.']
    assert len(matches)==1
    row=matches[0]
    assert row['_PID']=='1' and row['_UID']=='0' and row['UNIT']==unit and row['INVOCATION_ID']==iid
    assert row['_BOOT_ID']==boot.replace('-','') and row['__CURSOR']
    return row['__CURSOR']


def unchanged_sources(d):
    helper=mounts()
    rows=[*d['readonly_bindings'],d['worker_binding']]
    helper['validate_bindings'](rows,RUN)
    for row in rows:
        assert helper['metadata'](row['path'])=={k:row[k] for k in helper['FIELD_NAMES']}
    for key in ('node','worker','guard'):
        p=Path(d[key]['path'])
        assert p.resolve(strict=True)==p and p.stat().st_uid==0 and not p.stat().st_mode&0o222
        assert ref(p)==d[key]


def launch(args):
    assert __debug__ and os.geteuid()==0 and Path(__file__).resolve()==CODE/'fixture_eof.py'
    selector=runpy.run_path(str(CODE/'selection.py'))
    selected,negative=selector['selection'](args.source_sha,selector['pin'](*args.report),90,args.completed253)
    previous,d=selector['eof_inputs'](args.drain_sha,negative,selected)
    selection=selected['source']
    index=RUN/'ledger/compact-indexes'
    inst=RUN/'ledger/historical-worker'
    unchanged_sources(d)
    vacant()
    check_deadline(selected)
    receipt=native_quote(selected)
    with (BASE/'horizon-seven-publication-controller-v222/cycle.lock').open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        vacant()
        assert bound(selection)==negative['source']
        assert all(ref(value['path'])==value for value in previous.values())
        basis=bound(receipt)
        fitted=selector['live'](basis,CODE,3<<30,144<<20,selected)
        quote=dict(census=receipt,release=selected['release'],selection=selected,accepted=selected['accepted'],
                   margins=fitted['margins'],held_ram_fit=fitted,minimum_free_bytes=basis['capacity']['required_disk_bytes'],
                   memory=3<<30,disk=144<<20,production_admitted=False,publication_authorized=False)
        check_deadline(selected)
        unchanged_sources(d)
        mkdir(KIT,0o750,0,1000)
        admission=save(KIT/'fit.json',quote,0o400)
        mkdir(RUN)
        for name in ['ledger','input','state','output','scratch','observer']:mkdir(RUN/name)
        mkdir(RUN/'scratch/worker-execution-proof')
        mkdir(index,0o555,0,0);mkdir(index/'226',0o555,0,0);mkdir(index/'227',0o555,0,0)
        for row in d['readonly_bindings']:Path(row['destination']).touch(exist_ok=False,mode=0o400)
        inst.touch(exist_ok=False,mode=0o400);guarddir=KIT/'guard'
        mkdir(guarddir,0o700,0,0)
        mkdir(KIT/'guard-proof-readable',0o2750,0,1000)
        mkdir(KIT/'bootstrap-proof',0o2750,0,1000)
        helper=mounts()
        host=runpy.run_path(str(CODE/'host_namespace.py'));captured=host['capture']()
        host_namespace=captured['controller_mount_namespace']
        scope=save(KIT/'scope.json',{'schema':'foundation-227-98265248-eof-namespace-v2','profile':d,
                   'host_controller':captured,'host_mount_namespace':host_namespace,'boot_id':Path('/proc/sys/kernel/random/boot_id').read_text().strip(),'negative_fixture':previous,'selection':selected,'floor':quote['minimum_free_bytes']})
        binds=' '.join(f"{r['path']}:{r['destination']}" for r in d['readonly_bindings'])+' '+d['worker']['path']+':'+str(inst)
        settings=['Type=exec','RemainAfterExit=yes','User=0','Group=0','PrivateMounts=yes','MountFlags=private','CapabilityBoundingSet='+helper['CAPABILITY_NAMES'],'AmbientCapabilities='+helper['CAPABILITY_NAMES'],f'AllowedCPUs={CPU}',f'CPUAffinity={CPU}','MemoryMax=2G','MemorySwapMax=0','TasksMax=48','RuntimeMaxSec=90','KillMode=control-group','OOMPolicy=kill','PrivateNetwork=yes','NoNewPrivileges=yes','ProtectSystem=strict','ProtectHome=read-only',f'ReadWritePaths={RUN}/state {RUN}/scratch {RUN}/output {RUN}/observer {KIT}/bootstrap-proof',f'NoExecPaths={RUN} {RUN}/state {RUN}/scratch {RUN}/output {RUN}/observer {inst} /tmp /var/tmp '+ ' '.join(r['destination'] for r in d['readonly_bindings']),'PrivateDevices=yes',f'BindReadOnlyPaths={binds}',f'ExecPaths={RUN}/scratch/worker-execution-proof','LimitFSIZE=16M','UMask=0077','Restart=no',f'StandardOutput=append:{KIT}/stdout',f'StandardError=append:{KIT}/stderr']
        check_deadline(selected)
        assert 0<=time.time()-basis['recorded_unix_seconds']<90
        assert ref(receipt['path'])==receipt and ref(selection['path'])==selection
        launch_id=None
        try:
            host['recheck'](captured)
            systemd(UNIT,settings,['/usr/bin/python3','-IB',__file__,'bootstrap',scope['sha256']])
            launch_id=props(UNIT,['InvocationID'])['InvocationID']
            assert re.fullmatch('[0-9a-f]{32}',launch_id) and int(launch_id,16)
            rpath=RUN/'observer/ready.json'
            until(lambda:rpath.is_file() and not rpath.stat().st_mode&0o222 and rpath.stat().st_size>0,15)
            ready_ref=ref(rpath)
            ready=bound(ready_ref)
            assert rpath.resolve()==rpath and rpath.stat().st_uid==1000 and rpath.stat().st_nlink==1
            assert launch_id==ready['invocation'] and ready['scope_sha256']==scope['sha256']
            owner=props(UNIT,['ActiveState','InvocationID','MainPID','AllowedCPUs','MemoryMax','MemorySwapMax','ControlGroup'])
            assert ready['privileges_dropped'] is True and ready['remount_proof']==ref(KIT/'bootstrap-proof/remount.json')
            assert owner['InvocationID']==ready['invocation'] and str(ready['pid'])==owner['MainPID'] and owner['ActiveState']=='active'
            assert owner['AllowedCPUs']==str(CPU) and owner['MemoryMax']==str(2<<30) and owner['MemorySwapMax']=='0'
            assert owner['ControlGroup']=='/system.slice/'+UNIT
            host['recheck'](captured)
            private=helper['namespace_identity']('/proc/'+str(ready['pid'])+'/ns/mnt')
            assert private['inode']==ready['mount_namespace_inode']
            helper['validate_proof'](bound(ready['remount_proof']),bound(scope),scope['sha256'],launch_id,ready['pid'],private)
            plan=save(KIT/'guard-plan.json',dict(schema='jetstreamer-horizon-standalone-guard-plan-v1',unit=UNIT,invocation_id=ready['invocation'],filesystem='/home/ubuntu',minimum_free_bytes=quote['minimum_free_bytes'],worker_root=str(RUN),maximum_root_physical_bytes=64<<20,maximum_worker_vmas=3500000,receipt_directory=str(guarddir)))
            gr=d['guard'];gv=[gr['path'],plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',gr['sha256']]
            cmd(gv+['--validate-plan-only'])
            systemd(GUARD,['Type=exec',f'AllowedCPUs={GUARD_CPU}',f'CPUAffinity={GUARD_CPU}','MemoryMax=1G','MemorySwapMax=0','RuntimeMaxSec=20'],gv,wait=True)
            [file]=guarddir.glob('sample-*.json');sample=json.loads(file.read_bytes())
            assert sample['producer_invocation_id']==owner['InvocationID'] and sample['plan_sha256']==plan['sha256'] and sample['guard_sha256']==gr['sha256']
            assert sample['producer_stop_enabled'] and sample['trip_reason'] is None and sample['workers']==[] and not sample['root_physical_observation']['exceeds_budget']
            assert props(GUARD,['MainPID','ControlPID','ControlGroup','Job'])==dict(MainPID='0',ControlPID='0',ControlGroup='',Job='')
            assert sample['maximum_root_physical_bytes']==64<<20 and sample['minimum_free_bytes']==quote['minimum_free_bytes']
            assert 0<=time.time()-sample['recorded_unix_seconds']<18
            guard_cursor=pid1(GUARD,sample['guard_invocation_id'],bound(scope)['boot_id'])
            transport=runpy.run_path(str(CODE/'guard_proof.py'))
            guard_copy=transport['create'](file,KIT,ready,scope['sha256'],UNIT,plan,gr)
            release_ref=save(KIT/'release.json',dict(ready=ready,guard_sample=ref(file),guard_plan=plan,guard_copy=guard_copy))
            done=until(lambda:(r if (r:=props(UNIT,['SubState','ExecMainStatus','Result','InvocationID','MainPID']))['SubState'] in ('exited','failed','dead') else None),60)
            assert done==dict(SubState='exited',ExecMainStatus='0',Result='success',InvocationID=ready['invocation'],MainPID='0'),done
        finally:
            # The guard is a bounded one-shot. Only stop our positively identified producer.
            active=props(UNIT,['InvocationID','ActiveState'])
            if launch_id and active['ActiveState']=='active' and active['InvocationID']==launch_id:
                cmd(['systemctl','stop',UNIT])
        for unit in (UNIT,GUARD):
            assert props(unit,['MainPID','ControlPID','ControlGroup','Job'])==dict(MainPID='0',ControlPID='0',ControlGroup='',Job='')
            assert not Path('/sys/fs/cgroup/system.slice',unit).exists()
        success=pid1(UNIT,launch_id,bound(scope)['boot_id'])
        transport['recheck'](guard_copy,KIT,ready,scope['sha256'],UNIT,plan,gr)
        observed=json.loads((KIT/'stdout').read_bytes())
        assert observed['invocation']==owner['InvocationID'] and observed['scope']==scope['sha256'] and observed['exit']==0
        probe=runpy.run_path(str(CODE/'worker_exec_probe.py'))
        probe['validate_receipt'](observed['worker_exec_proof'],d,scope['sha256'],owner['InvocationID'],int(owner['MainPID']))
        assert observed['worker_exec_proof']['guard_release']==ref(file)
        assert observed['worker_started'] is observed['copied_worker_eof_qualified'] is True
        assert observed['producer_pid']==int(owner['MainPID']) and observed['privileges_dropped'] is True
        assert observed['remount_proof']==ready['remount_proof']==ref(KIT/'bootstrap-proof/remount.json')
        assert observed['publication_authorized'] is False and observed['worker_exec_proof']['producer_mount_namespace']==private
        proof_copy=observed['worker_exec_proof']['copy']
        assert probe['identity'](proof_copy['path'])==proof_copy['identity']
        assert ref(proof_copy['path'])['sha256']==probe['WORKER_SHA']
        assert bound(scope)['profile']==d and ref(rpath)==ready_ref
        assert ref(KIT/'fit.json')==admission and bound(admission)==quote
        assert bound(selection)==negative['source'] and all(ref(p['path'])==p for p in previous.values())
        assert ref(KIT/'release.json')==release_ref and ref(file)==guard_copy['original']
        assert guard_cursor==pid1(GUARD,sample['guard_invocation_id'],bound(scope)['boot_id'])
        assert (KIT/'stderr').stat().st_size==0
        unchanged_sources(d)
        saved_root=RUN.stat();assert RUN.resolve()==RUN and saved_root.st_uid==1000 and not list((RUN/'output').iterdir())
        assert not any(str(RUN) in line.split()[4] for line in Path('/proc/self/mountinfo').read_text().splitlines())
        private_root=KIT/'consumed-fixture-root'
        assert not os.path.lexists(private_root) and KIT.stat().st_dev==saved_root.st_dev
        selector['alias']['retain'](RUN,private_root,saved_root)
        assert os.path.samestat(saved_root,private_root.stat()) and not os.path.lexists(RUN)
        for stream in (KIT/'stdout',KIT/'stderr'):
            assert stream.resolve(strict=True)==stream and stream.stat().st_nlink==1 and stream.stat().st_uid==0
            stream.chmod(0o400)
        proof=save(KIT/'verified-drain.json',dict(
            schema='foundation-227-98265248-eof-namespace-drain-v2',
            captured_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
            evidence=previous,source=d['source_revision'],fixture_scope=scope,parent=d['parent_source'],
            parent_drain=selected['parent_drain'],worker_acceptance=selected['worker_acceptance'],worker=d['worker'],
            producer=owner,guard_invocation=sample['guard_invocation_id'],guard_sample=ref(file),fit=admission,
            eof_retry=selected['eof_retry'],runner=ref(__file__),mount_helper=ref(CODE/'mount_namespace.py'),guard_helper=ref(CODE/'guard_proof.py'),
            worker_helper=ref(CODE/'worker_exec_probe.py'),source_acceptance=d['source_acceptance'],
            source_candidate=d['source'],guard_copy=guard_copy,guard_plan=plan,guard_release=release_ref,
            negative_fixture=previous['denial'],remount_proof=ref(KIT/'bootstrap-proof/remount.json'),
            privileges_dropped=True,stdout=ref(KIT/'stdout'),stderr=ref(KIT/'stderr'),
            pid1_success_cursor=success,guard_pid1_success_cursor=guard_cursor,
            consumed_root=str(private_root),consumed_root_inode=saved_root.st_ino,consumed_root_device=saved_root.st_dev,
            fixture_drained=True,producer_drained=True,guard_drained=True,namespace_preflight_passed=True,
            worker_started=True,copied_worker_eof_qualified=True,stdin_bytes_sent=0,
            replay_requested=False,initialize_request_sent=False,bank_witness=False,
            production_admitted=False,publication_authorized=False),0o400)
        print(json.dumps(dict(drain=proof,production_admitted=False,publication_authorized=False)))

def main():
    if len(sys.argv)==3 and sys.argv[1]=='bootstrap':
        return bootstrap(sys.argv[2])
    if len(sys.argv)==3 and sys.argv[1]=='inside':
        return inside(sys.argv[2])
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action',choices=('qualify',))
    ap.add_argument('--source-sha',required=True)
    ap.add_argument('--report',nargs=2,required=True,metavar=('COMPLETION','SHA'))
    ap.add_argument('--drain-sha',required=True)
    ap.add_argument('--completed253')
    launch(ap.parse_args())


if __name__=='__main__':
    main()
