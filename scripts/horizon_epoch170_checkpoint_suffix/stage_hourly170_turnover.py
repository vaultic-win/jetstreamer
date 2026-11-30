"""Stage the adjacent private 170 interval after the previous output and guard close."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import stat
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hourly170_from_73780397 as adjacent
from following_prepare import need, read, reference, save

LOCK = Path("/run/horizon-epoch171-to136-g1.operation.lock")
PARTS = ("private", "tmp", "scratch", "ledger", "ledger/compact-indexes",
         "ledger/compact-indexes/170", "ledger/compact-indexes/171")


def retained(source, route=adjacent):
    prev = route.PREVIOUS
    comparison = reference(prev / "HOURLY_CLOSED_COMPARISON.json")
    custody = reference(prev / "HOURLY_TERMINAL_AND_CUSTODY.json")
    drain = reference(prev / "HOURLY_GUARD_DRAIN.json")
    checked, closed, drained = read(comparison), read(custody), read(drain)
    endpoint, terminal = source["endpoints"]
    point = route.predecessor(comparison, endpoint)
    scope = read(route.SCOPE)
    binding = closed["bindings"]
    need(binding == drained["bindings"] and binding["scope"] == route.SCOPE
         and binding["invocation"] == route.IID
         and binding["actor"] == checked["actor"] == reference(Path(scope["actor_path"]))
         and binding["release"] == checked["release"] == reference(Path(scope["release_path"]))
         and drained["guard_plan"] == reference(Path(scope["plan_path"]))
         and closed["comparison"] == comparison and drained["custody"] == custody
         and closed["archive"] == checked["evidence"]["closed_segment"]
         and closed["actual_terminal"] == checked["checkpoints"][-1]
         and all(closed["actual_terminal"][k] == v for k, v in point.items())
         and endpoint["name"] == f"snapshot-{point['slot']}-{point['accounts_hash']}.tar.zst"
         and drained["guard_drained"] and drained["producer_drained"] and drained["scratch_released"]
         and not drained["publication_authorized"] and not closed["archive_publication_authorized"]
         and drained["resource_credit_bytes"] == 0, "different checkpoint, custody or guard drain")
    return dict(closed_comparison=comparison, custody=custody, drain=drain, actual_terminal=point,
                source=reference(route.ROOT / "static-v1/source-pins.json"), archive=closed["archive"],
                next_bootstrap=endpoint, next_terminal=terminal,
                archive_publication_authorized=False, replay_launch_authorized=False)


def directory(path, mode, uid, gid, device):
    if not os.path.lexists(path):
        path.mkdir(mode=mode)
        os.chown(path, uid, gid, follow_symlinks=False)
        path.chmod(mode)
        fd = os.open(path.parent, os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    st = path.lstat()
    need(path.resolve(strict=True) == path and stat.S_ISDIR(st.st_mode) and st.st_dev == device
         and (st.st_uid, st.st_gid, stat.S_IMODE(st.st_mode)) == (uid, gid, mode),
         "different workspace directory " + str(path))
    return dict(path=str(path), device=device, inode=st.st_ino, owner=[uid, gid], mode=oct(mode))


def stage(route=adjacent):
    os.umask(0o077)
    root = route.ROOT
    source = route.source()
    run = Path(source["run"])
    scope = read(route.SCOPE)
    dev = Path("/home/sol").stat().st_dev
    with LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        static_ref = reference(root / "STATIC_GUARD_READY.json")
        static = read(static_ref)
        old_layout = scope["staged_layout"]
        need(os.geteuid() == 0 and root.resolve(strict=True) == root and root.stat().st_dev == dev
             and root.stat().st_uid == 0 and read(static["source"]) == source
             and read(old_layout)["directories"][2]["path"] == scope["run"]
             and run != Path(scope["run"]) and run.parent == Path(scope["run"]).parent
             and run.parent.resolve(strict=True) == run.parent and run.parent.stat().st_dev == dev
             and not any(os.path.lexists(root / n) for n in ("SUCCESSOR_START_INTENT.json", "SUCCESSOR_ACTOR.json"))
             and [row["status"] for row in static["checks"]] == [0, 1, 1, 1]
             and static["checks"][0]["plan"] == reference(root / "STATIC_GUARD_exact.json"),
             "unqualified or occupied staging scope")
        ready = save(root / "PREDECESSOR_READY.json", retained(source, route))
        rows = [directory(root / "barrier", 0o755, 0, 0, dev),
                directory(root / "guard-receipts", 0o700, 0, 0, dev),
                directory(run, 0o555, 0, 0, dev)]
        rows.extend(directory(run / part, 0o700, 1001, 1003, dev) for part in PARTS)
        dirs = {Path(row["path"]) for row in rows}
        artifacts = {}
        entries = set(dirs)
        if hasattr(route, "stage_log"):
            artifacts["append_log"] = route.stage_log(run)
            entries.add(Path(artifacts["append_log"]["path"]))
        for parent in dirs:
            need(set(parent.iterdir()) == {p for p in entries if p.parent == parent},
                 "unexpected contents under " + str(parent))
        need(not os.path.ismount(run / "scratch"), "unexpected existing scratch mount")
        allocated = int(subprocess.check_output(["du", "-sx", "-B1", run]).split()[0])
        need(0 < allocated <= 256 << 10, "workspace exceeds the empty-layout allowance")
        return save(root / "STAGED_LAYOUT.json", dict(
            predecessor=ready, source=static["source"], static_guard=static_ref, prior_layout=old_layout,
            guard_plan=static["checks"][0]["plan"], allocated=allocated, directories=rows,
            scratch_unmounted_and_empty=True, release_created=False, no_replay_started=True, **artifacts))


if __name__ == "__main__":
    from next_hourly170 import HOURLY_BOOTSTRAPS, route_for
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bootstrap-slot", type=int, choices=HOURLY_BOOTSTRAPS[1:], default=73_780_397)
    args = parser.parse_args()
    route = route_for(args.bootstrap_slot)
    print(json.dumps(stage(route)))
