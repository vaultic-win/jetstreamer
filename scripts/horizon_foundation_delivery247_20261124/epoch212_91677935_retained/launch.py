"""Launch the stock epoch 212 private successor after standing admission."""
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
    raise RuntimeError("This launcher requires Python assertions")

BASE = Path("/var/lib/jetstreamer")
ROOT = Path('/home/ubuntu/.jetstreamer-private/qualification-212-91677935-retained-v1')
STATE = Path('/var/lib/jetstreamer/horizon212-91677935-retained-disk-dec12-v1')
UNIT = 'horizon-qualify-212-91677935-retained-disk-v1.service'
GUARD = 'horizon-212-91677935-retained-disk-protective-v1'
TERMINAL = 'epoch212-91677935-retained-disk-terminal-v1.service'
PROFILE = {'path': '/var/lib/jetstreamer/horizon212-91677935-retained-disk-dec12-v1/profile.json', 'sha256': '30987cba760e3d62a4ed99f8b3c9797a95807962961478a6511f49804011f4c1'}
PREFLIGHT = {'path': '/var/lib/jetstreamer/horizon212-91677935-retained-disk-dec12-v1/preflight.json', 'sha256': '9225914f256411a8972abc5144a75788a2fbc6ce58300ad1af393e7072c79ebe'}
STARTUP = {'path': '/var/lib/jetstreamer/horizon212-91677935-retained-disk-dec12-v1/assets/disk_startup.py', 'sha256': 'e829c9ea6813e92da2d515d78c3c8b3cb748839ff2e1e8a37d4b6d1e51f8ac41'}
VERIFIER = "foundation-212-91677935-retained-verification-dispatch-v1.service"
VERIFIER_INSTALL_PATH = BASE / "horizon212-91677935-retained-private-verification-v1/installation.json"
FIRST_WORKER_TIMEOUT = 240
STARTUP_SCOPE = "foundation212-91677935-retained-disk-startup-v1.scope"

COMMON = BASE / "horizon212-91635541-private-verification-v1/dispatch-v2.py"
COMMON_SHA = "c07d3c22dc345023817301fe3870811d303984231039c4374187496dd542e1ba"


def common():
    assert hashlib.sha256(COMMON.read_bytes()).hexdigest() == COMMON_SHA
    return runpy.run_path(str(COMMON))


def encoded(body):
    return (json.dumps(body, indent=2, sort_keys=True) + "\n").encode()


def reference(path, raw):
    return {"path": str(path), "sha256": hashlib.sha256(raw).hexdigest()}

FLAG = "--retained212-91677935-disk-quote"
MONITOR = "monitor-hourly212-91677935-retained-disk-terminal"
PHYSICAL = {*range(20, 26), *range(84, 90)}
PREDECESSOR = BASE / "horizon212-hourly-91635541-runtime-v2/terminal.json"
PREDECESSOR_POH = BASE / "horizon212-91635541-private-verification-v1/verified-drain.json"
PREDECESSOR_UNIT = "horizon-qualify-212-hourly-91635541-v2.service"
PREDECESSOR_GUARD = "horizon-212-hourly-91635541-protective-v2"
BANK_UNIT = "horizon-qualify-212-91642648-frozen-bank-dec11-v1.service"

VERIFICATION_SUPPORT = (
    ("qa-foundation-212-91635541-verification-dispatch-v1.service",
     "qa-foundation-212-91635541-private-verification-v1.service",
     BASE / "horizon212-91635541-private-verification-v1"),
    ("checkpoint-foundation-227-98241655-private-verification.service",
     "qa-foundation-227-98241655-private-verification-v1.service",
     BASE / "horizon227-98241655-private-verification-v1"),
    ("qa-foundation-227-98241655-overlap-dispatch-v1.service",
     "qa-foundation-227-98241655-strict-overlap-v1.service",
     BASE / "horizon227-checkpoint-98241655-retained-production-v1/strict-overlap-run-v1"),
    ("qa-foundation-230-99633916-verification-dispatch-v1.service",
     "qa-foundation-230-99633916-private-verification-v1.service",
     BASE / "horizon230-99633916-private-verification-v1"),
    ("qa-foundation-230-99633916-overlap-dispatch-v1.service",
     "qa-foundation-230-99633916-private-overlap-v1.service",
     BASE / "horizon230-99633916-private-overlap-v1"),
    ("qa-foundation-264-114086812-disk-poh-dispatch-v1.service",
     "qa-foundation-264-114086812-disk-poh-v1.service",
     BASE / "horizon264-114086812-retained-disk-poh-v1"),
    ("qa-foundation-266-115114663-verification-dispatch-v1.service",
     "foundation-266-through-115114663-full-poh-v1.service",
     BASE / "horizon266-through-115114663-full-poh-v1"),
)


def wait(check, timeout, reason):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        result = check()
        if result is not None:
            return result
        time.sleep(0.15)
    raise TimeoutError(reason)


def protected_floor(quote, profile):
    capacity = quote["capacity"]
    scope = quote["focused_212_quote"]
    assert quote["schema"] == "foundation-epoch212-91677935-retained-disk-roster-v1"
    assert quote["admission_issued"] is False and capacity["fits"] is True
    assert capacity["protected_226_suffix_state"] == "verified-closed"
    assert scope["profile"] == PROFILE and scope["preflight"] == PREFLIGHT
    assert set(scope["exclusive_online_cpus"]) == PHYSICAL
    assert scope["workspace_filesystem"] == "ext4" and scope["kernel_filesystem_quota"] is False
    assert scope["sampled_tree_cap_bytes"] == profile["disk_bytes_whole_tree"]
    assert scope["filesystem_guard_sampling_allowance_bytes"] == profile["filesystem_guard_sampling_allowance_bytes"]
    assert capacity["candidate_disk_bytes"] == profile["placement_home_bytes"]
    assert capacity["candidate_total_memory_bytes"] == (147 << 30) + (512 << 20)
    assert scope["predecessor_terminal"] == profile["predecessor_terminal"]
    assert scope["predecessor_poh_drain"] == profile["predecessor_poh_drain"]
    assert scope["bootstrap_bank_witness"] == profile["bootstrap_bank_witness"]
    minimum = scope["minimum_free_bytes"]
    assert minimum > 0 and minimum == capacity["protected_existing_disk_bytes"] - capacity["guard_floor_bytes"] + (128 << 20)
    return minimum


def require_bootstrap_turnover(ops, quote):
    ref, bound, props = (ops[k] for k in ("reference", "bound", "props"))
    scope = dict(quote["focused_212_quote"], predecessor_terminal=ref(PREDECESSOR), predecessor_poh_drain=ref(PREDECESSOR_POH))
    terminal_ref = scope["predecessor_terminal"]
    poh_ref = scope["predecessor_poh_drain"]
    assert terminal_ref == ref(PREDECESSOR) and poh_ref == ref(PREDECESSOR_POH)
    terminal = bound(terminal_ref)
    poh = bound(poh_ref)
    assert terminal["state"] == "checkpoint-verified" and terminal["last_slot"] == 91_635_541
    assert terminal["guard_drained"] and terminal["producer_drained"]
    assert terminal["private_output"]["native_manifest_complete_verified"]
    assert terminal["publication_authorized"] is poh["publication_authorized"] is False
    completion = bound(poh["completion"])
    assert completion["closure"]["terminal"] == terminal_ref and completion["full_poh_verified"] is True
    assert terminal["invocation_id"] == "1c9ce45593334e12b4c276f89346e30e"
    assert completion["closure"]["archive"] == terminal["private_output"]["archive"] and poh["pid1_success"]
    witness = bound(scope["bootstrap_bank_witness"])
    assert witness["producer_drained"] and witness["guard_drained"]
    freeze = witness["result"]
    assert freeze["comparison"]["consensus_match"] and not freeze["comparison"]["differing_consensus_fields"]
    assert freeze["checkpoint"]["slot"] == 91_635_541 and freeze["checkpoint"]["next_write_version"] == 92024232604
    assert freeze["reference"]["next_write_version"] == 92000597123 and freeze["replay_entries_processed"] == 0
    assert freeze["worker_handshake"]["backend_id"] == "solana-v1.6.16"
    assert freeze["reference"] == terminal["private_output"]["terminal_checkpoint"]
    assert freeze["checkpoint"]["write_count"] == 0 and freeze["reference"]["write_count"] == 982
    for stem in (PREDECESSOR_GUARD, BANK_UNIT.removesuffix(".service") + "-guard"):
        assert props(stem + ".timer", "ActiveState,Job") == {"ActiveState":"inactive","Job":""}
    for unit in (PREDECESSOR_UNIT, "epoch212-hourly-91635541-terminal-v2.service", "qa-foundation-212-91635541-private-verification-v1.service", PREDECESSOR_GUARD + ".service", BANK_UNIT, BANK_UNIT.removesuffix(".service") + "-guard.service"):
        owner = props(unit, "ActiveState,MainPID,ControlPID,ControlGroup,Job")
        assert owner["ActiveState"] in ("inactive", "failed")
        assert [owner[k] for k in ("MainPID", "ControlPID", "ControlGroup", "Job")] == ["0", "0", "", ""]
        assert not (Path("/sys/fs/cgroup/system.slice") / unit).exists()
    return terminal_ref, poh_ref


def predecessor_guard(ops, terminal):
    # The original producer and watcher both succeeded. The last guard ran after
    # PID 1 had recorded exit and is retained as an exhausted failed unit.
    guard=terminal["guard"]
    assert terminal["invocation_id"]=="ea8dbdfa155647869c998f9666a76744"
    assert terminal["producer"]["Result"]=="success" and terminal["producer"]["ExecMainStatus"]=="0"
    assert int(terminal["producer"]["ExecMainExitTimestampMonotonic"]) < int(guard["ExecMainStartTimestampMonotonic"])
    assert guard["Id"]=="horizon-212-91671049-retained-disk-protective-v1.service"
    assert guard["InvocationID"]=="8ff1ecb3b94b40a6a702dceb8874c83f"
    assert guard["ActiveState"]=="failed" and guard["Result"]=="exit-code" and guard["ExecMainStatus"]=="1"
    assert [guard[k] for k in ("MainPID","ControlPID","Job","ControlGroup")]==["0","0","",""]
    ops["drained"](guard["Id"],{k:guard[k] for k in ("ActiveState","MainPID","ControlPID","ControlGroup","Job",
        "InvocationID","Result","ExecMainStatus","ExecMainStartTimestampMonotonic","ExecMainExitTimestampMonotonic")})


def require_turnover(ops, quote):
    require_bootstrap_turnover(ops, quote)
    bound = ops["bound"]
    profile = bound(PROFILE)
    refs = profile["verified_overlap"]
    scope = quote["focused_212_quote"]
    assert scope["predecessor_terminal"] == refs["terminal"] == profile["predecessor_terminal"]
    assert scope["predecessor_poh_drain"] == refs["drain"] == profile["predecessor_poh_drain"]
    terminal, poh, done, drain, strict = [bound(refs[k]) for k in ("terminal", "full_poh", "completion", "drain", "prior_strict_overlap")]
    assert refs["original_unit_succeeded"] and profile["predecessor_original_unit_succeeded"]
    assert terminal["state"] == "checkpoint-verified" and terminal["producer_drained"] and terminal["guard_drained"]
    assert terminal["invocation_id"] == poh["producer_invocation"] == refs["producer_invocation"]
    assert poh["verifier_invocation"] == drain["verifier_invocation"] == refs["full_poh_invocation"] == refs["overlap_invocation"]
    assert done["full_poh"] == refs["full_poh"] and done["strict_overlap"] == refs["prior_strict_overlap"]
    assert drain["completion"] == refs["completion"] and drain["guarded_producer_closed"] and drain["pid1_success_cursor"].startswith("s=")
    assert done["strict_overlap_verified"] and done["full_poh_verified"] and strict["strict_overlap_accepted"]
    assert (poh["positions"],poh["blocks"],poh["skipped_slots"]) == (35508,31000,4508)
    assert (strict["first_slot"],strict["last_slot"],strict["raw_write_start"],strict["raw_write_end_exclusive"]) == (91635542,91664048,92024232604,92087357381)
    for key in ("archive","manifest"):
        row=terminal["private_output"][key];meta=Path(row["path"]).stat()
        assert row==poh[key] and tuple(row["identity"][k] for k in ("device","inode","bytes","mtime_ns","ctime_ns")) == (meta.st_dev,meta.st_ino,meta.st_size,meta.st_mtime_ns,meta.st_ctime_ns)
    for unit in (terminal["unit"],"epoch212-91671049-retained-disk-terminal-v1.service","qa-foundation-212-91671049-retained-private-verification-v1.service","foundation-212-91671049-retained-verification-dispatch-v1.service","foundation-212-91671049-retained-verification-collect-v1.service"):
        ops["drained"](unit)
    predecessor_guard(ops, terminal)
    assert ops["props"]("horizon-212-91671049-retained-disk-protective-v1.timer","ActiveState,Job")=={"ActiveState":"inactive","Job":""}
    assert (strict["positions"],strict["blocks"],strict["skipped_slots"])==(28507,24900,3607)
    assert (refs["positions"],refs["blocks"],refs["skips"])==(35508,31000,4508)
    assert refs["checkpoint"]==terminal["private_output"]["terminal_checkpoint"]==profile["checkpoint_obligations"]["91671049"]
    assert refs["raw_write_end_exclusive"]==refs["checkpoint"]["next_write_version"]==92103290853
    return refs["terminal"], refs["drain"]


def installed_sources():
    local = "epoch212_91677935_retained/"
    return {
        local + "launch.py": STATE / "launch.py",
        local + "prepare_verification.py": STATE / "prepare_verification.py",
        local + "account_controller.py": STATE / "account_controller.py",
        local + "disk_startup.py": Path(STARTUP["path"]),
        "epoch230_99633916_disk_runtime/disk_layout.py": STATE / "assets/disk_layout.py",
        "epoch229_98977566_trace/epoch227_split_startup.py": STATE / "assets/epoch227_split_startup.py",
        "epoch229_demotion_startup.py": STATE / "assets/epoch229_demotion_startup.py",
    }


def profile_provenance(ops, profile, preflight):
    accepted = ops["bound"]({
        "path": "/var/lib/jetstreamer/horizon212-91677935-runtime-build-dec12-v1/accepted-build.json",
        "sha256": "2121e0f3d024e65e5e460493ea80f016b96e64acad2cba386202f0dedf9e93d0",
    })
    assert accepted["tests_passed"] is True and accepted["cgroup_drained"] is True
    assert accepted["normal_tests_passed"] == 18 and accepted["ignored_tests_passed"] == 3
    assert accepted["actual_retained_input_tests_passed"] is True and accepted["pid1_success"]
    assert accepted["source_revision"] == "8886b871e069f667f632e69a6a65fc07e3358072"
    assert accepted["source"]["sha256"] == "5f9de3d616b5c1f8e712421186fda34b19387ea528c9797ce60a758045b081d6"
    assert accepted["parent_verified_drain"] == profile["parent_verified_drain"]
    assert ops["reference"](accepted["artifact"]["path"]) == accepted["artifact"]
    source = "tools/horizon257-source-profile/src/bin/epoch212_91677935_runtime.rs"
    assert hashlib.sha256(ops["git"]("show", accepted["source_revision"] + ":" + source)).hexdigest() == accepted["source"]["sha256"]
    namespace = ops["bound"](profile["exact_disk_namespace_fixture"])
    assert profile["exact_disk_namespace_fixture"] == preflight["exact_disk_namespace_fixture"]
    scope = ops["bound"](namespace["scope"])
    operator = ops["bound"]({
        "path": "/var/lib/jetstreamer/horizon212-91677935-workerless-dec12-v1/source.json",
        "sha256": "f6f70d7a457df0f28b63dea8031216d5fd6f7bb95bda0fe6f78d3e88da4ccb8b",
    })
    assert scope["source"] == operator and operator["runtime_consumer"]["sha256"] == accepted["artifact"]["sha256"]
    assert operator["parent_verified_drain"] == accepted["parent_verified_drain"]
    assert operator["prospective_inputs"] == profile["prospective_inputs"]
    assert scope["node"] == profile["node"] and scope["worker"] == profile["worker"]
    assert namespace["producer_drained"] and namespace["guard_drained"] and not namespace["worker_started"]
    budget = ops["bound"](preflight["guarded_budget"])
    assert preflight["guarded_budget"]=={"path":str(STATE/"budget-evidence.json"),"sha256":"565ac8c2fb206956e3345851456ff5d5ccea66ff4b71524cd82cb88d817d476e"}
    old = ops["bound"](preflight["original_profile"])
    before = ops["bound"](preflight["original_preflight"])
    assert old["disk_bytes_whole_tree"]==320<<30 and old["placement_home_bytes"]==(330<<30)+(128<<20)
    assert before["profile"]=={"path":str(STATE/"profile.json"),"sha256":preflight["original_profile"]["sha256"]}
    assert old["producer_ram_bytes"]==budget["producer_memory_bytes"]==144<<30
    assert profile["placement_home_bytes"]==budget["placement_home_bytes"]==(138<<30)+(128<<20)
    assert profile["disk_bytes_whole_tree"]==budget["tree_cap_bytes"]==128<<30
    assert profile==dict(old,disk_bytes_whole_tree=128<<30,placement_home_bytes=(138<<30)+(128<<20))
    assert before=={**{k:v for k,v in preflight.items() if k not in ("original_profile","original_preflight","guarded_budget")},"profile":before["profile"]}
    return accepted


def standing(ops, release_digest):
    ref, bound = ops["reference"], ops["bound"]
    assert re.fullmatch(r"[0-9a-f]{64}", release_digest)
    release_ref = {"path": str(STATE / f"dispatch-release-{release_digest}.json"), "sha256": release_digest}
    release = bound(release_ref)
    assert release["schema"] == "foundation-epoch212-91677935-retained-dispatch-release-v1"
    assert release["boot_id"] == Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    assert release["admission_issued"] is release["publication_authorized"] is False
    enrolled = release["retained212_91677935"]
    assert enrolled["profile"] == PROFILE and enrolled["preflight"] == PREFLIGHT
    assert enrolled["launcher"] == ref(Path(__file__)) and enrolled["startup"] == STARTUP
    revision = release["operator_revision"]
    assert re.fullmatch(r"[0-9a-f]{40}", revision)
    tip = ops["git"]("rev-parse", "origin/account-updates").decode().strip()
    ops["git"]("merge-base", "--is-ancestor", revision, tip)
    ops["git"]("merge-base", "--is-ancestor", "591d8b0bd761b7b3876ab10d6ce9ade409a10173", revision)
    tree = "scripts/horizon_foundation_delivery247_20261124/"
    installed = installed_sources()
    for source, target in installed.items():
        expected = ref(target)["sha256"]
        for commit in (revision, tip):
            assert hashlib.sha256(ops["git"]("show", f"{commit}:{tree}{source}")).hexdigest() == expected
    for title, artifact in (("collector", enrolled["collector"]), ("roster", release["roster"]), ("fleet", release["fleet"])):
        build = bound(release["native_builds"][title])
        assert build["artifact"] == artifact and build["tests_passed"] is True
        assert build["source_revision"] == revision or ops["git"](
            "merge-base", "--is-ancestor", build["source_revision"], revision) == b""
        assert build["source_hashes"]
        for source, digest in build["source_hashes"].items():
            assert hashlib.sha256(ops["git"]("show", f"{tip}:{source}")).hexdigest() == digest, source
    assert not (STATE / "assets/__pycache__").exists()
    for artifact in (release["roster"], release["fleet"], enrolled["collector"], STARTUP):
        assert ref(artifact["path"]) == artifact
    assert ref(STATE / "profile.json") == PROFILE and ref(STATE / "preflight.json") == PREFLIGHT
    profile, preflight = bound(PROFILE), bound(PREFLIGHT)
    profile_provenance(ops, profile, preflight)
    assert preflight["native_mount_and_cli_preflight_passed"] and preflight["profile"] == PROFILE
    assert ref(profile["bootstrap_bank_witness"]["path"]) == profile["bootstrap_bank_witness"]
    assert profile["unit"] == UNIT and profile["run_root"] == str(ROOT)
    fixture = bound(preflight["exact_disk_namespace_fixture"])
    assert fixture["producer_drained"] and fixture["guard_drained"] and not fixture["worker_started"]
    assert fixture["stdout"] == preflight["qualified_namespace_stdout"]
    observed = bound(fixture["stdout"])
    assert observed["invocation"] == fixture["invocation"] and observed["kernel_worker_execve_errno"] == "EACCES"
    assert observed["bound_worker_noexec"] and observed["readonly_inputs"] == 4 and not observed["worker_started"]
    assert preflight["compiled_source"] == profile["compiled_source"]
    compiled = bound(profile["compiled_source"])
    assert compiled["stock_node"] == profile["node"] and compiled["stock_worker"] == profile["worker"]
    install = bound(ref(VERIFIER_INSTALL_PATH))
    scope = bound(install["scope"])
    assert scope["roster_release"] == release_ref and scope["guarded_replay_profile"] == PROFILE
    assert install["actor"] == scope["actor"] == ref(VERIFIER_INSTALL_PATH.parent / "verify-private.py")
    assert scope["handback_unit"] == VERIFIER and not scope["publication_authorized"]
    assert scope["verification_roster"] == release["native_builds"]["roster"]
    assert install["admission_issued"] is False and install["publication_authorized"] is False
    for name in (scope["handback_unit"], scope["collection_unit"]):
        loaded = ops["props"](name, "LoadState,ActiveState,Job,FragmentPath,ExecStart")
        assert loaded["LoadState"] == "loaded" and loaded["ActiveState"] == "inactive" and not loaded["Job"]
        assert Path(loaded["FragmentPath"]).resolve() == VERIFIER_INSTALL_PATH.parent / name
        assert str(scope["actor"]["path"]) in loaded["ExecStart"]
        assert ref(VERIFIER_INSTALL_PATH.parent / name) == install["units"][name]
    assert install["scope"]["sha256"] in ops["props"](VERIFIER,"ExecStart")["ExecStart"]
    trusted_collector(ops, release)
    return release_ref, release, profile


def verification_support(running):
    rows = {}
    for dispatcher, verifier, directory in VERIFICATION_SUPPORT:
        if dispatcher in running:
            invocation = running[dispatcher]["InvocationID"]
            assert re.fullmatch("[0-9a-f]{32}", invocation), dispatcher
            rows[dispatcher] = (directory / f"dispatch-{invocation}.json", "owner", 0)
        rows[verifier] = (directory / "launch.json", "owner", 64 << 20)
    return rows



def projected_controller(census):
    support = STATE / "account_controller.py"
    assert hashlib.sha256(support.read_bytes()).hexdigest() == "2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994"
    return runpy.run_path(str(support))["projected"](census)


def held_receiver_ram(owners):
    path = Path("/var/lib/jetstreamer/horizon229-98979572-parent-compiler-controls-dec10-v2/price-aux.py")
    assert hashlib.sha256(path.read_bytes()).hexdigest() == "4cc7a5270da267975e7a938479dba63d4589fede5acfa975938088821b35033c"
    mounts = runpy.run_path(str(path))["receivers"]()
    charge = sum(row["application_ram_bytes"] for name, row in mounts.items()
                 if not row["active"] or name not in owners)
    return mounts, charge


def match_live(ops, quote):
    support = ops["support_tools"]()
    running = support["running"]()
    extra = verification_support(running)
    # The focused quote carries the same sealed owner and guard rows as a census.
    # Reuse only the support-accounting shape here. The fit below uses the actual
    # focused capacity, which already includes the full candidate reservation.
    owner_snapshot = quote | {"schema": "foundation-active-capacity-census-v1"}
    owner_snapshot, controller_identity = projected_controller(owner_snapshot)
    owners, guards, supplemental, extra_disk, extra_ram = support["live_scope"](owner_snapshot, extra)
    mounts, mount_ram = held_receiver_ram(owners)
    extra_ram += mount_ram
    for owner in owners.values():
        assert owner["AllowedCPUs"] and not support["cpus"](owner["AllowedCPUs"]) & PHYSICAL, owner["Id"]
    for name in guards:
        assert not support["cpus"](ops["props"](name, "AllowedCPUs")["AllowedCPUs"]) & PHYSICAL, name
    for task in Path("/proc").glob("[0-9]*/task/[0-9]*"):
        try:
            affinity = os.sched_getaffinity(int(task.name))
            assert len(affinity) == os.cpu_count() or not affinity & PHYSICAL or not (task / "cmdline").read_bytes(), task
        except (FileNotFoundError, ProcessLookupError):
            continue
    capacity = quote["capacity"]
    storage = os.statvfs(ROOT.parent)
    current_ram = next(int(line.split()[1]) << 10 for line in Path("/proc/meminfo").read_text().splitlines()
                       if line.startswith("MemAvailable:"))
    margins = {
        "home": min(storage.f_bavail * storage.f_frsize, capacity["available_disk_bytes"]) -
        capacity["required_disk_bytes"] - extra_disk,
        "hard_ram": capacity["host_total_memory_bytes"] - capacity["required_hard_memory_bytes"] - extra_ram,
        "live_ram": min(current_ram, capacity["available_memory_bytes"]) -
        capacity["required_remaining_memory_bytes"] - extra_ram,
    }
    assert min(margins.values()) >= 0, margins
    assert 0 <= time.time() - quote["recorded_unix_seconds"] <= 90
    support["assert_same_running"](owners, quote)
    assert projected_controller(quote)[1] == controller_identity
    return {"controller227": controller_identity, "ram_custody": mounts, "additional_mount_ram_bytes": mount_ram, "owners": owners, "guard_units": sorted(guards), "support": supplemental, "margins": margins}


def write_plan(path, value):
    raw = encoded(value)
    with path.open("xb") as stream:
        os.fchown(stream.fileno(), 0, 1000)
        os.fchmod(stream.fileno(), 0o440)
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    fd = os.open(path.parent, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    return reference(path, raw)

def project(profile):
    assert not ROOT.exists() and ROOT.parent.stat().st_dev == STATE.stat().st_dev == profile["filesystem_device"]
    ROOT.mkdir(mode=0o700)
    os.chown(ROOT, 1000, 1000)
    for name in ("input", "ledger", "output", "receipts", "scratch", "state", "metadata"):
        directory = ROOT / name
        directory.mkdir(mode=0o700)
        os.chown(directory, 1000, 1000)
    for name, mode in (("startup", 0o755), ("tokens", 0o700), ("guard-receipts", 0o700)):
        (STATE / name).mkdir(mode=mode)
        os.chmod(STATE / name, mode)
    binds = []
    for row in profile["readonly_bindings"]:
        source, target = Path(row["path"]), Path(row["destination"])
        assert source.resolve() == source and target.is_relative_to(ROOT)
        metadata = source.lstat()
        assert stat.S_ISREG(metadata.st_mode)
        assert (metadata.st_dev, metadata.st_ino, metadata.st_size, metadata.st_ctime_ns, metadata.st_mtime_ns) == tuple(
            row[key] for key in ("device", "inode", "size", "ctime_ns", "mtime_ns"))
        target.parent.mkdir(parents=True, exist_ok=True, mode=0o755)
        for directory in target.parents:
            if directory == ROOT:
                break
            meta = directory.lstat()
            assert stat.S_ISDIR(meta.st_mode) and meta.st_uid in (0, 1000), directory
            if meta.st_uid == 0:
                directory.chmod(0o755)
        with target.open("xb") as stream:
            os.fchmod(stream.fileno(), 0o444)
        binds.append(f"{source}:{target}")
    assert len(binds) == len(profile["readonly_bindings"]) == 4
    source, target = runpy.run_path(STARTUP["path"])["metadata_alias"](profile)
    original = Path(source["path"])
    assert hashlib.sha256(original.read_bytes()).hexdigest() == source["sha256"]
    assert original.resolve() == original and not original.stat().st_mode & 0o222
    with target.open("xb") as stream:
        os.fchmod(stream.fileno(), 0o444)
    binds.append(f"{original}:{target}")
    return binds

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

def exact_worker(ops, plan, profile, pid, invocation):
    for path in sorted((STATE / "guard-receipts").glob("sample-*.json")):
        sample = json.loads(path.read_bytes())
        if sample["producer_invocation_id"] != invocation or sample["workers"] == []:
            continue
        assert sample["plan_sha256"] == plan["sha256"] and sample["producer"]["pid"] == pid
        assert sample["guard_sha256"] == profile["guard"]["sha256"]
        assert sample["producer_stop_enabled"] and sample["trip_reason"] is None
        assert len(sample["workers"]) == 1
        proc = Path("/proc") / str(sample["workers"][0][0])
        try:
            checked_worker_identity(proc, profile["worker"]["sha256"])
        except (FileNotFoundError, ProcessLookupError):
            continue
        if not runpy.run_path(STARTUP["path"])["native"].completed_sample(
            GUARD + ".service", sample["guard_invocation_id"]
        ):
            continue
        os.chmod(path, 0o400)
        return ops["reference"](path)
    return None

def trusted_collector(ops, release):
    COLLECTOR = Path(release["retained212_91677935"]["collector"]["path"])
    image = ops["reference"](COLLECTOR)
    assert image["sha256"] == release["retained212_91677935"]["collector"]["sha256"]
    assert COLLECTOR.lstat().st_nlink == 1
    for directory in COLLECTOR.parents:
        metadata = directory.lstat()
        assert stat.S_ISDIR(metadata.st_mode) and metadata.st_uid == 0 and not metadata.st_mode & 0o022
    return image

def runner_plan(profile, floor):
    return {
        "schema": "foundation-epoch212-91677935-retained-disk-startup-v1", "unit": UNIT, "profile": PROFILE,
        "run_root": str(ROOT), "guard": profile["guard"],
        "maximum_root_physical_bytes": profile["disk_bytes_whole_tree"],
        "node_sha256": profile["node"]["sha256"], "argv": profile["argv"],
        "guard_plan_path": str(STATE / "guard-plan.json"), "minimum_free_bytes": floor,
        "release_root": str(STATE / "startup"), "disk_layout_sha256": profile["ext4_layout_helper"]["sha256"],
    }


def start(ops, release, profile, quote_ref, quote, fit):
    ref, bound, publish, props, run = (ops[key] for key in ("reference", "bound", "publish", "props", "run"))
    floor = protected_floor(quote, profile)
    collector = trusted_collector(ops, release)
    turnover, _ = require_turnover(ops, quote)
    for name in (UNIT, GUARD + ".service", GUARD + ".timer", TERMINAL):
        assert props(name, "LoadState,ActiveState,Job") == {
            "LoadState": "not-found", "ActiveState": "inactive", "Job": "",
        }
    binds = project(profile)
    admission = publish(STATE / "admission.json", {
        "schema": "foundation-epoch212-focused-admission-v1", "epoch": 212, "profile": PROFILE,
        "preflight": PREFLIGHT, "bootstrap_custody": profile["bootstrap_custody"], "roster": quote_ref,
        "first_slot": 91_635_542, "first_recorded_slot": 91_635_542, "last_slot": 91_677_935,
        "minimum_free_bytes": floor, "bootstrap_bank_witness": profile["bootstrap_bank_witness"], "predecessor_terminal": turnover, "fit": fit,
        "admitted": True, "publication_authorized": False,
    })
    plan = write_plan(STATE / "runner-plan.json", runner_plan(profile, floor))
    startup = runpy.run_path(STARTUP["path"])
    startup["scope"](bound(plan))
    properties = dict(profile["properties"], CPUAffinity="20-23", MemoryMax=str(profile["producer_ram_bytes"]),
                      NoNewPrivileges="yes", RuntimeMaxSec=str(profile["runtime_maximum_seconds"]))
    settings = tuple(f"{k}={v}" for k, v in properties.items()) + (
        "User=1000", "Group=1000", "Type=exec", "KillMode=control-group", "Restart=no",
        "OOMPolicy=kill", "TimeoutStopSec=15", "UMask=0077", f"ReadWritePaths={ROOT}",
        f"ReadOnlyPaths=/tmp /var/tmp {ROOT / 'ledger/compact-indexes'}",
        f"BindReadOnlyPaths={' '.join(binds)}", f"NoExecPaths={ROOT / 'metadata/epoch-hashes.txt'}", "StandardOutput=journal", "StandardError=inherit",
    )
    try:
        run("systemd-run", "--quiet", f"--unit={UNIT}", *(f"--property={item}" for item in settings),
            *(f"--setenv={key}={value}" for key, value in profile["environment"].items()),
            "/usr/bin/python3", "-IB", STARTUP["path"], "--run", plan["path"], plan["sha256"], timeout=15)
        ready = ROOT / "receipts/startup-ready.json"
        wait(lambda: ready if ready.is_file() else None, 15, "epoch 212 inert startup produced no readiness")
        identity = startup["native"].producer_identity(UNIT)
        invocation, pid = identity["producer_invocation_id"], identity["main_pid"]
        guard = publish(STATE / "guard-plan.json", {
            "schema": "jetstreamer-horizon-standalone-guard-plan-v1", "unit": UNIT,
            "invocation_id": invocation, "filesystem": "/home/ubuntu", "worker_root": str(ROOT),
            "minimum_free_bytes": floor, "maximum_root_physical_bytes": profile["disk_bytes_whole_tree"],
            "maximum_worker_vmas": 3_500_000, "receipt_directory": str(STATE / "guard-receipts"),
        })
        image = profile["guard"]
        assert ref(image["path"]) == image
        guard_args = (image["path"], guard["path"], "--plan-sha256", guard["sha256"], "--self-sha256", image["sha256"])
        run(*guard_args, "--validate-plan-only", timeout=10)
        run("systemd-run", "--quiet", f"--unit={GUARD}", "--on-active=150ms", "--on-unit-inactive=5s",
            "--timer-property=AccuracySec=100ms", "--property=Type=oneshot", "--property=AllowedCPUs=24",
            "--property=CPUAffinity=24", "--property=MemoryMax=1G", "--property=MemorySwapMax=0",
            "--property=TimeoutStartSec=20", "--property=StartLimitIntervalSec=0", *guard_args, timeout=15)
        startup_root = STATE / "startup" / invocation
        startup_root.mkdir(mode=0o755)
        startup_root.chmod(0o755)
        token_root = STATE / "tokens" / invocation
        token_root.mkdir(mode=0o700)
        held = startup["issue"](Path(plan["path"]), plan["sha256"])
        startup_ref = publish(STATE / "startup-release.json", held)
        token = publish(token_root / "guard-admission.json", {
            "unit": UNIT, "invocation_id": invocation, "guard_plan": guard, "admission": admission,
            "guard_timer_invocation": held["timer"]["InvocationID"],
        })
        accepted = publish(STATE / "guard-release-fit.json", {
            "schema": "foundation-epoch212-91677935-disk-guard-release-fit-v1", "roster": quote_ref,
            "guard_plan": guard, "startup_release": startup_ref, "invocation_id": invocation,
            "publication_authorized": False,
        })
        sample = wait(lambda: exact_worker(ops, guard, profile, pid, invocation), FIRST_WORKER_TIMEOUT,
                      "invocation-bound guard did not observe the historical worker")
        runner = props(UNIT, "ActiveState,SubState,InvocationID,MainPID,NRestarts,LoadState,Result")
        assert runner == {
            "ActiveState": "active", "SubState": "running", "InvocationID": invocation,
            "MainPID": str(pid), "NRestarts": "0", "LoadState": "loaded", "Result": "success",
        }
        registration = publish(STATE / "cadence-registration.json", {
            "schema": "jetstreamer-historical-performance-launch-receipt-v1",
            "kind": "epoch212-private-91677935-retained-disk-window", "epoch": 212, "unit": UNIT,
            "run_root": str(ROOT), "invocation_id": invocation, "main_pid": pid,
            "process_start_ticks": identity["main_pid_start_ticks"], "bootstrap_slot": 91_635_541,
            "first_replay_slot": 91_635_542, "target_slot": 91_677_935, "terminal_slot": 91_677_935,
            "launched": True, "entry_replay_requested": True, "canonical_epoch_publication_authorized": False,
            "node_path": profile["node"]["path"], "worker": profile["worker"], "profile": PROFILE,
            "bootstrap_custody": profile["bootstrap_custody"], "admission": admission, "runner_plan": plan,
            "launch_token": token, "guard_plan": guard, "active_guard": sample, "guard_release_fit": accepted,
            "evidence": {"units": [{"unit": UNIT, "invocation_id": invocation, "main_pid": pid,
                                     "load_state": runner["LoadState"], "active_state": runner["ActiveState"],
                                     "sub_state": runner["SubState"], "restarts": int(runner["NRestarts"]), "result": runner["Result"]}]},
            "remote_mutations": False, "r2_mutations": False,
        })
        run("systemd-run", "--quiet", f"--unit={TERMINAL}", "--property=Type=exec", f"--property=OnSuccess={VERIFIER}",
            "--property=AllowedCPUs=25", "--property=CPUAffinity=25", "--property=MemoryMax=2G",
            "--property=MemorySwapMax=0", "--property=RuntimeMaxSec=36240", "--property=NoNewPrivileges=yes",
            "--property=KillMode=control-group", "--property=TimeoutStopSec=10", "--property=Restart=no",
            "--property=UMask=0077", collector["path"], MONITOR, registration["sha256"], timeout=15)
        owner = props(TERMINAL, "ActiveState,InvocationID,MainPID,AllowedCPUs,MemoryMax,MemorySwapMax,OnSuccess")
        assert owner["ActiveState"] == "active" and owner["AllowedCPUs"] == "25" and owner["OnSuccess"] == VERIFIER
        watcher = publish(STATE / "terminal-watcher.json", {
            "schema": "foundation-epoch212-hourly-terminal-watcher-v1", "unit": TERMINAL,
            "registration": registration, "artifact": collector, "watcher": owner,
            "private_verification_installed": ref(VERIFIER_INSTALL_PATH), "publication_authorized": False,
        })
        return {"launch": registration, "first_live_guard": sample, "watcher": watcher}
    except Exception as error:
        # PID 1 must drain the exact producer before the protection timer is disarmed.
        if props(UNIT, "LoadState")["LoadState"] != "not-found":
            run("systemctl", "stop", UNIT, timeout=30)
        producer = props(UNIT, "ActiveState,MainPID,ControlPID,ControlGroup,Job")
        assert producer["ActiveState"] in ("inactive", "failed")
        assert (producer["MainPID"], producer["ControlPID"], producer["ControlGroup"], producer["Job"]) == (
            "0", "0", "", "",
        )
        assert not (Path("/sys/fs/cgroup/system.slice") / UNIT).exists()
        for name in (GUARD + ".timer", GUARD + ".service", TERMINAL):
            if props(name, "ActiveState")["ActiveState"] in ("active", "activating", "deactivating"):
                run("systemctl", "stop", name, timeout=20)
        registration_path = STATE / "cadence-registration.json"
        if registration_path.is_file():
            registration_path.rename(STATE / "failed-cadence-registration.json")
        publish(STATE / "failed-startup.json", {"reason": repr(error), "publication_authorized": False})
        raise

def check_scope(ops, profile):
    startup = runpy.run_path(STARTUP["path"])
    plan = runner_plan(profile, 1)
    startup["scope"](plan)
    rejected = []
    for key, value in (("unit", PREDECESSOR_UNIT), ("profile", PREFLIGHT), ("minimum_free_bytes", 0),
                       ("maximum_root_physical_bytes", 1), ("node_sha256", "0" * 64),
                       ("argv", [profile["node"]["path"]])):
        try:
            startup["scope"](plan | {key: value})
        except AssertionError:
            rejected.append(key)
        else:
            raise ValueError(f"startup accepted a foreign {key}")
    terminal, poh = require_turnover(ops, {"focused_212_quote": profile})
    return {"startup_scope_verified": True, "rejected_changed_inputs": rejected,
            "predecessor_terminal": terminal, "predecessor_poh": poh, "frozen_bank": profile["bootstrap_bank_witness"],
            "mounts": len(profile["readonly_bindings"]), "worker_started": False, "admission_issued": False}


def require_startup_scope():
    group = f"/system.slice/{STARTUP_SCOPE}"
    assert Path("/proc/self/cgroup").read_text().strip() == f"0::{group}"
    controls = Path("/sys/fs/cgroup") / group.lstrip("/")
    assert (controls / "memory.max").read_text().strip() == str(512 << 20)
    assert (controls / "memory.swap.max").read_text().strip() == "0"

def main():
    assert __debug__ and os.geteuid() == 0 and len(sys.argv) == 3 and sys.argv[1] in ("check", "quote", "launch")
    os.umask(0o077)
    if sys.argv[1] == "launch":
        require_startup_scope()
    ops = common()
    release_ref, release, profile = standing(ops, sys.argv[2])
    if sys.argv[1] == "check":
        assert not ROOT.exists() and not (STATE / "admission.json").exists()
        print(json.dumps(check_scope(ops, profile), sort_keys=True))
        return
    folder = BASE / f"horizon262-foundation-roster-212-91677935-ext4-{time.time_ns()}"
    quote_ref = json.loads(ops["run"](release["roster"]["path"], str(folder), FLAG, timeout=70))
    assert quote_ref == ops["reference"](folder / "roster.json")
    quote = ops["bound"](quote_ref)
    protected_floor(quote, profile)
    turnover, predecessor_poh = require_turnover(ops, quote)
    if sys.argv[1] == "quote":
        fit = match_live(ops, quote)
        print(json.dumps({"quote": quote_ref, "release": release_ref, "predecessor_terminal": turnover, "predecessor_poh_drain": predecessor_poh,
                          "fit": fit, "production_admitted": False}, sort_keys=True))
        return
    with ops["cycle_lock"]():
        assert standing(ops, sys.argv[2])[0] == release_ref
        fit = match_live(ops, quote)
        # Before this point the bounded operator must not hide a pin on the
        # candidate's CPUs from the disjoint-placement check.
        os.sched_setaffinity(0, {24})
        print(json.dumps(start(ops, release, profile, quote_ref, quote, fit), sort_keys=True))


if __name__ == "__main__":
    main()
