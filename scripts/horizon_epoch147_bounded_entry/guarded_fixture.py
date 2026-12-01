"""Qualify the retained first hourly entry and native guard on a disposable fixed-size HOME image."""
import argparse
import errno
import json
import os
from pathlib import Path
import pwd
import grp
import subprocess
import sys
import time

# -I isolates imports. Select only the sibling source in the controlled binding.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from aggregate_entry import ALIAS, WORKER, check, checked_entry, digest, witness_worker

GUARD = Path("/var/lib/jetstreamer/horizon_runtime_data/epoch170-retry9-recovery-20261120-v1/guard-v1/guard")
GUARD_SHA = "b2271db6f25696612c388297db3a10852f7911560887f67dcb404392d91f7016"
IMAGE_BYTES = 64 << 20
GUARD_BUDGET = 24 << 20
HOST = Path("/home/sol")
PRIVATE = HOST / ".jetstreamer-private"


def cmd(*argv):
    proc = subprocess.run(list(map(str, argv)), text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if proc.returncode:
        raise RuntimeError(f"{argv[0]} failed ({proc.returncode}): {proc.stderr.strip()} {proc.stdout[-600:]}")
    return proc.stdout.strip()


def write_new(path, data):
    with path.open("x", encoding="utf-8") as out:
        json.dump(data, out, indent=2)
        out.write("\n")


def wait_for(path, seconds):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if path.is_file():
            return json.loads(path.read_bytes())
        time.sleep(0.05)
    raise ValueError(f"timed out waiting for {path}")


def producer(root, argv):
    os.umask(0o077)
    os.chdir(root)
    for name in ("output", "private", "scratch", "temp"):
        (root / name).mkdir(mode=0o700)
    write_new(root / "ready.json", {"pid": os.getpid(), "invocation": os.environ["INVOCATION_ID"]})
    permit = wait_for(ALIAS / "control/permit.json", 50)
    check(permit["invocation"] == os.environ["INVOCATION_ID"] and len(permit["sample_sha256"]) == 64,
          "wrong prelaunch guard receipt")
    (root / "output/genesis.tar.bz2").write_bytes((ALIAS / "genesis.tar.bz2").read_bytes())
    (root / "output/compact-indexes").symlink_to(ALIAS / "inputs/compact-indexes")
    args = [arg.replace("/tmp/", str(root) + "/") for arg in argv]
    env = dict(os.environ, HOME=str(root), TMPDIR=str(root / "temp"), JETSTREAMER_PRIVATE_RUN_ROOT=str(root / "private"),
               JETSTREAMER_VERIFY_SNAPSHOTS="1", JETSTREAMER_ALLOW_CANDIDATE_RUNTIME="1",
               JETSTREAMER_HISTORICAL_WORKER_V1_4_25=str(ALIAS / "jetstreamer-historical-worker-v1-4-25"))
    process = subprocess.Popen(args, env=env)
    worker = witness_worker(process, root, hold=True)
    write_new(root / "witness.partial", dict(worker=worker, parent_pid=process.pid, argv=args))
    (root / "witness.partial").rename(root / "witness.json")
    while True:
        time.sleep(15)


def guard_command(plan):
    return [GUARD, plan, "--plan-sha256", digest(plan), "--self-sha256", GUARD_SHA]


def next_native_sample(plan, invocation, seen, accept, timeout=20):
    deadline = time.monotonic() + timeout
    receipts = plan.parent / "guard-receipts"
    while time.monotonic() < deadline:
        for path in sorted(receipts.glob("sample-*.json"), key=lambda p: p.stat().st_mtime_ns):
            if path in seen:
                continue
            row = json.loads(path.read_bytes())
            check(row["plan_sha256"] == digest(plan) and row["producer_invocation_id"] == invocation
                  and path.name == f"sample-{row['guard_invocation_id']}.json", "foreign guard sample")
            seen.add(path)
            if accept(row):
                return path, row
            check(row["trip_reason"] is None, "native guard unexpectedly tripped: " + str(row["trip_reason"]))
        time.sleep(0.05)
    raise ValueError("timed out waiting for the requested native guard sample")


def probe_aggregate(root):
    one, two = root / "first", root / "second"
    with one.open("xb") as a, two.open("xb") as b:
        os.posix_fallocate(a.fileno(), 0, 39 << 20)
        try:
            os.posix_fallocate(b.fileno(), 0, 39 << 20)
        except OSError as exc:
            check(exc.errno == errno.ENOSPC, "different aggregate refusal")
        else:
            raise RuntimeError("two separate files exceeded the fixed filesystem")
    one.unlink()
    two.unlink()


def run(dest, minimum):
    os.umask(0o077)
    dest = dest.absolute()
    check(dest.parent.parent == PRIVATE and dest.parent.name.startswith("epoch147-guarded-entry-")
          and dest.name.startswith("guard-fixture-") and dest == dest.resolve(),
          "use a new private, fixture-specific destination")
    check(os.geteuid() == 0 and digest(GUARD) == GUARD_SHA, "wrong identity or native guard")
    entry = checked_entry()
    dest.mkdir(mode=0o711)
    dest.chmod(0o711)
    (dest / "guard-receipts").mkdir(mode=0o700)
    control = dest / "control"
    control.mkdir(mode=0o755)
    control.chmod(0o755)
    root = dest / "scratch"
    root.mkdir(mode=0o700)
    image = dest / "fixture.ext4"
    with image.open("xb") as out:
        os.posix_fallocate(out.fileno(), 0, IMAGE_BYTES)
    cmd("mkfs.ext4", "-q", "-m", "0", "-O", "^has_journal", "-E", "nodiscard,lazy_itable_init=0", image)
    check(image.stat().st_blocks * 512 >= IMAGE_BYTES, "image space was not reserved")
    loop = cmd("losetup", "--find", "--show", "--nooverlap", image)
    unit = "horizon-qualify-147-guard-fixture-" + str(time.time_ns())
    live_invocation = None
    mounted = False
    timer = unit + "-guard.timer"
    timer_started = False
    try:
        cmd("mount", "-t", "ext4", "-o", "nodev,nosuid,noatime,errors=remount-ro", loop, root)
        mounted = True
        check(cmd("findmnt", "-n", "-o", "SOURCE", "--mountpoint", root) == loop, "unexpected backing mount")
        probe_aggregate(root)
        os.chown(root, pwd.getpwnam("sol").pw_uid, grp.getgrnam("horizon").gr_gid)
        root.chmod(0o700)
        props = []
        for prop in entry["properties"]:
            if prop.startswith("TemporaryFileSystem="):
                continue
            prop = prop.replace("ProtectHome=yes", "ProtectHome=tmpfs").replace("LimitFSIZE=2M", "LimitFSIZE=infinity")
            props.append(prop.replace(":/tmp/inputs/", ":" + str(ALIAS / "inputs") + "/"))
        props += ["TemporaryFileSystem=/run:ro,size=1M,noswap", "TemporaryFileSystem=/tmp:ro,size=1M,noswap",
                  "InaccessiblePaths=-/dev/shm -/var/tmp", f"BindPaths={root}", "TimeoutStopSec=2s",
                  f"BindReadOnlyPaths={control}:{ALIAS}/control"]
        for name in ("guarded_fixture.py", "aggregate_entry.py"):
            props.append(f"BindReadOnlyPaths={Path(__file__).resolve().with_name(name)}:{ALIAS}/{name}")
        cmd("systemd-run", "--unit", unit, "--service-type=exec", "--collect",
            *["--property=" + prop for prop in props], "--", "/usr/bin/python3", "-IB",
            ALIAS / "guarded_fixture.py", "inner", root, *entry["argv"])
        live_invocation = cmd("systemctl", "show", "--value", "-p", "InvocationID", unit)
        check(len(live_invocation) == 32, "no fixture invocation")
        ready = wait_for(root / "ready.json", 10)
        check(ready["invocation"] == live_invocation, "fixture producer identity changed")
        plan = dest / "plan.json"
        write_new(plan, dict(schema="jetstreamer-horizon-standalone-guard-plan-v1", unit=unit + ".service",
                             invocation_id=live_invocation, filesystem=str(HOST), minimum_free_bytes=minimum,
                             worker_root=str(root), maximum_root_physical_bytes=GUARD_BUDGET, maximum_worker_vmas=3_500_000,
                             receipt_directory=str(dest / "guard-receipts")))
        static = json.loads(cmd(*guard_command(plan), "--validate-plan-only"))
        check(static["validated"] and static["plan_sha256"] == digest(plan), "static guard plan rejected")
        cmd("systemd-run", "--collect", "--unit", unit + "-guard", "--on-active=0.1s", "--on-unit-inactive=2s",
            "--timer-property=AccuracySec=100ms", "--timer-property=BindsTo=" + unit + ".service",
            "--timer-property=After=" + unit + ".service", "-p", "MemoryMax=128M", "-p", "CPUQuota=50%",
            "-p", "MemorySwapMax=0", "-p", "RuntimeMaxSec=20", "--", *guard_command(plan))
        timer_started = True
        check(cmd("systemctl", "show", "--value", "-p", "ActiveState", timer) == "active", "guard timer inactive")
        seen = set()
        before_path, before = next_native_sample(plan, live_invocation, seen, lambda row: row["trip_reason"] is None)
        check(before["workers"] == [] and before["producer"]["pid"] == ready["pid"], "wrong prelaunch fixture sample")
        write_new(control / "permit.tmp", {"invocation": live_invocation, "sample_sha256": digest(before_path)})
        (control / "permit.tmp").chmod(0o444)
        (control / "permit.tmp").rename(control / "permit.json")
        witness = wait_for(root / "witness.json", 35)
        pid = witness["worker"]["pid"]
        check(witness["worker"]["sha256"] == WORKER and Path(f"/proc/{pid}/exe").stat().st_dev == root.stat().st_dev,
              "executing worker resides outside the fixed disk")
        proc_status = Path(f"/proc/{pid}/status").read_text()
        check("State:\tT (stopped)" in proc_status and digest(Path(f"/proc/{pid}/exe")) == WORKER,
              "executing worker was not held at the fixture boundary")
        after_path, after = next_native_sample(plan, live_invocation, seen, lambda row:
            row["trip_reason"] is None and len(row["workers"]) == 1 and row["workers"][0][0] == pid)
        with (root / "fixture-budget-breach").open("xb") as out:
            os.posix_fallocate(out.fileno(), 0, GUARD_BUDGET + (1 << 20))
        trip_path, trip = next_native_sample(plan, live_invocation, seen,
                                            lambda row: row["trip_reason"] == "root-physical-budget")
        completion = wait_for(dest / "guard-receipts/stop-completion.json", 10)
        check(trip["trip_reason"] == "root-physical-budget" and completion["plan_sha256"] == digest(plan)
              and completion["producer_invocation_id"] == live_invocation, "guard did not drain the exact over-budget fixture")
        write_new(dest / "guarded.json", dict(guard_sha256=GUARD_SHA, plan_sha256=digest(plan), producer=unit,
                    invocation=live_invocation, aggregate_bytes=IMAGE_BYTES, guard_budget=GUARD_BUDGET,
                    source_entry_sha256=digest(Path(__file__).resolve()), image_fully_reserved=True,
                    guard_timer=timer, guard_period_seconds=2, seen_native_samples=len(seen),
                    cross_file_enospc=True, worker=witness, before_guard=digest(before_path),
                    active_guard=digest(after_path), tripped_guard=digest(trip_path),
                    stop_completion=digest(dest / "guard-receipts/stop-completion.json"),
                    snapshot_replay_qualified=False))
    finally:
        if timer_started and cmd("systemctl", "show", "--value", "-p", "LoadState", timer) == "loaded":
            cmd("systemctl", "stop", timer)
        if live_invocation and cmd("systemctl", "show", "--value", "-p", "InvocationID", unit) == live_invocation:
            cmd("systemctl", "stop", unit)
        with (dest / "producer.log").open("x") as out:
            subprocess.run(["journalctl", "--no-pager", "-o", "cat", "-u", unit], stdout=out, check=True)
        if mounted:
            cmd("umount", root)
        check(cmd("losetup", "-n", "-O", "BACK-FILE", loop) == str(image), "different loop backing")
        cmd("losetup", "--detach", loop)
        image.unlink()
    check(not list(root.iterdir()) and not image.exists(), "disposable backing remains")
    print(digest(dest / "guarded.json"), dest / "guarded.json")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "inner":
        producer(Path(sys.argv[2]), sys.argv[3:])
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("destination", type=Path)
        parser.add_argument("--minimum-free-bytes", type=int, required=True)
        args = parser.parse_args()
        run(args.destination, args.minimum_free_bytes)
