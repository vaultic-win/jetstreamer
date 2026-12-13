"""Additive E264 launcher after exact failed-peer incident reconciliation."""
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
ROOT = Path('/home/ubuntu/.jetstreamer-private/qualification-264-114156709-retained-v1')
STATE = Path('/var/lib/jetstreamer/horizon264-114156709-retained-disk-v1')
UNIT = 'horizon-qualify-264-114156709-retained-disk-v1.service'
GUARD = 'horizon-264-114156709-retained-disk-protective-v1'
TERMINAL = 'epoch264-114156709-retained-disk-terminal-v1.service'
PROFILE = {'path': '/var/lib/jetstreamer/horizon264-114156709-retained-disk-v1/profile.json', 'sha256': '32181df1e7e5ede8e8734421e221769acbe049bff10d9e5fec01b56ae09ba8e0'}
PREFLIGHT = {'path': '/var/lib/jetstreamer/horizon264-114156709-retained-disk-v1/preflight.json', 'sha256': '98c0e8d83820885bc3bb997390318ccb876c9868188f60044af2b104640a7bfc'}
STARTUP = {'path': '/var/lib/jetstreamer/horizon264-114156709-retained-disk-v1/assets/disk_startup.py', 'sha256': 'b68987471270c0c96f30b65f93b7a5655aed6d3772b862bb5924c3f87e739082'}
VERIFIER = "foundation-264-114156709-retained-verification-dispatch-v1.service"
VERIFIER_INSTALL_PATH = BASE / "horizon264-114156709-retained-private-verification-v1/installation.json"
FIRST_WORKER_TIMEOUT = 240
STARTUP_SCOPE = "foundation264-114156709-retained-disk-startup-v1.scope"

COMMON = BASE / "horizon212-91635541-private-verification-v1/dispatch-v2.py"
COMMON_SHA = "c07d3c22dc345023817301fe3870811d303984231039c4374187496dd542e1ba"


def source_gate():
    path=Path(__file__).resolve().parent/'source_gate.py'
    if not path.exists():path=STATE/'source_gate.py'
    assert hashlib.sha256(path.read_bytes()).hexdigest()=="6c452b91145e51d1b12bf001a9d5df9638ff26d53521f3be4d1208befbd4ada6"
    return runpy.run_path(str(path))

def common():
    assert hashlib.sha256(COMMON.read_bytes()).hexdigest() == COMMON_SHA
    return runpy.run_path(str(COMMON))


def encoded(body):
    return (json.dumps(body, indent=2, sort_keys=True) + "\n").encode()


def reference(path, raw):
    return {"path": str(path), "sha256": hashlib.sha256(raw).hexdigest()}

FLAG = "--retained264-114156709-disk-quote"
MONITOR = "monitor-hourly264-114156709-retained-disk-terminal"
PHYSICAL = {*range(28,36), *range(92,100)}
PREDECESSOR = BASE / "horizon264-114149276-retained-disk-v3/terminal.json"
PREDECESSOR_POH = BASE / "horizon264-114149276-retained-private-verification-v3/verified-drain.json"
PREDECESSOR_UNIT = "horizon-qualify-264-114149276-retained-disk-v3.service"
PREDECESSOR_GUARD = "horizon-264-114149276-retained-disk-protective-v3"
BANK_UNIT = "horizon-qualify-264-114135306-frozen-bank-dec10-v1.service"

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
    scope = quote["focused_264_quote"]
    assert quote["schema"] == "foundation-epoch264-114156709-retained-disk-roster-v1"
    assert quote["admission_issued"] is False and capacity["fits"] is True
    assert capacity["protected_226_suffix_state"] == "verified-closed"
    assert scope["profile"] == PROFILE and scope["preflight"] == PREFLIGHT
    assert set(scope["exclusive_online_cpus"]) == PHYSICAL
    assert scope["workspace_filesystem"] == "ext4" and scope["kernel_filesystem_quota"] is False
    assert scope["sampled_tree_cap_bytes"] == profile["disk_bytes_whole_tree"]
    assert scope["filesystem_guard_sampling_allowance_bytes"] == profile["filesystem_guard_sampling_allowance_bytes"]
    assert capacity["candidate_disk_bytes"] == profile["placement_home_bytes"]
    assert capacity["candidate_total_memory_bytes"] == (163 << 30) + (512 << 20)
    assert scope["predecessor_terminal"] == profile["predecessor_terminal"]
    assert scope["predecessor_poh_drain"] == profile["predecessor_poh_drain"]
    assert scope["bootstrap_bank_witness"] == profile["bootstrap_bank_witness"]
    minimum = scope["minimum_free_bytes"]
    assert minimum > 0 and minimum == capacity["protected_existing_disk_bytes"] - capacity["guard_floor_bytes"] + (128 << 20)
    return minimum


def require_turnover(ops, quote):
    ref,bound,props=(ops[k] for k in ("reference","bound","props"))
    profile=bound(PROFILE);scope=quote["focused_264_quote"]
    terminal_ref=scope["predecessor_terminal"];poh_ref=scope["predecessor_poh_drain"]
    assert terminal_ref==profile["predecessor_terminal"]==ref(PREDECESSOR)
    assert poh_ref==profile["predecessor_poh_drain"]==ref(PREDECESSOR_POH)
    assert terminal_ref["sha256"]=="703276261a7fd4e8f138cf7cc9a11c31a7b43ebe93e2586d5c996a23936be2ab"
    assert poh_ref["sha256"]=="b4f3f5e1691d7a3e44aef6b66c5514cbb7364b72d964d3114e30b1e9e6a8a29f"
    terminal=bound(terminal_ref);poh=bound(poh_ref);completion=bound(poh["completion"])
    assert terminal["state"]=="checkpoint-verified" and terminal["last_slot"]==114149276
    assert terminal["unit"]==PREDECESSOR_UNIT and terminal["producer_drained"] is terminal["guard_drained"] is True
    assert terminal["invocation_id"]=="b89da0d1590444719e8a5f9fd574f6a4"
    assert completion["producer_invocation"]==terminal["invocation_id"]
    assert completion["verifier_invocation"]==poh["verifier_invocation"]=="1f0b9c2e96ae4369badddcd31ab389c1"
    assert completion["positions"]==20740 and completion["blocks"]==19700 and completion["skipped_slots"]==1040
    assert completion["terminal"]==terminal_ref and completion["archive"]==terminal["private_output"]["archive"]
    assert completion["manifest"]==terminal["private_output"]["manifest"] and completion["full_poh_verified"] is completion["strict_overlap_verified"] is True
    assert completion["overlap_positions"]==13316 and bound(completion["strict_overlap"])["strict_overlap_accepted"] is True
    assert poh["guarded_producer_closed"] is True and poh["pid1_success_cursor"].startswith("s=")
    assert not any(x["publication_authorized"] for x in (terminal,poh,completion))
    source=bound(profile["source"])
    assert source["closed_predecessor"]["terminal"]==terminal_ref and source["closed_predecessor"]["drain"]==poh_ref
    assert source["overlap"]==dict(positions=20740,blocks=19700,skips=1040,indexed_bytes=22880728035)
    assert source["strict_all_record_fields_required"] is True and source["raw_write_translation"] is False
    bank=bound(profile["bootstrap_bank_witness"])
    assert bank["result"]["checkpoint"]==terminal["private_output"]["bootstrap_checkpoint"]==profile["expected_cold_bootstrap"]
    assert profile["required_warm_seam"]==terminal["private_output"]["terminal_checkpoint"]==source["seam"]
    names=(PREDECESSOR_UNIT,PREDECESSOR_GUARD+".service","epoch264-114149276-retained-disk-terminal-v3.service","qa-foundation-264-114149276-retained-private-verification-v3.service","foundation-264-114149276-retained-verification-dispatch-v3.service","foundation-264-114149276-retained-verification-collect-v3.service")
    for name in names:
        row=props(name,"ActiveState,MainPID,ControlPID,ControlGroup,Job")
        assert row["ActiveState"] in ("inactive","failed") and [row[k] for k in ("MainPID","ControlPID","ControlGroup","Job")]==["0","0","",""]
        assert not (Path("/sys/fs/cgroup/system.slice")/name).exists()
    assert props(PREDECESSOR_GUARD+".timer","ActiveState,Job")==dict(ActiveState="inactive",Job="")
    return terminal_ref,poh_ref


def standing(ops, release_digest):
    ref, bound = ops["reference"], ops["bound"]
    assert re.fullmatch(r"[0-9a-f]{64}", release_digest)
    release_ref = {"path": str(STATE / f"dispatch-release-{release_digest}.json"), "sha256": release_digest}
    release = bound(release_ref)
    assert release["schema"] == "foundation-epoch264-114156709-retained-dispatch-release-v1"
    assert release["boot_id"] == Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    assert release["admission_issued"] is release["publication_authorized"] is False
    enrolled = release["retained264_114156709"]
    assert enrolled["profile"] == PROFILE and enrolled["preflight"] == PREFLIGHT
    assert enrolled["launcher"] == ref(Path(__file__)) and enrolled["startup"] == STARTUP
    revision = release["operator_revision"]
    assert re.fullmatch(r"[0-9a-f]{40}", revision)
    tip = ops["git"]("rev-parse", "origin/account-updates").decode().strip()
    ops["git"]("merge-base", "--is-ancestor", revision, tip)
    ops["git"]("merge-base", "--is-ancestor", "bcbee3ea18ade7a451ebd82fc6e1cd13baab43a8", revision)
    tree = "scripts/horizon_foundation_delivery247_20261124/"
    local = "epoch264_114156709_production/"
    installed_sources = {
        "epoch264_114156709_membership_v2/launch.py": Path(__file__),
        "epoch264_114156709_membership_v2/policy.py": Path(__file__).resolve().parent / "policy.py",
        "epoch264_114156709_membership_v2/source_gate.py": Path(__file__).resolve().parent / "source_gate.py",
        local + "mount_policy.py": STATE / "mount_policy.py",
        local + "account_controller.py": STATE / "account_controller.py",
        local + "source_gate.py": STATE / "source_gate.py",
        local + "disk_startup.py": Path(STARTUP["path"]),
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
        source_gate()['verify'](title,build,revision,tip)

    assert not (STATE / "assets/__pycache__").exists()
    for artifact in (release["roster"], release["fleet"], enrolled["collector"], STARTUP):
        assert ref(artifact["path"]) == artifact
    assert ref(STATE / "profile.json") == PROFILE and ref(STATE / "preflight.json") == PREFLIGHT
    profile, preflight = bound(PROFILE), bound(PREFLIGHT)
    assert profile["source"] == preflight["source"] and profile["resource_selection"] == preflight["resource_selection"]
    assert preflight["native_mount_and_cli_preflight_passed"] and preflight["profile"] == PROFILE
    assert ref(profile["bootstrap_bank_witness"]["path"]) == profile["bootstrap_bank_witness"]
    assert profile["unit"] == UNIT and profile["run_root"] == str(ROOT)
    fixture = bound(preflight["exact_disk_namespace_fixture"])
    assert fixture['fixture_drained'] and fixture['namespace_preflight_passed'] and not fixture['worker_started']
    assert fixture['stdout']==preflight['qualified_namespace_stdout']
    observed=bound(fixture['stdout'])
    assert observed['invocation']==fixture['producer']['InvocationID'] and observed['kernel_worker_execve_errno']=='EACCES'
    assert observed['worker_exec_mount_noexec'] and not observed['worker_started']
    eof=bound(profile['copied_worker_eof_drain'])
    assert preflight['copied_worker_eof_drain']==profile['copied_worker_eof_drain']
    assert eof['negative_fixture']==profile['exact_disk_namespace_fixture'] and eof['fixture_drained'] is eof['copied_worker_eof_qualified'] is True
    assert eof['source_candidate']==fixture['source_candidate']==profile['source']
    assert not eof['production_admitted'] and not eof['publication_authorized']
    prior_profile = bound(profile["previous_profile"])
    assert prior_profile["node"] == profile["node"] and prior_profile["worker"] == profile["worker"]
    assert profile["slot_ranges"] == preflight["slot_ranges"]
    assert profile["slot_ranges"]["sha256"] == "f1be0f8da9865be12309cb2778d0c887f6a2e7cd015fd5bb9d78c7941f774408"
    assert ref(profile["slot_ranges"]["path"]) == profile["slot_ranges"]
    install = bound(ref(VERIFIER_INSTALL_PATH))
    scope = bound(install["scope"])
    verifier_release_ref = release_ref
    assert scope["roster_release"] == verifier_release_ref and scope["guarded_replay_profile"] == PROFILE
    assert install["actor"] == scope["actor"] == ref(VERIFIER_INSTALL_PATH.parent / "verify-private.py")
    assert scope["handback_unit"] == VERIFIER and not scope["publication_authorized"]
    assert scope["phases"] == {"full_poh": {"positions": 28173, "blocks": 26800, "skips": 1373}, "strict_overlap": {"positions": 20740, "blocks": 19700, "skips": 1040}}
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
    peer = Path(__file__).resolve().parent / "policy.py"
    assert ref(peer)["sha256"] == '6b83bb4c5134f0daeb37f30c1875f3458cafd614b72e3f56ae5076db7da9dd9f'
    policy = runpy.run_path(str(peer))
    assert policy["bind"](ops, release["controls_plan"], release["peer_bindings"]) == release["peer_bindings"]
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
    assert hashlib.sha256(support.read_bytes()).hexdigest() == "c64eeb5a45f8ce6e77567d6afc8da67485698f69c9aaa03eb78fd5d27bc1363c"
    return runpy.run_path(str(support))["projected"](census)


def held_receiver_ram(owners):
    path = Path("/var/lib/jetstreamer/horizon229-98979572-parent-compiler-controls-dec10-v2/price-aux.py")
    assert hashlib.sha256(path.read_bytes()).hexdigest() == "4cc7a5270da267975e7a938479dba63d4589fede5acfa975938088821b35033c"
    mounts = runpy.run_path(str(path))["receivers"]()
    charge = sum(row["application_ram_bytes"] for name, row in mounts.items()
                 if not row["active"] or name not in owners)
    return mounts, charge


def match_live(ops, quote):
    incident_policy = runpy.run_path(str(Path(__file__).resolve().parent / "policy.py"))
    postcut = incident_policy["postcut"](ops, quote)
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
    assert incident_policy["postcut"](ops, quote) == postcut
    return {"postcut_incident": postcut, "controller227": controller_identity, "ram_custody": mounts, "additional_mount_ram_bytes": mount_ram, "owners": owners, "guard_units": sorted(guards), "support": supplemental, "margins": margins}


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
    assert len(binds) == len(profile["readonly_bindings"]) == 7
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
    COLLECTOR = Path(release["retained264_114156709"]["collector"]["path"])
    image = ops["reference"](COLLECTOR)
    assert image["sha256"] == release["retained264_114156709"]["collector"]["sha256"]
    assert COLLECTOR.lstat().st_nlink == 1
    for directory in COLLECTOR.parents:
        metadata = directory.lstat()
        assert stat.S_ISDIR(metadata.st_mode) and metadata.st_uid == 0 and not metadata.st_mode & 0o022
    return image

def runner_plan(profile, floor):
    return {
        "schema": "foundation-epoch264-114156709-retained-disk-startup-v1", "unit": UNIT, "profile": PROFILE,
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
    assert binds == [r["path"]+":"+r["destination"] for r in profile["readonly_bindings"]]
    admission = publish(STATE / "admission.json", {
        "schema": "foundation-epoch264-focused-admission-v1", "epoch": 264, "profile": PROFILE,
        "preflight": PREFLIGHT, "bootstrap_custody": profile["bootstrap_custody"], "roster": quote_ref,
        "first_slot": 114_128_537, "first_recorded_slot": 114_128_537, "last_slot": 114_156_709,
        "minimum_free_bytes": floor, "bootstrap_bank_witness": profile["bootstrap_bank_witness"], "predecessor_terminal": turnover, "fit": fit,
        "admitted": True, "publication_authorized": False,
    })
    plan = write_plan(STATE / "runner-plan.json", runner_plan(profile, floor))
    startup = runpy.run_path(STARTUP["path"])
    startup["scope"](bound(plan))
    properties = dict(profile["properties"], CPUAffinity="28-33", MemoryMax=str(profile["producer_ram_bytes"]),
                      NoNewPrivileges="yes", RuntimeMaxSec=str(profile["runtime_maximum_seconds"]))
    settings = tuple(f"{k}={v}" for k, v in properties.items()) + (
        "User=1000", "Group=1000", "Type=exec", "KillMode=control-group", "Restart=no",
        "OOMPolicy=kill", "TimeoutStopSec=15", "UMask=0077", f"ReadWritePaths={ROOT}",
        f"ReadOnlyPaths=/tmp /var/tmp {ROOT / 'ledger/compact-indexes'}",
        *runpy.run_path(str(STATE / "mount_policy.py"))["settings"](profile),
        "StandardOutput=journal", "StandardError=inherit",
    )
    runpy.run_path(str(STATE / "mount_policy.py"))["validate"](profile, settings)
    try:
        run("systemd-run", "--quiet", f"--unit={UNIT}", *(f"--property={item}" for item in settings),
            *(f"--setenv={key}={value}" for key, value in profile["environment"].items()),
            "/usr/bin/python3", "-IB", STARTUP["path"], "--run", plan["path"], plan["sha256"], timeout=15)
        ready = ROOT / "receipts/startup-ready.json"
        wait(lambda: ready if ready.is_file() else None, 15, "epoch 264 inert startup produced no readiness")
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
            "--timer-property=AccuracySec=100ms", "--property=Type=oneshot", "--property=AllowedCPUs=34",
            "--property=CPUAffinity=34", "--property=MemoryMax=1G", "--property=MemorySwapMax=0",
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
            "schema": "foundation-epoch264-114156709-disk-guard-release-fit-v1", "roster": quote_ref,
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
            "kind": "epoch264-private-114156709-retained-disk-window", "epoch": 264, "unit": UNIT,
            "run_root": str(ROOT), "invocation_id": invocation, "main_pid": pid,
            "process_start_ticks": identity["main_pid_start_ticks"], "bootstrap_slot": 114_128_536,
            "first_replay_slot": 114_128_537, "target_slot": 114_156_709, "terminal_slot": 114_156_709,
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
            "--property=AllowedCPUs=35", "--property=CPUAffinity=35", "--property=MemoryMax=2G",
            "--property=MemorySwapMax=0", "--property=RuntimeMaxSec=21840", "--property=NoNewPrivileges=yes",
            "--property=KillMode=control-group", "--property=TimeoutStopSec=10", "--property=Restart=no",
            "--property=UMask=0077", collector["path"], MONITOR, registration["sha256"], timeout=15)
        owner = props(TERMINAL, "ActiveState,InvocationID,MainPID,AllowedCPUs,MemoryMax,MemorySwapMax,OnSuccess")
        assert owner["ActiveState"] == "active" and owner["AllowedCPUs"] == "35" and owner["OnSuccess"] == VERIFIER
        watcher = publish(STATE / "terminal-watcher.json", {
            "schema": "foundation-epoch264-hourly-terminal-watcher-v1", "unit": TERMINAL,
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
    terminal, poh = require_turnover(ops, {"focused_264_quote": profile})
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
    folder = BASE / f"horizon262-foundation-roster-264-114156709-ext4-{time.time_ns()}"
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
        os.sched_setaffinity(0, {34})
        print(json.dumps(start(ops, release, profile, quote_ref, quote, fit), sort_keys=True))


if __name__ == "__main__":
    main()
