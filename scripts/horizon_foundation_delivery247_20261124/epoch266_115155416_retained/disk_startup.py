"""Bind the epoch 266 disk-backed namespace to the invocation’s startup guard."""

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import time

if not __debug__:
    raise RuntimeError("This launcher requires Python assertions")


def sibling(name):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


native = sibling("epoch227_split_startup")
record = sibling("epoch229_demotion_startup").record
disk_layout = sibling("disk_layout")
mount_namespace = sibling("mount_namespace")
worker_exec_probe = sibling("worker_exec_probe")

UNIT = "horizon-qualify-266-115155416-retained-disk-v1.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-266-115155416-retained-v2")
STATE = Path("/var/lib/jetstreamer/horizon266-115155416-retained-disk-dec12-v1")
GUARD = "/var/lib/jetstreamer/horizon229-98947168-scratch96-guard-v1/guard"
GUARD_SHA = "12ac337d91cc66e53c1b1038a48205cf161adf21aa7c2734316afdc18bc98da9"
PROFILE = Path("/var/lib/jetstreamer/horizon266-115155416-retained-disk-dec12-v1/profile.json")
PROFILE_SHA = "1d037258af4ca9e239d6c39acd6c9ed5c10ea4ef7c89aa39b408781e56eb44e2"
GUARD_TIMER = "horizon-266-115155416-retained-disk-protective-v1.timer"
STARTUP_SECONDS = 90
HOME_CAP = 192 << 30

NODE = Path("/var/lib/jetstreamer/horizon266-115121901-recorder-workerless-dec10-v1/node")


def scope(plan):
    assert plan["schema"] == "foundation-epoch266-115155416-retained-disk-startup-v1"
    assert plan["unit"] == UNIT
    root, state, timer, cap, node = ROOT, STATE, GUARD_TIMER, HOME_CAP, NODE
    profile_ref, profile, _ = native.read_document(state / "profile.json", 0)
    assert plan["profile"] == {"path": str(PROFILE), "sha256": PROFILE_SHA}
    assert profile_ref["sha256"] == PROFILE_SHA
    assert profile["schema"] == "foundation-epoch266-115155416-retained-disk-runtime-profile-v1"
    assert profile["unit"] == UNIT and profile["run_root"] == str(root)
    assert profile["node"]["path"] == str(node) and profile["node"]["sha256"] == plan["node_sha256"]
    assert profile["slots"] == [115133734, 115155416]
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
    layout = disk_layout.attest(profile, plan["unit"], invocation)
    owner = layout["owner"]
    assert disk_layout.cpu_set(owner["AllowedCPUs"]) == set(range(56, 62))
    assert os.sched_getaffinity(int(owner["MainPID"])) == set(range(56, 62))
    assert int(owner["MemoryMax"]) == profile["producer_ram_bytes"] and owner["MemorySwapMax"] == "0"
    active_timer = native.require_guard_timer(timer, plan["guard"], guard_ref)
    ready_path = root / "receipts/startup-ready.json"
    ready_ref, ready, _ = native.read_document(ready_path, 1000)
    destination = state / "startup" / invocation / "guard-sample.json"
    native.trusted_directory(destination.parent)
    assert ready["schema"] == "foundation-epoch266-115155416-retained-disk-startup-ready-v1"
    assert all(ready[key] == value for key, value in identity.items() if key != "exec_main_start_monotonic_usec")
    assert ready["runner_plan_sha256"] == plan_sha and ready["sample_path"] == str(destination)
    assert ready["runner_sha256"] == hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    assert ready["worker_started"] is False and ready['privileges_dropped'] is True
    remount_ref,remount,_=native.read_document(state/'bootstrap-proof'/f'{invocation}.json',0)
    assert ready['remount_proof']==remount_ref
    mount_namespace.validate_proof(remount,mount_scope(plan,profile),plan_sha,invocation,int(owner['MainPID']),dict(device=Path('/proc',owner['MainPID'],'ns/mnt').stat().st_dev,inode=layout['mount_namespace_inode']))
    status=mount_namespace.parse_status(Path('/proc',owner['MainPID'],'status').read_text())
    mount_namespace.assert_dropped_credentials(status)
    mount_namespace.file_mounts(profile['readonly_bindings'],mount_namespace.parse_mountinfo(Path('/proc',owner['MainPID'],'mountinfo').read_text()),True)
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
            assert disk_layout.attest(profile, plan["unit"], invocation) == layout
            return {
                "disk_layout": layout, "remount_proof":remount_ref,"privileges_dropped":True, "ready_document":ready,"remount_document":remount, "producer": identity, "timer": active_timer, "ready": ready_ref, "guard_plan": guard_ref,
                "source_sample": source, "published_sample": native.publish_sample(destination, raw),
            }
        time.sleep(0.1)
    raise RuntimeError("epoch 266 startup lease expired before a healthy whole-tree sample")


def mount_scope(plan,profile):
    namespace=dict(profile)
    namespace['readonly_bindings']=profile['readonly_bindings'][:5]
    namespace['worker_binding']=profile['readonly_bindings'][5]
    return dict(host_mount_namespace=plan['host_mount_namespace'],boot_id=plan['boot_id'],profile=namespace)


def bootstrap(plan_path,plan_sha):
    assert os.geteuid()==0 and __debug__
    plan_ref,plan,_=native.read_document(plan_path,0)
    assert plan_ref['sha256']==plan_sha
    root,state,_,profile=scope(plan)
    assert hashlib.sha256(Path(mount_namespace.__file__).read_bytes()).hexdigest()==profile['qualified_mount_helper']['sha256']
    assert Path('/proc/self/cgroup').read_text().strip()==f'0::/system.slice/{UNIT}'
    assert os.sched_getaffinity(0)==set(range(56,62))
    proof=mount_namespace.bootstrap(mount_scope(plan,profile),str(root))
    proof.update(scope_sha256=plan_sha,invocation=os.environ['INVOCATION_ID'],pid=os.getpid())
    destination=state/'bootstrap-proof'/f"{os.environ['INVOCATION_ID']}.json"
    with destination.open('x') as out:
        assert (os.fstat(out.fileno()).st_uid,os.fstat(out.fileno()).st_gid)==(0,1000)
        os.fchmod(out.fileno(),0o440)
        json.dump(proof,out,sort_keys=True);out.write('\n');out.flush();os.fsync(out.fileno())
    parent=os.open(destination.parent,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(parent)
    finally:os.close(parent)
    args=['/usr/bin/setpriv','--reuid=1000','--regid=1000','--clear-groups','--bounding-set=-all','--inh-caps=-all','--ambient-caps=-all','--no-new-privs','--','/usr/bin/python3','-IB',str(Path(__file__).resolve()),'--run',str(plan_path),plan_sha]
    os.execv(args[0],args)


def dropped_mount_proof(plan,plan_sha,profile):
    mount_namespace.assert_dropped_credentials(mount_namespace.parse_status(Path('/proc/self/status').read_text()))
    invocation=os.environ['INVOCATION_ID']
    ref,proof,_=native.read_document(STATE/'bootstrap-proof'/f'{invocation}.json',0)
    mount_namespace.validate_proof(proof,mount_scope(plan,profile),plan_sha,invocation,os.getpid(),mount_namespace.namespace_identity())
    rows=profile['readonly_bindings']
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
    checkpoint = profile["checkpoint_names"]
    with Path(checkpoint["path"]).open("rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == checkpoint["sha256"]
    assert "--epoch-hashes=" + checkpoint["path"] in plan["argv"]
    assert plan["argv"][3] == "--verify" and "--qualification-end-slot=115155416" in plan["argv"]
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
        "schema": "foundation-epoch266-115155416-retained-disk-startup-ready-v1",
        "unit": plan["unit"], "producer_invocation_id": invocation, "main_pid": os.getpid(),
        "main_pid_start_ticks": int((proc / "stat").read_text().rsplit(") ", 1)[1].split()[19]),
        "mount_namespace_inode": (proc / "ns/mnt").stat().st_ino,
        "ready_monotonic_usec": time.monotonic_ns() // 1000, "ready_realtime_ns": time.time_ns(),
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
        assert hashlib.sha256(Path(worker_exec_probe.__file__).read_bytes()).hexdigest()==profile['worker_execution_route']['probe_helper']['sha256']
        proof=worker_exec_probe.execute(profile,plan_sha,sample_ref,mount_namespace)
        proof_path=root/'receipts/worker-execution-proof.json'
        record(proof_path,proof)
        proof_ref=native.read_document(proof_path,1000)[0]
        approval_path=destination.with_name('worker-execution-approved.json')
        while time.monotonic_ns() // 1000 < deadline:
            try:
                _,approval,_=native.read_document(approval_path,0)
            except FileNotFoundError:
                time.sleep(0.05);continue
            assert approval==dict(schema='foundation-266-worker-execution-approval-v1',unit=UNIT,producer_invocation=invocation,runner_plan_sha256=plan_sha,source_proof=proof_ref,approved=True)
            break
        else:raise RuntimeError('root did not accept the guarded worker execution proof')
        assert time.monotonic_ns() // 1000 < deadline
        os.execv(executable, command)
    raise RuntimeError("epoch 266 startup guard did not release the worker")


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
