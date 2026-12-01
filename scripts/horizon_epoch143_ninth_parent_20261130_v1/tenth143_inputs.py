"""Restore the tenth epoch 143 input only after independent predecessor verification."""
import argparse
import fcntl
import json
import os
from pathlib import Path

import tenth143_prefix as prefix
from seventh143_inputs import PRIVATE, check_directory

shared = prefix.shared
BASE = prefix.BASE
PACKET = PRIVATE / "epoch143-tenth-bootstrap-20261201-v1"
FIRST, LAST = 61_832_752, 61_834_190
PREVIEW = {
    "path": str(PRIVATE / "horizon-next-143-170-20261201.ZxYzaUrE/EPOCH143_NEXT_PREVIEW.json"),
    "sha256": "7fb463cd95619254a55bee8b22a8654ad74ef38a50c4f07a10a698a62c4fd3d8",
}
ACCEPTED = {
    "path": str(BASE / "NINTH_PREFIX_ACCEPTANCE.json"),
    "sha256": "2baac48d542ae27eebcff0b3b94f6a62d5064e766636d5b05dc37462bcff485f",
}

git, need, read, reference, save = prefix.git, prefix.need, prefix.read, prefix.reference, prefix.save


def inputs():
    preview, accepted = read(PREVIEW), read(ACCEPTED)
    scope = prefix.plan()
    closure = prefix.closure(scope, prefix.READER)
    manifest = read(accepted["segment_manifest"])
    permit = prefix.PARENT / "barrier/allow"
    need(accepted["archive"] == {"path": scope["archive"], "sha256": closure["archive_sha256"]}
         and accepted["segment_manifest"] == closure["manifest"] and accepted["terminal"] == closure["native"]
         and accepted["reader_drained"] and not accepted["publication_authorized"]
         and accepted["producer_invocation_id"] == preview["previous_invocation"] == prefix.READER.invocation
         and preview["parent"] == prefix.ACTOR and preview["parent_contract"] == prefix.CONTRACT
         and preview["permit"] == reference(permit) and permit.read_text() == prefix.READER.invocation
         and (preview["first"], preview["last"], preview["positions"]) == (FIRST, LAST, LAST - FIRST + 1)
         and accepted["terminal_slot"] == manifest["terminal"]["slot"] == FIRST - 1,
         "different epoch 143 predecessor closure or signed interval")
    boot, tip = (read(preview[name + "_generation"]) for name in ("bootstrap", "terminal"))
    for obj, slot in ((boot, FIRST - 1), (tip, LAST)):
        need(Path(obj["name"]).name.startswith(f"snapshot-{slot}-")
             and obj["storage_url"] == f"gs://{obj['bucket']}/{obj['name']}#{obj['generation']}"
             and obj["size"] > 0, "different generation-pinned snapshot")
    need(Path(boot["name"]).name == f"snapshot-{FIRST - 1}-{manifest['terminal']['accounts_hash']}.tar.zst",
         "verified closed archive has a different starting Bank")
    return dict(schema="horizon-143-tenth-source-pair-v1", epoch=143, first=FIRST, last=LAST,
                positions=LAST - FIRST + 1, preceding_interface=prefix.CONTRACT, preceding_owner=prefix.ACTOR,
                preceding_invocation=prefix.READER.invocation, predecessor=ACCEPTED,
                bootstrap=preview["bootstrap_generation"], terminal=preview["terminal_generation"],
                publication_authorized=False), boot, closure


def stage(pair):
    repo = Path(__file__).resolve().parents[2]
    helper = repo / "scripts/restore_bound_gcs_snapshot.py"
    rev = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", rev, "origin/account-updates")
    for path in (Path(__file__).resolve(), Path(prefix.__file__), helper):
        need(path.read_bytes() == git(repo, "show", f"{rev}:{path.relative_to(repo)}"),
             "unpublished input stage " + path.name)
    need(reference(helper)["sha256"] == shared.RESTORE_SHA, "changed restoration helper")
    check_directory(BASE, 0, 0)
    check_directory(PACKET, 1001, 1003)
    pair_pin = save(BASE / "GENERATION_PINNED_PAIR.json", pair)
    shared.seal(BASE / "restore-operator-v1", {helper.name: (helper, 0o444)}, BASE / "RESTORE_PLAN.json")
    return pair_pin


def restore(pair, boot, closure):
    pair_pin = reference(BASE / "GENERATION_PINNED_PAIR.json")
    need(read(pair_pin) == pair, "different staged tenth inputs")
    intake = shared.Intake("tenth", FIRST - 1, BASE, PACKET, pair_pin, prefix.READER.invocation)
    api = shared.adapter()
    with api["LOCK"].open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        need(closure == prefix.closure(prefix.plan(), prefix.READER), "predecessor custody changed under the operation lock")
        if (BASE / "VERIFIED_BOOTSTRAP.json").exists():
            stored = read(reference(BASE / "VERIFIED_BOOTSTRAP.json"))
            return shared.custody(api, pair, boot, stored["intent"], intake)
        disk = (boot["size"] + 4095) // 4096 * 4096 + 128 * shared.MIB
        quote, roster = prefix.quote(api, disk, shared.CAP_RAM, shared.CAP_CPU, time_needed=330,
                                     closed_prefix=closure, intake=intake)
        return shared.restore(api, pair, boot, quote, roster, intake, predecessor_acceptance=ACCEPTED)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "stage", "restore"))
    mode = parser.parse_args().mode
    need(os.geteuid() == 0 and __debug__, "use the bound checkpoint owner")
    os.umask(0o077)
    pair, boot, closure = inputs()
    if mode == "check":
        outcome = pair
    elif mode == "stage":
        outcome = stage(pair)
    else:
        outcome = restore(pair, boot, closure)
    print(json.dumps(outcome, sort_keys=True), flush=True)
