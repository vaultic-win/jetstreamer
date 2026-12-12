"""Dispatch the original 115161723 verifier only after a genuine joint census."""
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
STATE = V / "horizon266-115161723-retained-private-verification-v1"
NEW = V / "horizon266-115161723-retained-joint-dispatch-v1"
RUNTIME = V / "horizon266-115161723-retained-disk-dec12-v1"
DISPATCH = "foundation-266-115161723-retained-verification-dispatch-v1.service"
COLLECTION = "foundation-266-115161723-retained-verification-collect-v1.service"
UNIT = "qa-foundation-266-115161723-retained-private-verification-v1.service"
SOURCE = "scripts/horizon_foundation_delivery247_20261124/epoch266_115161723_joint/dispatch.py"
ORIGINAL = SOURCE.replace("_joint/dispatch.py", "_retained/verify_private.py")
SELECTOR = "native262::foundation_roster::verification_handoff::tests::retained266_joint_dispatch_preserves_original_worker_and_collect"
PRODUCER_IID = "959a191fbefc4e09a9f068b90aeeb84a"
WATCHER_IID = "56589f771d6f4f4a9c0b896f2a66b3a4"
GATE = "0dd7b67eedaf55dfa358a65938f14e6e787484f0e2198a3fcc92a370c14132c1"
REGISTRATION = "1dc92be5f33265239b44b82cdcb34685a6cb77aa33f3ed5dda9616969cf054dc"
WATCH = "888ece34e7e6d5369bcb99ce8c8e50a20a814a7f2e06bac3b83852326c0395f0"
RELEASE = "ae417da620f2042eaa5c354bac3e4a346f7c14d2ca955b791b0bfeee75a8e39f"
COLLECTOR = "c565ee147b2bcf0bb4adadd980930015dba517a5a44a942fa7ea70fdee7155a0"
V1 = {
    "verify-private.py": "ce82de7c6fc31409aa3414894ab61549461072cfc34901ae4189abfba4ca1816",
    "dispatch-scope.json": "e9fbd491a8305c0d30216247ba311be4dd82e6a3224200769b9fbc0accf2da93",
    COLLECTION: "26e10628268db1eb13f955dde111871f64838adcb2663756a0ef382e361ff2f3",
    DISPATCH: "ac65a66f9903a4d4ea77f822f007ee88896fe0c70dcf2583831cf07a996fc684",
    "installation.json": "ef3285e9036fff102131c552dffa55d72b17af4476e191edc480b7db39063bd3",
    "deployment-seal-receipt.json": "b7b9b4220931cf45cdc12dd1f385395f0598a13aa79422ce676ca75a2e1b9ebd",
    "SHA256SUMS": "e4dda7effdc3892135d616d87c89ae9bb7c28825de2e141546e683e1239b1843",
}
EVIDENCE = 64 << 20


def ref(path, digest):
    return dict(path=str(path), sha256=digest)


def checked(path, digest):
    meta = path.lstat()
    assert path.resolve(strict=True) == path and stat.S_ISREG(meta.st_mode)
    assert meta.st_uid == 0 and meta.st_nlink == 1 and not meta.st_mode & 0o222
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
    return ref(path, digest)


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
    assert old["collection_unit"] == COLLECTION and old["verifier_cpus"] == [56, 57]
    assert watcher["registration"] == ref(RUNTIME / "cadence-registration.json", REGISTRATION)
    assert reg["private_verification_installed"] == watcher["private_verification_installed"] == scope
    assert old["actor"] == ref(STATE / "verify-private.py", V1["verify-private.py"])
    assert old["actor_source"] == ORIGINAL and old["publication_authorized"] is False
    assert old["guarded_replay_profile"] == reg["profile"] == h["reference"](RUNTIME / "profile.json")
    assert old["roster_release"] == ref(RUNTIME / f"dispatch-release-{RELEASE}.json", RELEASE)
    release = h["bound"](old["roster_release"])
    assert release["native_builds"]["collector"]["sha256"] == COLLECTOR
    assert release["native_builds"]["roster"] == old["verification_roster"]
    assert release["publication_authorized"] is False
    return old, release


def validate_pair(scope, builds, release):
    assert scope["schema"] == "foundation-epoch266-115161723-joint-dispatch-v1"
    assert scope["publication_authorized"] is False and scope["admission_issued"] is False
    assert scope["handback_unit"] == DISPATCH and scope["collection_unit"] == COLLECTION
    assert scope["worker_scope"] == ref(STATE / "dispatch-scope.json", V1["dispatch-scope.json"])
    assert scope["registration"] == ref(RUNTIME / "cadence-registration.json", REGISTRATION)
    assert scope["watcher"] == ref(RUNTIME / "terminal-watcher.json", WATCH)
    assert scope["actor"]["path"] == str(NEW / "verify-private.py")
    assert release["schema"] == "foundation-private-verification-roster-release-v1"
    assert release["producer_admitted"] is release["publication_authorized"] is False
    assert release["build"] == scope["native"] and release["roster"] == builds["native"]["artifact"]
    for role in ("native", "fleet"):
        b = builds[role]
        assert b["source_revision"] == release["source_revision"] == scope["private"]
        assert b["tests_passed"] is True and b["publication_authorized"] is False
        assert b["source_hashes"][SOURCE] == scope["actor"]["sha256"]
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
    builds = {k:h["bound"](scope[k]) for k in ("native", "fleet")}
    release = h["bound"](scope["roster_release"])
    validate_pair(scope, builds, release)
    tip = v["git"]("rev-parse", "origin/account-updates").decode().strip()
    for kind, build in builds.items():
        assert gate["verify"]("roster" if kind == "native" else kind, build, scope["published"], tip) == scope["private"]
        assert build["artifact"] == h["reference"](build["artifact"]["path"])
    return release["roster"], old


def installed(v, h, scope_ref):
    result = h["bound"](h["reference"](NEW / "installation.json"))
    assert result["scope"] == scope_ref and result["registration"] == ref(RUNTIME / "cadence-registration.json", REGISTRATION)
    assert not result["publication_authorized"] and not result["unit_started_by_operator"]
    for unit, folder in ((DISPATCH, NEW), (COLLECTION, STATE)):
        props = h["props"](unit, "LoadState,FragmentPath,DropInPaths,ExecStart")
        expected = result["units"][unit]
        assert h["reference"](folder / unit) == expected
        v["checked_unit_link"](unit, folder, props["FragmentPath"], expected["sha256"])
        if unit == COLLECTION:
            v["unit_properties"](props, unit)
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
    gate = checked(NEW / "source-gate.py", GATE)
    roster_bin, old = qualify(v, h, scope, runpy.run_path(gate["path"]))
    installation = installed(v, h, scope_ref)
    owner = h["verify_owner"](DISPATCH, "63", 1 << 30)
    closed = v["drained_inputs"]()
    assert closed["registration"] == scope["registration"] and closed["watcher"] == scope["watcher"]
    assert h["bound"](closed["terminal"])["invocation_id"] == PRODUCER_IID
    dispatch_ref = h["publish"](NEW / f"dispatch-{owner['InvocationID']}.json", dict(
        owner=owner, closure=closed, actor=actor, scope=scope_ref, publication_authorized=False))
    s = v["plan"]()
    assert old["reader"] == s["reader"]
    shared = h["support_tools"]()
    projected_controller, held_receiver_ram = v["projected_controller"], v["held_receiver_ram"]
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
        assert h["reference"](RUNTIME / "terminal.json") == closed["terminal"]
        assert h["reference"](NEW / "dispatch-scope.json") == scope_ref
        assert h["reference"](scope["roster_release"]["path"]) == scope["roster_release"]
        assert h["verify_owner"](DISPATCH, "63", 1 << 30) == owner
        assert 0 <= time.time() - census["recorded_unix_seconds"] <= 90
        unused()
        fit = dict(controller227=controller_identity, ram_custody=mounts, additional_mount_ram_bytes=mount_ram,
                   census=reply, roster_release=scope["roster_release"], verification_roster=scope["native"],
                   fleet=scope["fleet"], margins=margins, owners=owners, supplemental=extra, cpus=sorted(cpu),
                   siblings=[120,121], memory_bytes=5<<30, evidence_bytes=EVIDENCE)
        a = h["publish"](STATE / "admission.json", dict(actor=old["actor"], terminal=closed["terminal"],
            closure=closed, verifier=s["reader"], dispatch=dispatch_ref, scope=scope["worker_scope"],
            joint_scope=scope_ref, fit=fit, publication_authorized=False))
        opts=("AllowedCPUs=56-57","CPUAffinity=56-57","MemoryMax=5G","MemorySwapMax=0","TasksMax=48","RuntimeMaxSec=3600",
              "KillMode=control-group","OOMPolicy=kill","ProtectSystem=strict","ProtectHome=read-only","PrivateNetwork=yes","NoNewPrivileges=yes",
              "UMask=0077","LimitFSIZE=24M","Restart=no",f"OnSuccess={COLLECTION}",f"ReadWritePaths={STATE}",
              "CapabilityBoundingSet=CAP_DAC_OVERRIDE","AmbientCapabilities=CAP_DAC_OVERRIDE")
        h["run"]("systemd-run","--quiet","--service-type=exec","--unit="+UNIT,*("--property="+v for v in opts),"--","/usr/bin/python3","-IB",old["actor"]["path"],"verify",a["sha256"])
        return dict(admission=a,owner=h["props"](UNIT,"Id,InvocationID,MainPID,AllowedCPUs,MemoryMax"),collection=COLLECTION)


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 3 or sys.argv[1] != "dispatch" or not re.fullmatch("[0-9a-f]{64}", sys.argv[2]):
        raise SystemExit("expected dispatch SCOPE_SHA256 with assertions enabled")
    print(json.dumps(dispatch(sys.argv[2]),sort_keys=True))
