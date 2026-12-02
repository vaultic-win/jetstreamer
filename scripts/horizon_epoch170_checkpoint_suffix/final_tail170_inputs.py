"""Prepare the generation-pinned snapshot for epoch 170's last 203 positions."""

import argparse
import json
import os
from pathlib import Path
import runpy
import stat
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from following_prepare import git, need, read, reference, save
import prepare_73847915_bootstrap as qualified
import prepare_73868047_bootstrap as previous
import retry73868047_reader as reader

restore = qualified.restore
BASE = previous.PRIVATE.with_name("epoch170-final-tail-input-20261202-v1")
RUN = previous.PRIVATE.with_name("epoch170-signed-final-tail-20261202-v1")
SOURCE = BASE / "SIGNED_TAIL_INPUTS.json"
BOOT, END = 73_871_796, 73_871_999
KEY = "hourly170_from_73868047_accounting"
VOTE_PROGRAM = "Vote111111111111111111111111111111111111111"
ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
DECODER = Path("/home/sol/.local/share/solana/install/active_release/bin/solana").resolve()
DECODER_SHA = "9e44f121bcb864c3592e7254c1ad553be085b31125531be8e53fd60e2c93076d"
ENDPOINT = dict(
    path=str(previous.PRIVATE.with_name("horizon-169-170-final-boundaries.1bcjyPw6")
             / "votes/reference-73871999.json"),
    sha256="82aa09e55c529b3ded13005210cbe5eaa75abb4829b6365e040669f35e8fea19",
)
CUSTODY = dict(path=str(reader.ROOT / "HOURLY_TERMINAL_AND_CUSTODY.json"),
               sha256="c46a7e07fc037f00af7cd8bed5a7b1eb781586da1c76286829d603f4a2f1c5b4")
DRAIN = dict(path=str(reader.ROOT / "HOURLY_GUARD_DRAIN.json"),
             sha256="7d5863020582f158bef425d5aa060553ee203a3497d47f3648957b801b31b7ab")
WORKER = dict(
    path=str(reader.RUNTIME / "epoch172-full-replay-20261120-v1/inputs-v1/jetstreamer-historical-worker-v1-5-6"),
    sha256="b0219574172b54b251b4f2feda6285ca3b6bee5f2830a0d46e69ee8ea2275541",
)


def decode_hash(encoded):
    value = 0
    for character in encoded:
        value = value * 58 + ALPHABET.index(character)
    leading = len(encoded) - len(encoded.lstrip("1"))
    return bytes(leading) + value.to_bytes((value.bit_length() + 7) // 8, "big")


def signed_endpoint():
    vote = read(ENDPOINT)
    block, finalized, original = (read(vote[key]) for key in ("block", "finalized_transaction", "native_decode"))
    encoded, encoding = finalized["transaction"]
    need(reference(DECODER)["sha256"] == DECODER_SHA and vote["slot"] == END
         and finalized["slot"] == vote["containing_slot"] == 73_872_001 and encoding == "base64"
         and finalized["version"] == "legacy" and finalized["meta"]["status"] == {"Ok": None}
         and f"Program {VOTE_PROGRAM} success" in finalized["meta"]["logMessages"]
         and block["blockhash"] == vote["last_blockhash"], "different finalized epoch 170 endpoint")
    native = json.loads(subprocess.check_output([str(DECODER), "decode-transaction", encoded,
                                                  "base64", "--output", "json"], text=True, timeout=10))
    tx = native["transaction"]
    message = tx["message"]
    instruction, = message["instructions"]
    data = decode_hash(instruction["data"])
    tag, count = struct.unpack_from("<IQ", data)
    end = 12 + 8 * count
    need(native == original and native["sigverifyStatus"] == ["pass"]
         and tx["signatures"] == [vote["vote_signature"]] and message["header"]["numRequiredSignatures"] == 1
         and message["recentBlockhash"] == vote["last_blockhash"]
         and message["accountKeys"][instruction["programIdIndex"]] == VOTE_PROGRAM and instruction["accounts"][-1] == 0
         and tag == 2 and 0 < count <= 32 and len(data) >= end + 32
         and struct.unpack_from("<Q", data, end - 8) == (END,)
         and data[end:end + 32] == decode_hash(vote["bank_hash"]), "different signed epoch 170 Bank or PoH")
    return {key: vote[key] for key in ("slot", "bank_hash", "last_blockhash", "vote_signature")}


def source():
    prior = read(previous.PAIR)
    bindings = reader.bindings()
    terminal, drained = read(CUSTODY), read(DRAIN)
    bootstrap = prior["terminal"]
    fresh = prior["fresh_metadata"][-1]
    metadata = read(fresh)
    comparison = read(terminal["comparison"])
    archive = terminal["archive"]
    file = Path(archive["path"]).lstat()
    identity = [file.st_dev, file.st_ino, file.st_size, *divmod(file.st_mtime_ns, 10**9),
                *divmod(file.st_ctime_ns, 10**9)]
    point = terminal["actual_terminal"]
    scoped = read(reader.SCOPE)
    vote = read(bootstrap["vote"])
    need(prior["last"] == scoped["last"] == point["slot"] == bootstrap["slot"] == vote["slot"] == BOOT
         and terminal["bindings"] == drained["bindings"] == bindings and drained["custody"] == CUSTODY
         and bindings["invocation"] == reader.IID and all(drained[k] for k in
             ("guard_drained", "producer_drained", "scratch_released", "reader_capacity_released"))
         and point == comparison["checkpoints"][-1] and comparison["interface"] == reader.SCOPE
         and comparison["evidence"]["closed_segment"] == archive and point["slot_complete"]
         and not terminal["archive_publication_authorized"] and not drained["resource_credit_bytes"]
         and identity == archive["identity"] and stat.S_ISREG(file.st_mode) and file.st_nlink == 1
         and point["bank_hash"] == bootstrap["bank_hash"] == vote["bank_hash"]
         and point["last_blockhash"] == bootstrap["last_blockhash"] == vote["last_blockhash"]
         and bootstrap["name"] == f"snapshot-{BOOT}-{point['accounts_hash']}.tar.zst"
         and read(bootstrap["metadata"]) == metadata and bootstrap["generation"] == int(metadata["generation"]) == 1634787497096150
         and bootstrap["length"] == metadata["size"] == 2_174_332_007
         and bootstrap["storage_url"] == metadata["storage_url"] and bootstrap["crc32c"] == metadata["crc32c_hash"]
         and bootstrap["md5"] == metadata["md5_hash"] and reference(WORKER["path"]) == WORKER
         and scoped["profile"]["worker"] == WORKER["sha256"], "different verified retry or generation")
    need(read(archive["manifest"])["terminal"] == point, "different signed retry segment manifest")
    credentials = read(prior["credential_binding"])
    need(credentials["script_sha256"] == reference(restore.DOWNLOADER)["sha256"] == restore.RESTORE_SHA
         and reference(Path(credentials["gcloud_bin"]))["sha256"] == credentials["gcloud_bin_sha256"],
         "different qualified source transport")
    packet = dict(schema="horizon-170-signed-final-tail-inputs-v1", epoch=170,
                  first=BOOT + 1, last=END, positions=END - BOOT, bootstrap=bootstrap,
                  predecessor=dict(custody=CUSTODY, drain=DRAIN, bindings=bindings), archive=archive,
                  signed_endpoint=ENDPOINT, endpoint=signed_endpoint(), worker=WORKER,
                  credential_binding=prior["credential_binding"], publication_authorized=False)
    return packet, bindings, credentials


def shared():
    parents = qualified.current()
    (_, provider), (_, active) = parents
    price = reference(provider / "deployment-seal-receipt.json")
    writer = reference(active)
    state = read(writer)
    ready = read(state["ready"])
    program = Path(state["new"]["program"])
    whole = runpy.run_path(str(provider / "capacity.py"))["complete_roster"](False, active143_for_retry=True)
    newest = max(reader.RUNTIME.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),
                 key=lambda path: path.stat().st_mtime_ns)
    need(qualified.current() == parents and whole["fleet"] == reference(newest)
         and read(whole["fleet"])["owner"] == "/root" and whole["package"] == price and whole["writer"] == writer
         and not (whole["preparation_only"] or whole["resource_credit_bytes"] or state["producer_mutations"])
         and ready["package"] == reference(program.parent / "deployment-seal-receipt.json")
         and whole[KEY]["scope"] == reader.SCOPE, "current fleet or guarded retry enrollment changed")
    return whole, dict(provider=price, writer=writer, program=reference(program))


def booking(whole, bindings, closure):
    return qualified.booking(whole, bindings, closure, reader, KEY)


def predecessor(packet, bindings):
    need(packet["predecessor"]["bindings"] == bindings, "different predecessor")
    return packet["predecessor"]


def disk_headroom(whole):
    return qualified.disk_headroom(whole, BASE)


def require_source():
    repo = HERE.parents[1]
    path = Path(__file__).resolve()
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    need(git(repo, "show", f"{revision}:{path.relative_to(repo)}") == path.read_bytes(),
         "unpublished scoped epoch 170 bootstrap controller")


def restored_plan(packet, credentials, minimum_free_bytes):
    binding = reference(SOURCE)
    need(read(binding) == packet, "different staged tail source packet")
    bootstrap = restore.accepted(packet["bootstrap"], credentials, packet["predecessor"], BASE, binding)
    proof = read(bootstrap)
    receipt = proof["custody"]
    raw = read(receipt)
    retained = RUN / "retained"
    archive = packet["archive"]
    prefix_archive = dict(path=archive["path"], sha256=archive["sha256"])
    custody = {"predecessor": (CUSTODY, retained / "predecessor.json"),
               "signed_endpoint": (ENDPOINT, retained / "signed-endpoint.json"),
               "restored_bootstrap": (receipt, retained / "snapshot-custody.json")}
    native = dict(schema="horizon-170-private-signed-final-tail-plan-v1",
                  minimum_free_bytes=minimum_free_bytes,
                  **{key: dict(path=str(path), sha256=ref["sha256"]) for key, (ref, path) in custody.items()})
    readonly = {str(path): ref for ref, path in custody.values()}
    readonly.update({
        str(retained / "prefix.jet"): prefix_archive,
        str(retained / "prefix.jet.segment.json"): archive["manifest"],
        str(retained / packet["bootstrap"]["name"]): dict(path=raw["destination"], sha256=raw["file"]["sha256"]),
        "/run/horizon-170-signed-final-tail-v1/historical-worker-v1-5-6": WORKER,
    })
    return dict(bootstrap=bootstrap, source=binding, native_plan=native, readonly_inputs=readonly,
                root_owned_seal_required=[str(path) for _, path in custody.values()],
                start=BOOT + 1, end=END, replay_launch_authorized=False, publication_authorized=False)


def main(mode, minimum_free_bytes):
    packet, _, credentials = source()
    if mode == "check":
        return packet
    require_source()
    if mode == "plan":
        return restored_plan(packet, credentials, minimum_free_bytes)
    if not BASE.exists():
        BASE.mkdir(mode=0o710)
        os.chown(BASE, 0, 1003)
        BASE.chmod(0o710)
    info = BASE.lstat()
    need(BASE.resolve(strict=True) == BASE and stat.S_ISDIR(info.st_mode)
         and (info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode)) == (0, 1003, 0o710)
         and info.st_dev == Path("/home/sol").stat().st_dev, "foreign final-tail intake state")
    binding = save(SOURCE, packet)
    return restore.execute(source, predecessor, BASE, binding, booking=booking, driver=__file__,
                           admission=dict(shared=shared, disk_headroom=disk_headroom))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("check", "restore", "plan"))
    cli.add_argument("--minimum-free-bytes", type=int)
    args = cli.parse_args()
    if args.mode == "plan" and not (args.minimum_free_bytes and args.minimum_free_bytes > 0):
        cli.error("plan requires a positive --minimum-free-bytes from a fresh quote")
    if args.mode != "plan" and args.minimum_free_bytes is not None:
        cli.error("--minimum-free-bytes is only accepted for plan")
    need(os.geteuid() == 0 and __debug__, "use the checkpoint receipt owner")
    os.umask(0o077)
    print(json.dumps(main(args.mode, args.minimum_free_bytes), sort_keys=True), flush=True)
