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
KIT = V / "horizon266-115127248-frozen-bank-dec10-v1"
ROOT = HOME_PRIVATE / "qualification-266-115127248-frozen-bank-dec10-v1"
UNIT = "horizon-qualify-266-115127248-frozen-bank-dec10-v1.service"
BOOT = 115121901
SHAS = {
    "terminal": ("horizon266-115121901-recorder-disk-v1/terminal.json", "211b4c4f07c11e70cfaaf6ebf2b1d09f743aa8309a1cb2d78e4b59feb7a87fc4"),
    "drain": ("horizon266-115121901-recorder-private-verification-v4/verified-drain.json", "87f95d54e52de34a5189285df9729c457843b63dfa9207798b4d250a579e96c4"),
    "completion": ("horizon266-115121901-recorder-private-verification-v4/completion.json", "003ca9a5195f051925de543d56bf24457ae4834c64d950b78759d2330d490d3b"),
    "intake": ("horizon266-115121901-successor-bootstrap-intake-dec10-v1/custody.json", "72d0530f102f1424332d65b1589f77673dba8ee2f8562de8ace726f5d4f0d2a6"),
    "source": ("horizon266-115127248-next-source-dec10-v1/source-proposal.json", "5c15ec8246f98ffe39b6480099848121dbc72b5cb6041ed79da63bdb04897f4a"),
    "prior_scope": ("horizon266-115121901-bootstrap-bank-v2/scope-v3.json", "a683044892412b6b939f33b61c29956c96d0badec01056ecc71cc22403557e4b"),
    "prior_bank": ("horizon266-115121901-bootstrap-bank-v2/verified-drain.json", "2f568cdc749dd384b550358131994525a695a02f2eaf6951728e4ce297af873e"),
    "producer_build": ("horizon266-115121901-recorder-disk-v1/compiled-source.json", "539e5d28860ba2e1c7df93b3f721f3c3720177de6693fd09713dba1a56a8b62d"),
    "native_release": ("horizon264-114114098-private-verification-controls-dec10-v1/native-roster-release.json", "c01412e4695e12fe28368614a9fbe5b4530de1b1ca9271b4054abf2b4edb0a05"),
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
    require(c["full_poh_verified"] and (c["positions"], c["blocks"], c["skipped_slots"]) == (7238,6700,538) and c["producer_invocation"] == t["invocation_id"], "PoH coverage")
    for name in ("archive", "manifest"):
        ref = c[name]
        require(ref == t["private_output"][name] and identity(ref["path"]) == {"device":ref["identity"]["device"], "inode":ref["identity"]["inode"], "size": ref["identity"]["bytes"], "ctime_ns":ref["identity"]["ctime_ns"], "mtime_ns":ref["identity"]["mtime_ns"]}, name)
    reference = t["private_output"]["terminal_checkpoint"]
    s = docs["source"]
    require(s["fresh_gcs_metadata_authenticated"] and s["finalized_rpc_census_checked"] and (s["bootstrap_slot"],s["first_slot"],s["last_slot"],s["positions"],s["finalized_blocks"],s["skipped_slots"]) == (BOOT, BOOT+1, 115127248, 5347, 4500, 847), "successor source")
    meta = s["input_metadata"]["bootstrap"]
    intake = docs["intake"]
    held = intake["file"]
    require(meta["slot"] == intake["slot"] == reference["slot"] == BOOT and meta["generation"] == intake["generation"] == "1641767232574025", "snapshot slot/generation")
    require((meta["crc32c_hash"],meta["md5_hash"]) == (intake["crc32c"], intake["md5"]) and meta["accounts_hash"] == reference["accounts_hash"] and meta["size"] == held["size"] == 16415123197, "snapshot metadata")
    require(s["edges"][str(BOOT)]["blockhash"] == reference["last_blockhash"] == s["edges"][str(BOOT+1)]["previousBlockhash"] and s["edges"][str(BOOT+1)]["parentSlot"] == BOOT, "adjacent blockhash")
    require(held["sha256"] == "1b4fff9be7ee381af82fa7f9f55584bf293f378c949f228cc93a66bc53e07b13" and identity(held["path"]) == {k:held[k] for k in FIELDS}, "exact bootstrap bytes")
    held_stat = Path(held["path"]).stat()
    require(held_stat.st_uid == 0 and not (held_stat.st_mode & 0o222), "bootstrap immutability")
    old = docs["prior_scope"]
    require(docs["completion"]["publication_authorized"] is False and docs["drain"]["publication_authorized"] is False and docs["terminal"]["publication_authorized"] is False, "private closure")
    require(docs["prior_bank"]["result"]["comparison"]["consensus_match"] and docs["prior_bank"]["guard_drained"] and docs["prior_bank"]["producer_drained"], "previous successful probe profile")
    dworker = check_ref(docs["producer_build"]["qualified_worker"])
    require(dworker["sha256"] == old["worker_sha256"] and dworker["path"] == old["worker_source"], "worker continuity")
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
        protected_inputs=refs, source_revision=docs["producer_build"]["integrated_revision"], native_release=refs["native_release"], replay_authorized=False, publication_authorized=False)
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
    if result["reference"] != archive or archive["slot"] != 115121901:
        raise ValueError("wrong retained checkpoint")
    for name in CONSENSUS:
        if type(cold[name]) is not type(archive[name]) or cold[name] != archive[name]:
            raise ValueError("frozen Bank differs in " + name)
    if type(cold["write_count"]) is not int or cold["write_count"] != 0:
        raise ValueError("cold checkpoint emitted writes")
    a, b = archive["next_write_version"], cold["next_write_version"]
    if type(b) is not int or b < 0 or b >= 1 << 64 or a != 188134174978:
        raise ValueError("unexpected write-version boundary")
    if result["comparison"] != {"consensus_match":True, "differing_consensus_fields":[], "write_version_cursor_match": a == b}:
        raise ValueError("probe comparison disagrees with independent comparison")
    return {"warm_next_write_version":a, "cold_next_write_version":b,
            "cold_minus_warm":b-a,"consensus_fields_compared":list(CONSENSUS),
            "verified_normalized_history":False}

OLD_ACTOR = V / "horizon230-99641735-corrected-bank-dec10-v1/probe-230.py"
OLD_SHA = "aa2e72fccd7dfc5ce32f1e8d2f8edeff6c167bf19b7840c5b9d80b4ff07a622c"
ACTOR_SHA = "030cd4e408e25e0db3610eef4620a0c47a3a071e754e8ef105b0df5803104e54"
SOURCE = "scripts/horizon_foundation_delivery247_20261124/epoch266_115127248_bank"
REPO = "/home/ubuntu/workspace/jetstreamer"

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

def actor_image():
    check_ref({"path":str(OLD_ACTOR),"sha256":OLD_SHA})
    source=OLD_ACTOR.read_text()
    changes=[
        ('"""Guard the corrected epoch 230 zero-entry bootstrap freeze after admission."""\n',
         '"""Guard the successor epoch 266 zero-entry bootstrap freeze after admission."""\n'),
        ('CAP, EVIDENCE = 64 << 30, 64 << 20\n',
         'CAP, EVIDENCE = 80 << 30, 64 << 20\n'),
        ('KIT = BASE / "horizon230-99641735-corrected-bank-dec10-v1"\nROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-230-99641735-corrected-bank-dec10-v1")\nUNIT = "horizon-qualify-230-99641735-corrected-bank-dec10-v1.service"\nCPUS, MASK, GUARD_CPU = set(range(32, 38)), "32-37", 38\n',
         'KIT = BASE / "horizon266-115127248-frozen-bank-dec10-v1"\nROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-266-115127248-frozen-bank-dec10-v1")\nUNIT = "horizon-qualify-266-115127248-frozen-bank-dec10-v1.service"\nCPUS, MASK, GUARD_CPU = set(range(56, 60)), "56-59", 62\n'),
        ('    assert Path(preparer["path"]) == KIT / "prepare-230.py"\n',
         '    assert Path(preparer["path"]) == KIT / "prepare_scope.py"\n'),
        ('    rebuilt = preparation["make_scope"](scope["workerless"]["sha256"], scope["native_release"],\n                                         scope["accepted_observation"])\n    assert rebuilt == scope, "scope differs from corrected fixture, sealed inputs or enrolled deployment"\n',
         '    rebuilt = preparation["deployment_scope"](scope["accepted_observation"])\n    assert rebuilt == scope, "scope differs from held successor, predecessor closure or enrolled deployment"\n'),
        ('    census_root = BASE / f"horizon262-foundation-roster-230-corrected-bank-{time.time_ns()}"\n',
         '    census_root = BASE / f"horizon262-foundation-roster-266-successor-bank-{time.time_ns()}"\n'),
        ('            verify["compare"](result, bound(scope["stock_bank"]), bound(scope["corrected_build"]), owner["InvocationID"])\n',
         '            comparison = verify["compare"](result, scope, bound(scope["protected_inputs"]["prior_bank"])["result"], owner["InvocationID"])\n'),
        ('            result=result, launch=launch, stdout=ref(stdout), stderr=ref(stderr), scope=ref(path),\n',
         '            result=result, cursor_comparison=comparison, launch=launch, stdout=ref(stdout), stderr=ref(stderr), scope=ref(path),\n'),
    ]
    for original, replacement in changes:
        require(source.count(original)==1, "predecessor actor instruction differs")
        source=source.replace(original,replacement)
    return source.encode()

def install(revision):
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
    image=actor_image()
    require(hashlib.sha256(image).hexdigest()==ACTOR_SHA,"derived probe actor")
    if not KIT.exists():
        KIT.mkdir(mode=0o750)
        os.chown(KIT,0,1000)
    st=KIT.lstat()
    require(KIT.resolve()==KIT and stat.S_ISDIR(st.st_mode) and st.st_uid==0 and not st.st_mode & 0o022,"trusted installation")
    installed=write_bound(KIT/"prepare_scope.py",source,0o555)
    actor=write_bound(KIT/"probe.py",image,0o555)
    return write_bound(KIT/"source-binding.json",(json.dumps(dict(revision=revision,source=installed,actor=actor,predecessor=file_ref(OLD_ACTOR)),sort_keys=True)+"\n").encode(),0o440)

def main():
    import argparse
    import runpy
    import time
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("inputs","quote","seal"))
    p.add_argument("revision")
    p.add_argument("observation",type=Path)
    p.add_argument("observation_sha256")
    args=p.parse_args()
    require(__debug__ and os.getuid()==0,"run in standard root interpreter")
    install(args.revision)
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
