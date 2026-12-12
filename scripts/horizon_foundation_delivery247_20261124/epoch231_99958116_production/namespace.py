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
    C['need'](tuple(binding[k] for k in ('size', 'uid', 'gid', 'mode')) == (49_777_536, 0, 1000, 0o555), 'parent view custody')
    C['need'](all(type(binding[k]) is int for k in FIELDS), 'parent view metadata types')
    C['need'](all(binding['destination'] != row['destination'] for row in profile['readonly_bindings']), 'source must remain noexec')
    for row in profile['readonly_bindings']:
        C['need']((row['device'], row['inode']) != (binding['device'], binding['inode']), 'exec view must be a separately sealed inode')
    return binding


def properties(profile, node_binding, admitted_bindings):
    node_view(profile, node_binding)
    C['need'](len(admitted_bindings) == 2, 'admission and node plan must be readonly')
    expected = {str(C['STATE'] / 'admitted' / name) for name in ('admission.json', 'node_plan.json')}
    C['need']({r['destination'] for r in admitted_bindings} == expected, 'exact admitted files')
    C['need'](all(r['path'] == r['destination'] and r['uid'] == 0 and not r['mode'] & 0o222 for r in admitted_bindings), 'admission custody')
    rows = profile['readonly_bindings'] + admitted_bindings
    roots = sorted({str(C['V'] / Path(r['original']['path']).relative_to(C['V']).parts[0]) for r in profile['metadata_aliases']})
    C['need'](str(C['STATE']) not in roots, 'metadata overlay must not hide production controls')
    overlays = [root + ':ro,size=1M,noswap,nosuid,nodev,noexec,mode=0755,uid=0,gid=0' for root in roots]
    overlays.append(str(C['ROOT'] / 'scratch') + ':rw,size=96G,noswap,nosuid,nodev,exec,mode=0700,uid=1000,gid=1000')
    values = dict(profile['properties'], Type='exec', User='0', Group='0', PrivateMounts='yes',
                  CapabilityBoundingSet=CAPS, AmbientCapabilities=CAPS,
                  PrivateNetwork='no', NoNewPrivileges='yes', ProtectSystem='strict', ProtectHome='read-only',
                  PrivateDevices='yes', OOMPolicy='kill', UMask='0077', TimeoutStartSec='180',
                  ReadWritePaths=str(C['ROOT']) + ' ' + str(C['STATE'] / 'bootstrap-proof'),
                  ReadOnlyPaths=str(C['STATE'] / 'tokens') + ' ' + str(C['STATE'] / 'admitted'),
                  BindReadOnlyPaths=' '.join(r['path'] + ':' + r['destination'] for r in rows + [node_binding])
                                    + ' ' + str(C['STATE'] / 'admitted'),
                  NoExecPaths=' '.join(r['destination'] for r in rows) + ' ' + str(C['STATE'] / 'tokens')
                              + ' ' + str(C['STATE'] / 'admitted'),
                  TemporaryFileSystem=' '.join(overlays),
                  UnsetEnvironment='HORIZON_S3_ENDPOINT HORIZON_ACCESS_KEY_ID HORIZON_SECRET_ACCESS_KEY HORIZON_PUBLIC_BASE_URL')
    C['need'](profile['node']['path'] not in values['NoExecPaths'].split(), 'only new parent view executable')
    return values


def validate_exec_mount(binding, row):
    C['need'](row['target'] == binding['destination'], 'exact parent file mount')
    C['need']({'ro', 'nosuid', 'nodev'} <= set(row['flags']) and 'noexec' not in row['flags'], 'parent view mount flags')
    C['need'](not any(v.startswith(('shared:', 'master:', 'propagate_from:')) for v in row['optional']), 'parent view propagation')
    return row
