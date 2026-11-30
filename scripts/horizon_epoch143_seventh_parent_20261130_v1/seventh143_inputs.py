"""Prepare the seventh epoch 143 bootstrap from the pinned sixth terminal generation."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import stat
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "horizon_epoch143_sixth_parent_20261130_v1"))
import sixth143_inputs as shared
from following_prepare import git, need, read, reference, save, seal

PRIVATE = Path("/home/sol/.jetstreamer-private")
BASE = shared.RT / "epoch143-seventh-input-20261130-v1"
DEST = PRIVATE / "epoch143-seventh-bootstrap-20261130-v1"
PREVIOUS = shared.RT / "epoch143-sixth-hourly-20261130-v1"
SOURCE = dict(path=str(PRIVATE / BASE.name / "SOURCE_INTERVAL.json"),
              sha256="dbd070d7b3b9f454808ab0dc356efeb05ae82385bc7fe42fb3f57630cb3968d5")
ACTOR = dict(path=str(PREVIOUS / "HELD_OWNER.json"),
             sha256="564cc7108637621d8b1c1993b9548a7b6c8e88d3ff68d8afa32adf8f229d797c")
IID = "448bccf8156c4cc38c74d3ef387bfbd5"
UNIT = "horizon-qualify-143-sixth-hourly-20261130-v1.service"


def source_pair():
    interval, actor = read(SOURCE), read(ACTOR)
    prior = read(interval["preceding_pair"])
    contract = read(actor["contract"])
    permit = PREVIOUS / "barrier/allow"
    need(interval["preceding_pair"] == shared.PAIR and interval["bootstrap"] == prior["terminal"]
         and (interval["first"], interval["last"], interval["positions"]) == (61_819_934, 61_825_621, 5688)
         and contract["last_slot"] == prior["last"] == interval["first"] - 1
         and actor["producer_invocation_id"] == IID and contract["unit"] == actor["unit"] == UNIT
         and read(actor["booking"])["contract"] == actor["contract"]
         and permit.read_text() == IID and not contract["archive_publication_authorized"],
         "different sixth actor, permit or adjacent source")
    boot, terminal = read(interval["bootstrap"]), read(interval["terminal"])
    catalog = read(interval["catalog"])
    for obj, slot in ((boot, prior["last"]), (terminal, interval["last"])):
        name = Path(obj["name"]).name
        need(name.startswith(f"snapshot-{slot}-") and name.endswith(".tar.zst")
             and obj["storage_url"] == f"gs://{obj['bucket']}/{obj['name']}#{obj['generation']}"
             and obj["storage_url"] in catalog[obj["bucket"].removeprefix("mainnet-beta-ledger-")],
             "unregistered snapshot generation")
    need(boot["generation"] == contract["terminal_generation"] and boot["size"] == 2_444_393_233
         and Path(boot["name"]).name == f"snapshot-61819933-{contract['terminal_accounts_hash']}.tar.zst",
         "bootstrap differs from sixth target")
    return dict(schema="horizon-143-seventh-source-pair-v1", epoch=143, interval=SOURCE,
                first=interval["first"], last=interval["last"], positions=interval["positions"],
                preceding_interface=actor["contract"], preceding_owner=ACTOR, preceding_invocation=IID,
                preceding_permit=reference(permit), bootstrap=interval["bootstrap"], terminal=interval["terminal"],
                payloads_read=False, publication_authorized=False)


def check_exit(actor, iid, unit, armed, exit_ref, event, journal):
    need(armed["bindings"]["actor"] == event["producer"] == actor
         and armed["producer"]["InvocationID"] == iid and armed["producer"]["Id"] == unit
         and armed["hooks"]["OnSuccess"] == event["handler"]
         and event["operator"] == armed["operator"]
         and event["monitor"] == dict(MONITOR_UNIT=unit, MONITOR_INVOCATION_ID=iid,
                                      MONITOR_EXIT_CODE="exited", MONITOR_EXIT_STATUS="0", MONITOR_SERVICE_RESULT="success")
         and journal["exit"] == exit_ref, "different terminal owner or unsuccessful exit")
    manager, = journal["events"]
    need(manager["UNIT"] == unit and manager["INVOCATION_ID"] == iid and manager["_PID"] == "1"
         and manager["_UID"] == "0" and manager["MESSAGE_ID"] == "7ad2d189f7e94e70a38c781354912448",
         "missing successful manager event")


def require_owner(roster, closed_prefix):
    account = roster["sixth_hourly_143_accounting"]
    owner = account["owner"]
    need(closed_prefix is None and owner["actor"] == ACTOR and owner["iid"] == IID
         and owner["unit"] == UNIT and account["phase"] == owner["phase"],
         "foreign sixth replay")
    if account["charged"]:
        need(owner["invocation_id"] == IID and owner["phase"] == "released" and not account["resource_credit_bytes"],
             "sixth replay has not released its worker")
        return
    need(owner["phase"] == "drained" and not any(row["epoch"] == 143 for row in roster["base_169"]["native"]["observed_actors"]),
         "sixth replay still booked")
    directory = PREVIOUS / "terminal-capture-v1"
    armed = read(dict(path=str(directory / "ARMED.json"),
                      sha256="816acf38a64771852b5998c837ce9690bdb9c48660865dc748cd8020d3fb1599"))
    exit_ref = reference(directory / "PID1_EXIT.json")
    check_exit(ACTOR, IID, UNIT, armed, exit_ref, read(exit_ref), read(reference(directory / "PID1_JOURNAL.json")))


def check_directory(path, uid, gid):
    if not path.exists():
        path.mkdir(mode=0o700)
        os.chown(path, uid, gid)
    st = path.lstat()
    need(path.resolve(strict=True) == path and stat.S_ISDIR(st.st_mode)
         and (st.st_uid, st.st_gid, stat.S_IMODE(st.st_mode)) == (uid, gid, 0o700),
         "different preparation directory " + str(path))


def stage(pair):
    repo = HERE.parents[1]
    helper = HERE.parent / "restore_bound_gcs_snapshot.py"
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    for path in (Path(__file__).resolve(), Path(shared.__file__), helper):
        need(git(repo, "show", revision + ":" + str(path.relative_to(repo))) == path.read_bytes(),
             "unmerged preparation source " + path.name)
    need(reference(helper)["sha256"] == shared.RESTORE_SHA, "different snapshot restorer")
    check_directory(BASE, 0, 0)
    check_directory(DEST, 1001, 1003)
    binding = save(BASE / "GENERATION_PINNED_PAIR.json", pair)
    seal(BASE / "restore-operator-v1", {"restore_bound_gcs_snapshot.py": (helper, 0o444)}, BASE / "RESTORE_PLAN.json")
    return binding


def main(mode):
    pair = source_pair()
    if mode == "check":
        return pair
    if mode == "stage":
        return stage(pair)
    pin = reference(BASE / "GENERATION_PINNED_PAIR.json")
    need(read(pin) == pair, "different staged source pair")
    intake = shared.Intake("seventh", pair["first"] - 1, BASE, DEST, pin, IID)
    boot = read(pair["bootstrap"])
    api = shared.adapter()
    with api["LOCK"].open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        budget = (boot["size"] + 4095) // 4096 * 4096 + 128 * shared.MIB
        quote, roster = shared.quote(api, budget, shared.CAP_RAM, shared.CAP_CPU,
                                     time_needed=330, owner_check=require_owner, intake=intake)
        if mode == "quote":
            return quote
        accepted_path = BASE / "SIXTH_PREFIX_ACCEPTANCE.json"
        accepted = reference(accepted_path) if accepted_path.exists() else None
        return shared.restore(api, pair, boot, quote, roster, intake, predecessor_acceptance=accepted)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "stage", "quote", "restore"))
    os.umask(0o077)
    print(json.dumps(main(parser.parse_args().mode), sort_keys=True), flush=True)
