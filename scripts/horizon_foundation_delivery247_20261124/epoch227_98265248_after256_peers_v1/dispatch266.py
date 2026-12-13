"""Dispatch only the original E266 verifier with the E256-aware census."""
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
STATE = V / "horizon266-115174703-retained-private-verification-v1"
NEW = Path('/var/lib/jetstreamer/horizon266-115174703-retained-after227v7-dispatch-dec13-v1')
PREVIOUS = Path('/var/lib/jetstreamer/horizon266-115174703-retained-after256-dispatch-dec13-v1')
RUNTIME = V / "horizon266-115174703-retained-disk-dec13-v1"
DISPATCH = "foundation-266-115174703-retained-verification-dispatch-v1.service"
COLLECTION = "foundation-266-115174703-retained-verification-collect-v1.service"
UNIT = "qa-foundation-266-115174703-retained-private-verification-v1.service"
EPOCH=266
SOURCE = 'scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_after256_peers_v1/dispatch266.py'
ORIGINAL = "scripts/horizon_foundation_delivery247_20261124/epoch266_115174703_retained/verify_private.py"
SELECTOR = 'native262::foundation_roster::verification_handoff::tests::retained266_after227v7_preserves_worker_and_collect'
PRODUCER_IID = "cec0bc6cd31440a1830a7b1211e1f574"
WATCHER_IID = "0abc75bee6e647d590f281c79f6b994e"
GATE_SOURCE = SOURCE.replace('dispatch266.py','source_gate.py')
REGISTRATION = "46f11120373478f81d0bf9d85520e7219208b27887f9e965ddfbfeed81a7c91a"
WATCH = "3de9f9cb65966f08aba970628d4a3b9f1f5d4bc54cfe3df7d263aa6de8bbce9e"
RELEASE = "8f47d9bfef725e5e9967c9f24ddc6d33935ed60ad9a8b66808ed965bef9fed32"
COLLECTOR = "727c1fc18d470ae0887ef3e0611b1ca8c21467f20af9f4731ae286129690f9a8"
V1 = {
    "SHA256SUMS": "f0a084bd5e7a177304bae6dcf827c22e5a10935bc754c33bfa184fc16dac136e",
    "deployment-seal-receipt.json": "d53cc1ba721513c59636b2e1d94a4533c86ddcfbf5c6477a6d9e936acb9e5e37",
    "dispatch-scope.json": "452d841631bda2b44875c5633406a7d7ae3099c12f6c4d8d5202a5f4ae6eb6ca",
    "foundation-266-115174703-retained-verification-collect-v1.service": "b4451d4dd9f09f1e532e8157daa26031836a46a87b978dca655f6bc3a8fa77b0",
    "foundation-266-115174703-retained-verification-dispatch-v1.service": "cb1b929dcf6b0ea28f5899f99c0b46571c1aa92e72746f44dbab6025eb3cea59",
    "installation.json": "3527e0160fe1cb98de694e3cd4f92064ecad3f38b7a8cff863a302f1f83272f7",
    "verify-private.py": "a022c06982fe6116614f8d1bc7e973ee871b357e079d1b7908c44bb82fc938dc"
}
PRIOR = {'SHA256SUMS': 'f4f1d7c0e94ca3ecadc34dd77bcfe1bc85b3f58464456b071da66602b2e51cca', 'account_controller.py': '714f80cc3d71ec50900062bd5d0246193760452873564752eac6e30693fa6f5a', 'account_controller_v1.py': 'c64eeb5a45f8ce6e77567d6afc8da67485698f69c9aaa03eb78fd5d27bc1363c', 'deployment-seal-receipt.json': '6d3505387a55c3c27b0b828c8a70e86e85d68e5535c600200a856600cfa848be', 'dispatch-scope.json': 'a5d473527f47199969e157c83d9c6057b4a83de9d92f02134b5db9d14e9a9e49', 'foundation-266-115174703-retained-verification-dispatch-v1.service': '4517807c39abcc7c04f3f0d78d1d5bd01ad153093a93062d2f6c4fb367676b41', 'installation.json': '8ffd8521f7155993ecc3b89e714879fa5ecb401332929ee3849d0f1cba9c9299', 'source-gate.py': '53201e74907f7c5dc26881493bd17a581cc24c748b99795903357d8e7941238e', 'verified-installation.json': 'd2d89cc09443a9c0d5e3e93694d89c98d61de21123dba467d37b70eaa44c3021', 'verify-private.py': '7be2d1e02a0718503fcb938f5d52573e03fea953ac4b9f1ada7a492900f98b8e'}
PRIOR_RECEIPT = 'verified-installation.json'
WATCH_LEAF = "dispatch-scope.json"
ORIGINAL_PROJECTOR_SHA="c64eeb5a45f8ce6e77567d6afc8da67485698f69c9aaa03eb78fd5d27bc1363c"
EVIDENCE = 64 << 20
PROJECTOR_SHA = '8764662b89645f9f9ad351f1d08e83cdc380b398a8c9cd782e6082ebf3350aff'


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
    for path,digest in {}.items():checked(Path(path),digest)
    if PREVIOUS!=STATE:
        assert {p.name for p in PREVIOUS.iterdir()}==PRIOR.keys()
        for name, digest in PRIOR.items():
            checked(PREVIOUS / name,digest)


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
    assert watcher["private_verification_installed"] == reg["private_verification_installed"] == ref(STATE/WATCH_LEAF,V1[WATCH_LEAF])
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
    assert set(builds) == {"native", "collector", "fleet"}
    assert scope["epoch"] == 266
    assert scope["schema"] == "foundation-epoch266-115174703-after227v7-dispatch-v1"
    assert scope["publication_authorized"] is False and scope["admission_issued"] is False
    assert scope["previous_dispatch"]==ref(PREVIOUS/PRIOR_RECEIPT,PRIOR[PRIOR_RECEIPT])
    assert scope['controller_projection']==ref(NEW/'account_controller.py',PROJECTOR_SHA)
    assert scope["handback_unit"] == DISPATCH and scope["collection_unit"] == COLLECTION
    assert scope["worker_scope"] == ref(STATE / "dispatch-scope.json", V1["dispatch-scope.json"])
    assert scope["registration"] == ref(RUNTIME / "cadence-registration.json", REGISTRATION)
    assert scope["watcher"] == ref(RUNTIME / "terminal-watcher.json", WATCH)
    assert scope["actor"]["path"] == str(NEW / "verify-private.py")
    assert scope["verifier_unit"]==UNIT and scope["verifier_cpus"]==[56,57]
    assert scope["worker_actor"]==ref(STATE/"verify-private.py",V1["verify-private.py"])
    assert scope["collector"]=={'path': '/var/lib/jetstreamer/horizon266-115174703-joint-controls-dec13-v2-collector/accepted-build.json', 'sha256': '727c1fc18d470ae0887ef3e0611b1ca8c21467f20af9f4731ae286129690f9a8'}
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
    assert scope["worker_collector"] == prior_release["native_builds"]["collector"]
    assert scope["collector"] == scope["worker_collector"]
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
    assert actor == scope["actor"] and actor["path"]==str(NEW/"verify-private.py")
    gate = scope["source_gate"]
    assert gate["path"]==str(NEW/"source-gate.py")
    checked(NEW/"source-gate.py",gate["sha256"])
    tip=v["git"]("rev-parse","origin/account-updates").decode().strip()
    assert hashlib.sha256(v["git"]("show",tip+":"+GATE_SOURCE)).hexdigest()==gate["sha256"]
    roster_bin, old = qualify(v, h, scope, runpy.run_path(gate["path"]))

    previous=h["bound"](scope["previous_dispatch"])
    assert previous["scope"]==ref(PREVIOUS/"dispatch-scope.json",PRIOR["dispatch-scope.json"])
    assert previous["admission_issued"] is previous["publication_authorized"] is False
    initial=h["bound"](ref(STATE/"installation.json",V1["installation.json"]))
    assert initial["scope"]==scope["worker_scope"] and initial["actor"]==scope["worker_actor"]
    assert initial["admission_issued"] is initial["publication_authorized"] is False

    assert previous["prior_installation"]=={'path': '/var/lib/jetstreamer/horizon266-115174703-retained-private-verification-v1/installation.json', 'sha256': '3527e0160fe1cb98de694e3cd4f92064ecad3f38b7a8cff863a302f1f83272f7'}
    assert previous["registration"]==scope["registration"] and previous["watcher"]==scope["watcher"]
    assert previous["worker_scope"]==scope["worker_scope"] and previous["switched"] is True
    assert previous["original_files_unchanged"] is previous["original_link_retained"] is True
    assert previous["unit_started_by_operator"] is False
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
    projector = scope["controller_projection"]
    assert projector == checked(NEW/"account_controller.py",PROJECTOR_SHA)
    checked(NEW/"account_controller_v1.py",ORIGINAL_PROJECTOR_SHA)
    checked(NEW/"account_controller_previous.py",'714f80cc3d71ec50900062bd5d0246193760452873564752eac6e30693fa6f5a')
    projected_controller = runpy.run_path(projector["path"])["projected"]
    held_receiver_ram = v["held_receiver_ram"]
    PRODUCER, WATCHER, GUARD, ARCHIVE = (v[k] for k in ("PRODUCER", "WATCHER", "GUARD", "ARCHIVE"))
    with v["admission_census"](h, roster_bin) as (reply, census):
        assert installed(v, h, scope_ref) == installation
        confirmed_ref=h["reference"](NEW/"verified-installation.json")
        confirmed=h["bound"](confirmed_ref)
        assert confirmed["schema"]==scope["schema"].replace("-dispatch-v1","-dispatch-verified-installation-v1")
        assert confirmed["installation"]==h["reference"](NEW/"installation.json")
        assert confirmed["switched"] is confirmed["original_link_retained"] is confirmed["original_files_unchanged"] is True
        assert confirmed["unit_started_by_operator"] is confirmed["publication_authorized"] is confirmed["admission_issued"] is False
        for name in ("registration","scope","worker_scope","prior_installation","watcher","prepared","seal"):
            assert confirmed[name]==installation[name]
        assert confirmed["prior_installation"]==scope["previous_dispatch"]
        assert confirmed["scope"]==scope_ref and confirmed["worker_scope"]==scope["worker_scope"]
        assert confirmed["watcher"]==scope["watcher"] and confirmed["registration"]==scope["registration"]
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
                   fleet=scope["fleet"], worker_collector=scope["worker_collector"], margins=margins, owners=owners, supplemental=extra, cpus=sorted(cpu),
                   siblings=[120,121], memory_bytes=5<<30, evidence_bytes=EVIDENCE)
        a = h["publish"](STATE / "admission.json", dict(actor=old["actor"], terminal=closed["terminal"],
            closure=closed, verifier=s["reader"], dispatch=dispatch_ref, scope=scope["worker_scope"],
            joint_scope=scope_ref, fit=fit, publication_authorized=False))
        opts=("AllowedCPUs=56-57","CPUAffinity=56-57","MemoryMax=5G","MemorySwapMax=0","TasksMax=48","RuntimeMaxSec=6300",
              "KillMode=control-group","OOMPolicy=kill","ProtectSystem=strict","ProtectHome=read-only","PrivateNetwork=yes","NoNewPrivileges=yes",
              "UMask=0077","LimitFSIZE=24M","Restart=no",f"OnSuccess={COLLECTION}",f"ReadWritePaths={STATE}",
              "CapabilityBoundingSet=CAP_DAC_OVERRIDE","AmbientCapabilities=CAP_DAC_OVERRIDE")
        h["run"]("systemd-run","--quiet","--service-type=exec","--unit="+UNIT,*("--property="+v for v in opts),"--","/usr/bin/python3","-IB",old["actor"]["path"],"verify",a["sha256"])
        return dict(admission=a,owner=h["props"](UNIT,"Id,InvocationID,MainPID,AllowedCPUs,MemoryMax"),collection=COLLECTION)


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 3 or sys.argv[1] != "dispatch" or not re.fullmatch("[0-9a-f]{64}", sys.argv[2]):
        raise SystemExit("expected dispatch SCOPE_SHA256 with assertions enabled")
    print(json.dumps(dispatch(sys.argv[2]),sort_keys=True))
