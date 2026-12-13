"""Exact production mount plan; imports do not inspect or change the host."""
from pathlib import Path
import runpy

C = runpy.run_path(str(Path(__file__).with_name('contract.py')))
FIELDS = ('device', 'inode', 'size', 'ctime_ns', 'mtime_ns', 'uid', 'gid', 'mode')
CAPS = 'CAP_DAC_READ_SEARCH CAP_SETGID CAP_SETUID CAP_SETPCAP CAP_SYS_ADMIN'


def node_view(profile, binding):
    C['need'](profile['node'] == C['ref'](C['STATE'] / 'images/jetstreamer-node', C['NODE_SHA']), 'exact executable parent view')
    C['need'](binding['path'] == binding['destination'] == profile['node']['path'], 'parent view path')
    C['need'](binding['sha256'] == C['NODE_SHA'] and binding['kind'] == 'node-exec', 'parent view image')
    C['need'](tuple(binding[k] for k in ('size', 'uid', 'gid', 'mode')) == (profile['node_copy_bytes'], 0, 1000, 0o555), 'parent view custody')
    C['need'](all(type(binding[k]) is int for k in FIELDS), 'parent view metadata types')
    C['need'](all(binding['destination'] != row['destination'] for row in profile['readonly_bindings']), 'source must remain noexec')
    for row in profile['readonly_bindings']:
        C['need']((row['device'], row['inode']) != (binding['device'], binding['inode']), 'exec view must be a separately sealed inode')
    return binding


def properties(profile, node_binding, admitted_bindings, admitted_root=None):
    node_view(profile, node_binding)
    C['need'](len(admitted_bindings) in (0,2), 'admission and node plan must be readonly')
    admitted_root = C['STATE'] if admitted_root is None else Path(admitted_root)
    C['need'](admitted_root in (C['STATE'], C['REHEARSAL'], C['VIEW']), 'exact production or rehearsal metadata root')
    expected = {str(admitted_root / 'admitted' / name) for name in ('admission.json', 'node_plan.json')}
    if admitted_root == C['VIEW']:
        expected = set()
    C['need']({r['destination'] for r in admitted_bindings} == expected, 'exact admitted files')
    C['need'](all(r['path'] == r['destination'] and r['uid'] == 0 and not r['mode'] & 0o222 for r in admitted_bindings), 'admission custody')
    rows = profile['readonly_bindings'] + admitted_bindings
    roots = sorted({str(C['V'] / Path(r['original']['path']).relative_to(C['V']).parts[0]) for r in profile['metadata_aliases']})
    C['need'](str(C['STATE']) not in roots, 'metadata overlay must not hide production controls')
    overlays = [root + ':ro,size=1M,noswap,nosuid,nodev,noexec,mode=0755,uid=0,gid=0' for root in roots]
    overlays.append(str(C['ROOT'] / 'scratch') + ':rw,size=96G,noswap,nosuid,nodev,exec,mode=0700,uid=1000,gid=1000')
    values = dict(profile['properties'], Type='exec', User='0', Group='0', PrivateMounts='yes', MountFlags='private',
                  CapabilityBoundingSet=CAPS, AmbientCapabilities=CAPS,
                  PrivateNetwork='no', NoNewPrivileges='yes', ProtectSystem='strict', ProtectHome='read-only',
                  PrivateDevices='yes', OOMPolicy='kill', UMask='0077', TimeoutStartSec='180',
                  ReadWritePaths=str(C['ROOT']) + ' ' + str(admitted_root / 'bootstrap-proof'),
                  ReadOnlyPaths=str(admitted_root / 'tokens') + ' ' + str(admitted_root / 'admitted'),
                  BindReadOnlyPaths=' '.join(r['path'] + ':' + r['destination'] for r in rows + [node_binding])
                                    + ' ' + str(admitted_root / 'admitted'),
                  NoExecPaths=' '.join(r['destination'] for r in rows + [node_binding]) + ' ' + str(admitted_root / 'tokens')
                              + ' ' + str(admitted_root / 'admitted'),
                  TemporaryFileSystem=' '.join(overlays),
                  UnsetEnvironment='HORIZON_S3_ENDPOINT HORIZON_ACCESS_KEY_ID HORIZON_SECRET_ACCESS_KEY HORIZON_PUBLIC_BASE_URL LD_PRELOAD LD_LIBRARY_PATH')
    C['need'](profile['node']['path'] in values['NoExecPaths'].split(), 'parent starts noexec until private remount')
    if admitted_root == C['VIEW']:
        values.update(AllowedCPUs='16',CPUAffinity='16',MemoryMax=str(2<<30),TasksMax='48',
                      ReadWritePaths=str(admitted_root/'bootstrap-proof'))
    if admitted_root != C['STATE']:
        values.update(RuntimeMaxSec='90',TimeoutStartSec='60',TimeoutStopSec='20',RemainAfterExit='yes',
                      SuccessExitStatus='2',LimitFSIZE=str(4<<20),LimitCORE='0')
    return values


def validate_exec_mount(binding, row):
    C['need'](row['target'] == binding['destination'], 'exact parent file mount')
    C['need']({'ro', 'nosuid', 'nodev'} <= set(row['flags']) and 'noexec' not in row['flags'], 'parent view mount flags')
    C['need'](not any(v.startswith(('shared:', 'master:', 'propagate_from:')) for v in row['optional']), 'parent view propagation')
    return row


def observe_views(scope, binding, helper):
    """Observe only this actor's private namespace; shared by probe and producer."""
    mounts = helper['parse_mountinfo'](Path('/proc/self/mountinfo').read_text())
    helper['assert_private_propagation'](mounts)
    helper['file_mounts'](scope['profile']['file_bindings'], mounts, True)
    for row in scope['profile']['file_bindings']:
        helper['exact_metadata'](row)
    helper['exact_metadata'](binding)
    selected = [row for row in mounts if row['target'] == binding['destination']]
    C['need'](len(selected) == 1, 'exactly one parent execution view')
    validate_exec_mount(binding, selected[0])
    return selected[0]


def bootstrap_views(scope, binding, helper):
    """Enable exec on only the distinct parent inode inside the private namespace."""
    helper['exact_metadata'](binding)
    before = helper['file_mounts']([binding], helper['parse_mountinfo'](
        Path('/proc/self/mountinfo').read_text()), False)[0]
    proof = helper['bootstrap'](scope, scope['profile']['run_root'])
    helper['exact_metadata'](binding)
    helper['mount_call'](binding['destination'], helper['MS_BIND'] | helper['MS_REMOUNT']
                         | helper['MS_RDONLY'] | helper['MS_NOSUID'] | helper['MS_NODEV'])
    after = observe_views(scope, binding, helper)
    ignored = ('flags', 'optional')
    C['need']({k:v for k,v in before.items() if k not in ignored} ==
              {k:v for k,v in after.items() if k not in ignored}, 'parent mount identity changed')
    proof.update(node_exec_binding=binding, node_exec_mount_before=before, node_exec_mount=after)
    return proof
