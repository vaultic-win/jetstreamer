"""Launch the admitted epoch 264 disk route from its exact standing ownership."""

import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import stat
import sys
import time

from epoch264_114079612_disk_prepare import (
    BASE, GUARD, MONITOR, ROOT, STATE, TERMINAL, UNIT, common, encoded, reference,
)

RELEASE = BASE / "horizon264-114079612-retained-disk-fleet-v1/acceptance.json"
COLLECTOR = RELEASE.with_name("horizon266-overlap-compare")
PROFILE = {
    "path": str(STATE / "profile.json"),
    "sha256": "8b7a75a527e6b7387491be67e58e2fe5256f02595ce6ab4ac04c69bf297b7ea3",
}
PREFLIGHT = {
    "path": str(STATE / "preflight.json"),
    "sha256": "bfcccaf9ed06d82135dbf30746ba3cd8d8d3be40d0fbee1b2478fb48699939fd",
}
STARTUP = {
    "path": str(STATE / "assets/disk_startup.py"),
    "sha256": "0e114e0939057001fab7a156bb69223a4e32b73f86e2a045f62d6b463a16a5fd",
}
FLAG = "--checkpoint264-114079612-retained-disk-quote"
PHYSICAL = {46, 47, 56, 57, 59, 60, 110, 111, 120, 121, 123, 124}
TERMINAL_230 = BASE / "horizon230-99633916-disk-production-v1/terminal.json"
RECOVERED_230 = {
    "path": str(TERMINAL_230.with_name("terminal-manifest-recovery.json")),
    "sha256": "8376fa37524f8eb6719d381d0559010757dcd5c2d547e04580f65c28470f4dcb",
}
RELEASE_296 = {
    "path": str(BASE / "horizon296-post-assembly-prefix-release-v1/release.json"),
    "sha256": "52d4580f101343134fd02f068b9f7e4b77b725e4021aa4666179701256ec23d4",
}
HOLDER_296 = "foundation-296-retained-prefix-restore-v2.service"
MOUNT_296 = Path("/run/foundation-296-retained-prefix-v2")
OWNERS_230 = (
    "horizon-qualify-230-retained-99633916-disk-v1.service",
    "horizon-230-retained-99633916-disk-protective-v1.service",
    "horizon-230-retained-99633916-disk-protective-v1.timer",
    "epoch230-retained-99633916-disk-terminal-v1.service",
    "qa-230-retained-99633916-disk-controller-v1.service",
)
STARTUP_SECONDS = 90
FIRST_WORKER_TIMEOUT = 50
STARTUP_SCOPE = "foundation264-114079612-disk-startup-v1.scope"
TOKEN_CONTROLLER = "qa-229-hourly-98977565-token-trial-controller-v1.service"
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
    assert quote["schema"] == "foundation-epoch264-114079612-disk-roster-v1"
    assert quote["admission_issued"] is False and capacity["fits"] is True
    assert capacity["protected_226_suffix_state"] == "verified-closed"
    assert scope["profile"] == PROFILE and scope["preflight"] == PREFLIGHT
    assert set(scope["exclusive_online_cpus"]) == PHYSICAL
    assert scope["workspace_filesystem"] == "ext4" and scope["kernel_filesystem_quota"] is False
    assert scope["sampled_tree_cap_bytes"] == profile["disk_bytes_whole_tree"]
    assert scope["filesystem_guard_sampling_allowance_bytes"] == profile["filesystem_guard_sampling_allowance_bytes"]
    assert capacity["candidate_disk_bytes"] == profile["placement_home_bytes"]
    assert capacity["candidate_total_memory_bytes"] == (147 << 30) + (512 << 20)
    assert scope["turnover_230"]["path"] == str(TERMINAL_230) or scope["turnover_230"] == RECOVERED_230
    assert scope["turnover_296_prefix_release"] == RELEASE_296
    minimum = scope["minimum_free_bytes"]
    assert minimum > 0 and minimum == capacity["protected_existing_disk_bytes"] - capacity["guard_floor_bytes"] + (128 << 20)
    return minimum


def require_turnover(ops, quote):
    ref, bound, props = (ops[k] for k in ("reference", "bound", "props"))
    closed = quote["focused_264_quote"]["turnover_230"]
    assert ref(closed["path"]) == closed
    terminal = bound(closed)
    assert terminal["unit"] == OWNERS_230[0] and terminal["state"] == "checkpoint-verified"
    assert terminal["last_slot"] == 99_633_916 and terminal["guard_drained"] and terminal["producer_drained"]
    assert terminal["publication_authorized"] is False
    if closed == RECOVERED_230:
        assert terminal["supersedes_terminal"] == ref(TERMINAL_230)
        assert terminal["pid1_exit"] == bound(terminal["supersedes_terminal"])["pid1_exit"]
        assert terminal["private_output"]["native_manifest_complete_verified"] is True
    released = bound(RELEASE_296)
    assert released["private_tmpfs_absent"] is True and released["holder_memory_reservation_released"] == 144 << 30
    assert released["publication_authorized"] is released["remote_mutations"] is False
    assert all(row.split()[4] != str(MOUNT_296) for row in Path("/proc/self/mountinfo").read_text().splitlines())
    for unit in (*OWNERS_230, HOLDER_296):
        if unit.endswith(".timer"):
            assert props(unit, "ActiveState,Job") == {"ActiveState": "inactive", "Job": ""}
            continue
        owner = props(unit, "ActiveState,MainPID,ControlPID,ControlGroup,Job")
        assert owner["ActiveState"] in ("inactive", "failed")
        assert {key: owner[key] for key in ("MainPID", "ControlPID", "ControlGroup", "Job")} == {
            "MainPID": "0", "ControlPID": "0", "ControlGroup": "", "Job": "",
        }
        assert not (Path("/sys/fs/cgroup/system.slice") / unit).exists()
    return closed, RELEASE_296


def standing(ops):
    ref, bound, props = (ops[k] for k in ("reference", "bound", "props"))
    manager = props(ops["CADENCE"], ops["CADENCE_FIELDS"])
    assert (manager["ActiveState"], manager["Job"], manager["Result"]) == ("inactive", "", "success")
    installed, release_ref, release = ops["live_release"](manager)
    assert release_ref == ref(RELEASE) and release["schema"] == "foundation-epoch264-114079612-disk-fleet-release-v1"
    assert release["profile"] == PROFILE and release["preflight"] == PREFLIGHT
    assert release["admission_authorized"] is release["publication_authorized"] is False
    for key in ("roster", "collector", "fleet"):
        assert ref(release[key]["path"]) == release[key]
    assert ref(STARTUP["path"]) == STARTUP
    preflight = bound(PREFLIGHT)
    assert preflight["native_mount_and_cli_preflight_passed"] and preflight["profile"] == PROFILE
    profile = bound(PROFILE)
    assert ref(profile["slot_ranges_manifest"]["path"]) == profile["slot_ranges_manifest"]
    assert profile["unit"] == UNIT and profile["run_root"] == str(ROOT)
    fixture = bound(profile["exact_disk_namespace_fixture"])
    return manager, installed, release_ref, release, profile, fixture


def verification_support(running):
    rows = {TOKEN_CONTROLLER: (BASE / "horizon229-98977565-token-trial-fleet-v1/controller-launch.json",
                              "owner", 128 << 20)}
    for dispatcher, verifier, directory in VERIFICATION_SUPPORT:
        if dispatcher in running:
            invocation = running[dispatcher]["InvocationID"]
            assert re.fullmatch("[0-9a-f]{32}", invocation), dispatcher
            rows[dispatcher] = (directory / f"dispatch-{invocation}.json", "owner", 0)
        rows[verifier] = (directory / "launch.json", "owner", 64 << 20)
    return rows


def match_live(ops, quote, fixture):
    support = ops["support_tools"]()
    actor = fixture["runner"]
    assert ops["reference"](actor["path"]) == actor
    fixture_tools = runpy.run_path(actor["path"])
    running = support["running"]()
    extra = fixture_tools["build_support"](ops, running.keys() - quote["owners"].keys())
    extra.update(verification_support(running))
    # The focused quote carries the same sealed owner and guard rows as a census.
    # Reuse only the support-accounting shape here. The fit below uses the actual
    # focused capacity, which already includes the full candidate reservation.
    owner_snapshot = quote | {"schema": "foundation-active-capacity-census-v1"}
    owners, guards, supplemental, extra_disk, extra_ram = support["live_scope"](owner_snapshot, extra)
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
    support["assert_same_running"](owners, quote)
    return {"owners": owners, "guard_units": sorted(guards), "support": supplemental, "margins": margins}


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
    for name in ("input", "index", "ledger", "output", "receipts", "scratch", "state"):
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
    assert len(binds) == 7
    return binds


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
            executable = proc / "exe"
            assert executable.readlink().name == "historical-worker"
            assert (proc / "cgroup").read_text().strip() == f"0::/system.slice/{UNIT}"
            with executable.open("rb") as stream:
                assert hashlib.file_digest(stream, "sha256").hexdigest() == profile["worker"]["sha256"]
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
    image = ops["reference"](COLLECTOR)
    assert image["sha256"] == release["collector"]["sha256"]
    assert COLLECTOR.lstat().st_nlink == 1
    for directory in COLLECTOR.parents:
        metadata = directory.lstat()
        assert stat.S_ISDIR(metadata.st_mode) and metadata.st_uid == 0 and not metadata.st_mode & 0o022
    return image

def start(ops, release, profile, quote_ref, quote, fit):
    ref, bound, publish, props, run = (ops[key] for key in ("reference", "bound", "publish", "props", "run"))
    floor = protected_floor(quote, profile)
    collector = trusted_collector(ops, release)
    turnover, release_296 = require_turnover(ops, quote)
    for name in (UNIT, GUARD + ".service", GUARD + ".timer", TERMINAL):
        assert props(name, "LoadState,ActiveState,Job") == {
            "LoadState": "not-found", "ActiveState": "inactive", "Job": "",
        }
    binds = project(profile)
    admission = publish(STATE / "admission.json", {
        "schema": "foundation-epoch264-focused-admission-v1", "epoch": 264, "profile": PROFILE,
        "preflight": PREFLIGHT, "bootstrap_custody": profile["bootstrap_custody"], "roster": quote_ref,
        "first_slot": 114_058_311, "first_recorded_slot": 114_058_311, "last_slot": 114_079_612,
        "minimum_free_bytes": floor, "turnover_230": turnover, "turnover_296_prefix_release": release_296, "fit": fit,
        "admitted": True, "publication_authorized": False,
    })
    plan = write_plan(STATE / "runner-plan.json", {
        "schema": "foundation-epoch264-114079612-disk-startup-v1", "unit": UNIT, "profile": PROFILE,
        "run_root": str(ROOT), "guard": profile["guard"],
        "maximum_root_physical_bytes": profile["disk_bytes_whole_tree"],
        "node_sha256": profile["node"]["sha256"], "argv": profile["argv"],
        "guard_plan_path": str(STATE / "guard-plan.json"), "minimum_free_bytes": floor,
        "release_root": str(STATE / "startup"), "disk_layout_sha256": profile["ext4_layout_helper"]["sha256"],
    })
    startup = runpy.run_path(STARTUP["path"])
    startup["scope"](bound(plan))
    settings = tuple(f"{k}={v}" for k, v in profile["properties"].items()) + (
        "User=1000", "Group=1000", "Type=exec", "KillMode=control-group", "Restart=no",
        "OOMPolicy=kill", "TimeoutStopSec=15", "UMask=0077", f"ReadWritePaths={ROOT}",
        f"ReadOnlyPaths=/tmp /var/tmp {ROOT / 'ledger/compact-indexes'}",
        f"BindReadOnlyPaths={' '.join(binds)}", "StandardOutput=journal", "StandardError=inherit",
    )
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
            "--timer-property=AccuracySec=100ms", "--property=Type=oneshot", "--property=AllowedCPUs=46",
            "--property=CPUAffinity=46", "--property=MemoryMax=1G", "--property=MemorySwapMax=0",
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
            "schema": "foundation-epoch264-114079612-disk-guard-release-fit-v1", "roster": quote_ref,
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
            "kind": "epoch264-private-114079612-disk-window", "epoch": 264, "unit": UNIT,
            "run_root": str(ROOT), "invocation_id": invocation, "main_pid": pid,
            "process_start_ticks": identity["main_pid_start_ticks"], "bootstrap_slot": 114_058_310,
            "first_replay_slot": 114_058_311, "target_slot": 114_079_612, "terminal_slot": 114_079_612,
            "launched": True, "entry_replay_requested": True, "canonical_epoch_publication_authorized": False,
            "node_path": profile["node"]["path"], "worker": profile["worker"], "profile": PROFILE,
            "bootstrap_custody": profile["bootstrap_custody"], "admission": admission, "runner_plan": plan,
            "launch_token": token, "guard_plan": guard, "active_guard": sample, "guard_release_fit": accepted,
            "evidence": {"units": [{"unit": UNIT, "invocation_id": invocation, "main_pid": pid,
                                     "load_state": runner["LoadState"], "active_state": runner["ActiveState"],
                                     "sub_state": runner["SubState"], "restarts": int(runner["NRestarts"]), "result": runner["Result"]}]},
            "remote_mutations": False, "r2_mutations": False,
        })
        run("systemd-run", "--quiet", f"--unit={TERMINAL}", "--property=Type=exec",
            "--property=AllowedCPUs=47", "--property=CPUAffinity=47", "--property=MemoryMax=2G",
            "--property=MemorySwapMax=0", "--property=RuntimeMaxSec=21840", "--property=NoNewPrivileges=yes",
            "--property=KillMode=control-group", "--property=TimeoutStopSec=10", "--property=Restart=no",
            "--property=UMask=0077", collector["path"], MONITOR, registration["sha256"], timeout=15)
        owner = props(TERMINAL, "ActiveState,InvocationID,MainPID,AllowedCPUs,MemoryMax,MemorySwapMax")
        assert owner["ActiveState"] == "active" and owner["AllowedCPUs"] == "47"
        watcher = publish(STATE / "terminal-watcher.json", {
            "schema": "foundation-epoch264-hourly-terminal-watcher-v1", "unit": TERMINAL,
            "registration": registration, "artifact": collector, "watcher": owner, "publication_authorized": False,
        })
        return {"launch": registration, "first_live_guard": sample, "watcher": watcher}
    except Exception as error:
        # PID 1 must drain the exact producer before the protection timer is disarmed.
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
        publish(STATE / "failed-startup.json", {"reason": str(error), "publication_authorized": False})
        raise


def require_startup_scope():
    group = f"/system.slice/{STARTUP_SCOPE}"
    assert Path("/proc/self/cgroup").read_text().strip() == f"0::{group}"
    controls = Path("/sys/fs/cgroup") / group.lstrip("/")
    assert (controls / "memory.max").read_text().strip() == str(512 << 20)
    assert (controls / "memory.swap.max").read_text().strip() == "0"


def main():
    assert __debug__ and os.geteuid() == 0 and sys.argv[1:] in (["quote"], ["launch"])
    os.umask(0o077)
    if sys.argv[1:] == ["launch"]:
        require_startup_scope()
    ops = common()
    manager, install, release_ref, release, profile, fixture = standing(ops)
    folder = BASE / f"horizon262-foundation-roster-264-114079612-ext4-{time.time_ns()}"
    quote_ref = json.loads(ops["run"](release["roster"]["path"], str(folder), FLAG, timeout=70))
    assert quote_ref == ops["reference"](folder / "roster.json")
    quote = ops["bound"](quote_ref)
    protected_floor(quote, profile)
    turnover, release_296 = require_turnover(ops, quote)
    if sys.argv[1:] == ["quote"]:
        fit = match_live(ops, quote, fixture)
        print(json.dumps({"quote": quote_ref, "release": release_ref, "turnover_230": turnover, "turnover_296_prefix_release": release_296,
                          "fit": fit, "production_admitted": False}, sort_keys=True))
        return
    with ops["cycle_lock"]():
        assert standing(ops)[:3] == (manager, install, release_ref)
        assert ops["time_to_cadence"]() > STARTUP_SECONDS + FIRST_WORKER_TIMEOUT + 40
        fit = match_live(ops, quote, fixture)
        # Before this point the bounded operator must not hide a pin on the
        # candidate's CPUs from the disjoint-placement check.
        os.sched_setaffinity(0, {46})
        print(json.dumps(start(ops, release, profile, quote_ref, quote, fit), sort_keys=True))


if __name__ == "__main__":
    main()
