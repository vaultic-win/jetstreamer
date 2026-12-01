"""Independently read the drained ninth epoch 143 segment for the tenth input."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import stat
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ninth143_predecessor as previous

prefix = previous.prefix
shared = previous.shared
RT = shared.RT
BASE = RT / "epoch143-tenth-input-20261201-v1"
PARENT = RT / "epoch143-ninth-hourly-20261130-v1"
ACTOR = dict(path=str(PARENT / "HELD_OWNER.json"),
             sha256="5ca9836de14659b712b59ac7c54b7904045d12279a6835fee5c942bc18a220f2")
CONTRACT = dict(path=str(PARENT / "contract-v1/LAUNCH_PROFILE.json"),
                sha256="921894ae978345ba7dfb56f47bffad9593ffa707829b382d4a6704de48139178")
UNIT = "horizon-qualify-143-ninth-hourly-20261130-v1.service"
READER = prefix.Reader("ninth", BASE, 61_827_172, 61_832_751, "c3663fa6fd874553b298cdf18aca87b8")
git, need, read, reference, save = (shared.git, shared.need, shared.read, shared.reference, shared.save)


def plan():
    actor, contract = read(ACTOR), read(CONTRACT)
    archive = Path(contract["prepared_output_file"])
    need(actor["unit"] == contract["unit"] == UNIT and actor["contract"] == CONTRACT
         and actor["producer_invocation_id"] == READER.invocation
         and (contract["bootstrap_slot"], contract["start_slot"], contract["last_slot"]) ==
             (READER.boot, READER.boot + 1, READER.last)
         and archive.parent == Path(contract["private_run"])
         and archive.name == f"epoch-143-through-{READER.last}.jet"
         and contract["worker"]["sha256"] == prefix.WORKER
         and reference(prefix.VALIDATOR)["sha256"] == prefix.VALIDATOR_SHA
         and not contract["archive_publication_authorized"],
         "different ninth epoch 143 contract")
    return dict(scope=CONTRACT, producer=ACTOR, archive=str(archive),
                manifest=str(archive.with_suffix(".jet.segment.json")),
                guard_timer=contract["guard_timer"], validator=reference(prefix.VALIDATOR))


def closure(scope, reader, initial=False):
    need(reader == READER and scope == plan(), "different retained read")
    actor, contract = read(ACTOR), read(CONTRACT)
    boot = actor["boot_id"].replace("-", "")
    events = prefix.journal(["_PID=1", "_UID=0", f"_BOOT_ID={boot}", f"UNIT={UNIT}",
                             f"INVOCATION_ID={READER.invocation}"])
    success = [row for row in events if row["MESSAGE_ID"] == prefix.SUCCESS]
    need(len(success) == 1 and not any(row["MESSAGE_ID"] == "98e322203f7a4ed290d09fe03c09fe15"
                                      for row in events), "different ninth epoch 143 PID 1 outcome")
    manager, = success
    event, = prefix.journal([f"_BOOT_ID={boot}", f"_SYSTEMD_UNIT={UNIT}",
                             f"_SYSTEMD_INVOCATION_ID={READER.invocation}",
                             f"_PID={actor['producer_pid']}",
                             f"--grep=private hourly continuation invocation {READER.invocation} closed at slot {READER.last}:"])
    need(event["MESSAGE"].endswith(scope["manifest"])
         and int(event["__MONOTONIC_TIMESTAMP"]) <= int(manager["__MONOTONIC_TIMESTAMP"]),
         "different ninth invocations in producer close and PID 1")
    timer = scope["guard_timer"]
    units = [prefix.drained(name) for name in (UNIT, timer, timer.replace(".timer", ".service"))]
    archive, manifest = (Path(scope[key]) for key in ("archive", "manifest"))
    identities = []
    for artifact in (archive, manifest):
        st = artifact.lstat()
        modes = (0o600, 0o644) if initial and artifact == archive else (0o600,)
        need(artifact.resolve(strict=True) == artifact and stat.S_ISREG(st.st_mode)
             and st.st_nlink == 1 and (st.st_uid, st.st_gid) == (1001, 1003)
             and stat.S_IMODE(st.st_mode) in modes and st.st_size > 0, "foreign retained artifact")
        identities.append(dict(device=st.st_dev, inode=st.st_ino, mtime_ns=st.st_mtime_ns, bytes=st.st_size))
    manifest_ref = reference(manifest)
    body = read(manifest_ref)
    need(body["epoch"] == 143 and body["bootstrap"]["slot"] == reader.boot
         and body["terminal"]["slot"] == reader.last
         and body["terminal"]["accounts_hash"] == contract["terminal_accounts_hash"]
         and body["worker_executable_sha256"] == prefix.WORKER
         and body["output_slot_start"] == reader.boot + 1
         and body["output_slot_count"] == reader.last - reader.boot
         and re.fullmatch("[0-9a-f]{64}", body["archive_sha256"])
         and not os.path.lexists(str(archive) + ".sha256"), "different ninth private archive")
    journal_path = BASE / "NINTH_PID1_JOURNAL.json"
    if journal_path.exists():
        pin = reference(journal_path)
        need(read(pin) == manager, "retained PID 1 journal event changed")
    else:
        pin = save(journal_path, manager)
    return dict(native=pin, manager=manager, close_event=event, units=units, archive_identity=identities[0],
                manifest_identity=identities[1], manifest=manifest_ref, archive_sha256=body["archive_sha256"])


def quote(api, disk, ram, cpu, **kwargs):
    def check_owner(roster, closed):
        account = roster["ninth_hourly_143_accounting"]
        owner = account["owner"]
        fleet_row = read(roster["fleet"])["current_private143_ninth_hourly"]
        need(account["phase"] == owner["phase"] == "drained" and not account["charged"]
             and owner["actor"] == fleet_row["held_owner"] == ACTOR
             and owner["iid"] == closed["manager"]["INVOCATION_ID"] == READER.invocation
             and owner["unit"] == UNIT and fleet_row["phase"] == "terminal"
             and fleet_row["native_terminal"]["cursor"] == closed["manager"]["__CURSOR"]
             and not any(row["epoch"] == 143 for row in roster["base_169"]["native"]["observed_actors"]),
             "ninth replay has not fully drained")
    return shared.quote(api, disk, ram, cpu, owner_check=check_owner, **kwargs)


def settle(scope):
    api = shared.adapter()
    with api["LOCK"].open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        closed = closure(scope, READER, initial=True)
        with os.fdopen(os.open(scope["archive"], os.O_RDONLY | os.O_NOFOLLOW), "rb") as archive:
            st = os.fstat(archive.fileno())
            identity = closed["archive_identity"]
            need((st.st_dev, st.st_ino, st.st_mtime_ns, st.st_size) ==
                 tuple(identity[key] for key in ("device", "inode", "mtime_ns", "bytes")),
                 "changed ninth archive inode")
            if stat.S_IMODE(st.st_mode) == 0o644:
                save(BASE / "NINTH_OWNER_ONLY_INTENT.json", dict(scope=scope, closure=closed))
                os.fchmod(archive.fileno(), 0o600)
        need(closure(scope, READER) == closed, "different closed archive")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "verify"))
    args = parser.parse_args()
    os.umask(0o077)
    need(os.geteuid() == 0 and __debug__, "use the private checkpoint operator")
    scope = plan()
    if args.mode == "check":
        print(json.dumps(scope, sort_keys=True))
    else:
        source = Path(__file__).resolve()
        repo = source.parents[2]
        rev = git(repo, "rev-parse", "HEAD").decode().strip()
        git(repo, "merge-base", "--is-ancestor", rev, "origin/account-updates")
        need(source.read_bytes() == git(repo, "show", rev + ":" + str(source.relative_to(repo))),
             "unpublished independent reader operator")
        BASE.mkdir(mode=0o700, exist_ok=True)
        status = BASE.lstat()
        need(BASE.resolve() == BASE and status.st_uid == 0 and stat.S_IMODE(status.st_mode) == 0o700,
             "unsafe tenth input directory")
        settle(scope)
        print(json.dumps(prefix.verify(scope, READER, quote, closure), sort_keys=True))
