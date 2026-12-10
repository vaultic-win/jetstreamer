"""Bind the successor's archive boundary and sealed snapshot without restoring either."""
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import re

V = Path("/var/lib/jetstreamer")
HOME_PRIVATE = Path("/home/ubuntu/.jetstreamer-private")
KIT = V / "horizon264-114128536-frozen-bank-dec10-v1"
ROOT = HOME_PRIVATE / "qualification-264-114128536-frozen-bank-dec10-v1"
UNIT = "horizon-qualify-264-114128536-frozen-bank-dec10-v1.service"
BOOT = 114121424
SHAS = {
    "terminal": ("horizon264-114121424-standalone-disk-v1/terminal.json", "1b5708ba14bb164d032ddcb95cb0312841bd25d36002d35cbca60a92cee96425"),
    "drain": ("horizon264-114121424-standalone-private-verification-v1/verified-drain.json", "2ba33ed523dc49e500174736fd1e53c641bab178f4eb37298fbd704693cc6174"),
    "completion": ("horizon264-114121424-standalone-private-verification-v1/completion.json", "73a954c0ff6f252c55480896d4e752fc2d2599faab107a49d0983005d4d53d43"),
    "intake": ("horizon264-114121424-direct-bootstrap-intake-dec10-v1/custody.json", "e7a394748c07d49f432a7643cdb969876856bb05e0362d854788a49b8806f4d1"),
    "source": ("horizon264-114128536-next-source-dec10-v1/source-proposal.json", "ea0add97da06a99ac679881709c740845d8cc3fb1ceeb6d4fb2f910608f0aad7"),
    "prior_scope": ("horizon264-114121424-frozen-bank-dec10-v1/scope.json", "cfba9193941e9b555355fcba26123275729086670f1a19e8804e581552b8b873"),
    "prior_bank": ("horizon264-114121424-frozen-bank-dec10-v1/verified-drain.json", "1df5e5dd5a4dc384a84646563bec0cf490ae4ca8798603e0911bf4c58da843d8"),
    "producer_profile": ("horizon264-114121424-standalone-disk-v1/profile.json", "b7d2b8355bfa3c673fa2d2d01b95b9d05514726d4d3a44d5bce58b98bbcd2854"),
    "native_release": ("horizon230-99665644-stock-native-build-dec10-v2/native-roster-release.json", "f1336100ceb9e160d8414b01ae8b41aa27ad6fab47fdde5b7bad5dd63972dcd3"),
}
FIELDS = ("device", "inode", "size", "ctime_ns", "mtime_ns")

def require(ok, message):
    if not ok:
        raise ValueError(message)

def identity(path):
    p = Path(path)
    st = p.lstat()
    require(p.resolve() == p and stat.S_ISREG(st.st_mode) and st.st_nlink == 1, str(path))
    return dict(zip(FIELDS, (st.st_dev, st.st_ino, st.st_size, st.st_ctime_ns, st.st_mtime_ns)))

def check_ref(ref):
    p = Path(ref["path"])
    st = p.stat()
    require(p.resolve() == p and stat.S_ISREG(st.st_mode) and st.st_uid == 0 and not st.st_mode & 0o022, str(p))
    with p.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    after = p.lstat()
    require(digest == ref["sha256"] and (st.st_dev,st.st_ino,st.st_ctime_ns,st.st_size) == (after.st_dev,after.st_ino,after.st_ctime_ns,after.st_size), str(p))
    return ref

def scope():
    refs = {key: {"path": str(V / p), "sha256": sha} for key, (p, sha) in SHAS.items()}
    docs = {key: json.loads(Path(check_ref(ref)["path"]).read_bytes()) for key, ref in refs.items()}
    t, c, d = (docs[k] for k in ("terminal", "completion", "drain"))
    require((t["state"], t["guard_drained"], t["producer_drained"], t["failure"]) == ("checkpoint-verified", True, True, None), "previous producer")
    require(d["guarded_producer_closed"] and d["completion"] == refs["completion"] and d["verifier_invocation"] == c["verifier_invocation"] and c["terminal"] == refs["terminal"], "previous verification")
    require(c["full_poh_verified"] and (c["positions"], c["blocks"], c["skipped_slots"]) == (7326,7000,326) and c["producer_invocation"] == t["invocation_id"], "PoH coverage")
    for name in ("archive", "manifest"):
        ref = c[name]
        require(ref == t["private_output"][name] and identity(ref["path"]) == {"device":ref["identity"]["device"], "inode":ref["identity"]["inode"], "size": ref["identity"]["bytes"], "ctime_ns":ref["identity"]["ctime_ns"], "mtime_ns":ref["identity"]["mtime_ns"]}, name)
    reference = t["private_output"]["terminal_checkpoint"]
    s = docs["source"]
    require(s["fresh_gcs_metadata_authenticated"] and s["finalized_rpc_census_checked"] and (s["bootstrap_slot"],s["first_slot"],s["last_slot"],s["positions"],s["finalized_blocks"],s["skipped_slots"]) == (BOOT, BOOT+1, 114128536, 7112, 6700, 412), "successor source")
    meta = s["input_metadata"]["bootstrap"]
    intake = docs["intake"]
    held = dict(intake, size=intake["bytes"])
    require(intake["producer_drained"] and intake["readback_drained"] and intake["single_copy"] and intake["source"]["sha256"] == refs["source"]["sha256"] and check_ref(intake["source"]), "single-copy independent custody")
    require(meta["slot"] == intake["slot"] == reference["slot"] == BOOT and meta["generation"] == str(intake["generation"]) == "1641253009367276", "snapshot slot/generation")
    require((meta["crc32c_hash"],meta["md5_hash"]) == (intake["crc32c_base64"], intake["md5_base64"]) and meta["accounts_hash"] == reference["accounts_hash"] and meta["size"] == held["size"] == 15514603581, "snapshot metadata")
    require(s["edges"][str(BOOT)]["blockhash"] == reference["last_blockhash"] == s["edges"][str(BOOT+1)]["previousBlockhash"] and s["edges"][str(BOOT+1)]["parentSlot"] == BOOT, "adjacent blockhash")
    require(held["sha256"] == "73a4a026dfd2e16adc3e88c4376ce9d60bfa545b703aca52940609d7f57e3837" and identity(held["path"]) == {k:held[k] for k in FIELDS}, "exact bootstrap bytes")
    held_stat = Path(held["path"]).stat()
    require(held_stat.st_uid == 0 and not (held_stat.st_mode & 0o222), "bootstrap immutability")
    old = docs["prior_scope"]
    require(docs["completion"]["publication_authorized"] is False and docs["drain"]["publication_authorized"] is False and docs["terminal"]["publication_authorized"] is False, "private closure")
    require(docs["prior_bank"]["result"]["comparison"]["consensus_match"] and docs["prior_bank"]["guard_drained"] and docs["prior_bank"]["producer_drained"], "previous successful probe profile")
    dworker = check_ref(docs["producer_profile"]["worker"])
    require(dworker["sha256"] == old["worker_sha256"] and dworker["path"] == "/var/lib/jetstreamer/horizon-contiguous-261-264-current-46b4b4a-v1/jetstreamer-historical-worker-v1-7-15", "worker continuity")
    for key in ("guard","probe","mount_helper"):
        check_ref(old[key])
    old_genesis = next(row for row in old["bindings"] if row["kind"] == "genesis")
    require(identity(old_genesis["path"]) == {k:old_genesis[k] for k in FIELDS}, "genesis identity")
    check_ref(old_genesis)
    bootstrap = dict(kind="bootstrap", path=held["path"], sha256=held["sha256"], **{k:held[k] for k in FIELDS}, destination=str(ROOT/"input"/Path(held["path"]).name))
    genesis = dict(old_genesis, destination=str(ROOT/"ledger/genesis.tar.bz2"))
    plan = {k:old[k] for k in ("schema","backend","tag","toolchain","solana_commit","mount_helper","probe","guard","probe_source")}
    plan.update(root=str(ROOT), unit=UNIT, ledger=str(ROOT/"ledger"), scratch=str(ROOT/"scratch"), snapshot=bootstrap["destination"], bindings=[bootstrap,genesis],
        worker_source=dworker["path"], worker_sha256=dworker["sha256"], worker=str(ROOT/"historical-worker"), reference=reference,
        threads=4, producer_cpus="42-45", guard_cpu=46, producer_ram_bytes=144<<30, guard_ram_bytes=1<<30, whole_tree_cap_bytes=96<<30, evidence_cap_bytes=64<<20,
        protected_inputs=refs, source_revision=old["source_revision"], native_release=refs["native_release"], replay_authorized=False, publication_authorized=False)
    return plan

def deployment_scope(completion):
    plan = scope()
    path = Path(completion["path"])
    require(path.parent.parent == Path("/home/ubuntu/.codex/diagnostics") and bool(re.fullmatch("horizon-foundation-seven-lane-v[0-9]+", path.parent.name)) and path.name == "completion.json", "accepted observation path")
    # Host observations are sealed by the controlling account and authenticated by digest.
    def get(ref):
        p = Path(ref["path"])
        st = p.lstat()
        require(p.resolve() == p and stat.S_ISREG(st.st_mode) and st.st_uid == 0 and not st.st_mode & 0o022, str(p))
        data = p.read_bytes()
        require(hashlib.sha256(data).hexdigest() == ref["sha256"], str(p))
        return json.loads(data)
    obs = get(completion)
    get(obs["observer"])
    fleet = get(obs["fleet"])
    require(fleet["observer_sha256"] == obs["observer"]["sha256"], "fleet/observer pair")
    def actor(name):
        p = KIT / name
        st = p.lstat()
        require(p.resolve() == p and stat.S_ISREG(st.st_mode) and st.st_uid == 0 and not (st.st_mode & 0o022), str(p))
        return {"path":str(p), "sha256":hashlib.sha256(p.read_bytes()).hexdigest()}
    native = json.loads(Path(check_ref(file_ref(KIT / "native-roster-release.json"))["path"]).read_bytes())
    acceptance = json.loads(Path(check_ref(native["build"])["path"]).read_bytes())
    require(acceptance["tests_passed"] and native["roster"] == acceptance["artifact"], "qualified native donor")
    check_ref(native["roster"])
    enrollment = "tools/singleton211-launch/src/native262/foundation_roster/frozen_bank.rs"
    require(acceptance["source_hashes"][enrollment] == FROZEN_BANK_SOURCE_SHA, "next Bank native enrollment")
    plan.update(source_revision=acceptance["source_revision"], native_release=file_ref(KIT / "native-roster-release.json"), accepted_observation=completion, scope_preparer=actor("prepare_scope.py"),
                check_bank_output=actor("prepare_scope.py"), actor=actor("probe.py"))
    return plan


CONSENSUS = ("slot", "bank_hash", "accounts_hash", "last_blockhash", "capitalization",
             "transaction_count", "tick_height", "slot_complete")

def compare(result, scope, prior_result, invocation):
    if (not isinstance(invocation, str) or len(invocation) != 32 or
        any(c not in "0123456789abcdef" for c in invocation) or
        invocation == prior_result["invocation_id"] or
        result["schema"] != "foundation-historical-bootstrap-bank-probe-v1" or
        result["invocation_id"] != invocation or result["publication_authorized"] is not False or
        type(result["replay_entries_processed"]) is not int or result["replay_entries_processed"] != 0):
        raise ValueError("unexpected probe identity or execution")
    if result["worker_handshake"] != prior_result["worker_handshake"]:
        raise ValueError("historical worker handshake changed")
    archive = scope["reference"]
    cold = result["checkpoint"]
    if result["reference"] != archive or archive["slot"] != BOOT:
        raise ValueError("wrong retained checkpoint")
    for name in CONSENSUS:
        if type(cold[name]) is not type(archive[name]) or cold[name] != archive[name]:
            raise ValueError("frozen Bank differs in " + name)
    if type(cold["write_count"]) is not int or cold["write_count"] != 0:
        raise ValueError("cold checkpoint emitted writes")
    a, b = archive["next_write_version"], cold["next_write_version"]
    if type(b) is not int or b < 0 or b >= 1 << 64 or a != 182901971843:
        raise ValueError("unexpected write-version boundary")
    if result["comparison"] != {"consensus_match":True, "differing_consensus_fields":[], "write_version_cursor_match": a == b}:
        raise ValueError("probe comparison disagrees with independent comparison")
    return {"warm_next_write_version":a, "cold_next_write_version":b,
            "cold_minus_warm":b-a,"consensus_fields_compared":list(CONSENSUS),
            "verified_normalized_history":False}

OLD_ACTOR = V / "horizon266-115133733-frozen-bank-dec10-v1/probe.py"
OLD_SHA = "70066560943fac8ab5ab0898f12c57d6e8790d88680a66e66e1770b4fefbf916"
ACTOR_SHA = "bd86f65868eb990d016a2336d35115a70f4b194f398455916ba0ecf28fdbc37a"
FROZEN_BANK_SOURCE_SHA = "1447b18156ed3c4887227f6eb625f1a13a760b1e30fa4188be65c904e5b7aa2d"


def file_ref(path):
    return {"path": str(path), "sha256": hashlib.sha256(Path(path).read_bytes()).hexdigest()}


def actor_image():
    check_ref({"path": str(OLD_ACTOR), "sha256": OLD_SHA})
    source = OLD_ACTOR.read_text()
    for original, replacement in [
        ("epoch 266", "epoch 264"),
        ("horizon266-115133733-frozen-bank-dec10-v1", "horizon264-114128536-frozen-bank-dec10-v1"),
        ("qualification-266-115133733-frozen-bank-dec10-v1", "qualification-264-114128536-frozen-bank-dec10-v1"),
        ("horizon-qualify-266-115133733-frozen-bank-dec10-v1.service", "horizon-qualify-264-114128536-frozen-bank-dec10-v1.service"),
        ("CAP, EVIDENCE = 80 << 30", "CAP, EVIDENCE = 96 << 30"),
        ('set(range(56, 60)), "56-59", 62', 'set(range(42, 46)), "42-45", 46'),
    ]:
        require(source.count(original) == 1, "qualified donor actor instruction differs")
        source = source.replace(original, replacement)
    return source.encode()
