"""Run the guarded epoch 229 candidate through its exact hourly checkpoint."""

import ctypes
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import stat
import struct
import subprocess
import sys
import time


BASE = Path("/var/lib/jetstreamer")
STATE = BASE / "horizon229-hourly-transaction-demotion-v1"
QUALIFIED = BASE / "horizon229-hourly-native-split-fixture-v3"
SOURCE = {
    "path": str(BASE / "horizon229-transaction-demotion-replay-placement-v1/scope-preparation.json"),
    "sha256": "2538b15dd21776ba4bee32cdd5f3395acad91237adadce88e27bd1477cb3e538",
}
ASSETS = Path(__file__).resolve().parent
GUARD_ACCEPTANCE = BASE / "horizon229-transaction-demotion-native-guard-v1/acceptance.json"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-229-hourly-transaction-demotion-v1")
UNIT = "horizon-qualify-229-hourly-compact-transaction-demotion-v1.service"
GUARD = "horizon-229-hourly-transaction-demotion-protective-v1"
LOCK = BASE / "horizon-seven-publication-controller-v222/cycle.lock"
SUPERVISOR = "qa-229-hourly-demotion-controller-v3.service"
BOOTSTRAP, FIRST, LAST = 98939266, 98939267, 98940235
KIND = "epoch229-private-hourly-transaction-demotion"
SCRATCH = 72 << 30
HOME = 4 << 30
MEMORY = 104 << 30
ARTIFACT = ROOT / "output/epoch-229-98939267-98940235.jet"
LIBC = ctypes.CDLL(None, use_errno=True)


def ref(path):
    with path.open("rb") as stream:
        return {"path": str(path), "sha256": hashlib.file_digest(stream, "sha256").hexdigest()}


def read(reference):
    path = Path(reference["path"])
    raw = path.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == reference["sha256"], path
    return json.loads(raw)


def publish(path, raw, mode=0o400):
    pending = path.with_name(path.name + ".pending")
    with pending.open("xb") as stream:
        stream.write(raw)
        os.fchmod(stream.fileno(), mode)
        stream.flush()
        os.fsync(stream.fileno())
    os.link(pending, path)
    pending.unlink()
    directory = os.open(path.parent, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)
    return ref(path)


def document(path, row, mode=0o400):
    return publish(path, (json.dumps(row, indent=2, sort_keys=True) + "\n").encode(), mode)


def ensure_input(path, row):
    before = path.stat()
    assert path.resolve(strict=True) == path and stat.S_ISREG(before.st_mode)
    assert before.st_size == row["bytes"] and ref(path)["sha256"] == row["sha256"]
    after = path.stat()
    assert stamp(before) == stamp(after)
    return stamp(after)


def stamp(info):
    return [info.st_dev, info.st_ino, info.st_size, info.st_ctime_ns, info.st_mtime_ns]


def prepare():
    source = read(SOURCE)
    assert source["epoch"] == 229 and source["slots"] == [FIRST, LAST]
    assert source["run_root"] == str(ROOT) and source["publication_authorized"] is False
    fixture = ref(ASSETS / "startup-fixture.json")
    tested = read(fixture)
    runner = ref(ASSETS / "epoch229_demotion_startup.py")
    issuer = ref(ASSETS / "epoch227_split_startup.py")
    assert tested["schema"] == "foundation-epoch229-demotion-startup-fixture-v1"
    assert tested["runner_sha256"] == runner["sha256"] and tested["issuer_sha256"] == issuer["sha256"]
    guard_receipt = ref(GUARD_ACCEPTANCE)
    guard = read(guard_receipt)
    assert guard["schema"] == "foundation-epoch229-demotion-guard-acceptance-v1"
    assert guard["guard_unit"] == UNIT and guard["run_root"] == str(ROOT)
    assert guard["earlier_guard"] == source["guard_reference"]
    assert tested["guard"] == guard["guard"] and tested["fixture_drained"]
    assert ref(Path(tested["guard"]["path"])) == tested["guard"]
    for name in ("node", "worker", "guard_reference", "checkpoints"):
        selected = source[name]
        assert ref(Path(selected["path"])) == selected
    for row in source["inputs"]:
        assert ensure_input(Path(row["source"]["path"]), row["source"]) == row["stamp"]
    STATE.mkdir(mode=0o755)
    STATE.chmod(0o755)
    for name in ("guard-receipts", "startup"):
        (STATE / name).mkdir(mode=0o700)
    (STATE / "startup").chmod(0o755)
    ROOT.mkdir(mode=0o700)
    os.chown(ROOT, 1000, 1000)
    for name in ("scratch", "output", "receipts", "state", "ledger"):
        directory = ROOT / name
        directory.mkdir(mode=0o700)
        os.chown(directory, 1000, 1000)
    indexes = ROOT / "ledger/compact-indexes"
    indexes.mkdir(mode=0o755)
    indexes.chmod(0o755)
    for epoch in (228, 229):
        (indexes / str(epoch)).mkdir(mode=0o755)
        (indexes / str(epoch)).chmod(0o755)
    for row in source["inputs"]:
        target = Path(row["target"])
        assert target.is_relative_to(ROOT / "ledger")
        target.touch(mode=0o444, exist_ok=False)
    worker = publish(ROOT / "ledger/historical-worker", Path(source["worker"]["path"]).read_bytes(), 0o555)
    assert worker["sha256"] == source["worker"]["sha256"]
    return document(STATE / "profile.json", {
        "schema": "foundation-epoch229-hourly-demotion-profile-v1",
        "epoch": 229, "unit": UNIT, "run_root": str(ROOT), "range": [FIRST, LAST],
        "source": SOURCE, "native_acceptance": source["native_acceptance"], "node": source["node"],
        "runner": runner, "worker": worker, "guard": tested["guard"], "guard_acceptance": guard_receipt, "issuer": issuer,
        "startup_fixture": fixture, "historical_trace": False,
        "argv": source["exact_cli"], "inputs": source["inputs"], "checkpoint_names": source["checkpoints"],
        "publication_authorized": False,
    })


def props(unit, fields):
    raw = subprocess.check_output(["/usr/bin/systemctl", "show", unit, "-p", fields], text=True, timeout=8)
    return dict(line.split("=", 1) for line in raw.splitlines())


def run(*args):
    return subprocess.run(args, check=True, timeout=30)


def wait(check, seconds, failure, poll_seconds=0.1):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        result = check()
        if result:
            return result
        time.sleep(poll_seconds)
    raise RuntimeError(failure)


def pin(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        meta = os.fstat(fd)
        info = dict(line.split(":", 1) for line in Path(f"/proc/self/fdinfo/{fd}").read_text().splitlines())
        buf = ctypes.create_string_buffer(256)
        if LIBC.statx(fd, b"", 0x1000, 0x4800, buf) != 0:
            raise OSError(ctypes.get_errno(), "statx split mount")
        assert struct.unpack_from("=I", buf, 0)[0] & 0x4800 == 0x4800
        return {"device": meta.st_dev, "inode": meta.st_ino, "mount_id": int(info["mnt_id"]),
                "unique_mount_id": struct.unpack_from("=Q", buf, 0x90)[0],
                "birth": list(struct.unpack_from("=qI", buf, 0x50))}
    finally:
        os.close(fd)


def check_peers(roster):
    assert 0 <= int(time.time()) - roster["recorded_unix_seconds"] <= 120
    accepted = Path("/home/ubuntu/.codex/diagnostics")
    prefix = "horizon-foundation-seven-lane-v"
    newest = max((path for path in accepted.glob(f"{prefix}*/completion.json")
                  if path.parent.name.removeprefix(prefix).isdigit()),
                 key=lambda path: int(path.parent.name.removeprefix(prefix)))
    assert ref(newest) == roster["completion"]
    space = os.statvfs("/home/ubuntu")
    assert space.f_bavail * space.f_frsize >= roster["capacity"]["required_disk_bytes"]
    fields = "Id,ActiveState,SubState,InvocationID,MainPID,ControlGroup,AllowedCPUs,MemoryMax"
    for unit, booking in roster["owners"].items():
        now = props(unit, fields)
        assert all(now[key] == booking["systemd"][key] for key in now), unit
    for guard in roster["periodic_guards"].values():
        now = props(guard["timer"], "ActiveState,InvocationID,Unit")
        assert now == {"ActiveState": "active", "InvocationID": guard["timer_invocation_id"],
                       "Unit": guard["unit"]}


def projected_inputs(proc, profile):
    table = {line.split()[4]: line.split()[5].split(",")
             for line in (proc / "mountinfo").read_text().splitlines()}
    for row in profile["inputs"]:
        dest = Path(row["target"])
        assert "ro" in table[str(dest)] and "rw" not in table[str(dest)]
        assert stamp((proc / "root" / dest.relative_to("/")).stat()) == row["stamp"]


def startup_settings(profile):
    settings = [
        "Type=exec", "User=1000", "Group=1000", "UMask=0077", "Restart=no", "KillMode=control-group",
        "AllowedCPUs=0-5,7,12", "CPUAffinity=0 1 2 3 4 5 7 12", "CPUQuota=800%", "TasksMax=512",
        f"MemoryMax={MEMORY}", "MemorySwapMax=0", "OOMPolicy=kill", "OOMScoreAdjust=1000",
        "RuntimeMaxSec=7200", "TimeoutStopSec=60", "ProtectSystem=strict", "ProtectHome=read-only",
        "ProtectControlGroups=yes", "PrivateTmp=yes", "NoNewPrivileges=yes", "LimitCORE=0",
        f"LimitFSIZE={SCRATCH}",
        "RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6", "CapabilityBoundingSet=",
        "UnsetEnvironment=HORIZON_S3_ENDPOINT HORIZON_ACCESS_KEY_ID HORIZON_SECRET_ACCESS_KEY HORIZON_PUBLIC_BASE_URL "
        "JETSTREAMER_ROOT_COHORT_RESUME_RUN JETSTREAMER_EXPORT_HANDOFF_SNAPSHOT_DIR JETSTREAMER_LOAD_FROM_DIR "
        "JETSTREAMER_COMPACT_INDEX_BASE_URL JETSTREAMER_ARCHIVE_BASE JETSTREAMER_HTTP_BASE_URL",
        f"ReadWritePaths={ROOT}", f"WorkingDirectory={ROOT}", "StandardOutput=journal", "StandardError=journal",
        f"ReadOnlyPaths={ROOT}/ledger/historical-worker {ROOT}/ledger/compact-indexes",
        f"TemporaryFileSystem={ROOT}/scratch:rw,size={SCRATCH},nr_inodes=1048576,mode=0700,uid=1000,gid=1000,nosuid,nodev,exec,noswap",
    ]
    settings.extend(f"BindReadOnlyPaths={row['source']['path']}:{row['target']}" for row in profile["inputs"])
    env = {
        "RUST_LOG": "info", "RUST_MIN_STACK": "134217728", "JETSTREAMER_NETWORK": "mainnet",
        "JETSTREAMER_RIPGET_THREADS": "1", "JETSTREAMER_ALLOW_CANDIDATE_RUNTIME": "1",
        "JETSTREAMER_CLEAR_ACCOUNTS_ON_START": "1", "JETSTREAMER_ENFORCE_ARCHIVE_HASH": "1",
        "JETSTREAMER_PRUNE_EPOCH_SNAPSHOTS": "0", "JETSTREAMER_SKIP_SNAPSHOT_VERIFY": "0",
        "JETSTREAMER_VERIFY_SNAPSHOTS": "1", "JETSTREAMER_FORCE_LEGACY_INDEX": "1",
        "JETSTREAMER_PRIVATE_RUN_ROOT": str(ROOT / "state"), "TMPDIR": str(ROOT / "scratch"),
        "JETSTREAMER_HISTORICAL_WORKER_EPOCH229_HOURLY_DEMOTION": profile["worker"]["path"],
        "SOLANA_RAYON_THREADS": "8", "RAYON_NUM_THREADS": "8", "JETSTREAMER_HISTORICAL_POH_THREADS": "8",
        "TOKIO_WORKER_THREADS": "8", "JETSTREAMER_REPLAY_THREADS": "8", "MALLOC_ARENA_MAX": "2",
    }
    return [f"--property={setting}" for setting in settings] + [f"--setenv={key}={value}" for key, value in env.items()]


def guard_plan(proc, identity, floor):
    visible = proc / "root" / ROOT.relative_to("/")
    scope = {
        "schema": "jetstreamer-epoch227-split-layout-check-v1", "unit": UNIT,
        "invocation_id": identity["producer_invocation_id"], "main_pid": identity["main_pid"],
        "mount_namespace_inode": identity["mount_namespace_inode"],
        "scratch": pin(visible / "scratch"), "home_output": pin(visible / "output"),
    }
    backing = pin(ROOT)
    return document(STATE / "guard-plan.json", {
        "schema": "jetstreamer-horizon-standalone-guard-plan-v1", "unit": UNIT,
        "invocation_id": identity["producer_invocation_id"], "filesystem": "/home/ubuntu",
        "minimum_free_bytes": floor, "worker_root": str(ROOT), "maximum_worker_vmas": 3_500_000,
        "maximum_root_physical_bytes": HOME, "receipt_directory": str(STATE / "guard-receipts"),
        "epoch227_split_storage": {
            "scope": scope, "home_run_root": {key: backing[key] for key in ("device", "inode", "birth")},
            "maximum_scratch_used_bytes": SCRATCH - (64 << 20), "minimum_free_scratch_inodes": 1024,
            "startup": {"main_pid_start_ticks": identity["main_pid_start_ticks"],
                        "exec_main_start_monotonic_usec": identity["exec_main_start_monotonic_usec"],
                        "maximum_seconds": 90},
        },
    })


def worker_sample(invocation, plan, issuer, profile):
    for path in sorted((STATE / "guard-receipts").glob("sample-*.json"), key=lambda p: p.stat().st_mtime_ns, reverse=True):
        if not issuer.completed_sample(GUARD + ".service", path.stem.removeprefix("sample-")):
            continue
        _, sample, raw = issuer.read_document(path, 0, writable=True)
        assert sample["producer_invocation_id"] == invocation and sample["plan_sha256"] == plan["sha256"]
        assert sample["trip_reason"] is None, sample["trip_reason"]
        for pid, _ in sample["workers"]:
            executable = Path(f"/proc/{pid}/exe")
            if not executable.exists():
                continue
            actual = executable.readlink()
            assert actual.name == "historical-worker" and actual.is_relative_to(ROOT / "scratch/.historical-runtime")
            assert Path(f"/proc/{pid}/cgroup").read_text().strip() == f"0::/system.slice/{UNIT}"
            assert ref(executable)["sha256"] == profile["worker"]["sha256"]
            return publish(STATE / "active-guard.json", raw)
    return None


def terminal(child, launch, identity):
    result = child.wait(timeout=7300)
    drained = props(UNIT, "ActiveState,MainPID,ControlGroup,Job")
    assert (drained["ActiveState"] in ("inactive", "failed") and drained["MainPID"] == "0"
            and not drained["ControlGroup"] and not drained["Job"])
    run("/usr/bin/systemctl", "stop", GUARD + ".timer")
    # A guard that signalled the producer can finish its stop receipt after the unit leaves PID 1.
    guard = wait(lambda: guard_drained(), 25, "epoch 229 guard did not drain")
    invocation = identity["producer_invocation_id"]
    journal = subprocess.check_output(["/usr/bin/journalctl", "-b", "--no-pager", "-o", "short-iso-precise",
                                       "-n", "1000", f"_SYSTEMD_INVOCATION_ID={invocation}"], timeout=20)
    native = subprocess.check_output(["/usr/bin/journalctl", "-b", "--no-pager", "-o", "json",
                                      "_PID=1", "_UID=0", f"UNIT={UNIT}", f"INVOCATION_ID={invocation}"], timeout=20)
    output = None
    if ARTIFACT.is_file():
        assert ARTIFACT.resolve(strict=True) == ARTIFACT and ARTIFACT.stat().st_nlink == 1
        os.chown(ARTIFACT.parent, 0, 0)
        os.chmod(ARTIFACT.parent, 0o500)
        os.chown(ARTIFACT, 0, 0)
        os.chmod(ARTIFACT, 0o400)
        output = ref(ARTIFACT)
    passed = result == 0 and output is not None and bool(native)
    terminal_ref = document(STATE / "terminal.json", {
        "schema": "foundation-epoch229-hourly-demotion-terminal-v1", "epoch": 229, "launch": launch,
        "invocation_id": invocation, "guard_drained": True, "producer": drained, "guard": guard,
        "exit_status": result, "private_output": output,
        "output_bytes": ARTIFACT.stat().st_size if output else None, "publication_authorized": False,
        "mismatch_reproduced": b"historical execution mismatch at slot 98939330 entry 259 transaction 468" in journal,
        "terminal_journal_tail": publish(STATE / "worker.journal", journal[-(2 << 20):]),
        "pid1": publish(STATE / "pid1.jsonl", native),
        "next_action": f"Verify the exact terminal accounts root and private archive interval at {LAST}." if passed
        else "Review the exact failed historical qualification and its bound diagnostics.",
    })
    return terminal_ref


def guard_drained():
    guard = props(GUARD + ".service", "ActiveState,MainPID,ControlGroup,Job")
    if guard["ActiveState"] in ("inactive", "failed") and guard["MainPID"] == "0" and not guard["ControlGroup"] and not guard["Job"]:
        return guard
    return None


def register(profile_ref, profile, admission, plan, guard, release_ref, sample, identity):
    invocation, pid = identity["producer_invocation_id"], identity["main_pid"]
    proc = Path(f"/proc/{pid}")
    assert (proc / "exe").samefile(profile["node"]["path"])
    assert (proc / "cmdline").read_bytes() == ("\0".join(profile["argv"]) + "\0").encode()
    manager = props(UNIT, "Id,InvocationID,NRestarts,LoadState,Result,MainPID,ActiveState,SubState")
    assert manager == {"Id": UNIT, "InvocationID": invocation, "NRestarts": "0", "LoadState": "loaded",
                       "Result": "success", "MainPID": str(pid), "ActiveState": "active", "SubState": "running"}
    evidence = {"unit": manager["Id"], "invocation_id": manager["InvocationID"], "restarts": int(manager["NRestarts"]),
                "load_state": manager["LoadState"], "result": manager["Result"], "main_pid": int(manager["MainPID"]),
                "active_state": manager["ActiveState"], "sub_state": manager["SubState"]}
    return document(STATE / "cadence-registration.json", {
        "schema": "jetstreamer-historical-performance-launch-receipt-v1", "kind": KIND,
        "epoch": 229, "unit": UNIT, "run_root": str(ROOT), "invocation_id": invocation,
        "main_pid": pid, "process_start_ticks": identity["main_pid_start_ticks"], "launched": True,
        "entry_replay_requested": True, "node_path": profile["node"]["path"], "worker": profile["worker"],
        "bootstrap_slot": BOOTSTRAP, "first_replay_slot": FIRST, "target_slot": LAST, "terminal_slot": LAST,
        "last_epoch_slot": (230 * 432000) - 1, "profile": profile_ref, "admission": admission,
        "runner_plan": plan, "startup_release": release_ref, "guard_plan": guard,
        "active_guard": sample, "evidence": {"units": [evidence]},
        "remote_mutations": False, "r2_mutations": False, "canonical_epoch_publication_authorized": False,
    })


def load_issuer(profile):
    assert ref(Path(profile["issuer"]["path"])) == profile["issuer"]
    issuer_spec = importlib.util.spec_from_file_location("guard_release", profile["issuer"]["path"])
    issuer = importlib.util.module_from_spec(issuer_spec)
    issuer_spec.loader.exec_module(issuer)
    return issuer


def adopt(invocation):
    profile_ref = ref(STATE / "profile.json")
    profile = read(profile_ref)
    issuer = load_issuer(profile)
    admission, plan, guard, release_ref = [ref(STATE / name) for name in
        ("admission.json", "runner-plan.json", "guard-plan.json", "startup-release.json")]
    release = read(release_ref)
    identity = issuer.producer_identity(UNIT)
    assert identity == release["producer"] and identity["producer_invocation_id"] == invocation
    assert release["guard_plan"] == guard and read(admission)["profile"] == profile_ref
    timer = issuer.require_guard_timer(GUARD + ".timer", profile["guard"], guard)
    assert timer == release["timer"]
    sample = worker_sample(invocation, guard, issuer, profile)
    assert sample is not None and identity == issuer.producer_identity(UNIT)
    launch = register(profile_ref, profile, admission, plan, guard, release_ref, sample, identity)
    print(json.dumps(launch), flush=True)


class AdoptedWorker:
    def __init__(self, invocation):
        self.invocation = invocation

    def wait(self, timeout):
        def exited():
            row = props(UNIT, "ActiveState,MainPID,ControlGroup,InvocationID")
            if row["ActiveState"] in ("active", "activating", "deactivating"):
                assert row["InvocationID"] == self.invocation
                return False
            assert row["MainPID"] == "0" and row["ControlGroup"] == ""
            return True

        wait(exited, timeout, "epoch 229 producer did not drain", poll_seconds=5)
        success = subprocess.check_output(["/usr/bin/journalctl", "-b", "--no-pager", "-o", "json", "_PID=1",
            "_UID=0", f"UNIT={UNIT}", f"INVOCATION_ID={self.invocation}",
            "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448"], timeout=10)
        return 0 if success else 1


def launch(roster_image):
    supervisor = props(SUPERVISOR, "InvocationID,MainPID,MemoryMax,MemorySwapMax,AllowedCPUs")
    assert (supervisor["InvocationID"], supervisor["MainPID"]) == (os.environ["INVOCATION_ID"], str(os.getpid()))
    assert (supervisor["MemoryMax"], supervisor["MemorySwapMax"], supervisor["AllowedCPUs"]) == ("536870912", "0", "11")
    assert Path("/proc/self/cgroup").read_text().strip() == f"0::/system.slice/{SUPERVISOR}"
    profile_ref = ref(STATE / "profile.json")
    profile = read(profile_ref)
    issuer = load_issuer(profile)
    for key in ("node", "worker", "runner", "issuer", "guard", "checkpoint_names"):
        assert ref(Path(profile[key]["path"])) == profile[key]
    for row in profile["inputs"]:
        assert stamp(Path(row["source"]["path"]).stat()) == row["stamp"]
    quote_dir = BASE / ("horizon262-foundation-roster-demotion229-launch-" + time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()))
    run(str(roster_image), str(quote_dir), "--demotion229-replay-quote")
    roster_ref = ref(quote_dir / "roster.json")
    roster = read(roster_ref)
    with LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        quote = roster["epoch229_hourly_demotion_quote"]
        assert roster["capacity"]["fits"] and quote["minimum_free_bytes"] == roster["capacity"]["guard_floor_bytes"]
        assert quote["unit"] == UNIT and quote["run_root"] == str(ROOT)
        assert quote["producer_memory_bytes"] == MEMORY and quote["tmpfs_bytes_inside_producer_cgroup"] == SCRATCH
        assert quote["producer_cpus"] == [0, 1, 2, 3, 4, 5, 7, 12] and quote["guard_cpu"] == 11
        for key in ("node", "guard", "guard_acceptance", "native_acceptance"):
            assert quote["inputs"][key] == profile[key], key
        earlier_issuer = quote["inputs"]["issuer"]
        assert ref(Path(earlier_issuer["path"])) == earlier_issuer
        assert earlier_issuer["sha256"] == profile["issuer"]["sha256"], "startup issuer bytes differ"
        assert profile["source"] == quote["inputs"]["scope"]
        assert profile["worker"]["sha256"] == quote["inputs"]["worker"]["sha256"]
        assert quote["historical_trace"] is False and profile["historical_trace"] is False
        fixture = read(profile["startup_fixture"])
        assert fixture["runner_sha256"] == profile["runner"]["sha256"] and fixture["fixture_drained"]
        check_peers(roster)
        floor = quote["minimum_free_bytes"]
        admission = document(STATE / "admission.json", {
            "schema": "foundation-epoch229-hourly-demotion-admission-v1", "epoch": 229, "profile": profile_ref,
            "roster": roster_ref, "launcher": ref(Path(__file__)), "admitted": True, "publication_authorized": False,
        })
        plan = document(STATE / "runner-plan.json", {
            "schema": "foundation-epoch229-hourly-startup-v1", "unit": UNIT, "run_root": str(ROOT),
            "startup_seconds": 90, "argv": profile["argv"], "node_sha256": profile["node"]["sha256"],
            "minimum_free_bytes": floor, "guard_plan_path": str(STATE / "guard-plan.json"),
            "guard_sha256": profile["guard"]["sha256"], "release_root": str(STATE / "startup"),
        }, 0o444)
        child = subprocess.Popen(["/usr/bin/systemd-run", "--quiet", "--wait", f"--unit={UNIT}",
                                  *startup_settings(profile), "/usr/bin/python3", "-IB",
                                  profile["runner"]["path"], plan["path"], plan["sha256"]])
        timer_started = False
        try:
            wait((ROOT / "receipts/startup-ready.json").is_file, 12, "epoch 229 readiness gate failed")
            identity = issuer.producer_identity(UNIT)
            invocation, pid = identity["producer_invocation_id"], identity["main_pid"]
            proc = Path(f"/proc/{pid}")
            projected_inputs(proc, profile)
            guard = guard_plan(proc, identity, floor)
            release_dir = STATE / "startup" / invocation
            release_dir.mkdir(mode=0o755)
            release_dir.chmod(0o755)
            run("/usr/bin/systemd-run", "--quiet", f"--unit={GUARD}", "--on-active=150ms",
                "--on-unit-inactive=5s", "--timer-property=AccuracySec=100ms", "--property=Type=oneshot",
                "--property=AllowedCPUs=11", "--property=MemoryMax=1073741824", "--property=MemorySwapMax=0",
                "--property=RuntimeMaxSec=20", "--property=StartLimitIntervalSec=0",
                profile["guard"]["path"], guard["path"], "--plan-sha256", guard["sha256"],
                "--self-sha256", profile["guard"]["sha256"])
            timer_started = True
            check_peers(roster)
            release = issuer.issue(guard, profile["guard"], profile["runner"], plan, GUARD + ".timer", STATE / "startup")
            assert release["producer"] == identity
            release_ref = document(STATE / "startup-release.json", release)
            sample = wait(lambda: worker_sample(invocation, guard, issuer, profile), 75,
                          "guard did not observe the exact candidate worker")
            launch_ref = register(profile_ref, profile, admission, plan, guard, release_ref, sample, identity)
            print(json.dumps(launch_ref), flush=True)
        except BaseException:
            run("/usr/bin/systemctl", "stop", UNIT)
            child.wait(timeout=90)
            if timer_started:
                run("/usr/bin/systemctl", "stop", GUARD + ".timer")
                wait(guard_drained, 25, "epoch 229 guard failed to drain after unsuccessful launch")
            raise
    print(json.dumps(terminal(child, launch_ref, identity)), flush=True)


if __name__ == "__main__":
    assert __debug__ and os.geteuid() == 0
    os.umask(0o077)
    if sys.argv[1:] == ["--prepare"]:
        print(json.dumps(prepare()))
    elif len(sys.argv) == 3 and sys.argv[1] == "--launch":
        launch(Path(sys.argv[2]))
    elif len(sys.argv) == 3 and sys.argv[1] == "--register-live":
        adopt(sys.argv[2])
    elif len(sys.argv) == 3 and sys.argv[1] == "--finish-live":
        launch_ref = ref(STATE / "cadence-registration.json")
        identity = read(ref(STATE / "startup-release.json"))["producer"]
        assert identity["producer_invocation_id"] == read(launch_ref)["invocation_id"] == sys.argv[2]
        print(json.dumps(terminal(AdoptedWorker(sys.argv[2]), launch_ref, identity)), flush=True)
    else:
        raise SystemExit("usage: epoch229_demotion_launch.py --prepare | --launch ROSTER | --register-live INVOCATION | --finish-live INVOCATION")
