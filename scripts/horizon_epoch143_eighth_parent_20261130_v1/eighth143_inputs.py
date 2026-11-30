"""Stage and restore the eighth epoch 143 bootstrap using its exact seventh producer."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "horizon_epoch143_seventh_parent_20261130_v1"))
import seventh143_inputs as previous
import seventh143_predecessor as seventh
from seventh143_inputs import git, need, read, reference, save, seal, shared

FIRST, LAST = 61_825_622, 61_827_172
IID = "5ae469a6ab704487ada61a5792e35081"
BASE = shared.RT / "epoch143-eighth-input-20261130-v1"
DEST = previous.PRIVATE / "epoch143-eighth-bootstrap-20261130-v1"
PREVIOUS = shared.RT / "epoch143-seventh-hourly-20261130-v1"
UNIT = "horizon-qualify-143-seventh-hourly-20261130-v1.service"
SOURCE = dict(path=str(previous.PRIVATE / BASE.name / "SOURCE_INTERVAL.json"),
              sha256="b5f6384008546f208576fb1eea8980c801a2955b4d5f5fd7443326a409d56c2f")
ACTOR = dict(path=str(PREVIOUS / "HELD_OWNER.json"),
             sha256="91e4765c2e677d275a929c191c7d130bfbf2ae4b7bffc7aeb1790247cbb3dc1b")
HOOK = dict(path=str(PREVIOUS / "terminal-capture-v1/ARMED.json"),
            sha256="96a07c893d167b36da93376092c0923cd4bee61289eeec0ce592124732b31a47")


def source_pair():
    interval, prior, actor = read(SOURCE), read(seventh.PAIR), read(ACTOR)
    hook = read(HOOK)
    contract = read(actor["contract"])
    permitted = reference(PREVIOUS / "barrier/allow")
    boot, tip = (read(interval[key]) for key in ("bootstrap", "terminal"))
    catalog = read(interval["catalog"])
    slots = {int(re.search(r"/snapshot-(\d+)-", url)[1]) for urls in catalog.values() for url in urls}
    need(interval["preceding_pair"] == seventh.PAIR and interval["bootstrap"] == prior["terminal"]
         and (interval["first"], interval["last"], interval["positions"]) == (FIRST, LAST, LAST-FIRST+1)
         and contract["last_slot"] == prior["last"] == FIRST-1 and actor["unit"] == contract["unit"] == UNIT
         and actor["producer_invocation_id"] == hook["producer"]["InvocationID"] == IID
         and hook["bindings"]["actor"] == ACTOR and hook["bindings"]["permit"] == permitted
         and read(actor["booking"])["contract"] == actor["contract"] and not contract["archive_publication_authorized"]
         and not interval["payloads_read"] and (PREVIOUS / "barrier/allow").read_text() == IID
         and min(slot for slot in slots if slot > FIRST-1) == LAST, "different adjacent generation or seventh actor")
    for obj, slot, region in ((boot, FIRST-1, "europe-fr2"), (tip, LAST, "us-ny5")):
        name=Path(obj["name"]).name
        need(obj["bucket"] == "mainnet-beta-ledger-"+region and name.startswith(f"snapshot-{slot}-")
             and name.endswith(".tar.zst") and obj["storage_url"] in catalog[region]
             and obj["storage_url"] == f"gs://{obj['bucket']}/{obj['name']}#{obj['generation']}",
             "different generation-pinned endpoint")
    need(boot["generation"] == contract["terminal_generation"] == "1634786446162531"
         and boot["size"] == 2_576_338_171 and tip["generation"] == "1634786648736021"
         and Path(boot["name"]).name == f"snapshot-{FIRST-1}-{contract['terminal_accounts_hash']}.tar.zst",
         "eighth bootstrap differs from the seventh target")
    return dict(schema="horizon-143-eighth-source-pair-v1", epoch=143, interval=SOURCE, first=FIRST, last=LAST,
                positions=LAST-FIRST+1, preceding_interface=actor["contract"], preceding_owner=ACTOR,
                preceding_invocation=IID, preceding_permit=permitted, bootstrap=interval["bootstrap"],
                terminal=interval["terminal"], payloads_read=False, publication_authorized=False)


def require_owner(roster, closed_prefix):
    account=roster["seventh_hourly_143_accounting"]
    owner=account["owner"]
    need(closed_prefix is None and owner["actor"] == ACTOR and owner["iid"] == IID
         and owner["unit"] == UNIT and account["phase"] == owner["phase"], "foreign seventh actor")
    if account["charged"]:
        need(owner["invocation_id"] == IID and owner["phase"] == "released" and not account["resource_credit_bytes"],
             "seventh replay has not released its worker")
    else:
        need(owner["phase"] == "drained" and not any(row["epoch"] == 143 for row in roster["base_169"]["native"]["observed_actors"]),
             "seventh replay still occupies the booked allocation")
        directory = PREVIOUS / "terminal-capture-v1"
        native = reference(directory / "PID1_EXIT.json")
        previous.check_exit(ACTOR, IID, UNIT, read(HOOK), native, read(native), read(reference(directory / "PID1_JOURNAL.json")))


def stage(pair):
    repo=HERE.parents[1]
    helper=HERE.parent/"restore_bound_gcs_snapshot.py"
    rev=git(repo,"rev-parse","HEAD").decode().strip()
    git(repo,"merge-base","--is-ancestor",rev,"origin/account-updates")
    for p in (Path(__file__).resolve(), Path(previous.__file__), Path(shared.__file__), helper):
        need(git(repo,"show",rev+":"+str(p.relative_to(repo))) == p.read_bytes(), "unpublished input stage "+p.name)
    need(reference(helper)["sha256"] == shared.RESTORE_SHA, "changed restoration helper")
    previous.check_directory(BASE,0,0)
    previous.check_directory(DEST,1001,1003)
    pin=save(BASE/"GENERATION_PINNED_PAIR.json",pair)
    seal(BASE/"restore-operator-v1",{helper.name:(helper,0o444)},BASE/"RESTORE_PLAN.json")
    return pin


def main(mode):
    pair=source_pair()
    if mode=="check": return pair
    if mode=="stage": return stage(pair)
    pin=reference(BASE/"GENERATION_PINNED_PAIR.json")
    need(read(pin)==pair,"different staged endpoints")
    intake=shared.Intake("eighth",FIRST-1,BASE,DEST,pin,IID)
    boot=read(pair["bootstrap"])
    api=shared.adapter()
    with api["LOCK"].open("rb") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
        disk=(boot["size"]+4095)//4096*4096 + 128*shared.MIB
        quote,roster=shared.quote(api,disk,shared.CAP_RAM,shared.CAP_CPU,time_needed=330,owner_check=require_owner,intake=intake)
        if mode=="quote": return quote
        accepted=BASE/"SEVENTH_PREFIX_ACCEPTANCE.json"
        return shared.restore(api,pair,boot,quote,roster,intake,predecessor_acceptance=reference(accepted) if accepted.exists() else None)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("check","stage","quote","restore"))
    os.umask(0o077)
    print(json.dumps(main(p.parse_args().mode),sort_keys=True),flush=True)
