"""Dispatch only the original E264 verifier with the E266-aware census."""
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
STATE = V / "horizon264-114156709-retained-private-verification-v1"
NEW = V / "horizon264-114156709-retained-after266-dispatch-dec13-v1"
PREVIOUS_ACTOR = "3da170ace9234311274ff240791b1e937539149cf35d85e6087e8168bdba1fe3"
RUNTIME = V / "horizon264-114156709-retained-disk-v1"
DISPATCH = "foundation-264-114156709-retained-verification-dispatch-v1.service"
COLLECTION = "foundation-264-114156709-retained-verification-collect-v1.service"
UNIT = "qa-foundation-264-114156709-retained-private-verification-v1.service"
SOURCE = "scripts/horizon_foundation_delivery247_20261124/epoch266_115174703_peer_dispatch_v1/dispatch264.py"
V2_SOURCE = "scripts/horizon_foundation_delivery247_20261124/epoch264_114156709_after212_dispatch_v2/dispatch.py"
V2_ACTOR = "a4661020177da9634f6e648485c1b485e54afd6de03b9bf91039ce0721227cb8"
PREVIOUS_SOURCE = V2_SOURCE.replace("after212_dispatch_v2", "after253_dispatch_v1")
RETAINED_SOURCE = V2_SOURCE.replace("dispatch_v2/", "dispatch_v1/")
RETAINED_ACTOR = "1cffec7d9df25a3fca6958e353b35cd328009da54e3089b8dd1200d057266d68"
ORIGINAL = "scripts/horizon_foundation_delivery247_20261124/epoch264_114156709_production/verify_private.py"
ORIGINAL_ALIAS = ORIGINAL[:-3]+"_membership_v4.py"
SELECTOR = "native262::foundation_roster::verification_handoff::tests::retained264_after266_preserves_worker_and_collect"
PRODUCER_IID = "34d0f4c7ae774ccaa4ac91a853bcd76b"
WATCHER_IID = "aed371f831594c8395019833e58e6d9c"
GATE_SOURCE = SOURCE.replace('dispatch264.py','source_gate.py')
REGISTRATION = "0888d74a6cee9410198e675257cbba6754d9394f6f0606358df79be720ea4536"
WATCH = "548c55d67448f540c87e8c5d373c8eb0a94acc718c7993183425977491ef5e96"
RELEASE = "db7aa8a7d444bd0f38e458ded44bf2599dbbc800850c4bbf7da95c1b02d5db1b"
COLLECTOR = "6f773fc0a7d934ae7f93a3dd0dcd1bea1dbaad13617c3594146dcb6288e23a35"
V1 = {
    "verify-private.py": "4e1baa7c910abebea31a758caa90d1d82ce62089edc88218aceeb254fcabe2dd",
    "source_gate.py": "6c452b91145e51d1b12bf001a9d5df9638ff26d53521f3be4d1208befbd4ada6",
    "dispatch-scope.json": "ea91a3403e4954b8a35b13efabdcc4f26e5cabbc7e657789ba79d2266121942a",
    COLLECTION: "c611ec4a5615baf9d0a0a957252c9ca0449c23361ca4baa06269977b7004bcad",
    DISPATCH: "7a621d490dc24e01b1c58539eb21aee3ad7bc2d35c988e4dae2a708f1f05e5dd",
    "installation.json": "cedbbfbe5e8d598f29fb87e0a6996424528489ff00da229de492244b2c29fc40",
    "deployment-seal-receipt.json": "df884d876e73b3801a4977d3d1881e258d0ed4520a7b2360ecb9a091420c2779",
    "SHA256SUMS": "6c33d46a8b026c59fe942d06c693095578a490c90136eea74377997a54bec34e",
}
PREVIOUS = V / "horizon264-114156709-retained-after212-dispatch-dec13-v2"
ORIGINAL_PROJECTOR_SHA="c64eeb5a45f8ce6e77567d6afc8da67485698f69c9aaa03eb78fd5d27bc1363c"
EVIDENCE = 128 << 20
PROJECTOR_SHA = "714f80cc3d71ec50900062bd5d0246193760452873564752eac6e30693fa6f5a"


def ref(path, digest):
    return dict(path=str(path), sha256=digest)


def checked(path, digest):
    meta = path.lstat()
    assert path.resolve(strict=True) == path and stat.S_ISREG(meta.st_mode)
    assert meta.st_uid == meta.st_gid == 0 and meta.st_nlink == 1 and not meta.st_mode & 0o222 and meta.st_size <= 16 << 20
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
    return ref(path, digest)


def checked_unit_link(unit,folder,fragment,digest):
    assert unit in (DISPATCH,COLLECTION) and folder in (STATE,PREVIOUS,NEW)
    path=Path('/run/systemd/system')/unit;before=path.lstat();target=folder/unit
    assert stat.S_ISLNK(before.st_mode) and before.st_uid==before.st_gid==0 and before.st_nlink==1
    assert os.readlink(path)==str(target) and path.resolve()==target
    assert fragment in (str(path),str(target))
    checked(target,digest)
    after=path.lstat();assert (before.st_dev,before.st_ino,before.st_ctime_ns)==(after.st_dev,after.st_ino,after.st_ctime_ns)


def original():
    actor = STATE / "verify-private.py"
    checked(actor, V1[actor.name])
    return runpy.run_path(str(actor))


def unused():
    assert {p.name for p in STATE.iterdir()} == V1.keys()
    for name, digest in V1.items():
        checked(STATE / name, digest)


def prior(v, h):
    unused()
    scope = checked(STATE / "dispatch-scope.json", V1["dispatch-scope.json"])
    old = h["bound"](scope)
    reg = h["bound"](ref(RUNTIME / "cadence-registration.json", REGISTRATION))
    watcher = h["bound"](ref(RUNTIME / "terminal-watcher.json", WATCH))
    assert old["producer"] == v["PRODUCER"] == reg["unit"]
    assert reg["invocation_id"] == PRODUCER_IID and watcher["watcher"]["InvocationID"] == WATCHER_IID
    assert watcher["watcher"]["OnSuccess"] == old["handback_unit"] == DISPATCH
    assert old["collection_unit"] == COLLECTION and old["verifier_cpus"] == [28, 29]
    assert watcher["registration"] == ref(RUNTIME / "cadence-registration.json", REGISTRATION)
    assert watcher["private_verification_installed"] == ref(STATE/"installation.json",V1["installation.json"])
    assert old["actor"] == ref(STATE / "verify-private.py", V1["verify-private.py"])
    assert old["actor_source"] == ORIGINAL_ALIAS and old["publication_authorized"] is False
    assert old["guarded_replay_profile"] == reg["profile"] == h["reference"](RUNTIME / "profile.json")
    assert old["roster_release"] == ref(RUNTIME / f"dispatch-release-{RELEASE}.json", RELEASE)
    release = h["bound"](old["roster_release"])
    assert release["native_builds"]["collector"]["sha256"] == COLLECTOR
    assert release["native_builds"]["roster"] == old["verification_roster"]
    assert release["publication_authorized"] is False
    return old, release


def validate_pair(scope, builds, release):
    assert set(builds) == {"native", "collector", "fleet"}
    assert scope["epoch"] == 264
    assert scope["schema"] == "foundation-epoch264-114156709-after266-dispatch-v1"
    assert scope["publication_authorized"] is False and scope["admission_issued"] is False
    assert scope["previous_dispatch"]==ref(PREVIOUS/'verified-installation.json','c2a77c0f37571f4eb866baadcc6f8f36c3d716547f2bd50ccd8312dd496e145c')
    assert scope['controller_projection']==ref(NEW/'account_controller.py',PROJECTOR_SHA)
    assert scope["handback_unit"] == DISPATCH and scope["collection_unit"] == COLLECTION
    assert scope["worker_scope"] == ref(STATE / "dispatch-scope.json", V1["dispatch-scope.json"])
    assert scope["registration"] == ref(RUNTIME / "cadence-registration.json", REGISTRATION)
    assert scope["watcher"] == ref(RUNTIME / "terminal-watcher.json", WATCH)
    assert scope["actor"]["path"] == str(NEW / "verify-private.py")
    assert scope["verifier_unit"]==UNIT and scope["verifier_cpus"]==[28,29]
    assert scope["worker_actor"]==ref(STATE/"verify-private.py",V1["verify-private.py"])
    assert release["schema"] == "foundation-private-verification-roster-release-v1"
    assert release["producer_admitted"] is release["publication_authorized"] is False
    assert release["build"] == scope["native"] and release["roster"] == builds["native"]["artifact"]
    for role in ("native", "fleet"):
        b = builds[role]
        assert b["source_revision"] == release["source_revision"] == scope["private"]
        assert b["tests_passed"] is True and b["publication_authorized"] is False
        assert b["source_hashes"][SOURCE] == scope["actor"]["sha256"]
        assert b["source_hashes"][V2_SOURCE] == V2_ACTOR
        assert b["source_hashes"][RETAINED_SOURCE] == RETAINED_ACTOR
        assert b["source_hashes"][PREVIOUS_SOURCE] == PREVIOUS_ACTOR
        assert b["source_hashes"][ORIGINAL] == V1["verify-private.py"]
        assert re.fullmatch("[a-f0-9]{32}", b["invocation_id"]) and b["pid1_success"].startswith("s=")
    lib = "libhorizon_singleton211_launch.d"
    assert builds["native"]["per_depfile_source_hashes"][lib] == builds["fleet"]["per_depfile_source_hashes"][lib]
    result = builds["native"]["additional_exact_tests"][SELECTOR]
    assert "test " + SELECTOR + " ... ok" in result.splitlines() and "1 passed; 0 failed; 0 ignored" in result


def qualify(v, h, scope, gate):
    old, prior_release = prior(v, h)
    assert prior_release["boot_id"] == Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    assert old["reader"] == scope["reader"]
    assert scope["worker_collector"] == prior_release["native_builds"]["collector"]
    assert scope["collector"] != scope["worker_collector"]
    builds = {k:h["bound"](scope[k]) for k in ("native", "collector", "fleet")}
    release = h["bound"](scope["roster_release"])
    validate_pair(scope, builds, release)
    tip = v["git"]("rev-parse", "origin/account-updates").decode().strip()
    gate["verify"](scope, builds, release, h["bound"], v["git"], tip)
    for build in builds.values():
        assert build["artifact"] == h["reference"](build["artifact"]["path"])
    assert v["git"]("rev-parse", "origin/account-updates").decode().strip() == tip
    return release["roster"], old


def installed(v, h, scope_ref):
    result = h["bound"](h["reference"](NEW / "installation.json"))
    assert result["scope"] == scope_ref and result["registration"] == ref(RUNTIME / "cadence-registration.json", REGISTRATION)
    assert not result["publication_authorized"] and not result["unit_started_by_operator"]
    for unit, folder in ((DISPATCH, NEW), (COLLECTION, STATE)):
        props = h["props"](unit, "LoadState,FragmentPath,DropInPaths,ExecStart")
        expected = result["units"][unit]
        assert h["reference"](folder / unit) == expected
        checked_unit_link(unit, folder, props["FragmentPath"], expected["sha256"])
        if unit == COLLECTION:
            assert props["LoadState"]=="loaded" and not props["DropInPaths"]
            assert props["ExecStart"].count("argv[]=")==1
            assert props["ExecStart"].startswith(f"{{ path=/usr/bin/python3 ; argv[]=/usr/bin/python3 -IB {STATE / 'verify-private.py'} collect ;")
        else:
            assert props["LoadState"] == "loaded" and not props["DropInPaths"]
            command = f"argv[]=/usr/bin/python3 -IB {NEW / 'verify-private.py'} dispatch {scope_ref['sha256']} ;"
            assert props["ExecStart"].count("argv[]=") == 1
            assert props["ExecStart"].startswith("{ path=/usr/bin/python3 ; " + command)
    return result


def dispatch(digest):
    v = original()
    h = v["helper"]()
    scope_ref = ref(NEW / "dispatch-scope.json", digest)
    scope = h["bound"](scope_ref)
    actor = h["reference"](Path(__file__).resolve())
    assert actor == scope["actor"]
    gate = scope["source_gate"]
    assert gate["path"]==str(NEW/"source-gate.py")
    checked(NEW/"source-gate.py",gate["sha256"])
    tip=v["git"]("rev-parse","origin/account-updates").decode().strip()
    assert hashlib.sha256(v["git"]("show",tip+":"+GATE_SOURCE)).hexdigest()==gate["sha256"]
    roster_bin, old = qualify(v, h, scope, runpy.run_path(gate["path"]))
    assert h["bound"](scope["previous_dispatch"])["switched"] is True
    installation = installed(v, h, scope_ref)
    owner = h["verify_owner"](DISPATCH, "35", 1 << 30)
    closed = v["drained_inputs"]()
    assert closed["registration"] == scope["registration"] and closed["watcher"] == scope["watcher"]
    assert h["bound"](closed["terminal"])["invocation_id"] == PRODUCER_IID
    dispatch_ref = h["publish"](NEW / f"dispatch-{owner['InvocationID']}.json", dict(
        owner=owner, closure=closed, actor=actor, scope=scope_ref, publication_authorized=False))
    s = v["plan"]()
    assert old["reader"] == s["reader"]
    shared = h["support_tools"]()
    projector = scope["controller_projection"]
    assert projector == checked(NEW/"account_controller.py",PROJECTOR_SHA)
    checked(NEW/"account_controller_v1.py",ORIGINAL_PROJECTOR_SHA)
    projected_controller = runpy.run_path(projector["path"])["projected"]
    held_receiver_ram = v["held_receiver_ram"]
    PRODUCER, WATCHER, GUARD, ARCHIVE = (v[k] for k in ("PRODUCER", "WATCHER", "GUARD", "ARCHIVE"))
    with v["admission_census"](h, roster_bin) as (reply, census):
        assert installed(v, h, scope_ref) == installation
        assert v["drained_inputs"]() == closed
        h["drained"](UNIT)
        h["drained"](COLLECTION)
        unused()
        assert census["verification_handoffs"][DISPATCH] == dispatch_ref
        owner_snapshot,controller_identity=projected_controller(census)
        owners,guards,extra,disk,ram=shared["live_scope"](owner_snapshot)
        mounts, mount_ram = held_receiver_ram(owners)
        ram += mount_ram
        assert {PRODUCER,WATCHER,UNIT,GUARD+".service"}.isdisjoint(owners)
        cpu={28,29};excluded={28,29,92,93}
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
                     hard_ram=cap["host_total_memory_bytes"]-cap["required_hard_memory_bytes"]-ram-(16<<30),
                     available_ram=min(mem,cap["available_memory_bytes"])-cap["required_remaining_memory_bytes"]-ram-(16<<30))
        assert min(margins.values())>=0,margins
        shared["assert_same_running"](owners,census)
        assert projected_controller(census)[1]==controller_identity
        assert h["reference"](RUNTIME / "terminal.json") == closed["terminal"]
        assert h["reference"](NEW / "dispatch-scope.json") == scope_ref
        assert h["reference"](scope["roster_release"]["path"]) == scope["roster_release"]
        assert h["verify_owner"](DISPATCH, "35", 1 << 30) == owner
        assert 0 <= time.time() - census["recorded_unix_seconds"] <= 90
        unused()
        fit = dict(controller227=controller_identity, ram_custody=mounts, additional_mount_ram_bytes=mount_ram,
                   census=reply, roster_release=scope["roster_release"], verification_roster=scope["native"],
                   fleet=scope["fleet"], worker_collector=scope["worker_collector"], margins=margins, owners=owners, supplemental=extra, cpus=sorted(cpu),
                   siblings=[92,93], memory_bytes=16<<30, evidence_bytes=EVIDENCE)
        a = h["publish"](STATE / "admission.json", dict(actor=old["actor"], terminal=closed["terminal"],
            closure=closed, verifier=s["reader"], dispatch=dispatch_ref, scope=scope["worker_scope"],
            joint_scope=scope_ref, fit=fit, publication_authorized=False))
        opts=("AllowedCPUs=28-29","CPUAffinity=28-29","MemoryMax=16G","MemorySwapMax=0","TasksMax=48","RuntimeMaxSec=11100",
              "KillMode=control-group","OOMPolicy=kill","ProtectSystem=strict","ProtectHome=read-only","PrivateNetwork=yes","NoNewPrivileges=yes",
              "UMask=0077","LimitFSIZE=24M","Restart=no",f"OnSuccess={COLLECTION}",f"ReadWritePaths={STATE}",
              "CapabilityBoundingSet=CAP_DAC_OVERRIDE","AmbientCapabilities=CAP_DAC_OVERRIDE")
        h["run"]("systemd-run","--quiet","--service-type=exec","--unit="+UNIT,*("--property="+v for v in opts),"--","/usr/bin/python3","-IB",old["actor"]["path"],"verify",a["sha256"])
        return dict(admission=a,owner=h["props"](UNIT,"Id,InvocationID,MainPID,AllowedCPUs,MemoryMax"),collection=COLLECTION)


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 3 or sys.argv[1] != "dispatch" or not re.fullmatch("[0-9a-f]{64}", sys.argv[2]):
        raise SystemExit("expected dispatch SCOPE_SHA256 with assertions enabled")
    print(json.dumps(dispatch(sys.argv[2]),sort_keys=True))
