"""Same mount bootstrap, release barrier and exec path for both service roles."""
import os
from pathlib import Path
import runpy
import socket
import sys
import time

HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'contract.py'))
I,M,H,ROOT=(C[k] for k in ('I','M','H','VISIBLE'))
PHASE=next((p for p,v in C['FOLDERS'].items() if v==HERE),None)
OBS=HERE/'observer'
BOOTSTRAP=HERE/'bootstrap-proof/remount.json'


def ticks(proc):
    value=int((proc/'stat').read_text().rsplit(') ',1)[1].split()[19])
    assert value>0
    return value


def scope(sha,is_guard=False):
    assert PHASE and __debug__
    unit=(C['GUARDS'] if is_guard else C['UNITS'])[PHASE]
    assert os.sched_getaffinity(0)==({C['GUARD_CPU']} if is_guard else C['ACTOR_CPUS'])
    assert Path('/proc/self/cgroup').read_text().strip()=='0::/system.slice/'+unit
    assert Path('/proc/sys/kernel/random/boot_id').read_text().strip()==C['BOOT']
    s=I['read'](C['at'](HERE/'scope.json',sha))
    a=C['authorize'](s,PHASE,I['read'])
    if not is_guard:
        assert 0<=time.time_ns()-a['recorded_ns']<=90*10**9
    for name,digest in s['actor_hashes'].items():
        info=I['identity'](HERE/name)
        assert info['uid']==0 and info['mode']==0o444
        assert I['ref'](HERE/name)==C['at'](HERE/name,digest)
    M['assert_private_namespace'](s['host_mount_namespace'],I['namespace']('/proc/self/ns/mnt'),s['boot_id'],C['BOOT'])
    return s,C['exact'](os.environ['INVOCATION_ID'],32)


def bootstrap(sha):
    s,iid=scope(sha)
    proof=M['bootstrap'](s,str(ROOT))
    proof.update(scope_sha256=sha,invocation=iid,pid=os.getpid())
    C['actor_view'](s)
    assert C['fresh_directories'](ROOT)==s['directories']
    C['record'](BOOTSTRAP,proof)
    args=M['drop_argv'](HERE/'actor.py',sha)
    os.execv(args[0],args)


def guard(sha,plan_sha):
    # The producer's compiled literal is the wrong inode on the host.
    # Validate a new private, read-only root alias before every guard exec.
    assert os.geteuid()==0
    s,iid=scope(sha,True)
    rows=M['parse_mountinfo'](Path('/proc/self/mountinfo').read_text())
    view=C['mount_view'](rows,I['namespace'](ROOT),'guard')
    assert view['host_identity']==s['host_identity']==I['namespace'](C['HOST'])
    plan=C['at'](HERE/'guard-plan.json',plan_sha)
    g=I['read'](plan)
    assert g==C['guardspec'](s,g['invocation_id'])
    binary=s['profile']['guard']
    assert I['ref'](binary['path'])==binary and binary['sha256']==H['GUARD_SHA']
    C['record'](HERE/'guard-alias'/(iid+'.json'),
                dict(scope_sha256=sha,plan=plan,view=view,unit=C['GUARDS'][PHASE],invocation=iid,pid=os.getpid(),
                     namespace=I['namespace']('/proc/self/ns/mnt')),0o400)
    os.execv(binary['path'],[binary['path'],plan['path'],'--plan-sha256',plan_sha,'--self-sha256',binary['sha256']])


def inside(sha):
    s,iid=scope(sha)
    assert C['fresh_directories'](ROOT)==s['directories']
    M['assert_dropped_credentials'](M['parse_status'](Path('/proc/self/status').read_text()))
    net=I['namespace']('/proc/self/ns/net')
    private=PHASE==C['REHEARSAL']
    if private:
        assert net!=s['host_network_namespace'] and {name for _,name in socket.if_nameindex()}=={'lo'}
    else:
        assert net==s['host_network_namespace']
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
    node=p['node']
    assert I['ref'](node['path'])==node and node['sha256']==H['PARENT_SHA']
    ready=dict(scope_sha256=sha,invocation=iid,pid=os.getpid(),ticks=ticks(Path('/proc/self')),
               namespace=ns,view=C['actor_view'](s),remount=proof,dropped=True,
               private_network=private,network_namespace=net)
    C['record'](OBS/'ready.json',ready,0o400)
    path=HERE/'guard-admission.json'
    I['until'](path.exists,45)
    token=I['ref'](path)
    release=I['read'](token)
    deadline=C['validate_release'](s,sha,ready,release,I['read'])
    sample=I['read'](release['sample'])
    assert 0<=time.time()-sample['recorded_unix_seconds']<=12
    assert scope(sha)==(s,iid) and C['actor_view'](s)==ready['view']
    assert C['fresh_directories'](ROOT)==s['directories']
    assert I['ref'](node['path'])==node and I['ref'](path)==token
    assert ticks(Path('/proc/self'))==ready['ticks']
    M['assert_dropped_credentials'](M['parse_status'](Path('/proc/self/status').read_text()))
    argv=C['execution_argv'](p,PHASE)
    now=time.monotonic_ns()//1000
    assert release['clock']['observed_usec']<=now<deadline-5_000_000
    C['record'](OBS/'attempt.json',dict(release=token,scope_sha256=sha,invocation=iid,
                pid=os.getpid(),ticks=ready['ticks'],argv=argv,node=node,namespace=ns,
                recorded_usec=now,deadline_usec=deadline),0o400)
    assert time.monotonic_ns()//1000<deadline-5_000_000
    os.execv(node['path'],argv)


if __name__=='__main__':
    {'bootstrap':bootstrap,'inside':inside,'guard':guard}[sys.argv[1]](*sys.argv[2:])
