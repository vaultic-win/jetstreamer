"""Root issuer for the same PID, guard sample and canonical producer script."""
import hashlib, os, runpy, stat, time
from pathlib import Path

STATE = Path('/var/lib/jetstreamer/horizon212-91685157-retained-disk-dec12-v1')
STARTUP = STATE/'assets/disk_startup.py'
assert __debug__ and os.geteuid()==0 and hashlib.sha256(STARTUP.read_bytes()).hexdigest()=='1141a90690ecce70da27e06aed3fe98d0b1c7c8bdc76f81c32292df719c600f9'
child = runpy.run_path(str(STARTUP))
for name in ('native','disk_layout','mount_namespace','execution_profile','mount_scope','scope',
             'PROFILE','STARTUP_SECONDS','matches'):
    globals()[name]=child[name]


def mount_policy(run_root,table,readonly,readonly_dirs,expected_device):
    # Positive EOF qualification requested exactly these NoExecPaths. Each
    # directory therefore has its own bind ID even on the same ext4 volume.
    noexec={run_root/name for name in ('ledger','input','output','metadata','state')}
    assert readonly_dirs=={run_root/'ledger/compact-indexes'}
    files={path for path in readonly if path.is_relative_to(run_root)}
    assert len(files)==5 and len(readonly)==6
    expected=noexec|files|readonly_dirs|{run_root,run_root/'scratch'}
    assert {name for name in table if name.is_relative_to(run_root)}==expected
    assert len({table[name]['id'] for name in expected})==len(expected)
    for path in noexec:
        m=table[path]
        flags=set(m['mode'])
        assert {'rw','noexec'}<=flags and 'ro' not in flags and 'exec' not in flags
        assert m['fstype']=='ext4' and m['device']==expected_device and 'rw' in m['filesystem_options']
    return noexec


def attest(profile, unit, invocation):
    # The stock layout admits no nested scratch mount. The qualified E212
    # bootstrap adds one exact private executable scratch bind and two exact
    # read-only files. Retain every stock owner and inode check.
    fields=execution_profile(profile)['file_bindings']
    owner, mounts, covering, process_start = (getattr(disk_layout,x) for x in ('owner','mounts','covering','process_start'))
    cpu_set,pin=disk_layout.cpu_set,disk_layout.pin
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
    bindings = fields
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
    noexec=mount_policy(run_root,table,readonly,readonly_dirs,expected_device)
    for directory in noexec:
        assert (visible / directory.relative_to('/')).samefile(directory)
    assert set(readonly) - {path for path in readonly if path.is_relative_to(run_root)} == {Path(profile['worker']['path'])}
    actual_mounts=mount_namespace.parse_mountinfo((proc/'mountinfo').read_text())
    assert not [p for p in table if p.is_relative_to(run_root) and sum(row['target']==str(p) for row in actual_mounts)!=1]
    mount_namespace.file_mounts(fields,actual_mounts,True)
    scratch_entry=mount_namespace.scratch_mount(actual_mounts,run_root,'worker-eof')
    assert scratch_entry['mount_id']==table[scratch]['id'] and scratch_entry['mount_id']!=root_mount['id']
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
        assert covering(table, path) == table[path]
        assert 'rw' in table[path]['mode'] and 'rw' in table[path]['filesystem_options']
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
    assert owner(unit) == before and (proc / 'ns/mnt').stat().st_ino == process_ns
    assert process_start(proc) == start_ticks
    return {
        'schema': 'foundation-epoch230-99633916-disk-mount-attestation-v1',
        'owner': before,
        'mount_namespace_inode': process_ns,
        'process_start_ticks': start_ticks,
        'root_mount_id': root_mount['id'], 'private_scratch': scratch_entry,
        'filesystem': 'ext4', 'noexec_directories': {str(k):table[k]['id'] for k in noexec},
        'writable': directories,
        'readonly': copies,
    }


def issue(plan_path, plan_sha):
    """Release a held producer only after its healthy post-readiness timer sample."""
    assert os.geteuid() == 0 and __debug__
    runner_plan, plan, _ = native.read_document(plan_path, 0)
    assert runner_plan["sha256"] == plan_sha
    root, state, timer, profile = scope(plan)
    assert hashlib.sha256(Path(disk_layout.__file__).read_bytes()).hexdigest() == plan["disk_layout_sha256"]
    canonical, _, _ = native.read_document(PROFILE, 0)
    assert canonical == plan["profile"]
    guard_ref, guard, _ = native.read_document(Path(plan["guard_plan_path"]), 0)
    identity = native.producer_identity(plan["unit"])
    invocation = identity["producer_invocation_id"]
    assert guard == {
        "schema": "jetstreamer-horizon-standalone-guard-plan-v1",
        "unit": plan["unit"], "invocation_id": invocation, "filesystem": "/home/ubuntu",
        "minimum_free_bytes": plan["minimum_free_bytes"],
        "worker_root": str(root), "maximum_worker_vmas": 3_500_000,
        "maximum_root_physical_bytes": plan["maximum_root_physical_bytes"],
        "receipt_directory": str(state / "guard-receipts"),
    }
    layout = attest(profile, plan["unit"], invocation)
    owner = layout["owner"]
    assert disk_layout.cpu_set(owner["AllowedCPUs"]) == set(range(20, 24))
    assert os.sched_getaffinity(int(owner["MainPID"])) == set(range(20, 24))
    assert int(owner["MemoryMax"]) == profile["producer_ram_bytes"] and owner["MemorySwapMax"] == "0"
    active_timer = native.require_guard_timer(timer, plan["guard"], guard_ref)
    ready_path = root / "receipts/startup-ready.json"
    ready_ref, ready, _ = native.read_document(ready_path, 1000)
    destination = state / "startup" / invocation / "guard-sample.json"
    native.trusted_directory(destination.parent)
    assert ready["schema"] == "foundation-epoch212-91685157-retained-disk-startup-ready-v1"
    assert all(ready[key] == value for key, value in identity.items() if key != "exec_main_start_monotonic_usec")
    assert ready["runner_plan_sha256"] == plan_sha and ready["sample_path"] == str(destination)
    assert ready["runner_sha256"] == hashlib.sha256(STARTUP.read_bytes()).hexdigest()
    assert ready["worker_started"] is False and ready['privileges_dropped'] is True
    remount_ref,remount,_=native.read_document(state/'bootstrap-proof'/f'{invocation}.json',0)
    assert ready['remount_proof']==remount_ref
    mount_namespace.validate_proof(remount,mount_scope(plan,profile),plan_sha,invocation,int(owner['MainPID']),dict(device=Path('/proc',owner['MainPID'],'ns/mnt').stat().st_dev,inode=layout['mount_namespace_inode']))
    status=mount_namespace.parse_status(Path('/proc',owner['MainPID'],'status').read_text())
    mount_namespace.assert_dropped_credentials(status)
    mount_namespace.file_mounts(execution_profile(profile)['file_bindings'],mount_namespace.parse_mountinfo(Path('/proc',owner['MainPID'],'mountinfo').read_text()),True)
    assert ready["mount_namespace_inode"] == layout["mount_namespace_inode"]
    start = identity["exec_main_start_monotonic_usec"]
    deadline = start + STARTUP_SECONDS * 1_000_000
    assert start <= ready["ready_monotonic_usec"] < deadline

    while time.monotonic_ns() // 1000 < deadline:
        for path in (state / "guard-receipts").glob("sample-*.json"):
            sample_invocation = path.stem.removeprefix("sample-")
            assert native.HEX_INVOCATION.fullmatch(sample_invocation)
            if not native.completed_sample(active_timer["Triggers"], sample_invocation):
                continue
            source, sample, raw = native.read_document(path, 0, writable=True)
            assert sample["guard_invocation_id"] == sample_invocation
            assert sample["plan_sha256"] == guard_ref["sha256"]
            if path.stat().st_mtime_ns < ready["ready_realtime_ns"] or not matches(sample, ready, plan):
                continue
            if not ready["ready_realtime_ns"] // 1_000_000_000 <= sample["recorded_unix_seconds"] <= time.time():
                continue
            assert native.producer_identity(plan["unit"]) == identity
            assert native.require_guard_timer(timer, plan["guard"], guard_ref) == active_timer
            assert native.read_document(ready_path, 1000)[0] == ready_ref
            assert time.monotonic_ns() // 1000 < deadline
            assert attest(profile, plan["unit"], invocation) == layout
            return {
                "disk_layout": layout, "remount_proof":remount_ref,"privileges_dropped":True, "ready_document":ready,"remount_document":remount, "producer": identity, "timer": active_timer, "ready": ready_ref, "guard_plan": guard_ref,
                "source_sample": source, "published_sample": native.publish_sample(destination, raw),
            }
        time.sleep(0.1)
    raise RuntimeError("epoch 212 startup lease expired before a healthy whole-tree sample")
