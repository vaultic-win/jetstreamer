"""Collect the verified epoch 170 checkpoint at 73,847,915 and drain its guard."""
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

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import hourly_73841166_reader_build as reader
from following_prepare import git, need, read, reference, save

ROOT = reader.ROOT
LOCK = Path("/run/horizon-epoch171-to136-g1.operation.lock")
CONTROL = ROOT.with_name("epoch170-from-73827564-ram-20261130-v1") / "terminal-control-v1/closed.py"
CONTROL_SHA = "20e69a2a2c8e2dbb9faf7b3ea743833c261b17115c88b69b5dab17be2e55a47c"
BUILD = dict(path=str(ROOT / "hourly-reader-build/829e5dd30ed94d12898bbd522bbe7560/BUILD.json"),
             sha256="aeff15144e9da1e70b1a9c147e758fd68f8959588f61df900385e1844c0f970f")
VERIFY_UNIT = "horizon-170-73847915-independent-close-v1.service"


def verified(reader, build_ref, verify_unit, slots):
    root = reader.ROOT
    need(reference(CONTROL)["sha256"] == CONTROL_SHA, "different guard control")
    guard = runpy.run_path(str(CONTROL))["guard"]
    bindings, build = reader.bindings(), read(build_ref)
    process = guard.properties(verify_unit, "Id,ActiveState,SubState,Result,Job,InvocationID,ExecStart,ExecMainCode,ExecMainStatus")
    need(process["ActiveState"] == "active" and process["SubState"] == "exited"
         and process["Result"] == "success" and process["ExecMainCode"] == "1" and process["ExecMainStatus"] == "0"
         and "argv[]=" + build["binary"]["path"] + " closed ;" in process["ExecStart"]
         and build["bindings"] == bindings and reference(build["binary"]["path"]) == build["binary"],
         "the independent reader has not completed successfully")
    report_ref = reference(root / "native-closed-v1/REPORT.json")
    report = read(report_ref)
    release = read(bindings["release"])
    scope = read(reader.SCOPE)
    capture = reference(root / "hourly-exit/PID1_EXIT.json")
    native = read(capture)
    end = report["evidence"]["pid1_exit"]
    segment = report["evidence"]["closed_segment"]
    point = report["checkpoints"][-1]
    manifest = read(segment["manifest"])
    path = Path(segment["path"])
    st = path.lstat()
    identity = [st.st_dev, st.st_ino, st.st_size, *divmod(st.st_mtime_ns, 10**9),
                *divmod(st.st_ctime_ns, 10**9)]
    need(report["release"] == native["release"] == bindings["release"]
         and report["actor"] == bindings["actor"] and native["actor"] == read(bindings["actor"])
         and report["interface"] == reader.SCOPE and end["native"] == native["properties"]
         and end["journal"]["INVOCATION_ID"] == reader.IID and report["evidence"]["comparison"] == "closed"
         and [row["slot"] for row in report["checkpoints"]] == list(slots)
         and point == manifest["terminal"] and manifest["archive_sha256"] == segment["sha256"]
         and not report["canonical_publication_authorized"]
         and path == Path(scope["run"]) / "ledger/epoch-170.diagnostic.jet" and path.resolve(strict=True) == path
         and stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and st.st_uid == 1001
         and identity == segment["identity"] and not os.path.lexists(str(path) + ".sha256"),
         "different independent closure or changed archive")
    return guard, bindings, release, scope, capture, report_ref, report, process["InvocationID"]


def close(commit, *, reader, build, verify_unit, slots):
    root = reader.ROOT
    guard, bindings, grant, scope, capture, report_ref, report, read_invocation = verified(
        reader, build, verify_unit, slots,
    )
    timer, guard_unit = scope["expected_guard_timer"], scope["expected_guard_unit"]
    timer_id = grant["guard_timer_invocation_id"]
    scratch_source = read(bindings["progress"])["worker"]["scratch_mount"]
    scratch = guard.scratch_drained(scratch_source, scope)

    def held():
        return guard.timer(scope, grant, producer=reader.UNIT, service=guard_unit, timer_name=timer,
                           timer_id=timer_id, producer_id=reader.IID)

    active = held()
    if not commit:
        return dict(report=report_ref, archive=report["evidence"]["closed_segment"]["sha256"],
                    terminal=report["checkpoints"][-1]["slot"], guard_active=active)
    intent_path = root / "HOURLY_GUARD_DRAIN_INTENT.json"
    need(active or intent_path.exists(), "unrecorded guard retirement")
    comparison = save(root / "HOURLY_CLOSED_COMPARISON.json", report)
    custody = save(root / "HOURLY_TERMINAL_AND_CUSTODY.json", dict(
        comparison=comparison, archive=report["evidence"]["closed_segment"], actual_terminal=report["checkpoints"][-1],
        bindings=bindings, reader_start=build, native_read=dict(unit=verify_unit, invocation=read_invocation, report=report_ref),
        native_producer=dict(source="pid1-native-capture", pid1=capture,
                             producer=report["evidence"]["pid1_exit"]["journal"], bindings=bindings),
        archive_publication_authorized=False))
    binding = dict(custody=custody, bindings=bindings, guard_plan=grant["guard_plan"], timer_id=timer_id,
                   timer=timer, release=bindings["release"], resource_credit_bytes=0, publication_authorized=False)
    intent = save(intent_path, binding)
    if active:
        need(held(), "guard changed before retirement")
        subprocess.run(["/usr/bin/systemctl", "stop", "--", timer], check=True, timeout=65)
    deadline = time.monotonic() + 50
    while True:
        try:
            need(not held(), "guard remains active")
            guard.idle_service(guard_unit)
            guard.idle_service(reader.UNIT)
            break
        except ValueError:
            if time.monotonic() >= deadline:
                raise
            time.sleep(0.2)
    scratch = guard.scratch_drained(scratch["source"], scope)
    path = root / "HOURLY_GUARD_DRAIN.json"
    if path.exists():
        pin = reference(path)
        prior = read(pin)
        need(all(prior[key] == value for key, value in binding.items()) and prior["intent"] == intent
             and prior["scratch"]["source"] == scratch["source"]
             and all(prior[key] for key in ("guard_drained", "producer_drained", "scratch_released",
                                            "reader_capacity_released")), "different completed drain")
        return pin
    return save(path, dict(binding, intent=intent, scratch=scratch, scratch_released=True,
                           guard_drained=True, producer_drained=True, reader_capacity_released=True))


def main(source, description, *, reader, build, verify_unit, slots):
    cli = argparse.ArgumentParser(description=description)
    cli.add_argument("mode", choices=("check", "drain"))
    args = cli.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the private receipt owner")
    os.umask(0o077)
    closure = dict(reader=reader, build=build, verify_unit=verify_unit, slots=slots)
    if args.mode == "check":
        result = close(False, **closure)
    else:
        source = Path(source).resolve()
        repo = HERE.parents[1]
        revision = git(repo, "rev-parse", "HEAD").decode().strip()
        git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
        for member in {source, Path(__file__).resolve(), Path(reader.__file__).resolve()}:
            need(member.read_bytes() == git(repo, "show", revision + ":" + str(member.relative_to(repo))),
                 "unpublished custody and drain control")
        with LOCK.open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            result = close(True, **closure)
    print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    main(__file__, __doc__, reader=reader, build=BUILD, verify_unit=VERIFY_UNIT, slots=(73_841_166, 73_847_915))
