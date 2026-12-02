"""Verify epoch 143’s tenth checkpoint when the original guarded replay exits."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import stat
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import tenth143_prefix as predecessor
from tenth143_terminal import UNIT
from seventh143_inputs import check_directory

prefix, shared = predecessor.prefix, predecessor.shared
read, reference, save, need = shared.read, shared.reference, shared.save, shared.need
PARENT = shared.RT / "epoch143-tenth-hourly-20261130-v1"
BASE = shared.RT / "epoch143-eleventh-input-20261201-v1"
PRIVATE = Path("/home/sol/.jetstreamer-private")
ACTOR = dict(path=str(PARENT / "HELD_OWNER.json"),
             sha256="a40fc77fbb720aa30710ae015e7378c916fa5a51618bb93712937d9b81d23351")
PREVIEW = dict(path=str(PRIVATE / "epoch143-eleventh-preview-20261201-v1/NEXT_INTERVAL.json"),
               sha256="4e0019d95022343282af51e78a3c9204c34a328fe20c2ac71cc5cf9246e51089")
READER = prefix.Reader("tenth", BASE, 61_832_751, 61_834_190, "394b22fcab374b158d6f32da17ab5213")
PLAN = BASE / "TENTH_PREFIX_READER_PLAN.json"
BOOTSTRAP = BASE / "VERIFIED_BOOTSTRAP.json"


def plan():
    actor = read(ACTOR)
    preview = read(PREVIEW)
    launch = actor["contract"]
    hook = reference(PARENT / "terminal-capture-v1/ARMED.json")
    need(actor["unit"] == UNIT and actor["producer_invocation_id"] == READER.invocation
         and preview["predecessor"] == ACTOR
         and (preview["first"], preview["last"]) == (READER.last + 1, 61_841_193),
         "different tenth replay or eleventh interval")
    pair = dict(preceding_interface=launch, preceding_owner=ACTOR)
    return prefix.bound_plan(READER, PREVIEW, pair, read(preview["bootstrap"]), hook)


def settle(scope, api, *, reader=READER, plan_path=PLAN):
    with api["LOCK"].open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        closed = prefix.closed(scope, reader, allow_initial_mode=True)
        archive = Path(scope["archive"])
        with os.fdopen(os.open(archive, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as handle:
            status = os.fstat(handle.fileno())
            identity = closed["archive_identity"]
            need((status.st_dev, status.st_ino, status.st_mtime_ns, status.st_size)
                 == tuple(identity[key] for key in ("device", "inode", "mtime_ns", "bytes"))
                 and status.st_nlink == 1 and (status.st_uid, status.st_gid) == (1001, 1003),
                 "different closed predecessor archive")
            mode = stat.S_IMODE(status.st_mode)
            if mode == 0o644:
                save(reader.base / f"{reader.phase.upper()}_ARCHIVE_OWNER_ONLY_INTENT.json",
                     dict(scope=reference(plan_path), closure=closed))
                os.fchmod(handle.fileno(), 0o600)
            else:
                need(mode == 0o600, "unexpected tenth archive mode")
        need(prefix.closed(scope, reader) == closed, "closure changed before the independent read")


def require_owner(roster, closure, *, reader=READER, actor_ref=ACTOR, unit=UNIT):
    accounting = roster[f"{reader.phase}_hourly_143_accounting"]
    owner = accounting["owner"]
    observed = read(roster["fleet"])[f"current_private143_{reader.phase}_hourly"]
    manager = closure["manager"]
    need(accounting["phase"] == owner["phase"] == "drained" and not accounting["charged"]
         and owner["actor"] == observed["held_owner"] == actor_ref
         and owner["iid"] == manager["INVOCATION_ID"] == reader.invocation
         and owner["unit"] == manager["UNIT"] == unit
         and not any(row["epoch"] == 143 for row in roster["base_169"]["native"]["observed_actors"]),
         "predecessor replay has not fully drained")
    if observed["phase"] == "terminal":
        terminal = observed["native_terminal"]
        need(terminal["invocation_id"] == reader.invocation and terminal["cursor"] == manager["__CURSOR"],
             "different terminal fleet observation")
    else:
        actor = read(actor_ref)
        need(observed["phase"] == "worker" and observed["actor"] == actor
             and observed["unit"]["InvocationID"] == reader.invocation
             and observed["unit"]["Id"] == unit
             and int(observed["unit"]["MainPID"]) == actor["producer_pid"]
             and observed["first_progress"] == read(closure["native"])["progress"]
             and not observed.get("native_terminal"), "different live fleet predecessor")


def quote(api, disk, ram, cpu, **kwargs):
    intake = shared.Intake("eleventh", READER.last, BASE, PRIVATE / BASE.name, PREVIEW, READER.invocation)
    return shared.quote(api, disk, ram, cpu, owner_check=require_owner, intake=intake, **kwargs)


def published_source(*sources):
    repo = HERE.parents[1]
    rev = shared.git(repo, "rev-parse", "HEAD").decode().strip()
    shared.git(repo, "merge-base", "--is-ancestor", rev, "origin/account-updates")
    for module in sources:
        path = Path(module).resolve()
        need(shared.git(repo, "show", rev + ":" + str(path.relative_to(repo))) == path.read_bytes(),
             "unpublished checkpoint reader source")


def verify(scope):
    published_source(__file__, prefix.__file__, shared.__file__)
    check_directory(BASE, 0, 0)
    save(PLAN, scope)
    settle(scope, shared.adapter())
    return prefix.verify(scope, READER, quote, wait_for_lock=True)


def restore(scope, accepted, *, reader=READER, preview_ref=PREVIEW, next_name="eleventh", quote_fn=quote,
            cpu_micros=shared.CAP_CPU, runtime_seconds=240, gcloud_account=None):
    helper = HERE.parent / "restore_bound_gcs_snapshot.py"
    published_source(helper)
    preview = read(preview_ref)
    first, last = preview["first"], preview["last"]
    boot, tip = (read(preview[key]) for key in ("bootstrap", "terminal"))
    for source, slot in ((boot, first - 1), (tip, last)):
        need(Path(source["name"]).name.startswith(f"snapshot-{slot}-")
             and source["storage_url"] == f"gs://{source['bucket']}/{source['name']}#{source['generation']}"
             and source["size"] > 0, "different generation-pinned successor snapshot")
    pair = dict(schema=f"horizon-143-{next_name}-source-pair-v1", epoch=143, first=first, last=last,
                positions=last - first + 1, preceding_interface=scope["scope"], preceding_owner=scope["producer"],
                preceding_invocation=reader.invocation, predecessor=accepted,
                bootstrap=preview["bootstrap"], terminal=preview["terminal"], publication_authorized=False)
    base = reader.base
    packet = PRIVATE / base.name
    check_directory(packet, 1001, 1003)
    pair_pin = save(base / "GENERATION_PINNED_PAIR.json", pair)
    intake = shared.Intake(next_name, reader.last, base, packet, pair_pin, reader.invocation,
                           cpu_micros, runtime_seconds, gcloud_account=gcloud_account)
    need(reference(helper)["sha256"] == shared.RESTORE_SHA, "changed restoration helper")
    shared.seal(intake.restorer.parent, {helper.name: (helper, 0o444)}, base / "RESTORE_PLAN.json")
    api = shared.adapter()
    with api["LOCK"].open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        closed = prefix.closed(scope, reader)
        receipt = read(accepted)
        need(receipt["producer_invocation_id"] == reader.invocation and receipt["terminal_slot"] == first - 1
             and receipt["reader_drained"] and not receipt["publication_authorized"]
             and receipt["terminal"] == closed["native"] and receipt["segment_manifest"] == closed["manifest"]
             and receipt["archive"] == dict(path=scope["archive"], sha256=closed["archive_sha256"]),
             "different verified predecessor checkpoint")
        bootstrap = base / "VERIFIED_BOOTSTRAP.json"
        if bootstrap.exists():
            stored = read(reference(bootstrap))
            return shared.custody(api, pair, boot, stored["intent"], intake)
        disk = (boot["size"] + 4095) // 4096 * 4096 + 128 * shared.MIB
        budget, roster = quote_fn(api, disk, shared.CAP_RAM, intake.cpu_micros,
                                  time_needed=intake.runtime_seconds + 90, closed_prefix=closed)
        return shared.restore(api, pair, boot, budget, roster, intake, predecessor_acceptance=accepted)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "verify", "prepare"))
    args = parser.parse_args()
    os.umask(0o077)
    need(os.geteuid() == 0 and __debug__, "use the private checkpoint operator")
    scope = plan()
    result = scope
    if args.mode != "check":
        result = verify(scope)
    if args.mode == "prepare":
        result = restore(scope, result)
    print(json.dumps(result, sort_keys=True), flush=True)
