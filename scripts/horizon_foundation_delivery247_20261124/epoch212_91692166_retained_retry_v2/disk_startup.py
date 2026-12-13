"""Bind the epoch 212 disk-backed namespace to the invocation’s startup guard."""

import hashlib
import stat
import json
import os
from pathlib import Path
import sys
import time

if not __debug__:
    raise RuntimeError("This launcher requires Python assertions")


# Each imported byte sequence is validated before compilation. The same
# manifest is checked against the operator checkout and the sealed assets.
HELPERS = {
    "disk_layout": "844e0de64832a271200cd73caa1110f3263625a3375dcadf61f7c72e4f937c1b",
    "epoch227_split_startup": "c6e2738e244055bfb095a8cc2c710f1402009c7cf87524d90e53c7b2f126ccb5",
    "epoch229_demotion_startup": "6a8ce44b084c2efdd3b6972b453bb63daac8333a30f4d26aa69610eed66c17bf",
    "mount_namespace": "bf3f0e981dbee5b9fbec23dc9b5767e8f0cbcb9ae7163c934c68be754fe595a6",
    "worker_exec_probe": "22548410597fef75018aa7d3da3f64f393491f79d9346e59e1b2b9bb8aaae3c2"
}


def check_helper(name, before, after, raw):
    assert name in HELPERS
    for meta in (before, after):
        assert stat.S_ISREG(meta.st_mode) and stat.S_IMODE(meta.st_mode) == 0o444
        assert (meta.st_uid, meta.st_gid, meta.st_nlink) == (0, 0, 1)
        assert meta.st_size == len(raw) and 0 < meta.st_size <= 1 << 20
    assert os.path.samestat(before, after)
    assert (before.st_ctime_ns, before.st_mtime_ns) == (after.st_ctime_ns, after.st_mtime_ns)
    assert hashlib.sha256(raw).hexdigest() == HELPERS[name], name


def checked_bytes(name):
    assert name in HELPERS
    path = Path(__file__).with_name(name + ".py")
    assert path.resolve(strict=True) == path
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NONBLOCK | os.O_NOFOLLOW), "rb") as stream:
        before = os.fstat(stream.fileno())
        assert stat.S_ISREG(before.st_mode) and 0 < before.st_size <= 1 << 20
        raw = stream.read(before.st_size + 1)
        check_helper(name, before, path.lstat(), raw)
    return raw


def sibling(name):
    from types import ModuleType
    path = Path(__file__).with_name(name + ".py")
    raw = checked_bytes(name)
    module = ModuleType(name)
    module.__file__ = str(path)
    exec(compile(raw, str(path), "exec", dont_inherit=True), module.__dict__)
    return module


def proof_directory(meta):
    assert stat.S_ISDIR(meta.st_mode) and stat.S_IMODE(meta.st_mode) == 0o2750
    assert (meta.st_uid, meta.st_gid) == (0, 1000)


def proof_file(meta):
    assert stat.S_ISREG(meta.st_mode) and stat.S_IMODE(meta.st_mode) == 0o440
    assert (meta.st_uid, meta.st_gid, meta.st_nlink) == (0, 1000, 1)


native = sibling("epoch227_split_startup")
record = sibling("epoch229_demotion_startup").record
disk_layout = sibling("disk_layout")
mount_namespace = sibling("mount_namespace")
worker_exec_probe = sibling("worker_exec_probe")

UNIT = "horizon-qualify-212-91692166-retained-disk-v2.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-212-91692166-retained-v2")
STATE = Path("/var/lib/jetstreamer/horizon212-91692166-retained-disk-dec13-v2")
GUARD = "/var/lib/jetstreamer/horizon229-98947168-scratch96-guard-v1/guard"
GUARD_SHA = "12ac337d91cc66e53c1b1038a48205cf161adf21aa7c2734316afdc18bc98da9"
PROFILE = Path("/var/lib/jetstreamer/horizon212-91692166-retained-disk-dec13-v2/profile.json")
PROFILE_SHA = "7ccac78193418352a88366e050bcd837da1054f904002a1e39d1ea6fefb17bcb"
GUARD_TIMER = "horizon-212-91692166-retained-disk-protective-v2.timer"
STARTUP_SECONDS = 90
HOME_CAP = 160 << 30

NODE = Path("/var/lib/jetstreamer/horizon212-91692166-workerless-joint-dec13-v2/node")


def scope(plan):
    assert plan["schema"] == "foundation-epoch212-91692166-retained-disk-startup-v1"
    assert plan["unit"] == UNIT
    root, state, timer, cap, node = ROOT, STATE, GUARD_TIMER, HOME_CAP, NODE
    profile_ref, profile, _ = native.read_document(state / "profile.json", 0)
    assert plan["profile"] == {"path": str(PROFILE), "sha256": PROFILE_SHA}
    assert profile_ref["sha256"] == PROFILE_SHA
    assert profile["schema"] == "foundation-epoch212-91692166-retained-disk-runtime-profile-v1"
    assert profile["unit"] == UNIT and profile["run_root"] == str(root)
    assert profile["node"]["path"] == str(node) and profile["node"]["sha256"] == plan["node_sha256"]
    assert profile["slots"] == [91635542, 91692166]
    assert profile["argv"] == plan["argv"] and profile["tmpfs_bytes"] == 0
    assert profile["disk_bytes_whole_tree"] == cap and profile["publication_authorized"] is False
    assert plan["run_root"] == str(root) and plan["argv"][0] == str(node)
    assert plan["guard_plan_path"] == str(state / "guard-plan.json")
    assert plan["release_root"] == str(state / "startup")
    assert plan["guard"] == {"path": GUARD, "sha256": GUARD_SHA}
    assert plan["maximum_root_physical_bytes"] == cap and plan["minimum_free_bytes"] > 0
    return root, state, timer, profile


def matches(sample, ready, plan):
    owner = sample["producer"]
    observation = sample["root_physical_observation"]
    healthy = (
        sample["schema"] == "jetstreamer-horizon-standalone-guard-sample-v1"
        and owner["active"] == "active"
        and owner["sub"] == "running"
        and owner["cgroup"] == f"/system.slice/{ready['unit']}"
        and owner["pid"] == ready["main_pid"]
        and owner["invocation_id"] == sample["producer_invocation_id"] == ready["producer_invocation_id"]
        and owner["restarts"] == 0
        and owner["kill_mode"] == "control-group"
        and sample["plan"] == plan["guard_plan_path"]
        and sample["guard_sha256"] == plan["guard"]["sha256"]
        and sample["workers"] == []
        and sample["producer_stop_enabled"] is True
        and sample["minimum_free_bytes"] == plan["minimum_free_bytes"]
        and sample["available_bytes"] >= plan["minimum_free_bytes"]
        and sample["maximum_root_physical_bytes"] == plan["maximum_root_physical_bytes"]
        and all(sample[key] is None for key in (
            "trip_reason", "worker_observation_error", "root_physical_observation_error"
        ))
        and observation["exceeds_budget"] is False
        and 0 <= observation["conservative_physical_bytes"] < plan["maximum_root_physical_bytes"]
    )
    return healthy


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
    assert ready["schema"] == "foundation-epoch212-91692166-retained-disk-startup-ready-v1"
    assert all(ready[key] == value for key, value in identity.items() if key != "exec_main_start_monotonic_usec")
    assert ready["runner_plan_sha256"] == plan_sha and ready["sample_path"] == str(destination)
    assert ready["asset_hashes"] == HELPERS
    assert ready["runner_sha256"] == hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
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


def execution_profile(profile):
    # These immutable documents are the same ones checked by the native
    # admission code. The production service uses the workerless metadata inode.
    assert profile['unit']==UNIT and profile['run_root']==str(ROOT)
    ref,preflight,_=native.read_document(STATE/'preflight.json',0)
    assert ref['sha256']=='971a7730557cf87e3ef7664c7b515aaeefb84812983d0f84f8d2aff63702a4b1' and preflight['profile']==dict(path=str(PROFILE),sha256=PROFILE_SHA)
    ref,compiled,_=native.read_document(STATE/'compiled-source.json',0)
    assert ref['sha256']=='4f36733026ace5b55bf86825461f8162c7ff957ff3fb84ce6b2303e62d275282'
    rows=preflight['fixture_inputs']
    mount_namespace.validate_bindings(rows,ROOT)
    assert rows[:4]==profile['readonly_bindings'] and rows[4]['sha256']==profile['checkpoint_names']['sha256']
    assert rows[4]['destination']==profile['metadata_aliases'][0]['destination']
    assert rows[5]['sha256']==profile['worker']['sha256']==compiled['worker']['sha256']
    assert profile['parent_confirmation']==compiled['parent']['confirmation']
    result=dict(profile,file_bindings=rows,phase='worker-eof',worker_binding=rows[-1],
                worker_source_identity={k:rows[-1][k] for k in worker_exec_probe.FIELDS},
                parent=compiled['parent'],execution_directory=profile['worker_execution_route']['probe_directory'])
    worker_exec_probe.policy(result)
    return result


def mount_scope(plan,profile):
    return dict(host_mount_namespace=plan['host_mount_namespace'],boot_id=plan['boot_id'],profile=execution_profile(profile))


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


def bootstrap(plan_path,plan_sha):
    assert os.geteuid()==0 and __debug__
    plan_ref,plan,_=native.read_document(plan_path,0)
    assert plan_ref['sha256']==plan_sha
    root,state,_,profile=scope(plan)
    checked_bytes("mount_namespace")
    assert Path('/proc/self/cgroup').read_text().strip()==f'0::/system.slice/{UNIT}'
    assert os.sched_getaffinity(0)==set(range(20,24))
    proof_directory((state/'bootstrap-proof').lstat())
    assert native.HEX_INVOCATION.fullmatch(os.environ['INVOCATION_ID'])
    proof=mount_namespace.bootstrap(mount_scope(plan,profile),str(root))
    proof.update(scope_sha256=plan_sha,invocation=os.environ['INVOCATION_ID'],pid=os.getpid())
    destination=state/'bootstrap-proof'/f"{os.environ['INVOCATION_ID']}.json"
    with destination.open('x') as out:
        assert (os.fstat(out.fileno()).st_uid,os.fstat(out.fileno()).st_gid)==(0,1000)
        os.fchmod(out.fileno(),0o440)
        proof_file(os.fstat(out.fileno()))
        json.dump(proof,out,sort_keys=True);out.write('\n');out.flush();os.fsync(out.fileno())
    parent=os.open(destination.parent,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(parent)
    finally:os.close(parent)
    args=['/usr/bin/setpriv','--reuid=1000','--regid=1000','--clear-groups','--bounding-set=-all','--inh-caps=-all','--ambient-caps=-all','--no-new-privs','--','/usr/bin/python3','-IB',str(Path(__file__).resolve()),'--run',str(plan_path),plan_sha]
    os.execv(args[0],args)


def dropped_mount_proof(plan,plan_sha,profile):
    mount_namespace.assert_dropped_credentials(mount_namespace.parse_status(Path('/proc/self/status').read_text()))
    invocation=os.environ['INVOCATION_ID']
    proof_directory((STATE/'bootstrap-proof').lstat())
    proof_file((STATE/'bootstrap-proof'/f'{invocation}.json').lstat())
    ref,proof,_=native.read_document(STATE/'bootstrap-proof'/f'{invocation}.json',0)
    mount_namespace.validate_proof(proof,mount_scope(plan,profile),plan_sha,invocation,os.getpid(),mount_namespace.namespace_identity())
    rows=execution_profile(profile)['file_bindings']
    mount_namespace.file_mounts(rows,mount_namespace.parse_mountinfo(Path('/proc/self/mountinfo').read_text()),True)
    for row in rows:mount_namespace.exact_metadata(row)
    return ref


def run(plan_path, plan_sha):
    """Keep the producer inert until the root-owned guard release is readable."""
    assert os.geteuid() == 1000 and __debug__
    plan_ref, plan, _ = native.read_document(plan_path, 0)
    assert plan_ref["sha256"] == plan_sha
    root, state, _, profile = scope(plan)
    remount_proof=dropped_mount_proof(plan,plan_sha,profile)
    assert all(os.environ.get(key) == value for key, value in profile["environment"].items())
    checkpoint = dict(profile["checkpoint_names"],path=profile["metadata_aliases"][0]["destination"])
    with Path(checkpoint["path"]).open("rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == checkpoint["sha256"]
    assert "--epoch-hashes=" + checkpoint["path"] in plan["argv"]
    assert plan["argv"][3] == "--verify" and "--qualification-end-slot=91692166" in plan["argv"]
    invocation = os.environ["INVOCATION_ID"]
    assert native.HEX_INVOCATION.fullmatch(invocation)
    command = plan["argv"]
    executable = Path(command[0])
    assert executable.resolve(strict=True) == executable and executable.is_file()
    with executable.open("rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == plan["node_sha256"]
    proc = Path("/proc/self")
    assert (proc / "cgroup").read_text().strip() == f"0::/system.slice/{plan['unit']}"
    destination = state / "startup" / invocation / "guard-sample.json"
    ready = {
        "schema": "foundation-epoch212-91692166-retained-disk-startup-ready-v1",
        "unit": plan["unit"], "producer_invocation_id": invocation, "main_pid": os.getpid(),
        "main_pid_start_ticks": int((proc / "stat").read_text().rsplit(") ", 1)[1].split()[19]),
        "mount_namespace_inode": (proc / "ns/mnt").stat().st_ino,
        "ready_monotonic_usec": time.monotonic_ns() // 1000, "ready_realtime_ns": time.time_ns(),
        "asset_hashes": HELPERS,
        "runner_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "runner_plan_sha256": plan_sha, "sample_path": str(destination), "worker_started": False,
        "remount_proof": remount_proof,"privileges_dropped": True,
    }
    record(root / "receipts/startup-ready.json", ready)
    deadline = ready["ready_monotonic_usec"] + STARTUP_SECONDS * 1_000_000
    while time.monotonic_ns() // 1000 < deadline:
        try:
            native.trusted_directory(destination.parent)
            sample_ref, sample, _ = native.read_document(destination, 0)
        except FileNotFoundError:
            time.sleep(0.05)
            continue
        assert matches(sample, ready, plan)
        assert ready["ready_realtime_ns"] // 1_000_000_000 <= sample["recorded_unix_seconds"] <= time.time()
        record(root / "receipts/startup-consumed.json", {"sample": sample_ref, "plan": plan_ref})
        checked_bytes("worker_exec_probe")
        proof=worker_exec_probe.execute(execution_profile(profile),plan_sha,sample_ref,mount_namespace)
        proof_path=root/'receipts/worker-execution-proof.json'
        record(proof_path,proof)
        proof_ref=native.read_document(proof_path,1000)[0]
        approval_path=destination.with_name('worker-execution-approved.json')
        while time.monotonic_ns() // 1000 < deadline:
            try:
                _,approval,_=native.read_document(approval_path,0)
            except FileNotFoundError:
                time.sleep(0.05);continue
            assert approval==dict(schema='foundation-212-worker-execution-approval-v1',unit=UNIT,producer_invocation=invocation,runner_plan_sha256=plan_sha,source_proof=proof_ref,approved=True)
            break
        else:raise RuntimeError('root did not accept the guarded worker execution proof')
        assert time.monotonic_ns() // 1000 < deadline
        Path(profile['environment']['CLOUDSDK_CONFIG']).mkdir(mode=0o700)
        assert dropped_mount_proof(plan,plan_sha,profile)==remount_proof
        os.execv(executable, command)
    raise RuntimeError("epoch 212 startup guard did not release the worker")


if __name__ == "__main__":
    assert len(sys.argv) == 4 and __debug__
    action, path, checksum = sys.argv[1:]
    if action == "--bootstrap":
        bootstrap(Path(path),checksum)
    elif action == "--issue":
        print(json.dumps(issue(Path(path), checksum), sort_keys=True))
    else:
        assert action == "--run"
        run(Path(path), checksum)
