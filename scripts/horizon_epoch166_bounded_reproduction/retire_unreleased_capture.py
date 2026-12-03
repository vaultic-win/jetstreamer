"""Preserve an unreleased epoch 166 attempt and reestablish its booked vacancy."""

import argparse
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch170_checkpoint_suffix")]

import capture_enrollment as capture
import capture_enrollment_runtime as legacy
from capture_enrollment_runtime import need
from closed_successor import persist
from following_prepare import save


ATTEMPT_FILES = (
    "START_INTENT.json", "HELD_OWNER.json", "PRESTART_QUOTE.json",
    "ACTUAL_GUARD_PLAN.json", "FIRST_GUARD.json",
)
EXPIRED = b'Error: Custom { kind: Other, error: "epoch 166 guard and capacity release expired" }\n'


def retire(fleet_path, invocation, *, check_only, successor=None, owner_seal=None):
    with Path("/run/horizon-epoch171-to136-g1.operation.lock").open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        head = capture.latest_fleet()
        need(head["path"] == str(fleet_path), "the retry fleet is not current")
        fleet = capture.read(head)
        need(fleet["all_active_status_reports_authenticated_readback"], "unauthenticated retirement fleet")
        if successor is not None:
            from next166_enrollment import operator
            parents = capture.parents()
            provider, writer = parents
            ready = capture.read(capture.read(writer)["ready"])
            member = capture.selected(provider, successor.member)
            writer_member = capture.selected(ready["package"], successor.member)
            need(ready[successor.ready_key + "_observer"] == writer_member
                 and member["sha256"] == writer_member["sha256"], "different enrolled successor adapters")
            route = SimpleNamespace(**runpy.run_path(member["path"]))
            need((route.STATE, route.UNIT, route.OPERATOR) ==
                 (successor.state, successor.unit, operator(successor, owner_seal)),
                 "different successor owner")
        else:
            route = legacy
            parents = capture.active_capture_pair()
            tool = route.STATE / "owner-tools-v2/horizon-epoch166-reproduction-admission"
            route.OPERATOR = capture.stable(tool, executable=True)[0]
        observed = route.observe(head)
        saved = fleet.get(route.FIELD)
        need(observed["phase"] == "drained" and observed["grant"] is None
             and observed["actor"]["invocation_id"] == invocation, "the exact unreleased drain is missing")
        if successor and (saved is None or saved["phase"] == "vacant"):
            vacancy = saved or ready[successor.ready_key + "_initial_vacancy"]
            need((saved is not None or ready["fleet"] == head)
                 and vacancy["phase"] == "vacant" and vacancy["actor"] is None
                 and vacancy["evidence"] == observed["evidence"]
                 and observed["actor"]["fleet"] == head,
                 "the unreleased successor is outside the latest accepted vacancy")
        else:
            need(saved and route.identity(observed) == route.identity(saved), "capture drain changed")
        need(all(route.drained(unit, route.manager(unit)) for unit in (route.UNIT, route.GUARD, route.TIMER)),
             "capture producer or guard is still present")
        forbidden = (route.BARRIER, route.ADMISSION, route.STATE / "POST_GUARD_QUOTE.json",
                     route.STATE / "FIRST_PROTECTED_WORKER.json")
        need(not any(os.path.lexists(path) for path in forbidden), "capture release or progress exists")

        evidence = route.generation()
        log = route.RUN / "producer.log"
        original, raw = capture.stable(log)
        need(raw.endswith(EXPIRED) and raw.count(invocation.encode()) == 3
             and b"released after" not in raw, "capture log does not describe an unreleased expiry")
        need({path for path in route.RUN.rglob("*") if path.is_file()}
             == {log, route.RUN / "ledger/genesis.tar.bz2"}, "capture produced replay files")

        samples = route.STATE / "guard-receipts"
        records = {path.name: capture.stable(path)[0] for path in sorted(samples.glob("sample-*.json"))}
        need(records and len(records) == len(list(samples.iterdir()))
             and all(capture.read(pin)["producer_invocation_id"] == invocation for pin in records.values()),
             "guard samples do not belong to the expired capture")
        receipts = {name: capture.stable(route.STATE / name)[0] for name in ATTEMPT_FILES}
        retry = route.STATE / "RETRY_READY.json"
        if retry.exists():
            receipts[retry.name], previous = route.document(retry)
            need(previous["schema"] == "horizon-166-unreleased-capture-retry-v1"
                 and previous["fleet"] == observed["actor"]["fleet"] and previous["unreleased_gate_only"]
                 and previous["drained_projection"]["actor"]["invocation_id"] != invocation
                 and previous["vacancy"]["evidence"] == evidence, "foreign previous vacancy receipt")

        archive = route.STATE / ("unreleased-" + invocation)
        need(not os.path.lexists(archive) and capture.parents() == parents
             and capture.latest_fleet() == head, "capture retry authority changed")
        if check_only:
            return dict(fleet=head, invocation=invocation, producer_log=original, checked=True)

        archive.mkdir(mode=0o700)
        preserve = archive / log.name
        persist(preserve, raw)
        preserved = capture.stable(preserve, original["sha256"])[0]
        retired = save(archive / "DRAINED.json", dict(
            fleet=head, actor=observed, original_log=original, preserved_log=preserved,
            receipts=receipts, guards=records, release_existed=False, canonical_publication_authorized=False))
        for name in receipts:
            (route.STATE / name).rename(archive / name)
        samples.rename(archive / samples.name)
        samples.mkdir(mode=0o700)
        for directory in (archive, route.STATE):
            fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)

        with log.open("r+b") as file:
            need(sha256(file.read()).hexdigest() == original["sha256"], "capture log changed before reset")
            file.truncate(0)
            file.flush()
            os.fsync(file.fileno())
        subprocess.run(["/usr/bin/systemctl", "reset-failed", route.UNIT], check=True, timeout=10)
        vacancy = route.observe(head)
        need(vacancy["phase"] == "vacant" and vacancy["evidence"] == evidence, "vacancy did not revalidate")
        return save(retry, dict(schema="horizon-166-unreleased-capture-retry-v1",
                               fleet=head, drained_projection=observed, vacancy=vacancy,
                               unreleased_gate_only=True, retired=retired))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fleet", type=Path)
    parser.add_argument("invocation")
    parser.add_argument("--check-only", action="store_true")
    routes = parser.add_mutually_exclusive_group()
    routes.add_argument("--next-checkpoint", action="store_true")
    routes.add_argument("--after-72022913", action="store_true")
    routes.add_argument("--after-72029823", action="store_true")
    parser.add_argument("--owner-seal-sha256")
    args = parser.parse_args()
    need(os.geteuid() == 0 and re.fullmatch(r"[0-9a-f]{32}", args.invocation), "use the exact capture owner")
    need(args.owner_seal_sha256 is None or args.after_72029823, "unexpected checkpoint owner seal")
    os.umask(0o077)
    successor = None
    if args.next_checkpoint or args.after_72022913 or args.after_72029823:
        from next166_enrollment import AFTER_72029823, AFTER_VERIFIED, FIRST
        successor = (AFTER_72029823 if args.after_72029823 else
                     AFTER_VERIFIED if args.after_72022913 else FIRST)
    print(json.dumps(retire(args.fleet, args.invocation, check_only=args.check_only,
                            successor=successor, owner_seal=args.owner_seal_sha256)), flush=True)
