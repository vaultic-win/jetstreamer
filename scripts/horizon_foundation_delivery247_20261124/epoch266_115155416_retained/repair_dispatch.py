"""One dispatch-only recovery for the closed retained epoch 266 replay."""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import stat
import sys
import time

V = Path("/var/lib/jetstreamer")
STATE = V / "horizon266-115155416-retained-private-verification-v1"
REPAIR = V / "horizon266-115155416-retained-verification-dispatch-v2"
RUNTIME = V / "horizon266-115155416-retained-disk-dec12-v1"
DISPATCH = "foundation-266-115155416-retained-verification-dispatch-v2.service"
OLD = DISPATCH.replace("-v2.", "-v1.")
COLLECTION = "foundation-266-115155416-retained-verification-collect-v1.service"
UNIT = "qa-foundation-266-115155416-retained-private-verification-v1.service"
SOURCE = "scripts/horizon_foundation_delivery247_20261124/epoch266_115155416_retained/repair_dispatch.py"
ORIGINAL = SOURCE.replace("repair_dispatch", "verify_private")
MODULE = "tools/singleton211-launch/src/native262/foundation_roster/verification_handoff.rs"
SELECTOR = "native262::foundation_roster::verification_handoff::tests::retained266_dispatch_repair_preserves_worker_and_collect"
FAILED = "bc2d5659ee2b4d9faf051617f7b55358"
PRODUCER_IID = "029ab32f15624c3ebaf9ef61d508ee45"
TERMINAL = "ba81b672bd2e88522c15e887e14a82d6acef7ceebba91ac4cec6acd0392c4e45"
WORKER = "8a8cac003c397be9de44de2489304f1d6926c1b8218b1ad6dc189673951e0b0b"
V1 = {
    "verify-private.py": WORKER,
    "dispatch-scope.json": "2d56365a0d4b58e07717e9ccda9f84c9d8a999d7a9370f0fd91cc5eb4a1e5093",
    "dispatch-" + FAILED + ".json": "f85ca233a5f822f2b6e4b30257ed3fa44193817ca6a8c5d8c127955495e3dac7",
    COLLECTION: "8e711cab866e4dd2f1dda06c86a23318329ea862a646c0b622067db5ca1b7f51",
    OLD: "fb2093feb5efbcda54b0b97754b6ac7ae9981cad059e45e6a18a6b60b8950ab5",
    "installation.json": "0fbaf8cf28a1afa0f39b65a33caab4bd07ac9f2227f1b9348f2ae8b75e3731b6",
    "deployment-seal-receipt.json": "42a1ea7a54873946c6b513253eaf013992bb78e90e6bf29c3e48628a243c7d83",
    "SHA256SUMS": "9bff48a2f4d3d5ce1610a55e946f2258a88f01b20635b0de80117b5ef60e0372",
}
EVIDENCE = 64 << 20


def ref(path, digest):
    return {"path": str(path), "sha256": digest}


def original():
    path = STATE / "verify-private.py"
    info = path.lstat()
    assert stat.S_ISREG(info.st_mode) and path.resolve() == path and info.st_uid == 0
    assert info.st_nlink == 1 and stat.S_IMODE(info.st_mode) == 0o400
    assert hashlib.sha256(path.read_bytes()).hexdigest() == WORKER
    return runpy.run_path(str(path))


def unused(h):
    assert {p.name for p in STATE.iterdir()} == V1.keys(), "reconcile prior verifier evidence"
    for name, digest in V1.items():
        assert h["reference"](STATE / name) == ref(STATE / name, digest)
    assert h["reference"](RUNTIME / "terminal.json") == ref(RUNTIME / "terminal.json", TERMINAL)


def accepted(build, actor, kind):
    assert build["tests_passed"] is True and build["publication_authorized"] is False
    assert build["pid1_success"].startswith("s=") and re.fullmatch("[a-f0-9]{32}", build["invocation_id"])
    assert build["source_hashes"][SOURCE] == actor["sha256"]
    assert build["source_hashes"][ORIGINAL] == WORKER
    exe = {"native": "horizon-native262-foundation-roster", "fleet": "jetstreamer-r2"}[kind]
    assert Path(build["artifact"]["path"]).name == exe
    if kind == "native":
        assert "test " + SELECTOR + " ... ok" in build["additional_exact_tests"][SELECTOR].splitlines()


def qualify(v, h, scope):
    """Rebind both new compiled owners, the original worker and the unchanged collector."""
    actor = scope["actor"]
    assert scope["schema"] == "foundation-epoch266-115155416-dispatch-repair-v2"
    assert scope["publication_authorized"] is False and scope["failed_invocation"] == FAILED
    assert scope["handback_unit"] == DISPATCH and scope["collection_unit"] == COLLECTION
    assert scope["verifier_unit"] == UNIT and scope["verifier_cpus"] == [56, 57]
    assert scope["worker_scope"] == ref(STATE / "dispatch-scope.json", V1["dispatch-scope.json"])
    assert scope["terminal"] == ref(RUNTIME / "terminal.json", TERMINAL)
    failed = h["bound"](ref(STATE / f"dispatch-{FAILED}.json", V1[f"dispatch-{FAILED}.json"]))
    assert failed["closure"]["terminal"] == scope["terminal"] and failed["scope"] == scope["worker_scope"]
    old = h["bound"](scope["worker_scope"])
    assert old["actor"] == failed["actor"] == ref(STATE / "verify-private.py", WORKER)
    assert old["handback_unit"] == OLD and old["collection_unit"] == COLLECTION
    assert old["guarded_replay_profile"] == h["reference"](RUNTIME / "profile.json")
    release = h["bound"](old["roster_release"])
    assert release["boot_id"] == Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    assert old["verification_roster"] == release["native_builds"]["roster"]
    assert release["publication_authorized"] is False and old["publication_authorized"] is False
    git = v["git"]
    tip = git("rev-parse", "origin/account-updates").decode().strip()
    builds = {k: h["bound"](scope[k]) for k in ("native", "fleet")}
    assert builds["native"]["source_revision"] == builds["fleet"]["source_revision"]
    revision = builds["native"]["source_revision"]
    assert re.fullmatch("[a-f0-9]{40}", revision)
    git("merge-base", "--is-ancestor", revision, tip)
    for kind, build in builds.items():
        accepted(build, actor, kind)
        assert build["artifact"] == h["reference"](build["artifact"]["path"])
        for path in (MODULE, SOURCE, ORIGINAL):
            digest = build["source_hashes"][path]
            assert hashlib.sha256(git("show", f"{revision}:{path}")).hexdigest() == digest
            assert hashlib.sha256(git("show", f"{tip}:{path}")).hexdigest() == digest
    assert old["actor_source"] == ORIGINAL and old["producer"] == v["PRODUCER"]
    assert actor["path"] == str(REPAIR / "verify-private.py")
    return builds["native"]["artifact"], old, failed["closure"]


def drained(h):
    h["drained"](UNIT)
    h["drained"](COLLECTION)
    status = h["props"](OLD, "ActiveState,MainPID,ControlPID,ControlGroup,Job,InvocationID,Result,ExecMainStatus")
    assert status == dict(h["EMPTY"], ActiveState="failed", InvocationID=FAILED,
                          Result="exit-code", ExecMainStatus="1")
    h["drained"](OLD, status)
    assert h["props"](COLLECTION, "LoadState,FragmentPath") == dict(
        LoadState="loaded", FragmentPath=str(STATE / COLLECTION))
    assert Path("/run/systemd/system", COLLECTION).resolve(strict=True) == STATE / COLLECTION


@contextmanager
def admission_census(h, roster_bin):
    # The registered roster acquires this same lock for its census. Reconcile
    # invocation-bound ownership again after taking it for the admission.
    folder = V / f"horizon262-foundation-roster-266-dispatch-v2-{time.time_ns()}"
    reply = json.loads(h["run"](roster_bin["path"], str(folder), "--active-census-ready-226", timeout=90))
    assert reply == h["reference"](folder / "roster.json")
    census = h["bound"](reply)
    with h["cycle_lock"]():
        yield reply, census


def dispatch(scope_sha):
    assert os.geteuid() == 0 and os.sched_getaffinity(0) == {63}
    v = original()
    h = v["helper"]()
    actor = h["reference"](Path(__file__))
    scope_file = REPAIR / "dispatch-scope.json"
    scope = h["bound"](ref(scope_file, scope_sha))
    assert scope["actor"] == actor and h["reference"](REPAIR / DISPATCH) == h["bound"](
        h["reference"](REPAIR / "installation.json"))["unit"]
    unused(h)
    roster_bin, old, prior = qualify(v, h, scope)
    owner = h["verify_owner"](DISPATCH, "63", 1 << 30)
    drained(h)
    closed = v["drained_inputs"]()
    assert closed == prior
    assert h["bound"](closed["terminal"])["invocation_id"] == PRODUCER_IID
    dispatch_ref = h["publish"](REPAIR / f"dispatch-{owner['InvocationID']}.json", dict(
        owner=owner, closure=closed, actor=actor, scope=ref(scope_file, scope_sha),
        supersedes=ref(STATE / f"dispatch-{FAILED}.json", V1[f"dispatch-{FAILED}.json"]),
        publication_authorized=False))
    s = v["plan"]()
    assert old["reader"] == s["reader"]
    shared = h["support_tools"]()
    projected_controller, held_receiver_ram = v["projected_controller"], v["held_receiver_ram"]
    PRODUCER, WATCHER, GUARD, ARCHIVE = (v[k] for k in ("PRODUCER", "WATCHER", "GUARD", "ARCHIVE"))
    with admission_census(h, roster_bin) as (reply, census):
        assert v["drained_inputs"]() == closed
        drained(h)
        unused(h)
        assert census["verification_handoffs"][DISPATCH] == dispatch_ref
        owner_snapshot,controller_identity=projected_controller(census)
        owners,guards,extra,disk,ram=shared["live_scope"](owner_snapshot)
        mounts, mount_ram = held_receiver_ram(owners)
        ram += mount_ram
        assert {PRODUCER,WATCHER,UNIT,GUARD+".service"}.isdisjoint(owners)
        cpu={56,57};excluded={56,57,120,121}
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
        assert projected_controller(census)[1]==controller_identity
        assert h["reference"](scope_file) == ref(scope_file, scope_sha)
        assert h["reference"](old["roster_release"]["path"]) == old["roster_release"]
        assert h["verify_owner"](DISPATCH, "63", 1 << 30) == owner
        assert 0 <= time.time() - census["recorded_unix_seconds"] <= 90
        unused(h)
        fit = dict(controller227=controller_identity, ram_custody=mounts, additional_mount_ram_bytes=mount_ram,
                   census=reply, roster_release=old["roster_release"], verification_roster=scope["native"],
                   fleet=scope["fleet"], margins=margins, owners=owners, supplemental=extra, cpus=sorted(cpu),
                   siblings=[120, 121], memory_bytes=5 << 30, evidence_bytes=EVIDENCE)
        a = h["publish"](STATE / "admission.json", dict(
            actor=old["actor"], terminal=closed["terminal"], closure=closed, verifier=s["reader"],
            dispatch=dispatch_ref, scope=scope["worker_scope"], repair_scope=ref(scope_file, scope_sha),
            fit=fit, publication_authorized=False))
        opts=("AllowedCPUs=56-57","CPUAffinity=56-57","MemoryMax=5G","MemorySwapMax=0","TasksMax=48","RuntimeMaxSec=3600",
              "KillMode=control-group","OOMPolicy=kill","ProtectSystem=strict","ProtectHome=read-only","PrivateNetwork=yes","NoNewPrivileges=yes",
              "UMask=0077","LimitFSIZE=24M","Restart=no",f"OnSuccess={COLLECTION}",f"ReadWritePaths={STATE}",
              "CapabilityBoundingSet=CAP_DAC_OVERRIDE","AmbientCapabilities=CAP_DAC_OVERRIDE")
        h["run"]("systemd-run","--quiet","--service-type=exec","--unit="+UNIT,*("--property="+v for v in opts),"--","/usr/bin/python3","-IB",old["actor"]["path"],"verify",a["sha256"])
        return dict(admission=a,owner=h["props"](UNIT,"Id,InvocationID,MainPID,AllowedCPUs,MemoryMax"),collection=COLLECTION)

if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 3 or sys.argv[1] != "dispatch" or not re.fullmatch("[a-f0-9]{64}", sys.argv[2]):
        raise SystemExit("expected dispatch SCOPE_SHA256 with assertions enabled")
    print(json.dumps(dispatch(sys.argv[2]), sort_keys=True))
