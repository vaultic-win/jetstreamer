"""Admit the Foundation-only epoch 296 prefix selector against the exact v2 holder."""
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import runpy
import shutil
import stat
import sys
import tempfile
import time

BASE = Path("/var/lib/jetstreamer")
STATE = BASE / "horizon296-retained-prefix-selection-v3"
HOLDER_STATE = BASE / "horizon296-retained-prefix-restore-v2"
MOUNT = Path("/run/foundation-296-retained-prefix-v2")
BUILD = BASE / "horizon296-long-prefix-linked-build-v1"
RELEASE = BASE / "horizon-foundation-keeper266-prefix296-fleet-v1"
CONTROL = BASE / "horizon-seven-publication-controller-v222"
BASE_ENTRY = CONTROL / "foundation_keeper266_prefix296_cadence.py"
CHILD_RELEASE = BASE / "horizon227-98233224-retained-fleet-v1"
CHILD_BUILD = BASE / "horizon227-98233224-retained-linked-controls-v4"
CHILD_ENTRY = CONTROL / "epoch227_98233224_retained_cadence.py"
CHILD_CYCLE = CONTROL / "cycle-epoch227-98233224-retained-v1.py"
CHILD_QUALIFIER = "qa-foundation-227-98233224-retained-same-cutoff-v1.service"
CHILD_BUILDER = "qa-foundation-227-98233224-retained-linked-controls-v4.service"
CHILD_SCHEMA = "foundation-epoch227-98233224-retained-fleet-release-v1"
CHILD_DRAIN_SHA = "665e675fb1cf4832a3ecf99f11f244ce01d0832f223f862aad5afe4a289a9e64"
CHILD_REVISION = "e1b9f9c26991fb8d1116e27f2b009203b1821020"
CHILD_ENTRY_SHA = "bc93120a083c2a7d6a219d4d5315c2f96b1105400ec768269d3a8852e61839c8"
CADENCE_REPAIRS = (
    {
        "root": BASE / "horizon227-98233224-retained-cadence-repair-v2",
        "entry": CONTROL / "epoch227_98233224_retained_cadence_v2.py",
        "cycle": CONTROL / "cycle-epoch227-98233224-retained-v2.py",
        "schema": "foundation-epoch227-98233224-retained-cadence-repair-v2",
        "acceptance_sha": "bdeb8cd7f0ce0d94c12824f275b2ff9f85ba97acc3690f38a73c6862a1d07ee4",
        "installation_sha": "82ec31bf64fc7d54b69dabe3a1c01bb752bfb8ece6d52d60564a31ef1d022818",
    },
    {
        "root": BASE / "horizon227-98233224-retained-observer-v3",
        "entry": CONTROL / "epoch227_98233224_retained_cadence_v3.py",
        "cycle": CONTROL / "cycle-epoch227-98233224-retained-v3.py",
        "schema": "foundation-epoch227-98233224-retained-observer-v3",
        "acceptance_sha": "8e5d4f94bf87332d4c41168633c1fec3e415f2641b2f880faca51f1e6a2d24c9",
        "installation_sha": "15304285fc72ccf60d21d2b8c0465932bdc7d621a1339fa30372487fb42e1e3c",
    },
)
RECOVERY_CYCLE_REPAIR = {
    "root": BASE / "horizon-foundation-v856-native-recovery-v2",
    "entry": CONTROL / "foundation_v856_native_recovery_v2.py",
    "cycle": CONTROL / "cycle-foundation-v856-native-recovery-v2.py",
    "schema": "foundation-v856-native-recovery-v2-release-v1",
    "installation_schema": "foundation-v856-native-recovery-installation-v2",
    "acceptance_sha": "3f179d8e1e103721cf9cd334886624235425d1344b04a5c27ef3a4241172ca13",
    "installation_sha": "68574e600916fcb99736ada985bdafb56d463e3cd37a7e3a480766d54a00c416",
}
V858_CYCLE_REPAIR = {
    "root": BASE / "horizon-foundation-v858-native-recovery-v2",
    "entry": CONTROL / "foundation_v858_native_recovery_v2.py",
    "cycle": CONTROL / "cycle-foundation-v858-native-recovery-v2.py",
    "schema": "foundation-v858-native-recovery-v2-release-v1",
    "acceptance_sha": "1c03e1966cb315901182840260463afa776c0b9950357889cbfc419ea214b631",
    "installation_sha": "1b898299e4dbb464bee468ef57a96e55bddec3146b6c95b09a61657c99bc50bf",
}
NATIVE_DESCENDANTS = (
    {
        "root": BASE / "horizon-foundation-v856-native-recovery-v1",
        "entry": CONTROL / "foundation_v856_native_recovery.py",
        "cycle": CONTROL / "cycle-foundation-v856-native-recovery-v1.py",
        "schema": "foundation-v856-native-recovery-release-v1",
        "installation_schema": "foundation-v856-native-recovery-installation-v1",
        "acceptance_sha": "a9b8c06bb44118b1cf78441907c7f1ebae879778966bc0bfd00493525d5ece23",
        "installation_sha": "8a1ec588ab14f7d580d5f982c1ac55f8f05ed1d046e17333b846bea3484e5f1d",
        "build_root": BASE / "horizon-foundation-v856-native-recovery-build-v1",
        "build_schema": "foundation-v856-native-recovery-build-v1",
        "build_revision": "067c6e84bd0bcce52357fe74132f4abadfa16de7",
        "builder": "qa-foundation-v856-native-recovery-build-v1.service",
        "qualifier": "qa-foundation-v856-native-recovery-reconcile-v1.service",
    },
    {
        "root": BASE / "horizon266-window-115114663-retained-fleet-v1",
        "entry": CONTROL / "epoch266_115114663_cadence.py",
        "cycle": CONTROL / "cycle-epoch266-115114663-retained-v1.py",
        "schema": "foundation-epoch266-window-115114663-retained-fleet-release-v1",
        "installation_schema": "foundation-epoch266-115114663-installation-v1",
        "entry_sha": "2c49fab463a2b07f9ce5d7d21030eb1e807fcf3f6f90d1d5026b8aa86e64faf0",
        "acceptance_sha": "cf6c1a531333fef26c8cc290da26de416b7d9d0757fd17a397f3aa167ca50c74",
        "installation_sha": "6511506cf7784cbe3168b794844affb104ba5d9a380724076a0d56c863d3de66",
        "build_root": BASE / "horizon266-115114663-linked-controls-v2",
        "build_schema": "foundation-epoch266-115114663-linked-controls-result-v1",
        "build_revision": "5fc4c639b49ab59f1c7d43e61c50c25f80316878",
        "builder": "qa-foundation-266-115114663-linked-controls-v2.service",
        "qualifier": "qa-foundation-266-115114663-same-cutoff-v2.service",
    },
    {
        "root": BASE / "horizon229-98977566-trace-fleet-v1",
        "entry": CONTROL / "epoch229_98977566_trace_cadence.py",
        "cycle": CONTROL / "cycle-epoch229-98977566-trace-v1.py",
        "schema": "foundation-epoch229-98977566-trace-fleet-release-v1",
        "entry_sha": "7a16fcca356079537b2e0e7ce922591b223ebc26b36b54c3730aa32fda06f31e",
        "acceptance_sha": "af924ea6d04f0f9ab937af8214750c987ba888493e14584df5cde668406e848b",
        "installation_sha": "0fff5b75b886bc943aa792c76cc3f228a4658724be8153c781cad93032ab434b",
        "build_root": BASE / "horizon229-98977566-trace-linked-controls-v2",
        "build_schema": "foundation-epoch229-98977566-trace-linked-controls-result-v1",
        "build_revision": "eca0a3de63ab5cc5b3dac109f13f0c4b856f8e5c",
        "builder": "qa-foundation-229-98977566-trace-linked-controls-v2.service",
        "qualifier": "qa-foundation-229-98977566-trace-same-cutoff-v2.service",
    },
    {
        "root": BASE / "horizon-foundation-v858-native-recovery-v1",
        "entry": CONTROL / "foundation_v858_native_recovery.py",
        "cycle": CONTROL / "cycle-foundation-v858-native-recovery-v1.py",
        "schema": "foundation-v858-native-recovery-release-v1",
        "cutoff_schema": "foundation-v858-native-recovery-qualification-v1",
        "observer_sha": "8adb4e696f4bdd9cc812a0075ed027550b4ef5687447869ec63eb603ba9bef39",
        "acceptance_sha": "ba18a00c043fece0165189829934b17480a813fa03e79bc30963af070ab146f3",
        "installation_sha": "6f9871e90ba135ba10ebee8f5e09c31ae8028451843b3709b6de3358d2db801d",
        "build_root": BASE / "horizon-foundation-v858-native-recovery-build-v1",
        "build_schema": "foundation-v858-native-recovery-build-v1",
        "build_revision": "d2d3a7bf146ccedc502715e5e4d7933ba6dd92d3",
        "builder": "qa-foundation-v858-native-recovery-build-v1.service",
        "qualifier": "qa-foundation-v858-saved-fleet-reconcile-v1.service",
    },
)
PREFIX_COMPILED_SOURCES = {
    "tools/singleton211-launch/src/native262/foundation_roster/holding296_prefix_selection.rs":
        "97d92e4ccbe197fc7bde4ef7e48bedb5b2ae19fd7cb62769e9e118c39303518a",
    "tools/singleton211-launch/src/native262/foundation_roster/holding296_prefix_poh.rs":
        "02438c50b7e576f179289a02db23d772ccbeec8914fd2fdc40e30c98978de3b3",
    "jetstreamer-r2/src/holding_foundation_failed296_prefix_restore.rs":
        "ab174289d2039913a8d7a7fc89438b90a8070e3f30c2e6efe3377c1ca8228636",
}
SOURCES = BASE / "horizon296-assembly-sources-v1"
SELECTOR = "foundation-296-retained-prefix-selection-v3.service"
HOLDER = "foundation-296-retained-prefix-restore-v2.service"
DISPATCH = "checkpoint-foundation-296-select-v3.service"
BUILDER = "qa-foundation-296-long-prefix-linked-build-v1.service"
REPAIR_BUILD = BASE / "horizon296-selector-cpu-list-repair-build-v2"
REPAIR_BUILDER = "qa-foundation-296-selector-cpu-list-repair-build-v2.service"
REPAIR_DRAIN_SHA = "3c91b3d31339bb5b811831ac44f5f7551e6366946cafc6cc01a2805a730c3d6e"
FAILED_SELECTOR_IID = "0120b57673814fc0b7cf40ef4f035ac6"
FAILED_SELECTOR_DRAIN_SHA = "37dec8578fcfe713b27cdf25625e5afe96a1060df91c680eeecbaeb09519a477"
CGROUP = Path("/sys/fs/cgroup/system.slice")
HOLDER_IID = "8b462f6da254460bb4a41e5f5bc652fc"
BUILD_IID = "ecfddfddfe294b3f92eaa3b40df94a4b"
HOLDER_ENVELOPE = {"AllowedCPUs": "48-55", "MemoryMax": str(144 << 30), "MemorySwapMax": "0"}
OWNER_FIELDS = "Id,ActiveState,InvocationID,MainPID,ControlGroup,AllowedCPUs,MemoryMax,MemorySwapMax"
CPU_PAIRS = {30, 31, 94, 95}
RUNTIME = 9000
CLOSE_MARGIN = 120
RAM = 8 << 30
HOME = 64 << 20
CONTROLLER_RAM = 512 << 20
CLEAR_BYTES = 113_854_038_222
CLEAR_SHA = "a9b0e1361ee33a8dcef7fc11d5a1f25f2ee810c6790ebedc423d0e3e4a875bc5"
CUSTODY_SHA = "5f73481e53ee0dd416d2ea6b3162da2879dbffc824d8f3a92f43dd9f6a18c745"
CATALOG = (SOURCES / "source-segments.json", "d852437940cf8755f080ef4cc6750e0eb41d77910bb35e38e87adf736b235817")
SEAM = (SOURCES / "v4-first-seam.json", "622db064bd958ef75106c98f483b040a461c1ebf1b94fc74acf53d491b5d7fc4")
NATIVE_NAMES = ("horizon-", "epoch", "foundation-", "qa-", "archive-", "jetstreamer-", "gent-foundation", "checkpoint-foundation-")


def require(test, message):
    if not test:
        raise ValueError(message)


def binding(path, sha):
    return {"path": str(path), "sha256": sha}


def stamp(m):
    return dict(device=m.st_dev, inode=m.st_ino, length=m.st_size, uid=m.st_uid, gid=m.st_gid,
                mode=stat.S_IMODE(m.st_mode), links=m.st_nlink, mtime_ns=m.st_mtime_ns, ctime_ns=m.st_ctime_ns)


def trusted(path):
    require(path.is_relative_to(BASE) and path.resolve() == path, f"indirect evidence path {path}")
    for parent in path.parents:
        meta = parent.stat()
        require(stat.S_ISDIR(meta.st_mode) and meta.st_uid == 0 and not meta.st_mode & 0o022,
                f"untrusted evidence parent {parent}")


def evidence(path, sha=None, binary=False):
    trusted(path)
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), "rb") as stream:
        meta = os.fstat(stream.fileno())
        limit = (256 if binary else 16) << 20
        require(stat.S_ISREG(meta.st_mode) and meta.st_uid == 0 and not meta.st_mode & 0o222
                and meta.st_size <= limit, f"unsealed evidence {path}")
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
        require(sha is None or sha == digest, f"evidence digest mismatch: {path}")
        stream.seek(0)
        data = None if binary else json.load(stream)
        require(stamp(meta) == stamp(os.fstat(stream.fileno())) == stamp(path.lstat()),
                f"evidence changed while reading: {path}")
    return binding(path, digest), data


def read_bound(row):
    return evidence(Path(row["path"]), row["sha256"])[1]


def seal(path, row):
    trusted(path)
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent) as stream:
        json.dump(row, stream, indent=2, sort_keys=True)
        stream.write("\n")
        stream.flush()
        os.fchmod(stream.fileno(), 0o400)
        os.fsync(stream.fileno())
        os.link(stream.name, path)
    fd = os.open(path.parent, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    return evidence(path)[0]


def helper(path, sha):
    evidence(path, sha, binary=True)
    return runpy.run_path(str(path))


def load_ops():
    reuse = helper(HOLDER_STATE / "admit-v5.py", "a84eb716b30fb07452704d98d7cd799681db8c41e02a586c69b2b3e372af2b57")
    return reuse, reuse["load_ops"]()


def validate_build(ops, release):
    original, build = evidence(BUILD / "output/build.json", "56e29a7246b30850e39715c1fb0339cf9f5f4d56f65fe73bb2f18ff1f8f09982")
    original_drain, drain = evidence(BUILD / "verified-drain.json", "101790c3f42832ba982c7654d4bb82e9d4acb60463c67a3daf7f847fe2174557")
    qualification, proof = evidence(BUILD / "same-cutoff-qualification.json", "c8e60d55511a62f87ff50c7729a4388bb33a4d4750b65493bbbf39cc3bf10dce")
    image, _ = evidence(BUILD / "output/verify-virtual-inputs", "be994b08cd4a9bd1bbb8aa5fbc58cb0b64af146fdebea0f612ffadb0be0dce83", binary=True)
    owner = read_bound(drain["launch"])["owner"]
    require(build["schema"] == "foundation-epoch296-long-prefix-linked-build-v1"
            and build["invocation_id"] == owner["InvocationID"] == BUILD_IID
            and owner["Id"] == BUILDER and build["artifacts"]["verify-virtual-inputs"] == image == release["selector"]
            and drain["build"] == original and proof["build_drain"] == original_drain and proof["selector"] == image
            and proof["same_cutoff_equivalent"] is True and proof["admission_issued"] is False
            and build["publication_authorized"] is drain["publication_authorized"] is proof["publication_authorized"] is False,
            "original build and selector approval differ")
    _, cursor = ops["closed"](BUILDER, BUILD_IID)
    require(cursor == drain["pid1_success_cursor"], "original build PID 1 closeout changed")
    return {"original_build": original, "original_drain": original_drain, "qualification": qualification,
            "original_image": image, "cursor": cursor}


def standing_entry(command, entry):
    return f"argv[]=/usr/bin/python3 -B {entry} run ;" in command


def validate_child_release(ops, previous_ref, previous):
    candidate_ref, candidate = evidence(CHILD_RELEASE / "acceptance.json")
    entry, _ = evidence(CHILD_ENTRY, CHILD_ENTRY_SHA, binary=True)
    require(candidate["schema"] == CHILD_SCHEMA and candidate["previous_release"] == previous_ref
            and candidate["previous_binding"] == previous["binding"] and candidate["previous_fleet"] == previous["fleet"]
            and candidate["selector"] == previous["selector"] and candidate["keeper_build_drain"] == previous["keeper_build_drain"]
            and candidate["cadence_entry"] == candidate["binding"] == entry
            and candidate["cycle"]["path"] == str(CHILD_CYCLE)
            and candidate["publication_authorized"] is candidate["admission_authorized"] is False,
            "standing 227 child does not inherit the exact combined selector release")
    proof_ref, proof = evidence(CHILD_RELEASE / "same-cutoff-qualification.json", candidate["qualification"]["sha256"])
    require(candidate["qualification"] == proof_ref
            and proof["schema"] == "foundation-epoch227-98233224-retained-same-cutoff-v1"
            and proof["same_cutoff_equivalent"] is True and proof["previous_release"] == previous_ref
            and proof["selector"] == previous["selector"] and proof["keeper_build_drain"] == previous["keeper_build_drain"]
            and all(proof[key] == candidate[key] for key in ("roster", "fleet", "profile", "build_drain"))
            and proof["publication_authorized"] is proof["admission_issued"] is False,
            "standing 227 child lacks its matching same-cutoff proof")
    drain_ref, drain = evidence(CHILD_BUILD / "verified-drain.json", CHILD_DRAIN_SHA)
    build = read_bound(drain["build"])
    owner = read_bound(drain["launch"])["owner"]
    require(candidate["build_drain"] == drain_ref
            and build["schema"] == "foundation-epoch227-98233224-retained-linked-controls-result-v1"
            and build["revision"] == CHILD_REVISION
            and build["invocation_id"] == owner["InvocationID"] and owner["Id"] == CHILD_BUILDER
            and all(build["compiled_sources"].get(path) == sha for path, sha in PREFIX_COMPILED_SOURCES.items())
            and candidate["roster"] == build["artifacts"]["horizon-native262-foundation-roster"]
            and candidate["fleet"] == build["artifacts"]["jetstreamer-r2"] and candidate["profile"] == build["qualified_profile"],
            "standing 227 child does not preserve the qualified holder and selector controls")
    for key in ("cycle", "roster", "fleet", "profile"):
        artifact = candidate[key]
        evidence(Path(artifact["path"]), artifact["sha256"], binary=True)
    require(ops["closed"](CHILD_BUILDER, build["invocation_id"])[1] == drain["pid1_success_cursor"]
            and ops["closed"](CHILD_QUALIFIER, proof["qualification_invocation_id"])[1] == proof["pid1_success_cursor"],
            "standing 227 child lacks its exact build or qualification PID 1 drain")
    return candidate_ref, candidate


def validate_cadence_repair(spec, parent_ref, parent, timer):
    release_ref, repaired = evidence(spec["root"] / "acceptance.json", spec["acceptance_sha"])
    require(repaired["schema"] == spec["schema"]
            and repaired["previous_release"] == parent_ref
            and repaired["previous_binding"] == parent["binding"]
            and repaired["previous_fleet"] == parent["fleet"]
            and repaired["publication_authorized"] is repaired["admission_authorized"] is False
            and all(repaired[key] == parent[key] for key in ("roster", "fleet", "build_drain", "qualification"))
            and repaired.get("profile") == parent.get("profile"),
            "standing cadence repair changes the exact native selector lineage")
    require(repaired["cadence_entry"] == repaired["binding"]
            and repaired["binding"]["path"] == str(spec["entry"])
            and repaired["cycle"]["path"] == str(spec["cycle"]),
            "standing cadence repair entry or cycle differs")
    for artifact in (repaired["binding"], repaired["cycle"]):
        evidence(Path(artifact["path"]), artifact["sha256"], binary=True)
    install_ref, installed = evidence(spec["root"] / "installed.json", spec["installation_sha"])
    require(installed["acceptance"] == release_ref and installed["timer"] == timer
            and installed["publication_authorized"] is False,
            "standing cadence repair lacks its exact accepted installation")
    if "installation_schema" in spec:
        require(installed["schema"] == spec["installation_schema"]
                and installed["exact_incumbents"][HOLDER] == HOLDER_IID,
                "cadence-only recovery lacks exact holder or installation")
        release_dropin(installed["dropin"], spec["entry"])
    if spec["schema"] == V858_CYCLE_REPAIR["schema"]:
        require(installed["replay_admitted"] is False
                and standing_entry(installed["previous"]["ExecStart"], Path(parent["binding"]["path"])),
                "v858 status repair has a different failed predecessor")
        release_dropin(installed["dropin"], spec["entry"])
    return release_ref, repaired, install_ref


def exact_json(reference):
    path = Path(reference["path"])
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), "rb") as stream:
        meta = os.fstat(stream.fileno())
        require(stat.S_ISREG(meta.st_mode) and meta.st_uid == 0 and meta.st_size <= 16 << 20,
                f"invalid native fleet evidence: {path}")
        content = stream.read()
        require(stamp(meta) == stamp(os.fstat(stream.fileno())) == stamp(path.lstat())
                and hashlib.sha256(content).hexdigest() == reference["sha256"], f"native fleet evidence changed: {path}")
    return json.loads(content)


def release_dropin(reference, entry):
    path = Path(reference["path"])
    parent = Path("/etc/systemd/system/foundation-publication-cadence-v222.service.d")
    require(path.parent == parent and path.resolve() == path and path.suffix == ".conf",
            "native cadence drop-in is outside the installed unit")
    content = path.read_bytes()
    stored = path.stat()
    require(stored.st_uid == 0 and not stored.st_mode & 0o022
            and hashlib.sha256(content).hexdigest() == reference["sha256"]
            and content == f"[Service]\nExecStart=\nExecStart=/usr/bin/python3 -B {entry} run\n".encode(),
            "installed native cadence command differs")


def qualified_censuses(censuses, observer_sha):
    left, right = (read_bound(censuses[role]) for role in ("baseline", "candidate"))
    require(all(left[key] == right[key] for key in ("completion", "observer", "fleet"))
            and {key: row["systemd"] for key, row in left["owners"].items()}
                == {key: row["systemd"] for key, row in right["owners"].items()}
            and right["observer"]["sha256"] == observer_sha
            and right["owners"][HOLDER]["systemd"]["InvocationID"] == HOLDER_IID
            and right["capacity"]["protected_226_suffix_state"] == "verified-closed",
            "native census lacks exact holder, matching cutoff or protected 226 state")
    return left, right


def equivalent_fleet_pair(qualification):
    before = exact_json(qualification["baseline"])
    after = exact_json(qualification["candidate"])
    require(all(before[key] == after[key] for key in ("observer_sha256", "sampled_at_utc", "inventory", "active"))
            and all((row["first_epoch"], row["last_epoch"]) == (201, 300) for row in (before, after))
            and after["producer_mutations"] is after["remote_mutations"] is after["publication_authorized"] is False,
            "native fleet comparison crossed observations or owner state")
    return after["observer_sha256"]


def validate_native_cutoff(ops, spec, qualification, release, parent_ref, parent):
    if spec["schema"] == NATIVE_DESCENDANTS[0]["schema"] or "cutoff_schema" in spec:
        expected_schema = spec.get("cutoff_schema", "foundation-v856-native-recovery-qualification-v1")
        require(qualification["schema"] == expected_schema and qualification["same_cutoff_recovered"] is True,
                "recovery lacks the accepted native cutoff")
        plan = exact_json(qualification["plan"])
        fleet = exact_json(qualification["accepted_fleet"])
        observer = exact_json(qualification["observer"])
        require(plan["observer"] == qualification["observer"]
                and fleet["plan_sha256"] == qualification["plan"]["sha256"]
                and fleet["observer_sha256"] == qualification["observer"]["sha256"]
                and observer["schema"] == "jetstreamer-horizon-live-resource-sample-v2"
                and fleet["producer_mutations"] is fleet["remote_mutations"] is fleet["publication_authorized"] is False
                and (fleet["first_epoch"],fleet["last_epoch"]) == (201, 300),
                "recovered plan, observer or fleet crossed cutoffs")
        if "observer_sha" in spec:
            require(fleet["observer_sha256"] == spec["observer_sha"] and release["file_cache"] == parent["file_cache"],
                    "recovered v858 sample or predecessor file cache differs")
        invocation = qualification["reconciler_invocation"]
    elif spec["schema"] == NATIVE_DESCENDANTS[1]["schema"]:
        require(qualification["schema"] == "foundation-epoch266-115114663-linked-qualification-v1"
                and qualification["same_cutoff_equivalent"] is True and qualification["previous_release"] == parent_ref
                and all(qualification[key] == release[key] for key in ("profile", "preflight", "collector")),
                "266 candidate lacks equivalent same-cutoff native state")
        left, right = qualified_censuses(qualification["censuses"], equivalent_fleet_pair(qualification))
        require(left["periodic_guards"] == right["periodic_guards"], "266 guard census crossed cutoffs")
        invocation = qualification["invocation_id"]
    else:
        require(qualification["schema"] == "foundation-epoch229-98977566-trace-same-cutoff-v1"
                and qualification["same_cutoff_equivalent"] is True and qualification["previous_release"] == parent_ref
                and all(qualification[key] == release[key] for key in ("profile", "scope")),
                "229 candidate lacks equivalent same-cutoff native state")
        require(all(parent[key] == qualification["protected_predecessor"][key] for key in (
                "roster", "fleet", "build_drain", "collector", "profile", "file_cache"))
                and all(parent[key] == release[key] for key in ("collector", "file_cache")),
                "229 candidate does not retain the qualified 266 predecessor")
        admission = read_bound(qualification["admission"])
        require(admission["previous_release"] == parent_ref and admission["publication_authorized"] is False,
                "229 same-cutoff admission crosses predecessor")
        plan = exact_json(admission["source_plan"])
        observer_sha = equivalent_fleet_pair(qualification)
        qualified_censuses(admission["censuses"], observer_sha)
        require(plan["observer"]["sha256"] == observer_sha,
                "229 qualification did not use the admitted observer")
        invocation = qualification["qualification_invocation_id"]
    require(ops["closed"](spec["qualifier"], invocation)[1] == qualification["pid1_success_cursor"],
            "native same-cutoff qualifier lacks its exact PID 1 drain")


def validate_native_descendant(ops, spec, parent_ref, parent, timer):
    release_ref, release = evidence(spec["root"] / "acceptance.json", spec.get("acceptance_sha"))
    require(release["schema"] == spec["schema"]
            and release["previous_release"] == parent_ref and release["previous_binding"] == parent["binding"]
            and release["previous_fleet"] == parent["fleet"]
            and release["admission_authorized"] is release["publication_authorized"] is False,
            "native cadence descendant has a different immediate parent")
    entry, _ = evidence(spec["entry"], spec.get("entry_sha"), binary=True)
    require(release["binding"] == release["cadence_entry"] == entry
            and release["cycle"]["path"] == str(spec["cycle"]),
            "native cadence entry or generated cycle differs")
    for key in ("cycle", "roster", "fleet", "file_cache"):
        if key != "file_cache" or key in release:
            row = release[key]
            evidence(Path(row["path"]), row["sha256"], binary=True)
    build_root = spec["build_root"]
    drain, drain_body = evidence(build_root / "verified-drain.json", release["build_drain"]["sha256"])
    build_ref, build = evidence(build_root / "output/build.json", drain_body["build"]["sha256"])
    launch_ref, launch = evidence(build_root / "launch.json", drain_body["launch"]["sha256"])
    if spec["schema"] == "foundation-v858-native-recovery-release-v1":
        require(drain_body["schema"] == "foundation-v858-native-recovery-build-drain-v1"
                and drain_body["public_authorized"] is False, "invalid v858 build drain")
    else:
        require(drain_body["publication_authorized"] is False
                and drain_body.get("admission_issued", drain_body.get("replay_admitted")) is False,
                "invalid native build drain")
    require(release["build_drain"] == drain and drain_body["build"] == build_ref and drain_body["launch"] == launch_ref
            and build["schema"] == spec["build_schema"] and build["revision"] == spec["build_revision"]
            and build["publication_authorized"] is build["replay_admitted"] is False
            and build["invocation_id"] == launch["owner"]["InvocationID"] and launch["owner"]["Id"] == spec["builder"]
            and all(build["compiled_sources"].get(path) == sha for path, sha in PREFIX_COMPILED_SOURCES.items())
            and build["artifacts"]["horizon-native262-foundation-roster"] == release["roster"]
            and build["artifacts"]["jetstreamer-r2"] == release["fleet"],
            "native linked build changes the exact epoch 296 compiled inputs")
    require(ops["closed"](spec["builder"], build["invocation_id"])[1] == drain_body["pid1_success_cursor"],
            "native linked build lacks its exact PID 1 drain")
    qualification = read_bound(release["qualification"])
    require(all(qualification[key] == release[key] for key in ("roster", "fleet", "build_drain"))
            and qualification["admission_issued"] is qualification["publication_authorized"] is False,
            "native qualification differs from the installed images")
    validate_native_cutoff(ops, spec, qualification, release, parent_ref, parent)
    install_ref, installed = evidence(spec["root"] / "installed.json", spec.get("installation_sha"))
    require(installed["acceptance"] == release_ref and installed["timer"] == timer
            and installed["publication_authorized"] is False,
            "native descendant lacks matching installation")
    if spec["schema"] == "foundation-v858-native-recovery-release-v1":
        previous = installed["previous"]
        require(installed["replay_admitted"] is False
                and previous["ActiveState"] == "failed" and previous["Result"] == "exit-code"
                and standing_entry(previous["ExecStart"], Path(parent["binding"]["path"])),
                "v858 installation has a different failed predecessor")
    elif "installation_schema" in spec:
        require(installed["schema"] == spec["installation_schema"]
                and installed["exact_incumbents"][HOLDER] == HOLDER_IID,
                "native installation lacks the exact holder")
    else:
        quote = read_bound(installed["native_quote"])
        require(installed["production_started"] is False
                and quote["owners"][HOLDER]["systemd"]["InvocationID"] == HOLDER_IID
                and quote["capacity"]["protected_226_suffix_state"] == "verified-closed",
                "229 installation lacks the exact holder or protected 226 state")
    release_dropin(installed["dropin"], spec["entry"])
    return release_ref, release | {key:parent[key] for key in ("selector", "keeper_build_drain")}, install_ref


def release_scope(reuse, ops):
    previous_ref, previous = reuse["release"](ops, "quote", "af963ed714e024868ecf24c3e497c9670c7a8c8ba88b3bfc6999da6ed974dfb1")
    installed, state = evidence(RELEASE / "installed.json", "1a57f059e5ca4099303695f3a400c522f550c03b15a646f04ae149cb7e8c7550")
    timer = ops["props"](ops["TIMER"], "ActiveState,InvocationID,Unit")
    require(state["acceptance"] == previous_ref and state["publication_authorized"] is False
            and state["timer"] == timer, "standing timer no longer matches the installed combined release")
    command = ops["props"](ops["CADENCE"], "ExecStart")["ExecStart"]
    if standing_entry(command, BASE_ENTRY):
        require(previous["binding"]["path"] == str(BASE_ENTRY), "combined cadence entry differs")
        return previous_ref, previous, installed
    entry_is_child = standing_entry(command, CHILD_ENTRY)
    repair_index = next((index for index, spec in enumerate(CADENCE_REPAIRS)
                         if standing_entry(command, spec["entry"])), None)
    native_index = next((index for index, spec in enumerate(NATIVE_DESCENDANTS)
                         if standing_entry(command, spec["entry"])), None)
    recovery_repair = standing_entry(command, RECOVERY_CYCLE_REPAIR["entry"])
    recovery_v858 = standing_entry(command, V858_CYCLE_REPAIR["entry"])
    if recovery_v858:
        native_index = len(NATIVE_DESCENDANTS) - 1
    require(entry_is_child or repair_index is not None or native_index is not None or recovery_repair,
            "standing cadence is neither exact supported release")
    candidate_ref, candidate = validate_child_release(ops, previous_ref, previous)
    if native_index is not None or recovery_repair:
        repair_index = len(CADENCE_REPAIRS) - 1
    if repair_index is not None:
        effective_ref, effective = candidate_ref, candidate
        for spec in CADENCE_REPAIRS[:repair_index + 1]:
            effective_ref, effective, installed = validate_cadence_repair(spec, effective_ref, effective, timer)
        candidate_ref = effective_ref
        candidate = candidate | {key: effective[key] for key in ("binding", "cadence_entry", "cycle")}
    if native_index is not None or recovery_repair:
        candidate_ref, candidate, installed = validate_native_descendant(
            ops, NATIVE_DESCENDANTS[0], candidate_ref, candidate, timer)
        if recovery_repair or native_index > 0:
            repair_ref, repair, installed = validate_cadence_repair(
                RECOVERY_CYCLE_REPAIR, candidate_ref, candidate, timer)
            candidate_ref = repair_ref
            candidate |= {key: repair[key] for key in ("binding", "cadence_entry", "cycle", "schema")}
        if native_index is not None:
            for spec in NATIVE_DESCENDANTS[1:native_index + 1]:
                candidate_ref, candidate, installed = validate_native_descendant(
                    ops, spec, candidate_ref, candidate, timer)
    if recovery_v858:
        repaired_ref, repaired, installed = validate_cadence_repair(
            V858_CYCLE_REPAIR, candidate_ref, candidate, timer)
        require(repaired["file_cache"] == candidate["file_cache"]
                and repaired["collector"] == candidate["collector"], "v858 status repair changed protected artifacts")
        candidate_ref = repaired_ref
        candidate |= {key: repaired[key] for key in ("binding", "cadence_entry", "cycle", "schema", "previous_release")}
    require(ops["props"](ops["CADENCE"], "ExecStart")["ExecStart"] == command
            and ops["props"](ops["TIMER"], "ActiveState,InvocationID,Unit") == timer,
            "standing cadence changed while validating the 227 child")
    return candidate_ref, candidate, installed


def selection_inputs():
    catalog, source = evidence(*CATALOG)
    seam, split = evidence(*SEAM)
    prefix = source["prefix"]
    require(split["selection"] == catalog and split["archive_provenance_v4_candidate"] is True
            and split["raw_end_exclusive"] == prefix["raw_end_exclusive"] == 262_489_801_715
            and prefix["last"] == 128_102_033
            and prefix["checkpoint_reference_from_first_suffix"]["last_blockhash"]
            == "5eWvmTZ2g9vHxpGi2stW1cc8xtAtWPadqzA3ZXEvLyAJ"
            and prefix["custody"]["sha256"] == CUSTODY_SHA, "selector semantic target differs")
    read_bound(prefix["custody"])
    return catalog, seam, source, split


def process_ticks(proc):
    return int((proc / "stat").read_text().rsplit(")", 1)[1].split()[19])


def holder_window(enter_us, now):
    return enter_us / 1e6 + 8 * 3600 - now


def live_holder(ops, minimum=0):
    launch, holder = evidence(HOLDER_STATE / "launch.json", "d73bde6625397acf1e6ba90cab1d55d328ddff5c4b5073f9abce19e99187efda")
    mount, mounted = evidence(HOLDER_STATE / "mount.json", "327e4ed93c65bfbf49e6a0135733983d1e5ed071ee63461c2599ca445ca98ae4")
    pid1 = ops["props"](HOLDER, OWNER_FIELDS + ",Job,RuntimeMaxUSec,ActiveEnterTimestampMonotonic")
    require(pid1.pop("Job") == "" and pid1.pop("RuntimeMaxUSec") == "8h", "holder PID 1 runtime or job changed")
    enter = int(pid1.pop("ActiveEnterTimestampMonotonic"))
    remaining = holder_window(enter, time.monotonic())
    require(enter > 0 and remaining >= minimum, f"holder lifetime leaves only {math.floor(remaining)} seconds")
    require(pid1 == holder["owner"] and pid1["InvocationID"] == HOLDER_IID and pid1["Id"] == HOLDER
            and pid1["ActiveState"] == "active" and pid1["ControlGroup"] == f"/system.slice/{HOLDER}"
            and all(pid1[key] == value for key, value in HOLDER_ENVELOPE.items()), "exact holder invocation unavailable")
    proc = Path("/proc") / pid1["MainPID"]
    host = proc / "root" / MOUNT.relative_to("/")
    meta = host.stat()
    layers = [line.split(" - ", 1)[1].split() for line in (proc / "mountinfo").read_text().splitlines()
              if line.split(" - ", 1)[0].split()[4] == str(MOUNT)]
    require(process_ticks(proc) == holder["process_start_ticks"] and len(layers) == 1
            and layers[0][0] == "tmpfs" and "noswap" in layers[0][2].split(",")
            and stat.S_ISDIR(meta.st_mode) and meta.st_uid == 0 and stat.S_IMODE(meta.st_mode) == 0o700
            and mounted["mount"] == str(MOUNT) and mounted["host_view"] == str(host)
            and (mounted["device"], mounted["inode"], mounted["mount_bytes"]) == (meta.st_dev, meta.st_ino, 128 << 30)
            and mounted["producer_pid"] == int(proc.name) and mounted["invocation_id"] == HOLDER_IID
            and holder["mount_witness"] == mount and holder["admission"] == mounted["admission"]
            and holder["plan"] == mounted["plan"]
            and mounted["publication_authorized"] is holder["publication_authorized"] is False,
            "exact holder mount and process do not match sealed witnesses")
    for name, expected in (("memory.max", str(144 << 30)), ("memory.swap.max", "0"), ("cpuset.cpus.effective", "48-55")):
        require((CGROUP / HOLDER / name).read_text().strip() == expected, f"holder kernel {name} changed")
    return launch, holder, mount, mounted, host, math.floor(remaining)


def verify_restore(row, holder, mounted, host, custody, meta):
    identities = stamp(meta)
    require(row["schema"] == "foundation-epoch296-prefix-restore-completion-v1" and row["epoch"] == 296
            and row["invocation_id"] == HOLDER_IID and row["plan"] == holder["plan"]
            and row["admission"] == holder["admission"] and row["custody"] == custody
            and row["mount"] == dict(path=str(MOUNT), device=mounted["device"], inode=mounted["inode"], bytes=128 << 30)
            and row["authenticated_ciphertext_and_plaintext_verified"] is True
            and row["independent_local_reread_verified"] is True and row["full_poh_verified"] is True
            and row["plaintext_copies"] == 1 and row["ciphertext_staged"] is False and row["publication_authorized"] is False
            and row["archive"] == {"path": str(MOUNT / "epoch-296-retained-prefix.jet"), "host_view": str(host),
                                     "length": CLEAR_BYTES, "sha256": CLEAR_SHA, "identity": identities}
            and stat.S_ISREG(meta.st_mode) and meta.st_dev == mounted["device"]
            and (meta.st_uid, meta.st_gid, meta.st_nlink, meta.st_size, stat.S_IMODE(meta.st_mode))
            == (0, 0, 1, CLEAR_BYTES, 0o400), "restored object or authenticated proof differs from sealed scope")


def restored_binding(holder, mounted, host, source, optional):
    path = HOLDER_STATE / "restored.json"
    if optional and not os.path.lexists(path):
        return None
    reference, row = evidence(path)
    archive = host / "epoch-296-retained-prefix.jet"
    verify_restore(row, holder, mounted, archive, source["prefix"]["custody"], archive.lstat())
    return reference


def linked_build_support(ops, remaining):
    scopes = {
        "qa-foundation-264-114079612-retained-oom-linked-controls-v1.service": (
            "horizon264-114079612-oom-linked-controls-v1",
            "foundation-epoch264-114079612-retained-linked-controls-build-admission-v1",
            "compile.py", [40, 41, 42, 43], 512 << 20, False,
        ),
        "qa-foundation-266-115114663-linked-controls-v1.service": (
            "horizon266-115114663-linked-controls-v1",
            "foundation-epoch266-115114663-linked-controls-admission-v1",
            "build.py", [12, 13], 256 << 20, True,
        ),
        "qa-foundation-266-115114663-linked-controls-v2.service": (
            "horizon266-115114663-linked-controls-v2",
            "foundation-epoch266-115114663-linked-controls-admission-v1",
            "build.py", [12, 13], 256 << 20, True,
        ),
        "qa-foundation-229-98977566-trace-linked-controls-v2.service": (
            "horizon229-98977566-trace-linked-controls-v2",
            "foundation-epoch229-98977566-trace-linked-controls-admission-v1",
            "build.py", [24, 25], 256 << 20, True,
        ),
        "qa-foundation-230-99633916-disk-linked-controls-v1.service": (
            "horizon230-99633916-disk-linked-controls-v1",
            "foundation-epoch230-99633916-disk-linked-controls-admission-v1",
            "build.py", [12, 13], 256 << 20, True,
        ),
    }
    rows = {}
    for unit in sorted(remaining & scopes.keys()):
        folder, schema, filename, cpus, home, args_bound = scopes[unit]
        state = BASE / folder
        launch_ref, launch = evidence(state / "launch.json")
        admission_ref, admission = evidence(state / "admission.json")
        actor = ops["props"](unit, OWNER_FIELDS)
        require(launch["owner"] == actor and launch["admission"] == admission_ref
                and launch.get("publication_authorized", False) is False
                and admission["schema"] == schema and admission["unit"] == actor["Id"] == unit
                and admission["admission_issued"] is True
                and admission["publication_authorized"] is admission["replay_admitted"] is False
                and actor["ActiveState"] == "active" and actor["MemorySwapMax"] == "0"
                and int(actor["MemoryMax"]) == admission["memory_bytes"] == 28 << 30
                and ops["cpus"](actor["AllowedCPUs"]) == set(admission["cpus"]) == set(cpus)
                and admission["home_bytes"] == home,
                f"linked compiler lacks exact live booking: {unit}")
        executable, _ = evidence(state / filename, admission["builder"]["sha256"], binary=True)
        require(executable == admission["builder"], f"linked compiler executable changed: {unit}")
        argv = f"argv[]=/usr/bin/python3 -IB {executable['path']}"
        if args_bound:
            argv += f" {admission_ref['path']} {admission_ref['sha256']}"
        require(argv + " ;" in ops["props"](unit, "ExecStart")["ExecStart"],
                f"linked compiler command changed: {unit}")
        rows[unit] = {"owner": actor, "disk_bytes": home, "receipt": launch_ref}
    return rows


def closed_checkpoint_support(ops, remaining):
    supports = {}
    unit = "epoch266-window-115114663-retained-terminal-v1.service"
    if unit in remaining:
        state = BASE / "horizon266-window-115063170-115114663-retained-runtime-v1"
        pin, launch = evidence(state / "terminal-watcher-live.json")
        _, native = evidence(NATIVE_DESCENDANTS[1]["root"] / "acceptance.json",
                                      NATIVE_DESCENDANTS[1]["acceptance_sha"])
        registration, register = evidence(state / "cadence-registration.json")
        actor = ops["props"](unit, OWNER_FIELDS)
        start = ops["props"](unit, "ExecStart")["ExecStart"]
        require(launch["schema"] == "foundation-epoch266-115114663-terminal-watcher-v1"
                and launch["owner"] == actor and launch["registration"] == registration
                and launch["collector"] == native["collector"]
                and register["unit"] == "horizon-qualify-checkpoint-continuation-266-window-115114663-retained-v1.service"
                and register["profile"] == native["profile"]
                and launch["publication_authorized"] is False
                and (actor["AllowedCPUs"],actor["MemoryMax"],actor["MemorySwapMax"]) == ("15",str(1<<30),"0")
                and f"argv[]=/usr/bin/bash {native['terminal_chain']['path']} {native['collector']['path']} {registration['sha256']} ;" in start,
                "epoch 266 terminal watcher differs from its guarded launch")
        supports[unit] = {"owner":actor, "disk_bytes":64<<20, "receipt":pin}
    root = BASE / "horizon227-98233224-retained-poh-prep-v1"
    run = BASE / "horizon227-checkpoint-98233224-retained-production-v1/strict-overlap-run-v1"
    dispatcher = "checkpoint-foundation-227-98233224-strict-overlap-v1.service"
    if dispatcher in remaining:
        pin, installed = evidence(root / "strict-overlap-event-installation.json")
        actor = ops["props"](dispatcher, OWNER_FIELDS)
        path = dispatcher.removesuffix(".service") + ".path"
        launcher, _ = evidence(root / "strict-overlap-admit.py", installed["actor"]["sha256"], binary=True)
        start = ops["props"](dispatcher, "ExecStart")["ExecStart"]
        require(installed["actor"] == launcher and installed["publication_authorized"] is False
                and installed["path_unit"] == ops["props"](path, "ActiveState,InvocationID,Unit")
                and (actor["ActiveState"],actor["AllowedCPUs"],actor["MemoryMax"],actor["MemorySwapMax"])
                    == ("active","28",str(256<<20),"0")
                and f"argv[]=/usr/bin/python3 -IB {launcher['path']} ;" in start,
                "epoch 227 strict-overlap dispatcher does not match its armed trigger")
        supports[dispatcher] = {"owner":actor, "disk_bytes":16<<20, "receipt":pin}
    dispatcher = "checkpoint-foundation-227-98233224-strict-overlap-v2.service"
    if dispatcher in remaining:
        pin, launched = evidence(root / "strict-overlap-v858-projection-dispatch.json",
                                 "08ac3af85200bd2fa2668740ad442c3fdb78dde9a88793cc4dbb61f1d600153e")
        actor = ops["props"](dispatcher, OWNER_FIELDS)
        tool, _ = evidence(root / "strict-overlap-admit-v858-projection-v2.py",
                           launched["actor"]["sha256"], binary=True)
        require(launched["actor"] == tool and launched["owner"] == actor
                and launched["publication_authorized"] is False
                and (actor["ActiveState"], actor["AllowedCPUs"], actor["MemoryMax"], actor["MemorySwapMax"])
                    == ("active", "28", str(256 << 20), "0")
                and f"argv[]=/usr/bin/python3 -IB {tool['path']} ;" in ops["props"](dispatcher, "ExecStart")["ExecStart"],
                "epoch 227 recovered dispatcher differs from its sealed launch")
        supports[dispatcher] = {"owner": actor, "disk_bytes": 16 << 20, "receipt": pin}
    unit = "qa-foundation-227-98233224-strict-overlap-v1.service"
    if unit in remaining:
        pin, launch = evidence(run / "launch.json")
        terms, admission = evidence(run / "admission.json")
        actor = ops["props"](unit, OWNER_FIELDS)
        inputs = admission["inputs"]
        start = ops["props"](unit, "ExecStart")["ExecStart"]
        require(launch["admission"] == terms and launch["owner"] == actor
                and admission["schema"] == "foundation-epoch227-98233224-strict-overlap-admission-v1"
                and launch["publication_authorized"] is admission["publication_authorized"] is False
                and (admission["ram_bytes"],admission["disk_bytes"]) == (16<<30,128<<20)
                and (actor["AllowedCPUs"],actor["MemoryMax"],actor["MemorySwapMax"]) == ("46-47",str(16<<30),"0")
                and f"argv[]={inputs['binary']['path']} compare-227-98233224-retained-overlap {inputs['terminal']['sha256']} {inputs['poh']['sha256']} ;" in start,
                "epoch 227 strict-overlap worker differs from its admission")
        native = read_bound(evidence(NATIVE_DESCENDANTS[1]["root"] / "acceptance.json",
                                     NATIVE_DESCENDANTS[1]["acceptance_sha"])[0])
        require(inputs["binary"] == native["collector"],"epoch 227 overlap collector changed")
        supports[unit] = {"owner":actor, "disk_bytes":admission["disk_bytes"], "receipt":pin}
    return supports


def current_release_support(ops, remaining):
    trace = BASE / "horizon229-98977566-trace-compiler-v1"
    supports = linked_build_support(ops, remaining) | closed_checkpoint_support(ops, remaining)
    for phase in ("worker", "parent"):
        unit = f"qa-foundation-229-98977566-trace-{phase}-build-v1.service"
        if unit not in remaining:
            continue
        launch_ref, launch = evidence(trace / f"{phase}-launch.json")
        terms, admission = evidence(trace / f"{phase}-admission.json")
        actor = ops["props"](unit, OWNER_FIELDS)
        executable, _ = evidence(trace / "controls/compile-entry.py", admission["controls"]["compile-entry.py"], binary=True)
        start = ops["props"](unit, "ExecStart")["ExecStart"]
        require(launch["admission"] == terms and launch["owner"] == actor
                and admission["unit"] == unit and admission["phase"] == phase
                and admission["schema"] == "foundation-epoch229-98977566-trace-compiler-admission-v1"
                and admission["admission_issued"] is True
                and admission["replay_admitted"] is admission["publication_authorized"] is False
                and actor["MemoryMax"] == str(admission["memory_bytes"]) and actor["MemorySwapMax"] == "0"
                and ops["cpus"](actor["AllowedCPUs"]) == set(admission["cpus"])
                and f"argv[]=/usr/bin/python3 -IB {executable['path']} {phase} ;" in start,
                "epoch 229 linked compiler lacks exact live booking")
        supports[unit] = {"owner": actor, "disk_bytes": admission["peak_handback_bytes"], "receipt": launch_ref}
    unit = "qa-227-checkpoint-98233224-retained-controller-v1.service"
    if unit in remaining:
        state = BASE / "horizon227-checkpoint-98233224-retained-production-v1"
        launch_ref, launch = evidence(state / "controller-launch.json")
        fit_ref, fit = evidence(state / "precontroller-fit.json")
        actor = ops["props"](unit, OWNER_FIELDS)
        require(launch["fit"] == fit_ref and launch["unit"] == unit and launch["owner"] == actor
                and launch["publication_authorized"] is fit["publication_authorized"] is False
                and actor["AllowedCPUs"] == "8" and actor["MemoryMax"] == str(512 << 20) and actor["MemorySwapMax"] == "0",
                "epoch 227 retained controller lacks exact live booking")
        supports[unit] = {"owner": actor, "disk_bytes": 64 << 20, "receipt": launch_ref}
    return supports


def support_owners(reuse, ops, running, known):
    support_path = BASE / "horizon266-keeper-retirement-linked-build-v1/qualify-close-aware/qualify.py"
    qualification = helper(support_path, "01cbfae574a86bcbb06f2f33958dc4e4d26da4f8a707eda1d19ee6f825fb606d")
    root = reuse["WATCHER_ROOT"]
    supports = current_release_support(ops, running - known.keys())
    watcher = reuse["WATCHER"]
    if watcher in running - known.keys():
        receipt, row = evidence(root / "terminal-watcher.json")
        observed = ops["props"](watcher, OWNER_FIELDS + ",Job")
        registration = evidence(root / "cadence-registration.json")[0]
        require(row["unit"] == watcher and row["registration"] == registration and row["publication_authorized"] is False
                and all(observed[key] == str(value) for key, value in row["watcher"].items())
                and (observed["AllowedCPUs"], observed["MemoryMax"], observed["MemorySwapMax"], observed["Job"])
                == ("9", str(2 << 30), "0", ""), "231 watcher lacks bounded independent accounting")
        supports[watcher] = {"owner": observed, "disk_bytes": 64 << 20, "receipt": receipt}
    phases = running & qualification["PHASES231"].keys()
    if phases - known.keys():
        terminal = qualification["check_231_terminal"](
            ops, root, "horizon-qualify-checkpoint-continuation-231-99934488-retained-v1.service")
        supports.update(qualification["support_231"](ops, root, phases, known, terminal))
    return supports


def margins(capacity, disk, total, available, support_home, support_ram):
    return {
        "home": min(capacity["available_disk_bytes"], disk) - capacity["required_disk_bytes"] - HOME - support_home,
        "hard_ram": min(capacity["host_total_memory_bytes"], total) - capacity["required_hard_memory_bytes"] - RAM - support_ram - CONTROLLER_RAM,
        "live_ram": min(capacity["available_memory_bytes"], available) - capacity["required_remaining_memory_bytes"] - RAM - support_ram - CONTROLLER_RAM,
    }


def accepted_guard_floor(capacity, release):
    floor = capacity["guard_floor_bytes"]
    if release["schema"] in {CHILD_SCHEMA, RECOVERY_CYCLE_REPAIR["schema"], V858_CYCLE_REPAIR["schema"],
                             *(spec["schema"] for spec in NATIVE_DESCENDANTS)}:
        return (floor >= 0 and floor == capacity["live_guard_floor_bytes"]
                and capacity["inherited_non_guard_disk_bytes"] == 0
                and capacity["publication_workspace_disk_bytes"] == 0
                and capacity["pending_suffix226_disk_bytes"] == 0)
    return floor == 3_770_104_987_645


def native_trace_controller(ops, roster, known):
    trace_controller = roster.get("epoch229_home_scratch_supervisor")
    if trace_controller is not None:
        unit = "qa-229-hourly-98977566-disk-trace-controller-v1.service"
        current = ops["props"](unit, OWNER_FIELDS)
        state = BASE / "horizon229-98977566-trace-fleet-v1"
        _, launch = evidence(state / "controller-launch.json")
        entry, controller_release = evidence(state / "acceptance.json", NATIVE_DESCENDANTS[2]["acceptance_sha"])
        fit = read_bound(launch["fit"])
        require(current == {key: trace_controller[key] for key in current}
                and current == {key: launch["owner"][key] for key in current}
                and launch["schema"] == "foundation-epoch229-98977566-trace-controller-launch-v1"
                and fit["schema"] == "foundation-epoch229-98977566-trace-controller-fit-v1"
                and fit["release"] == entry and fit["controller_cpu"] == 9
                and launch["publication_authorized"] is fit["publication_authorized"] is False
                and (current["AllowedCPUs"], current["MemoryMax"], current["MemorySwapMax"]) == ("9", str(2560 << 20), "0")
                and f"argv[]=/usr/bin/python3 -IB {controller_release['launcher']['path']} run ;"
                    in ops["props"](unit, "ExecStart")["ExecStart"],
                "native epoch 229 trace supervisor does not match its guarded launch")
        # The native capacity receipt already reserves the supervisor alongside its worker.
        known[unit] = current


def placement(reuse, ops, roster, holder, holder_owner, local_path, release):
    capacity = roster["capacity"]
    require(roster["schema"] == "foundation-active-capacity-census-v1"
            and roster["active_prefix_restore_296_launch"] == holder
            and roster.get("active_prefix_selection_296_launch") is None
            and roster["admission_issued"] is roster["publication_authorized"] is False
            and 0 <= int(time.time()) - roster["recorded_unix_seconds"] < 90
            and accepted_guard_floor(capacity, release)
            and capacity["protected_226_suffix_state"] == "verified-closed",
            "fresh holder-inclusive roster or protected epoch 226 floor is missing")
    known = {}
    for name, row in roster["owners"].items():
        current = ops["props"](name, OWNER_FIELDS + ",Job")
        require(current.pop("Job") == "" and all(current[key] == row["systemd"][key] for key in current),
                f"native owner crossed the census: {name}")
        known[name] = current
    require(known.get(HOLDER) == holder_owner and SELECTOR not in known, "holder-inclusive owner proof is absent")
    native_trace_controller(ops, roster, known)
    guards = {}
    for row in roster["periodic_guards"].values():
        require(ops["props"](row["timer"], "ActiveState,InvocationID,Unit")
                == {"ActiveState": "active", "InvocationID": row["timer_invocation_id"], "Unit": row["unit"]},
                f"periodic guard changed: {row['unit']}")
        guards[row["unit"]] = ops["props"](row["unit"], "AllowedCPUs")
    running = {line.split()[0] for line in ops["run"]("systemctl", "list-units", "--type=service",
               "--state=running,activating", "--plain", "--no-legend").splitlines()
               if line.strip().startswith(NATIVE_NAMES)}
    if DISPATCH in running:
        dispatch = ops["props"](DISPATCH, "MemoryMax,MemorySwapMax,ControlGroup")
        require(dispatch == {"MemoryMax": str(CONTROLLER_RAM), "MemorySwapMax": "0",
                             "ControlGroup": f"/system.slice/{DISPATCH}"}
                and f"/system.slice/{DISPATCH}" in Path("/proc/self/cgroup").read_text(),
                "different dispatch process is already active")
        running.remove(DISPATCH)
    supports = support_owners(reuse, ops, running, known)
    unknown = running - known.keys() - guards.keys() - supports.keys()
    require(not unknown, f"unrepresented active units: {sorted(unknown)}")
    incumbents = known | guards | {name: row["owner"] for name, row in supports.items()}
    cpus = ops["cpus"]
    require(all(not cpus(owner["AllowedCPUs"]) & CPU_PAIRS for owner in incumbents.values()),
            "selector physical CPUs overlap an incumbent or guard")
    for cpu in (30, 31):
        sibling = Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list")
        require(cpus(sibling.read_text().strip()) == {cpu, cpu + 64}, f"CPU {cpu} sibling changed")
    for task in Path("/proc").glob("[0-9]*/task/[0-9]*"):
        try:
            mask = os.sched_getaffinity(int(task.name))
            require(len(mask) == os.cpu_count() or mask.isdisjoint(CPU_PAIRS) or not (task / "cmdline").read_bytes(),
                    f"selector would cross pinned task {task.name}")
        except (FileNotFoundError, ProcessLookupError):
            continue
    require(local_path.stat().st_dev == roster["filesystem_device"], "selector HOME backing device changed")
    fs = os.statvfs(local_path)
    memory = {line.split(":")[0]: int(line.split()[1]) * 1024 for line in Path("/proc/meminfo").read_text().splitlines()
              if line.startswith(("MemAvailable:", "MemTotal:"))}
    support_home = sum(row["disk_bytes"] for row in supports.values())
    support_ram = sum(int(row["owner"]["MemoryMax"]) for row in supports.values())
    room = margins(capacity, fs.f_bavail * fs.f_frsize, memory["MemTotal"], memory["MemAvailable"], support_home, support_ram)
    return {"margins": room, "fits": capacity["fits"] and min(room.values()) >= 0,
            "supplemental": supports, "guard_floor_bytes": capacity["guard_floor_bytes"],
            "controller_ram_bytes": CONTROLLER_RAM, "charged_selector_home_bytes": HOME,
            "charged_selector_ram_bytes": RAM}


def census(ops, release, output):
    result = json.loads(ops["run"](release["roster"]["path"], str(output), "--active-census", timeout=40))
    observed, row = evidence(output / "roster.json")
    require(result == observed, "native roster receipt does not identify exact census")
    return observed, row


def repair_build(ops):
    drain, closed = evidence(REPAIR_BUILD / "verified-drain.json", REPAIR_DRAIN_SHA)
    build = read_bound(closed["build"])
    launch = read_bound(closed["launch"])
    require(build["revision"] == "08cc72b020f5f44377ee260f8d87f387a6930a2e"
            and build["invocation_id"] == launch["owner"]["InvocationID"]
            and launch["owner"]["Id"] == REPAIR_BUILDER
            and build["recipe"] == read_bound(launch["admission"])["recipe"]
            and build["publication_authorized"] is closed["publication_authorized"] is closed["admission_issued"] is False
            and ops["closed"](REPAIR_BUILDER, build["invocation_id"])[1] == closed["pid1_success_cursor"],
            "epoch 296 corrected selector build lacks its verified drain")
    image, _ = evidence(REPAIR_BUILD / "output/verify-virtual-inputs",
                        build["artifacts"]["verify-virtual-inputs"]["sha256"], binary=True)
    require(image == build["artifacts"]["verify-virtual-inputs"], "corrected selector build image differs")
    return drain, closed["build"], image, closed["pid1_success_cursor"]


def adapt_build(original, ops=None):
    installation = STATE / "cpu-list-repair-installation.json"
    repair = {}
    build_drain = {"original_drain": original["original_drain"], "cursor": original["cursor"]}
    digest = original["original_image"]["sha256"]
    if installation.exists():
        install_ref, install = evidence(installation)
        drain, repaired, image, cursor = repair_build(ops)
        retired, closed = evidence(STATE / "retired" / FAILED_SELECTOR_IID / "failed-drain.json",
                                   FAILED_SELECTOR_DRAIN_SHA)
        require(install["failed"] == retired and closed["invocation_id"] == FAILED_SELECTOR_IID
                and install["repaired_build"] == repaired and install["repaired_drain"] == drain
                and install["original_image"] == original["original_image"]
                and install["publication_authorized"] is False, "corrected selector installation differs")
        digest = image["sha256"]
        repair = {"repair_installation": install_ref, "repaired_build": repaired}
        build_drain.update(repaired_drain=drain, cursor=cursor)
    expected, _ = evidence(STATE / "output/verify-virtual-inputs", digest, binary=True)
    build = {
        "schema": "foundation-epoch296-selector-install-binding-v1", "verifier": expected,
        "original_build": original["original_build"], "original_image": original["original_image"],
        "qualification": original["qualification"], "publication_authorized": False, **repair,
    }
    build_ref = seal_or_match(STATE / "build-binding.json", build)
    drain_ref = seal_or_match(STATE / "build-drain-binding.json", {
        "schema": "foundation-epoch296-selector-build-drain-binding-v1",
        "build": build_ref, **build_drain,
        "publication_authorized": False,
    })
    return expected, build_ref, drain_ref


def seal_or_match(path, expected):
    if os.path.lexists(path):
        reference, row = evidence(path)
        require(row == expected, f"existing receipt differs: {path}")
        return reference
    return seal(path, expected)


def selector_idle(ops):
    row = ops["props"](SELECTOR, "LoadState,ActiveState,SubState,ControlGroup,Job,MainPID,Type,ExecStart,RuntimeMaxUSec,LimitFSIZE,AllowedCPUs,CPUAffinity,MemoryMax,MemorySwapMax,Requisite,StopPropagatedFrom")
    exact = ("loaded", "inactive", "dead", "", "", "0", "exec", "2h 30min", str(8 << 20), "30-31", str(RAM), "0")
    keys = ("LoadState", "ActiveState", "SubState", "ControlGroup", "Job", "MainPID", "Type", "RuntimeMaxUSec", "LimitFSIZE", "AllowedCPUs", "MemoryMax", "MemorySwapMax")
    image = STATE / "output/verify-virtual-inputs"
    require(tuple(row[key] for key in keys) == exact and ops["cpus"](row["CPUAffinity"]) == {30, 31}
            and HOLDER in row["Requisite"].split() and HOLDER in row["StopPropagatedFrom"].split()
            and f"argv[]={image} verify-restored-prefix ;" in row["ExecStart"]
            and not (CGROUP / SELECTOR).exists(),
            "installed v3 selector unit does not have the exact inactive envelope")


def witness_open(ops, admission, restored, image):
    deadline = time.monotonic() + 15
    while not (STATE / "opened.json").exists():
        require(time.monotonic() < deadline
                and ops["props"](SELECTOR, "ActiveState")["ActiveState"] == "active",
                "selector did not seal its read-only open witness")
        time.sleep(0.1)
    launch_ref, launch = evidence(STATE / "launch.json")
    open_ref, opened = evidence(STATE / "opened.json")
    ready = ops["props"](SELECTOR, OWNER_FIELDS)
    proc = Path("/proc") / ready["MainPID"]
    source_fd = opened["source_fd"]
    lines = dict(line.split(":", 1) for line in (proc / "fdinfo" / str(source_fd)).read_text().splitlines())
    require(launch["schema"] == "foundation-epoch296-long-prefix-selection-launch-v1"
            and launch["admission"] == admission and launch["owner"] == ready and ready["ActiveState"] == "active"
            and launch["process_start_ticks"] == process_ticks(proc)
            and os.readlink(proc / "exe") == image["path"]
            and (proc / "cmdline").read_bytes() == (image["path"] + "\0verify-restored-prefix\0").encode()
            and opened["schema"] == "foundation-epoch296-long-prefix-selection-open-v1"
            and opened["launch"] == launch_ref and opened["restored"] == restored
            and opened["holder_invocation"] == HOLDER_IID and opened["verification_invocation"] == ready["InvocationID"]
            and launch["publication_authorized"] is opened["publication_authorized"] is False
            and source_fd > 2 and int(lines["flags"], 8) & os.O_ACCMODE == os.O_RDONLY
            and opened["object_identity"] == stamp((proc / "fd" / str(source_fd)).stat()),
            "selector opening witness differs from live read-only descriptor")
    live_holder(ops, RUNTIME)
    return {"admission": admission, "launch": launch_ref, "opened": open_ref, "invocation_id": ready["InvocationID"]}


def dispatch(reuse, ops, current, release, installed, original, inputs):
    require(Path(__file__).resolve().parent == STATE and STATE.stat().st_uid == 0
            and stat.S_IMODE(STATE.stat().st_mode) == 0o700, "dispatch requires installed root-owned selector scope")
    catalog, seam, source, _ = inputs
    with (STATE / "dispatch.lock").open("a") as launch_lock:
        fcntl.flock(launch_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if os.path.lexists(STATE / "admission.json"):
            reference, _ = evidence(STATE / "admission.json")
            return {"existing_admission": reference, "new_start": False, "requires_reconciliation": True}
        require(not any(os.path.lexists(STATE / name) for name in ("launch.json", "opened.json", "completion.json", "drain.json")),
                "unexpected existing selector receipts")
        if not os.path.lexists(HOLDER_STATE / "restored.json"):
            return {"waiting_for_restored_receipt": True, "new_start": False}
        initial = reuse["cadence_window"](ops, release, 65)
        selector_idle(ops)
        build_image, build_ref, drain_ref = adapt_build(original, ops)
        holder_ref, holder, mount, mounted, host, _ = live_holder(ops, RUNTIME + CLOSE_MARGIN)
        restore = restored_binding(holder, mounted, host, source, optional=False)
        census_path = BASE / f"horizon262-foundation-roster-296-selector-dispatch-{time.time_ns()}"
        try:
            capacity_ref, book = census(ops, release, census_path)
            return admit_and_start(reuse, ops, release, current, installed, initial, source, catalog, seam,
                                   build_image, build_ref, drain_ref, holder_ref, holder, mount,
                                   restore, capacity_ref, book)
        finally:
            if census_path.is_dir() and not os.path.lexists(STATE / "admission.json"):
                shutil.rmtree(census_path)


def admit_and_start(reuse, ops, release, current, installed, initial, source, catalog, seam,
                    build_image, build_ref, drain_ref, holder_ref, holder, mount, restore,
                    capacity_ref, book):
    with (ops["CONTROL"] / "cycle.lock").open("rb") as cycle:
        fcntl.flock(cycle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        live_release, _, live_install = release_scope(reuse, ops)
        require(reuse["cadence_window"](ops, release, 25) == initial
                and (live_release, live_install) == (current, installed),
                "cadence or installed roster changed across admission")
        live_ref, fresh_holder, fresh_mount, fresh_mounted, fresh_host, seconds = live_holder(ops, RUNTIME + CLOSE_MARGIN)
        require(live_ref == holder_ref and fresh_mount == mount
                and restored_binding(fresh_holder, fresh_mounted, fresh_host, source, optional=False) == restore,
                "holder or restored evidence changed across admission")
        fit = placement(reuse, ops, book, holder_ref, holder["owner"], STATE, release)
        require(fit["fits"] and reuse["cadence_window"](ops, release, 20) == initial,
                f"selector capacity or cadence gate: {fit['margins']}")
        live_holder(ops, RUNTIME + CLOSE_MARGIN)
        admission = seal(STATE / "admission.json", {
            "schema": "foundation-epoch296-long-prefix-selection-admission-v1", "unit": SELECTOR,
            "image": build_image, "build": build_ref, "build_drain": drain_ref,
            "holder": holder_ref, "holder_invocation": HOLDER_IID, "mount": mount, "restored": restore,
            "catalog": catalog, "seam": seam, "census": capacity_ref, "release": current, "installed": installed,
            "cpus": "30-31", "ram_bytes": RAM, "disk_bytes": HOME, "runtime_seconds": RUNTIME,
            "holder_seconds_remaining": seconds, "placement": fit, "publication_authorized": False,
            "recorded_unix_seconds": int(time.time()),
        })
        ops["run"]("systemctl", "start", SELECTOR, timeout=10)
        return witness_open(ops, admission, restore, build_image) | {"placement": fit, "new_start": True}


def verify_completion(complete, launch, opened, admission, restore, prefix, split, iid, identity):
    result = complete["virtual_prefix"]
    require(complete["schema"] == "foundation-epoch296-long-prefix-selection-completion-v1"
            and complete["launch"] == launch and complete["opened"] == opened
            and complete["admission"] == admission and complete["restored"] == restore
            and complete["holder_invocation"] == HOLDER_IID and complete["verification_invocation"] == iid
            and complete["object_identity"] == identity
            and complete["assembly_admitted"] is complete["publication_authorized"] is False
            and result["schema"] == "foundation-epoch296-virtual-assembly-source-v1" and result["epoch"] == 296
            and result["first"] == prefix["first"] and result["last"] == prefix["last"]
            and result["raw_end_exclusive"] == prefix["raw_end_exclusive"]
            and result["last_blockhash"] == prefix["checkpoint_reference_from_first_suffix"]["last_blockhash"]
            and result["source_sha256"] == CLEAR_SHA and result["worker_sha256"] == split["retained_prefix_worker"]["sha256"]
            and result["archive_bytes_written"] == 0 and result["publication_authorized"] is False
            and 0 < result["virtual_bytes"] <= result["indexed_bytes"]
            and result["raw_start"] < result["raw_end_exclusive"], "selector completion differs from signed source target")


def reconcile(ops, inputs):
    require(Path(__file__).resolve().parent == STATE, "reconciliation requires the installed root-owned controller")
    with (STATE / "dispatch.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return reconcile_closed(ops, inputs)


def reconcile_early_failure(ops, admission, scope, state):
    require(state["ActiveState"] == "failed" and state["Result"] != "success"
            and scope["unit"] == SELECTOR and scope["holder_invocation"] == HOLDER_IID,
            "admission lacks a native start receipt and an exact PID 1 failure")
    logs = ops["run"]("journalctl", "-b", "--no-pager", "-o", "json",
                      "--since", f"@{scope['recorded_unix_seconds']}",
                      "_PID=1", "_UID=0", f"UNIT={SELECTOR}",
                      "MESSAGE_ID=d9b373ed55a64feb8242e02dbe79a49c", timeout=10)
    rows = [json.loads(line) for line in logs.splitlines()]
    matches = [row for row in rows if row.get("INVOCATION_ID")
               and state["InvocationID"] in ("", row["INVOCATION_ID"])
               and f"'{state['Result']}'" in row.get("MESSAGE", "")]
    require(len(matches) == 1, "admission lacks a unique PID 1 failure witness")
    failure = matches[0]
    iid = failure["INVOCATION_ID"]
    receipt = seal_or_match(STATE / "failed-drain.json", {
        "schema": "foundation-epoch296-selector-failed-drain-v1", "admission": admission,
        "launch": None, "invocation_id": iid, "manager": state, "pid1_failure_cursor": failure["__CURSOR"],
        "assembly_admitted": False, "publication_authorized": False,
    })
    return {"terminal_success": False, "reason": state["Result"], "invocation_id": iid, "failure": receipt}


def reconcile_closed(ops, inputs):
    admission, scope = evidence(STATE / "admission.json")
    state = ops["props"](SELECTOR, "ActiveState,ControlGroup,ExecMainCode,ExecMainStatus,InvocationID,Job,MainPID,Result")
    require(state["ActiveState"] in ("failed", "inactive") and state["MainPID"] == "0"
            and not state["ControlGroup"] and not state["Job"] and not (CGROUP / SELECTOR).exists(),
            "selector is not fully drained")
    if not os.path.lexists(STATE / "launch.json"):
        return reconcile_early_failure(ops, admission, scope, state)
    launched, launch = evidence(STATE / "launch.json")
    iid = launch["owner"]["InvocationID"]
    require(launch["admission"] == admission and launch["owner"]["Id"] == SELECTOR
            and launch["publication_authorized"] is False and scope["holder_invocation"] == HOLDER_IID,
            "selector launch differs from admitted invocation")
    require(state["InvocationID"] in ("", iid), "PID 1 reports another selector invocation")
    if (state["ActiveState"], state["Result"], state["ExecMainCode"], state["ExecMainStatus"]) != ("inactive", "success", "1", "0"):
        require(state["Result"] != "success" or state["ExecMainStatus"] != "0", "selector PID 1 success evidence is incomplete")
        return {"terminal_success": False, "reason": state["Result"], "invocation_id": iid,
                "failure": seal_or_match(STATE / "failed-drain.json", {
                    "schema": "foundation-epoch296-selector-failed-drain-v1", "launch": launched,
                    "admission": admission, "invocation_id": iid, "manager": state,
                    "assembly_admitted": False, "publication_authorized": False})}
    _, cursor = ops["closed"](SELECTOR, iid)
    opened_ref, opened = evidence(STATE / "opened.json")
    complete_ref, complete = evidence(STATE / "completion.json")
    restore = read_bound(scope["restored"])
    require(opened["launch"] == launched and opened["restored"] == scope["restored"]
            and opened["object_identity"] == restore["archive"]["identity"]
            and opened["verification_invocation"] == iid and opened["holder_invocation"] == HOLDER_IID,
            "selector open witness differs from verified intake")
    _, _, source, split = inputs
    verify_completion(complete, launched, opened_ref, admission, scope["restored"], source["prefix"], split,
                      iid, opened["object_identity"])
    drain = seal_or_match(STATE / "drain.json", {
        "schema": "foundation-epoch296-selector-verified-drain-v1", "launch": launched, "opened": opened_ref,
        "admission": admission, "completion": complete_ref, "verification_invocation": iid,
        "holder_invocation": HOLDER_IID, "pid1_success_cursor": cursor,
        "assembly_admitted": False, "publication_authorized": False,
    })
    return {"terminal_success": True, "drain": drain, "completion": complete_ref, "invocation_id": iid}


def main():
    require(os.geteuid() == 0 and __debug__, "selector controller requires root and unoptimized Python")
    os.umask(0o077)
    action, *args = sys.argv[1:]
    require((action in ("static", "dispatch", "reconcile") and not args) or (action == "quote" and len(args) == 1),
            "use static, quote NEW-CENSUS-PATH, dispatch, or reconcile")
    reuse, ops = load_ops()
    inputs = selection_inputs()
    if action == "reconcile":
        print(json.dumps(reconcile(ops, inputs), indent=2, sort_keys=True))
        return
    current, release, installed = release_scope(reuse, ops)
    original = validate_build(ops, release)
    if action == "dispatch":
        result = dispatch(reuse, ops, current, release, installed, original, inputs)
    else:
        holder_ref, holder, mount, mounted, host, seconds = live_holder(ops)
        result = {"holder": holder_ref, "mount": mount, "release": current, "installed": installed,
                  "original_build": original, "holder_seconds_remaining": seconds,
                  "latest_admission_unix_seconds": math.floor(time.time()) + seconds - RUNTIME - CLOSE_MARGIN,
                  "restored": restored_binding(holder, mounted, host, inputs[2], optional=True),
                  "admitted": False, "publication_authorized": False}
        if action == "quote":
            output = Path(args[0])
            require(output.parent == BASE and output.name.startswith("horizon262-foundation-roster-296-select-v3-")
                    and not os.path.lexists(output), "use a new exact v3 quote output directory under campaign HOME")
            before = reuse["cadence_window"](ops, release, 10)
            reference, row = census(ops, release, output)
            require(reuse["cadence_window"](ops, release, 0) == before
                    and live_holder(ops)[0] == holder_ref, "cadence or holder changed during quote")
            result |= {"census": reference} | placement(reuse, ops, row, holder_ref, holder["owner"], BASE, release)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
