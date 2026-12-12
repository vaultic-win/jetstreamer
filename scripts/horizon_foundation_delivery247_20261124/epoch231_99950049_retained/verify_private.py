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
RUNTIME = V / "horizon231-99950049-retained-runtime-dec12-v1"
STATE = V / "horizon231-99950049-retained-private-verification-v1"
PRODUCER = "horizon-qualify-checkpoint-continuation-231-99950049-retained-dec12-v1.service"
WATCHER = "epoch231-99950049-retained-terminal-dec12-v1.service"
GUARD = "horizon-231-99950049-retained-protective-dec12-v1"
UNIT = "qa-foundation-231-99950049-retained-private-verification-v1.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99950049-retained-dec12-v1")
ARCHIVE = ROOT / "output/epoch-231-slots-99919375-99950049.jet"
REPO = "/home/ubuntu/workspace/jetstreamer"
READER_BUILD = V / "horizon296-current-reader-build-v1/output/build.json"
BUILD_SHA = "54b6ca9b29f29045d2dabb5d22a007ce8cbc67d44dfd00b195284d1564f667ff"
BOOT, FIRST, END = 99_919_374, 99_919_375, 99_950_049
ANCHOR = "295YRG44T4tGEz8HZwRBPJonrab2LwUsuzT6EoEZEAaV"
LAST_HASH = "Dfy51bcWFqw24pLTDhB9fnTfgozphkX5fj5EypZrb1yF"
ACCOUNTS = "DiTCvvK7t7SPQjkYAHRryg8xDu6pmAoZMf4gSYyzb8Fz"
HELPER = V / "horizon212-91635541-private-verification-v1/dispatch.py"
HELPER_SHA = "dd87bca8ef1e9c2e717903b9b4e27c57ab5b887724bca7cb07b61d1869af03b4"
COMPARISON_PATHS = Path("/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/296-reader-post-resume-comparison.json")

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

def run(*parts, timeout=120):
    return subprocess.check_output(parts, text=True, timeout=timeout).strip()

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


def plan(release=None):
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
    if release is None:
        release = bound(bound(ref(STATE/"dispatch-scope.json"))["roster_release"])
    checked = semantic("qualify-retained231-99950049-poh-source", release=release)
    assert checked["profile"] == ref(RUNTIME/"profile.json") == release["retained231_99950049"]["profile"]
    assert checked["profile"]["sha256"] == "437b8fa0784b3b49204b9b4b68add43227cd4cac3759c73dd70370708cc48447"
    return dict(reader=reader,build=ref(READER_BUILD),tip=tip,compiled_paths=len(build["compiled_sources"]),
                scope_paths=scope["compared_paths"],source=checked["source"],source_gate=checked,
                argv=[reader["path"],str(ARCHIVE),"--full","--threads","4","--anchor",str(BOOT),ANCHOR,"--expected-terminal",str(END),LAST_HASH])


def semantic(*args, release=None):
    if release is None:
        scope=bound(ref(STATE/"dispatch-scope.json"))
        assert scope["schema"]=="foundation-epoch231-99950049-private-verification-scope-v1"
        release=bound(scope["roster_release"])
    assert release["schema"]=="foundation-231-99950049-retained-dispatch-release-v1"
    artifact=release["retained231_99950049"]["collector"]
    build=bound(release["native_builds"]["collector"])
    assert build["tests_passed"] and build["artifact"]==artifact==ref(artifact["path"])
    tip=git("rev-parse","origin/account-updates").decode().strip()
    git("merge-base","--is-ancestor",build["source_revision"],tip)
    for path,digest in build["source_hashes"].items():
        assert hashlib.sha256(git("show",f"{tip}:{path}")).hexdigest()==digest, path
    return json.loads(run(artifact["path"],*args,timeout=800 if args[0]=="compare-retained231-99950049-strict-overlap" else 120))

def valid_terminal(digest):
    return semantic("check-retained231-99950049-poh-terminal",digest)


def transcript(path):
    return semantic("check-retained231-99950049-poh-transcript",str(path),file_sha(path))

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
    owner=h["verify_owner"](UNIT,"38-41",16<<30)
    assert os.sched_getaffinity(0)=={38,39,40,41} and os.environ["INVOCATION_ID"]==owner["InvocationID"]
    archive=t["private_output"]["archive"]; ident=h["ident"]
    launch=immutable(STATE/"launch.json",dict(admission=ref(STATE/"admission.json"),terminal=expected_terminal,owner=owner))
    tag=owner["InvocationID"];assert re.fullmatch(r"[0-9a-f]{32}",tag)
    stdout=STATE/f"{tag}.stdout";stderr=STATE/f"{tag}.stderr"
    with os.fdopen(os.open(ARCHIVE,os.O_RDONLY|os.O_NOFOLLOW),"rb") as body:
        stamp=ident(os.fstat(body.fileno()))
        assert stamp==archive["identity"]==ident(ARCHIVE.lstat())
        assert hashlib.file_digest(body,"sha256").hexdigest()==archive["sha256"]
        argv=list(s["argv"]);argv[1]=f"/proc/self/fd/{body.fileno()}"
        with stdout.open("xb") as out,stderr.open("xb") as err:
            subprocess.run(argv,check=True,pass_fds=(body.fileno(),),timeout=900,stdout=out,stderr=err,
                           env={"PATH":"/usr/bin:/bin","RUST_MIN_STACK":"67108864","RAYON_NUM_THREADS":"4","MALLOC_ARENA_MAX":"2"})
            out.flush();err.flush();os.fsync(out.fileno());os.fsync(err.fileno())
        assert stamp==ident(os.fstat(body.fileno()))==ident(ARCHIVE.lstat())
    stdout.chmod(0o400);stderr.chmod(0o400);transcript(stdout)
    assert valid_terminal(expected_terminal["sha256"])==t
    poh = immutable(STATE/"poh-completion.json",dict(schema="foundation-epoch231-99950049-independent-private-poh-v1",launch=launch,terminal=expected_terminal,
        verifier_invocation=tag,producer_invocation=t["invocation_id"],reader=s["reader"],tip=s["tip"],archive=archive,manifest=t["private_output"]["manifest"],
        stdout=ref(stdout),stderr=ref(stderr),positions=30675,blocks=28000,skipped_slots=2675,full_poh_verified=True,publication_authorized=False))
    overlap = immutable(STATE/"strict-overlap.json",semantic("compare-retained231-99950049-strict-overlap",expected_terminal["sha256"],poh["sha256"]))
    complete=dict(bound(poh),schema="foundation-epoch231-99950049-independent-private-full-and-overlap-v1",
        full_poh=poh,strict_overlap=overlap,strict_overlap_verified=True,overlap_positions=22465,overlap_blocks=20700,overlap_skipped_slots=1765)
    assert valid_terminal(expected_terminal["sha256"])==t
    return immutable(STATE/"completion.json",complete)

def collect():
    h=helper();completion=ref(STATE/"completion.json");d=bound(completion);launch=bound(d["launch"]); iid=launch["owner"]["InvocationID"]
    assert re.fullmatch(r"[0-9a-f]{32}",iid)
    assert iid==d["verifier_invocation"] and d["full_poh_verified"] and d["publication_authorized"] is False
    semantic("check-retained231-99950049-full-overlap-completion",completion["sha256"])
    h["drained"](UNIT)
    boot=Path("/proc/sys/kernel/random/boot_id").read_text().strip().replace("-","")
    cursor=h["clean_success"](UNIT,iid,boot)
    assert valid_terminal(d["terminal"]["sha256"])["invocation_id"]==d["producer_invocation"]
    return immutable(STATE/"verified-drain.json",dict(completion=completion,launch=d["launch"],pid1_success_cursor=cursor,verifier_invocation=iid,guarded_producer_closed=True,publication_authorized=False))


DISPATCH = "foundation-231-99950049-retained-verification-dispatch-v1.service"
COLLECTION = "foundation-231-99950049-retained-verification-collect-v1.service"
EVIDENCE = 128 << 20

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

def project_registered_controller(census):
    rows = census["checkpoint_227_controllers"]
    if not rows:
        return census, None
    if len(rows) == 1 and rows[0]["Id"] == "qa-227-checkpoint-98257605-retained-controller-v1.service":
        helper = Path("/var/lib/jetstreamer/horizon227-98257605-verifier-projection-v1/verification-controller.py")
        expected = "9d7e2709f1a5a677e6125cb49383be12e0767b0dd34ee0d21bd599523a71b9ae"
    else:
        helper = Path("/var/lib/jetstreamer/horizon212-264-266-corrective-fleet-build-dec12-v1/account_controller.py")
        expected = "49ea435d569eb2c8fad8e4595eb459b52b734198d1d594117809bf8466c832f5"
    info = helper.lstat()
    assert helper.resolve() == helper and info.st_uid == 0 and info.st_nlink == 1 and not info.st_mode & 0o222
    assert hashlib.sha256(helper.read_bytes()).hexdigest() == expected
    projected, owner = runpy.run_path(str(helper))['projected'](census)
    assert projected["capacity"] == census["capacity"] and projected["periodic_guards"] == census["periodic_guards"]
    return projected, owner

@contextmanager
def admission_census(h, roster_bin):
    # The native census takes the same campaign lock. Reconcile its result under
    # our subsequent lock before reserving resources or asking PID 1 to start.
    folder=V/f"horizon262-foundation-roster-231-private-verify-{time.time_ns()}"
    reply=json.loads(h["run"](roster_bin["path"],str(folder),"--active-census-ready-226",timeout=90))
    assert reply==h["reference"](folder/"roster.json")
    census=h["bound"](reply)
    with h["cycle_lock"]():
        projected, controller = project_registered_controller(census)
        yield reply, (census, projected, controller)


ACTOR_SOURCE = "scripts/horizon_foundation_delivery247_20261124/epoch231_99950049_retained/verify_private.py"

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

def capacity_policy(census):
    cap=census["capacity"]
    assert cap["fits"] and census["admission_issued"] is False and census["publication_authorized"] is False
    state=cap["protected_226_suffix_state"]
    assert state in ("verified-closed", "outside-quote")
    assert cap["pending_suffix226_disk_bytes"] == cap["pending_suffix226_memory_bytes"] == 0
    if state == "outside-quote":
        assert all(census[key] is None for key in ("active_delivery_226_claim", "active_suffix_226_registration",
            "active_assembly_226_registration", "active_verification_226_launch", "active_holding_226_launch"))
        fleet=bound(census["fleet"])
        assert (fleet["first_epoch"],fleet["last_epoch"]) == (201,300)
        [pair]=[row for row in fleet["inventory"]["entries"] if row["epoch"] == 226]
        assert pair["state"] == "ready-pair" and pair["sidecar_sha256"] == pair["archive_metadata_sha256"]


def dispatch(scope_sha):
    h=helper()
    actor=h["reference"](Path(__file__).resolve())
    scope_file=STATE/"dispatch-scope.json"
    scope=h["bound"]({"path":str(scope_file),"sha256":scope_sha})
    assert scope["schema"]=="foundation-epoch231-99950049-private-verification-scope-v1"
    assert scope["actor"]==actor and scope["producer"]==PRODUCER and scope["publication_authorized"] is False
    assert scope["verifier_cpus"]==[38,39,40,41] and scope["guarded_replay_profile"]==ref(RUNTIME/"profile.json")
    release_ref=scope["roster_release"];digest=release_ref["sha256"]
    assert re.fullmatch(r"[0-9a-f]{64}",digest) and release_ref["path"]==str(RUNTIME/f"dispatch-release-{digest}.json")
    release=h["bound"](release_ref)
    assert release["schema"]=="foundation-231-99950049-retained-dispatch-release-v1"
    assert release["boot_id"]==Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    assert release["publication_authorized"] is False and release["retained231_99950049"]["profile"]==scope["guarded_replay_profile"]
    assert scope["verification_roster"] == release["native_builds"]["roster"]
    roster_bin=verification_roster(release, actor)
    assert scope["collection_unit"]==COLLECTION
    assert scope["handback_unit"]==DISPATCH
    # Bind the actor bytes to the controlling release before it can request verification.
    expected_path=scope["actor_source"]
    assert expected_path=="scripts/horizon_foundation_delivery247_20261124/epoch231_99950049_retained/verify_private.py"
    merged=scope["actor_revision"]
    assert re.fullmatch(r"[0-9a-f]{40}",merged)
    tip=git("rev-parse","origin/account-updates").decode().strip()
    git("merge-base","--is-ancestor",merged,tip)
    assert hashlib.sha256(git("show",f"{merged}:{expected_path}")).hexdigest()==actor["sha256"]
    assert hashlib.sha256(git("show",f"{tip}:{expected_path}")).hexdigest()==actor["sha256"]
    owner=h["verify_owner"](DISPATCH,"44",1<<30)
    closed=drained_inputs()
    if (STATE/"completion.json").is_file():
        return collect()
    dispatch_ref=h["publish"](STATE/f"dispatch-{owner['InvocationID']}.json",dict(owner=owner,closure=closed,actor=actor,scope=h["reference"](scope_file),publication_authorized=False))
    s=plan(); assert scope["reader"]==s["reader"]
    shared=h["support_tools"]()
    with admission_census(h, roster_bin) as (reply, projection):
        original, census, controller = projection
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
        cpu={38,39,40,41};excluded={38,39,40,41,102,103,104,105}
        for core in cpu:
            assert shared["cpus"](Path(f"/sys/devices/system/cpu/cpu{core}/topology/thread_siblings_list").read_text())=={core,core+64}
        assert all(excluded.isdisjoint(shared["cpus"](owner["AllowedCPUs"])) for owner in owners.values())
        assert all(excluded.isdisjoint(shared["cpus"](h["props"](g,"AllowedCPUs")["AllowedCPUs"])) for g in guards)
        for task in Path("/proc").glob("[0-9]*/task/[0-9]*"):
            try:
                mask=os.sched_getaffinity(int(task.name))
                assert len(mask)==os.cpu_count() or mask.isdisjoint(excluded) or not (task/"cmdline").read_bytes(),task
            except (FileNotFoundError,ProcessLookupError):continue
        cap=census["capacity"];capacity_policy(census)
        assert census["filesystem_device"]==STATE.stat().st_dev==ARCHIVE.stat().st_dev
        fs=os.statvfs(STATE);mem=int(next(line.split()[1] for line in Path("/proc/meminfo").read_text().splitlines() if line.startswith("MemAvailable:")))*1024
        margins=dict(disk=min(fs.f_frsize*fs.f_bavail,cap["available_disk_bytes"])-cap["required_disk_bytes"]-disk-EVIDENCE,
                     hard_ram=cap["host_total_memory_bytes"]-cap["required_hard_memory_bytes"]-ram-(16<<30),
                     available_ram=min(mem,cap["available_memory_bytes"])-cap["required_remaining_memory_bytes"]-ram-(16<<30))
        assert min(margins.values())>=0,margins
        shared["assert_same_running"](owners,census)
        assert project_registered_controller(original)[1] == controller
        assert h["reference"](RUNTIME/"terminal.json")==closed["terminal"] and h["reference"](release_ref["path"])==release_ref
        fit=dict(ram_custody=mounts,additional_mount_ram_bytes=mount_ram,census=reply,roster_release=release_ref,verification_roster=scope["verification_roster"],margins=margins,owners=owners,supplemental=extra,cpus=sorted(cpu),siblings=[102,103,104,105],memory_bytes=16<<30,evidence_bytes=EVIDENCE)
        a=h["publish"](STATE/"admission.json",dict(actor=actor,terminal=closed["terminal"],closure=closed,verifier=s["reader"],dispatch=dispatch_ref,scope=h["reference"](scope_file),fit=fit,publication_authorized=False))
        assert drained_inputs() == closed
        opts=("AllowedCPUs=38-41","CPUAffinity=38-41","MemoryMax=16G","MemorySwapMax=0","TasksMax=64","RuntimeMaxSec=1800",
              "KillMode=control-group","OOMPolicy=kill","ProtectSystem=strict","ProtectHome=read-only","PrivateNetwork=yes","NoNewPrivileges=yes",
              "UMask=0077","LimitFSIZE=64M","Restart=no",f"OnSuccess={COLLECTION}",f"ReadWritePaths={STATE}",
              f"ReadOnlyPaths={STATE}/verify-private.py {STATE}/dispatch-scope.json {STATE}/deployment-seal-receipt.json {STATE}/SHA256SUMS {STATE}/{DISPATCH} {STATE}/{COLLECTION}",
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
