"""Launch the corrected epoch 266 private successor after standing admission."""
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
ROOT = Path('/home/ubuntu/.jetstreamer-private/qualification-266-115167580-retained-v1')
STATE = Path('/var/lib/jetstreamer/horizon266-115167580-retained-disk-dec12-v1')
UNIT = 'horizon-qualify-266-115167580-retained-disk-v1.service'
GUARD = 'horizon-266-115167580-retained-disk-protective-v1'
TERMINAL = 'epoch266-115167580-retained-disk-terminal-v1.service'
PROFILE = {'path': '/var/lib/jetstreamer/horizon266-115167580-retained-disk-dec12-v1/profile.json', 'sha256': 'b102a2561a740baeffd2ff253c5d3a4690be9674f1d525906fa81fbcbd55a381'}
PREFLIGHT = {'path': '/var/lib/jetstreamer/horizon266-115167580-retained-disk-dec12-v1/preflight.json', 'sha256': '42280f32ef4ff3272237abcad0b074f69cb1685c8b0312e08f4246613fd3cf48'}
STARTUP = {'path': '/var/lib/jetstreamer/horizon266-115167580-retained-disk-dec12-v1/assets/disk_startup.py', 'sha256': '6fa3b9428314727a9246bb7c84efdcec01bb6b09982712ceb7ca3705cdfa2e68'}
VERIFIER = "foundation-266-115167580-retained-verification-dispatch-v1.service"
VERIFICATION_DIR = BASE / "horizon266-115167580-retained-private-verification-v1"
VERIFICATION_SCOPE = VERIFICATION_DIR / "dispatch-scope.json"
VERIFIER_COLLECT = "foundation-266-115167580-retained-verification-collect-v1.service"
FIRST_WORKER_TIMEOUT = 240
STARTUP_SCOPE = "foundation266-115167580-retained-disk-startup-v1.scope"

COMMON = BASE / "horizon212-91635541-private-verification-v1/dispatch-v2.py"
COMMON_SHA = "c07d3c22dc345023817301fe3870811d303984231039c4374187496dd542e1ba"


PUBLISHED_SOURCE_MAP = {'jetstreamer-r2/src/fleet/focused_foundation.rs': 'jetstreamer-r2/src/fleet/focused_foundation_retained266_115167580.rs',
 'tools/horizon266-overlap-compare/src/main_retained230_next.rs': 'tools/horizon266-overlap-compare/src/main_retained230_next_retained266_115167580.rs',
 'tools/horizon266-overlap-compare/src/terminal/hourly_retained230_next.rs': 'tools/horizon266-overlap-compare/src/terminal/hourly_retained230_next_retained266_115167580.rs',
 'tools/horizon266-overlap-compare/src/terminal_retained230_next.rs': 'tools/horizon266-overlap-compare/src/terminal_retained230_next_retained266_115167580.rs',
 'tools/singleton211-launch/src/native262/foundation_roster.rs': 'tools/singleton211-launch/src/native262/foundation_roster_retained266_115167580.rs',
 'tools/singleton211-launch/src/native262/foundation_roster/disk230.rs': 'tools/singleton211-launch/src/native262/foundation_roster/disk230_retained266_115167580.rs',
 'tools/singleton211-launch/src/native262/foundation_roster/focused.rs': 'tools/singleton211-launch/src/native262/foundation_roster/focused_retained266_115167580.rs',
 'tools/singleton211-launch/src/native262/foundation_roster/verification_handoff.rs': 'tools/singleton211-launch/src/native262/foundation_roster/verification_handoff_retained264_after212_v1.rs'}
ALIAS_DESCRIPTOR = 'scripts/horizon_foundation_delivery247_20261124/epoch266_115167580_retained/aliases.json'
ALIASES_SHA = '393a84cd9cd7577f9496da14debb4a8ef39d99d6c6af1c4ea91566804e761dc7'
PRESERVED_PUBLIC_REVISION = '6ec447441da7b8a0d20d8ff641db7ce555ff25b3'
PRIVATE_DONOR = '2673bd68dc1cfee20e3746b69d92e83c748755e4'

def compare_published_sources(git, build, tip):
    revision=build['source_revision']
    assert len(revision)==len(tip)==40 and build['source_hashes']
    git('merge-base','--is-ancestor',PRESERVED_PUBLIC_REVISION,tip)
    git('merge-base','--is-ancestor',revision,tip)
    assert git('show','-s','--format=%P',revision).decode().strip()==PRIVATE_DONOR
    descriptor=git('show',f'{revision}:{ALIAS_DESCRIPTOR}')
    assert hashlib.sha256(descriptor).hexdigest()==ALIASES_SHA
    assert git('show',f'{tip}:{ALIAS_DESCRIPTOR}')==descriptor
    rows=json.loads(descriptor)['paths']
    assert PUBLISHED_SOURCE_MAP=={name:r['compiled_copy'] for name,r in rows.items()}
    assert len(set(PUBLISHED_SOURCE_MAP.values()))==len(rows)==8
    def digest(commit, path):
        return hashlib.sha256(git('show',f'{commit}:{path}')).hexdigest()
    for name,row in rows.items():
        assert digest(tip,name)==row['original_sha256'],name
        assert digest(revision,name)==digest(tip,row['compiled_copy'])==row['compiled_sha256'],name
        assert digest(PRIVATE_DONOR,name)==row['donor_sha256']==row['retained'][row['donor_copy']]
        for alias,expected in row['retained'].items():
            assert digest(tip,alias)==expected,alias
    for name,expected in build['source_hashes'].items():
        if name in rows:
            assert rows[name]['compiled_sha256']==expected,name
        else:
            assert digest(revision,name)==expected==digest(tip,name),name
    return True



def common():
    assert hashlib.sha256(COMMON.read_bytes()).hexdigest() == COMMON_SHA
    return runpy.run_path(str(COMMON))


def encoded(body):
    return (json.dumps(body, indent=2, sort_keys=True) + "\n").encode()


def reference(path, raw):
    return {"path": str(path), "sha256": hashlib.sha256(raw).hexdigest()}

FLAG = "--retained266-115167580-disk-quote"
MONITOR = "monitor-hourly266-115167580-retained-disk-terminal"
PHYSICAL = {*range(56, 64), *range(120, 128)}
PREDECESSOR_STATE = BASE / "horizon266-115161723-retained-disk-dec12-v1"
PREDECESSOR = PREDECESSOR_STATE / "terminal.json"
PREDECESSOR_POH = BASE / "horizon266-115161723-retained-private-verification-v1/verified-drain.json"
PREDECESSOR_UNIT = "horizon-qualify-266-115161723-retained-disk-v1.service"
PREDECESSOR_GUARD = "horizon-266-115161723-retained-disk-protective-v1"
PREDECESSOR_WATCHER = "epoch266-115161723-retained-disk-terminal-v1.service"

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
    scope = quote["focused_266_quote"]
    assert quote["schema"] == "foundation-epoch266-115167580-retained-disk-roster-v1"
    assert quote["admission_issued"] is False and capacity["fits"] is True
    assert capacity["protected_226_suffix_state"] == "verified-closed"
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


def require_turnover(ops, quote):
    ref, bound, props = (ops[k] for k in ("reference", "bound", "props"))
    scope = quote["focused_266_quote"]
    terminal_ref = scope["predecessor_terminal"]
    poh_ref = scope["predecessor_poh_drain"]
    assert terminal_ref == ref(PREDECESSOR) and poh_ref == ref(PREDECESSOR_POH)
    terminal = bound(terminal_ref)
    poh = bound(poh_ref)
    assert terminal_ref["sha256"] == "0f8212548de54ebf31bb5fffd0e93c73eea71264cb4ae5755371ae260e5ad0b8"
    assert poh_ref["sha256"] == "040ecd2d2f9ecf4c65ba9c1ab697b1dfe17d1cb0378d86ab79d397762ede1a47"
    assert terminal["invocation_id"] == "959a191fbefc4e09a9f068b90aeeb84a"
    assert terminal["unit"] == PREDECESSOR_UNIT and terminal["state"] == "checkpoint-verified"
    assert terminal["producer_drained"] and terminal["guard_drained"] and terminal["last_slot"] == 115_161_723
    assert terminal["publication_authorized"] is poh["publication_authorized"] is False
    coverage = bound(poh["completion"])
    assert coverage["terminal"] == terminal_ref and coverage["producer_invocation"] == terminal["invocation_id"]
    assert coverage["verifier_invocation"] == poh["verifier_invocation"] and coverage["full_poh_verified"] and coverage["strict_overlap_verified"]
    assert (coverage["positions"], coverage["blocks"], coverage["skipped_slots"]) == (27990, 22400, 5590)
    profile = bound(PROFILE)
    bank = bound(profile["bootstrap_bank_witness"])
    assert bank["result"]["checkpoint"] == profile["restored_bank_reference"] == terminal["private_output"]["bootstrap_checkpoint"]
    assert terminal["private_output"]["terminal_checkpoint"] == profile["strict_overlap_reference"]
    assert profile["normalization_authorized"] is False
    assert profile["strict_overlap_positions"] == 27990 and profile["strict_overlap_blocks"] == 22400 and profile["strict_overlap_skips"] == 5590
    assert props(PREDECESSOR_GUARD + ".timer", "ActiveState,Job") == {"ActiveState": "inactive", "Job": ""}
    for unit in (PREDECESSOR_UNIT, PREDECESSOR_GUARD + ".service", PREDECESSOR_WATCHER,
                 "qa-foundation-266-115161723-retained-private-verification-v1.service",
                 "foundation-266-115161723-retained-verification-dispatch-v1.service",
                 "foundation-266-115161723-retained-verification-collect-v1.service"):
        owner = props(unit, "ActiveState,MainPID,ControlPID,ControlGroup,Job")
        assert owner["ActiveState"] in ("inactive", "failed")
        assert [owner[k] for k in ("MainPID", "ControlPID", "ControlGroup", "Job")] == ["0", "0", "", ""]
        assert not (Path("/sys/fs/cgroup/system.slice") / unit).exists()
    return terminal_ref, poh_ref


def standing(ops, release_digest):
    ref, bound = ops["reference"], ops["bound"]
    assert re.fullmatch(r"[0-9a-f]{64}", release_digest)
    release_ref = {"path": str(STATE / f"dispatch-release-{release_digest}.json"), "sha256": release_digest}
    release = bound(release_ref)
    assert release["schema"] == "foundation-epoch266-115167580-retained-dispatch-release-v1"
    assert release["boot_id"] == Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    assert release["admission_issued"] is release["publication_authorized"] is False
    enrolled = release["retained266_115167580"]
    assert enrolled["profile"] == PROFILE and enrolled["preflight"] == PREFLIGHT
    assert enrolled["launcher"] == ref(Path(__file__)) and enrolled["startup"] == STARTUP
    revision = release["operator_revision"]
    assert re.fullmatch(r"[0-9a-f]{40}", revision)
    tip = ops["git"]("rev-parse", "origin/account-updates").decode().strip()
    ops["git"]("merge-base", "--is-ancestor", revision, tip)
    ops["git"]("merge-base", "--is-ancestor", "6763de72d34a2fbb146401b6cca330d8e19f657a", revision)
    tree = "scripts/horizon_foundation_delivery247_20261124/"
    local = "epoch266_115167580_retained/"
    installed_sources = {
        local + "launch.py": Path(__file__),
        local + "prepare_verification.py": STATE / "prepare_verification.py",
        local + "render_profile.py": STATE / "render_profile.py",
        local + "account_controller.py": STATE / "account_controller.py",
        local + "disk_startup.py": Path(STARTUP["path"]),
        local + "worker_exec_probe.py": STATE / "assets/worker_exec_probe.py",
        local + "mount_namespace.py": STATE / "assets/mount_namespace.py",
        "epoch230_99633916_disk_runtime/disk_layout.py": STATE / "assets/disk_layout.py",
        "epoch229_98977566_trace/epoch227_split_startup.py": STATE / "assets/epoch227_split_startup.py",
        "epoch229_demotion_startup.py": STATE / "assets/epoch229_demotion_startup.py",
    }
    for source, installed in installed_sources.items():
        expected = ref(installed)["sha256"]
        for commit in (revision, tip):
            assert hashlib.sha256(ops["git"]("show", f"{commit}:{tree}{source}")).hexdigest() == expected
    for title, artifact in (("collector", enrolled["collector"]), ("roster", release["roster"]), ("fleet", release["fleet"])):
        build = bound(release["native_builds"][title])
        assert build["artifact"] == artifact and build["tests_passed"] is True
        assert build["source_revision"] == revision or ops["git"](
            "merge-base", "--is-ancestor", build["source_revision"], revision) == b""
        assert build["source_hashes"]
        compare_published_sources(ops["git"],build,tip)
    assert not (STATE / "assets/__pycache__").exists()
    for artifact in (release["roster"], release["fleet"], enrolled["collector"], STARTUP):
        assert ref(artifact["path"]) == artifact
    assert ref(STATE / "profile.json") == PROFILE and ref(STATE / "preflight.json") == PREFLIGHT
    profile, preflight = bound(PROFILE), bound(PREFLIGHT)
    for directory in (STATE,STATE/'assets',VERIFICATION_DIR):
        seal=bound(ref(directory/'deployment-seal-receipt.json'))
        assert seal['destination']==str(directory) and seal['schema']=='jetstreamer-sealed-deployment-receipt-v1'
        assert seal['sealer_sha256']=='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
        assert seal['publication_authorized'] is False and seal['replay_launch_authorized'] is False
        for member in seal['members']:
            name=member['name'];assert name==Path(name).name
            target=directory/name
            assert ref(target)['sha256']==member['sha256']
            st=target.lstat()
            assert stat.S_ISREG(st.st_mode) and st.st_uid==0 and st.st_nlink==1 and not st.st_mode&0o222
    assert profile["positive_worker_eof_fixture"]==preflight["positive_worker_eof_fixture"]
    eof=bound(profile["positive_worker_eof_fixture"])
    assert eof["fixture_drained"] and eof["copied_worker_eof_qualified"] and eof["privileges_dropped"]
    assert eof["negative_fixture"]==profile["exact_disk_namespace_fixture"]
    assert eof["source_candidate"]==profile["source"] and eof["source_acceptance"]==profile["source_acceptance"]
    assert preflight["native_mount_and_cli_preflight_passed"] and preflight["profile"] == PROFILE
    assert ref(profile["bootstrap_bank_witness"]["path"]) == profile["bootstrap_bank_witness"]
    assert profile["unit"] == UNIT and profile["run_root"] == str(ROOT)
    fixture = bound(preflight["exact_disk_namespace_fixture"])
    assert fixture["namespace_preflight_passed"] and fixture["fixture_drained"] and not fixture["worker_started"]
    assert preflight["predecessor_poh_drain"] == profile["predecessor_poh_drain"] and preflight["source_revision"] == profile["source_revision"]
    compiled = bound(profile["compiled_source"])
    assert compiled["revision"] == profile["source_revision"]
    assert compiled["parent"]["sha256"] == profile["node"]["sha256"] and compiled["worker"]["sha256"] == profile["worker"]["sha256"]
    install = bound(ref(VERIFICATION_SCOPE))
    assert install["schema"] == "foundation-epoch266-115167580-private-verification-scope-v1"
    assert install["roster_release"] == release_ref and install["guarded_replay_profile"] == PROFILE
    assert install["producer"] == UNIT and install["publication_authorized"] is False
    assert install["handback_unit"] == VERIFIER and install["collection_unit"] == VERIFIER_COLLECT
    assert ref(install["actor"]["path"]) == install["actor"]
    actor_path = tree + local + "verify_private.py"
    assert install["actor_source"] == actor_path
    assert hashlib.sha256(ops["git"]("show", f"{revision}:{actor_path}")).hexdigest() == install["actor"]["sha256"]
    preparer = Path(STATE / "prepare_verification.py")
    assert ref(preparer)["sha256"] == hashlib.sha256(ops["git"]("show", f"{revision}:{tree}{local}prepare_verification.py")).hexdigest()
    for unit, body in runpy.run_path(str(preparer))["render"](ref(VERIFICATION_SCOPE)["sha256"]).items():
        info = ops["props"](unit, "LoadState,ActiveState,Job,FragmentPath,DropInPaths")
        assert info["LoadState"] == "loaded" and info["ActiveState"] == "inactive" and not info["Job"] and not info["DropInPaths"]
        fragment = Path(info["FragmentPath"])
        assert fragment.read_bytes() == body.encode() == (VERIFICATION_DIR / unit).read_bytes()
        meta = fragment.stat()
        assert meta.st_uid == 0 and not meta.st_mode & 0o022
    runpy.run_path(install["actor"]["path"])["installed_units"](ops,ref(VERIFICATION_SCOPE)["sha256"])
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
    for name in ("input", "ledger", "output", "receipts", "scratch", "state"):
        directory = ROOT / name
        directory.mkdir(mode=0o700)
        os.chown(directory, 1000, 1000)
    for name, mode in (("startup", 0o755), ("tokens", 0o700), ("guard-receipts", 0o700)):
        (STATE / name).mkdir(mode=mode)
        os.chmod(STATE / name, mode)
    proofdir=STATE/'bootstrap-proof';proofdir.mkdir(mode=0o2750)
    os.chown(proofdir,0,1000);os.chmod(proofdir,0o2750)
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
    assert Path(profile["environment"]["JETSTREAMER_HISTORICAL_WORKER_V1_8_11"]) == ROOT / "ledger/historical-worker"
    assert len(binds) == len(profile["readonly_bindings"]) == 6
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
    COLLECTOR = Path(release["retained266_115167580"]["collector"]["path"])
    image = ops["reference"](COLLECTOR)
    assert image["sha256"] == release["retained266_115167580"]["collector"]["sha256"]
    assert COLLECTOR.lstat().st_nlink == 1
    for directory in COLLECTOR.parents:
        metadata = directory.lstat()
        assert stat.S_ISDIR(metadata.st_mode) and metadata.st_uid == 0 and not metadata.st_mode & 0o022
    return image

def runner_plan(profile, floor):
    return {
        "schema": "foundation-epoch266-115167580-retained-disk-startup-v1", "unit": UNIT, "profile": PROFILE,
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
    dispatch_release = ref(STATE / ("dispatch-release-"+hashlib.sha256(encoded(release)).hexdigest()+".json"))
    assert bound(dispatch_release) == release
    binds = project(profile)
    admission = publish(STATE / "admission.json", {
        "schema": "foundation-epoch266-115167580-retained-disk-admission-v1", "epoch": 266, "profile": PROFILE,
        "dispatch_release": dispatch_release, "private_verification_installed": ref(VERIFICATION_SCOPE),
        "preflight": PREFLIGHT, "bootstrap_custody": profile["bootstrap_custody"], "roster": quote_ref,
        "first_slot": 115_133_734, "first_recorded_slot": 115_133_734, "last_slot": 115_167_580,
        "minimum_free_bytes": floor, "bootstrap_bank_witness": profile["bootstrap_bank_witness"], "predecessor_terminal": turnover, "fit": fit,
        "admitted": True, "publication_authorized": False,
    })
    plan_body=runner_plan(profile,floor)
    host_ns=Path('/proc/1/ns/mnt').stat();self_ns=Path('/proc/self/ns/mnt').stat()
    assert (host_ns.st_dev,host_ns.st_ino)==(self_ns.st_dev,self_ns.st_ino)
    plan_body.update(host_mount_namespace=dict(device=host_ns.st_dev,inode=host_ns.st_ino),boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip())
    plan = write_plan(STATE / "runner-plan.json", plan_body)
    startup = runpy.run_path(STARTUP["path"])
    startup["scope"](bound(plan))
    properties = dict(profile["properties"], CPUAffinity="56-61", MemoryMax=str(profile["producer_ram_bytes"]),
                      NoNewPrivileges="yes", RuntimeMaxSec=str(profile["runtime_maximum_seconds"]))
    settings = tuple(f"{k}={v}" for k, v in properties.items()) + (
        "User=0", "Group=0", "PrivateMounts=yes", "CapabilityBoundingSet="+startup["mount_namespace"].CAPABILITY_NAMES, "AmbientCapabilities="+startup["mount_namespace"].CAPABILITY_NAMES, "Type=exec", "KillMode=control-group", "Restart=no",
        "OOMPolicy=kill", "TimeoutStopSec=15", "UMask=0077", f"ReadWritePaths={ROOT} {STATE}/bootstrap-proof",
        "NoExecPaths="+" ".join(row["destination"] for row in profile["readonly_bindings"]),
        f"ReadOnlyPaths=/tmp /var/tmp {ROOT / 'ledger/compact-indexes'}",
        f"BindReadOnlyPaths={' '.join(binds)}", "StandardOutput=journal", "StandardError=inherit",
    )
    try:
        run("systemd-run", "--quiet", f"--unit={UNIT}", *(f"--property={item}" for item in settings),
            *(f"--setenv={key}={value}" for key, value in profile["environment"].items()),
            "/usr/bin/python3", "-IB", STARTUP["path"], "--bootstrap", plan["path"], plan["sha256"], timeout=15)
        ready = ROOT / "receipts/startup-ready.json"
        wait(lambda: ready if ready.is_file() else None, 15, "epoch 266 inert startup produced no readiness")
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
            "--timer-property=AccuracySec=100ms", "--property=Type=oneshot", "--property=AllowedCPUs=62",
            "--property=CPUAffinity=62", "--property=MemoryMax=1G", "--property=MemorySwapMax=0",
            "--property=TimeoutStartSec=20", "--property=StartLimitIntervalSec=0", *guard_args, timeout=15)
        startup_root = STATE / "startup" / invocation
        startup_root.mkdir(mode=0o755)
        startup_root.chmod(0o755)
        token_root = STATE / "tokens" / invocation
        token_root.mkdir(mode=0o700)
        held = startup["issue"](Path(plan["path"]), plan["sha256"])
        held['verified_ready']=publish(STATE/'startup-ready-attested.json',held.pop('ready_document'))
        held['verified_remount']=publish(STATE/'startup-remount-attested.json',held.pop('remount_document'))
        execution_path=ROOT/'receipts/worker-execution-proof.json'
        wait(lambda: execution_path if execution_path.is_file() else None,15,'guarded worker copy/exec proof did not complete')
        execution_ref,execution,_=startup['native'].read_document(execution_path,1000)
        startup['worker_exec_probe'].validate_receipt(execution,profile,plan['sha256'],invocation,pid)
        assert execution['guard_release']==held['published_sample']
        assert startup['worker_exec_probe'].identity(execution['copy']['path'])==execution['copy']['identity']
        assert ref(execution['copy']['path'],False)['sha256']==profile['worker']['sha256']
        held['worker_execution_source']=execution_ref
        held['worker_execution_proof']=publish(STATE/'worker-execution-proof.json',execution)
        approval=dict(schema='foundation-266-worker-execution-approval-v1',unit=UNIT,producer_invocation=invocation,runner_plan_sha256=plan['sha256'],source_proof=execution_ref,approved=True)
        held['worker_execution_approval']=startup['native'].publish_sample(startup_root/'worker-execution-approved.json',encoded(approval))
        startup_ref = publish(STATE / "startup-release.json", held)
        token = publish(token_root / "guard-admission.json", {
            "unit": UNIT, "invocation_id": invocation, "guard_plan": guard, "admission": admission,
            "guard_timer_invocation": held["timer"]["InvocationID"],
        })
        accepted = publish(STATE / "guard-release-fit.json", {
            "schema": "foundation-epoch266-115167580-retained-disk-guard-release-fit-v1", "roster": quote_ref,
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
            "dispatch_release": dispatch_release, "private_verification_installed": ref(VERIFICATION_SCOPE),
            "kind": "epoch266-private-115167580-retained-disk-window", "epoch": 266, "unit": UNIT,
            "run_root": str(ROOT), "invocation_id": invocation, "main_pid": pid,
            "process_start_ticks": identity["main_pid_start_ticks"], "bootstrap_slot": 115_133_733,
            "first_replay_slot": 115_133_734, "target_slot": 115_167_580, "terminal_slot": 115_167_580,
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
            "--property=AllowedCPUs=63", "--property=CPUAffinity=63", "--property=MemoryMax=2G",
            "--property=MemorySwapMax=0", "--property=RuntimeMaxSec=21840", "--property=NoNewPrivileges=yes",
            "--property=KillMode=control-group", "--property=TimeoutStopSec=10", "--property=Restart=no",
            "--property=UMask=0077", collector["path"], MONITOR, registration["sha256"], timeout=15)
        owner = props(TERMINAL, "ActiveState,InvocationID,MainPID,AllowedCPUs,MemoryMax,MemorySwapMax,OnSuccess")
        assert owner["ActiveState"] == "active" and owner["AllowedCPUs"] == "63" and owner["OnSuccess"] == VERIFIER
        watcher = publish(STATE / "terminal-watcher.json", {
            "schema": "foundation-epoch266-hourly-terminal-watcher-v1", "unit": TERMINAL,
            "registration": registration, "artifact": collector, "watcher": owner,
            "private_verification_installed": ref(VERIFICATION_SCOPE), "publication_authorized": False,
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
    terminal, poh = require_turnover(ops, {"focused_266_quote": profile})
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
    folder = BASE / f"horizon262-foundation-roster-266-115167580-ext4-{time.time_ns()}"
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
        os.sched_setaffinity(0, {62})
        print(json.dumps(start(ops, release, profile, quote_ref, quote, fit), sort_keys=True))


if __name__ == "__main__":
    main()
