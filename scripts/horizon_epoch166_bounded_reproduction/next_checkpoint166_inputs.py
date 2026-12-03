"""Bind epoch 166 slots 72,022,914–72,029,823 to the verified predecessor and signed snapshots."""

import argparse
import json
import os
from pathlib import Path
import stat
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch147_bounded_entry")]
from successor_inputs import DECODER, exact_file, signed_vote

import capture_enrollment_runtime as runtime
from following166_verify import current_prefix, identity, scope, verify_output
from following_prepare import git, save

BOOT, END = 72_022_913, 72_029_823
PREVIOUS = runtime.RUNTIME / "epoch166-from-72016542-20261203-v1"
STATE = runtime.RUNTIME / "epoch166-next-checkpoint-input-72022913-20261203-v1"
UNIT = "horizon-qualify-166-from-72022913-20261203-v1.service"
EVIDENCE = Path("/home/sol/.jetstreamer-private/anza-epoch166-72029823-evidence-20261203")
PREVIEW = dict(path=str(PREVIOUS / "NEXT_INTERVAL_PREVIEW_72029823.json"),
               sha256="8e5d7bc1ede1f72e22dbec0696650ef69308d5b2b4047499fc4c7bae9fad7f84")
ACCEPTED = dict(path=str(PREVIOUS / "FULL_POH_ACCEPTED.json"),
                sha256="62bea33455dd6ae81dbcb30abd80052fb976e3a4ce2bdc929ee8507097b494fc")
BOOT_METADATA = dict(path=str(EVIDENCE / "GENERATION_72022913.json"),
                     sha256="4261276ba5a6073b725749c37df9762988bc93971f8fc4c98ba505e3b5338987")
BOOT_PREFIX = dict(path=str(EVIDENCE / "72022913.zstd-prefix"),
                   sha256="dc5cb17f0096b19a8e54dd6b57637e70a4ad406d7f695dda411e2d01500c4fec")
END_METADATA = dict(path=str(EVIDENCE / "GENERATION_72029823.json"),
                    sha256="43e4bf8efdc2094c1138852ecca341529733a9a98f8eb8efc7779dd431ca6987")
END_PREFIX = dict(path=str(EVIDENCE / "72029823.zstd-prefix"),
                  sha256="e40beee1c278e9daac301dd0e4cc8707489f335b5828dfe00a0a73209bcd26f6")
END_VOTE = dict(path=str(EVIDENCE / "votes/reference-72029823.json"),
                sha256="109edeb2330ae354477aab928e332f01ef8e82206c7cc249fbbd1e7bcb79a6c4")
need = runtime.need


def snapshot(slot, metadata, prefix, vote):
    obj = runtime.read(metadata)
    bucket, name, generation = (obj[key] for key in ("bucket", "name", "generation"))
    part = runtime.stable(prefix["path"], prefix["sha256"])[1]
    need(bucket == "mainnet-beta-ledger-us-ny5" and name.startswith(f"71711708/hourly/snapshot-{slot}-")
         and name.endswith(".tar.zst") and obj["storage_url"] == f"gs://{bucket}/{name}#{generation}"
         and obj["size"] > len(part) == 4096 and part[:4] == bytes.fromhex("28b52ffd"),
         f"different authenticated snapshot at slot {slot}")
    signed = signed_vote(vote, slot)
    return dict(object=obj["storage_url"], metadata=metadata, prefix=prefix, vote=vote,
                bank_hash=signed["bank_hash"], last_blockhash=signed["last_blockhash"]), obj


def checked_independent_predecessor(prefix, accepted_pin):
    accepted = runtime.read(accepted_pin)
    proof = scope(prefix)
    plan = runtime.read(accepted["admission"])
    archive = accepted["archive"]
    need(prefix.independent and accepted["schema"] == "anza-166-independent-prefix-acceptance-v1"
         and (accepted["epoch"], accepted["first_slot"], accepted["last_slot"]) == (166, prefix.boot + 1, prefix.last)
         and accepted["producer_terminal"] == plan["terminal"] == proof["terminal"]
         and plan["source_pair"] == proof["source_pair"] and plan["segment"] == proof["segment"]
         and (plan["anchor"], plan["endpoint"]) == (proof["anchor"], proof["endpoint"])
         and plan["archive"] == archive and archive["path"] == str(proof["path"])
         and archive["sha256"] == proof["archive_sha256"]
         and all(archive[key] == value for key, value in identity(proof["path"].lstat()).items())
         and (accepted["pid1"]["UNIT"], accepted["pid1"]["INVOCATION_ID"], accepted["pid1"]["MESSAGE_ID"])
         == (prefix.unit, accepted["invocation"], runtime.SUCCESS)
         and accepted["invocation"] == plan["invocation"] and runtime.drained(prefix.unit, runtime.manager(prefix.unit))
         and not accepted["complete_epoch"] and not accepted["publication_authorized"]
         and not plan["publication_authorized"], "different independently verified epoch 166 predecessor")
    stdout = runtime.stable(accepted["stdout"]["path"], accepted["stdout"]["sha256"])[1].decode()
    runtime.stable(accepted["stderr"]["path"], accepted["stderr"]["sha256"])
    counts = verify_output(stdout, proof["anchor"], proof["endpoint"], prefix.boot, prefix.last)
    need(all(accepted[key] == value for key, value in counts.items()), "different accepted PoH coverage")
    return proof


def binding():
    preview = runtime.read(PREVIEW)
    prefix = current_prefix(independent=True)
    proof = checked_independent_predecessor(prefix, ACCEPTED)
    need(preview["epoch"] == 166 and (preview["first_slot"], preview["last_slot"], preview["positions"])
         == (BOOT + 1, END, END - BOOT) and not preview["restore_qualified"] and not preview["publication_authorized"]
         and prefix.state == PREVIOUS and prefix.last == BOOT
         and preview["predecessor_terminal"] == proof["terminal"],
         "different signed preview or prior terminal")
    need(exact_file(DECODER["path"]) == DECODER, "different finalized Vote decoder")
    prior = runtime.read(proof["source_pair"])
    prior_end = prior["checkpoints"][-1]
    boot, bootstrap = snapshot(BOOT, BOOT_METADATA, BOOT_PREFIX, prior_end["vote"])
    end, terminal = snapshot(END, END_METADATA, END_PREFIX, END_VOTE)
    catalog = runtime.read(prior["signed_preview"])["catalog"]
    listing = Path(catalog["path"]).read_text().splitlines()
    start, finish = (listing.index(point["object"]) for point in (boot, end))
    need(exact_file(catalog["path"]) == catalog and finish == start + 1
         and listing.count(boot["object"]) == listing.count(end["object"]) == 1,
         "different versioned snapshot catalog adjacency")
    need(prior["terminal_object"] == preview["bootstrap_object"] == bootstrap
         and preview["terminal_object"] == terminal
         and preview["bootstrap_uri"] == prior_end["object"] == boot["object"]
         and preview["terminal_uri"] == end["object"]
         and boot["bank_hash"] == prior_end["bank_hash"]
         and boot["last_blockhash"] == prior_end["last_blockhash"] == proof["endpoint"]
         and exact_file(prior_end["prefix"]["path"]) == prior_end["prefix"]
         and prior_end["prefix"]["sha256"] == BOOT_PREFIX["sha256"], "different signed successor or bootstrap readback")
    return dict(schema="anza-166-following-input-bound-v1", epoch=166, first_slot=BOOT + 1, last_slot=END,
                positions=END - BOOT, signed_preview=PREVIEW, accepted_predecessor=ACCEPTED,
                producer_terminal=proof["terminal"], bootstrap_object=bootstrap, terminal_object=terminal,
                checkpoints=[boot, end], predecessor_closed_and_verified=True,
                bootstrap_restored=False, replay_admitted=False, publication_authorized=False)


def checked_source():
    pin, source = runtime.document(STATE / "SIGNED_SOURCE_PAIR.json")
    need(source == binding(), "different bound epoch 166 successor input")
    event = runtime.read(source["producer_terminal"])
    return pin, dict(event, invocation=event["pid1"]["INVOCATION_ID"]), source["bootstrap_object"]


def projection():
    from next166_capacity import price
    from next_checkpoint166_capacity import checked_verified_predecessor

    return price(*checked_source(), boot=BOOT, end=END, unit=UNIT,
                 check_predecessor=checked_verified_predecessor)


def save_bound_source(state, build_binding):
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    sources = {Path(__file__).resolve()}
    sources.update(Path(path) for module in tuple(sys.modules.values())
                   if (path := getattr(module, "__file__", None)) and Path(path).is_relative_to(repo))
    need(all(git(repo, "show", f"{revision}:{path.relative_to(repo)}") == path.read_bytes() for path in sources),
         "different published signed-input operator source")
    data = build_binding()
    state.mkdir(mode=0o700, exist_ok=True)
    info = state.lstat()
    need(state.resolve() == state and stat.S_ISDIR(info.st_mode) and info.st_uid == 0
         and stat.S_IMODE(info.st_mode) == 0o700 and info.st_dev == Path("/home/sol").stat().st_dev,
         "different private epoch 166 input directory")
    return save(state / "SIGNED_SOURCE_PAIR.json", data)


def bind():
    return save_bound_source(STATE, binding)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "bind"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the exact epoch 166 evidence owner")
    os.umask(0o077)
    result = binding() if args.action == "check" else bind()
    print(json.dumps(result, sort_keys=True), flush=True)
