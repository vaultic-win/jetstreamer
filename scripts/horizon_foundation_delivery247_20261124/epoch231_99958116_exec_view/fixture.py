"""Privileged/private bootstrap then same-PID rejected-argv parent execution.

Not a launcher: it cannot create an admission, stage the parent, start/stop a
service, collect a fit, release a guard, or accept its own terminal result.
"""
from pathlib import Path
import hashlib
import json
import os
import re
import runpy
import stat
import sys
import time

HERE = Path(__file__).resolve().parent
T = runpy.run_path(str(HERE / 'contract.py'))
C, N, need = T['C'], T['N'], T['need']
KIT = T['KIT']


def read(ref, limit=1 << 20):
    T['evidence'](ref)
    p = Path(ref['path'])
    a = p.lstat()
    need(p.resolve() == p and stat.S_ISREG(a.st_mode) and a.st_nlink == 1 and a.st_uid == 0
         and not a.st_mode & 0o222 and a.st_size <= limit, 'immutable root-owned evidence')
    raw = p.read_bytes()
    b = p.lstat()
    keys = ('st_dev','st_ino','st_size','st_mtime_ns','st_ctime_ns','st_mode','st_uid','st_gid','st_nlink')
    need(all(getattr(a,k) == getattr(b,k) for k in keys), 'evidence changed during read')
    need(hashlib.sha256(raw).hexdigest() == ref['sha256'], 'evidence SHA-256')
    return json.loads(raw)


def ref(path):
    raw = Path(path).read_bytes()
    need(len(raw) <= 1 << 20, 'small fixture metadata')
    return C['ref'](path, hashlib.sha256(raw).hexdigest())


def own_namespace(path):
    m = Path(path).stat()
    return dict(device=m.st_dev,inode=m.st_ino)


def scope(digest):
    need(__debug__ and HERE == KIT and re.fullmatch('[0-9a-f]{64}',digest), 'sealed fixture location')
    s = read(C['ref'](KIT / 'scope.json',digest))
    p = read(s['profile_reference'])
    T['validate_scope'](s,p)
    need(s['actor'] == ref(HERE / 'fixture.py'), 'actor source binding')
    need(s['namespace_source'] == ref(HERE / 'production/namespace.py'), 'shared namespace source binding')
    need(s['source_contract'] == ref(HERE / 'source-contract.json'), 'compiled rejection contract')
    source = read(s['source_contract'])
    need(source['schema'] == 'foundation-231-99958116-parent-rejection-source-v1'
         and source['parent_confirmation'] == C['PARENT'] and source['parent_sha256'] == C['NODE_SHA']
         and source['parent_revision'] == C['PARENT_REVISION'] and source['argv_tail'] == [T['PROBE']]
         and source['stderr_sha256'] == hashlib.sha256(T['STDERR']).hexdigest()
         and source['normal_initialization_reached'] is False, 'qualified parent rejection source')
    a = read(s['admission'])
    T['admission'](a,s,time.monotonic_ns() // 1000)
    need(Path('/proc/self/cgroup').read_text().strip() == '0::/system.slice/' + T['UNIT'], 'actual fixture cgroup')
    need(os.sched_getaffinity(0) == {T['CPU']}, 'actual fixture cpu')
    group = Path('/sys/fs/cgroup/system.slice') / T['UNIT']
    need((group / 'memory.max').read_text().strip() == str(T['RAM'])
         and (group / 'memory.swap.max').read_text().strip() == '0', 'actual fixture limits')
    need(own_namespace('/proc/self/ns/net') == s['host_network_namespace'], 'production host-network namespace projection')
    iid = os.environ['INVOCATION_ID']
    need(re.fullmatch('[0-9a-f]{32}',iid), 'actual invocation')
    need(ref(s['mount_helper']['path']) == s['mount_helper'], 'qualified helper source')
    h = runpy.run_path(s['mount_helper']['path'])
    return s,p,h


def write(path,value,uid,gid,mode):
    raw = C['encode'](value)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, mode)
    try:
        st = os.fstat(fd)
        need((st.st_uid,st.st_gid) == (uid,gid), 'prepared proof directory identity')
        os.fchmod(fd,mode)
        view = memoryview(raw)
        while view:
            n = os.write(fd,view)
            need(n > 0, 'short proof write')
            view = view[n:]
        os.fsync(fd)
    finally:
        os.close(fd)
    fd = os.open(Path(path).parent,os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def bootstrap(digest):
    s,p,h = scope(digest)
    proof = N['bootstrap_views'](s,s['node_exec_binding'],h)
    proof.update(scope_sha256=digest,invocation=os.environ['INVOCATION_ID'],pid=os.getpid())
    write(KIT / 'bootstrap-proof/remount.json',proof,0,1000,0o440)
    argv = h['drop_argv'](str(HERE / 'fixture.py'),digest)
    os.execv(argv[0],argv)


def scratch(h):
    directory = C['ROOT'] / 'scratch'
    st = directory.lstat()
    need(directory.resolve() == directory and stat.S_ISDIR(st.st_mode)
         and (st.st_uid,st.st_gid,stat.S_IMODE(st.st_mode)) == (1000,1000,0o700), 'private scratch directory')
    rows = [r for r in h['parse_mountinfo'](Path('/proc/self/mountinfo').read_text()) if r['target'] == str(directory)]
    need(len(rows) == 1 and rows[0]['filesystem'] == 'tmpfs', 'exact scratch mount')
    row = rows[0]
    need({'rw','nosuid','nodev'} <= set(row['flags']) and not {'ro','noexec'} & set(row['flags'])
         and {'rw','noswap'} <= set(row['super_flags']), 'scratch execution/no-swap projection')
    fs = os.statvfs(directory)
    need(fs.f_blocks * fs.f_frsize == 96 << 30 and not list(directory.iterdir()), 'empty bounded scratch')
    return row


def inside(digest):
    s,p,h = scope(digest)
    h['assert_dropped_credentials'](h['parse_status'](Path('/proc/self/status').read_text()))
    proof_ref = ref(KIT / 'bootstrap-proof/remount.json')
    proof = read(proof_ref)
    h['validate_proof'](proof,s,digest,os.environ['INVOCATION_ID'],os.getpid(),h['namespace_identity']())
    view = N['observe_views'](s,s['node_exec_binding'],h)
    need(view == proof['node_exec_mount'], 'same parent mount after privilege drop')
    initial_scratch = scratch(h)
    r = dict(schema='foundation-231-99958116-parent-exec-view-ready-v1',scope_sha256=digest,
             invocation_id=os.environ['INVOCATION_ID'],pid=os.getpid(),unit=T['UNIT'],remount_proof=proof_ref,
             source_mounts_noexec=True,privileges_dropped=True,parent_exec_attempted=False,
             replay_started=False,production_actor_qualified=False,scratch_mount=initial_scratch,
             private_mount_namespace=h['namespace_identity'](),node_exec_binding=s['node_exec_binding'])
    T['ready'](r,digest)
    write(KIT / 'observer/ready.json',r,1000,1000,0o400)
    deadline = time.monotonic() + 35
    while not (KIT / 'release.json').exists():
        need(time.monotonic() < deadline, 'guard release deadline')
        time.sleep(.1)
    release_ref = ref(KIT / 'release.json')
    release = read(release_ref)
    sample = read(release['guard_sample_readable'])
    policy=read(s['guard_policy']);actual_plan=read(release['guard_plan'])
    T['guarded_release'](release,sample,r,s,time.monotonic_ns() // 1000,policy,actual_plan)
    need(N['observe_views'](s,s['node_exec_binding'],h) == view and scratch(h) == initial_scratch, 'namespace changed before exec')
    node = s['node_exec_binding']
    with Path(node['destination']).open('rb') as f:
        st = os.fstat(f.fileno())
        need((st.st_dev,st.st_ino,st.st_size,st.st_uid,st.st_gid,stat.S_IMODE(st.st_mode),st.st_nlink) ==
             (node['device'],node['inode'],node['size'],0,1000,0o555,1), 'exact immutable parent FD')
        need(hashlib.file_digest(f,'sha256').hexdigest() == C['NODE_SHA'], 'parent image SHA-256')
    h['exact_metadata'](node)
    T['guarded_release'](release,sample,r,s,time.monotonic_ns() // 1000,policy,actual_plan)
    attempt = dict(schema='foundation-231-99958116-parent-exec-view-attempt-v1',scope_sha256=digest,
                   ready=r,node_exec_binding=node,argv=s['probe_argv'],exec_same_pid=True,
                   source_mounts_noexec=True,guard_release=release_ref,guard_invocation_id=sample['guard_invocation_id'],
                   production_actor_qualified=False,replay_started=False,worker_started=False)
    # This is an attempt, never a success assertion. Only the root collector can
    # combine it with the actual exit-2 stderr and physical closure evidence.
    raw = C['encode'](attempt)
    view = memoryview(raw)
    while view:
        n = os.write(1,view)
        need(n > 0, 'short attempt write')
        view = view[n:]
    env = dict(INVOCATION_ID=r['invocation_id'],TOKIO_WORKER_THREADS='2',RAYON_NUM_THREADS='2',
               RUST_MIN_STACK='67108864',MALLOC_ARENA_MAX='2',LANG='C')
    os.execve(node['destination'],s['probe_argv'],env)


if __name__ == '__main__':
    need(len(sys.argv) == 3 and sys.argv[1] in ('bootstrap','inside'), 'exact fixture action')
    (bootstrap if sys.argv[1] == 'bootstrap' else inside)(sys.argv[2])
