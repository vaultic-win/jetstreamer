"""Preserve the exact released epoch 166 startup abort and qualify its retry vacancy."""

import argparse
from contextlib import nullcontext
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch170_checkpoint_suffix")]

import capture_enrollment as capture
import capture_enrollment_runtime as route
from closed_successor import persist
from following_prepare import save
from private_state_receiver import receiver
from retire_unreleased_capture import ATTEMPT_FILES

LOCK = Path("/run/horizon-epoch171-to136-g1.operation.lock")
INVOCATION = "a6620e3f0891454e9513a923d7d2e289"
ABORT = f"RELEASED_STARTUP_ABORT_{INVOCATION}.json"
ABORT_SHA = "81a6dec986548909882bbf65f021ec9d35e7ae6a0dc5ee5ee1e09df773b03ab5"
GRANT_SHA = "fb1a323f7948cded6ae5b97e8d8628047ae5d33e864f6e3684b0acb053ce5e9e"
FAILURE = b"error: private run root parent must be owned by this user and not group/world writable: "
ARCHIVE = f"released-startup-abort-{INVOCATION}"
RETRY = "RELEASED_RETRY_READY.json"


def qualified_generation():
    operator, body = receiver()
    adapter = {"__name__": "_corrected_capture_retirement"}
    exec(compile(body, capture.ADAPTER, "exec"), adapter)
    return operator, adapter


def sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def ensure_drained():
    need = route.need
    need(all(route.drained(unit, route.manager(unit)) for unit in (route.UNIT, route.TIMER, route.GUARD)),
         "the released capture producer or guard is still present")
    need(not os.path.lexists(route.STATE / "FIRST_PROTECTED_WORKER.json"),
         "the released capture contains protected worker evidence")


def exact_abort(fleet):
    need = route.need
    abort_ref, abort = route.document(route.STATE / ABORT, ABORT_SHA)
    owner = abort["owner"]
    saved = fleet[route.FIELD]
    released = saved["grant"]
    need(fleet["owner"] == "/root" and fleet["all_active_status_reports_authenticated_readback"]
         and saved["phase"] == "drained" and saved["actor"]["invocation_id"] == INVOCATION
         and released == {"path": str(route.ADMISSION), "sha256": GRANT_SHA}
         and route.identity(saved) == route.identity(owner) and owner["terminal"]["status"] == "1"
         and abort["schema"] == "horizon-166-released-private-startup-abort-v1"
         and abort["release_consumed"] is True and abort["replay_progress_observed"] is False
         and abort["output_present"] is False and abort["guarded_state_preserved"] is True
         and abort["qualified_parent"] == str(route.RUN / "private")
         and abort["proposed_private_root"] == str(route.RUN / "private/state"),
         "the current fleet does not bind the exact released startup abort")
    inventory = route.read(fleet["authenticated_inventory"])
    row, = (item for item in inventory["entries"] if item["epoch"] == 166)
    need(row["state"] == "missing", "epoch 166 is already present in authenticated inventory")
    return abort_ref, abort


def inspect(fleet_ref, saved, abort):
    need = route.need
    observed = route.observe(fleet_ref)
    need(route.identity(observed) == route.identity(saved), "the released capture drain changed")
    log = route.RUN / "producer.log"
    original, raw = route.stable(log, abort["log"]["sha256"])
    need(original == abort["log"] and b"released after " in raw
         and raw.endswith(FAILURE + os.fsencode(route.RUN) + b"\n")
         and b"progress slot" not in raw, "the log does not prove the released UID startup rejection")
    need({path for path in route.RUN.rglob("*") if path.is_file()}
         == {log, route.RUN / "ledger/genesis.tar.bz2"}, "the released capture produced replay files")
    private = route.RUN / "private"
    need(private.resolve(strict=True) == private and private.stat().st_uid == 1001
         and private.stat().st_mode & 0o077 == 0 and private.stat().st_dev == log.stat().st_dev
         and not os.path.lexists(private / "state"), "the corrected private root is not fresh")

    seals = list(ATTEMPT_FILES) + [route.ADMISSION.name, "POST_GUARD_QUOTE.json", "RETRY_READY.json", "barrier/allow"]
    samples = route.STATE / "guard-receipts"
    sample_paths = sorted(samples.iterdir())
    need(sample_paths and all(re.fullmatch(r"sample-[a-f0-9]{32}\.json", path.name) for path in sample_paths),
         "unexpected release guard receipt")
    files = {name: route.stable(route.STATE / name) for name in seals}
    for path in sample_paths:
        name = str(path.relative_to(route.STATE))
        pin, bytes_ = route.stable(path)
        guard = json.loads(bytes_)
        need(guard["producer_invocation_id"] == INVOCATION
             and guard["guard_invocation_id"] == path.stem.removeprefix("sample-")
             and guard["plan_sha256"] == files["ACTUAL_GUARD_PLAN.json"][0]["sha256"],
             "foreign guard sample in the released attempt")
        files[name] = pin, bytes_
    need(files["barrier/allow"][1] == INVOCATION.encode() and files[route.ADMISSION.name][0] == saved["grant"],
         "different grant or consumed release marker")
    return {**files, "producer.log": (original, raw)}


def preserve(state, evidence, files):
    archive = state / ARCHIVE
    staging = Path(tempfile.mkdtemp(prefix=f".{ARCHIVE}.", dir=state))
    try:
        for name, (_, raw) in files.items():
            path = staging / name
            path.parent.mkdir(mode=0o700, exist_ok=True)
            persist(path, raw)
        entries = {name: dict(original=pin, preserved=dict(path=str(archive / name), sha256=pin["sha256"]))
                   for name, (pin, _) in files.items()}
        save(staging / "ARCHIVE.json", dict(evidence, files=entries))
        sync_directory(staging)
        route.need(not archive.exists(), "a different released attempt archive was already created")
        staging.rename(archive)
        sync_directory(state)
    finally:
        if staging.exists():
            shutil.rmtree(staging)
    return route.document(archive / "ARCHIVE.json")


def validated_archive(archive_ref, archived, abort_ref, abort, corrected):
    need = route.need
    files = archived["files"]
    standard = set(ATTEMPT_FILES) | {route.ADMISSION.name, "POST_GUARD_QUOTE.json", "RETRY_READY.json",
                                     "barrier/allow", "producer.log"}
    archive = route.STATE / ARCHIVE
    need(archive_ref["path"] == str(archive / "ARCHIVE.json")
         and archived["schema"] == "horizon-166-released-startup-abort-archive-v1"
         and archived["abort"] == abort_ref and archived["corrected_unit"] == corrected
         and route.identity(archived["drained_projection"]) == route.identity(abort["owner"])
         and standard < files.keys() and files["producer.log"]["original"] == abort["log"]
         and files[route.ADMISSION.name]["original"] == abort["owner"]["grant"],
         "released attempt archive has different authority")
    for name, entry in files.items():
        need(name in standard or re.fullmatch(r"guard-receipts/sample-[a-f0-9]{32}\.json", name),
             "foreign released archive member")
        original = route.RUN / name if name == "producer.log" else route.STATE / name
        need(entry["original"]["path"] == str(original)
             and entry["preserved"] == dict(path=str(archive / name), sha256=entry["original"]["sha256"]),
             "different released attempt archive mapping")
        route.stable(archive / name, entry["preserved"]["sha256"])
    return files


def clear_attempt(state, run, files, append):
    # Validate all remaining names before altering any. A retry can resume after
    # a failure between filesystem operations when the preserved bytes agree.
    present_guards = {str(path.relative_to(state)) for path in (state / "guard-receipts").iterdir()}
    route.need(present_guards <= files.keys(), "unexpected guard receipt during retirement")
    for name, entry in files.items():
        if name != "producer.log" and os.path.lexists(state / name):
            route.stable(state / name, entry["original"]["sha256"])
    log = run / "producer.log"
    flags = os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK
    with os.fdopen(os.open(log, flags), "r+b") as stream:
        before = os.fstat(stream.fileno())
        route.need(os.path.samestat(before, log.lstat())
                   and stat.S_ISREG(before.st_mode) and before.st_uid == 0 and before.st_nlink == 1
                   and not before.st_mode & 0o022
                   and (before.st_dev, before.st_ino) == (append["device"], append["inode"])
                   and (not before.st_size or sha256(stream.read()).hexdigest()
                        == files["producer.log"]["original"]["sha256"]),
                   "the append log does not match the archived inode and digest")
        for name in files.keys() - {"producer.log"}:
            path = state / name
            if os.path.lexists(path):
                path.unlink()
                sync_directory(path.parent)
        if before.st_size:
            stream.truncate(0)
            stream.flush()
            os.fsync(stream.fileno())
        after = os.fstat(stream.fileno())
        route.need(os.path.samestat(before, after) and after.st_size == 0 and os.path.samestat(after, log.lstat()),
                   "the append log inode changed during retirement")


def released_retry(pin, corrected):
    """Read the complete retirement chain independently of the current cadence."""
    need = route.need
    need(pin["path"] == str(route.STATE / RETRY), "different released retirement receipt")
    retry = route.read(pin)
    abort_ref, abort = exact_abort(route.read(retry["fleet"]))
    vacancy = retry["vacancy"]
    need(retry["schema"] == "horizon-166-released-startup-retry-v1"
         and retry["abort"] == abort_ref and retry["replay_launch_authorized"] is False
         and route.identity(retry["drained_projection"]) == route.identity(abort["owner"])
         and vacancy["phase"] == "vacant" and vacancy["unit"]["Id"] == route.UNIT
         and vacancy["evidence"] == corrected and vacancy["actor"] is None and vacancy["grant"] is None,
         "different released retry vacancy")
    archive_ref = retry["archive"]
    archived = route.read(archive_ref)
    need(archived["replay_launch_authorized"] is False
         and archived["drained_projection"] == route.read(archived["fleet"])[route.FIELD],
         "different archived capture fleet")
    validated_archive(archive_ref, archived, abort_ref, abort, corrected["unit_file"])
    return retry


def retire(fleet_path, *, apply=False):
    need = route.need
    with LOCK.open("rb") if apply else nullcontext() as lock:
        if lock is not None:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        head = capture.latest_fleet()
        need(head["path"] == str(fleet_path), "the released retirement fleet is not current")
        operator, adapter = qualified_generation()
        corrected = adapter["generation"]()
        retry_path = route.STATE / RETRY
        if os.path.lexists(retry_path):
            pin, _ = route.stable(retry_path)
            retry = released_retry(pin, corrected)
            return pin if apply else dict(check_only=True, fleet=head, archive=retry["archive"], retry=pin,
                                           replay_launch_authorized=False)
        fleet = route.read(head)
        abort_ref, abort = exact_abort(fleet)
        old = route.generation()
        need(corrected == dict(old, unit_file=corrected["unit_file"]) and old != corrected,
             "the retry fragment changed another capture binding")
        manager = route.manager(route.UNIT)
        unit_link = Path(manager["FragmentPath"])
        need(not manager["DropInPaths"] and str(unit_link.resolve(strict=True)) in
             (old["unit_file"]["path"], corrected["unit_file"]["path"]), "foreign PID 1 capture fragment")
        ensure_drained()
        parents = capture.parents()
        archive = route.STATE / ARCHIVE / "ARCHIVE.json"
        saved = fleet[route.FIELD]
        if not archive.exists():
            files = inspect(head, saved, abort)
            if not apply:
                need(capture.latest_fleet() == head and capture.parents() == parents, "retirement authority changed")
                return dict(check_only=True, fleet=head, abort=abort_ref, native_operator=operator,
                            corrected_unit=corrected["unit_file"], files=len(files),
                            append_log_inode=route.read(old["append_log"])["inode"], replay_launch_authorized=False)
            need(capture.latest_fleet() == head and capture.parents() == parents, "retirement authority changed")
            archive_ref, archived = preserve(route.STATE, dict(schema="horizon-166-released-startup-abort-archive-v1",
                fleet=head, abort=abort_ref, drained_projection=saved, corrected_unit=corrected["unit_file"],
                replay_launch_authorized=False), files)
        else:
            archive_ref, archived = route.document(archive)
        files = validated_archive(archive_ref, archived, abort_ref, abort, corrected["unit_file"])
        if not apply:
            return dict(check_only=True, fleet=head, abort=abort_ref, archive=archive_ref, replay_launch_authorized=False)
        ensure_drained()
        need(capture.latest_fleet() == head and capture.parents() == parents, "retirement authority changed")
        clear_attempt(route.STATE, route.RUN, files, route.read(old["append_log"]))
        if route.manager(route.UNIT)["ActiveState"] == "failed":
            subprocess.run(["/usr/bin/systemctl", "reset-failed", route.UNIT], check=True, timeout=10)
        ensure_drained()
        vacancy = adapter["observe"](head)
        need(vacancy["phase"] == "vacant" and vacancy["evidence"] == corrected
             and vacancy["actor"] is None and vacancy["grant"] is None
             and capture.latest_fleet() == head and capture.parents() == parents,
             "the corrected capture vacancy could not be revalidated")
        return save(route.STATE / RETRY, dict(schema="horizon-166-released-startup-retry-v1",
                    fleet=head, drained_projection=saved, abort=abort_ref, archive=archive_ref,
                    vacancy=vacancy, replay_launch_authorized=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fleet", type=Path)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    route.need(os.geteuid() == 0 and __debug__, "use the exact capture owner")
    os.umask(0o077)
    print(json.dumps(retire(args.fleet, apply=args.apply), sort_keys=True), flush=True)
