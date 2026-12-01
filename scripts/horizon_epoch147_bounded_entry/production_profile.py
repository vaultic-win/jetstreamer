"""Qualify the writable and read-only projections for epoch 147's first replay."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from aggregate_entry import ALIAS, check, checked_entry, digest

DATA = Path("/home/sol/.jetstreamer-private/epoch147-production-20261201-v1")
WORKER_MEMORY = 68 << 30
GUARD_MEMORY = 1 << 30
WORKSPACE_CAP = 128 << 30
CONTROL_CAP = 64 << 20
PRODUCER_CPU = GUARD_CPU = 500_000
PRODUCER_TASKS = 256
FIRST, LAST = 63_503_457, 63_515_794
RUNTIME = 8 * 3600
PROFILE = ALIAS / "profile.json"
PROGRAM = ALIAS / "production_profile.py"
ENTRY_HELPER = ALIAS / "aggregate_entry.py"
CONTROL = ALIAS / "control"
UNIT = "horizon-qualify-147-first-hourly-20261201-v1.service"
CAR_RESOLVER = "/run/systemd/resolve/stub-resolv.conf"


def file_identity(path):
    info = path.stat()
    return [info.st_dev, info.st_ino, info.st_size]


def check_workspace(root):
    info = root.stat()
    check(root.parent == DATA and root.is_dir() and root.resolve(strict=True) == root
          and (info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode)) == (1001, 1003, 0o700)
          and info.st_dev == DATA.parent.stat().st_dev, "foreign production workspace")
    for leaf in ("output", "private", "scratch", "temp"):
        target = root / leaf
        info = target.stat()
        check(target.is_dir() and target.resolve(strict=True) == target
              and (info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode)) == (1001, 1003, 0o700),
              "foreign workspace member " + leaf)


def layout(root, unit):
    check_workspace(root)
    entry = checked_entry()
    projected_indexes = ALIAS / "inputs" / "compact-indexes"
    binds = {}
    for item in entry["properties"]:
        if item.startswith("BindReadOnlyPaths="):
            host, target = item.split("=", 1)[1].split(":", 1)
            destination = Path(target.replace("/tmp/inputs/", str(ALIAS / "inputs") + "/"))
            check(destination.is_relative_to(ALIAS) and destination not in binds, "unexpected input projection")
            binds[destination] = (Path(host), file_identity(Path(host)))
    genesis = ALIAS / "genesis.tar.bz2"
    check(genesis in binds and len(binds) == 7, "missing sealed runtime, snapshot or index")
    entry_argv = entry["argv"]
    argv = [arg.replace("/tmp/", str(root) + "/") for arg in entry_argv]
    check(argv[0] == str(ALIAS / "jetstreamer-node") and argv[1] == "147"
          and f"--qualification-end-slot={LAST}" in argv
          and argv.count(f"--horizon-output={root}/output/epoch-147.diagnostic.jet") == 1,
          "wrong private replay interval")
    mounts = {str(target): {"source": str(host), "identity": identity}
              for target, (host, identity) in binds.items()}
    return dict(schema="horizon-147-bounded-production-profile-v1", unit=unit, root=str(root),
                epoch=147, first=FIRST, last=LAST, argv=argv, mounts=mounts,
                scratch_with_output_bytes=WORKSPACE_CAP, control_bytes=CONTROL_CAP,
                producer_memory_bytes=WORKER_MEMORY, guard_memory_bytes=GUARD_MEMORY,
                producer_cpu_micros=PRODUCER_CPU, guard_cpu_micros=GUARD_CPU, runtime_seconds=RUNTIME,
                child_environment={"HOME": str(root), "TMPDIR": str(root / "temp"),
                    "JETSTREAMER_PRIVATE_RUN_ROOT": str(root / "private"),
                    "JETSTREAMER_VERIFY_SNAPSHOTS": "1", "JETSTREAMER_ALLOW_CANDIDATE_RUNTIME": "1",
                    "JETSTREAMER_HISTORICAL_WORKER_V1_4_25": str(ALIAS / "jetstreamer-historical-worker-v1-4-25")},
                genesis=str(genesis), indexes=str(projected_indexes), archive_publication_authorized=False)


def properties(profile, projection, control=None, *, car_transport=False):
    root = profile["root"]
    mounts = profile["mounts"]
    result = [
        "User=sol", "Group=horizon", "UMask=0077", "NoNewPrivileges=yes",
        "PrivateNetwork=no" if car_transport else "PrivateNetwork=yes",
        "PrivateDevices=yes", "ProtectSystem=strict", "ProtectHome=tmpfs", "ProtectControlGroups=yes",
        "CapabilityBoundingSet=", "Restart=no", "KillMode=control-group", "Delegate=no", "TimeoutStopSec=20s",
        "TemporaryFileSystem=/run:ro,noswap,size=1M,mode=0755",
        "TemporaryFileSystem=/tmp:ro,noswap,size=1M,mode=0755", "InaccessiblePaths=-/dev/shm -/var/tmp",
        "CPUQuota=50%", "MemorySwapMax=0", f"TasksMax={PRODUCER_TASKS}", "LimitCORE=0", "LimitFSIZE=infinity",
        f"MemoryMax={profile['producer_memory_bytes']}", f"RuntimeMaxSec={profile['runtime_seconds']}",
        f"BindPaths={root}", f"WorkingDirectory={root}",
        f"BindReadOnlyPaths={Path(__file__).resolve()}:{PROGRAM}", f"BindReadOnlyPaths={projection}:{PROFILE}",
        f"BindReadOnlyPaths={HERE / ENTRY_HELPER.name}:{ENTRY_HELPER}",
    ]
    result.extend(f"BindReadOnlyPaths={row['source']}:{target}" for target, row in mounts.items())
    if control is not None:
        result.append(f"BindReadOnlyPaths={control}:{CONTROL}")
    if car_transport:
        result.append(f"BindReadOnlyPaths={CAR_RESOLVER}")
    return result


def validate_namespace(digest_pin):
    raw = PROFILE.read_bytes()
    check(sha256(raw).hexdigest() == digest_pin, "different projected profile")
    profile = json.loads(raw)
    root = Path(profile["root"])
    check(os.geteuid() == 1001 and os.getegid() == 1003 and Path.cwd() == root,
          "unexpected namespace identity")
    cgroup, = Path("/proc/self/cgroup").read_text().strip().splitlines()
    check(cgroup == f"0::/system.slice/{profile['unit']}", "probe outside expected production cgroup")
    limit_path = Path("/sys/fs/cgroup") / cgroup.split("::", 1)[1].lstrip("/")
    limits = {name: (limit_path / name).read_text().strip()
              for name in ("memory.max", "memory.swap.max", "cpu.max", "pids.max")}
    check(limits == {"memory.max": str(profile["producer_memory_bytes"]), "memory.swap.max": "0",
                    "cpu.max": "50000 100000", "pids.max": str(PRODUCER_TASKS)},
          "different production resource ceilings")
    readonly = {row[4] for line in Path("/proc/self/mountinfo").read_text().splitlines()
                if (row := line.split()) and "ro" in row[5].split(",")}
    for target, row in profile["mounts"].items():
        check(target in readonly and file_identity(Path(target)) == row["identity"],
              "changed or writable sealed input " + target)
    for target in ("/tmp", str(PROFILE), str(PROGRAM), str(ENTRY_HELPER)):
        check(target in readonly, "writable namespace control " + target)
    return profile, limits, readonly


def probe(digest_pin):
    profile, limits, readonly = validate_namespace(digest_pin)
    check(str(CONTROL) in readonly, "writable permit projection")
    root = Path(profile["root"])
    for leaf in ("output", "private", "scratch", "temp"):
        marker = root / leaf / ".namespace-check"
        with marker.open("xb") as stream:
            stream.write(b"epoch 147 namespace\n")
        marker.unlink()
    print(json.dumps(dict(profile_sha256=digest_pin, projected_inputs=len(profile["mounts"]),
                          limits=limits, runtime_scope=[profile["first"], profile["last"]],
                          invocation=os.environ["INVOCATION_ID"], producer_executed=False)))


def sealed_document(path):
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        info = os.fstat(stream.fileno())
        check(stat.S_ISREG(info.st_mode) and (info.st_uid, info.st_nlink) == (0, 1)
              and info.st_mode & 0o222 == 0 and 0 < info.st_size <= (64 << 10),
              "unexpected held-replay evidence " + path.name)
        body = stream.read((64 << 10) + 1)
        after = path.lstat()
        check(len(body) == info.st_size and
              (after.st_dev, after.st_ino, after.st_size, after.st_ctime_ns) ==
              (info.st_dev, info.st_ino, info.st_size, info.st_ctime_ns),
              "held-replay evidence changed " + path.name)
    return json.loads(body), sha256(body).hexdigest()


def validate_permit(permit, sample, sample_sha, actor, profile, now):
    check(permit["schema"] == "horizon-147-guarded-permit-v1" and permit["actor"] == actor
          and permit["guard_sample_sha256"] == sample_sha and permit["production_reservation_current"] is True
          and permit["archive_publication_authorized"] is False
          and sample["plan_sha256"] == permit["guard_plan_sha256"]
          and sample["producer_invocation_id"] == actor["invocation"]
          and sample["producer"]["invocation_id"] == actor["invocation"]
          and sample["producer"]["pid"] == actor["pid"] and sample["producer"]["active"] == "active"
          and sample["workers"] == [] and sample["trip_reason"] is None
          and sample["maximum_root_physical_bytes"] == profile["scratch_with_output_bytes"]
          and 0 <= now - sample["recorded_unix_seconds"] <= 90,
          "release lacks a current invocation-bound guard and reservation")


def prepare_indexes(profile, root, *, car_transport):
    destination = root / "output/compact-indexes"
    inputs = Path(profile["indexes"])
    if not car_transport:
        destination.symlink_to(inputs)
        return
    destination.mkdir()
    for name in profile["mounts"]:
        index = Path(name)
        if index.is_relative_to(inputs):
            entry = destination / index.relative_to(inputs)
            entry.parent.mkdir(parents=True, exist_ok=True)
            entry.symlink_to(index)


def hold(digest_pin, *, car_transport=False):
    profile, _, readonly = validate_namespace(digest_pin)
    check(profile["unit"] == UNIT and Path(profile["root"]) == DATA / "run-v1"
          and str(CONTROL) in readonly and (not car_transport or CAR_RESOLVER in readonly),
          "unexpected production unit, workspace, permit directory or resolver")
    ticks = int(Path("/proc/self/stat").read_text().rsplit(")", 1)[1].split()[19])
    actor = dict(unit=UNIT, profile_sha256=digest_pin, invocation=os.environ["INVOCATION_ID"],
                 pid=os.getpid(), start_ticks=ticks)
    print(json.dumps(dict(held_producer=actor, worker_executed=False), sort_keys=True), flush=True)
    deadline = time.monotonic() + 360
    while time.monotonic() < deadline:
        try:
            permit, _ = sealed_document(CONTROL / "PERMIT.json")
        except FileNotFoundError:
            time.sleep(0.2)
            continue
        sample, pin = sealed_document(CONTROL / "GUARD_ACCEPTED.json")
        validate_permit(permit, sample, pin, actor, profile, time.time())
        root = Path(profile["root"])
        with Path(profile["genesis"]).open("rb") as source, (root / "output/genesis.tar.bz2").open("xb") as dest:
            dest.write(source.read())
        prepare_indexes(profile, root, car_transport=car_transport)
        env = dict(profile["child_environment"], INVOCATION_ID=actor["invocation"], PATH="/usr/bin:/bin")
        os.execve(profile["argv"][0], profile["argv"], env)
    raise ValueError("held epoch 147 producer timed out before a guarded permit")


def qualify(root, output):
    check(os.geteuid() == 0 and __debug__, "run the bounded namespace proof as its evidence owner")
    os.umask(0o077)
    plan = layout(root, "horizon-147-production-namespace-20261201-v1.service")
    with output.open("x") as stream:
        json.dump(plan, stream, sort_keys=True)
        stream.write("\n")
    output.chmod(0o444)
    pin = digest(output)
    control = DATA / "control-v1"
    info = control.stat()
    check(control.is_dir() and control.resolve(strict=True) == control and info.st_uid == 0
          and info.st_mode & 0o022 == 0 and not any(control.iterdir()), "unexpected qualification permit directory")
    opts = properties(plan, output, control)
    opts.remove(f"RuntimeMaxSec={plan['runtime_seconds']}")
    opts.append("RuntimeMaxSec=30s")
    args = ["/usr/bin/systemd-run", "--quiet", "--wait", "--pipe", "--collect", "--service-type=exec",
            "--unit=" + plan["unit"], *["--property=" + value for value in opts],
            "--", "/usr/bin/python3", "-IB", str(PROGRAM), "probe", pin]
    result = subprocess.run(args, text=True, capture_output=True, timeout=55)
    check(result.returncode == 0, "production namespace refused: " + result.stderr.strip()[-2500:])
    report = json.loads(result.stdout)
    check(report["profile_sha256"] == pin and not report["producer_executed"], "different namespace result")
    report_path = output.with_name(output.stem + "-RESULT.json")
    with report_path.open("x") as stream:
        json.dump(report, stream, sort_keys=True)
        stream.write("\n")
    report_path.chmod(0o444)
    return dict(qualification=str(report_path), qualification_sha256=digest(report_path), **report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    q = commands.add_parser("qualify")
    q.add_argument("workspace", type=Path)
    q.add_argument("profile", type=Path)
    p = commands.add_parser("probe")
    p.add_argument("sha256")
    h = commands.add_parser("hold")
    h.add_argument("sha256")
    h.add_argument("--car-transport", action="store_true")
    args = parser.parse_args()
    if args.command == "probe":
        probe(args.sha256)
    elif args.command == "hold":
        hold(args.sha256, car_transport=args.car_transport)
    else:
        print(json.dumps(qualify(args.workspace, args.profile), sort_keys=True))
