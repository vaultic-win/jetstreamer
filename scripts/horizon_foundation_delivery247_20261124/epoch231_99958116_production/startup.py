"""Production actor source. Only an independently admitted guarded service may call it.

This file is not a launcher. It cannot obtain a fit, create an admission, release
a guard, or deploy itself. Its exact source and namespace still require root's
separate production qualification before any service uses it.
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
C = runpy.run_path(str(HERE / 'contract.py'))
N = runpy.run_path(str(HERE / 'namespace.py'))


def read(reference, limit=1 << 20):
    p = Path(reference['path'])
    s = p.lstat()
    C['need'](p.resolve() == p and stat.S_ISREG(s.st_mode) and s.st_nlink == 1 and s.st_uid == 0
              and not s.st_mode & 0o222 and s.st_size <= limit, 'sealed metadata required')
    raw = p.read_bytes()
    a = p.lstat()
    C['need']((s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns) ==
              (a.st_dev, a.st_ino, a.st_size, a.st_mtime_ns, a.st_ctime_ns), 'metadata changed while reading')
    C['need'](hashlib.sha256(raw).hexdigest() == reference['sha256'], 'metadata digest')
    return json.loads(raw)


def write_proof(path, value):
    raw = C['encode'](value)
    with path.open('xb') as f:
        info = os.fstat(f.fileno())
        C['need']((info.st_uid, info.st_gid) == (0, 1000), 'bootstrap proof requires prepared setgid directory')
        os.fchmod(f.fileno(), 0o440)
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def scope(digest):
    C['need'](__debug__ and re.fullmatch('[0-9a-f]{64}', digest), 'checked Python and scope digest required')
    reference = C['ref'](C['STATE'] / 'admitted/startup.json', digest)
    s = read(reference)
    C['need'](s['schema'] == 'foundation-231-99958116-guarded-startup-v1', 'startup schema')
    C['need'](s['production_profile'] == C['PROFILE'], 'exact closed-source production profile')
    p = read(s['production_profile'])
    C['need'](p['unit'] == C['UNIT'] and p['run_root'] == str(C['ROOT']) and p['source'] == C['SOURCE'], 'producer scope')
    C['need'](s['mount_helper']['sha256'] == C['MOUNT_HELPER_SHA'], 'qualified mount helper')
    C['need'](s['actor'] == C['ref'](str(Path(__file__).resolve()), hashlib.sha256(Path(__file__).read_bytes()).hexdigest()), 'exact startup actor')
    C['need'](s['production_profile']['path'] == str(C['STATE'] / 'profile.json'), 'production profile path')
    admission = read(s['admission'])
    C['need'](s['admission']['path'] == str(C['STATE'] / 'admitted/admission.json'), 'exact admission')
    C['need'](admission['producer_unit'] == C['UNIT'] and admission['run_root'] == str(C['ROOT'])
              and admission['first_slot'] == C['FIRST'] and admission['last_slot'] == C['LAST'], 'admitted window')
    C['need'](admission['admitted'] is True and admission['publication_authorized'] is False, 'actual private admission required')
    C['need'](admission['profile'] == s['production_profile'] and admission['node_sha256'] == C['NODE_SHA']
              and admission['worker_sha256'] == C['WORKER_SHA'], 'admitted images')
    C['need'](s['production_namespace_qualification'] == admission['production_namespace_qualification'], 'production namespace admission')
    qualification = read(s['production_namespace_qualification'])
    C['need'](qualification['profile'] == C['PROFILE'] and qualification['accepted'] is True
              and qualification['producer_drained'] is True and qualification['guard_drained'] is True
              and qualification['mounts_drained'] is True and qualification['replay_started'] is False,
              'separate production namespace qualification required')
    C['need'](qualification['node_exec_binding'] == s['node_exec_binding']
              and qualification['source_mounts_noexec'] is True and qualification['parent_view_exec_proven'] is True,
              'qualified executable view must preserve source mounts')
    C['need'](s['node_plan']['path'] == str(C['STATE'] / 'admitted/node_plan.json'), 'exact node plan')
    node_plan = read(s['node_plan'])
    C['need'](node_plan['admission'] == s['admission'] and node_plan['worker'] == p['worker'], 'node plan admission')
    expected = [p['node']['path'], '231', str(C['ROOT'] / 'ledger'), '--verify',
                '--checkpoint-continuation-plan=' + s['node_plan']['path'],
                '--checkpoint-continuation-plan-sha256=' + s['node_plan']['sha256']]
    C['need'](s['argv'] == expected and s['publication_authorized'] is False, 'exact node argv')
    C['need'](Path('/proc/self/cgroup').read_text().strip() == '0::/system.slice/' + C['UNIT'], 'actual service cgroup')
    C['need'](os.sched_getaffinity(0) == set(C['PRODUCER_CPUS']), 'actual producer cpus')
    group = Path('/sys/fs/cgroup/system.slice') / C['UNIT']
    C['need']((group / 'memory.max').read_text().strip() == str(192 << 30)
              and (group / 'memory.swap.max').read_text().strip() == '0', 'actual memory envelope')
    C['need'](all(os.environ.get(k) == v for k, v in p['environment'].items()), 'exact public execution environment')
    helper = Path(s['mount_helper']['path'])
    C['need'](hashlib.sha256(helper.read_bytes()).hexdigest() == C['MOUNT_HELPER_SHA'], 'mount helper digest')
    h = runpy.run_path(str(helper))
    N['node_view'](p, s['node_exec_binding'])
    C['need'](s['profile']['run_root'] == str(C['ROOT']), 'mount scope root')
    C['need'](s['profile']['file_bindings'][:18] == p['readonly_bindings'], 'all source views preserved')
    C['need'](len(s['profile']['file_bindings']) == 20, 'source plus two admission bindings')
    return reference, s, p, h


def token(s):
    iid = os.environ['INVOCATION_ID']
    C['need'](re.fullmatch('[0-9a-f]{32}', iid), 'actual invocation')
    path = C['STATE'] / 'tokens' / iid / 'guard-admission.json'
    raw = path.read_bytes()
    reference = C['ref'](path, hashlib.sha256(raw).hexdigest())
    t = read(reference)
    C['need'](t['epoch'] == 231 and t['unit'] == C['UNIT'] and t['invocation_id'] == iid, 'exact guarded token')
    C['need'](t['admission'] == s['admission'] and t['publication_authorized'] is False, 'token admission')
    C['need'](t['completed_guard']['Result'] == 'success' and t['completed_guard']['ExecMainStatus'] == '0', 'first guard success')
    C['need'](t['completed_guard']['MainPID'] == '0' and t['completed_guard']['ActiveState'] == 'inactive', 'first guard drained')
    C['need'](time.monotonic_ns() // 1000 < t['next_guard_monotonic_usec'], 'guard deadline passed')
    return reference


def bootstrap(digest):
    C['need'](os.geteuid() == 0, 'bootstrap must start privileged')
    reference, s, p, h = scope(digest)
    guard = token(s)
    proof = h['bootstrap'](s, str(C['ROOT']))
    node = s['node_exec_binding']
    h['exact_metadata'](node)
    # This removes noexec ONLY on the separately sealed parent view. Every
    # fixture input stays readonly,nosuid,nodev,noexec in this private namespace.
    flags = h['MS_BIND'] | h['MS_REMOUNT'] | h['MS_RDONLY'] | h['MS_NOSUID'] | h['MS_NODEV']
    h['mount_call'](node['destination'], flags)
    mounts = h['parse_mountinfo'](Path('/proc/self/mountinfo').read_text())
    h['file_mounts'](s['profile']['file_bindings'], mounts, True)
    selected = [r for r in mounts if r['target'] == node['destination']]
    C['need'](len(selected) == 1, 'one executable parent mount')
    N['validate_exec_mount'](node, selected[0])
    h['exact_metadata'](node)
    proof.update(scope_sha256=digest, invocation=os.environ['INVOCATION_ID'], pid=os.getpid(),
                 node_exec_binding=node, node_exec_mount=selected[0], guarded_token=guard)
    write_proof(C['STATE'] / 'bootstrap-proof' / (os.environ['INVOCATION_ID'] + '.json'), proof)
    argv = h['drop_argv'](str(Path(__file__).resolve()), digest)
    os.execv(argv[0], argv)


def inside(digest):
    reference, s, p, h = scope(digest)
    h['assert_dropped_credentials'](h['parse_status'](Path('/proc/self/status').read_text()))
    guard = token(s)
    path = C['STATE'] / 'bootstrap-proof' / (os.environ['INVOCATION_ID'] + '.json')
    proof = read(C['ref'](path, hashlib.sha256(path.read_bytes()).hexdigest()))
    h['validate_proof'](proof, s, digest, os.environ['INVOCATION_ID'], os.getpid(), h['namespace_identity']())
    C['need'](proof['guarded_token'] == guard, 'guard token drift')
    mounts = h['parse_mountinfo'](Path('/proc/self/mountinfo').read_text())
    h['file_mounts'](s['profile']['file_bindings'], mounts, True)
    for row in s['profile']['file_bindings']:
        h['exact_metadata'](row)
    node = s['node_exec_binding']
    h['exact_metadata'](node)
    selected = [r for r in mounts if r['target'] == node['destination']]
    C['need'](len(selected) == 1 and selected[0] == proof['node_exec_mount'], 'parent view changed')
    N['validate_exec_mount'](node, selected[0])
    with Path(node['destination']).open('rb') as f:
        C['need'](hashlib.file_digest(f, 'sha256').hexdigest() == C['NODE_SHA'], 'parent exec digest')
    C['need'](not list((C['ROOT'] / 'scratch').iterdir()), 'scratch must be empty before parent starts')
    os.execv(s['argv'][0], s['argv'])


if __name__ == '__main__':
    C['need'](len(sys.argv) == 3 and sys.argv[1] in ('bootstrap', 'inside'), 'exact actor action')
    (bootstrap if sys.argv[1] == 'bootstrap' else inside)(sys.argv[2])
