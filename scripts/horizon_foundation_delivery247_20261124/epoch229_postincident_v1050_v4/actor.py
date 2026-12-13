"""Two private-view consumers, never a parent invocation or Initialize frame."""
import errno
import os
from pathlib import Path
import runpy
import socket
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'contract.py'))
I,M,H,KIT,UNIT,PROBE,ROOT=(C[k] for k in ('I','M','H','KIT','UNIT','PROBE','VISIBLE'))
OBS=KIT/'observer'
BOOTSTRAP=KIT/'bootstrap-proof/remount.json'


def ticks(proc):
    value=int((proc/'stat').read_text().rsplit(') ',1)[1].split()[19])
    assert value>0
    return value


def scope(sha,cpu,unit):
    assert HERE==KIT and __debug__ and os.sched_getaffinity(0)=={cpu}
    assert Path('/proc/self/cgroup').read_text().strip()=='0::/system.slice/'+unit
    assert Path('/proc/sys/kernel/random/boot_id').read_text().strip()==C['BOOT']
    s=I['read'](C['at'](KIT/'scope.json',sha))
    assert s['schema']=='foundation-229-postincident-view-scope-v4' and s['boot_id']==C['BOOT']
    assert s['profile']['unit']==UNIT and s['profile']['parent_argv_executed'] is False
    assert s['policy']==C['policy']()
    M['assert_private_namespace'](s['host_mount_namespace'],I['namespace']('/proc/self/ns/mnt'),s['boot_id'],C['BOOT'])
    return s,C['exact'](os.environ['INVOCATION_ID'],32)


def bootstrap(sha):
    s,iid=scope(sha,C['CPU'],UNIT)
    proof=M['bootstrap'](s,str(ROOT))
    proof.update(scope_sha256=sha,invocation=iid,pid=os.getpid())
    C['actor_view'](s)
    assert C['fresh_directories'](ROOT)==s['directories']
    C['record'](BOOTSTRAP,proof)
    args=M['drop_argv'](HERE/'actor.py',sha)
    os.execv(args[0],args)


def guard(sha,plan_sha,stage):
    assert os.geteuid()==0 and stage in ('before','during')
    unit=C['GUARDS'][int(stage=='during')]
    s,iid=scope(sha,C['GUARD_CPU'],unit)
    view=C['mount_view'](M['parse_mountinfo'](Path('/proc/self/mountinfo').read_text()),I['namespace'](ROOT),'guard')
    assert view['host_identity']==s['host_identity']
    plan=C['at'](KIT/'guard-plan.json',plan_sha)
    g=I['read'](plan)
    assert g==C['guardspec'](s,g['invocation_id'])
    binary=s['profile']['guard']
    assert I['ref'](binary['path'])==binary and binary['sha256']==H['GUARD_SHA']
    C['record'](KIT/'guard'/('alias-'+stage+'.json'),
                dict(scope_sha256=sha,plan=plan,view=view,unit=unit,invocation=iid,pid=os.getpid(),
                     namespace=I['namespace']('/proc/self/ns/mnt')),0o400)
    os.execv(binary['path'],[binary['path'],plan['path'],'--plan-sha256',plan_sha,'--self-sha256',binary['sha256']])


def release(phase,s,ready,child=None):
    path=KIT/(phase+'.json')
    I['until'](path.exists,20 if child is None else 4)
    ref=I['ref'](path)
    r=I['read'](ref)
    assert r['ready']==ready and r['child']==child
    assert r['sample']['path']==str(KIT/(phase+'-guard.json'))
    sample=I['read'](r['sample'])
    assert r['plan']==I['ref'](KIT/'guard-plan.json')
    assert I['read'](r['plan'])==C['guardspec'](s,ready['invocation'])
    C['guard_sample'](sample,s,dict(MainPID=str(os.getpid()),InvocationID=ready['invocation']),r['plan'],child)
    assert 0<=time.time()-sample['recorded_unix_seconds']<=12
    return ref


def observe(proc,copy):
    start=ticks(proc)
    status=M['parse_status']((proc/'status').read_text())
    M['assert_dropped_credentials'](status)
    assert int(status['PPid'])==os.getpid()
    assert (proc/'cgroup').read_text().strip()=='0::/system.slice/'+UNIT
    assert os.sched_getaffinity(int(proc.name))=={C['CPU']}
    assert I['namespace'](proc/'ns/mnt')==I['namespace']('/proc/self/ns/mnt')
    assert (proc/'cmdline').read_bytes()==os.fsencode(PROBE)+b'\0'
    fs=(proc/'exe').stat()
    assert (fs.st_dev,fs.st_ino,fs.st_size)==tuple(copy['identity'][k] for k in ('device','inode','size'))
    assert I['identity'](PROBE)==copy['identity'] and ticks(proc)==start
    return dict(pid=int(proc.name),start_ticks=start,copy=copy,parent_pid=os.getpid(),
                namespace=I['namespace'](proc/'ns/mnt'),allocated_bytes=fs.st_blocks*512,
                uid=1000,gid=1000,capabilities=0,groups=[],no_new_privileges=True)


def inside(sha):
    s,iid=scope(sha,C['CPU'],UNIT)
    assert C['fresh_directories'](ROOT)==s['directories']
    M['assert_dropped_credentials'](M['parse_status'](Path('/proc/self/status').read_text()))
    assert {name for _,name in socket.if_nameindex()}=={'lo'}
    p=s['profile']
    assert all(os.environ.get(k)==v for k,v in p['environment'].items())
    ns=I['namespace']('/proc/self/ns/mnt')
    proof=I['ref'](BOOTSTRAP)
    M['validate_proof'](I['read'](proof),s,sha,iid,os.getpid(),ns)
    for binding in C['bindings'](p):
        M['exact_metadata'](binding)
        fd=os.open(binding['destination'],os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
        try:
            assert os.fstat(fd).st_ino==binding['inode']
        finally:
            os.close(fd)
    assert I['ref'](p['node']['path'])==p['node'] and p['node']['sha256']==H['PARENT_SHA']
    ready=dict(scope_sha256=sha,invocation=iid,pid=os.getpid(),ticks=ticks(Path('/proc/self')),
               namespace=ns,view=C['actor_view'](s),remount=proof,dropped=True,private_network=True)
    C['record'](OBS/'ready.json',ready,0o400)
    before=release('before',s,ready)
    assert C['fresh_directories'](ROOT)==s['directories']
    src=p['worker_binding']
    assert M['exact_metadata'](src) and src['size']==9129360 and src['sha256']==H['WORKER_SHA']
    assert src['destination']==p['environment']['JETSTREAMER_HISTORICAL_WORKER_EPOCH229_HOURLY_DEMOTION']
    assert C['actor_view'](s)==ready['view']
    try:
        subprocess.run([src['destination']],stdin=subprocess.DEVNULL,capture_output=True,timeout=2)
    except PermissionError as error:
        assert error.errno==errno.EACCES and error.filename==src['destination']
    else:
        raise AssertionError('no kernel EACCES on the mounted input')
    start=time.monotonic()
    for directory in (PROBE.parents[2],PROBE.parents[1],PROBE.parent):
        directory.mkdir(mode=0o700)
    copy=C['WORKER']['copied_file'](src,PROBE)
    child=subprocess.Popen([str(PROBE)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        proc=Path('/proc')/str(child.pid)
        attestation=C['await_exact_exec'](lambda:C['child_sample'](child,proc,copy,p,M,ns),
                                          os.fsencode(PROBE)+bytes([0]),start+5)
        witness=observe(proc,copy)
        C['validate_attestation'](attestation,PROBE,witness['start_ticks'])
        C['record'](OBS/'child.json',witness,0o400)
        during=release('during',s,ready,witness)
        assert observe(proc,copy)==witness and child.poll() is None
        out,err=child.communicate(input=b'',timeout=max(.01,5-(time.monotonic()-start)))
        assert child.returncode==0 and out==err==b''
    finally:
        if child.poll() is None:
            child.kill()
            child.wait(timeout=2)
    elapsed=time.monotonic()-start
    assert 0<elapsed<=5 and I['identity'](PROBE)==copy['identity']
    assert I['ref'](PROBE)['sha256']==src['sha256'] and C['actor_view'](s)==ready['view']
    result=dict(schema='foundation-229-postincident-view-result-v4',ready=ready,child=witness,before=before,during=during,
                child_exec_attestation=attestation,source_errno='EACCES',stdin_bytes=0,stdout_bytes=0,stderr_bytes=0,protocol_frames=0,
                returncode=0,child_reaped=True,elapsed_seconds=elapsed,parent_started=False,
                initialize_sent=False,replay_started=False,publication_authorized=False)
    C['record'](OBS/'result.json',result,0o400)


if __name__=='__main__':
    {'bootstrap':bootstrap,'inside':inside,'guard':guard}[sys.argv[1]](*sys.argv[2:])
