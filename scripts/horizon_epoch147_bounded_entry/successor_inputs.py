"""Bind the adjacent epoch 147 replay to its pinned snapshots and finalized votes."""

import argparse
from hashlib import file_digest
import json
import os
from pathlib import Path
import stat
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "horizon_epoch170_checkpoint_suffix"))
from following_prepare import need, read

PRIVATE = Path("/home/sol/.jetstreamer-private")
RT = Path("/var/lib/jetstreamer/horizon_runtime_data")
PREVIEW = RT / "epoch147-next-checkpoint-preview-20261201-v1"
PREVIOUS = PRIVATE / "epoch147-production-20261201-v1"
PRIOR_INPUT = PRIVATE / "epoch147-first-hourly-20261128.tzPuWPQ5"
VOTES = PRIVATE / "horizon-147-successor-vote.BEEYHAS9/votes"
BASE = RT / "epoch147-second-hourly-input-20261202-v1"
PACKET = PRIVATE / BASE.name
RUN = PRIVATE / "epoch147-second-hourly-20261202-v1"
PREDECESSOR = "89b66cce46fb48019916f1929ff32e1e"
UNIT = "horizon-qualify-147-first-hourly-20261201-v1.service"
NEXT_UNIT = "horizon-qualify-147-second-hourly-20261202-v1.service"
BOOT, LAST = 63_515_794, 63_522_671
BOOT_ACCOUNT = "9UmVJkhcGCvVpxrrvSa2ZcXJ3JfKjVDY1dLkg2p4XvuQ"
LAST_ACCOUNT = "GxnsmLpX786akvyb4UgX6ABA35rprXHvMXGBgMCQERAu"
ALIAS = Path("/run/horizon-147-bounded")
VOTE_PROGRAM = "Vote111111111111111111111111111111111111111"
BASE58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
DONE = "7ad2d189f7e94e70a38c781354912448"


def pin(path, sha256):
    return dict(path=str(path), sha256=sha256)


ACTOR = pin(PREVIOUS / "HELD_OWNER.json", "2a5a5497afcb049057a4bde4226f4c8e85659082ab0da4ab778d816e7f8595f7")
PROFILE = pin(PREVIOUS / "PRODUCTION_PROFILE_V1.json", "ae7b799ec213128cd53f63b80936394301b52ee08bc4c2ed715871362b9cd059")
PERMIT = pin(PREVIOUS / "control-v1/PERMIT.json", "e0d17b532cdb8ebf3abe57d9a22b4243d70e43e734350612e55d390dd1ead276")
BOOT_METADATA = pin(PRIOR_INPUT / f"TERMINAL_{BOOT}.json", "d1c4522c51c29e511dbe9ddd2c34512f8f787cb2d28fe5b99dc30c625d83bf66")
LAST_METADATA = pin(PREVIEW / f"GENERATION_{LAST}.json", "03e48da20276d93f6066ac12df108e010970e9418eac43eb65fb756864b8ee61")
BOOT_VOTE = pin(PRIOR_INPUT / f"votes/reference-{BOOT}.json", "be34b054bcc3a302f8e70febaddb18370268ecb23bba17694261b1b70796db1d")
LAST_VOTE = pin(VOTES / f"reference-{LAST}.json", "96e88aac1c0ffc09963be585e2a312e2fc9ff9c766fda59552a1770c7232b8b1")
DECODER = pin(Path("/home/sol/.local/share/solana/install/active_release/bin/solana").resolve(),
              "9e44f121bcb864c3592e7254c1ad553be085b31125531be8e53fd60e2c93076d")
NODE_SHA = "bf702870fa328cf3fc43dd12a3943cab059fb7b0aa4ea1d3753c6a09b940cd71"
WORKER_SHA = "3ea95997d956de6a8c7fa431e679d496a5d3c31e15f8a104a8ddb0086646ea3d"


def exact_file(path):
    path = Path(path)
    need(path.resolve(strict=True) == path, f"indirect file {path}")
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as source:
        before = os.fstat(source.fileno())
        need(stat.S_ISREG(before.st_mode) and before.st_nlink == 1, f"untrusted file {path}")
        digest = file_digest(source, "sha256").hexdigest()
        after = path.lstat()
        need(identity(before) == identity(after) == identity(os.fstat(source.fileno())), f"file changed {path}")
    return pin(path, digest)


def identity(info):
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def decode_base58(encoded):
    value = 0
    for character in encoded:
        value = value * 58 + BASE58.index(character)
    zeroes = len(encoded) - len(encoded.lstrip("1"))
    return bytes(zeroes) + value.to_bytes((value.bit_length() + 7) // 8, "big")


def signed_vote(reference, slot, *, signers=1):
    ref = read(reference)
    block, tx, prior = (read(ref[key]) for key in ("block", "finalized_transaction", "native_decode"))
    encoded, encoding = tx["transaction"]
    need(ref["slot"] == slot and tx["slot"] == ref["containing_slot"] == slot + 1
         and encoding == "base64" and tx["version"] == "legacy"
         and tx["meta"]["err"] is None and tx["meta"]["status"] == {"Ok": None}
         and f"Program {VOTE_PROGRAM} success" in tx["meta"]["logMessages"]
         and block["blockhash"] == ref["last_blockhash"], f"different finalized reference at {slot}")
    native = json.loads(subprocess.check_output([DECODER["path"], "decode-transaction", encoded, "base64",
                                                "--output", "json"], text=True, timeout=10))
    tx = native["transaction"]
    msg = tx["message"]
    need(native == prior and native["sigverifyStatus"] == ["pass"] * signers
         and len(tx["signatures"]) == msg["header"]["numRequiredSignatures"] == signers
         and tx["signatures"][:1] == [ref["vote_signature"]]
         and msg["recentBlockhash"] == ref["last_blockhash"], f"different signed vote envelope at {slot}")
    instruction, = msg["instructions"]
    data = decode_base58(instruction["data"])
    tag, count = struct.unpack_from("<IQ", data)
    need(tag == 2 and 0 < count <= 32 and len(data) >= 44 + 8 * count
         and instruction["accounts"][-1] == signers - 1
         and msg["accountKeys"][instruction["programIdIndex"]] == VOTE_PROGRAM,
         f"different signed Vote instruction at {slot}")
    end = 12 + 8 * count
    last_vote, = struct.unpack_from("<Q", data, end - 8)
    need(last_vote == slot and data[end:end + 32] == decode_base58(ref["bank_hash"]),
         f"signed Vote Bank mismatch at {slot}")
    return ref


def metadata(reference, slot, accounts, generation, size):
    obj = read(reference)
    name = f"63503456/hourly/snapshot-{slot}-{accounts}.tar.zst"
    need(obj["bucket"] == "mainnet-beta-ledger-us-ny5" and obj["name"] == name
         and obj["generation"] == generation and obj["size"] == size
         and obj["storage_url"] == f"gs://{obj['bucket']}/{name}#{generation}", f"different GCS generation at {slot}")
    return obj


def source():
    profile, owner, permit = map(read, (PROFILE, ACTOR, PERMIT))
    actor = owner["actor"]
    guard = read(owner["guard_plan"])
    need(actor["unit"] == guard["unit"] == profile["unit"] == UNIT
         and actor["invocation"] == guard["invocation_id"] == PREDECESSOR and actor["profile_sha256"] == PROFILE["sha256"]
         and guard["worker_root"] == profile["root"] and profile["last"] == BOOT
         and permit["actor"] == actor and permit["held_owner"] == ACTOR
         and permit["guard_plan_sha256"] == owner["guard_plan"]["sha256"]
         and permit["production_reservation_current"] and not permit["archive_publication_authorized"],
         "different released predecessor")
    need(exact_file(DECODER["path"]) == DECODER, "different native vote decoder")
    boot_vote, terminal_vote = signed_vote(BOOT_VOTE, BOOT), signed_vote(LAST_VOTE, LAST)
    boot = metadata(BOOT_METADATA, BOOT, BOOT_ACCOUNT, "1634786846431513", 2_466_306_174)
    terminal = metadata(LAST_METADATA, LAST, LAST_ACCOUNT, "1634786834096984", 2_799_822_846)
    node, worker = (exact_file(profile["mounts"][str(ALIAS / name)]["source"])
                    for name in ("jetstreamer-node", "jetstreamer-historical-worker-v1-4-25"))
    need(node["sha256"] == NODE_SHA and worker["sha256"] == WORKER_SHA, "different qualified node or worker")
    return dict(schema="horizon-147-second-hourly-authenticated-sources-v1", epoch=147,
                start=BOOT + 1, terminal=LAST, positions=LAST - BOOT, predecessor=ACTOR,
                predecessor_unit=UNIT, predecessor_invocation=PREDECESSOR, previous_profile=PROFILE,
                previous_permit=PERMIT, next_unit=NEXT_UNIT, workspace=str(RUN), bootstrap_source=BOOT_METADATA,
                terminal_source=LAST_METADATA, bootstrap_vote=BOOT_VOTE, terminal_vote=LAST_VOTE, decoder=DECODER,
                checks=[dict(slot=slot, bank=vote["bank_hash"], last_blockhash=vote["last_blockhash"],
                             accounts=accounts, generation=obj["generation"])
                        for slot, vote, accounts, obj in ((BOOT, boot_vote, BOOT_ACCOUNT, boot),
                                                          (LAST, terminal_vote, LAST_ACCOUNT, terminal))],
                native_hashes="".join(Path(obj["name"]).name + "\n" for obj in (boot, terminal)),
                node=node, worker=worker, admission_authorized=False, publication_authorized=False)


def predecessor_terminal(packet):
    owner = read(packet["predecessor"])
    guard_timer = owner["guard_timer"]["Id"]
    names = (UNIT, guard_timer, guard_timer.removesuffix(".timer") + ".service")
    states = {}
    for name in names:
        service = name.endswith(".service")
        fields = "ActiveState,Job,MainPID,ControlPID,ControlGroup" if service else "ActiveState,Job"
        output = subprocess.check_output(["/usr/bin/systemctl", "show", "--all", "-p", fields, name],
                                         text=True, timeout=15)
        state = dict(line.split("=", 1) for line in output.splitlines())
        need(state["ActiveState"] in ("inactive", "failed") and not state["Job"],
             f"predecessor unit has not drained: {name}")
        if service:
            need(state["MainPID"] == state["ControlPID"] == "0" and not state["ControlGroup"],
                 f"predecessor process has not drained: {name}")
        states[name] = state
    raw = subprocess.check_output(["/usr/bin/journalctl", "-q", "--no-pager", "-o", "json", "_PID=1", "_UID=0",
                                   f"UNIT={UNIT}", f"INVOCATION_ID={PREDECESSOR}", f"MESSAGE_ID={DONE}"], text=True, timeout=20)
    event, = map(json.loads, raw.splitlines())
    need(event["UNIT"] == UNIT and event["INVOCATION_ID"] == PREDECESSOR
         and event["MESSAGE_ID"] == DONE and event["_PID"] == "1" and event["_UID"] == "0",
         "different successful PID 1 exit")
    boot, _ = packet["checks"]
    lines = subprocess.check_output(["/usr/bin/journalctl", "-q", "--no-pager", "-o", "cat",
                                     f"_SYSTEMD_UNIT={UNIT}", f"_SYSTEMD_INVOCATION_ID={PREDECESSOR}",
                                     f"_PID={owner['actor']['pid']}", f"--grep=historical checkpoint slot={BOOT} "],
                                    text=True, timeout=30)
    exact = (f"historical checkpoint slot={BOOT} bank_hash={boot['bank']} accounts_hash={BOOT_ACCOUNT} "
             f"last_blockhash={boot['last_blockhash']} ")
    checkpoints = lines.splitlines()
    need(checkpoints and all(exact in line and " complete=true " in line for line in checkpoints),
         "missing or contradictory invocation-bound terminal Bank")
    checkpoint = checkpoints[-1]
    profile = read(PROFILE)
    archive_arg, = [arg for arg in profile["argv"] if arg.startswith("--horizon-output=")]
    archive = exact_file(Path(archive_arg.split("=", 1)[1]))
    manifest = exact_file(archive["path"] + ".segment.json")
    contents = read(manifest)
    terminal = contents["terminal"]
    need(contents["epoch"] == 147 and contents["schema_version"] == 1
         and contents["output_slot_start"] == 63_504_000
         and contents["output_slot_start"] + contents["output_slot_count"] == BOOT + 1
         and contents["archive_sha256"] == archive["sha256"] and contents["worker_executable_sha256"] == WORKER_SHA
         and terminal["slot"] == BOOT and terminal["bank_hash"] == boot["bank"]
         and terminal["accounts_hash"] == BOOT_ACCOUNT and terminal["last_blockhash"] == boot["last_blockhash"]
         and terminal["slot_complete"] is True, "predecessor archive is not bound to the signed terminal Bank")
    return dict(source=packet, pid1=event, checkpoint=checkpoint, archive=archive, manifest=manifest, drained=states,
                independent_reader_required=True, admission_authorized=False, publication_authorized=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "terminal"))
    action = parser.parse_args().action
    need(os.geteuid() == 0 and __debug__, "use exact private evidence owner")
    packet = source()
    print(json.dumps(packet if action == "check" else predecessor_terminal(packet), sort_keys=True))
