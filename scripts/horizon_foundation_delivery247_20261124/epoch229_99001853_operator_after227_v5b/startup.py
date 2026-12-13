"""Launch the guarded V5 private epoch 229 replay under one fresh native quote.

The actor's compiled root and the physical backing are intentionally distinct.
Retain the older host view, signed predecessor evidence and failed units.
"""
import hashlib
import json
import os
import re
import runpy
import stat
import sys
import time
from pathlib import Path

if not __debug__:
    raise SystemExit("assertions required")

BASE = Path("/var/lib/jetstreamer")
ROOT = Path('/home/ubuntu/.jetstreamer-private/qualification-229-99001853-retained-disk-v5')
STATE = Path('/var/lib/jetstreamer/horizon229-99001853-retained-disk-v5')
UNIT = 'horizon-qualify-229-99001853-retained-disk-v5.service'
GUARD = 'horizon-229-99001853-retained-disk-protective-v5'
TERMINAL = 'epoch229-99001853-retained-disk-terminal-v5.service'
PROFILE = {'path': '/var/lib/jetstreamer/horizon229-99001853-retained-disk-v5/profile.json', 'sha256': '19c7f6f5d6b8cab3aecf8ec1f3e3910b1d0789d9addd7fbabdb41d5afcae86c1'}
PREFLIGHT = {'path': '/var/lib/jetstreamer/horizon229-99001853-retained-disk-v5/preflight.json', 'sha256': '4e8dc9038c1e041eb8747d8d68f5a86b9ad956069ac736a76e7c7ce6b330aff4'}
FIRST_WORKER_TIMEOUT = 50
STARTUP_SCOPE = "foundation229-99001853-retained-disk-startup-v5.scope"

COMMON = BASE / "horizon212-91635541-private-verification-v1/dispatch-v2.py"
COMMON_SHA = "c07d3c22dc345023817301fe3870811d303984231039c4374187496dd542e1ba"


def common():
    assert hashlib.sha256(COMMON.read_bytes()).hexdigest() == COMMON_SHA
    return runpy.run_path(str(COMMON))


def encoded(body):
    return (json.dumps(body, indent=2, sort_keys=True) + "\n").encode()


def reference(path, raw):
    return {"path": str(path), "sha256": hashlib.sha256(raw).hexdigest()}

FLAG = "--retained229-99001853-v5-disk-quote"
MONITOR = "monitor-hourly229-99001853-retained-v5-disk-terminal"
PHYSICAL = {*range(0, 8), *range(64, 72)}
PREDECESSOR = BASE/"horizon229-98994104-bank98989675-disk-v1/terminal.json"
PREDECESSOR_POH = BASE/"horizon229-98994104-bank98989675-private-verification-v1/verified-drain.json"
PREDECESSOR_UNIT = "horizon-qualify-229-98994104-bank98989675-disk-v1.service"
PREDECESSOR_GUARD = "horizon-229-98994104-bank98989675-disk-protective-v1"

def protected_floor(quote, profile):
    capacity = quote["capacity"]
    scope = quote["focused_229_quote"]
    assert quote["schema"] == "foundation-epoch229-99001853-retained-disk-roster-v5"
    assert quote["admission_issued"] is False and capacity["fits"] is True
    assert capacity["protected_226_suffix_state"] == "verified-closed"
    assert capacity["pending_suffix226_disk_bytes"] == capacity["pending_suffix226_memory_bytes"] == 0
    assert quote["publication_authorized"] is False
    assert scope["profile"] == PROFILE and scope["preflight"] == PREFLIGHT
    assert set(scope["exclusive_online_cpus"]) == PHYSICAL
    assert scope["workspace_filesystem"] == "ext4" and scope["kernel_filesystem_quota"] is False
    assert scope["sampled_tree_cap_bytes"] == profile["disk_bytes_whole_tree"]
    assert scope["filesystem_guard_sampling_allowance_bytes"] == profile["filesystem_guard_sampling_allowance_bytes"]
    assert capacity["candidate_disk_bytes"] == profile["placement_home_bytes"]
    assert capacity["candidate_total_memory_bytes"] == (195 << 30) + (512 << 20)
    assert scope["predecessor_terminal"] == profile["predecessor_terminal"]
    assert scope["predecessor_poh_drain"] == profile["predecessor_poh_drain"]
    assert scope["bootstrap_bank_witness"] == profile["bootstrap_bank_witness"]
    minimum = scope["minimum_free_bytes"]
    assert minimum > 0 and minimum == capacity["protected_existing_disk_bytes"] - capacity["guard_floor_bytes"] + (128 << 20)
    return minimum


def require_fifth_drain(ops, latest):
    # Preserve the exact fifth failure. The pinned common helper checks physical
    # cgroup absence and every PID 1 property passed as its second argument.
    unit = "horizon-qualify-229-98994104-bank98989414-disk-v1.service"
    iid = "c5853b1f687442e3a5a812c4a9e09010"
    assert latest["unit"] == unit and latest["invocation_id"] == iid
    assert latest["state"] == "failed-needs-repair" and latest["private_output"] is None
    assert latest["producer_drained"] is latest["guard_drained"] is True
    assert latest["publication_authorized"] is False
    failed = {
        "LoadState": "loaded", "ActiveState": "failed", "SubState": "failed",
        "Result": "exit-code", "InvocationID": iid, "ExecMainCode": "1", "ExecMainStatus": "1",
        "MainPID": "0", "ControlPID": "0", "ControlGroup": "", "Job": "",
    }
    ops["drained"](unit, failed)
    for other in ("horizon-229-98994104-bank98989414-disk-protective-v1.service",
                  "epoch229-98994104-bank98989414-disk-terminal-v1.service"):
        ops["drained"](other)
    timer = "horizon-229-98994104-bank98989414-disk-protective-v1.timer"
    assert ops["props"](timer, "ActiveState,Job") == {"ActiveState": "inactive", "Job": ""}
    ops["drained"](unit, failed)


def require_turnover(ops, quote):
    bind, ref = ops["bound"], ops["reference"]
    spec = quote["focused_229_quote"]
    incumbent = bind({'path': '/var/lib/jetstreamer/horizon264-114149276-retained-disk-v1/cadence-registration.json', 'sha256': 'df08b2995dca2d41070f1faa90e7b1128806703fecfeb6ffd6e91c800c6af765'})
    incumbent_state = BASE / "horizon264-114149276-retained-disk-v1"
    terminal = bind({"path":str(incumbent_state/"terminal.json"), "sha256":"47e4935523ffa925408dabd876831b3a7027c434d1ca958f57dd017276ebfd26"})
    assert terminal["unit"] == incumbent["unit"] and terminal["invocation_id"] == incumbent["invocation_id"] == "51bc42829c2a405aaee31939f6417dc9"
    assert terminal["launch"] == {'path': '/var/lib/jetstreamer/horizon264-114149276-retained-disk-v1/cadence-registration.json', 'sha256': 'df08b2995dca2d41070f1faa90e7b1128806703fecfeb6ffd6e91c800c6af765'} and terminal["producer_drained"] and terminal["guard_drained"]
    for retired in (incumbent["unit"], "horizon-264-114149276-retained-disk-protective-v1.service"):
        ops["drained"](retired)
    assert ops["props"]("horizon-264-114149276-retained-disk-protective-v1.timer", "ActiveState,Job") == {"ActiveState":"inactive","Job":""}
    failed = bind({'path': '/var/lib/jetstreamer/horizon229-98994104-retained-disk-v1/terminal.json', 'sha256': '285bdd2993da0d48643cde28bd44815500038f2cbc9673f6e9042adbb4a516fa'})
    assert failed["invocation_id"] == "51beb8eb33db4d699cf02812eb2f79c1"
    assert failed["state"] == "failed-needs-repair" and failed["unit"] == "horizon-qualify-229-98994104-retained-disk-v1.service"
    assert failed["producer_drained"] and failed["guard_drained"] and failed["publication_authorized"] is False
    latest = bind({'path': '/var/lib/jetstreamer/horizon229-98994104-bank98989414-disk-v1/terminal.json', 'sha256': '41b539c8bc280657e1ed8286e6c5cb4e43c50fa982da2654c591520708922831'})
    assert latest["state"] == "failed-needs-repair" and latest["private_output"] is None
    assert latest["producer_drained"] and latest["guard_drained"] and not latest["publication_authorized"]
    last_launch = bind(latest["launch"])
    assert latest["launch"] == {'path': '/var/lib/jetstreamer/horizon229-98994104-bank98989414-disk-v1/cadence-registration.json', 'sha256': '0660587026ff84102de350566e72c2ea91766444ab5376324f884a5f3350b6e8'}
    assert latest["invocation_id"] == last_launch["invocation_id"] == "c5853b1f687442e3a5a812c4a9e09010"
    assert latest["unit"] == last_launch["unit"] == "horizon-qualify-229-98994104-bank98989414-disk-v1.service"
    require_fifth_drain(ops, latest)
    source = bind({"path": "/var/lib/jetstreamer/horizon229-99001853-retained-source-build-dec12-v1/output/source-candidate.json", "sha256": "2affaee6e68a9200e3bd6afb1e72f9dc371c0f46226b9e1d3d1f569f04fe3b94"})
    assert source["schema"] == "foundation-229-99001853-retained-source-candidate-v1"
    assert source["publication_authorized"] is source["strict_overlap_verified"] is False
    closed = source["closed_predecessor"]
    assert closed == bind(PROFILE)["closed_predecessor"]
    strict = bind(closed["strict_drain"])
    assert strict["strict_overlap_verified"] is True and strict["publication_authorized"] is False
    assert strict["output"] == closed["strict_output"] and strict["launch"] == closed["strict_launch"]
    assert strict["pid1_success_cursor"]
    assert closed["terminal"] == spec["predecessor_terminal"] == ref(PREDECESSOR)
    assert closed["drain"] == spec["predecessor_poh_drain"] == ref(PREDECESSOR_POH)
    term, full, drain = (bind(closed[k]) for k in ("terminal", "completion", "drain"))
    assert term["invocation_id"] == full["producer_invocation"] == "4e443ceac5174d4c891b2501ceae5f84"
    assert full["verifier_invocation"] == drain["verifier_invocation"] == "108ccdc5787343da9f968ada1337cbb8"
    assert term["unit"] == PREDECESSOR_UNIT and term["state"] == "checkpoint-verified"
    assert term["guard_drained"] and term["producer_drained"] and term["failure"] is None
    assert term["producer"]["Result"] == "success" and term["producer"]["ExecMainStatus"] == "0"
    assert full["terminal"] == closed["terminal"] and drain["completion"] == closed["completion"]
    assert full["full_poh_verified"] and (full["positions"],full["blocks"],full["skipped_slots"]) == (15636,14500,1136)
    assert drain["guarded_producer_closed"] and drain["pid1_success_cursor"]
    assert all(row["publication_authorized"] is False for row in (source, term, full, drain))
    assert term["private_output"]["terminal_checkpoint"] == source["overlap"]["checkpoint"]
    for k in ("archive", "manifest"):
        row=closed[k]
        assert row == full[k] == term["private_output"][k]
        path=Path(row["path"])
        meta=path.lstat()
        assert path.resolve()==path and stat.S_ISREG(meta.st_mode)
        assert (meta.st_uid,meta.st_gid,meta.st_mode&0o7777,meta.st_nlink)==(1000,1000,0o600,1)
        assert row["identity"]==dict(device=meta.st_dev,inode=meta.st_ino,bytes=meta.st_size,mtime_ns=meta.st_mtime_ns,ctime_ns=meta.st_ctime_ns)
    for unit in (PREDECESSOR_UNIT, "epoch229-98994104-bank98989675-disk-terminal-v1.service",
                 "qa-foundation-229-98994104-bank98989675-private-verification-v1.service",
                 "foundation-229-98994104-bank98989675-strict-prefix-v1.service"):
        ops["drained"](unit)
    # The prior timer's post-exit check failed after the successful producer exited.
    # Preserve that invocation exactly and also require physical cgroup absence.
    expected = closed["postexit_guard_failure"]
    assert expected == {'ActiveState': 'failed', 'ControlGroup': '', 'ControlPID': '0', 'ExecMainCode': '1', 'ExecMainExitTimestampMonotonic': '242995553609', 'ExecMainPID': '4133926', 'ExecMainStartTimestampMonotonic': '242995528762', 'ExecMainStatus': '1', 'Id': 'horizon-229-98994104-bank98989675-disk-protective-v1.service', 'InvocationID': '81a804f0c5854ecbb4b735f7aaf5f8d0', 'Job': '', 'LoadState': 'loaded', 'MainPID': '0', 'NRestarts': '0', 'Restart': 'no', 'Result': 'exit-code', 'SubState': 'failed'}
    assert term["guard"] == expected
    ops["drained"](PREDECESSOR_GUARD+".service", expected)
    assert ops["props"](PREDECESSOR_GUARD+".timer","ActiveState,Job")=={"ActiveState":"inactive","Job":""}
    return closed["terminal"], closed["drain"]

def worker_start_ticks(proc):
    return int((proc / "stat").read_text().rsplit(") ", 1)[1].split()[19])


def checked_worker_identity(proc, expected_sha):
    # Guard workers are (PID, VMA count). Bind PID reuse independently using
    # stable process start ticks around the cgroup and executable observation.
    before = worker_start_ticks(proc)
    assert before > 0
    executable = proc / "exe"
    assert executable.readlink().name == "historical-worker"
    assert (proc / "cgroup").read_text().strip() == f"0::/system.slice/{UNIT}"
    with executable.open("rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == expected_sha
    assert worker_start_ticks(proc) == before
    assert (proc / "cgroup").read_text().strip() == f"0::/system.slice/{UNIT}"
    return before


def trusted_collector(ops, release):
    COLLECTOR = Path(release["retained229_99001853_v5"]["collector"]["path"])
    image = ops["reference"](COLLECTOR)
    assert image["sha256"] == release["retained229_99001853_v5"]["collector"]["sha256"]
    assert COLLECTOR.lstat().st_nlink == 1
    for directory in COLLECTOR.parents:
        metadata = directory.lstat()
        assert stat.S_ISDIR(metadata.st_mode) and metadata.st_uid == 0 and not metadata.st_mode & 0o022
    return image

def require_startup_scope():
    group = f"/system.slice/{STARTUP_SCOPE}"
    assert Path("/proc/self/cgroup").read_text().strip() == f"0::{group}"
    controls = Path("/sys/fs/cgroup") / group.lstrip("/")
    assert (controls / "memory.max").read_text().strip() == str(512 << 20)
    assert (controls / "memory.swap.max").read_text().strip() == "0"


VERIFY = BASE/"horizon229-99001853-retained-private-verification-v5"
DISPATCH = "foundation-229-99001853-retained-verification-dispatch-v5.service"
COLLECT = "foundation-229-99001853-retained-verification-collect-v5.service"
VERIFIER = "qa-foundation-229-99001853-retained-private-verification-v5.service"
STRICT = "foundation-229-99001853-retained-strict-prefix-v5.service"
VISIBLE = ROOT.with_name("qualification-229-99001853-retained-disk-v1")
TRACE = ROOT.with_name("qualification-229-99001853-retained-evidence-v5")
REHEARSAL = BASE/"horizon229-99001853-parent-rehearsal-dec13-v5"
PARENT = dict(path=str(REHEARSAL/"verified-drain.json"),
              sha256="72fe87e62f71f024260a3975f8c1a6c4b2a484ff7b8848cd58563751671aa2d9")
RELEASE_SCHEMA = "foundation-epoch229-99001853-retained-dispatch-release-v5"
KIND = "epoch229-private-99001853-postincident-disk-window"
SEALER_SHA = "2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853"
RUNTIME_FILES = ("fit.json","focused-admission.json","admission.json","scope.json","observer",
                 "bootstrap-proof","guard-receipts","guard-alias","startup","tokens","guard-plan.json",
                 "guard-admission.json","initial-guard.json","initial-alias.json","ready-attested.json",
                 "attempt-attested.json","startup-release.json","guard-release-fit.json","pre-guard-held-fit.json",
                 "cadence-registration.json","producer-binding.json","terminal-watcher.json",
                 "terminal.json","failed-startup.json","strict-launch.json","strict-output.json")


def exact_file(path,ref,mode=0o444):
    path=Path(path)
    assert path.resolve(strict=True)==path and str(path)==ref["path"]
    def identity():
        s=path.lstat()
        assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and 0<s.st_size<=32<<20
        assert (s.st_uid,s.st_gid,stat.S_IMODE(s.st_mode))==(0,0,mode)
        return (s.st_ino,s.st_dev,s.st_mtime_ns,s.st_ctime_ns,s.st_size)
    meta=identity()
    raw=path.read_bytes()
    assert reference(path,raw)==ref and identity()==meta
    return raw


def sealed_members(directory,ref):
    assert ref["path"]==str(directory/"deployment-seal-receipt.json")
    raw=exact_file(ref["path"],ref)
    seal=json.loads(raw)
    assert seal["schema"]=="jetstreamer-sealed-deployment-receipt-v1"
    assert seal["destination"]==str(directory) and seal["sealer_sha256"]==SEALER_SHA
    assert all(seal[k] is False for k in ("replay_launch_authorized","publication_authorized",
                                         "r2_mutations","remote_mutations"))
    members={}
    for row in seal["members"]:
        key=row["name"]
        assert key and key not in members and Path(key).name==key and row["mode"]=="0444"
        member=dict(path=str(directory/key),sha256=row["sha256"])
        assert len(exact_file(directory/key,member))==row["bytes"]
        members[key]=member
    return members


def prior(C,I):
    """Recheck physical closure of every preceding startup without modifying old evidence."""
    d=I["read"](PARENT)
    assert d["prior"]==C["V4_DRAIN"]
    files=sealed_members(REHEARSAL,d["seal"])
    assert files["request.json"]==d["request"]
    request=I["read"](d["request"])
    assert {k:v["sha256"] for k,v in files.items() if k!="request.json"}==request["operator_hashes"]
    q=runpy.run_path(str(REHEARSAL/"qualify.py"))
    assert q["E"]["verify"](d)==d and q["old_units"]()==d["failed_units_before_after"]
    old,_,op=q["A"]["previous"](I["read"])
    q["prior_drained"](old,op)
    assert q["closed"](d["unit"],d["owner"]["InvocationID"])==d["pid1_success_cursor"]
    assert q["closed"](C["GUARD"],d["guard_invocation"])==d["guard_success_cursor"]
    for key in ("retained_root","retained_trace"):
        assert I["namespace"](d[key]["path"])==d[key]["identity"]
    assert C["old_host"]()==d["old_host"]==old["old_host"]
    I["absent_units"]([C["CONTROLLER"]])
    assert I["props"](q["TIMER"],["ActiveState","Job"])==dict(ActiveState="inactive",Job="")
    return d


def handler_props(name):
    assert name in (DISPATCH,COLLECT)
    return ["Id","ActiveState","LoadState","MainPID","ControlPID","Job","NeedDaemonReload","FragmentPath",
            "ExecStart","DropInPaths","MemoryMax","MemorySwapMax","AllowedCPUs","Restart","Type","PrivateNetwork"]


def validate_handler(row,name,scope):
    assert name in (DISPATCH,COLLECT)
    assert scope["path"]==str(VERIFY/"dispatch-scope.json") and re.fullmatch("[0-9a-f]{64}",scope["sha256"])
    assert set(row)==set(handler_props(name))
    action="dispatch "+scope["sha256"] if name==DISPATCH else "collect"
    expected=f"argv[]=/usr/bin/python3 -IB {VERIFY}/verify-private.py {action} ;"
    assert row["ExecStart"].count("argv[]=")==1 and expected in row["ExecStart"]
    assert {k:v for k,v in row.items() if k not in ("ExecStart","FragmentPath")}==dict(
        Id=name,LoadState="loaded",ActiveState="inactive",MainPID="0",ControlPID="0",Job="",NeedDaemonReload="no",
        DropInPaths="",MemoryMax=str(1<<30),MemorySwapMax="0",AllowedCPUs="7",Restart="no",Type="exec",PrivateNetwork="yes")


def installed_unit(I,name,scope,expected):
    source=VERIFY/name
    link=Path("/run/systemd/system")/name
    assert link.is_symlink() and link.lstat().st_uid==0 and link.readlink()==source
    assert source.resolve(strict=True)==source and link.resolve(strict=True)==source
    assert expected==I["ref"](source)
    row=I["props"](name,handler_props(name))
    validate_handler(row,name,scope)
    assert Path(row["FragmentPath"]).resolve(strict=True)==source and I["closed"](name)
    return row


def unit_installation(I,ref):
    assert ref["path"]==str(STATE/"verification-installation.json")
    record=I["read"](ref)
    assert record["schema"]=="foundation-229-v5-private-verification-installation"
    assert record["publication_authorized"] is record["admission_issued"] is False
    for name in (DISPATCH,COLLECT):
        assert installed_unit(I,name,record["scope"],record["unit_files"][name])==record["managers"][name]
    assert record["release"]==I["ref"](STATE/"release.json")
    assert record["verification_release"]==I["ref"](VERIFY/"verification-release.json")
    assert record["scope"]==I["ref"](VERIFY/"dispatch-scope.json")
    return record


def vacant(C,I):
    assert C["HOST"]==ROOT and C["TRACE"]==TRACE and C["VISIBLE"]==VISIBLE
    assert C["UNITS"][C["PRODUCTION"]]==UNIT and C["GUARDS"][C["PRODUCTION"]]==GUARD+".service"
    I["absent_units"](sorted(set(C["OTHER_UNITS"])-{DISPATCH,COLLECT}))
    assert not any(os.path.lexists(v) for v in (ROOT,TRACE,*(STATE/k for k in RUNTIME_FILES)))
    assert not any(os.path.lexists(VERIFY/k) for k in
                   ("launch.json","admission.json","completion.json","verified-drain.json"))
    for path in (VISIBLE,VISIBLE/"ledger/compact-indexes",*(VISIBLE/v for v in C["M"]["DESTINATIONS"])):
        assert path.resolve(strict=True)==path


def standing(ops,digest):
    assert re.fullmatch("[0-9a-f]{64}",digest) and Path(__file__)==OPERATOR/"startup.py"
    release_ref=dict(path=str(STATE/"release.json"),sha256=digest)
    release=json.loads(exact_file(STATE/"release.json",release_ref,0o400))
    operator_release(release)
    assert release["schema"]==RELEASE_SCHEMA and release["publication_authorized"] is release["admission_issued"] is False
    assert release["boot_id"]==Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    members=sealed_members(STATE,release["runtime_seal"])
    assert members["profile.json"]==PROFILE and members["preflight.json"]==PREFLIGHT
    profile,proof=map(ops["bound"],(PROFILE,PREFLIGHT))
    enrolled=release["retained229_99001853_v5"]
    assert enrolled["launcher"]==members["launch.py"] and enrolled["actor"]==members["actor.py"]
    assert enrolled["profile"]==PROFILE and enrolled["preflight"]==PREFLIGHT==ops["reference"](STATE/"preflight.json")
    assert proof["profile"]==PROFILE and proof["parent_rehearsal"]==profile["parent_rehearsal"]==PARENT
    assert proof["actor_hashes"]==profile["actor_hashes"]=={n:members[n]["sha256"] for n in proof["actor_hashes"]}
    L=runpy.run_path(str(STATE/"lifecycle.py"))
    C=L["C"]
    H,I=C["H"],C["I"]
    assert C["BOOT"]==release["boot_id"] and L["PHASE"]==C["PRODUCTION"]
    assert members["peer231.py"]==release["peer231"] and members["peer227.py"]==release["peer227"]
    assert members["history.json"]["sha256"]==H["PIN_SHA"]
    assert set(profile["actor_hashes"])==set(C["ACTOR_FILES"])
    new_layout=C["layout"](H["validate"](),C["PRODUCTION"])
    assert new_layout["argv"]==profile["argv"] and new_layout["environment"]==profile["environment"]
    assert C["bindings"](new_layout)==profile["readonly_bindings"] and profile["unit"]==UNIT
    assert profile["run_root"]==str(ROOT) and profile["compiled_run_root"]==str(VISIBLE)
    assert profile["guard_unit"]==GUARD and profile["terminal_unit"]==TERMINAL
    assert proof["policy"]==C["policy"](C["PRODUCTION"]) and proof["replay_admitted"] is False
    assert C["RAM"]==profile["total_candidate_hard_memory_bytes"] and C["DISK"]==profile["placement_home_bytes"]
    assert C["TREE"]==profile["disk_bytes_whole_tree"] and C["parent_evidence"](I["read"](PARENT),profile["actor_hashes"])
    C["held"](profile)
    vacant(C,I)
    assert prior(C,I)["actor_hashes"]==profile["actor_hashes"]
    require_turnover(ops,{"focused_229_quote":profile})
    installation=unit_installation(I,I["ref"](STATE/"verification-installation.json"))
    units=sealed_members(VERIFY,installation["verification_seal"])
    assert units["verify-private.py"]==installation["actor"]
    assert units["source_gate.py"]==release["gate"] and units["source_cache.py"]==release["source_cache"]
    V=runpy.run_path(str(VERIFY/"verify-private.py"))
    verification=V["verification_release"](preflight=True)
    assert verification["producer_release"]==release_ref and verification["actor"]==units["verify-private.py"]
    assert V["verification_roster"](verification,verification["actor"])==release["roster"]
    assert V["plan"](preflight=True)["compiled_paths"]>0
    assert trusted_collector(ops,release)==enrolled["collector"]
    peer=runpy.run_path(str(OPERATOR/"placement.py"))
    assert peer["validate_source"](I,V,release,verification,installation)
    return L,release_ref,release,profile,peer,installation

def attest_actor(L,s,m,ready):
    C,I,M=L["C"],L["I"],L["M"]
    proc=Path("/proc")/str(ready["pid"])
    assert L["owner"]()==m and ready["ticks"]==worker_start_ticks(proc)
    assert I["namespace"](proc/"ns/mnt")==ready["namespace"]
    assert I["namespace"](proc/"ns/net")==s["host_network_namespace"]==ready["network_namespace"]
    assert C["actor_view"](s,proc)==ready["view"]
    assert ready["dropped"] is True and ready["private_network"] is False
    assert (proc/"cgroup").read_text().strip()=="0::/system.slice/"+UNIT
    M["assert_dropped_credentials"](M["parse_status"]((proc/"status").read_text()))
    assert I["namespace"](proc/"exe")==I["namespace"](s["profile"]["node"]["path"])
    assert (proc/"cmdline").read_bytes()==b"".join(os.fsencode(x)+b"\0" for x in s["argv"])
    assert worker_start_ticks(proc)==ready["ticks"] and L["owner"]()==m


def worker_path(target):
    """Translate only the private, freshly created bound worker under this replay scratch."""
    assert target.is_absolute() and ".." not in target.parts
    base,=[p for p in (ROOT,VISIBLE) if target.is_relative_to(p/"scratch")]
    relative=target.relative_to(base)
    assert re.fullmatch(r"scratch/\.historical-runtime/jetstreamer-historical-parent-[A-Za-z0-9]{6}/bound-worker/historical-worker",str(relative))
    return relative


def copied_worker(L,s,ready,pid):
    I,M=L["I"],L["M"]
    proc=Path("/proc")/str(pid)
    source=s["profile"]["worker_binding"]
    expected=s["profile"]["worker"]["sha256"]
    before=checked_worker_identity(proc,expected)
    status=M["parse_status"]((proc/"status").read_text())
    M["assert_dropped_credentials"](status)
    assert int(status["PPid"])==ready["pid"] and I["namespace"](proc/"ns/mnt")==ready["namespace"]
    relative=worker_path((proc/"exe").readlink())
    meta=I["identity"](ROOT/relative)
    assert meta["uid"]==meta["gid"]==1000
    assert meta["mode"]==source["mode"]&~0o222 and meta["size"]==source["size"]
    key=dict(device=meta["device"],inode=meta["inode"])
    assert key==I["namespace"](proc/"exe")==I["namespace"](proc/"root"/VISIBLE.relative_to("/")/relative)
    assert key["device"]==source["device"] and key["inode"]!=source["inode"]
    allocated=(proc/"exe").stat().st_blocks*512
    assert allocated>0 and checked_worker_identity(proc,expected)==before
    assert I["identity"](ROOT/relative)==meta
    return dict(pid=pid,parent_pid=ready["pid"],start_ticks=before,identity=meta,
                namespace=ready["namespace"],sha256=expected,allocated_bytes=allocated,relative_path=str(relative))


def completed_sample(I,path,meta,raw):
    """Freeze only this newly produced, PID 1-confirmed first worker sample."""
    assert path.parent==STATE/"guard-receipts"
    assert re.fullmatch("sample-[0-9a-f]{32}[.]json",path.name)
    assert meta["uid"]==meta["gid"]==0 and meta["mode"]==0o600
    assert meta["size"]==len(raw)<=1<<20 and I["identity"](path)==meta
    ref=reference(path,raw)
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        info=os.fstat(fd)
        assert stat.S_ISREG(info.st_mode) and info.st_nlink==1
        assert (info.st_dev,info.st_ino,info.st_uid,info.st_gid,stat.S_IMODE(info.st_mode),info.st_size)==(
            meta["device"],meta["inode"],0,0,0o600,len(raw))
        assert os.pread(fd,len(raw)+1,0)==raw and I["identity"](path)==meta
        os.fchmod(fd,0o400)
        os.fsync(fd)
        after=I["identity"](path)
        assert after==dict(meta,mode=0o400,ctime_ns=after["ctime_ns"])
        assert I["ref"](path)==ref and I["read"](ref)==json.loads(raw)
        return ref
    finally:
        os.close(fd)


def worker_guard(L,s,ready,owner,guard,timer):
    I,C=L["I"],L["C"]
    assert L["owner"]()==owner and L["timer_active"](s["phase"])==timer
    if not I["closed"](GUARD+".service"):
        return None
    for path in sorted((STATE/"guard-receipts").glob("sample-*.json"),
                       key=lambda p:p.name):
        if str(path)==guard["initial_sample"]["path"]:
            continue
        meta=I["identity"](path)
        assert meta["uid"]==meta["gid"]==0 and 0<meta["size"]<=1<<20 and meta["mode"]==0o600
        raw=path.read_bytes()
        event=json.loads(raw)
        iid=C["exact"](event["guard_invocation_id"],32)
        assert path.name=="sample-"+iid+".json" and iid!=guard["guard_invocation"]
        assert path==STATE/"guard-receipts"/path.name and meta==I["identity"](path)
        assert event["producer_invocation_id"]==owner["InvocationID"]
        assert event["trip_reason"] is event["worker_observation_error"] is None
        if not event["workers"] or time.time()-event["recorded_unix_seconds"]>14:
            continue
        (pid,_),=event["workers"]
        assert type(pid) is int and pid>1
        g=GUARD+".service"
        cursor=I["success"](g,iid,C["BOOT"])["__CURSOR"]
        alias=I["ref"](STATE/"guard-alias"/(iid+".json"))
        a=I["read"](alias)
        assert a["invocation"]==iid and a["unit"]==g and a["plan"]==guard["plan"]
        assert a["scope_sha256"]==ready["scope_sha256"]
        assert C["mount_view"]([a["view"]["root"]],s["host_identity"],"guard")==a["view"]
        assert a["namespace"] not in (ready["namespace"],s["host_mount_namespace"])
        worker=copied_worker(L,s,ready,pid)
        C["guard_sample"](event,s,owner,guard["plan"],worker)
        attest_actor(L,s,owner,ready)
        assert I["ref"](path)==reference(path,raw) and I["identity"](path)==meta
        assert 0<=time.time()-event["recorded_unix_seconds"]<=14
        assert L["timer_active"](s["phase"])==timer
        frozen=completed_sample(I,path,meta,raw)
        return dict(sample=frozen,alias=alias,worker=worker,guard_invocation=iid,
                    guard_success_cursor=cursor,timer=timer)
    return None


def startup_fields(C,s,scope,owner,ready_ref,ready,attempt_ref,attempt,guard,token,published,timer,load):
    assert C["authorize"](s,C["PRODUCTION"],load) and load(scope)==s
    assert C["token_ref"](scope,STATE/"scope.json") and scope["sha256"]==ready["scope_sha256"]
    assert owner["Id"]==UNIT and owner["InvocationID"]==ready["invocation"]
    assert int(owner["MainPID"])==ready["pid"] and ready["ticks"]>0
    assert ready["private_network"] is False and ready["dropped"] is True
    assert ready["network_namespace"]==s["host_network_namespace"] and ready["namespace"]!=s["host_mount_namespace"]
    assert s["phase"]==C["PRODUCTION"] and s["runtime_profile"]==PROFILE and s["parent_rehearsal"]==PARENT
    assert s["profile"]["argv"]==s["argv"] and C["REJECT"] not in s["argv"]
    assert load(C["token_ref"](ready_ref,STATE/"ready-attested.json"))==ready
    assert load(C["token_ref"](attempt_ref,STATE/"attempt-attested.json"))==attempt
    assert load(C["token_ref"](guard["release"],STATE/"guard-admission.json"))==token
    deadline=C["validate_release"](s,scope["sha256"],ready,token,load)
    assert attempt==dict(release=guard["release"],scope_sha256=scope["sha256"],invocation=ready["invocation"],
        pid=ready["pid"],ticks=ready["ticks"],namespace=ready["namespace"],node=s["profile"]["node"],
        argv=s["argv"],recorded_usec=attempt["recorded_usec"],deadline_usec=deadline)
    assert token["clock"]["observed_usec"]<=attempt["recorded_usec"]<deadline-5_000_000
    assert token["guard_success_cursor"]==guard["guard_success_cursor"]
    assert guard["plan"]==token["plan"] and token["timer"]==timer
    iid=owner["InvocationID"]
    assert published["sha256"]==guard["initial_sample"]["sha256"]==token["sample"]["sha256"]
    assert published["path"]==str(STATE/"startup"/iid/"guard-sample.json")
    gid=guard["guard_invocation"]
    assert guard["initial_sample"]["path"]==str(STATE/"guard-receipts"/("sample-"+gid+".json"))
    assert guard["alias"]==C["at"](STATE/"guard-alias"/(gid+".json"),token["alias"]["sha256"])
    assert load(published)==load(token["sample"]) and load(token["alias"])==load(guard["alias"])
    assert load(published)["guard_invocation_id"]==load(guard["alias"])["invocation"]==gid
    scratch=s["directories"]["scratch"]
    assert scratch["device"]==s["host_identity"]["device"]==66305
    clock=dict(timer_invocation=timer["InvocationID"],observed_monotonic_usec=token["clock"]["observed_usec"],
               next_elapse_monotonic_usec=deadline)
    return dict(schema="foundation-229-guarded-startup-evidence-v5",scope=scope,ready=ready_ref,attempt=attempt_ref,
        alias=guard["alias"],guard_admission=guard["release"],cold_admission=s["admission"],
        guard_plan=guard["plan"],guard_invocation_id=gid,guard_success_cursor=guard["guard_success_cursor"],
        guard_deadline=clock,timer=dict(timer,Triggers=timer["Unit"]),
        published_sample=published,source_sample=guard["initial_sample"],publication_authorized=False,
        producer=dict(unit=UNIT,producer_invocation_id=iid,main_pid=ready["pid"],main_pid_start_ticks=ready["ticks"]),
        disk_layout=dict(mount_namespace_inode=ready["namespace"]["inode"],filesystem="ext4",
            writable={str(ROOT/"scratch"):dict(device=scratch["device"],inode=scratch["inode"])}))


def guard_evidence(L,s,scope,ready_ref,ready,owner,admission,quote_ref,captured):
    C,I=L["C"],L["I"]
    iid=owner["InvocationID"]
    guard=L["arm"](scope,s,ready,owner,captured)
    attempt_ref,attempt=L["received"]("attempt",10)
    timer=captured["timer"]
    assert I["props"](timer["Id"],["Triggers"])==dict(Triggers=GUARD+".service")
    assert L["timer_active"](s["phase"])==timer
    for folder in ("startup","tokens"):
        I["mkdir"](STATE/folder)
        I["mkdir"](STATE/folder/iid)
    initial=I["read"](guard["release"])
    sample=Path(initial["sample"]["path"])
    published=I["save"](STATE/"startup"/iid/"guard-sample.json",sample.read_bytes(),0o400,0)
    row=startup_fields(C,s,scope,owner,ready_ref,ready,attempt_ref,attempt,guard,initial,published,timer,I["read"])
    evidence=C["record"](STATE/"startup-release.json",row,0o400)
    token=C["record"](STATE/"tokens"/iid/"guard-admission.json",
        dict(guard_deadline=row["guard_deadline"],unit=UNIT,invocation_id=iid,guard_plan=guard["plan"],
             admission=admission,guard_timer_invocation=timer["InvocationID"]),0o400)
    release=C["record"](STATE/"guard-release-fit.json",
        dict(schema="foundation-epoch229-99001853-disk-guard-release-fit-v1",roster=quote_ref,
             guard_plan=guard["plan"],startup_release=evidence,invocation_id=iid,publication_authorized=False),0o400)
    proof=I["until"](lambda:worker_guard(L,s,ready,owner,guard,timer),FIRST_WORKER_TIMEOUT)
    return guard,token,release,proof


def registration(s,scope,profile,ready,guard,token,admission,accepted,proof,runner):
    iid,pid=ready["invocation"],ready["pid"]
    assert runner==dict(ActiveState="active",SubState="running",InvocationID=iid,MainPID=str(pid),
                        NRestarts="0",LoadState="loaded",Result="success")
    assert profile["unit"]==UNIT and s["runtime_profile"]==PROFILE and profile["run_root"]==str(ROOT)
    assert proof["worker"]["parent_pid"]==pid and proof["worker"]["namespace"]==ready["namespace"]
    assert proof["worker"]["sha256"]==profile["worker"]["sha256"] and proof["worker"]["pid"]!=pid
    assert proof["guard_invocation"]!=guard["guard_invocation"] and proof["guard_success_cursor"]
    assert proof["sample"]["path"]==str(STATE/"guard-receipts"/("sample-"+proof["guard_invocation"]+".json"))
    assert token["path"]==str(STATE/"tokens"/iid/"guard-admission.json")
    assert accepted["path"]==str(STATE/"guard-release-fit.json")
    return dict(schema="jetstreamer-historical-performance-launch-receipt-v1",kind=KIND,epoch=229,unit=UNIT,
        run_root=str(ROOT),invocation_id=iid,main_pid=pid,process_start_ticks=ready["ticks"],bootstrap_slot=98_978_468,
        first_replay_slot=98_978_469,target_slot=99_001_853,terminal_slot=99_001_853,launched=True,
        entry_replay_requested=True,canonical_epoch_publication_authorized=False,publication_authorized=False,
        node_path=profile["node"]["path"],worker=profile["worker"],profile=PROFILE,release=s["release"],
        bootstrap_custody=profile["bootstrap_custody"],admission=admission,runner_plan=scope,launch_token=token,
        guard_plan=guard["plan"],active_guard=proof["sample"],guard_release_fit=accepted,
        evidence=dict(units=[dict(unit=UNIT,invocation_id=iid,main_pid=pid,load_state=runner["LoadState"],
                         active_state=runner["ActiveState"],sub_state=runner["SubState"],restarts=0,result=runner["Result"])],
                      first_guarded_worker=proof),remote_mutations=False,r2_mutations=False)

def stop_exact(I,unit,iid):
    assert unit in (UNIT,TERMINAL) and re.fullmatch("[a-f0-9]{32}",iid)
    if not I["closed"](unit):
        assert I["props"](unit,["InvocationID"])==dict(InvocationID=iid)
        I["run"]("systemctl","stop",unit,timeout=30)
    I["until"](lambda:I["closed"](unit),20)


def startup_failure(L,captured,error):
    I,C=L["I"],L["C"]
    # A partial start can be stopped only when the controller captured its
    # exact PID 1 identity. Preserve the timer until physical closure.
    failure=dict(reason=repr(error),captured=captured.copy(),publication_authorized=False)
    try:
        if "watcher" in captured:
            stop_exact(I,TERMINAL,captured["watcher"])
        if "invocation" in captured:
            assert captured["unit"]==UNIT
            stop_exact(I,UNIT,captured["invocation"])
        assert I["closed"](UNIT)
        failure["producer_drained"]=True
        if "timer" in captured:
            timer=captured["timer"]
            assert L["timer_active"](C["PRODUCTION"])==timer
            I["run"]("systemctl","stop",timer["Id"],timeout=20)
            I["until"](lambda:I["closed"](GUARD+".service"),20)
        assert I["props"](GUARD+".timer",["ActiveState","Job"])==dict(ActiveState="inactive",Job="")
        assert I["closed"](GUARD+".service")
        failure["guard_drained"]=True
        for name in ("producer-binding.json","cadence-registration.json"):
            path=STATE/name
            if path.exists():
                ref=I["ref"](path)
                row=I["read"](ref)
                field="producer_invocation" if name=="producer-binding.json" else "invocation_id"
                assert row[field]==captured["invocation"]
                dest=STATE/("failed-"+name)
                C["noreplace"](path,dest)
                assert I["ref"](dest)["sha256"]==ref["sha256"]
                failure[name]=I["ref"](dest)
    except BaseException as closure_failure:
        failure["closure_error"]=repr(closure_failure)
        raise
    finally:
        C["record"](STATE/"failed-startup.json",failure,0o400)


def watcher(I,collector,registration,captured):
    I["run"]("systemd-run","--quiet","--unit="+TERMINAL,"--property=Type=exec",
        "--property=AllowedCPUs=7","--property=CPUAffinity=7","--property=MemoryMax=2G",
        "--property=MemorySwapMax=0","--property=RuntimeMaxSec=14640","--property=NoNewPrivileges=yes",
        "--property=KillMode=control-group","--property=TimeoutStopSec=10","--property=Restart=no",
        "--property=UMask=0077","--property=OnSuccess="+DISPATCH,
        "--",collector["path"],MONITOR,registration["sha256"],timeout=15)
    manager=I["props"](TERMINAL,["ActiveState","InvocationID","MainPID","AllowedCPUs","MemoryMax","MemorySwapMax",
                              "ControlGroup","OnSuccess","SubState","Id","NRestarts","Restart"])
    iid=manager["InvocationID"]
    assert re.fullmatch("[a-f0-9]{32}",iid) and int(manager["MainPID"])>1
    captured["watcher"]=iid
    assert manager==dict(Id=TERMINAL,ActiveState="active",SubState="running",InvocationID=iid,
        MainPID=manager["MainPID"],AllowedCPUs="7",MemoryMax=str(2<<30),MemorySwapMax="0",
        ControlGroup="/system.slice/"+TERMINAL,OnSuccess=DISPATCH,NRestarts="0",Restart="no")
    return dict(schema="foundation-epoch229-hourly-terminal-watcher-v1",unit=TERMINAL,registration=registration,
                artifact=collector,watcher=manager,publication_authorized=False)


def launch(session,quote_ref,quote,fit,network,host,ops,V,project):
    L,release_ref,release,profile,peer,installation=session
    C,I,H=L["C"],L["I"],L["H"]
    floor=protected_floor(quote,profile)
    phase=C["PRODUCTION"]
    assert L["PHASE"]==phase and I["read"](release_ref)==release
    assert os.sched_getaffinity(0)==C["CPUS"]
    collector=release["retained229_99001853_v5"]["collector"]
    original=H["validate"]()
    assert I["namespace"]("/proc/self/ns/mnt")==host and I["namespace"]("/proc/self/ns/net")==network
    assert unit_installation(I,I["ref"](STATE/"verification-installation.json"))==installation
    vacant(C,I)
    peer["fresh"](quote,fit)
    fit_ref=C["record"](STATE/"fit.json",dict(schema="foundation-229-99001853-v5-full-fit",
        binding=release_ref,report=quote["completion"],roster=quote_ref,fit=fit,recorded_ns=time.time_ns(),
        installation=I["ref"](STATE/"verification-installation.json"),minimum_free_bytes=floor,
        policy=C["policy"](phase),publication_authorized=False),0o400)
    admission=C["record"](STATE/"focused-admission.json",dict(schema="foundation-epoch229-focused-admission-v1",
        epoch=229,profile=PROFILE,preflight=PREFLIGHT,bootstrap_custody=profile["bootstrap_custody"],roster=quote_ref,
        first_slot=98_978_469,first_recorded_slot=98_978_469,last_slot=99_001_853,minimum_free_bytes=floor,
        bootstrap_bank_witness=profile["bootstrap_bank_witness"],predecessor_terminal=profile["predecessor_terminal"],
        fit=fit,admitted=True,publication_authorized=False),0o400)
    captured={}
    try:
        s,scope=L["assemble"](phase,original,profile["actor_hashes"],H["BOOT"],host,network,floor,fit_ref,
            L["skeleton"](),C["record"],I["read"],time.time_ns(),profile=PROFILE,release=release_ref,proof=PARENT)
        assert I["read"](scope)==s and I["ref"](STATE/"profile.json")==PROFILE
        peer["fresh"](quote,fit)
        owner,ready_ref,ready=L["start"](scope,s,captured)
        held=peer["held"](I,ops,V,quote,profile,fit,owner,project)
        assert L["owner"]()==owner and I["read"](scope)==s
        C["record"](STATE/"pre-guard-held-fit.json",dict(check=held,roster=quote_ref,scope=scope),0o400)
        peer["fresh"](quote,fit)
        guard,token,accepted,proof=guard_evidence(L,s,scope,ready_ref,ready,owner,admission,quote_ref,captured)
        manager=I["props"](UNIT,["ActiveState","SubState","InvocationID","MainPID","NRestarts","LoadState","Result"])
        row=registration(s,scope,profile,ready,guard,token,admission,accepted,proof,manager)
        assert L["owner"]()==owner and L["timer_active"](phase)==captured["timer"]
        assert I["read"](PARENT)["old_host"]==C["old_host"]()
        ref=C["record"](STATE/"cadence-registration.json",row,0o400)
        binding=C["record"](STATE/"producer-binding.json",
            dict(schema="foundation-229-v5-verification-producer-binding",registration=ref,producer_invocation=ready["invocation"],
                 verification_release=installation["verification_release"],publication_authorized=False),0o400)
        assert C["exact"](binding["sha256"])
        terminal=watcher(I,collector,ref,captured)
        watcher_ref=C["record"](STATE/"terminal-watcher.json",terminal,0o400)
    except BaseException as error:
        startup_failure(L,captured,error)
        raise
    return dict(launch=ref,watcher=watcher_ref,producer_binding=binding,first_live_guard=proof["sample"],
                release=release_ref,verification_admitted=False,strict_verified=False,publication_authorized=False)


def main():
    assert os.geteuid()==0 and sys.flags.isolated and sys.dont_write_bytecode
    assert len(sys.argv)==3 and sys.argv[1] in ("check","quote","launch")
    os.umask(0o077)
    op,digest=sys.argv[1:]
    if op!="check":
        require_startup_scope()
        assert os.sched_getaffinity(0)==set(range(128))
    ops=common()
    session=standing(ops,digest)
    L,release_ref,release,profile,peer,installation=session
    C,I=L["C"],L["I"]
    if op=="check":
        print(json.dumps(dict(release=release_ref,profile=PROFILE,preflight=PREFLIGHT,installation=installation["scope"],
             parent_rehearsal=PARENT,retained_inputs=len(profile["readonly_bindings"]),worker_started=False,
             production_admitted=False,publication_authorized=False)))
        return
    pair=peer["current"](I,release)
    host,network=(I["namespace"]("/proc/1/ns/"+kind) for kind in ("mnt","net"))
    assert I["namespace"]("/proc/self/ns/mnt")==host and I["namespace"]("/proc/self/ns/net")==network
    folder=BASE/("horizon262-foundation-roster-229-99001853-v5-ext4-"+str(time.time_ns()))
    quote_ref=peer["quote"](I,release,pair,folder,FLAG)
    assert quote_ref==I["ref"](folder/"roster.json")
    quote=I["read"](quote_ref)
    protected_floor(quote,profile)
    with ops["cycle_lock"]():
        assert I["read"](release_ref)==release and I["ref"](STATE/"profile.json")==PROFILE
        assert I["read"](PARENT)["old_host"]==C["old_host"]()
        assert prior(C,I)["unit"]==C["UNIT"]
        C["held"](profile)
        assert unit_installation(I,I["ref"](STATE/"verification-installation.json"))==installation
        assert peer["current"](I,release)==pair and I["read"](quote_ref)==quote
        vacant(C,I)
        require_turnover(ops,quote)
        closure=[I["no_consumers"](ROOT,TRACE),I["no_consumers"](VISIBLE,C["H"]["OLD_TRACE"])]
        assert os.sched_getaffinity(0)==set(range(128))
        V=runpy.run_path(str(VERIFY/"verify-private.py"))
        project=peer["controller"](I,V,dict(quote,schema="foundation-active-capacity-census-v1"))
        fit=peer["price"](I,ops,V,quote,profile,release,pair,project)
        assert os.sched_getaffinity(0)==set(range(128))
        assert fit["cpus"]==list(range(8)) and fit["siblings"]==list(range(64,72))
        assert fit["ram_bytes"]==C["RAM"] and fit["persistent_bytes"]==C["DISK"]
        assert min(fit["margins"].values())>=0
        fit["prior_closure"]=closure
        peer["fresh"](quote,fit)
        if op=="quote":
            result=dict(quote=quote_ref,release=release_ref,fit=fit,production_admitted=False,publication_authorized=False)
        else:
            os.sched_setaffinity(0,C["CPUS"])
            result=launch(session,quote_ref,quote,fit,network,host,ops,V,project)
    print(json.dumps(result,sort_keys=True))



# This additive entrypoint retains the original issuer and all startup/strict logic.
# The original runtime seal stays intact. Only the selected placement kit changes.
OPERATOR=Path('/var/lib/jetstreamer/horizon229-99001853-operator-after227-dec13-v5b')
_OPERATOR_BINDING=None
_OPERATOR_PROOF=None

def operator_release(release):
    assert _OPERATOR_BINDING is not None and _OPERATOR_PROOF is not None
    return _OPERATOR_BINDING['validate_release'](release,_OPERATOR_PROOF)

def operator_main():
    import sys
    global _OPERATOR_BINDING,_OPERATOR_PROOF
    assert __debug__ and os.geteuid()==0 and sys.flags.isolated and sys.dont_write_bytecode
    assert len(sys.argv)==4
    _OPERATOR_BINDING=runpy.run_path(str(OPERATOR/'binding.py'))
    _OPERATOR_PROOF=_OPERATOR_BINDING['check'](sys.argv[3],Path(__file__))
    sys.argv=sys.argv[:3]
    main()

if __name__=='__main__':operator_main()
