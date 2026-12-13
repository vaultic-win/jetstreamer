"""Dispatch the original 99698428 verifier using the E212 and E253 controls."""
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
STATE = V / "horizon230-99698428-retained-private-verification-v2"
JOINT = V / "horizon230-99698428-retained-joint-dispatch-v1"
NEW = V / "horizon230-99698428-retained-after212-dispatch-v1"
RUNTIME = V / "horizon230-99698428-retained-disk-dec12-v2"
DISPATCH = "foundation-230-99698428-retained-verification-dispatch-v2.service"
COLLECTION = "foundation-230-99698428-retained-verification-collect-v2.service"
UNIT = "qa-foundation-230-99698428-retained-private-verification-v2.service"
JOINT_SOURCE = "scripts/horizon_foundation_delivery247_20261124/epoch230_99698428_joint/dispatch.py"
SOURCE = "scripts/horizon_foundation_delivery247_20261124/epoch230_99698428_after212/dispatch.py"
ORIGINAL = JOINT_SOURCE.replace("_joint/dispatch.py", "_retained_v3/verify_private.py")
SELECTOR = "native262::foundation_roster::verification_handoff::tests::retained230_after212_dispatch_preserves_both_dispatchers_and_original_worker"
JOINT_SELECTOR = "native262::foundation_roster::verification_handoff::tests::retained230_joint_dispatch_preserves_original_worker_and_collect"
FLAG_SELECTOR = "native262::foundation_roster::roster_tests::startup264_production_cli_dispatch_preserves_retry_and_rejects_unknown"
PRODUCER_IID = "3f780e3592e74c52b5a00d43f6e3ca02"
WATCHER_IID = "b72c3217ece647b3a7fe8da0f9cb9a56"
GATE = "e8ba527851a7ba972c1656d373ceefeebb0c85ebf93dd49a56a33d37de7d18f4"
REGISTRATION = "bce15d953843a6b20afbf74870cb60fa2f620c955d1f188d7d635e540f6722e5"
WATCH = "8a9d8926e1d33b3ee834590bfa1e54eed2ceab679118aca66f30f7a1ac257245"
RELEASE = "0330a49e5dc9ecd7f1b951c315f964434d39a8e4dc731fc16f205c44e32bc753"
COLLECTOR = "dc99be7c8c5cebfbc25de61fee3fded132e17658f471bfe5b1dd3d155a2a9097"
PRIOR_BUILD = "ddefcbe91f9987f8fbe0a0a6ea7aa18786264712"
PRIOR_RESTORED = "985ced9abacd882aa8fc4c256f1cefef150ba65a"
DELIVERY = "07acf786e60b46e32edc11dde81a2fd270dcbd55"
ALIASES = "scripts/horizon_foundation_delivery247_20261124/epoch212_91685157_retained/aliases.json"
ALIASES_SHA = "8f3c603a2ec2e5b4f8018b71ed3ffd6a9b7c447307672021594a7f9f98326c45"
NATIVE = "tools/singleton211-launch/src/native262/foundation_roster/"
REGISTRY = NATIVE + "verification_handoff.rs"
ALIAS = NATIVE + "verification_handoff_retained230_after212_v1.rs"
DONOR = "horizon212-91685157-controls-v1018-dec12-v1-"
PRIOR_ACCEPTED = {
    "native": "75935ce41f4ed5febc06f7e3e82f2140d57598abf60bcef55e84d641890bb260",
    "fleet": "6d0df277a72b996c33fc9809eec5b4eed424aed980335a3e27de9ccae51db3c8",
}
PRIOR_RELEASE = "dd81c4e8f23efc46c282c14edd3755a62d6f82453709eda74fd1d047dae0a21a"
JOINT_FILES = {
    "verify-private.py": "62b20d91c3ddf480b1cb26fb5e4f98ed38b31854588fc7025119aff6552ad1ab",
    "dispatch-scope.json": "a629409d3e6fbe4f7df395a95955078653ed5deca409f76a1921036334dde21d",
    "source-gate.py": GATE,
    DISPATCH: "45b1b102fe1491efbd5f84b27ba73c00d0e088bc68f6871a0cd4084b953cd698",
    "installation.json": "242d38a095cce2bfc67ff764b18fbbba9d8684cf6b2524b5556682114e8614b9",
    "verified-installation.json": "41c4992209c3a785d32ef30f137dbab57a9c14b1603669dd573b0b654298d944",
    "deployment-seal-receipt.json": "07db576421f1a29f8388cdaba87a1a212d957149f9dec58ffdaf3ef54478ca0a",
    "SHA256SUMS": "5326589855da46b209fbbd0382a50b3d36f9293e3b73ef365b8ae75ce343279c",
}
V2 = {
    "verify-private.py": "87184ced27237dc16c3bd85c6198c9664df36c133f5032c0024e760ff7c7d73b",
    "dispatch-scope.json": "a04a1f3d8e32a99d09c54644159f5766bb16d1a6b76f6e11812776be47f0d859",
    COLLECTION: "8db5e217abb0436b48ceb701eab2f87f8c2d64c2376032984982e110db55d112",
    DISPATCH: "8f05c0202f92573f82980be21330507d50b44fd4591ca364f4bbf3083db2dd11",
    "installation.json": "9b1354b06a2cdbf2a3fecf07a1077eddfbbb802715d6166f09621af7bea3b6aa",
    "deployment-seal-receipt.json": "9cc31a254b590d0fad92fa7fe60ab19d39f9dbbb0094da42ee36106ee0d8c124",
    "SHA256SUMS": "e7cce79f0de8aa43df90e9915db3e6b8c7ceec1a080f4929715e334b7d09d6bf",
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
    checked(actor, V2[actor.name])
    return runpy.run_path(str(actor))


def unused():
    for folder, members in ((STATE, V2), (JOINT, JOINT_FILES)):
        assert {p.name for p in folder.iterdir()} == members.keys()
        for name, digest in members.items():
            checked(folder / name, digest)


def joint_ref(name):
    return ref(JOINT / name, JOINT_FILES[name])


def previous_joint(h):
    confirmation = h["bound"](joint_ref("verified-installation.json"))
    installation = h["bound"](joint_ref("installation.json"))
    scope = h["bound"](joint_ref("dispatch-scope.json"))
    assert confirmation["installation"] == joint_ref("installation.json")
    assert confirmation["switched"] is confirmation["original_link_retained"] is confirmation["original_files_unchanged"] is True
    for doc in (confirmation, installation):
        assert doc["publication_authorized"] is doc["admission_issued"] is doc["unit_started_by_operator"] is False
        assert doc["scope"] == joint_ref("dispatch-scope.json")
        assert doc["seal"] == joint_ref("deployment-seal-receipt.json")
        assert doc["prior_installation"] == ref(STATE / "installation.json", V2["installation.json"])
        assert doc["worker_scope"] == scope["worker_scope"] == ref(STATE / "dispatch-scope.json", V2["dispatch-scope.json"])
        assert doc["registration"] == scope["registration"] == ref(RUNTIME / "cadence-registration.json", REGISTRATION)
        assert doc["watcher"] == scope["watcher"] == ref(RUNTIME / "terminal-watcher.json", WATCH)
    assert installation["actor"] == scope["actor"] == joint_ref("verify-private.py")
    assert installation["units"] == {DISPATCH: joint_ref(DISPATCH), COLLECTION: ref(STATE / COLLECTION, V2[COLLECTION])}
    assert scope["handback_unit"] == DISPATCH and scope["collection_unit"] == COLLECTION
    return installation


def prior(v, h):
    unused()
    previous_joint(h)
    scope = checked(STATE / "dispatch-scope.json", V2["dispatch-scope.json"])
    old = h["bound"](scope)
    reg = h["bound"](ref(RUNTIME / "cadence-registration.json", REGISTRATION))
    watcher = h["bound"](ref(RUNTIME / "terminal-watcher.json", WATCH))
    assert old["producer"] == v["PRODUCER"] == reg["unit"]
    assert reg["invocation_id"] == PRODUCER_IID and watcher["watcher"]["InvocationID"] == WATCHER_IID
    assert watcher["watcher"]["OnSuccess"] == old["handback_unit"] == DISPATCH
    assert old["collection_unit"] == COLLECTION and old["verifier_cpus"] == [38, 39]
    assert watcher["registration"] == ref(RUNTIME / "cadence-registration.json", REGISTRATION)
    install_ref = ref(STATE / "installation.json", V2["installation.json"])
    assert watcher["private_verification_installed"] == install_ref
    install = h["bound"](install_ref)
    assert install["scope"] == scope and install["actor"] == old["actor"]
    assert install["units"] == {k: ref(STATE / k, V2[k]) for k in (DISPATCH, COLLECTION)}
    assert install["source_revision"] == old["actor_revision"]
    assert install["admission_issued"] is install["publication_authorized"] is False
    assert "private_verification_installed" not in reg and "dispatch_release" not in reg
    assert old["actor"] == ref(STATE / "verify-private.py", V2["verify-private.py"])
    assert old["actor_source"] == ORIGINAL and old["publication_authorized"] is False
    assert old["guarded_replay_profile"] == reg["profile"] == h["reference"](RUNTIME / "profile.json")
    assert old["roster_release"] == ref(RUNTIME / f"dispatch-release-{RELEASE}.json", RELEASE)
    release = h["bound"](old["roster_release"])
    assert release["native_builds"]["collector"]["sha256"] == COLLECTOR
    assert release["retained230_99698428"]["collector"] == watcher["artifact"]
    assert release["retained230_99698428"]["profile"] == reg["profile"]
    assert release["boot_id"] and old["schema"] == "foundation-epoch230-99698428-private-verification-scope-v1"
    assert old["reader"]["sha256"] == "123872884e702f43e6f756842aa84e6fdb47547e53fb5f4d56697c877338242a"
    assert release["native_builds"]["roster"] == old["verification_roster"]
    assert release["publication_authorized"] is False
    return old, release


def validate_pair(scope, builds, release):
    assert scope["schema"] == "foundation-epoch230-99698428-after212-dispatch-v1"
    assert scope["publication_authorized"] is False and scope["admission_issued"] is False
    assert scope["handback_unit"] == DISPATCH and scope["collection_unit"] == COLLECTION
    assert scope["worker_scope"] == ref(STATE / "dispatch-scope.json", V2["dispatch-scope.json"])
    assert scope["registration"] == ref(RUNTIME / "cadence-registration.json", REGISTRATION)
    assert scope["watcher"] == ref(RUNTIME / "terminal-watcher.json", WATCH)
    assert scope["previous_dispatch"] == joint_ref("verified-installation.json")
    assert scope["previous_release"] == ref(V / (DONOR + "native") / "native-roster-release.json", PRIOR_RELEASE)
    assert scope["actor"]["path"] == str(NEW / "verify-private.py")
    assert scope["verifier_unit"] == UNIT and scope["verifier_cpus"] == [38, 39]
    assert scope["producer"] == "horizon-qualify-230-99698428-retained-disk-v2.service"
    assert scope["guarded_replay_profile"] == ref(RUNTIME / "profile.json",
        "5aaffe46184e6e7029c1b3931306f4fbc432b2623115731a6618d24e53cbf560")
    assert release["schema"] == "foundation-private-verification-roster-release-v1"
    assert release["producer_admitted"] is release["publication_authorized"] is False
    assert release["build"] == scope["native"] and release["roster"] == builds["native"]["artifact"]
    assert scope["previous"] == {k: ref(V / (DONOR + k) / "accepted-build.json", digest)
                                  for k, digest in PRIOR_ACCEPTED.items()}
    for role in ("native", "fleet"):
        b = builds[role]
        assert b["source_revision"] == release["source_revision"] == scope["private"]
        assert b["tests_passed"] is True and b["publication_authorized"] is False
        assert b["source_hashes"][SOURCE] == scope["actor"]["sha256"]
        assert b["source_hashes"][JOINT_SOURCE] == JOINT_FILES["verify-private.py"]
        assert b["source_hashes"][ORIGINAL] == V2["verify-private.py"]
        assert re.fullmatch("[a-f0-9]{32}", b["invocation_id"]) and b["pid1_success"].startswith("s=")
    lib = "libhorizon_singleton211_launch.d"
    assert builds["native"]["per_depfile_source_hashes"][lib] == builds["fleet"]["per_depfile_source_hashes"][lib]
    for selector in (SELECTOR, JOINT_SELECTOR, FLAG_SELECTOR,
                     "native262::foundation_roster::verification_handoff::tests::retained_212_91685157_verifier_prices_the_exact_chain",
                     "native262::foundation_roster::retained212_91685157::tests::retained_212_91685157_validates_actual_replay_inputs",
                     "native262::foundation_roster::publication253::tests::exact_capacity",
                     "native262::foundation_roster::publication253::tests::publisher_only"):
        result = builds["native"]["additional_exact_tests"][selector]
        assert "test " + selector + " ... ok" in result.splitlines() and "1 passed; 0 failed; 0 ignored" in result


def alias_rows(git):
    body = git("show", PRIOR_BUILD + ":" + ALIASES)
    assert hashlib.sha256(body).hexdigest() == ALIASES_SHA
    descriptor = json.loads(body)
    assert descriptor["delivery_revision"] == DELIVERY
    paths = descriptor["paths"]
    assert len(paths) == 8 and paths[REGISTRY]["compiled_copy"] == NATIVE + "verification_handoff_delivery253_retained212_v1.rs"
    return paths


def translated_rows(role, build, before, paths):
    assert role in ("native", "fleet") and before["source_revision"] == PRIOR_BUILD
    assert before["tests_passed"] is True and before["publication_authorized"] is False
    rows, prior = build["source_hashes"], before["source_hashes"]
    assert rows.keys() == prior.keys() | {SOURCE} and SOURCE not in prior
    assert len(rows) == (330 if role == "native" else 703)
    assert {name for name, digest in prior.items() if rows[name] != digest} == {REGISTRY}
    assert rows[ORIGINAL] == V2["verify-private.py"] and rows[JOINT_SOURCE] == JOINT_FILES["verify-private.py"]
    assert ALIAS not in rows and ALIAS not in {r["compiled_copy"] for r in paths.values()}
    assert build["per_depfile_source_hashes"].keys() == before["per_depfile_source_hashes"].keys()
    for name, group in before["per_depfile_source_hashes"].items():
        expected = dict(group)
        if REGISTRY in expected:
            expected.update({REGISTRY: rows[REGISTRY], SOURCE: rows[SOURCE]})
        assert build["per_depfile_source_hashes"][name] == expected
    assert rows == {p: d for group in build["per_depfile_source_hashes"].values() for p,d in group.items()}
    relocated = {paths[k]["compiled_copy"] if k in paths else k: d for k,d in prior.items()}
    assert len(relocated) == len(prior)
    for path, row in paths.items():
        if path in prior:
            assert row["compiled_sha256"] == prior[path]
        for key, digest in ((path, row["original_sha256"]), (row["donor_copy"], row["donor_sha256"]),
                            (row["compiled_copy"], row["compiled_sha256"])):
            assert relocated.setdefault(key, digest) == digest
    relocated.update({ALIAS: rows[REGISTRY], SOURCE: rows[SOURCE], ALIASES: ALIASES_SHA})
    return relocated


def verify_pair_source(gate, role, build, before, published, tip):
    """Preserve all E212 and E253 bindings and add one dispatcher and its exact registry copy."""
    git = gate["git"]
    private = build["source_revision"]
    assert all(re.fullmatch("[0-9a-f]{40}", revision) for revision in (private, published, tip))
    assert git("show", "-s", "--format=%P", private).decode().strip() == PRIOR_BUILD
    assert git("show", "-s", "--format=%P", published).decode().strip() == private
    for low, high in ((PRIOR_RESTORED, tip), (published, tip), (DELIVERY, tip)):
        git("merge-base", "--is-ancestor", low, high)
    assert set(git("diff", "--name-only", PRIOR_BUILD, private).decode().splitlines()) == {SOURCE, REGISTRY}
    assert set(git("diff", "--name-only", PRIOR_RESTORED, published).decode().splitlines()) == {
        ALIAS, SOURCE, str(Path(SOURCE).with_name("dispatch-relocations.json"))}
    paths = alias_rows(git)
    relocated = translated_rows(role, build, before, paths)
    gate["verify_rows"](before["source_hashes"], PRIOR_BUILD)
    gate["verify_rows"](build["source_hashes"], private)
    for rev in {published, tip}:
        gate["verify_rows"](relocated, rev)
    return private


def qualify(v, h, scope, gate):
    old, prior_release = prior(v, h)
    assert prior_release["boot_id"] == Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    assert old["reader"] == scope["reader"]
    builds = {k:h["bound"](scope[k]) for k in ("native", "fleet")}
    release = h["bound"](scope["roster_release"])
    validate_pair(scope, builds, release)
    prior_release = h["bound"](scope["previous_release"])
    assert prior_release["source_revision"] == PRIOR_BUILD and prior_release["build"] == scope["previous"]["native"]
    tip = v["git"]("rev-parse", "origin/account-updates").decode().strip()
    for kind, build in builds.items():
        expected = V / (DONOR + kind) / "accepted-build.json"
        assert scope["previous"][kind] == h["reference"](expected)
        prior_build = h["bound"](scope["previous"][kind])
        assert verify_pair_source(gate, kind, build, prior_build, scope["published"], tip) == scope["private"]
        assert build["artifact"] == h["reference"](build["artifact"]["path"])
    return release["roster"], old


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


def unit_properties(properties, unit, scope_sha=None):
    assert properties["LoadState"] == "loaded" and properties["DropInPaths"] == ""
    assert properties["FragmentPath"] in (str(STATE/unit), str(Path("/run/systemd/system")/unit))
    assert unit in (DISPATCH, COLLECTION)
    args = 'collect' if unit == COLLECTION else 'dispatch '+scope_sha
    command = f"argv[]=/usr/bin/python3 -IB {STATE/'verify-private.py'} {args} ;"
    assert properties["ExecStart"].count("argv[]=") == 1
    assert properties["ExecStart"].startswith("{ path=/usr/bin/python3 ; "+command)


def installed(v, h, scope_ref):
    result = h["bound"](h["reference"](NEW / "installation.json"))
    assert result["previous_dispatch"] == joint_ref("verified-installation.json")
    previous = previous_joint(h)
    assert result["previous_link"] == previous["replacement_link"]
    assert result["collection_link"] == previous["collection_link"]
    assert result["worker_scope"] == ref(STATE / "dispatch-scope.json", V2["dispatch-scope.json"])
    assert result["prior_installation"] == ref(STATE / "installation.json", V2["installation.json"])
    assert result["units"][COLLECTION] == ref(STATE / COLLECTION, V2[COLLECTION])
    assert result["scope"] == scope_ref and result["registration"] == ref(RUNTIME / "cadence-registration.json", REGISTRATION)
    assert not result["publication_authorized"] and not result["unit_started_by_operator"]
    for unit, folder in ((DISPATCH, NEW), (COLLECTION, STATE)):
        props = h["props"](unit, "LoadState,FragmentPath,DropInPaths,ExecStart")
        expected = result["units"][unit]
        assert h["reference"](folder / unit) == expected
        checked_unit_link(unit, folder, props["FragmentPath"], expected["sha256"])
        if unit == COLLECTION:
            unit_properties(props, unit)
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
    owner = h["verify_owner"](DISPATCH, "45", 1 << 30)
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
        cpu={38,39};excluded={38,39,102,103}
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
        assert h["verify_owner"](DISPATCH, "45", 1 << 30) == owner
        assert 0 <= time.time() - census["recorded_unix_seconds"] <= 90
        unused()
        assert h["reference"](STATE / "dispatch-scope.json") == scope["worker_scope"]
        assert h["reference"](RUNTIME / f"dispatch-release-{RELEASE}.json") == old["roster_release"]
        fit = dict(controller227=controller_identity, ram_custody=mounts, additional_mount_ram_bytes=mount_ram,
                   census=reply, roster_release=scope["roster_release"], verification_roster=scope["native"],
                   fleet=scope["fleet"], margins=margins, owners=owners, supplemental=extra, cpus=sorted(cpu),
                   siblings=[102,103], memory_bytes=5<<30, evidence_bytes=EVIDENCE)
        a = h["publish"](STATE / "admission.json", dict(actor=old["actor"], terminal=closed["terminal"],
            closure=closed, verifier=s["reader"], dispatch=dispatch_ref, scope=scope["worker_scope"],
            joint_scope=scope_ref, fit=fit, publication_authorized=False))
        opts=("AllowedCPUs=38-39","CPUAffinity=38-39","MemoryMax=5G","MemorySwapMax=0","TasksMax=48","RuntimeMaxSec=6600",
              "KillMode=control-group","OOMPolicy=kill","ProtectSystem=strict","ProtectHome=read-only","PrivateNetwork=yes","NoNewPrivileges=yes",
              "UMask=0077","LimitFSIZE=24M","Restart=no",f"OnSuccess={COLLECTION}",f"ReadWritePaths={STATE}",
              "CapabilityBoundingSet=CAP_DAC_OVERRIDE","AmbientCapabilities=CAP_DAC_OVERRIDE")
        h["run"]("systemd-run","--quiet","--service-type=exec","--unit="+UNIT,*("--property="+v for v in opts),"--","/usr/bin/python3","-IB",old["actor"]["path"],"verify",a["sha256"])
        return dict(admission=a,owner=h["props"](UNIT,"Id,InvocationID,MainPID,AllowedCPUs,MemoryMax"),collection=COLLECTION)


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 3 or sys.argv[1] != "dispatch" or not re.fullmatch("[0-9a-f]{64}", sys.argv[2]):
        raise SystemExit("expected dispatch SCOPE_SHA256 with assertions enabled")
    print(json.dumps(dispatch(sys.argv[2]),sort_keys=True))
