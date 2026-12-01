"""Exercise the retained epoch 147 parent and worker inside a single bounded scratch filesystem."""
import argparse
import errno
import hashlib
import json
import os
from pathlib import Path
import resource
import signal
import subprocess
import sys
import time

PACKET = Path("/home/sol/.jetstreamer-private/epoch147-first-hourly-20261128.tzPuWPQ5")
ORIGINAL = "0c77b1115f3e48167279c3c55a5922d01af8fc5c81519a42b643b5ca584ee88b"
PROJECTION = "cde028123a2b2ab79e8f6fa03fc0e694e45f0c95a96bd0a4c967a563674ceade"
WORKER = "3ea95997d956de6a8c7fa431e679d496a5d3c31e15f8a104a8ddb0086646ea3d"
SIZE = 32 << 20
ALIAS = Path("/run/horizon-147-bounded")
MARKER = "147 aggregate fixture "


def check(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    with path.open("rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest()


def bound(path, expected):
    raw = path.read_bytes()
    check(hashlib.sha256(raw).hexdigest() == expected, "different receipt " + str(path))
    return json.loads(raw)


def witness_worker(process, scratch, *, hold=False):
    cg = Path("/proc/self/cgroup").read_text().strip().split("::", 1)[1]
    group = Path("/sys/fs/cgroup") / cg.lstrip("/")
    while process.poll() is None:
        for item in (group / "cgroup.procs").read_text().split():
            pid = int(item)
            proc = Path(f"/proc/{pid}")
            try:
                target = (proc / "exe").readlink()
                if target.name != "historical-worker" or not target.is_relative_to(scratch / "scratch/.historical-runtime"):
                    continue
                stats = (proc / "stat").read_text().rsplit(")", 1)[1].split()
                check(int(stats[1]) == process.pid, "executing worker has a different parent")
                fd = os.pidfd_open(pid)
                try:
                    if hold:
                        signal.pidfd_send_signal(fd, signal.SIGSTOP)
                    st = (proc / "exe").stat()
                    check(st.st_dev == scratch.stat().st_dev and st.st_size == 12_554_416
                          and digest(proc / "exe") == WORKER, "different executing worker")
                    return dict(pid=pid, exe=str(target), size=st.st_size, sha256=WORKER,
                                device=st.st_dev, inode=st.st_ino)
                finally:
                    os.close(fd)
            except (FileNotFoundError, ProcessLookupError):
                continue
        time.sleep(0.015)
    raise ValueError("the pinned worker did not execute in the bounded scratch filesystem")


def inner(argv):
    os.umask(0o077)
    os.chdir("/tmp")
    scratch = Path("/tmp")
    for name in ("output", "private", "scratch", "temp"):
        (scratch / name).mkdir(mode=0o700)
    fs = os.statvfs(scratch)
    check(fs.f_blocks * fs.f_frsize == SIZE and resource.getrlimit(resource.RLIMIT_FSIZE) ==
          (resource.RLIM_INFINITY, resource.RLIM_INFINITY), "unexpected aggregate or per-file bound")
    first, second = scratch / "quota-1", scratch / "quota-2"
    with first.open("xb") as one, second.open("xb") as two:
        os.posix_fallocate(one.fileno(), 0, 18 << 20)
        try:
            os.posix_fallocate(two.fileno(), 0, 18 << 20)
        except OSError as exc:
            check(exc.errno == errno.ENOSPC, "unexpected aggregate refusal")
        else:
            raise ValueError("independent files exceeded the aggregate workspace")
    first.unlink()
    second.unlink()
    genesis = ALIAS / "genesis.tar.bz2"
    (scratch / "output/genesis.tar.bz2").write_bytes(genesis.read_bytes())
    (scratch / "output/compact-indexes").symlink_to(scratch / "inputs/compact-indexes")
    env = dict(os.environ, TMPDIR="/tmp/temp", HOME="/tmp", JETSTREAMER_PRIVATE_RUN_ROOT="/tmp/private",
               JETSTREAMER_VERIFY_SNAPSHOTS="1", JETSTREAMER_ALLOW_CANDIDATE_RUNTIME="1",
               JETSTREAMER_HISTORICAL_WORKER_V1_4_25=str(ALIAS / "jetstreamer-historical-worker-v1-4-25"))
    process = subprocess.Popen(argv, env=env)
    try:
        witness = witness_worker(process, scratch)
    finally:
        if process.poll() is None:
            process.terminate()
        process.wait(timeout=5)
    check(witness, "the pinned worker did not execute in the bounded scratch filesystem")
    print(MARKER + json.dumps(dict(worker=witness, parent_pid=process.pid, aggregate_bytes=SIZE,
                                   cross_file_enospc=True, fixture_stopped_after_worker_exec=True,
                                   live_replay=False)), flush=True)


def checked_entry():
    a = bound(PACKET / "BOUNDED_ENTRY_1796061139776936552.json", ORIGINAL)
    identities = bound(PACKET / "SERVICE_INPUT_PROJECTION_1796055785096851168.json", PROJECTION)["proof"]["files"]
    ids = {Path(name).name: numbers for name, numbers in identities.items()}
    for key in ("inputs", "runtime", "worker", "checkpoints"):
        check(digest(Path(a[key]["path"])) == a[key]["sha256"], "changed " + key)
    route = bound(Path(a["inputs"]["path"]), a["inputs"]["sha256"])
    check(digest(Path(route["genesis"]["path"])) == route["genesis"]["sha256"], "different genesis")
    for prop in a["properties"]:
        if prop.startswith("BindReadOnlyPaths="):
            source = Path(prop.split("=",1)[1].split(":",1)[0])
            if source.name in ids:
                st = source.stat()
                check([st.st_dev, st.st_ino, st.st_size] == ids.pop(source.name), "different retained input")
    check(not ids and a["worker"]["sha256"] == WORKER and a["properties"].count("LimitFSIZE=2M") == 1,
          "incomplete input projection or foreign fixture")
    return a


def run(destination):
    a = checked_entry()
    job = f"horizon-147-aggregate-entry-{time.time_ns()}"
    props = ["LimitFSIZE=infinity" if x == "LimitFSIZE=2M" else x for x in a["properties"]]
    props += [f"BindReadOnlyPaths={Path(__file__).resolve()}:{ALIAS}/fixture.py", "InaccessiblePaths=-/dev/shm -/var/tmp"]
    args = ["systemd-run", "--wait", "--pipe", "--collect", "--service-type=exec", "--unit=" + job,
            *["--property=" + prop for prop in props], "--", "/usr/bin/python3", "-IB", str(ALIAS/"fixture.py"),
            "inner", *a["argv"]]
    destination.mkdir(mode=0o700, exist_ok=False)
    with (destination / "fixture.log").open("xb") as log:
        cp = subprocess.run(args, stdout=log, stderr=log, timeout=170)
    lines=(destination / "fixture.log").read_text().splitlines()
    check(cp.returncode == 0, "sandbox refused: " + " | ".join(lines[-10:]))
    row, = [json.loads(line.removeprefix(MARKER)) for line in lines if line.startswith(MARKER)]
    check(any("focused qualification requested: epoch 147" in line and "63503457..=63515794" in line
              for line in lines), "wrong bounded native interval")
    result=dict(row, unit=job, argv=a["argv"], original=ORIGINAL, entry_log_sha256=digest(destination/"fixture.log"),
                projection=PROJECTION, publication_authorized=False)
    (destination/"RESULT.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result),flush=True)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "inner":
        inner(sys.argv[2:])
    else:
        parser=argparse.ArgumentParser(description=__doc__)
        parser.add_argument("destination",type=Path)
        run(parser.parse_args().destination)
