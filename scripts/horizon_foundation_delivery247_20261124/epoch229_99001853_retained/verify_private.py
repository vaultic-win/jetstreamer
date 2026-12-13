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
RUNTIME = V / "horizon229-99001853-retained-disk-v1"
STATE = V / "horizon229-99001853-retained-private-verification-v1"
PRODUCER = "horizon-qualify-229-99001853-retained-disk-v1.service"
WATCHER = "epoch229-99001853-retained-disk-terminal-v1.service"
GUARD = "horizon-229-99001853-retained-disk-protective-v1"
UNIT = "qa-foundation-229-99001853-retained-private-verification-v1.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-229-99001853-retained-disk-v1")
ARCHIVE = ROOT / "output/epoch-229-slots-98978469-99001853.jet"
REPO = "/home/ubuntu/workspace/jetstreamer"
READER_BUILD = V / "horizon296-current-reader-build-v1/output/build.json"
BUILD_SHA = "54b6ca9b29f29045d2dabb5d22a007ce8cbc67d44dfd00b195284d1564f667ff"
BOOT, FIRST, END = 98_978_468, 98_978_469, 99_001_853
ANCHOR = "Adgo4RsPymVJnqGyRhZZXTrgE2gqt3AkpVjo66XizrGZ"
LAST_HASH = "AUwWkpbU7omMbiUPtHSGriXF6an7QmocXCidFx7V5prh"
ACCOUNTS = "HUt83HYMf7r2reuuCjgn15hJm3Zw4Py5D2pXMX7HAutz"
HELPER = V / "horizon212-91635541-private-verification-v1/dispatch.py"
HELPER_SHA = "dd87bca8ef1e9c2e717903b9b4e27c57ab5b887724bca7cb07b61d1869af03b4"
COMPARISON_PATHS = Path("/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/296-reader-post-resume-comparison.json")
BIND = "643f06a71023377edb8d8886b80a4a54814f9913f377bbb71f647dd4799afb99"


PRIVATE_DONOR = "cd11aaf27616d08e8a229750a4f1dc4b8e615c45"
PRESERVED_PUBLIC = "5cce23aff86ed5b86317be2e72e2ec9f7ad75a1f"
ALIASES = "scripts/horizon_foundation_delivery247_20261124/epoch229_99001853_retained/prepared/aliases.json"
ALIAS_DIGEST = "d34eaa5ba0fa73a0a70a58af347348ad843979246e2af28167dccc941f26c77b"
MAPPED_PATHS = (
    "jetstreamer-r2/src/fleet.rs",
    "jetstreamer-r2/src/fleet/focused_foundation.rs",
    "tools/horizon266-overlap-compare/src/main_retained230_next.rs",
    "tools/horizon266-overlap-compare/src/terminal/hourly231.rs",
    "tools/horizon266-overlap-compare/src/terminal/hourly_retained230_next.rs",
    "tools/horizon266-overlap-compare/src/terminal_retained230_next.rs",
    "tools/singleton211-launch/src/native262/foundation_roster.rs",
    "tools/singleton211-launch/src/native262/foundation_roster/disk230.rs",
    "tools/singleton211-launch/src/native262/foundation_roster/focused.rs",
    "tools/singleton211-launch/src/native262/foundation_roster/retained212_91656907.rs",
    "tools/singleton211-launch/src/native262/foundation_roster/retained212_91664048.rs",
    "tools/singleton211-launch/src/native262/foundation_roster/retained212_91671049.rs",
    "tools/singleton211-launch/src/native262/foundation_roster/retained212_91677935.rs",
    "tools/singleton211-launch/src/native262/foundation_roster/verification_handoff.rs",
)


def compare_published_sources(git, build, tip):
    """Authenticate every private compiler input and each exact published copy."""
    revision = build["source_revision"]
    assert re.fullmatch("[0-9a-f]{40}", revision) and re.fullmatch("[0-9a-f]{40}", tip)
    git("merge-base", "--is-ancestor", PRESERVED_PUBLIC, tip)
    git("merge-base", "--is-ancestor", revision, tip)
    assert git("show", "-s", "--format=%P", revision).decode().strip() == PRIVATE_DONOR
    raw = git("show", f"{revision}:{ALIASES}")
    assert hashlib.sha256(raw).hexdigest() == ALIAS_DIGEST
    assert git("show", f"{tip}:{ALIASES}") == raw
    ledger = json.loads(raw)
    assert ledger["schema"] == "foundation-229-99001853-controls-aliases-v1"
    assert ledger["donor"] == PRIVATE_DONOR and ledger["restored_donor"] == PRESERVED_PUBLIC
    rows = ledger["paths"]
    assert set(rows) == set(MAPPED_PATHS) and len(rows) == 14
    def digest(commit, path):
        return hashlib.sha256(git("show", f"{commit}:{path}")).hexdigest()
    changed = set()
    for path, row in rows.items():
        published = row["compiled_copy"]
        if row["compiled_sha256"] != row["donor_sha256"]:
            assert published == path[:-3] + "_retained229_99001853.rs"
            changed.add(path)
        else:
            assert published == row["donor_copy"]
        assert digest(revision, path) == row["compiled_sha256"] == digest(tip, published)
        assert digest(tip, path) == row["original_sha256"] == digest(PRESERVED_PUBLIC, path)
        assert digest(PRIVATE_DONOR, path) == row["donor_sha256"] == row["retained"][row["donor_copy"]]
        for alias, recorded in row["retained"].items():
            assert digest(tip, alias) == recorded, alias
    assert len(changed) == 8
    records = build["source_hashes"]
    assert records and set(records) & set(MAPPED_PATHS)
    for path, expected in records.items():
        if path in rows:
            assert rows[path]["compiled_sha256"] == expected, path
        else:
            assert digest(revision, path) == expected == digest(tip, path), path
    return True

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
    checked = semantic("qualify-retained229-99001853-poh-source")
    assert checked["profile"] == ref(RUNTIME/"profile.json") and checked["profile"]["sha256"] == BIND
    return dict(reader=reader,build=ref(READER_BUILD),tip=tip,compiled_paths=len(build["compiled_sources"]),
                scope_paths=scope["compared_paths"],source=checked["source"],source_gate=checked,
                argv=[reader["path"],str(ARCHIVE),"--full","--threads","2","--anchor",str(BOOT),ANCHOR,"--expected-terminal",str(END),LAST_HASH])


def verification_release():
    path=STATE/"verification-release.json"
    st=path.lstat()
    assert path.resolve()==path and stat.S_ISREG(st.st_mode) and st.st_uid==0 and st.st_nlink==1 and not st.st_mode&0o222
    release=bound(ref(path))
    assert release["schema"]=="foundation-epoch229-retained-99001853-verification-release-v1" and release["publication_authorized"] is False
    digest=release["producer_release"]["sha256"]
    assert re.fullmatch("[0-9a-f]{64}",digest)
    assert release["producer_release"]["path"]==str(RUNTIME/f"dispatch-release-{digest}.json")
    producer=bound(release["producer_release"])
    assert producer["retained229_99001853"]["profile"]==ref(RUNTIME/"profile.json")
    assert producer["native_builds"]==release["native_builds"]
    assert producer["retained229_99001853"]["collector"]==release["collector"]
    assert producer["roster"]==release["roster"] and producer["fleet"]==release["fleet"]
    assert producer["boot_id"]==release["boot_id"] and producer["publication_authorized"] is False
    assert release["registration"]==ref(RUNTIME/"cadence-registration.json")
    launch=bound(release["registration"])
    assert re.fullmatch("[0-9a-f]{32}",release["producer_invocation"])
    assert launch["invocation_id"]==release["producer_invocation"] and launch["unit"]==PRODUCER
    assert launch["profile"]==ref(RUNTIME/"profile.json") and launch["profile"]["sha256"]==BIND
    return release


def semantic(*args):
    release=verification_release()
    build=bound(release["native_builds"]["collector"])
    artifact=release["collector"]
    assert build["tests_passed"] and build["artifact"]==artifact==ref(artifact["path"])
    tip=git("rev-parse","origin/account-updates").decode().strip()
    git("merge-base","--is-ancestor",build["source_revision"],tip)
    assert compare_published_sources(git,build,tip)
    for path in [
        "tools/horizon266-overlap-compare/src/main_retained230_next.rs",
        "tools/horizon266-overlap-compare/src/terminal_retained230_next.rs",
        "tools/horizon266-overlap-compare/src/terminal/hourly_retained230_next.rs",
        "tools/horizon266-overlap-compare/src/terminal/causal229_99001853_poh.rs",
        "tools/horizon266-overlap-compare/src/terminal/hourly229_99001853_causal.rs",
        "tools/horizon266-overlap-compare/src/terminal/hourly229_99001853_retained.rs",
        "scripts/horizon_foundation_delivery247_20261124/epoch229_98989414_candidate/fifth_closure.rs",
        "scripts/horizon_foundation_delivery247_20261124/epoch229_98989414_candidate/fifth_discriminator.rs",
        "scripts/horizon_foundation_delivery247_20261124/epoch229_98989676_candidate/sixth_closure.rs",
        "scripts/horizon_foundation_delivery247_20261124/epoch229_98989676_candidate/sixth_discriminator.rs",
    ]:
        assert path in build["source_hashes"], path
    return json.loads(run(artifact["path"],*args))

def valid_terminal(digest):
    return semantic("check-retained229-99001853-poh-terminal",digest)


def transcript(path):
    return semantic("check-retained229-99001853-poh-transcript",str(path),file_sha(path))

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
    owner=h["verify_owner"](UNIT,"0-1",5<<30)
    assert os.sched_getaffinity(0)=={0,1} and os.environ["INVOCATION_ID"]==owner["InvocationID"]
    archive=t["private_output"]["archive"]; ident=h["ident"]
    launch=immutable(STATE/"launch.json",dict(admission=ref(STATE/"admission.json"),terminal=expected_terminal,owner=owner))
    tag=owner["InvocationID"];stdout=STATE/f"{tag}.stdout";stderr=STATE/f"{tag}.stderr"
    with os.fdopen(os.open(ARCHIVE,os.O_RDONLY|os.O_NOFOLLOW),"rb") as body:
        stamp=ident(os.fstat(body.fileno()))
        assert stamp==archive["identity"]==ident(ARCHIVE.lstat())
        assert hashlib.file_digest(body,"sha256").hexdigest()==archive["sha256"]
        argv=list(s["argv"]);argv[1]=f"/proc/self/fd/{body.fileno()}"
        with stdout.open("xb") as out,stderr.open("xb") as err:
            subprocess.run(argv,check=True,pass_fds=(body.fileno(),),timeout=1100,stdout=out,stderr=err,
                           env={"PATH":"/usr/bin:/bin","RUST_MIN_STACK":"67108864","RAYON_NUM_THREADS":"2","MALLOC_ARENA_MAX":"2"})
            out.flush();err.flush();os.fsync(out.fileno());os.fsync(err.fileno())
        assert stamp==ident(os.fstat(body.fileno()))==ident(ARCHIVE.lstat())
    stdout.chmod(0o400);stderr.chmod(0o400);transcript(stdout)
    assert valid_terminal(expected_terminal["sha256"])==t
    return immutable(STATE/"completion.json",dict(schema="foundation-epoch229-99001853-retained-independent-private-poh-v1",launch=launch,terminal=expected_terminal,
        verifier_invocation=tag,producer_invocation=t["invocation_id"],reader=s["reader"],tip=s["tip"],archive=archive,manifest=t["private_output"]["manifest"],
        stdout=ref(stdout),stderr=ref(stderr),positions=23385,blocks=21800,skipped_slots=1585,full_poh_verified=True,publication_authorized=False))

def collect():
    h=helper();completion=ref(STATE/"completion.json");d=bound(completion);launch=bound(d["launch"]); iid=launch["owner"]["InvocationID"]
    assert iid==d["verifier_invocation"] and d["full_poh_verified"] and d["publication_authorized"] is False
    assert (d["positions"],d["blocks"],d["skipped_slots"]) == (23385,21800,1585)
    h["drained"](UNIT)
    boot=Path("/proc/sys/kernel/random/boot_id").read_text().strip().replace("-","")
    cursor=h["clean_success"](UNIT,iid,boot)
    assert valid_terminal(d["terminal"]["sha256"])["invocation_id"]==d["producer_invocation"]
    return immutable(STATE/"verified-drain.json",dict(completion=completion,launch=d["launch"],pid1_success_cursor=cursor,verifier_invocation=iid,guarded_producer_closed=True,publication_authorized=False))


DISPATCH = "foundation-229-99001853-retained-verification-dispatch-v1.service"
COLLECTION = "foundation-229-99001853-retained-verification-collect-v1.service"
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

def project_registered_controller(census):
    actor = RUNTIME / "project_controller.py"
    assert hashlib.sha256(actor.read_bytes()).hexdigest() == "2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994"
    return runpy.run_path(str(actor))["projected"](census)


@contextmanager
def admission_census(h, roster_bin):
    # The native census takes the same campaign lock. Reconcile its result under
    # our subsequent lock before reserving resources or asking PID 1 to start.
    folder=V/f"horizon262-foundation-roster-229-private-verify-{time.time_ns()}"
    reply=json.loads(h["run"](roster_bin["path"],str(folder),"--active-census-ready-226",timeout=90))
    assert reply==h["reference"](folder/"roster.json")
    census=h["bound"](reply)
    with h["cycle_lock"]():
        projected, controller=project_registered_controller(census)
        yield reply, (census,projected,controller)


ACTOR_SOURCE = "scripts/horizon_foundation_delivery247_20261124/epoch229_99001853_retained/verify_private.py"

def verification_roster(release, actor):
    """Use a separately qualified full census that includes this verifier actor."""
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
    assert compare_published_sources(git,build,tip)
    return binary

def dispatch(scope_sha):
    h=helper()
    actor=h["reference"](Path(__file__).resolve())
    scope_file=STATE/"dispatch-scope.json"
    scope=h["bound"]({"path":str(scope_file),"sha256":scope_sha})
    assert scope["schema"]=="foundation-epoch229-99001853-private-verification-scope-v1"
    assert scope["actor"]==actor and scope["producer"]==PRODUCER and scope["publication_authorized"] is False
    assert scope["verifier_cpus"]==[0,1] and scope["guarded_replay_profile"]==ref(RUNTIME/"profile.json")
    release_ref=scope["roster_release"]
    assert release_ref==ref(STATE/"verification-release.json")
    release=verification_release()
    assert release["boot_id"]==Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    assert scope["verification_roster"] == release["native_builds"]["roster"]
    roster_bin=verification_roster(release, actor)
    assert scope["collection_unit"]==COLLECTION
    assert scope["handback_unit"]==DISPATCH
    # Bind the actor bytes to the controlling release before it can request verification.
    expected_path=scope["actor_source"]
    assert expected_path=="scripts/horizon_foundation_delivery247_20261124/epoch229_99001853_retained/verify_private.py"
    merged=scope["actor_revision"]
    assert re.fullmatch(r"[0-9a-f]{40}",merged)
    tip=git("rev-parse","origin/account-updates").decode().strip()
    git("merge-base","--is-ancestor",merged,tip)
    assert hashlib.sha256(git("show",f"{merged}:{expected_path}")).hexdigest()==actor["sha256"]
    assert hashlib.sha256(git("show",f"{tip}:{expected_path}")).hexdigest()==actor["sha256"]
    owner=h["verify_owner"](DISPATCH,"7",1<<30)
    closed=drained_inputs()
    if (STATE/"completion.json").is_file():
        return collect()
    dispatch_ref=h["publish"](STATE/f"dispatch-{owner['InvocationID']}.json",dict(owner=owner,closure=closed,actor=actor,scope=h["reference"](scope_file),publication_authorized=False))
    s=plan(); assert scope["reader"]==s["reader"]
    shared=h["support_tools"]()
    with admission_census(h, roster_bin) as (reply, projection):
        original_census,census,controller=projection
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
        cpu={0,1};excluded={0,1,64,65}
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
        assert project_registered_controller(original_census)==(census,controller)
        assert h["reference"](RUNTIME/"terminal.json")==closed["terminal"] and h["reference"](release_ref["path"])==release_ref
        fit=dict(registered_controller_227=controller,ram_custody=mounts,additional_mount_ram_bytes=mount_ram,census=reply,roster_release=release_ref,verification_roster=scope["verification_roster"],margins=margins,owners=owners,supplemental=extra,cpus=sorted(cpu),siblings=[64,65],memory_bytes=5<<30,evidence_bytes=EVIDENCE)
        a=h["publish"](STATE/"admission.json",dict(actor=actor,terminal=closed["terminal"],closure=closed,verifier=s["reader"],dispatch=dispatch_ref,scope=h["reference"](scope_file),fit=fit,publication_authorized=False))
        opts=("AllowedCPUs=0-1","CPUAffinity=0-1","MemoryMax=5G","MemorySwapMax=0","TasksMax=48","RuntimeMaxSec=1300",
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
