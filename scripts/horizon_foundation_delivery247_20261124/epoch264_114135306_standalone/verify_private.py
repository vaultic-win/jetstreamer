"""Qualify inputs or run/collect a separately admitted private SHA-256 and full PoH check."""
import argparse
from contextlib import contextmanager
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
RUNTIME = V / "horizon264-114135306-standalone-disk-v1"
STATE = V / "horizon264-114135306-standalone-private-verification-v1"
PRODUCER = "horizon-qualify-264-114135306-standalone-disk-v1.service"
WATCHER = "epoch264-114135306-standalone-disk-terminal-v1.service"
GUARD = "horizon-264-114135306-standalone-disk-protective-v1"
UNIT = "qa-foundation-264-114135306-standalone-private-verification-v1.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-264-114135306-standalone-v1")
ARCHIVE = ROOT / "output/epoch-264-slots-114128537-114135306.jet"
REPO = "/home/ubuntu/workspace/jetstreamer"
READER_BUILD = V / "horizon296-current-reader-build-v1/output/build.json"
BUILD_SHA = "54b6ca9b29f29045d2dabb5d22a007ce8cbc67d44dfd00b195284d1564f667ff"
PREP = V / "horizon264-114135306-next-source-dec10-v1/source-proposal.json"
PREP_SHA = "6e928cfb3a292ccfa6b1dccf825fc6636cb61553bf5295df13255a0e47f1c6f3"
BOOT, FIRST, END = 114_128_536, 114_128_537, 114_135_306
ANCHOR = "77UZQxn3VSBPdcsfPmhML15PjotZcWx9KJzF6w5eMuxG"
LAST_HASH = "3c8GE9nYzyGf825MSDvTwSJsghvnUUThRFrL6ywFRqCc"
ACCOUNTS = "3tqEN2Quk6piSnbj3fdYbr5eMb6RziP5ghp27gy9qHHi"
PRIOR = V / "horizon264-114128536-standalone-disk-v1/terminal.json"
PRIOR_SHA = "1e2bc944ec726612288ea7ead70671488275484f6030290765f274f0ea0e4391"
BANK = V / "horizon264-114135306-frozen-bank-dec10-v1/verified-drain.json"
BANK_SHA = "11ce6c2e0520f323b019766c2ea0ae2f65e27cb681ec02a3a49fe40271b11253"
HELPER = V / "horizon212-91635541-private-verification-v1/dispatch.py"
HELPER_SHA = "dd87bca8ef1e9c2e717903b9b4e27c57ab5b887724bca7cb07b61d1869af03b4"
COMPARISON_PATHS = Path("/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/296-reader-post-resume-comparison.json")
BIND = "3b8a33c0a6dd82891b8951b3fd93be19e4414813eacc102307bd859051884ba5"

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


def held_receiver_ram(owners):
    path = Path("/var/lib/jetstreamer/horizon229-98979572-parent-compiler-controls-dec10-v2/price-aux.py")
    assert hashlib.sha256(path.read_bytes()).hexdigest() == "4cc7a5270da267975e7a938479dba63d4589fede5acfa975938088821b35033c"
    mounts = runpy.run_path(str(path))["receivers"]()
    charge = sum(row["application_ram_bytes"] for name, row in mounts.items()
                 if not row["active"] or name not in owners)
    return mounts, charge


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
    assert profile["prepared_source"] == profile["source"] == ref(PREP)
    source = pinned(PREP, PREP_SHA)
    assert source["finalized_rpc_census_checked"] and source["pinned_gcs_metadata_identity_checked"]
    slots = source["finalized_slots"]
    assert slots == sorted(set(slots)) and (slots[0], slots[-1]) == (FIRST, END)
    assert (source["finalized_blocks"], source["skipped_slots"], source["positions"]) == (len(slots), END-FIRST+1-len(slots), END-FIRST+1) == (6300, 470, 6770)
    edges = source["edges"]
    assert (edges[str(FIRST)]["parentSlot"], edges[str(FIRST)]["previousBlockhash"]) == (BOOT, ANCHOR)
    assert (edges[str(END)]["blockhash"], source["input_metadata"]["terminal"]["accounts_hash"]) == (LAST_HASH, ACCOUNTS)
    predecessor = pinned(PRIOR, PRIOR_SHA)
    cold = pinned(BANK, BANK_SHA)["result"]["checkpoint"]
    prior = predecessor["private_output"]["terminal_checkpoint"]
    fields = {"slot", "slot_complete", "bank_hash", "accounts_hash", "last_blockhash", "capitalization", "transaction_count", "tick_height"}
    assert cold.keys() == prior.keys() == fields | {"next_write_version", "write_count"}
    assert all(cold[k] == prior[k] for k in fields)
    assert (cold["next_write_version"], prior["next_write_version"], cold["write_count"], prior["write_count"]) == (profile["expected_restored_write_cursor"], profile["retained_predecessor_write_cursor"], 0, 1628)
    assert type(cold["next_write_version"]) is int and 0 <= cold["next_write_version"] < 1 << 64
    assert prior["next_write_version"] == 182940829740
    assert cold["slot"] == BOOT and cold["slot_complete"] and cold["last_blockhash"] == ANCHOR
    assert ref(BANK) == profile["bootstrap_bank_witness"] and ref(PRIOR) == profile["predecessor_terminal"]
    prior_drain = bound(profile["predecessor_poh_drain"])
    prev = bound(prior_drain["completion"])
    assert prev["terminal"] == ref(PRIOR) and prev["full_poh_verified"] and prev["publication_authorized"] is False
    return dict(reader=reader,build=ref(READER_BUILD),tip=tip,compiled_paths=len(build["compiled_sources"]),
                scope_paths=scope["compared_paths"],source=ref(PREP),
                boundary=dict(common_positions=0,consensus_fields_matched=len(fields),cold_cursor=cold["next_write_version"],retained_cursor=prior["next_write_version"]),
                argv=[reader["path"],str(ARCHIVE),"--full","--threads","2","--anchor",str(BOOT),ANCHOR,"--expected-terminal",str(END),LAST_HASH])

def valid_terminal(digest):
    t=pinned(RUNTIME/"terminal.json",digest)
    assert t["schema"]=="foundation-epoch264-114135306-standalone-disk-terminal-v1"
    assert (t["epoch"],t["unit"],t["state"],t["failure"],t["publication_authorized"])==(264,PRODUCER,"checkpoint-verified",None,False)
    assert (t["producer_drained"],t["guard_drained"],t["bootstrap_slot"],t["first_recorded_slot"],t["last_slot"],t["recorded_positions"])==(True,True,BOOT,FIRST,END,6770)
    launch=bound(t["launch"]); assert launch["invocation_id"]==t["invocation_id"] and launch["profile"]==ref(RUNTIME/"profile.json")
    assert launch["unit"]==PRODUCER and launch["kind"]=="epoch264-private-114135306-standalone-disk-window"
    assert t["producer"]["Id"]==PRODUCER and t["producer"]["InvocationID"]==t["invocation_id"]
    assert t["producer"]["ExecMainStatus"]=="0" and t["producer"]["Result"]=="success"
    producer_exit=bound(t["pid1_exit"]);assert producer_exit["producer_invocation"]==t["invocation_id"] and producer_exit["launch"]==t["launch"]
    data=t["private_output"]
    assert data["native_manifest_complete_verified"] and data["independent_full_poh_verified"] is False
    assert data["archive"]["path"]==str(ARCHIVE) and data["manifest"]["path"]==str(ARCHIVE)+".segment.json"
    manifest=bound(data["manifest"])
    assert manifest["epoch"]==264 and manifest["output_slot_start"]==FIRST
    assert manifest["archive_sha256"]==data["archive"]["sha256"]
    assert manifest["bootstrap"]==data["bootstrap_checkpoint"]==pinned(BANK,BANK_SHA)["result"]["checkpoint"]
    assert manifest["terminal"]==data["terminal_checkpoint"] and manifest["output_slot_count"]==6770 and manifest["terminal"]["slot_complete"]
    assert (manifest["terminal"]["slot"],manifest["terminal"]["accounts_hash"],manifest["terminal"]["last_blockhash"])==(END,ACCOUNTS,LAST_HASH)
    return t

def transcript(text):
    helper()["verify_transcript"](text,dict(positions=6770,blocks=6300,skipped_slots=470,last_slot=END,terminal_blockhash=LAST_HASH))
    assert re.findall(r"^full PoH verify: epoch=264 slot_start=114128537 slot_count=6770 buckets=\d+ threads=2$",text,re.M)
    assert re.findall(r"^  skipped slots:\s+([0-9,]+)$",text,re.M)==["470"]
    assert f"chain anchor:        slot={BOOT} blockhash={ANCHOR}" in text
    assert re.search(rf"first block:\s+slot={FIRST} parent_slot={BOOT} parent_blockhash={ANCHOR} blockhash=DriNgxdVTBhx29iKuCrwDfvjqdkArcqNj1medXCw1c9D$",text,re.M)
    assert re.search(rf"last block:\s+slot={END} parent_slot=114135305 parent_blockhash=BcnUiZF1wWNZQga1qwNDUDEBk5mDvHHizXqEFHdXQY2x blockhash={LAST_HASH}$",text,re.M)
    assert re.search(r"^  blockhash chain intact across all 6,300 blocks$",text,re.M)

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
    owner=h["verify_owner"](UNIT,"42-43",5<<30)
    assert os.sched_getaffinity(0)=={42,43} and os.environ["INVOCATION_ID"]==owner["InvocationID"]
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
    return immutable(STATE/"completion.json",dict(schema="foundation-epoch264-114135306-independent-private-poh-v1",launch=launch,terminal=expected_terminal,
        verifier_invocation=tag,producer_invocation=t["invocation_id"],reader=s["reader"],tip=s["tip"],archive=archive,manifest=t["private_output"]["manifest"],
        stdout=ref(stdout),stderr=ref(stderr),positions=6770,blocks=6300,skipped_slots=470,full_poh_verified=True,publication_authorized=False))

def collect():
    h=helper();completion=ref(STATE/"completion.json");d=bound(completion);launch=bound(d["launch"]); iid=launch["owner"]["InvocationID"]
    assert iid==d["verifier_invocation"] and d["full_poh_verified"] and d["publication_authorized"] is False
    h["drained"](UNIT)
    boot=Path("/proc/sys/kernel/random/boot_id").read_text().strip().replace("-","")
    cursor=h["clean_success"](UNIT,iid,boot)
    assert valid_terminal(d["terminal"]["sha256"])["invocation_id"]==d["producer_invocation"]
    return immutable(STATE/"verified-drain.json",dict(completion=completion,launch=d["launch"],pid1_success_cursor=cursor,verifier_invocation=iid,guarded_producer_closed=True,publication_authorized=False))


DISPATCH = "foundation-264-114135306-standalone-verification-dispatch-v1.service"
COLLECTION = "foundation-264-114135306-standalone-verification-collect-v1.service"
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
    folder=V/f"horizon262-foundation-roster-264-private-verify-{time.time_ns()}"
    reply=json.loads(h["run"](roster_bin["path"],str(folder),"--active-census-ready-226",timeout=90))
    assert reply==h["reference"](folder/"roster.json")
    census=h["bound"](reply)
    with h["cycle_lock"]():
        yield reply, census


ACTOR_SOURCE = "scripts/horizon_foundation_delivery247_20261124/epoch264_114135306_standalone/verify_private.py"

def verification_roster(release, actor):
    """Reuse the producer's qualified full census, including this verifier actor."""
    build = bound(release["native_builds"]["roster"])
    assert build["tests_passed"] and build["publication_authorized"] is False
    binary = release["roster"]
    assert build["artifact"] == binary == ref(binary["path"])
    assert build["source_hashes"][ACTOR_SOURCE] == actor["sha256"]
    native_source = "tools/singleton211-launch/src/native262/foundation_roster/verification_handoff.rs"
    registered = git("show", f"{build['source_revision']}:{native_source}")
    assert hashlib.sha256(registered).hexdigest() == build["source_hashes"][native_source]
    assert all(unit.encode() in registered for unit in (DISPATCH, UNIT, COLLECTION))
    assert ACTOR_SOURCE.encode() in registered
    tip = git("rev-parse", "origin/account-updates").decode().strip()
    git("merge-base", "--is-ancestor", build["source_revision"], tip)
    return binary

def dispatch(scope_sha):
    h=helper()
    actor=h["reference"](Path(__file__).resolve())
    scope_file=STATE/"dispatch-scope.json"
    scope=h["bound"]({"path":str(scope_file),"sha256":scope_sha})
    assert scope["schema"]=="foundation-epoch264-114135306-private-verification-scope-v1"
    assert scope["actor"]==actor and scope["producer"]==PRODUCER and scope["publication_authorized"] is False
    assert scope["verifier_cpus"]==[42,43] and scope["guarded_replay_profile"]==ref(RUNTIME/"profile.json")
    release_ref=scope["roster_release"];digest=release_ref["sha256"]
    assert re.fullmatch(r"[0-9a-f]{64}",digest) and release_ref["path"]==str(RUNTIME/f"dispatch-release-{digest}.json")
    release=h["bound"](release_ref)
    assert release["schema"]=="foundation-epoch264-114135306-standalone-dispatch-release-v1"
    assert release["boot_id"]==Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    assert release["publication_authorized"] is False and release["standalone264_114135306"]["profile"]==scope["guarded_replay_profile"]
    assert scope["verification_roster"] == release["native_builds"]["roster"]
    roster_bin=verification_roster(release, actor)
    assert scope["collection_unit"]==COLLECTION
    assert scope["handback_unit"]==DISPATCH
    # Bind the actor bytes to the controlling release before it can request verification.
    expected_path=scope["actor_source"]
    assert expected_path=="scripts/horizon_foundation_delivery247_20261124/epoch264_114135306_standalone/verify_private.py"
    merged=scope["actor_revision"]
    assert re.fullmatch(r"[0-9a-f]{40}",merged)
    tip=git("rev-parse","origin/account-updates").decode().strip()
    git("merge-base","--is-ancestor",merged,tip)
    assert hashlib.sha256(git("show",f"{merged}:{expected_path}")).hexdigest()==actor["sha256"]
    assert hashlib.sha256(git("show",f"{tip}:{expected_path}")).hexdigest()==actor["sha256"]
    owner=h["verify_owner"](DISPATCH,"47",1<<30)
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
        mounts, mount_ram = held_receiver_ram(owners)
        ram += mount_ram
        assert {PRODUCER,WATCHER,UNIT,GUARD+".service"}.isdisjoint(owners)
        cpu={42,43};excluded={42,43,106,107}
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
        fit=dict(ram_custody=mounts,additional_mount_ram_bytes=mount_ram,census=reply,roster_release=release_ref,verification_roster=scope["verification_roster"],margins=margins,owners=owners,supplemental=extra,cpus=sorted(cpu),siblings=[106,107],memory_bytes=5<<30,evidence_bytes=EVIDENCE)
        a=h["publish"](STATE/"admission.json",dict(actor=actor,terminal=closed["terminal"],closure=closed,verifier=s["reader"],dispatch=dispatch_ref,scope=h["reference"](scope_file),fit=fit,publication_authorized=False))
        opts=("AllowedCPUs=42-43","CPUAffinity=42-43","MemoryMax=5G","MemorySwapMax=0","TasksMax=48","RuntimeMaxSec=850",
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
