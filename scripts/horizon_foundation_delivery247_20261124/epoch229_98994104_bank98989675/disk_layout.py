"""Check the read-only input bindings and ext4 allocations in a live producer namespace."""
import argparse
import json
import os
from pathlib import Path
import re
import stat
import subprocess

FIELDS = ('ActiveState,InvocationID,MainPID,ControlGroup,ExecMainStartTimestampMonotonic,'
          'AllowedCPUs,MemoryMax,MemorySwapMax,Restart,NRestarts')
ESCAPE = re.compile(r'\\([0-7]{3})')


def decode(value):
    return ESCAPE.sub(lambda match: chr(int(match[1], 8)), value)


def owner(unit):
    result = subprocess.check_output(
        ['/usr/bin/systemctl', 'show', '--property', FIELDS, unit],
        text=True,
        timeout=10,
    )
    return dict(line.split('=', 1) for line in result.splitlines())


def mounts(proc):
    entries = {}
    for raw in (proc / 'mountinfo').read_text().splitlines():
        pre, post = raw.split(' - ', 1)
        parts = pre.split()
        mount_id, _, device, origin, target, options = parts[:6]
        fstype, _, super_options = post.split()[:3]
        entries[Path(decode(target))] = {
            'id': int(mount_id),
            'device': device,
            'origin': decode(origin),
            'mode': options.split(','),
            'fstype': fstype,
            'filesystem_options': super_options.split(','),
        }
    return entries


def covering(table, path):
    return table[next(parent for parent in (path, *path.parents) if parent in table)]


def cpu_set(value):
    cpus = set()
    for group in re.split(r'[, ]+', value.strip()):
        start, delimiter, end = group.partition('-')
        cpus.update(range(int(start), int(end) + 1) if delimiter else [int(start)])
    return cpus


def process_start(proc):
    return int((proc / 'stat').read_text().rsplit(') ', 1)[1].split()[19])


def pin(meta):
    return {'device': meta.st_dev, 'inode': meta.st_ino}


def attest(profile, unit, invocation):
    before = owner(unit)
    assert before['ActiveState'] == 'active' and before['InvocationID'] == invocation, before
    assert before['ControlGroup'] == f'/system.slice/{unit}'
    assert int(before['MainPID']) > 0 and int(before['ExecMainStartTimestampMonotonic']) > 0
    proc = Path('/proc', before['MainPID'])
    assert (proc / 'cgroup').read_text().strip() == f"0::{before['ControlGroup']}"
    assert before['MemorySwapMax']=='0' and before['Restart']=='no' and before['NRestarts']=='0'
    if 'cpu_selection' in profile:
        cpus = set(profile['cpu_selection']['producer'])
        assert cpu_set(before['AllowedCPUs']) == cpus == os.sched_getaffinity(int(before['MainPID']))
        assert int(before['MemoryMax']) == profile['producer_ram_bytes']
    start_ticks = process_start(proc)
    process_ns = (proc / 'ns/mnt').stat().st_ino
    assert process_ns != Path('/proc/self/ns/mnt').stat().st_ino
    table = mounts(proc)
    bindings = profile['readonly_bindings']
    run_root = Path(profile['environment']['TMPDIR']).parent
    scratch = run_root / 'scratch'
    writable = [run_root, scratch, run_root / 'state', run_root / 'output']
    readonly = {Path(member['destination']): member for member in bindings}
    readonly_dirs = {run_root / leaf for leaf in profile.get('readonly_directories', [])}
    assert readonly_dirs <= {run_root / 'ledger/compact-indexes'}
    visible = proc / 'root'
    root_mount = covering(table, run_root)
    host_root = run_root.stat()
    expected_device = f'{os.major(host_root.st_dev)}:{os.minor(host_root.st_dev)}'
    assert root_mount['fstype'] == 'ext4' and root_mount['device'] == expected_device
    assert 'rw' in root_mount['mode'] and 'rw' in root_mount['filesystem_options']
    assert {name for name in table if name.is_relative_to(run_root)} == set(readonly) | readonly_dirs | {run_root}
    for directory in readonly_dirs:
        assert 'ro' in table[directory]['mode']
        assert table[directory]['device'] == expected_device
        assert (visible / directory.relative_to('/')).samefile(directory)
    directories = {}
    for path in writable:
        host = path.lstat()
        child = (visible / path.relative_to('/')).lstat()
        assert stat.S_ISDIR(host.st_mode) and stat.S_ISDIR(child.st_mode)
        assert pin(host) == pin(child) and child.st_dev == host_root.st_dev
        assert covering(table, path) == root_mount
        directories[str(path)] = pin(child)
    copies = {}
    for path, member in readonly.items():
        source = Path(member['path'])
        assert not source.is_relative_to(run_root)
        source_host = source.lstat()
        source_visible = (visible / source.relative_to('/')).lstat()
        dest = (visible / path.relative_to('/')).lstat()
        names = ('st_dev', 'st_ino', 'st_size', 'st_ctime_ns', 'st_mtime_ns')
        expected = tuple(member[name] for name in ('device', 'inode', 'size', 'ctime_ns', 'mtime_ns'))
        for meta in (source_host, source_visible, dest):
            assert stat.S_ISREG(meta.st_mode)
            if member.get('kind') not in ('slot-to-cid', 'cid-to-offset-and-size'):
                assert not meta.st_mode & 0o222
            assert tuple(getattr(meta, attr) for attr in names) == expected
        assert 'ro' in covering(table, source)['mode']
        assert 'ro' in table[path]['mode'] and 'rw' not in table[path]['mode']
        copies[str(path)] = pin(dest) | {'mount_id': table[path]['id']}
    trace = Path(profile['trace_directory'])
    backing = run_root / 'trace'
    assert profile['trace_backing'] == str(backing) and profile['trace_bytes_included_in_whole_tree'] is True
    assert trace.parent == run_root.parent and trace not in (run_root, backing)
    assert trace in table and table[trace]['fstype'] == 'ext4' and table[trace]['device'] == expected_device
    assert 'rw' in table[trace]['mode'] and 'rw' in table[trace]['filesystem_options']
    assert 'noexec' not in root_mount['mode'] and 'noexec' not in root_mount['filesystem_options']
    host = backing.lstat()
    child = (visible / trace.relative_to('/')).lstat()
    assert stat.S_ISDIR(host.st_mode) and stat.S_ISDIR(child.st_mode)
    assert pin(host) == pin(child) and host.st_dev == host_root.st_dev
    assert not any(p != trace and p.is_relative_to(trace) for p in table)
    for member in bindings:
        assert 'noexec' in table[Path(member['destination'])]['mode']
    directories[str(trace)] = pin(child)
    assert owner(unit) == before and (proc / 'ns/mnt').stat().st_ino == process_ns
    assert process_start(proc) == start_ticks
    return {
        'schema': 'foundation-epoch230-99633916-disk-mount-attestation-v1',
        'owner': before,
        'mount_namespace_inode': process_ns,
        'process_start_ticks': start_ticks,
        'root_mount_id': root_mount['id'],
        'filesystem': 'ext4',
        'writable': directories,
        'readonly': copies,
    }


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument('profile', type=Path)
    cli.add_argument('unit')
    cli.add_argument('invocation')
    args = cli.parse_args()
    assert __debug__
    print(json.dumps(attest(json.loads(args.profile.read_bytes()), args.unit, args.invocation), sort_keys=True))


if __name__ == '__main__':
    main()
