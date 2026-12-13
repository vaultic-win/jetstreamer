import ctypes, hashlib, importlib.util, json, os, stat, struct, subprocess, time
from pathlib import Path
VISIBLE = Path('/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98265248-v1')
ROOT = Path('/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98265248-v6')
STATE = Path('/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-startup-fixture-v6')
ASSETS = Path('/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-fixture-tools-v6-eof5-postscratchfailure')
UNIT = 'horizon-qualify-227-v1625-checkpoint-retained-98265248-v6.service'
GUARD = "qa-227-checkpoint-98265248-retained-fixture-guard-v6"
HOME = ((20 << 30) + (80 << 20))
SCRATCH = 160 << 30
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


def guard_plan(proc, identity, floor):
    visible = proc / "root" / VISIBLE.relative_to("/")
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
            assert actual.name == "historical-worker" and actual.is_relative_to(VISIBLE / "scratch/.historical-runtime")
            assert Path(f"/proc/{pid}/cgroup").read_text().strip() == f"0::/system.slice/{UNIT}"
            assert ref(executable)["sha256"] == profile["worker"]["sha256"]
            return publish(STATE / "active-guard.json", raw)
    return None


def guard_drained():
    guard = props(GUARD + ".service", "ActiveState,MainPID,ControlGroup,Job")
    if guard["ActiveState"] in ("inactive", "failed") and guard["MainPID"] == "0" and not guard["ControlGroup"] and not guard["Job"]:
        return guard
    return None


def load_issuer(profile):
    assert ref(Path(profile["issuer"]["path"])) == profile["issuer"]
    issuer_spec = importlib.util.spec_from_file_location("guard_release", profile["issuer"]["path"])
    issuer = importlib.util.module_from_spec(issuer_spec)
    issuer_spec.loader.exec_module(issuer)
    return issuer



def startup_settings():
    return [
        "--property=Type=exec", "--property=User=0", "--property=Group=0", "--property=UMask=0077",
        "--property=NoNewPrivileges=yes", "--property=ProtectSystem=strict", "--property=ProtectHome=read-only",
        "--property=AllowedCPUs=38", "--property=CPUAffinity=38", f"--property=ReadWritePaths={VISIBLE}",
        f"--property=ReadOnlyPaths={ROOT}",f"--property=BindReadOnlyPaths={ROOT}:{ROOT}:norbind",
        f"--property=NoExecPaths={ROOT}",
        "--property=PrivateMounts=yes", "--property=MountFlags=private", f"--property=BindPaths={ROOT}:{VISIBLE}:norbind",
        f"--property=NoExecPaths={VISIBLE}", f"--property=NoExecPaths={VISIBLE}/ledger/compact-indexes",
        f"--property=BindReadOnlyPaths={ROOT}/ledger/compact-indexes:{VISIBLE}/ledger/compact-indexes:norbind",
        "--property=CapabilityBoundingSet=CAP_DAC_READ_SEARCH CAP_SETGID CAP_SETUID CAP_SETPCAP CAP_SYS_ADMIN",
        "--property=AmbientCapabilities=CAP_DAC_READ_SEARCH CAP_SETGID CAP_SETUID CAP_SETPCAP CAP_SYS_ADMIN",
        "--property=MemorySwapMax=0",
    ]



def inert_command():
    # Only the sealed inert sleep binary is copied. Once it exits, the main shell blocks
    # without forking until root confirms timer and final tick drainage. No producer
    # exit can race a tick while the unit is on this success path.
    return [
        "/usr/bin/bash", "-euc",
        'test -z "$(ls -A "$1/output")"; test -z "$(ls -A "$1/scratch")"; '
        'mkdir -p "$1/scratch/.historical-runtime"; '
        'mkfifo "$1/scratch/wait"; exec 7<>"$1/scratch/wait"; '
        'cp "$1/ledger/historical-worker" "$1/scratch/.historical-runtime/historical-worker"; '
        '"$1/scratch/.historical-runtime/historical-worker" 8; '
        'printf "closed\n" >"$1/output/finished"; '
        'while [[ ! -f "$2/$INVOCATION_ID/allow-exit.json" ]]; do '
        '(( SECONDS < 45 )); read -t 0.1 -u 7 _ || :; done',
        "fixture", str(VISIBLE), str(STATE/"startup"),
    ]


def successful_samples(plan, released, active, issuer):
    originals = {}
    for path in sorted((STATE/"guard-receipts").glob("sample-*.json")):
        invocation = path.stem.removeprefix("sample-")
        assert issuer.HEX_INVOCATION.fullmatch(invocation)
        assert issuer.completed_sample(GUARD+".service", invocation)
        reference, sample, _ = issuer.read_document(path,0,writable=True)
        assert sample["plan"] == plan["path"] and sample["plan_sha256"] == plan["sha256"]
        assert sample["guard_invocation_id"] == invocation
        assert sample["producer_invocation_id"] == released["producer"]["producer_invocation_id"]
        assert sample["trip_reason"] is sample["worker_observation_error"] is None
        assert sample["epoch227_split_storage"]["error"] is None
        assert sample["producer_stop_enabled"] is True
        originals[invocation] = reference
    assert len(originals) >= 2
    assert released["source_sample"] in originals.values()
    assert active["sha256"] in {r["sha256"] for r in originals.values()}
    return originals


def allow_exit(issuer, inv, plan, released, active, guard):
    marker = ROOT/"output/finished"
    wait(lambda: marker.is_file() and marker.read_bytes()==b"closed\n",15,"inert child did not finish")
    assert marker.resolve()==marker and marker.lstat().st_nlink==1 and marker.lstat().st_uid==1000
    pid = inv["main_pid"]
    def waiting_shell():
        assert issuer.producer_identity(UNIT) == inv
        proc = Path("/proc")/str(pid)
        assert (proc/"exe").readlink() == Path("/usr/bin/bash")
        assert (proc/"cgroup").read_text().strip() == "0::/system.slice/"+UNIT
        assert (Path("/sys/fs/cgroup/system.slice")/UNIT/"cgroup.procs").read_text().split()==[str(pid)]
    waiting_shell()
    timer = GUARD+".timer"
    assert issuer.require_guard_timer(timer,guard,plan) == released["timer"]
    run("/usr/bin/systemctl","stop",timer)
    wait(guard_drained,25,"last fixture tick did not drain")
    fields = "ActiveState,MainPID,ControlPID,ControlGroup,Job"
    assert props(GUARD+".service",fields)==dict(ActiveState="inactive",MainPID="0",ControlPID="0",ControlGroup="",Job="")
    assert props(timer,"ActiveState,Job")==dict(ActiveState="inactive",Job="")
    assert not (Path("/sys/fs/cgroup/system.slice")/(GUARD+".service")).exists()
    samples = successful_samples(plan,released,active,issuer)
    waiting_shell()
    return document(STATE/"startup"/inv["producer_invocation_id"]/"allow-exit.json",dict(
        schema="foundation-227-98265248-inert-allow-exit-v1",producer=inv,guard_plan=plan,
        timer=released["timer"],inert_child_finished=ref(marker),active_sample=active,
        verified_guard_samples=samples,timer_drained=True,guard_drained=True,
        actual_historical_worker_started=False,publication_authorized=False),0o444)


def syncdir(path):
    fd=os.open(path,os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def preserve(paths, worker, worker_ref, artifacts):
    """Retain only this successful fixture's own files before reusing its empty root."""
    destination = STATE/"inert-originals"
    assert paths == (ROOT/"receipts/startup-ready.json",ROOT/"receipts/startup-consumed.json",ROOT/"output/finished")
    assert set((ROOT/"receipts").iterdir()) == set(paths[:2]) and list((ROOT/"output").iterdir()) == [paths[-1]]
    assert worker==ROOT/"ledger/historical-worker" and worker_ref==ref(worker)
    assert len(artifacts)==4 and all(p.is_relative_to(ROOT/"ledger") for p in artifacts)
    assert not os.path.lexists(destination)
    def proof(p):
        s=p.lstat()
        assert stat.S_ISREG(s.st_mode) and p.resolve()==p and s.st_nlink==1 and s.st_size<=1<<20
        return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,ref(p)["sha256"]]
    for p,expected in artifacts.items():
        s=p.lstat()
        assert [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]==expected
        assert s.st_size==0 and s.st_uid==0
    contents={str(p.relative_to(ROOT)):proof(p) for p in [*paths,worker,*artifacts]}
    assert len(contents)==8
    assert all(contents[str(p.relative_to(ROOT))][3]==1000 for p in paths)
    destination.mkdir(mode=0o700)
    assert destination.stat().st_dev==ROOT.stat().st_dev
    record=document(STATE/"retention-intent.json",dict(original_root=str(ROOT),retained=str(destination),files=contents))
    for p in paths:
        assert ref(Path(p))["sha256"]==publish(STATE/p.name,p.read_bytes())["sha256"]
    for p in [ROOT/"receipts",paths[-1],worker,*artifacts]:
        target=destination/p.relative_to(ROOT)
        target.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
        assert target.parent.resolve()==target.parent and p.resolve()==p
        if LIBC.renameat2(-100,os.fsencode(p),-100,os.fsencode(target),1):
            raise OSError(ctypes.get_errno(),"renameat2 RENAME_NOREPLACE",str(p))
        syncdir(p.parent)
        syncdir(target.parent)
    assert all(proof(destination/k)==row and not os.path.lexists(ROOT/k) for k,row in contents.items())
    return document(STATE/"retention-complete.json",dict(intent=record,files=contents,producer_restarted=False))
