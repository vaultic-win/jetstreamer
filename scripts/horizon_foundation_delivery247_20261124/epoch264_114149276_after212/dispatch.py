"""Dispatch the unchanged E264 worker under the combined E212/E230/E266 controls."""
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
STATE = V / "horizon264-114149276-retained-private-verification-v3"
NEW = V / "horizon264-114149276-retained-after212-dispatch-v1"
RUNTIME = V / "horizon264-114149276-retained-disk-v3"
DISPATCH = "foundation-264-114149276-retained-verification-dispatch-v3.service"
COLLECTION = "foundation-264-114149276-retained-verification-collect-v3.service"
UNIT = "qa-foundation-264-114149276-retained-private-verification-v3.service"
SOURCE = "scripts/horizon_foundation_delivery247_20261124/epoch264_114149276_after212/dispatch.py"
ORIGINAL = SOURCE.replace("_after212/dispatch.py", "_startup3/verify_private.py")
SELECTOR = "native262::foundation_roster::verification_handoff::tests::retained264_after212_dispatch_preserves_original_worker_and_collect"
PRIOR = "2673bd68dc1cfee20e3746b69d92e83c748755e4"
RESTORED = "02bef22951c00085f2106286f0b4a2aecb2d6da5"
N = "tools/singleton211-launch/src/native262/foundation_roster/"
REGISTRY = N + "verification_handoff.rs"
ALIAS = N + "verification_handoff_retained264_after212_v1.rs"
ALIASES = "scripts/horizon_foundation_delivery247_20261124/epoch266_115167580_retained/aliases.json"
E230 = V / "horizon230-99698428-retained-after212-dispatch-v1/verify-private.py"
E230_SHA = "deae99761127193653b3affb0a901e6dd972dab7e2bcd535092a909275270cf5"
DONOR = V / "horizon230-99698428-after212-controls-v1019-dec12-v1-native"
DONORS = {
 "native": (V / "horizon230-99698428-after212-controls-v1019-dec12-v1-native/accepted-build.json", "468229e903fbd0c1f47ca147013be1cc78f8dfce04b176e0b6570299dd826db3"),
 "fleet": (V / "horizon230-99698428-after212-controls-v1019-dec12-v1-fleet/accepted-build.json", "197ce60f582fa1f821dc58d8db69370c18ccfd33a5d9720fcb4f9b655963b922"),
}
PROFILE = "c98249c84aa6236bf4b110cc06f5cb0f5a91fece1c5ca899480301204b3df7d8"
OLD_RELEASE = "5107fd6a5989a6b72b4e3cfc44161723586b6fc1e456156d17e0304c301dc96e"
OLD = {
 "verify-private.py": "6f01c175e4c013e7d917551ec7c38956b68baf5698232721ef6f98a99ade445b",
 "dispatch-scope.json": "8cde570eb7b49883b1cb9c3ab68c2c3ea04c40ae0f63907067020d5c151edd71",
 "installation.json": "fa4164a1bdf93c3067a0766ca79ab103057f31cb86aa35c9142a5e426ae68eb5",
 "deployment-seal-receipt.json": "fa45e0357f3474fb4acc2b123df3b5a34c1c70f5a48beae44c082eb0079858cc",
 COLLECTION: "77b36ca0daec96d1d7e42cb6268ad1c7d27d7438a811af21a3a0bc1d6d9edacb",
 DISPATCH: "2d33e7040d760d6b623fb09f1ef271675d9de8c3496c6f6ff293ce5fb0e993b1",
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
    checked(STATE / "verify-private.py", OLD["verify-private.py"])
    return runpy.run_path(str(STATE / "verify-private.py"))


def preserved(h):
    for name, digest in OLD.items():
        checked(STATE / name, digest)
    old = h["bound"](ref(STATE / "dispatch-scope.json", OLD["dispatch-scope.json"]))
    install = h["bound"](ref(STATE / "installation.json", OLD["installation.json"]))
    assert install["scope"] == ref(STATE / "dispatch-scope.json", OLD["dispatch-scope.json"])
    assert install["actor"] == old["actor"] == ref(STATE / "verify-private.py", OLD["verify-private.py"])
    assert install["units"] == {k:ref(STATE/k, OLD[k]) for k in (DISPATCH,COLLECTION)}
    assert old["handback_unit"] == DISPATCH and old["collection_unit"] == COLLECTION
    assert old["roster_release"] == ref(RUNTIME / ("dispatch-release-"+OLD_RELEASE+".json"),OLD_RELEASE)
    assert old["guarded_replay_profile"] == ref(RUNTIME/"profile.json",PROFILE)
    assert old["actor_source"] == ORIGINAL and old["verifier_cpus"] == [28,29]
    assert old["publication_authorized"] is install["publication_authorized"] is install["admission_issued"] is False
    return old


def successful_tests(doc):
    return {name for name, text in doc["additional_exact_tests"].items()
            if "test "+name+" ... ok" in text.splitlines() and "1 passed; 0 failed; 0 ignored" in text}


def mapped_rows(rows, before, descriptor, old_paths):
    """Translate every compiled input; preserve all previously published aliases."""
    paths = descriptor["paths"]
    assert paths.keys() == old_paths.keys() and len(paths) == 8
    assert before.keys() <= rows.keys()
    assert {name for name in before if rows[name] != before[name]} <= paths.keys()
    extra = set(rows) - before.keys()
    allowed = {
        N+"retained266_115167580.rs",
        "scripts/horizon_foundation_delivery247_20261124/epoch266_115167580_retained/contract.rs",
        "scripts/horizon_foundation_delivery247_20261124/epoch266_115167580_retained/production-contract.json",
        "scripts/horizon_foundation_delivery247_20261124/epoch266_115167580_retained/verify_private.py",
        SOURCE,
    }
    assert extra <= allowed and SOURCE in extra
    relocated = {paths[k]["compiled_copy"] if k in paths else k:d for k,d in rows.items()}
    assert len(relocated) == len(rows)
    inherited = {}
    for path, prior in old_paths.items():
        row = paths[path]
        copy = ALIAS if path == REGISTRY else path[:-3]+"_retained266_115167580.rs"
        assert row["compiled_copy"] == copy
        assert row["original_sha256"] == prior["original_sha256"]
        donor = N+"verification_handoff_retained230_after212_v1.rs" if path == REGISTRY else prior["compiled_copy"]
        assert row["donor_copy"] == donor
        if path in before:
            assert row["donor_sha256"] == before[path]
            assert row["compiled_sha256"] == rows[path]
        expected = {prior["donor_copy"]:prior["donor_sha256"],prior["compiled_copy"]:prior["compiled_sha256"]}
        expected[donor] = row["donor_sha256"]
        assert row["retained"] == expected
        for name,digest in expected.items():
            assert inherited.setdefault(name,digest) == digest
        for name,digest in ((path,row["original_sha256"]),(copy,row["compiled_sha256"]),*expected.items()):
            assert relocated.setdefault(name,digest) == digest
    return relocated,inherited


def qualify_controls(v,h,scope):
    checked(E230,E230_SHA)
    prior_actor = runpy.run_path(str(E230))
    gate = v["source_gate"]()
    git = gate["git"]
    tip = git("rev-parse","origin/account-updates").decode().strip()
    private,published = scope["private"],scope["published"]
    assert all(re.fullmatch("[a-f0-9]{40}",x) for x in (private,published,tip))
    assert git("show","-s","--format=%P",private).decode().strip() == PRIOR
    for low,high in ((private,published),(RESTORED,published),(published,tip)):
        git("merge-base","--is-ancestor",low,high)
    raw=git("show",private+":"+ALIASES)
    descriptor=json.loads(raw)
    assert descriptor["schema"] == "foundation-266-115167580-retained-source-mapping-v1"
    assert descriptor["private_donor"] == PRIOR and descriptor["controls230_restored"] == RESTORED
    assert descriptor["publication_authorized"] is descriptor["compiled"] is False
    for revision in {published,tip}:
        assert git("show",revision+":"+ALIASES) == raw
    paths = prior_actor["alias_rows"](git)
    builds = {kind:h["bound"](scope[kind]) for kind in ("native","fleet")}
    for kind,b in builds.items():
        before=h["bound"](ref(*DONORS[kind]))
        assert before["source_revision"] == PRIOR
        assert b["source_revision"] == private and b["tests_passed"] is True and b["publication_authorized"] is False
        assert b["artifact"] == h["reference"](b["artifact"]["path"])
        assert b["source_hashes"][SOURCE] == scope["actor"]["sha256"]
        assert b["source_hashes"][ORIGINAL] == OLD["verify-private.py"]
        assert re.fullmatch("[0-9a-f]{32}",b["invocation_id"]) and b["pid1_success"].startswith("s=")
        assert successful_tests(before) == before["additional_exact_tests"].keys()
        assert successful_tests(before) <= successful_tests(b)
        assert successful_tests(b) == b["additional_exact_tests"].keys()
        groups=b["per_depfile_source_hashes"]
        flattened={}
        for group in groups.values():
            for path,digest in group.items():assert flattened.setdefault(path,digest)==digest
        assert flattened == b["source_hashes"]
        expected,inherited=mapped_rows(b["source_hashes"],before["source_hashes"],descriptor,paths)
        gate["verify_rows"](before["source_hashes"],PRIOR)
        gate["verify_rows"](inherited,RESTORED)
        gate["verify_rows"](b["source_hashes"],private)
        for revision in {published,tip}:gate["verify_rows"](expected,revision)
    lib="libhorizon_singleton211_launch.d"
    assert builds["native"]["per_depfile_source_hashes"][lib] == builds["fleet"]["per_depfile_source_hashes"][lib]
    assert builds["native"]["invocation_id"] != builds["fleet"]["invocation_id"]
    assert SELECTOR in successful_tests(builds["native"])
    release=h["bound"](scope["roster_release"])
    assert release == dict(schema="foundation-private-verification-roster-release-v1",build=scope["native"],
        roster=builds["native"]["artifact"],source_revision=private,producer_admitted=False,publication_authorized=False)
    return release["roster"]


def validate_scope(scope,old):
    assert scope["schema"] == "foundation-epoch264-114149276-after212-dispatch-v1"
    assert scope["publication_authorized"] is scope["admission_issued"] is False
    assert scope["handback_unit"] == DISPATCH and scope["collection_unit"] == COLLECTION
    assert scope["verifier_unit"] == UNIT and scope["verifier_cpus"] == [28,29]
    assert scope["producer"] == "horizon-qualify-264-114149276-retained-disk-v3.service"
    assert scope["guarded_replay_profile"] == old["guarded_replay_profile"]
    assert scope["worker_scope"] == ref(STATE/"dispatch-scope.json",OLD["dispatch-scope.json"])
    assert scope["prior_installation"] == ref(STATE/"installation.json",OLD["installation.json"])
    assert scope["reader"] == old["reader"]
    assert scope["actor"]["path"] == str(NEW/"verify-private.py")


def installed(v,h,scope_ref):
    result=h["bound"](h["reference"](NEW/"installation.json"))
    scope=h["bound"](scope_ref)
    assert result["scope"] == scope_ref
    assert result["worker_scope"] == scope["worker_scope"] and result["prior_installation"] == scope["prior_installation"]
    assert result["actor"] == scope["actor"]
    assert result["publication_authorized"] is result["unit_started_by_operator"] is result["admission_issued"] is False
    for unit,folder in ((DISPATCH,NEW),(COLLECTION,STATE)):
        props=h["props"](unit,"LoadState,FragmentPath,DropInPaths,ExecStart")
        expected=result["units"][unit]
        assert h["reference"](folder/unit) == expected
        checked_unit_link(unit,folder,props["FragmentPath"],expected["sha256"])
        assert props["LoadState"] == "loaded" and not props["DropInPaths"]
        op="collect" if unit == COLLECTION else "dispatch "+scope_ref["sha256"]
        command=f"argv[]=/usr/bin/python3 -IB {folder/'verify-private.py'} {op} ;"
        assert props["ExecStart"].count("argv[]=") == 1
        assert props["ExecStart"].startswith("{ path=/usr/bin/python3 ; "+command)
    assert result["units"][COLLECTION] == ref(STATE/COLLECTION,OLD[COLLECTION])
    return result


def projected_controller(v,census):
    rows=census["checkpoint_227_controllers"]
    if rows and rows[0]["Id"]=="qa-227-checkpoint-98257605-retained-controller-v1.service":
        support=Path("/var/lib/jetstreamer/horizon227-98257605-verifier-projection-v1/verification-controller.py")
        checked(support,"9d7e2709f1a5a677e6125cb49383be12e0767b0dd34ee0d21bd599523a71b9ae")
        return runpy.run_path(str(support))["projected"](census)
    return v["projected_controller"](census)


def current_closure(v,h):
    closed=v["drained_inputs"]()
    registration=h["bound"](closed["registration"])
    watcher=h["bound"](closed["watcher"])
    assert registration["unit"] == v["PRODUCER"] and registration["profile"] == ref(RUNTIME/"profile.json",PROFILE)
    assert watcher["registration"] == closed["registration"]
    assert watcher["watcher"]["OnSuccess"] == DISPATCH
    assert watcher["private_verification_installed"] == ref(STATE/"installation.json",OLD["installation.json"])
    assert h["bound"](closed["terminal"])["invocation_id"] == registration["invocation_id"]
    return closed


def checked_unit_link(unit, directory, fragment, expected):
    """Bind both possible PID 1 spellings to one direct root-owned unit link."""
    link = Path("/run/systemd/system") / unit
    target = directory / unit
    assert fragment in (str(link), str(target))
    assert link.parent.resolve(strict=True) == link.parent and directory.resolve(strict=True) == directory
    parent = directory.lstat()
    assert stat.S_ISDIR(parent.st_mode) and stat.S_IMODE(parent.st_mode) == 0o555
    assert (parent.st_uid, parent.st_gid) == (0, 0)
    initial = link.lstat()
    declared = os.readlink(link)
    resolved = link.resolve(strict=True)
    meta = target.lstat()
    validate_unit_link(link, target, initial, declared, resolved, meta, Path(fragment).stat(),
                       hashlib.sha256(target.read_bytes()).hexdigest(), expected)
    final = link.lstat()
    assert os.path.samestat(initial, final) and initial.st_ctime_ns == final.st_ctime_ns
    after = target.lstat()
    assert os.path.samestat(meta, after) and meta.st_ctime_ns == after.st_ctime_ns
    assert os.path.samestat(parent, directory.lstat())
    assert os.path.samestat(meta, link.stat())


def validate_unit_link(link, target, entry, declared, resolved, meta, fragment_meta, actual, expected):
    assert link.parent == Path("/run/systemd/system") and link.name == target.name
    assert stat.S_ISLNK(entry.st_mode) and stat.S_IMODE(entry.st_mode) == 0o777
    assert (entry.st_uid, entry.st_gid, entry.st_nlink) == (0, 0, 1)
    assert declared == str(target) and resolved == target
    assert stat.S_ISREG(meta.st_mode) and stat.S_IMODE(meta.st_mode) == 0o444
    assert (meta.st_uid, meta.st_gid, meta.st_nlink) == (0, 0, 1)
    assert os.path.samestat(meta, fragment_meta) and actual == expected



def dispatch(digest):
    v = original()
    h = v["helper"]()
    scope_ref = ref(NEW / "dispatch-scope.json", digest)
    scope = h["bound"](scope_ref)
    actor = h["reference"](Path(__file__).resolve())
    assert actor == scope["actor"]
    old=preserved(h)
    validate_scope(scope,old)
    roster_bin=qualify_controls(v,h,scope)
    installation=installed(v,h,scope_ref)
    owner=h["verify_owner"](DISPATCH,"35",1<<30)
    closed=current_closure(v,h)
    dispatch_ref=h["publish"](NEW/f"dispatch-{owner['InvocationID']}.json",dict(
        owner=owner,closure=closed,actor=actor,scope=scope_ref,publication_authorized=False))
    s = v["plan"]()
    assert old["reader"] == s["reader"]
    shared = h["support_tools"]()
    project, held_receiver_ram = lambda census:projected_controller(v,census), v["held_receiver_ram"]
    PRODUCER, WATCHER, GUARD, ARCHIVE = (v[k] for k in ("PRODUCER", "WATCHER", "GUARD", "ARCHIVE"))
    with v["admission_census"](h, roster_bin) as (reply, census):
        assert installed(v, h, scope_ref) == installation
        assert current_closure(v,h) == closed
        h["drained"](UNIT)
        h["drained"](COLLECTION)
        preserved(h)
        assert census["verification_handoffs"][DISPATCH] == dispatch_ref
        owner_snapshot,controller_identity=project(census)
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
                     hard_ram=cap["host_total_memory_bytes"]-cap["required_hard_memory_bytes"]-ram-(5<<30),
                     available_ram=min(mem,cap["available_memory_bytes"])-cap["required_remaining_memory_bytes"]-ram-(5<<30))
        assert min(margins.values())>=0,margins
        shared["assert_same_running"](owners,census)
        assert project(census)[1]==controller_identity
        assert h["reference"](RUNTIME / "terminal.json") == closed["terminal"]
        assert h["reference"](NEW / "dispatch-scope.json") == scope_ref
        assert h["reference"](scope["roster_release"]["path"]) == scope["roster_release"]
        assert h["verify_owner"](DISPATCH, "35", 1 << 30) == owner
        assert 0 <= time.time() - census["recorded_unix_seconds"] <= 90
        preserved(h)
        assert h["reference"](STATE / "dispatch-scope.json") == scope["worker_scope"]
        assert h["reference"](RUNTIME / f"dispatch-release-{OLD_RELEASE}.json") == old["roster_release"]
        fit = dict(controller227=controller_identity, ram_custody=mounts, additional_mount_ram_bytes=mount_ram,
                   census=reply, roster_release=scope["roster_release"], verification_roster=scope["native"],
                   fleet=scope["fleet"], margins=margins, owners=owners, supplemental=extra, cpus=sorted(cpu),
                   siblings=[92,93], memory_bytes=5<<30, evidence_bytes=EVIDENCE)
        a = h["publish"](STATE / "admission.json", dict(actor=old["actor"], terminal=closed["terminal"],
            closure=closed, verifier=s["reader"], dispatch=dispatch_ref, scope=scope["worker_scope"],
            joint_scope=scope_ref, fit=fit, publication_authorized=False))
        opts=("AllowedCPUs=28-29","CPUAffinity=28-29","MemoryMax=5G","MemorySwapMax=0","TasksMax=48","RuntimeMaxSec=3600",
              "KillMode=control-group","OOMPolicy=kill","ProtectSystem=strict","ProtectHome=read-only","PrivateNetwork=yes","NoNewPrivileges=yes",
              "UMask=0077","LimitFSIZE=24M","Restart=no",f"OnSuccess={COLLECTION}",f"ReadWritePaths={STATE}",
              "CapabilityBoundingSet=CAP_DAC_OVERRIDE","AmbientCapabilities=CAP_DAC_OVERRIDE")
        h["run"]("systemd-run","--quiet","--service-type=exec","--unit="+UNIT,*("--property="+v for v in opts),"--","/usr/bin/python3","-IB",old["actor"]["path"],"verify",a["sha256"])
        return dict(admission=a,owner=h["props"](UNIT,"Id,InvocationID,MainPID,AllowedCPUs,MemoryMax"),collection=COLLECTION)


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 3 or sys.argv[1] != "dispatch" or not re.fullmatch("[0-9a-f]{64}", sys.argv[2]):
        raise SystemExit("expected dispatch SCOPE_SHA256 with assertions enabled")
    print(json.dumps(dispatch(sys.argv[2]),sort_keys=True))
