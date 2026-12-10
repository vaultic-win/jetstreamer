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
KIT = V / "horizon266-115139016-frozen-bank-dec10-v1"
ROOT = HOME_PRIVATE / "qualification-266-115139016-frozen-bank-dec10-v1"
UNIT = "horizon-qualify-266-115139016-frozen-bank-dec10-v1.service"
BOOT = 115133733
SHAS = {'terminal': ('horizon266-115133733-recorder-disk-v1/terminal.json', 'eccf7c808d9232ae9a3735193501a905b70bade07386ea4c60379cfc39d6d76b'), 'drain': ('horizon266-115133733-recorder-private-verification-v1/verified-drain.json', '39a5d2c313b0d5b11cdca6408b925f6f0d89eafe3414d2aa902993ab6a865ff3'), 'completion': ('horizon266-115133733-recorder-private-verification-v1/completion.json', 'ed8869f6c27acafd58e760de890cbb613bc02e5b6e70d16796109484e9d6a4d0'), 'prior_scope': ('horizon266-115133733-frozen-bank-dec10-v1/scope.json', '54f616e7d5407493cab8b67a1c6da88334fedfa91c46561cb9b02b8ad1c2c79e'), 'prior_bank': ('horizon266-115133733-frozen-bank-dec10-v1/verified-drain.json', '9048999d2e3016353e18ac5b74779d490318cb8c8c6f5af0bcb4d4b6ee426069'), 'producer_profile': ('horizon266-115133733-recorder-disk-v1/profile.json', '4116ae78586ad8185d28b46007d0e1be2806017f69dec001eb67d07b1b03571e'), 'native_release': ('horizon264-114128536-consumer-native-build-dec10-v1/native-roster-release.json', '4a729997dead5b990de3df11f22f14865d9f214d96e7791b57e3d815c108440a')}
PREREQUISITES = V / "horizon266-115139016-following-handoff-dec10-v1/bank-prerequisites.json"
SOURCE_PATH = V / "horizon266-115139016-next-source-dec10-v1/source-proposal.json"
CUSTODY_PATH = V / "horizon266-115133733-direct-bootstrap-intake-dec10-v1/custody.json"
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

def scope(prerequisites=None, native_release=None):
    if prerequisites is None:
        prerequisite_binding = json.loads((KIT / "prerequisite-binding.json").read_bytes())
        prerequisites = prerequisite_binding["prerequisites"]
        native_release = prerequisite_binding["native_release"]
    require(Path(prerequisites["path"]) == PREREQUISITES, "prerequisite path")
    p = json.loads(Path(check_ref(prerequisites)["path"]).read_bytes())
    refs = {key: {"path": str(V / p), "sha256": sha} for key, (p, sha) in SHAS.items()}
    require(native_release is not None, "new Bank-aware native qualification required")
    native_qualification(native_release)
    refs.update(prerequisites=prerequisites, source=p["source"], intake=p["custody"], native_release=native_release)
    require(Path(refs["source"]["path"]) == SOURCE_PATH and Path(refs["intake"]["path"]) == CUSTODY_PATH, "exact source and custody paths")
    docs = {key: json.loads(Path(check_ref(ref)["path"]).read_bytes()) for key, ref in refs.items()}
    t, c, d = (docs[k] for k in ("terminal", "completion", "drain"))
    require((t["state"], t["guard_drained"], t["producer_drained"], t["failure"]) == ("checkpoint-verified", True, True, None), "previous producer")
    require(d["guarded_producer_closed"] and d["completion"] == refs["completion"] and d["verifier_invocation"] == c["verifier_invocation"] and c["terminal"] == refs["terminal"], "previous verification")
    require(c["full_poh_verified"] and (c["positions"], c["blocks"], c["skipped_slots"]) == (6485,5700,785) and c["producer_invocation"] == t["invocation_id"], "PoH coverage")
    for name in ("archive", "manifest"):
        ref = c[name]
        require(ref == t["private_output"][name] and identity(ref["path"]) == {"device":ref["identity"]["device"], "inode":ref["identity"]["inode"], "size": ref["identity"]["bytes"], "ctime_ns":ref["identity"]["ctime_ns"], "mtime_ns":ref["identity"]["mtime_ns"]}, name)
    reference = t["private_output"]["terminal_checkpoint"]
    s = docs["source"]
    require(s["fresh_gcs_metadata_authenticated"] and s["finalized_rpc_census_checked"] and (s["bootstrap_slot"],s["first_slot"],s["last_slot"],s["positions"],s["finalized_blocks"],s["skipped_slots"]) == (BOOT, BOOT+1, 115139016, 5283, 4000, 1283), "successor source")
    meta = s["input_metadata"]["bootstrap"]
    intake = docs["intake"]
    held = dict(intake, size=intake["bytes"])
    require(intake["producer_drained"] and intake["readback_drained"] and intake["single_copy"] and intake["source"]["sha256"] == refs["source"]["sha256"] and check_ref(intake["source"]), "single-copy independent custody")
    require(meta["slot"] == intake["slot"] == reference["slot"] == BOOT and meta["generation"] == str(intake["generation"]) == "1641767236403795", "snapshot slot/generation")
    require((meta["crc32c_hash"],meta["md5_hash"]) == (intake["crc32c_base64"], intake["md5_base64"]) and meta["accounts_hash"] == reference["accounts_hash"] and meta["size"] == held["size"] == 16462310613, "snapshot metadata")
    require(s["edges"][str(BOOT)]["blockhash"] == reference["last_blockhash"] == s["edges"][str(BOOT+1)]["previousBlockhash"] and s["edges"][str(BOOT+1)]["parentSlot"] == BOOT, "adjacent blockhash")
    require(bool(re.fullmatch("[0-9a-f]{64}", held["sha256"])) and identity(held["path"]) == {k:held[k] for k in FIELDS}, "exact bootstrap bytes")
    validate_prerequisites(p, refs, reference, held, t)
    held_stat = Path(held["path"]).stat()
    require(held_stat.st_uid == 0 and not (held_stat.st_mode & 0o222), "bootstrap immutability")
    old = docs["prior_scope"]
    require(docs["completion"]["publication_authorized"] is False and docs["drain"]["publication_authorized"] is False and docs["terminal"]["publication_authorized"] is False, "private closure")
    require(docs["prior_bank"]["result"]["comparison"]["consensus_match"] and docs["prior_bank"]["guard_drained"] and docs["prior_bank"]["producer_drained"], "previous successful probe profile")
    dworker = check_ref(docs["producer_profile"]["worker"])
    require(dworker["sha256"] == old["worker_sha256"] and dworker["path"] == "/var/lib/jetstreamer/horizon266-115121901-recorder-workerless-dec10-v1/worker", "worker continuity")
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
        threads=4, producer_cpus="56-59", guard_cpu=62, producer_ram_bytes=144<<30, guard_ram_bytes=1<<30, whole_tree_cap_bytes=80<<30, evidence_cap_bytes=64<<20,
        protected_inputs=refs, source_revision=docs["producer_profile"]["source_revision"], native_release=refs["native_release"], replay_authorized=False, publication_authorized=False)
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
    plan.update(accepted_observation=completion, scope_preparer=actor("prepare_scope.py"),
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
    if result["reference"] != archive or archive["slot"] != 115133733:
        raise ValueError("wrong retained checkpoint")
    for name in CONSENSUS:
        if type(cold[name]) is not type(archive[name]) or cold[name] != archive[name]:
            raise ValueError("frozen Bank differs in " + name)
    if type(cold["write_count"]) is not int or cold["write_count"] != 0:
        raise ValueError("cold checkpoint emitted writes")
    a, b = archive["next_write_version"], cold["next_write_version"]
    if type(b) is not int or b < 0 or b >= 1 << 64 or type(a) is not int or a != 188191376711:
        raise ValueError("unexpected write-version boundary")
    if result["comparison"] != {"consensus_match":True, "differing_consensus_fields":[], "write_version_cursor_match": a == b}:
        raise ValueError("probe comparison disagrees with independent comparison")
    return {"warm_next_write_version":a, "cold_next_write_version":b,
            "cold_minus_warm":b-a,"consensus_fields_compared":list(CONSENSUS),
            "verified_normalized_history":False}

SOURCE = "scripts/horizon_foundation_delivery247_20261124/epoch266_115139016_bank"
REPO = "/home/ubuntu/workspace/jetstreamer"
SEALER = V / "horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment"
SEALER_SHA = "2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853"
ACTOR_SHA = "000288ddf4fa97055bf267deaa9dea1efb9fe1ad760b3e6d8eae1a53848a0618"


def validate_prerequisites(p, refs, reference, held, terminal):
    require(p["schema"] == "foundation-266-115139016-bank-prerequisites-v1", "prerequisite schema")
    for name, ref_name in (("source", "source"), ("custody", "intake"),
                           ("predecessor_terminal", "terminal"), ("predecessor_poh", "drain"),
                           ("predecessor_completion", "completion")):
        require(p[name] == refs[ref_name], "prerequisite binding " + name)
    require(p["registration"] == terminal["launch"] and p["registration"]["sha256"] ==
            "defea80e89f7e2ab8d3b19946be98ad2a61a2b154a6b19a3318bda6a48e0ba00", "predecessor registration")
    require(p["bank_reference"] == reference, "prerequisite Bank reference")
    require(p["snapshot_identity"] == {key:held[key] for key in FIELDS}, "prerequisite snapshot identity")
    require(p["closed_output_identities"] == {name:terminal["private_output"][name]["identity"] for name in ("archive","manifest")}, "prerequisite output identities")
    for name in ("cold_bank_witness_required", "noexec_namespace_is_not_bank_witness"):
        require(p[name] is True, "missing genuine Bank requirement")
    for name in ("cold_bank_witness_verified", "namespace_verified", "intake_admitted", "replay_admitted", "publication_authorized"):
        require(p[name] is False, "prerequisite overclaims " + name)


ROUTE_TEST = "native262::foundation_roster::frozen_bank::tests::following_266_bank_pins_its_actual_actor_and_new_bootstrap"
BINDER_TEST = "native262::foundation_roster::following266::tests::following_binder_rejects_foreign_owner_source_and_command"

def native_qualification(release_ref):
    require(Path(release_ref["path"]).is_relative_to(V) and bool(re.fullmatch("[0-9a-f]{64}", release_ref["sha256"])), "native release reference")
    release = json.loads(Path(check_ref(release_ref)["path"]).read_bytes())
    build = json.loads(Path(check_ref(release["build"])["path"]).read_bytes())
    check_ref(release["roster"])
    require(build["tests_passed"] is True and build["artifact"] == release["roster"] and
            build["source_revision"] == release["source_revision"], "native qualified artifact")
    for selector in (ROUTE_TEST, BINDER_TEST):
        log = build["additional_exact_tests"][selector]
        require("test " + selector + " ... ok" in log and "1 passed; 0 failed; 0 ignored" in log, "native exact route acceptance")
    return release


def file_ref(path):
    return {"path":str(path), "sha256":hashlib.sha256(Path(path).read_bytes()).hexdigest()}

def write_bound(path, data, mode):
    if path.exists():
        require(path.resolve() == path and stat.S_IMODE(path.stat().st_mode) == mode and path.read_bytes() == data and path.stat().st_uid == 0, str(path))
        return file_ref(path)
    import tempfile
    fd, temp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as out:
            out.write(data)
            os.fchown(fd,0,1000)
            os.fchmod(fd,mode)
            out.flush()
            os.fsync(fd)
        os.link(temp,path)
        parent_fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
        try:
            os.fsync(parent_fd)
        finally:
            os.close(parent_fd)
    finally:
        os.unlink(temp)
    return file_ref(path)

def install(revision, prerequisites, native_release):
    git=["git","-c","safe.directory="+REPO,"-C",REPO]
    require(bool(re.fullmatch("[0-9a-f]{40}", revision)), "full source commit")
    subprocess.run([*git,"merge-base","--is-ancestor",revision,"origin/account-updates"],check=True)
    def blob(name):
        item=SOURCE+"/"+name
        current=subprocess.check_output([*git,"show","origin/account-updates:"+item])
        require(subprocess.check_output([*git,"show",revision+":"+item]) == current, "source changed")
        return current
    source=blob("prepare.py")
    require(source == Path(__file__).read_bytes(), "operator source differs")
    image=blob("actor.py")
    require(hashlib.sha256(image).hexdigest()==ACTOR_SHA,"probe actor")
    scope(prerequisites, native_release)  # Refuse absent custody or unqualified native before deployment.
    binding = dict(prerequisites=prerequisites, native_release=native_release)
    if KIT.exists():
        require((KIT/"prepare_scope.py").read_bytes()==source and (KIT/"probe.py").read_bytes()==image, "immutable deployed controls")
        require(json.loads((KIT/"prerequisite-binding.json").read_bytes()) == binding, "immutable prerequisites")
        return check_ref(file_ref(KIT/"source-binding.json"))
    import tempfile
    prepared=Path(tempfile.mkdtemp(prefix="horizon266-bank-controls-",dir=HOME_PRIVATE))
    os.chmod(prepared,0o700)
    files={"prepare_scope.py":source,"probe.py":image,
           "prerequisite-binding.json":(json.dumps(binding,sort_keys=True)+"\n").encode(),
           "source-binding.json":(json.dumps(dict(revision=revision,source=SOURCE,
               preparer_sha256=hashlib.sha256(source).hexdigest(),actor_sha256=ACTOR_SHA,
               prerequisites=prerequisites,native_release=native_release),sort_keys=True)+"\n").encode()}
    for name,data in files.items():
        write_bound(prepared/name,data,0o444)
    plan=dict(schema="jetstreamer-sealed-deployment-plan-v1",destination=str(KIT),
              members=[dict(name=name,source=str(prepared/name),sha256=file_ref(prepared/name)["sha256"],mode=0o444) for name in files])
    plan_ref=write_bound(prepared/"seal-plan.json",(json.dumps(plan,indent=2,sort_keys=True)+"\n").encode(),0o440)
    check_ref(dict(path=str(SEALER),sha256=SEALER_SHA))
    subprocess.run([str(SEALER),plan_ref["path"],"--plan-sha256",plan_ref["sha256"],"--self-sha256",SEALER_SHA],check=True)
    return check_ref(file_ref(KIT/"source-binding.json"))


def main():
    import argparse
    import runpy
    import time
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("inputs","quote","seal"))
    p.add_argument("revision")
    p.add_argument("observation",type=Path)
    p.add_argument("observation_sha256")
    p.add_argument("prerequisites_sha256")
    p.add_argument("native_release", type=Path)
    p.add_argument("native_release_sha256")
    args=p.parse_args()
    require(__debug__ and os.getuid()==0,"run in standard root interpreter")
    require(bool(re.fullmatch("[0-9a-f]{64}",args.prerequisites_sha256)), "prerequisite digest")
    install(args.revision, {"path":str(PREREQUISITES),"sha256":args.prerequisites_sha256},
            {"path":str(args.native_release),"sha256":args.native_release_sha256})
    plan=deployment_scope({"path":str(args.observation),"sha256":args.observation_sha256})
    data=(json.dumps(plan,indent=2,sort_keys=True)+"\n").encode()
    if args.operation=="inputs":
        result=write_bound(KIT/"qualified-inputs.json",(json.dumps(scope(),indent=2,sort_keys=True)+"\n").encode(),0o440)
    elif args.operation=="seal":
        result=write_bound(KIT/"scope.json",data,0o440)
    else:
        roster=json.loads(Path(check_ref(plan["native_release"])["path"]).read_bytes())["roster"]
        check_ref(roster)
        output=V/f"horizon262-foundation-roster-266-bank-quote-{time.time_ns()}"
        reply=json.loads(subprocess.check_output([roster["path"],str(output),"--active-census-ready-226"],timeout=90))
        require(reply==file_ref(output/"roster.json"),"native census")
        actor=runpy.run_path(str(KIT/"probe.py"))
        fit=actor["fit_candidate"](plan,reply)
        quote=dict(native=plan["native_release"],fit=fit,held=plan["protected_inputs"]["intake"],terminal=plan["protected_inputs"]["terminal"], private_poh=plan["protected_inputs"]["drain"],admission_issued=False)
        result=write_bound(KIT/f"quote-{time.time_ns()}.json",(json.dumps(quote,indent=2,sort_keys=True)+"\n").encode(),0o440)
    print(json.dumps(result))

if __name__=="__main__":
    main()
