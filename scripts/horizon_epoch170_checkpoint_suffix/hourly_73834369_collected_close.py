"""Seal the independently verified epoch 170 closure and return its original guard."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import runpy
import stat
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hourly_73834369_reader_build as reader
from following_prepare import git, need, read, reference, save


ROOT = reader.ROOT
PREVIOUS = ROOT.with_name("epoch170-from-73827564-ram-20261130-v1")
CONTROL = PREVIOUS / "terminal-control-v1/closed.py"
CONTROL_SHA = "20e69a2a2c8e2dbb9faf7b3ea743833c261b17115c88b69b5dab17be2e55a47c"
VERIFIED = dict(path=str(ROOT / "post-collection-reader-v1/VERIFIED.json"),
                sha256="e698dc64c163a0acfca437d077fa0bfd8dd933cf186111da871d8c9b45424f33")
LOCK = Path("/run/horizon-epoch171-to136-g1.operation.lock")


def verified_closure():
    need(reference(CONTROL)["sha256"] == CONTROL_SHA, "different sealed guard control")
    controls = runpy.run_path(str(CONTROL))
    complete = controls["c"]["complete"]
    guard = controls["guard"]
    bindings = reader.bindings()
    scope = read(reader.SCOPE)
    grant = read(bindings["release"])
    source = read(VERIFIED)
    comparison = read(source["comparison"])
    proof = comparison["evidence"]
    exit = proof["pid1_exit"]
    archive = source["archive"]
    manifest = read(archive["manifest"])
    signed = read(proof["signed_endpoint"])
    point = source["actual_terminal"]
    build = read(source["build"])
    producer = complete(reader.UNIT, reader.IID)
    started = source["reader_start"]
    need(source["bindings"] == build["bindings"] == bindings
         and comparison["release"] == bindings["release"] and comparison["actor"] == bindings["actor"]
         and comparison["interface"] == reader.SCOPE and proof["comparison"] == "closed"
         and exit["source"] == "pid1-journal-after-unit-collection" and "native" not in exit
         and producer == source["native_producer"] == exit["journal"]
         and [p["slot"] for p in comparison["checkpoints"]] == [73_834_369, 73_841_166]
         and point == comparison["checkpoints"][-1] == manifest["terminal"]
         and archive == proof["closed_segment"] and manifest["archive_sha256"] == archive["sha256"]
         and proof["signed_endpoint"] == exit["signed_endpoint"]
         and all(point[field] == signed[field] for field in ("slot", "bank_hash", "last_blockhash"))
         and complete(build["unit"], build["invocation"]) == source["build_native_end"]
         and complete(started["UNIT"], started["INVOCATION_ID"]) == source["native_read"]
         and source["native_read"]["_BOOT_ID"] == producer["_BOOT_ID"]
         and not comparison["canonical_publication_authorized"]
         and not source["archive_publication_authorized"], "different independent closure")
    path = Path(archive["path"])
    observed = path.lstat()
    identity = [observed.st_dev, observed.st_ino, observed.st_size,
                *divmod(observed.st_mtime_ns, 10**9), *divmod(observed.st_ctime_ns, 10**9)]
    need(path == Path(scope["run"]) / "ledger/epoch-170.diagnostic.jet"
         and path.resolve(strict=True) == path and stat.S_ISREG(observed.st_mode)
         and observed.st_nlink == 1 and observed.st_uid == 1001
         and identity == archive["identity"] == exit["archive_identity"]
         and not os.path.lexists(str(path) + ".sha256"), "original private archive changed")
    timer = scope["expected_guard_timer"]
    guard_unit = scope["expected_guard_unit"]
    timer_id = grant["guard_timer_invocation_id"]
    scratch_source = read(bindings["progress"])["worker"]["scratch_mount"]
    scratch = guard.scratch_drained(scratch_source, scope)
    return controls, source, comparison, bindings, scope, grant, (timer, guard_unit, timer_id), scratch


def close(commit):
    controls, verified, comparison, bindings, scope, grant, timers, scratch = verified_closure()
    guard = controls["guard"]
    timer, guard_unit, timer_id = timers

    def held():
        return guard.timer(scope, grant, producer=reader.UNIT, service=guard_unit, timer_name=timer,
                           timer_id=timer_id, producer_id=reader.IID)

    active = held()
    if not commit:
        return dict(verified=VERIFIED, archive=verified["archive"]["sha256"], terminal=verified["actual_terminal"]["slot"],
                    timer=timer, timer_id=timer_id, original_timer_held=active, scratch=scratch)

    intent_path = ROOT / "HOURLY_GUARD_DRAIN_INTENT.json"
    need(active or intent_path.exists(), "guard inactive without a custody-bound drain")
    comparison_ref = save(ROOT / "HOURLY_CLOSED_COMPARISON.json", comparison)
    custody = save(ROOT / "HOURLY_TERMINAL_AND_CUSTODY.json",
                   dict(comparison=comparison_ref, archive=verified["archive"],
                        actual_terminal=verified["actual_terminal"], bindings=bindings,
                        reader_start=VERIFIED, native_read=verified["native_read"],
                        native_producer=dict(source="pid1-journal-after-unit-collection",
                                             producer=verified["native_producer"], bindings=bindings),
                        archive_publication_authorized=False))
    binding = dict(custody=custody, bindings=bindings, guard_plan=grant["guard_plan"], timer_id=timer_id,
                   timer=timer, release=bindings["release"], resource_credit_bytes=0, publication_authorized=False)
    intent = save(intent_path, binding)
    if active:
        need(held(), "original guard changed before handback")
        subprocess.run(["/usr/bin/systemctl", "stop", "--", timer], check=True, timeout=65)
    deadline = time.monotonic() + 50
    while True:
        try:
            need(not held(), "original guard remains held")
            guard.idle_service(guard_unit)
            guard.idle_service(reader.UNIT)
            break
        except ValueError:
            if time.monotonic() >= deadline:
                raise
            time.sleep(.2)
    scratch = guard.scratch_drained(scratch["source"], scope)
    path = ROOT / "HOURLY_GUARD_DRAIN.json"
    if path.exists():
        pin = reference(path)
        existing = read(pin)
        need(all(existing[key] == value for key, value in binding.items()) and existing["intent"] == intent
             and existing["scratch"]["source"] == scratch["source"]
             and all(existing[key] for key in ("guard_drained", "producer_drained", "scratch_released",
                                               "reader_capacity_released")), "different completed guard drain")
        return pin
    return save(path, dict(binding, intent=intent, scratch=scratch, scratch_released=True,
                           guard_drained=True, producer_drained=True, reader_capacity_released=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "drain"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the private evidence owner")
    os.umask(0o077)
    if args.mode == "check":
        result = close(False)
    else:
        source = Path(__file__).resolve()
        repo = source.parents[2]
        revision = git(repo, "rev-parse", "HEAD").decode().strip()
        git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
        need(source.read_bytes() == git(repo, "show", revision + ":" + str(source.relative_to(repo))),
             "unpublished custody and drain control")
        with LOCK.open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            result = close(True)
    print(json.dumps(result, sort_keys=True), flush=True)
