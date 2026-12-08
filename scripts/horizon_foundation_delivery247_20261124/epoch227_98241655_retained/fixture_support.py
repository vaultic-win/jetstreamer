import ctypes, hashlib, importlib.util, json, os, stat, struct, subprocess, time
from pathlib import Path
ROOT = Path('/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98241655-v1')
STATE = Path('/var/lib/jetstreamer/horizon227-checkpoint-98241655-retained-startup-fixture-v1')
ASSETS = Path('/var/lib/jetstreamer/horizon227-checkpoint-98241655-retained-fixture-tools-v1')
UNIT = 'horizon-qualify-227-v1625-checkpoint-retained-98241655-v1.service'
GUARD = "qa-227-checkpoint-98241655-retained-fixture-guard-v1"
HOME = ((10 << 30) + (80 << 20))
SCRATCH = 112 << 30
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
        "--property=Type=exec", "--property=User=1000", "--property=Group=1000", "--property=UMask=0077",
        "--property=NoNewPrivileges=yes", "--property=ProtectSystem=strict", "--property=ProtectHome=read-only",
        "--property=AllowedCPUs=16", "--property=CPUAffinity=16", f"--property=ReadWritePaths={ROOT}",
        "--property=MemorySwapMax=0",
        f"--property=TemporaryFileSystem={ROOT}/scratch:rw,size={SCRATCH},nr_inodes=1048576,mode=0700,uid=1000,gid=1000,nosuid,nodev,exec,noswap",
    ]
