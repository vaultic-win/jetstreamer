"""Verify the closed sixth epoch 143 prefix and bind its original producer to the seventh bootstrap."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import stat
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import seventh143_inputs as incoming
import sixth143_predecessor as prefix
from seventh143_inputs import ACTOR, BASE, IID, PREVIOUS, UNIT, need, read, reference, save, shared

PAIR = dict(path=str(BASE / "GENERATION_PINNED_PAIR.json"),
            sha256="bf3e3b0dcabc78ce021658cc30e1aa0d05c00c88a515f6ac125723dbdb1d75b7")
HOOK = dict(path=str(PREVIOUS / "terminal-capture-v1/ARMED.json"),
            sha256="816acf38a64771852b5998c837ce9690bdb9c48660865dc748cd8020d3fb1599")
READER = prefix.Reader("sixth", BASE, 61_818_362, 61_819_933, IID, runtime_seconds=50)
DRAIN = BASE / "SIXTH_TERMINAL_NATIVE_DRAIN.json"
PLAN = BASE / "SIXTH_PREFIX_READER_PLAN.json"
INTAKE = shared.Intake("seventh", READER.last, BASE, incoming.DEST, PAIR, IID)


def plan():
    pair, hook = read(PAIR), read(HOOK)
    need(pair == incoming.source_pair() and pair["preceding_owner"] == ACTOR
         and hook["bindings"]["permit"] == pair["preceding_permit"]
         and hook["producer_restarted"] is False, "different sixth producer or source interval")
    return prefix.bound_plan(READER, PAIR, pair, read(pair["bootstrap"]), HOOK)


def closed(scope, reader, initial=False):
    need(reader == READER, "unexpected predecessor")
    closure = prefix.closed(scope, reader, allow_initial_mode=initial)
    journal = reference(Path(scope["exit_path"]).with_name("PID1_JOURNAL.json"))
    content = read(journal)
    need(content["exit"] == closure["native"] and content["events"] == [closure["manager"]],
         "native terminal journal differs from PID1")
    return dict(closure, native_journal=journal)


def close(scope):
    """Narrow the closed archive's producer-default mode before the independent reader opens it."""
    api = shared.adapter()
    with api["LOCK"].open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        closure = closed(scope, READER, initial=True)
        path = Path(scope["archive"])
        parent = path.parent.stat()
        need(stat.S_IMODE(parent.st_mode) == 0o700 and (parent.st_uid, parent.st_gid) == (1001, 1003),
             "different private archive directory")
        with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as file:
            st = os.fstat(file.fileno())
            pinned = closure["archive_identity"]
            need((st.st_dev, st.st_ino, st.st_mtime_ns, st.st_size)
                 == tuple(pinned[key] for key in ("device", "inode", "mtime_ns", "bytes"))
                 and stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and (st.st_uid, st.st_gid) == (1001, 1003),
                 "archive changed since terminal inspection")
            mode = stat.S_IMODE(st.st_mode)
            if mode == 0o644:
                save(BASE / "SIXTH_ARCHIVE_OWNER_ONLY_INTENT.json",
                     dict(scope=reference(PLAN), terminal=closure["native"], manifest=closure["manifest"],
                          archive=str(path), identity=pinned, previous_mode="0644", reader_mode="0600"))
                os.fchmod(file.fileno(), 0o600)
            else:
                need(mode == 0o600, "unexpected retained archive mode")
        need(closed(scope, READER) == closure, "closure changed while settling reader mode")
        return save(DRAIN, dict(scope=reference(PLAN), closure=closure))


def require_owner(roster, closure):
    account = roster["sixth_hourly_143_accounting"]
    owner = account["owner"]
    native = read(closure["native"])["monitor"]
    event = closure["manager"]
    observed = read(roster["fleet"])["current_private143_sixth_hourly"]
    need(account["phase"] == owner["phase"] == "drained" and not account["charged"]
         and owner["iid"] == native["MONITOR_INVOCATION_ID"] == event["INVOCATION_ID"] == IID
         and owner["unit"] == native["MONITOR_UNIT"] == event["UNIT"] == UNIT
         and owner["actor"] == observed["held_owner"] == ACTOR
         and not any(row["epoch"] == 143 for row in roster["base_169"]["native"]["observed_actors"]),
         "different sixth producer or undrained compute owner")
    if observed["phase"] == "terminal":
        receipt = observed["native_terminal"]
        need(receipt["invocation_id"] == IID and receipt["cursor"] == event["__CURSOR"],
             "different terminal observation")
    else:
        # The preceding half-hour sample can still describe this exact invocation in replay.
        # Its later PID1 terminal, unit/cgroup drain and private archive were all checked live.
        actor = read(ACTOR)
        need(observed["phase"] == "worker" and observed["actor"] == actor
             and observed["unit"]["InvocationID"] == actor["producer_invocation_id"] == IID
             and observed["unit"]["Id"] == UNIT and int(observed["unit"]["MainPID"]) == actor["producer_pid"]
             and observed["first_progress"] == read(HOOK)["bindings"]["progress"]
             and not observed.get("native_terminal"), "unexpected preceding fleet observation")


def quote(api, disk, ram, cpu, **kwargs):
    # The prior 2.49 GB reader took 22s with this half-core and 512 MiB allocation.
    # Bind the shorter runtime to the actual closed 404 MB segment before admission.
    closure = kwargs["closed_prefix"]
    need(closure["archive_identity"]["bytes"] == 404_424_305
         and closure["archive_sha256"] == "55500268806f8d0de620c8fa84438e50f5834f2d7774f267ee05d1da27fcd83b",
         "different closed sixth archive for the bounded reader")
    return shared.quote(api, disk, ram, cpu, owner_check=require_owner, intake=INTAKE, **kwargs)


def accepted_inputs(scope):
    pair = read(PAIR)
    closure = closed(scope, READER)
    drain = reference(DRAIN)
    need(read(drain) == dict(scope=reference(PLAN), closure=closure), "different sixth drain")
    pin = reference(READER.acceptance)
    acceptance = read(pin)
    intent = acceptance["verification_intent"]
    need(prefix.attest(scope, closure, Path(intent["path"]).parent, intent, READER, closed) == pin,
         "changed sixth archive or verification")
    boot = read(pair["bootstrap"])
    restore = reference(BASE / "VERIFIED_BOOTSTRAP.json")
    recorded = read(restore)
    restore_intent = recorded["intent"]
    need(shared.custody(shared.adapter(), pair, boot, restore_intent, INTAKE) == restore,
         "different restored seventh bootstrap")
    custody = read(recorded["local_native_custody"])
    st = Path(custody["snapshot"]["path"]).stat()
    local = recorded["file"]
    prior = read(pair["preceding_interface"])
    for item in (prior["worker"], prior["genesis"]):
        need(reference(Path(item["path"])) == item, "changed epoch 143 historical input")
    need(acceptance["terminal_slot"] == custody["slot"] == pair["first"]-1
         and int(boot["generation"]) == custody["generation"] and not pair["publication_authorized"],
         "closed prefix does not meet the seventh source")
    return save(BASE / "SEVENTH_VERIFIED_INPUTS.json",
                dict(schema="anza-epoch143-seventh-verified-inputs-v1",span=[pair["first"],pair["last"]],
                     positions=pair["positions"],source_pair=PAIR,source_restore=restore,
                     source_intake=recorded["receipt"],private_native_custody=recorded["local_native_custody"],
                     local_file=dict(path=custody["snapshot"]["path"],size=st.st_size,device=st.st_dev,
                                     inode=st.st_ino,links=st.st_nlink,mtime_ns=st.st_mtime_ns,sha256=local["sha256"]),
                     sixth_terminal=closure["native"],sixth_native_drain=drain,predecessor_reader_plan=reference(PLAN),
                     predecessor_acceptance=pin,independent_validation=acceptance["independent_validation"],
                     terminal_generation_identity_only=int(read(pair["terminal"])["generation"]),
                     terminal_generation_metadata=pair["terminal"],worker=prior["worker"],genesis=prior["genesis"],
                     producer_launched=False,publication_authorized=False))


def main(mode):
    scope = plan()
    if mode == "check":
        return scope
    repo = HERE.parents[1]
    rev = shared.git(repo, "rev-parse", "HEAD").decode().strip()
    shared.git(repo, "merge-base", "--is-ancestor", rev, "origin/account-updates")
    for path in (Path(__file__).resolve(), Path(prefix.__file__), Path(incoming.__file__), Path(shared.__file__)):
        need(shared.git(repo, "show", rev + ":" + str(path.relative_to(repo))) == path.read_bytes(),
             "unpublished predecessor qualification source " + path.name)
    if mode == "plan":
        return save(PLAN, scope)
    need(read(reference(PLAN)) == scope, "different staged sixth verification")
    if mode == "close":
        return close(scope)
    need(read(reference(DRAIN)) == dict(scope=reference(PLAN), closure=closed(scope, READER)),
         "different closed private prefix")
    if mode == "verify":
        return prefix.verify(scope, READER, quote, closed)
    return accepted_inputs(scope)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "plan", "close", "verify", "accept"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the private receipt owner")
    os.umask(0o077)
    print(json.dumps(main(args.mode), sort_keys=True), flush=True)
