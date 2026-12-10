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
RUNTIME = V / "horizon264-114114098-standalone-disk-v2"
STATE = V / "horizon264-114114098-recovery-private-verification-v2"
PRODUCER = "horizon-qualify-264-114114098-standalone-disk-v2.service"
WATCHER = "epoch264-114114098-standalone-disk-terminal-v2.service"
GUARD = "horizon-264-114114098-standalone-disk-protective-v2"
UNIT = "qa-foundation-264-114114098-recovery-private-verification-v2.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-264-114114098-standalone-v2")
ARCHIVE = ROOT / "output/epoch-264-slots-114086813-114114098.jet"
REPO = "/home/ubuntu/workspace/jetstreamer"
READER_BUILD = V / "horizon296-current-reader-build-v1/output/build.json"
BUILD_SHA = "54b6ca9b29f29045d2dabb5d22a007ce8cbc67d44dfd00b195284d1564f667ff"
PREP = V / "horizon264-114114098-successor-source-v1/finalized-source.json"
PREP_SHA = "8d31b6a11ac909bcd7754135fe16f31d92217109194a397df0a909070d810a88"
BOOT, FIRST, END = 114_086_812, 114_086_813, 114_114_098
POSITIONS, BLOCKS, SKIPS = 27_286, 25_600, 1_686
ANCHOR = "9cZvgY2EH4mrkKXLpStUruCExi8t6ZkTyuE8mKe7yyia"
LAST_HASH = "ApL6Cx25zjP5uKZVRPwaK53z6CRKhGeAAqSFcR6BrUyB"
ACCOUNTS = "EGxfCZYyjhD7q7HZPmkcHc2E9fFf7XnQ9BJ135wLeD9s"
REGISTRATION_SHA = "330eaac1fe090a8953ff1e48d6175097b2e18a801f8db164ac646237fde5ce18"
WATCHER_SHA = "5b014febf727f66f2ddfeffde2fe6fefd01f40d60a16c47405f720b16944203e"
INVOCATION = "f3680ae11d224bdcad40b305dcca2a93"
BANK = V / "horizon264-114114098-bootstrap-bank-v2/verified-drain.json"
BANK_SHA = "be0547d3b3374344da21925d388a19fba1aee237c008dc661da83eb1af87de78"
SEAM = V / "horizon264-114114098-standalone-preparation-v1/bootstrap-continuity.json"
SEAM_SHA = "cae7effa7032b9107f631f01b2dbd322288db854ff4ab223e668a9a6b3007d6b"
HELPER = V / "horizon212-91635541-private-verification-v1/dispatch.py"
HELPER_SHA = "dd87bca8ef1e9c2e717903b9b4e27c57ab5b887724bca7cb07b61d1869af03b4"
COMPARISON_PATHS = Path("/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/296-reader-post-resume-comparison.json")
BIND = "56c84f3e6ce7f0a043c5418cb5358de2224dfa063cfd29658d8ae6e4d4f42cc8"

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
    source = pinned(PREP, PREP_SHA)
    assert profile["source"] == ref(PREP) and profile["epoch"] == 264
    assert profile["run_root"] == str(ROOT) and profile["archive"] == str(ARCHIVE)
    assert profile["unit"] == PRODUCER and profile["terminal_unit"] == WATCHER and profile["guard_unit"] == GUARD
    assert profile["node"]["sha256"] == "4e33c2fc4564f08eed5631211527dc6de02ffc492e225806a5df3680df43eef0"
    assert profile["worker"]["sha256"] == "88581898fb68efa52bbb2415eeb0c229c68d32cd36ee40d124c87761ba2b7486"
    assert all(ref(binding["path"]) == binding for binding in (profile["node"], profile["worker"]))
    preflight = pinned(RUNTIME/"preflight.json", "6bee70f4d6cacd58c6cf5c5ff5e7f03e98d89317c808f2054efb6543324fc034")
    assert preflight["profile"] == ref(RUNTIME/"profile.json")
    assert (profile["expected_positions"],profile["expected_recorded_poh_blocks"]) == (POSITIONS,BLOCKS)
    assert profile["bootstrap_bank_witness"] == ref(BANK) and profile["continuity"] == ref(SEAM)
    assert (source["first_slot"],source["last_slot"],source["positions"],source["finalized_blocks"]) == (FIRST, END, POSITIONS, BLOCKS)
    finalized = source["finalized_slots"]
    assert len(finalized) == BLOCKS and sorted(set(finalized)) == finalized
    assert (finalized[0], finalized[-1]) == (FIRST, END)
    assert (source["bootstrap_blockhash"], source["terminal_blockhash"]) == (ANCHOR, LAST_HASH)
    seam = pinned(SEAM, SEAM_SHA)
    bank = pinned(BANK, BANK_SHA)
    assert bank["producer_drained"] and bank["guard_drained"] and bank["result"]["comparison"]["consensus_match"]
    prior = bound(seam["predecessor_terminal"])["private_output"]["terminal_checkpoint"]
    cold = bank["result"]["checkpoint"]
    consensus = ("slot", "slot_complete", "bank_hash", "accounts_hash", "last_blockhash", "capitalization", "tick_height", "transaction_count")
    assert all(prior[k] == cold[k] for k in consensus)
    assert (prior["next_write_version"], cold["next_write_version"]) == (182713506940, 182717742468)
    assert seam["normalized_archive_join_required"] and not seam["normalized_archive_join_verified"]
    launch = pinned(RUNTIME / "cadence-registration.json", REGISTRATION_SHA)
    watcher = pinned(RUNTIME / "terminal-watcher.json", WATCHER_SHA)
    assert launch["invocation_id"] == INVOCATION and launch["profile"] == ref(RUNTIME / "profile.json")
    assert launch["unit"] == PRODUCER and not launch["canonical_epoch_publication_authorized"]
    assert watcher["registration"] == ref(RUNTIME / "cadence-registration.json") and watcher["unit"] == WATCHER
    assert watcher["watcher"]["InvocationID"] == "5b7ec29063da49cd8ad96a417e22bde5"
    assert bound(launch["active_guard"])["producer_invocation_id"] == INVOCATION
    return dict(reader=reader, build=ref(READER_BUILD), tip=tip, compiled_paths=len(build["compiled_sources"]),
                scope_paths=scope["compared_paths"], prepared=ref(PREP), continuity=ref(SEAM),
                argv=[reader["path"],str(ARCHIVE),"--full","--threads","2","--anchor",str(BOOT),ANCHOR,"--expected-terminal",str(END),LAST_HASH])

def valid_terminal(digest):
    t=pinned(RUNTIME/"terminal.json",digest)
    assert t["schema"]=="foundation-epoch264-114114098-standalone-disk-terminal-v1"
    assert (t["epoch"],t["unit"],t["state"],t["failure"],t["publication_authorized"])==(264,PRODUCER,"checkpoint-verified",None,False)
    assert (t["producer_drained"],t["guard_drained"],t["bootstrap_slot"],t["first_recorded_slot"],t["last_slot"],t["recorded_positions"])==(True,True,BOOT,FIRST,END,POSITIONS)
    launch=bound(t["launch"]); assert launch["invocation_id"]==t["invocation_id"] and launch["profile"]==ref(RUNTIME/"profile.json")
    assert launch["unit"]==PRODUCER and launch["kind"]=="epoch264-private-114114098-standalone-disk-window"
    assert t["producer"]["Id"]==PRODUCER and t["producer"]["InvocationID"]==t["invocation_id"]
    assert t["producer"]["ExecMainStatus"]=="0" and t["producer"]["Result"]=="success"
    producer_exit=bound(t["pid1_exit"]);assert producer_exit["producer_invocation"]==t["invocation_id"] and producer_exit["launch"]==t["launch"]
    assert t["launch"] == ref(RUNTIME/"cadence-registration.json") and t["invocation_id"] == INVOCATION
    data = t["private_output"]
    assert data["native_manifest_complete_verified"] and data["independent_full_poh_verified"] is False
    assert data["archive"]["path"]==str(ARCHIVE) and data["manifest"]["path"]==str(ARCHIVE)+".segment.json"
    manifest=bound(data["manifest"])
    assert manifest["epoch"]==264 and manifest["output_slot_start"]==FIRST
    assert manifest["archive_sha256"]==data["archive"]["sha256"]
    assert manifest["worker_executable_sha256"]=="88581898fb68efa52bbb2415eeb0c229c68d32cd36ee40d124c87761ba2b7486"
    runtime=manifest["runtime"]
    assert runtime["runtime_profile"]=="solana-v1.7.15" and runtime["runtime_admission"]=="candidate"
    assert runtime["runtime_revision"]=="4892eb4e1ad278d5249b6cda8983f88effb3e98b"
    assert runtime["genesis_hash"]=="5eykt4UsFv8P8NJdTREpY1vzqKqZKvdpKuc147dw2N9d"
    assert manifest["bootstrap"].get("next_write_version")==182717742468
    assert manifest["emitted_raw_write_versions"]=={"start":182717742468,"end":manifest["terminal"]["next_write_version"]}
    assert manifest["terminal"]["next_write_version"] > 182717742468
    assert manifest["bootstrap"]==data["bootstrap_checkpoint"]==pinned(BANK,BANK_SHA)["result"]["checkpoint"]
    assert manifest["terminal"]==data["terminal_checkpoint"] and manifest["output_slot_count"]==POSITIONS
    assert manifest["terminal"]["slot_complete"] is True
    assert (manifest["terminal"]["slot"],manifest["terminal"]["accounts_hash"],manifest["terminal"]["last_blockhash"])==(END,ACCOUNTS,LAST_HASH)
    return t

def transcript(text):
    helper()["verify_transcript"](text,dict(positions=POSITIONS,blocks=BLOCKS,skipped_slots=SKIPS,last_slot=END,terminal_blockhash=LAST_HASH))
    assert re.search(r"^full PoH verify: epoch=264 slot_start=114086813 slot_count=27286 buckets=\d+ threads=2$",text,re.M)
    assert re.findall(r"^  skipped slots:\s+([0-9,]+)$",text,re.M)==["1,686"]
    assert f"chain anchor:        slot={BOOT} blockhash={ANCHOR}" in text
    edges = pinned(PREP,PREP_SHA)["edges"]
    for label,slot in (("first",FIRST),("last",END)):
        edge=bound(edges[{"first": "first_finalized", "last": "terminal"}[label]]["response"])["result"]
        assert re.search(rf"{label} block:\s+slot={slot} parent_slot={edge['parentSlot']} parent_blockhash={edge['previousBlockhash']} blockhash={edge['blockhash']}$",text,re.M)
    assert re.search(r"^  blockhash chain intact across all 25,600 blocks$",text,re.M)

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
    if not re.fullmatch(r"[0-9a-f]{64}", admission_sha):
        raise ValueError("invalid admission digest")
    h=helper()
    admission=pinned(STATE/f"admission-{admission_sha}.json",admission_sha)
    s=plan()
    assert admission["actor"]==ref(__file__) and admission["verifier"]==s["reader"]
    expected_terminal=admission["terminal"]
    assert expected_terminal["path"]==str(RUNTIME/"terminal.json")
    t=valid_terminal(expected_terminal["sha256"])
    assert admission["publication_authorized"] is False and min(admission["fit"]["margins"].values())>=0
    owner=h["verify_owner"](UNIT,"42-43",5<<30)
    assert os.sched_getaffinity(0)=={42,43} and os.environ["INVOCATION_ID"]==owner["InvocationID"]
    # Claim the selected admission only once systemd has actually dispatched its verifier.
    admitted=h["publish"](STATE/"admission.json",admission)
    assert admitted["sha256"] == admission_sha
    archive=t["private_output"]["archive"]; ident=h["ident"]
    launch=immutable(STATE/"launch.json",dict(admission=ref(STATE/"admission.json"),terminal=expected_terminal,owner=owner))
    tag=owner["InvocationID"];stdout=STATE/f"{tag}.stdout";stderr=STATE/f"{tag}.stderr"
    with os.fdopen(os.open(ARCHIVE,os.O_RDONLY|os.O_NOFOLLOW),"rb") as body:
        stamp=ident(os.fstat(body.fileno()))
        assert stamp==archive["identity"]==ident(ARCHIVE.lstat())
        assert hashlib.file_digest(body,"sha256").hexdigest()==archive["sha256"]
        argv=list(s["argv"]);argv[1]=f"/proc/self/fd/{body.fileno()}"
        with stdout.open("xb") as out,stderr.open("xb") as err:
            subprocess.run(argv,check=True,pass_fds=(body.fileno(),),timeout=2640,stdout=out,stderr=err,
                           env={"PATH":"/usr/bin:/bin","RUST_MIN_STACK":"67108864","RAYON_NUM_THREADS":"2","MALLOC_ARENA_MAX":"2"})
            out.flush();err.flush();os.fsync(out.fileno());os.fsync(err.fileno())
        assert stamp==ident(os.fstat(body.fileno()))==ident(ARCHIVE.lstat())
    stdout.chmod(0o400);stderr.chmod(0o400);transcript(stdout.read_text())
    assert valid_terminal(expected_terminal["sha256"])==t
    return immutable(STATE/"completion.json",dict(schema="foundation-epoch264-114114098-independent-private-poh-v1",launch=launch,terminal=expected_terminal,
        verifier_invocation=tag,producer_invocation=t["invocation_id"],reader=s["reader"],tip=s["tip"],archive=archive,manifest=t["private_output"]["manifest"],
        stdout=ref(stdout),stderr=ref(stderr),normalized_join_verified=False,positions=POSITIONS,blocks=BLOCKS,skipped_slots=SKIPS,full_poh_verified=True,publication_authorized=False))

def collect():
    h=helper();completion=ref(STATE/"completion.json");d=bound(completion);launch=bound(d["launch"]); iid=launch["owner"]["InvocationID"]
    assert iid==d["verifier_invocation"] and d["full_poh_verified"] and d["publication_authorized"] is False
    assert (d["schema"], d["positions"], d["blocks"], d["skipped_slots"]) == ("foundation-epoch264-114114098-independent-private-poh-v1", POSITIONS, BLOCKS, SKIPS)
    assert ref(d["reader"]["path"]) == d["reader"]
    assert d["reader"] == bound(launch["admission"])["verifier"]
    assert ref(d["stdout"]["path"]) == d["stdout"] and ref(d["stderr"]["path"]) == d["stderr"]
    transcript(Path(d["stdout"]["path"]).read_text())
    h["drained"](UNIT)
    boot=Path("/proc/sys/kernel/random/boot_id").read_text().strip().replace("-","")
    cursor=h["clean_success"](UNIT,iid,boot)
    assert valid_terminal(d["terminal"]["sha256"])["invocation_id"]==d["producer_invocation"]
    return immutable(STATE/"verified-drain.json",dict(completion=completion,launch=d["launch"],pid1_success_cursor=cursor,verifier_invocation=iid,guarded_producer_closed=True,publication_authorized=False))


DISPATCH = "foundation-264-114114098-recovery-verification-dispatch-v2.service"
COLLECTION = "foundation-264-114114098-recovery-verification-collect-v2.service"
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
        assert 0 <= time.time() - census["recorded_unix_seconds"] < 90
        yield reply, census


VERIFICATION_ROSTER = STATE / "native-roster-release.json"

def verification_roster(release_ref):
    assert release_ref["path"] == str(VERIFICATION_ROSTER)
    release = bound(release_ref)
    assert release["schema"] == "foundation-private-verification-roster-release-v1"
    assert release["publication_authorized"] is False
    build = bound(release["build"])
    assert build["tests_passed"] is True and build["source_revision"] == release["source_revision"]
    assert build["artifact"] == release["roster"] == ref(release["roster"]["path"])
    name = "scripts/horizon_foundation_delivery247_20261124/epoch264_114114098_recovery_verify_v2.py"
    assert build["source_hashes"][name] == ref(__file__)["sha256"]
    assert "tools/singleton211-launch/src/native262/foundation_roster/verification_handoff.rs" in build["source_hashes"]
    registration_test = build["exact_test"]
    assert "1 passed; 0 failed" in registration_test
    assert release["build"] == bound(ref(STATE / "operator-source.json"))["native_build"]
    tip = git("rev-parse", "origin/account-updates").decode().strip()
    git("merge-base", "--is-ancestor", release["source_revision"], tip)
    return release["roster"]

def dispatch(scope_sha):
    h=helper()
    actor=h["reference"](Path(__file__).resolve())
    scope_file=STATE/"dispatch-scope.json"
    scope=h["bound"]({"path":str(scope_file),"sha256":scope_sha})
    assert actor == ref(__file__)
    assert scope["schema"]=="foundation-epoch264-114114098-private-verification-scope-v1"
    assert scope["actor"]==actor and scope["producer"]==PRODUCER and scope["publication_authorized"] is False
    assert scope["verifier_cpus"]==[42,43] and scope["guarded_replay_profile"]==ref(RUNTIME/"profile.json")
    release_ref=scope["roster_release"];digest=release_ref["sha256"]
    assert re.fullmatch(r"[0-9a-f]{64}",digest) and release_ref["path"]==str(RUNTIME/f"dispatch-release-{digest}.json")
    release=h["bound"](release_ref)
    assert release["schema"]=="foundation-epoch264-114114098-standalone-dispatch-release-v1"
    assert release["boot_id"]==Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    assert release["publication_authorized"] is False and release["standalone264_114114098"]["profile"]==scope["guarded_replay_profile"]
    roster_bin=verification_roster(scope["verification_roster"])
    assert scope["collection_unit"]==COLLECTION
    assert scope["handback_unit"]==DISPATCH
    # Bind the actor bytes to the controlling release before it can request verification.
    expected_path=scope["actor_source"]
    assert expected_path=="scripts/horizon_foundation_delivery247_20261124/epoch264_114114098_recovery_verify_v2.py"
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
        launch=STATE/"launch.json"
        if launch.exists():
            prior=h["bound"](h["reference"](launch))
            admission=h["bound"](prior["admission"])
            assert admission["terminal"]==closed["terminal"] and admission["actor"]==actor
            assert h["props"](UNIT,h["OWNER"])==prior["owner"], "previous verifier stopped before completion"
            return dict(active_launch=h["reference"](launch))
        if (STATE/"admission.json").exists():
            raise RuntimeError("verifier entered its admitted invocation and has not yet recorded its launch")
        h["drained"](UNIT)
        assert census["verification_handoffs"][DISPATCH] == dispatch_ref
        owners,guards,extra,disk,ram=shared["live_scope"](census)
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
        held = 0
        for epoch, expected in [(230, 11 << 30), (264, 15 << 30)]:
            mount = Path('/run/foundation-checkpoint-ram') / str(epoch)
            custody = bound(ref(mount / 'custody.json'))
            payload = Path(custody['path'])
            options = subprocess.check_output(['findmnt','--mountpoint',str(payload.parent),'-n','-o','FSTYPE,OPTIONS'],text=True).strip()
            assert options.startswith('tmpfs ') and {'ro','noswap'} <= set(options.split(' ',1)[1].split(','))
            info = payload.stat()
            assert info.st_dev == custody['device'] and info.st_ino == custody['inode'] and info.st_size == custody['bytes']
            assert custody['remaining_ram_charge'] == expected
            held += expected
        ram += held
        cap=census["capacity"];assert cap["fits"] and cap["protected_226_suffix_state"]=="verified-closed"
        assert census["filesystem_device"]==STATE.stat().st_dev==ARCHIVE.stat().st_dev
        fs=os.statvfs(STATE);mem=int(next(line.split()[1] for line in Path("/proc/meminfo").read_text().splitlines() if line.startswith("MemAvailable:")))*1024
        margins=dict(disk=min(fs.f_frsize*fs.f_bavail,cap["available_disk_bytes"])-cap["required_disk_bytes"]-disk-EVIDENCE,
                     hard_ram=cap["host_total_memory_bytes"]-cap["required_hard_memory_bytes"]-ram-(5<<30),
                     available_ram=min(mem,cap["available_memory_bytes"])-cap["required_remaining_memory_bytes"]-ram-(5<<30))
        assert min(margins.values())>=0,margins
        shared["assert_same_running"](owners,census)
        assert h["reference"](RUNTIME/"terminal.json")==closed["terminal"] and h["reference"](release_ref["path"])==release_ref
        fit=dict(census=reply,roster_release=release_ref,verification_roster=scope["verification_roster"],margins=margins,owners=owners,supplemental=extra,cpus=sorted(cpu),siblings=[106,107],memory_bytes=5<<30,evidence_bytes=EVIDENCE)
        body=dict(actor=actor,terminal=closed["terminal"],closure=closed,verifier=s["reader"],
                  dispatch=dispatch_ref,scope=h["reference"](scope_file),fit=fit,publication_authorized=False)
        digest=hashlib.sha256((json.dumps(body,sort_keys=True,indent=2)+"\n").encode()).hexdigest()
        a=h["publish"](STATE/f"admission-{digest}.json",body)
        assert a["sha256"]==digest
        opts=("AllowedCPUs=42-43","CPUAffinity=42-43","MemoryMax=5G","MemorySwapMax=0","TasksMax=48","RuntimeMaxSec=3600",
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
