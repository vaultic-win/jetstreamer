"""Qualify inputs or run/collect a separately admitted private SHA-256 and full PoH check."""
import argparse
from contextlib import contextmanager
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import stat
import time
import subprocess
import tempfile

V = Path("/var/lib/jetstreamer")
RUNTIME = V / "horizon230-99641735-corrected-disk-v1"
# Separate immutable generation binds the census that includes the new 266 producer.
STATE = V / "horizon230-99641735-corrected-private-verification-v4"
PRODUCER = "horizon-qualify-230-99641735-corrected-disk-v1.service"
WATCHER = "epoch230-99641735-corrected-disk-terminal-v1.service"
GUARD = "horizon-230-99641735-corrected-disk-protective-v1"
UNIT = "qa-foundation-230-99641735-corrected-private-verification-v1.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-230-99641735-demotion-disk-v1")
ARCHIVE = ROOT / "output/epoch-230-slots-99633917-99641735.jet"
REPO = "/home/ubuntu/workspace/jetstreamer"
READER_BUILD = V / "horizon296-current-reader-build-v1/output/build.json"
BUILD_SHA = "54b6ca9b29f29045d2dabb5d22a007ce8cbc67d44dfd00b195284d1564f667ff"
PREP = V / "horizon230-99641735-next-source-v1/prepared.json"
BOOT, FIRST, END = 99_633_916, 99_633_917, 99_641_735
ANCHOR = "2YD7KLvR792VeJpkxhcLrjnNFViYkGgT212RYmaE74Fe"
LAST_HASH = "FBiuBK93wD2ZjjEXNfu96GsPW87Q1E1UptLfwDFnk5hz"
ACCOUNTS = "CTdEjkNvkFLXmqmyenxcURgMKw79pHcUbCcV2etWLeVC"
TOKEN_SIG = "2uzBPSdtNZYQcyG3NWsTdNHZUMFpLmM77bM6hCRnbmTjeuD3BKi8mQpGFsDRZzMU397w9UtBqmCAs1hUhLedRbiJ"
VOTE_SIG = "122roj4KDRQzhpjz8uFzBGLPbaqvMrAcxijdf7SThcpv1hr1tzcaeQ4MTo16qdSDUaD1wmiA3iUZtSZhKoYw1RBW"
PRIOR = V / "horizon230-99633916-disk-production-v1/terminal-manifest-recovery.json"
PRIOR_SHA = "8376fa37524f8eb6719d381d0559010757dcd5c2d547e04580f65c28470f4dcb"
BANK = V / "horizon230-99641735-corrected-bank-dec10-v1/verified-drain.json"
BANK_SHA = "7380cd3f379e7055aef0ef8a1f984c54050eda3264bf121465f749871db55c45"
HELPER = V / "horizon212-91635541-private-verification-v1/dispatch.py"
HELPER_SHA = "dd87bca8ef1e9c2e717903b9b4e27c57ab5b887724bca7cb07b61d1869af03b4"
COMPARISON_PATHS = Path("/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/296-reader-post-resume-comparison.json")
BIND = "56d837fd85d8d78534b98e821f90ad3e2eca74d83bc5067b84988d2749c6d4d3"

def file_sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()

def ref(path):
    path=Path(path)
    assert path.is_file() and path.resolve() == path
    return {"path":str(path),"sha256":file_sha(path)}

def pinned(path,digest):
    assert ref(path)["sha256"] == digest, path
    return json.loads(Path(path).read_bytes())

def bound(binding):
    return pinned(binding["path"], binding["sha256"])

def run(*parts):
    return subprocess.check_output(parts, text=True, timeout=120).strip()

def git(*args):
    return subprocess.check_output(["git","-c","safe.directory="+REPO,"-C",REPO,*args],timeout=90)

def helper():
    assert ref(HELPER)["sha256"] == HELPER_SHA
    return runpy.run_path(str(HELPER))

def plan():
    build = pinned(READER_BUILD, BUILD_SHA)
    reader = build["artifacts"]["verify_archive"]
    assert ref(reader["path"]) == reader
    assert reader["sha256"] == "123872884e702f43e6f756842aa84e6fdb47547e53fb5f4d56697c877338242a"
    tip = git("rev-parse","origin/account-updates").decode().strip()
    scope = pinned(COMPARISON_PATHS,"94882ecf9c50b475b609983f9d8a529d9540fd931678ea6cd30cf983c6e28eb5")
    assert scope["reader"] == build["revision"]
    assert not git("diff","--name-only",build["revision"],tip,"--",*scope["compared_paths"])
    for path,digest in build["compiled_sources"].items():
        assert hashlib.sha256(git("show",f"{tip}:{path}")).hexdigest() == digest, path
    profile = pinned(RUNTIME/"profile.json",BIND)
    prep = bound(profile["prepared_source"])
    assert ref(PREP) == profile["prepared_source"]
    source = bound(prep["source"])
    assert (source["expected_finalized_blocks"],source["expected_skipped_slots"],source["positions"]) == (7400,419,7819)
    assert source["first_finalized_child"]["previousBlockhash"] == ANCHOR and source["terminal_rpc"]["blockhash"] == LAST_HASH
    predecessor=pinned(PRIOR,PRIOR_SHA);cold=pinned(BANK,BANK_SHA)["result"]["checkpoint"]
    prior=predecessor["private_output"]["terminal_checkpoint"]
    assert all(cold[k]==prior[k] for k in cold if k not in ("next_write_version","write_count"))
    assert (cold["next_write_version"],prior["next_write_version"],cold["write_count"],prior["write_count"])==(117206087111,117191783242,0,204)
    known = Path("/home/ubuntu/.jetstreamer-private/epoch230-99635809-failure.5X4QpqbI")
    original=[]
    for slot,index,sig,wire_sha in (
        (99635808,1370,TOKEN_SIG,"0770a248ab7a84919086e752f5ed5dcca5575fbea3fd1e8a5bbe1a778d3edcb1"),
        (99635809,190,VOTE_SIG,"61be8a878fdb070691e3514713409596e73c8b07247311a3c9a443951475653f")):
        path=known/f"getBlock-{slot}.response.json"
        record=json.loads(path.read_bytes())["result"]["transactions"][index]
        wire=base64.b64decode(record["transaction"][0],validate=True)
        fixture=git("show",f"{tip}:historical-runtime/fixtures/epoch230-{slot}-tx{index}.bin")
        assert wire==fixture and hashlib.sha256(wire).hexdigest()==wire_sha
        alphabet="123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
        raw=wire[1:65]; num=int.from_bytes(raw,"big"); encoded=""
        while num:
            num,mod=divmod(num,58); encoded=alphabet[mod]+encoded
        assert "1"*(len(raw)-len(raw.lstrip(b"\x00")))+encoded==sig
        assert record["meta"]["err"] is None and record["meta"]["fee"]==5000
        original.append(dict(slot=slot,index=index,signature=sig,fee=5000,success=True,wire_sha256=wire_sha,source=ref(path)))
    return dict(reader=reader,build=ref(READER_BUILD),tip=tip,compiled_paths=len(build["compiled_sources"]),
                scope_paths=scope["compared_paths"],prepared=ref(PREP),source=prep["source"],reference_transactions=original,
                boundary=dict(common_positions=0,consensus_fields_matched=8,cold_cursor=cold["next_write_version"],retained_cursor=prior["next_write_version"]),
                argv=[reader["path"],str(ARCHIVE),"--full","--threads","2","--anchor",str(BOOT),ANCHOR,"--expected-terminal",str(END),LAST_HASH])

def valid_terminal(digest):
    t=pinned(RUNTIME/"terminal.json",digest)
    assert t["schema"]=="foundation-epoch230-99641735-corrected-disk-terminal-v1"
    assert (t["epoch"],t["unit"],t["state"],t["failure"],t["publication_authorized"])==(230,PRODUCER,"checkpoint-verified",None,False)
    assert (t["producer_drained"],t["guard_drained"],t["bootstrap_slot"],t["first_recorded_slot"],t["last_slot"],t["recorded_positions"])==(True,True,BOOT,FIRST,END,7819)
    launch=bound(t["launch"]); assert launch["invocation_id"]==t["invocation_id"] and launch["profile"]==ref(RUNTIME/"profile.json")
    assert launch["unit"]==PRODUCER and launch["kind"]=="epoch230-private-99641735-corrected-disk-window"
    assert t["producer"]["Id"]==PRODUCER and t["producer"]["InvocationID"]==t["invocation_id"]
    assert t["producer"]["ExecMainStatus"]=="0" and t["producer"]["Result"]=="success"
    producer_exit=bound(t["pid1_exit"]);assert producer_exit["producer_invocation"]==t["invocation_id"] and producer_exit["launch"]==t["launch"]
    data=t["private_output"]; ev=data["corrected_230_evidence"]
    assert data["native_manifest_complete_verified"] and data["independent_full_poh_verified"] is False
    assert ev["common_output_positions"]==0 and ev["matching_boundary_consensus_fields"]==8 and len(ev["signed_markers"])==4
    assert ev["archive_witnesses"]["transactions"]==[[99635808,1370,TOKEN_SIG,5000,True],[99635809,190,VOTE_SIG,5000,True]]
    assert ev["archive_witnesses"]["entry_and_ordinal_within_entry"][1][0:2]==[99635809,137]
    assert data["archive"]["path"]==str(ARCHIVE) and data["manifest"]["path"]==str(ARCHIVE)+".segment.json"
    manifest=bound(data["manifest"])
    assert manifest["epoch"]==230 and manifest["output_slot_start"]==FIRST
    assert manifest["archive_sha256"]==data["archive"]["sha256"]
    assert manifest["bootstrap"]==data["bootstrap_checkpoint"]==pinned(BANK,BANK_SHA)["result"]["checkpoint"]
    assert manifest["terminal"]==data["terminal_checkpoint"] and manifest["output_slot_count"]==7819
    assert (manifest["terminal"]["slot"],manifest["terminal"]["accounts_hash"],manifest["terminal"]["last_blockhash"])==(END,ACCOUNTS,LAST_HASH)
    return t

def transcript(text):
    helper()["verify_transcript"](text,dict(positions=7819,blocks=7400,skipped_slots=419,last_slot=END,terminal_blockhash=LAST_HASH))
    assert re.findall(r"^full PoH verify: epoch=230 slot_start=99633917 slot_count=7819 buckets=\d+ threads=2$",text,re.M)
    assert re.findall(r"^  skipped slots:\s+([0-9,]+)$",text,re.M)==["419"]
    assert f"chain anchor:        slot={BOOT} blockhash={ANCHOR}" in text
    assert re.search(rf"first block:\s+slot={FIRST} parent_slot={BOOT} parent_blockhash={ANCHOR} blockhash=E4Zhxk6bZ3JyJg7qz6jM5rs7Z9B9yBpWUM2XNmcurjVj$",text,re.M)
    assert re.search(rf"last block:\s+slot={END} parent_slot=99641734 parent_blockhash=CASo2PLqALBc64Xv53ZvS6BfBR5HXzYBiM1W5cZM6jYk blockhash={LAST_HASH}$",text,re.M)
    assert re.search(r"^  blockhash chain intact across all 7,400 blocks$",text,re.M)

def immutable(path,doc):
    data=(json.dumps(doc,indent=2)+"\n").encode()
    if path.exists():
        assert path.read_bytes()==data
        return ref(path)
    fd,temp=tempfile.mkstemp(prefix=".receiving-",dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as out:
            os.fchmod(out.fileno(),0o400);out.write(data);out.flush();os.fsync(out.fileno())
        os.link(temp,path)
    except FileExistsError:
        assert path.read_bytes()==data
    finally:os.unlink(temp)
    fd=os.open(path.parent,os.O_DIRECTORY)
    try: os.fsync(fd)
    finally: os.close(fd)
    return ref(path)

def verify(admission_sha):
    h=helper();admission=pinned(STATE/"admission.json",admission_sha);s=plan()
    assert admission["actor"]==ref(__file__) and admission["verifier"]==s["reader"]
    expected_terminal=admission["terminal"]
    assert expected_terminal["path"]==str(RUNTIME/"terminal.json")
    t=valid_terminal(expected_terminal["sha256"])
    assert admission["publication_authorized"] is False and min(admission["fit"]["margins"].values())>=0
    owner=h["verify_owner"](UNIT,"32-33",5<<30)
    assert os.sched_getaffinity(0)=={32,33} and os.environ["INVOCATION_ID"]==owner["InvocationID"]
    archive=t["private_output"]["archive"]; ident=h["ident"]
    launch=immutable(STATE/"launch.json",dict(admission=ref(STATE/"admission.json"),terminal=expected_terminal,owner=owner))
    tag=owner["InvocationID"];stdout=STATE/f"{tag}.stdout";stderr=STATE/f"{tag}.stderr"
    with os.fdopen(os.open(ARCHIVE,os.O_RDONLY|os.O_NOFOLLOW),"rb") as body:
        stamp=ident(os.fstat(body.fileno()))
        assert stamp==archive["identity"]==ident(ARCHIVE.lstat())
        assert hashlib.file_digest(body,"sha256").hexdigest()==archive["sha256"]
        argv=list(s["argv"]);argv[1]=f"/proc/self/fd/{body.fileno()}"
        with stdout.open("xb") as out,stderr.open("xb") as err:
            subprocess.run(argv,check=True,pass_fds=(body.fileno(),),timeout=710,stdout=out,stderr=err,
                           env={"PATH":"/usr/bin:/bin","RUST_MIN_STACK":"67108864","RAYON_NUM_THREADS":"2","MALLOC_ARENA_MAX":"2"})
            out.flush();err.flush();os.fsync(out.fileno());os.fsync(err.fileno())
        assert stamp==ident(os.fstat(body.fileno()))==ident(ARCHIVE.lstat())
    stdout.chmod(0o400);stderr.chmod(0o400);transcript(stdout.read_text())
    assert valid_terminal(expected_terminal["sha256"])==t
    return immutable(STATE/"completion.json",dict(schema="foundation-epoch230-99641735-independent-private-poh-v1",launch=launch,terminal=expected_terminal,
        verifier_invocation=tag,producer_invocation=t["invocation_id"],reader=s["reader"],tip=s["tip"],archive=archive,manifest=t["private_output"]["manifest"],
        stdout=ref(stdout),stderr=ref(stderr),positions=7819,blocks=7400,skipped_slots=419,full_poh_verified=True,publication_authorized=False))

def collect():
    h=helper();completion=ref(STATE/"completion.json");d=bound(completion);launch=bound(d["launch"]); iid=launch["owner"]["InvocationID"]
    assert iid==d["verifier_invocation"] and d["full_poh_verified"] and d["publication_authorized"] is False
    h["drained"](UNIT)
    boot=Path("/proc/sys/kernel/random/boot_id").read_text().strip().replace("-","")
    cursor=h["clean_success"](UNIT,iid,boot)
    assert valid_terminal(d["terminal"]["sha256"])["invocation_id"]==d["producer_invocation"]
    return immutable(STATE/"verified-drain.json",dict(completion=completion,launch=d["launch"],pid1_success_cursor=cursor,verifier_invocation=iid,guarded_producer_closed=True,publication_authorized=False))


DISPATCH = "foundation-230-99641735-corrected-verification-dispatch-v1.service"
COLLECTION = "foundation-230-99641735-corrected-verification-collect-v1.service"
EVIDENCE = 64 << 20

def drained_inputs():
    h=helper()
    t_ref=h["reference"](RUNTIME/"terminal.json")
    t=valid_terminal(t_ref["sha256"])
    boot=Path("/proc/sys/kernel/random/boot_id").read_text().strip().replace("-","")
    exit_doc=bound(t["pid1_exit"])
    assert exit_doc["boot_id"]==t["boot_id"]==boot and exit_doc["properties"]==t["producer"]
    assert exit_doc["producer_pid"]==t["producer_pid"]
    watcher=h["bound"](h["reference"](RUNTIME/"terminal-watcher.json"))
    assert watcher["unit"]==WATCHER and watcher["registration"]==t["launch"] and watcher["publication_authorized"] is False
    journal={}
    for name,iid in [(PRODUCER,t["invocation_id"]),(WATCHER,watcher["watcher"]["InvocationID"])]:
        h["drained"](name)
        journal[name]=h["clean_success"](name,iid,boot)
    timer=t["timer"];guard=t["guard"]
    assert timer["Id"]==GUARD+".timer" and guard["Id"]==GUARD+".service"
    for k,expected in {"ActiveState":"inactive","Job":"","InvocationID":""}.items():
        assert timer[k]==expected
    assert h["props"](timer["Id"],"ActiveState,Job,InvocationID")=={k:timer[k] for k in ("ActiveState","Job","InvocationID")}
    empty=h["EMPTY"]
    assert guard["ActiveState"] in ("inactive","failed") and all(guard[k]==empty[k] for k in empty if k!="ActiveState")
    h["drained"](guard["Id"],{k:guard[k] for k in empty.keys()|{"InvocationID","Result","ExecMainStatus"}})
    if guard["ActiveState"]=="failed":
        assert (guard["Result"],guard["ExecMainStatus"])==("exit-code","1")
        event=json.loads(h["run"]("journalctl","-b","-n","1","--no-pager","-o","json",f"_SYSTEMD_UNIT={guard['Id']}",
                        f"_SYSTEMD_INVOCATION_ID={guard['InvocationID']}","--grep=^guarded producer disappeared without a stop intent$"))
        assert event["_BOOT_ID"]==boot and int(t["producer"]["ExecMainExitTimestampMonotonic"])<int(guard["ExecMainStartTimestampMonotonic"])<=int(event["__MONOTONIC_TIMESTAMP"])<=int(guard["ExecMainExitTimestampMonotonic"])
    for key in ["archive","manifest"]:
        item=t["private_output"][key];path=Path(item["path"]);st=path.lstat()
        assert path.resolve()==path and stat.S_ISREG(st.st_mode) and st.st_uid==1000 and h["ident"](st)==item["identity"]
    return dict(terminal=t_ref,registration=t["launch"],watcher=h["reference"](RUNTIME/"terminal-watcher.json"),pid1_success=journal)

@contextmanager
def admission_census(h, roster_bin):
    # The native census takes the same campaign lock. Reconcile its result under
    # our subsequent lock before reserving resources or asking PID 1 to start.
    folder=V/f"horizon262-foundation-roster-230-private-verify-{time.time_ns()}"
    reply=json.loads(h["run"](roster_bin["path"],str(folder),"--active-census-ready-226",timeout=90))
    assert reply==h["reference"](folder/"roster.json")
    census=h["bound"](reply)
    with h["cycle_lock"]():
        yield reply, census


VERIFICATION_ROSTER = V / "horizon230-266-guarded-verification-roster-dec10-v1/native-roster-release.json"

def verification_roster(release_ref):
    assert release_ref["path"] == str(VERIFICATION_ROSTER)
    release = bound(release_ref)
    assert release["schema"] == "foundation-private-verification-roster-release-v1"
    assert release["publication_authorized"] is False
    build = bound(release["build"])
    assert build["tests_passed"] is True and build["source_revision"] == release["source_revision"]
    assert build["artifact"] == release["roster"] == ref(release["roster"]["path"])
    assert release["build"]["path"] == str(VERIFICATION_ROSTER.parent / "output/build.json")
    assert release["roster"]["path"] == str(VERIFICATION_ROSTER.parent / "output/horizon-native262-foundation-roster")
    tip = git("rev-parse", "origin/account-updates").decode().strip()
    git("merge-base", "--is-ancestor", release["source_revision"], tip)
    return release["roster"]

def dispatch(scope_sha):
    h=helper()
    actor=h["reference"](Path(__file__).resolve())
    scope_file=STATE/"dispatch-scope.json"
    scope=h["bound"]({"path":str(scope_file),"sha256":scope_sha})
    assert scope["schema"]=="foundation-epoch230-99641735-private-verification-scope-v1"
    assert scope["actor"]==actor and scope["producer"]==PRODUCER and scope["publication_authorized"] is False
    assert scope["verifier_cpus"]==[32,33] and scope["guarded_replay_profile"]==ref(RUNTIME/"profile.json")
    release_ref=scope["roster_release"];digest=release_ref["sha256"]
    assert re.fullmatch(r"[0-9a-f]{64}",digest) and release_ref["path"]==str(RUNTIME/f"dispatch-release-{digest}.json")
    release=h["bound"](release_ref)
    assert release["schema"]=="foundation-epoch230-99641735-corrected-dispatch-release-v1"
    assert release["boot_id"]==Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    assert release["publication_authorized"] is False and release["corrected230_99641735"]["profile"]==scope["guarded_replay_profile"]
    roster_bin=verification_roster(scope["verification_roster"])
    assert scope["collection_unit"]==COLLECTION
    assert scope["handback_unit"]==DISPATCH
    # Bind the actor bytes to the controlling release before it can request verification.
    expected_path=scope["actor_source"]
    assert expected_path=="scripts/horizon_foundation_delivery247_20261124/epoch230_99641735_corrected/verify_private.py"
    merged=scope["actor_revision"]
    assert re.fullmatch(r"[0-9a-f]{40}",merged)
    tip=git("rev-parse","origin/account-updates").decode().strip()
    git("merge-base","--is-ancestor",merged,tip)
    assert hashlib.sha256(git("show",f"{merged}:{expected_path}")).hexdigest()==actor["sha256"]
    assert hashlib.sha256(git("show",f"{tip}:{expected_path}")).hexdigest()==actor["sha256"]
    owner=h["verify_owner"](DISPATCH,"39",1<<30)
    closed=drained_inputs()
    if (STATE/"completion.json").is_file():
        return collect()
    dispatch_ref=h["publish"](STATE/f"dispatch-{owner['InvocationID']}.json",dict(owner=owner,closure=closed,actor=actor,scope=h["reference"](scope_file),publication_authorized=False))
    s=plan(); assert scope["reader"]==s["reader"]
    shared=h["support_tools"]()
    with admission_census(h, roster_bin) as (reply, census):
        assert drained_inputs() == closed
        if (STATE/"admission.json").exists():
            admission=h["bound"](h["reference"](STATE/"admission.json"))
            assert admission["terminal"]==closed["terminal"] and admission["actor"]==actor
            launch=STATE/"launch.json"
            if launch.exists():
                running=h["bound"](h["reference"](launch))["owner"]
                assert h["props"](UNIT,h["OWNER"])==running
                return dict(active_launch=h["reference"](launch))
            raise RuntimeError("private verifier admission exists without a launch; reconcile PID 1 before another dispatch")
        h["drained"](UNIT)
        assert census["verification_handoffs"][DISPATCH] == dispatch_ref
        owners,guards,extra,disk,ram=shared["live_scope"](census)
        assert {PRODUCER,WATCHER,UNIT,GUARD+".service"}.isdisjoint(owners)
        cpu={32,33};excluded={32,33,96,97}
        for core in cpu:
            assert shared["cpus"](Path(f"/sys/devices/system/cpu/cpu{core}/topology/thread_siblings_list").read_text())=={core,core+64}
        assert all(excluded.isdisjoint(shared["cpus"](owner["AllowedCPUs"])) for owner in owners.values())
        assert all(excluded.isdisjoint(shared["cpus"](h["props"](g,"AllowedCPUs")["AllowedCPUs"])) for g in guards)
        for task in Path("/proc").glob("[0-9]*/task/[0-9]*"):
            try:
                mask=os.sched_getaffinity(int(task.name))
                assert len(mask)==os.cpu_count() or mask.isdisjoint(excluded) or not (task/"cmdline").read_bytes(),task
            except (FileNotFoundError,ProcessLookupError):continue
        cap=census["capacity"];assert cap["fits"] and cap["protected_226_suffix_state"]=="verified-closed"
        assert census["filesystem_device"]==STATE.stat().st_dev==ARCHIVE.stat().st_dev
        fs=os.statvfs(STATE);mem=int(next(line.split()[1] for line in Path("/proc/meminfo").read_text().splitlines() if line.startswith("MemAvailable:")))*1024
        margins=dict(disk=min(fs.f_frsize*fs.f_bavail,cap["available_disk_bytes"])-cap["required_disk_bytes"]-disk-EVIDENCE,
                     hard_ram=cap["host_total_memory_bytes"]-cap["required_hard_memory_bytes"]-ram-(5<<30),
                     available_ram=min(mem,cap["available_memory_bytes"])-cap["required_remaining_memory_bytes"]-ram-(5<<30))
        assert min(margins.values())>=0,margins
        shared["assert_same_running"](owners,census)
        assert h["reference"](RUNTIME/"terminal.json")==closed["terminal"] and h["reference"](release_ref["path"])==release_ref
        fit=dict(census=reply,roster_release=release_ref,verification_roster=scope["verification_roster"],margins=margins,owners=owners,supplemental=extra,cpus=sorted(cpu),siblings=[96,97],memory_bytes=5<<30,evidence_bytes=EVIDENCE)
        a=h["publish"](STATE/"admission.json",dict(actor=actor,terminal=closed["terminal"],closure=closed,verifier=s["reader"],dispatch=dispatch_ref,scope=h["reference"](scope_file),fit=fit,publication_authorized=False))
        opts=("AllowedCPUs=32-33","CPUAffinity=32-33","MemoryMax=5G","MemorySwapMax=0","TasksMax=48","RuntimeMaxSec=850",
              "KillMode=control-group","OOMPolicy=kill","ProtectSystem=strict","ProtectHome=read-only","PrivateNetwork=yes","NoNewPrivileges=yes",
              "UMask=0077","LimitFSIZE=24M","Restart=no",f"OnSuccess={COLLECTION}",f"ReadWritePaths={STATE}",
              "CapabilityBoundingSet=CAP_DAC_OVERRIDE","AmbientCapabilities=CAP_DAC_OVERRIDE")
        h["run"]("systemd-run","--quiet","--service-type=exec","--unit="+UNIT,*("--property="+v for v in opts),"--","/usr/bin/python3","-IB",actor["path"],"verify",a["sha256"])
        return dict(admission=a,owner=h["props"](UNIT,"Id,InvocationID,MainPID,AllowedCPUs,MemoryMax"),collection=COLLECTION)

if __name__=="__main__":
    if not __debug__:raise SystemExit("Python assertions must be enabled")
    parser=argparse.ArgumentParser(description=__doc__);parts=parser.add_subparsers(dest="op",required=True)
    parts.add_parser("source");parts.add_parser("collect");parts.add_parser("verify").add_argument("admission_sha")
    parts.add_parser("dispatch").add_argument("scope_sha")
    args=parser.parse_args()
    match args.op:
        case "source":
            result = plan()
        case "collect":
            result = collect()
        case "dispatch":
            result = dispatch(args.scope_sha)
        case "verify":
            result = verify(args.admission_sha)
    print(json.dumps(result,sort_keys=True))
