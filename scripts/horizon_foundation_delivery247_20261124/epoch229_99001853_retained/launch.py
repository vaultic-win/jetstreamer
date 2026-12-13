"""Launch the retained epoch 229 private replay after standing admission."""
import hashlib
import json
import os
import re
import runpy
import stat
import sys
import time
from pathlib import Path

BASE = Path("/var/lib/jetstreamer")
ROOT = Path('/home/ubuntu/.jetstreamer-private/qualification-229-99001853-retained-disk-v1')
STATE = Path('/var/lib/jetstreamer/horizon229-99001853-retained-disk-v1')
UNIT = 'horizon-qualify-229-99001853-retained-disk-v1.service'
GUARD = 'horizon-229-99001853-retained-disk-protective-v1'
TERMINAL = 'epoch229-99001853-retained-disk-terminal-v1.service'
PROFILE = {'path': '/var/lib/jetstreamer/horizon229-99001853-retained-disk-v1/profile.json', 'sha256': '643f06a71023377edb8d8886b80a4a54814f9913f377bbb71f647dd4799afb99'}
PREFLIGHT = {'path': '/var/lib/jetstreamer/horizon229-99001853-retained-disk-v1/preflight.json', 'sha256': '768d20c40c93d227104af0eb145eceb86126211803817f26185adec8b63cf671'}
STARTUP = {'path': '/var/lib/jetstreamer/horizon229-99001853-retained-disk-v1/assets/disk_startup.py', 'sha256': '4e9c477991f18abaabe03938df00fc9a264f42dc7f364ae55bd89e60cda169cc'}
STARTUP_SECONDS = 90
FIRST_WORKER_TIMEOUT = 50
STARTUP_SCOPE = "foundation229-99001853-retained-disk-startup-v1.scope"

COMMON = BASE / "horizon212-91635541-private-verification-v1/dispatch-v2.py"
COMMON_SHA = "c07d3c22dc345023817301fe3870811d303984231039c4374187496dd542e1ba"


def common():
    assert hashlib.sha256(COMMON.read_bytes()).hexdigest() == COMMON_SHA
    return runpy.run_path(str(COMMON))


def encoded(body):
    return (json.dumps(body, indent=2, sort_keys=True) + "\n").encode()


def reference(path, raw):
    return {"path": str(path), "sha256": hashlib.sha256(raw).hexdigest()}

FLAG = "--retained229-99001853-disk-quote"
MONITOR = "monitor-hourly229-99001853-retained-disk-terminal"
PHYSICAL = {*range(0, 8), *range(64, 72)}
PREDECESSOR = BASE/"horizon229-98994104-bank98989675-disk-v1/terminal.json"
PREDECESSOR_POH = BASE/"horizon229-98994104-bank98989675-private-verification-v1/verified-drain.json"
PREDECESSOR_UNIT = "horizon-qualify-229-98994104-bank98989675-disk-v1.service"
PREDECESSOR_GUARD = "horizon-229-98994104-bank98989675-disk-protective-v1"

TOKEN_CONTROLLER = "qa-229-hourly-98978313-token-trial-controller-v1.service"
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
    scope = quote["focused_229_quote"]
    assert quote["schema"] == "foundation-epoch229-99001853-retained-disk-roster-v1"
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


def require_fifth_drain(ops, latest):
    # Preserve the exact fifth failure. The pinned common helper checks physical
    # cgroup absence and every PID 1 property passed as its second argument.
    unit = "horizon-qualify-229-98994104-bank98989414-disk-v1.service"
    iid = "c5853b1f687442e3a5a812c4a9e09010"
    assert latest["unit"] == unit and latest["invocation_id"] == iid
    assert latest["state"] == "failed-needs-repair" and latest["private_output"] is None
    assert latest["producer_drained"] is latest["guard_drained"] is True
    assert latest["publication_authorized"] is False
    failed = {
        "LoadState": "loaded", "ActiveState": "failed", "SubState": "failed",
        "Result": "exit-code", "InvocationID": iid, "ExecMainCode": "1", "ExecMainStatus": "1",
        "MainPID": "0", "ControlPID": "0", "ControlGroup": "", "Job": "",
    }
    ops["drained"](unit, failed)
    for other in ("horizon-229-98994104-bank98989414-disk-protective-v1.service",
                  "epoch229-98994104-bank98989414-disk-terminal-v1.service"):
        ops["drained"](other)
    timer = "horizon-229-98994104-bank98989414-disk-protective-v1.timer"
    assert ops["props"](timer, "ActiveState,Job") == {"ActiveState": "inactive", "Job": ""}
    ops["drained"](unit, failed)


def require_turnover(ops, quote):
    bind, ref = ops["bound"], ops["reference"]
    spec = quote["focused_229_quote"]
    incumbent = bind({'path': '/var/lib/jetstreamer/horizon264-114149276-retained-disk-v1/cadence-registration.json', 'sha256': 'df08b2995dca2d41070f1faa90e7b1128806703fecfeb6ffd6e91c800c6af765'})
    incumbent_state = BASE / "horizon264-114149276-retained-disk-v1"
    terminal = bind({"path":str(incumbent_state/"terminal.json"), "sha256":"47e4935523ffa925408dabd876831b3a7027c434d1ca958f57dd017276ebfd26"})
    assert terminal["unit"] == incumbent["unit"] and terminal["invocation_id"] == incumbent["invocation_id"] == "51bc42829c2a405aaee31939f6417dc9"
    assert terminal["launch"] == {'path': '/var/lib/jetstreamer/horizon264-114149276-retained-disk-v1/cadence-registration.json', 'sha256': 'df08b2995dca2d41070f1faa90e7b1128806703fecfeb6ffd6e91c800c6af765'} and terminal["producer_drained"] and terminal["guard_drained"]
    for retired in (incumbent["unit"], "horizon-264-114149276-retained-disk-protective-v1.service"):
        ops["drained"](retired)
    assert ops["props"]("horizon-264-114149276-retained-disk-protective-v1.timer", "ActiveState,Job") == {"ActiveState":"inactive","Job":""}
    failed = bind({'path': '/var/lib/jetstreamer/horizon229-98994104-retained-disk-v1/terminal.json', 'sha256': '285bdd2993da0d48643cde28bd44815500038f2cbc9673f6e9042adbb4a516fa'})
    assert failed["invocation_id"] == "51beb8eb33db4d699cf02812eb2f79c1"
    assert failed["state"] == "failed-needs-repair" and failed["unit"] == "horizon-qualify-229-98994104-retained-disk-v1.service"
    assert failed["producer_drained"] and failed["guard_drained"] and failed["publication_authorized"] is False
    latest = bind({'path': '/var/lib/jetstreamer/horizon229-98994104-bank98989414-disk-v1/terminal.json', 'sha256': '41b539c8bc280657e1ed8286e6c5cb4e43c50fa982da2654c591520708922831'})
    assert latest["state"] == "failed-needs-repair" and latest["private_output"] is None
    assert latest["producer_drained"] and latest["guard_drained"] and not latest["publication_authorized"]
    last_launch = bind(latest["launch"])
    assert latest["launch"] == {'path': '/var/lib/jetstreamer/horizon229-98994104-bank98989414-disk-v1/cadence-registration.json', 'sha256': '0660587026ff84102de350566e72c2ea91766444ab5376324f884a5f3350b6e8'}
    assert latest["invocation_id"] == last_launch["invocation_id"] == "c5853b1f687442e3a5a812c4a9e09010"
    assert latest["unit"] == last_launch["unit"] == "horizon-qualify-229-98994104-bank98989414-disk-v1.service"
    require_fifth_drain(ops, latest)
    source = bind({"path": "/var/lib/jetstreamer/horizon229-99001853-retained-source-build-dec12-v1/output/source-candidate.json", "sha256": "2affaee6e68a9200e3bd6afb1e72f9dc371c0f46226b9e1d3d1f569f04fe3b94"})
    assert source["schema"] == "foundation-229-99001853-retained-source-candidate-v1"
    assert source["publication_authorized"] is source["strict_overlap_verified"] is False
    closed = source["closed_predecessor"]
    assert closed == bind(PROFILE)["closed_predecessor"]
    strict = bind(closed["strict_drain"])
    assert strict["strict_overlap_verified"] is True and strict["publication_authorized"] is False
    assert strict["output"] == closed["strict_output"] and strict["launch"] == closed["strict_launch"]
    assert strict["pid1_success_cursor"]
    assert closed["terminal"] == spec["predecessor_terminal"] == ref(PREDECESSOR)
    assert closed["drain"] == spec["predecessor_poh_drain"] == ref(PREDECESSOR_POH)
    term, full, drain = (bind(closed[k]) for k in ("terminal", "completion", "drain"))
    assert term["invocation_id"] == full["producer_invocation"] == "4e443ceac5174d4c891b2501ceae5f84"
    assert full["verifier_invocation"] == drain["verifier_invocation"] == "108ccdc5787343da9f968ada1337cbb8"
    assert term["unit"] == PREDECESSOR_UNIT and term["state"] == "checkpoint-verified"
    assert term["guard_drained"] and term["producer_drained"] and term["failure"] is None
    assert term["producer"]["Result"] == "success" and term["producer"]["ExecMainStatus"] == "0"
    assert full["terminal"] == closed["terminal"] and drain["completion"] == closed["completion"]
    assert full["full_poh_verified"] and (full["positions"],full["blocks"],full["skipped_slots"]) == (15636,14500,1136)
    assert drain["guarded_producer_closed"] and drain["pid1_success_cursor"]
    assert all(row["publication_authorized"] is False for row in (source, term, full, drain))
    assert term["private_output"]["terminal_checkpoint"] == source["overlap"]["checkpoint"]
    for k in ("archive", "manifest"):
        row=closed[k]
        assert row == full[k] == term["private_output"][k]
        path=Path(row["path"])
        meta=path.lstat()
        assert path.resolve()==path and stat.S_ISREG(meta.st_mode)
        assert (meta.st_uid,meta.st_gid,meta.st_mode&0o7777,meta.st_nlink)==(1000,1000,0o600,1)
        assert row["identity"]==dict(device=meta.st_dev,inode=meta.st_ino,bytes=meta.st_size,mtime_ns=meta.st_mtime_ns,ctime_ns=meta.st_ctime_ns)
    for unit in (PREDECESSOR_UNIT, "epoch229-98994104-bank98989675-disk-terminal-v1.service",
                 "qa-foundation-229-98994104-bank98989675-private-verification-v1.service",
                 "foundation-229-98994104-bank98989675-strict-prefix-v1.service"):
        ops["drained"](unit)
    # The prior timer's post-exit check failed after the successful producer exited.
    # Preserve that invocation exactly and also require physical cgroup absence.
    expected = closed["postexit_guard_failure"]
    assert expected == {'ActiveState': 'failed', 'ControlGroup': '', 'ControlPID': '0', 'ExecMainCode': '1', 'ExecMainExitTimestampMonotonic': '242995553609', 'ExecMainPID': '4133926', 'ExecMainStartTimestampMonotonic': '242995528762', 'ExecMainStatus': '1', 'Id': 'horizon-229-98994104-bank98989675-disk-protective-v1.service', 'InvocationID': '81a804f0c5854ecbb4b735f7aaf5f8d0', 'Job': '', 'LoadState': 'loaded', 'MainPID': '0', 'NRestarts': '0', 'Restart': 'no', 'Result': 'exit-code', 'SubState': 'failed'}
    assert term["guard"] == expected
    ops["drained"](PREDECESSOR_GUARD+".service", expected)
    assert ops["props"](PREDECESSOR_GUARD+".timer","ActiveState,Job")=={"ActiveState":"inactive","Job":""}
    return closed["terminal"], closed["drain"]

def standing(ops, release_digest):
    ref, bound = ops["reference"], ops["bound"]
    assert re.fullmatch(r"[0-9a-f]{64}", release_digest)
    release_ref = {"path": str(STATE / f"dispatch-release-{release_digest}.json"), "sha256": release_digest}
    release = bound(release_ref)
    assert release["schema"] == "foundation-epoch229-99001853-retained-dispatch-release-v1"
    assert release["boot_id"] == Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    assert release["admission_issued"] is release["publication_authorized"] is False
    enrolled = release["retained229_99001853"]
    assert enrolled["profile"] == PROFILE and enrolled["preflight"] == PREFLIGHT
    assert enrolled["launcher"] == ref(Path(__file__)) and enrolled["startup"] == STARTUP
    siblings = {
        "disk_layout.py": "b4527056d60340e8c1ef7a27ef175e46be405f67329ef3e0085f27af4f698455",
        "epoch227_split_startup.py": "c6e2738e244055bfb095a8cc2c710f1402009c7cf87524d90e53c7b2f126ccb5",
        "epoch229_demotion_startup.py": "6a8ce44b084c2efdd3b6972b453bb63daac8333a30f4d26aa69610eed66c17bf",
    }
    for name, digest in siblings.items():
        assert ref(STATE / "assets" / name)["sha256"] == digest
    assert not (STATE / "assets/__pycache__").exists()
    for artifact in (release["roster"], release["fleet"], enrolled["collector"], STARTUP):
        assert ref(artifact["path"]) == artifact
    assert ref(STATE / "profile.json") == PROFILE and ref(STATE / "preflight.json") == PREFLIGHT
    profile, preflight = bound(PROFILE), bound(PREFLIGHT)
    assert preflight["native_mount_and_cli_preflight_passed"] and preflight["profile"] == PROFILE
    assert ref(profile["bootstrap_bank_witness"]["path"]) == profile["bootstrap_bank_witness"]
    assert profile["unit"] == UNIT and profile["run_root"] == str(ROOT)
    fixture = bound(profile["exact_disk_namespace_fixture"])
    assert profile["guard_cpu"] == 6 and profile["terminal_cpu"] == 7
    assert set(profile["exclusive_cpus"]) == PHYSICAL
    assert profile["producer_ram_bytes"] == 192 << 30
    assert profile["copied_worker_eof_qualified"] is profile["namespace_qualified"] is True
    assert profile["copied_worker_eof_drain"] == preflight["copied_worker_eof_drain"]
    assert profile["parent_confirmation"] == preflight["parent_confirmation"]
    readback = bound(profile["parent_confirmation"])
    eof = bound(profile["copied_worker_eof_drain"])
    assert eof["negative_fixture"] == profile["exact_disk_namespace_fixture"]
    assert eof["parent_drain"] == profile["compiler_drain"] == readback["verified_drain"]
    assert eof["confirmation"] == profile["parent_confirmation"]
    assert eof["parent"] == readback["parent"] and readback["parent"]["sha256"] == profile["node"]["sha256"]
    assert eof["worker"] == readback["worker"] == profile["worker"]
    assert readback["readback_physically_drained"] and readback["readback_pid1_success_cursor"]
    assert eof["fixture_drained"] and eof["producer_drained"] and eof["guard_drained"]
    assert eof["copied_worker_eof_qualified"] and eof["worker_started"] and eof["stdin_bytes_sent"] == 0
    assert eof["initialize_request_sent"] is eof["replay_requested"] is eof["publication_authorized"] is False
    assert eof["pid1_success_cursor"] and eof["guard_pid1_success_cursor"]
    assert fixture["worker_started"] is False and fixture["mount_drained"] is True
    assert profile["failed_retained_attempt"] == {'path': '/var/lib/jetstreamer/horizon229-98994104-bank98989414-disk-v1/terminal.json', 'sha256': '41b539c8bc280657e1ed8286e6c5cb4e43c50fa982da2654c591520708922831'}
    assert profile["runtime_maximum_seconds"] == 14400 and profile["disk_bytes_whole_tree"] == 384 << 30
    assert profile["placement_home_bytes"] == 423188496384
    assert profile["total_candidate_hard_memory_bytes"] == 209916526592
    assert profile["startup_prerequisites"] == preflight["startup_prerequisites"]
    evidence = bound(profile["startup_prerequisites"])
    assert evidence["candidate"] == profile["copy_qualified_candidate"] == preflight["copy_qualified_candidate"]
    assert evidence["confirmation"] == profile["parent_confirmation"] and evidence["eof"] == profile["copied_worker_eof_drain"]
    assert evidence["denial"] == profile["exact_disk_namespace_fixture"] and evidence["source"] == profile["finalized_source"]
    assert evidence["checkpoints"] == profile["retained_checkpoints"] and evidence["publication_authorized"] is False
    trusted_collector(ops, release)
    peers=STATE/"peer_dispatches.py"
    assert ref(peers)["sha256"]=="6033a66423357852078c2f526ebd7cf5cbf5e9d6d4f3b35940267f914f4be292"
    runpy.run_path(str(peers))["revalidate"](ops,release)
    return release_ref, release, profile, fixture


def verification_support(running):
    rows = {TOKEN_CONTROLLER: (BASE / "horizon229-98978313-token-trial-fleet-v1/controller-launch.json",
                              "owner", 128 << 20)}
    for dispatcher, verifier, directory in VERIFICATION_SUPPORT:
        if dispatcher in running:
            invocation = running[dispatcher]["InvocationID"]
            assert re.fullmatch("[0-9a-f]{32}", invocation), dispatcher
            rows[dispatcher] = (directory / f"dispatch-{invocation}.json", "owner", 0)
        rows[verifier] = (directory / "launch.json", "owner", 64 << 20)
    return rows


def held_receiver_ram(owners):
    path = Path("/var/lib/jetstreamer/horizon229-98979572-parent-compiler-controls-dec10-v2/price-aux.py")
    assert hashlib.sha256(path.read_bytes()).hexdigest() == "4cc7a5270da267975e7a938479dba63d4589fede5acfa975938088821b35033c"
    mounts = runpy.run_path(str(path))["receivers"]()
    charge = sum(row["application_ram_bytes"] for name, row in mounts.items()
                 if not row["active"] or name not in owners)
    return mounts, charge


def project_registered_controller(census):
    actor = STATE / "project_controller.py"
    assert hashlib.sha256(actor.read_bytes()).hexdigest() == "2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994"
    return runpy.run_path(str(actor))["projected"](census)


def match_live(ops, quote, fixture):
    support = ops["support_tools"]()
    running = support["running"]()
    extra = verification_support(running)
    # The focused quote carries the same sealed owner and guard rows as a census.
    # Reuse only the support-accounting shape here. The fit below uses the actual
    # focused capacity, which already includes the full candidate reservation.
    owner_snapshot = quote | {"schema": "foundation-active-capacity-census-v1"}
    projected, controller = project_registered_controller(owner_snapshot)
    owners, guards, supplemental, extra_disk, extra_ram = support["live_scope"](projected, extra)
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
    support["assert_same_running"](owners, projected)
    assert project_registered_controller(owner_snapshot)==(projected,controller)
    return {"registered_controller_227":controller,"ram_custody": mounts, "additional_mount_ram_bytes": mount_ram, "owners": owners, "guard_units": sorted(guards), "support": supplemental, "margins": margins}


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
    for name in ("input", "index", "ledger", "output", "receipts", "scratch", "state", "trace"):
        directory = ROOT / name
        directory.mkdir(mode=0o700)
        os.chown(directory, 1000, 1000)
    for name, mode in (("startup", 0o755), ("tokens", 0o700), ("guard-receipts", 0o700)):
        (STATE / name).mkdir(mode=mode)
        os.chmod(STATE / name, mode)
    trace = Path(profile["trace_directory"])
    assert not trace.exists() and trace.parent == ROOT.parent
    trace.mkdir(mode=0o700)
    os.chown(trace,1000,1000)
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
    COLLECTOR = Path(release["retained229_99001853"]["collector"]["path"])
    image = ops["reference"](COLLECTOR)
    assert image["sha256"] == release["retained229_99001853"]["collector"]["sha256"]
    assert COLLECTOR.lstat().st_nlink == 1
    for directory in COLLECTOR.parents:
        metadata = directory.lstat()
        assert stat.S_ISDIR(metadata.st_mode) and metadata.st_uid == 0 and not metadata.st_mode & 0o022
    return image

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
        "schema": "foundation-epoch229-focused-admission-v1", "epoch": 229, "profile": PROFILE,
        "preflight": PREFLIGHT, "bootstrap_custody": profile["bootstrap_custody"], "roster": quote_ref,
        "first_slot": 98_978_469, "first_recorded_slot": 98_978_469, "last_slot": 99_001_853,
        "minimum_free_bytes": floor, "bootstrap_bank_witness": profile["bootstrap_bank_witness"], "predecessor_terminal": turnover, "fit": fit,
        "admitted": True, "publication_authorized": False,
    })
    plan = write_plan(STATE / "runner-plan.json", {
        "schema": "foundation-epoch229-99001853-retained-disk-startup-v1", "unit": UNIT, "profile": PROFILE,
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
        "OOMPolicy=kill", "TimeoutStopSec=15", "UMask=0077", f"ReadWritePaths={ROOT} {profile['trace_directory']}",
        f"BindPaths={ROOT / 'trace'}:{profile['trace_directory']}",
        "NoExecPaths=" + " ".join(row["destination"] for row in profile["readonly_bindings"]),
        f"ReadOnlyPaths=/tmp /var/tmp {ROOT / 'ledger/compact-indexes'}",
        f"BindReadOnlyPaths={' '.join(binds)}", "StandardOutput=journal", "StandardError=inherit",
    )
    try:
        run("systemd-run", "--quiet", f"--unit={UNIT}", *(f"--property={item}" for item in settings),
            *(f"--setenv={key}={value}" for key, value in profile["environment"].items()),
            "/usr/bin/python3", "-IB", STARTUP["path"], "--run", plan["path"], plan["sha256"], timeout=15)
        ready = ROOT / "receipts/startup-ready.json"
        wait(lambda: ready if ready.is_file() else None, 15, "epoch 229 inert startup produced no readiness")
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
            "--timer-property=AccuracySec=100ms", "--property=Type=oneshot", "--property=AllowedCPUs=6",
            "--property=CPUAffinity=6", "--property=MemoryMax=1G", "--property=MemorySwapMax=0",
            "--property=TimeoutStartSec=20", "--property=StartLimitIntervalSec=0", *guard_args, timeout=15)
        startup_root = STATE / "startup" / invocation
        startup_root.mkdir(mode=0o755)
        startup_root.chmod(0o755)
        token_root = STATE / "tokens" / invocation
        token_root.mkdir(mode=0o700)
        held = startup["issue"](Path(plan["path"]), plan["sha256"])
        startup_ref = publish(STATE / "startup-release.json", held)
        clock = held["guard_deadline"]
        assert clock["timer_invocation"] == held["timer"]["InvocationID"]
        assert 0 < clock["observed_monotonic_usec"] <= time.monotonic_ns() // 1000 < clock["next_elapse_monotonic_usec"]
        token = publish(token_root / "guard-admission.json", {
            "guard_deadline": clock,
            "unit": UNIT, "invocation_id": invocation, "guard_plan": guard, "admission": admission,
            "guard_timer_invocation": held["timer"]["InvocationID"],
        })
        accepted = publish(STATE / "guard-release-fit.json", {
            "schema": "foundation-epoch229-99001853-disk-guard-release-fit-v1", "roster": quote_ref,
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
            "kind": "epoch229-private-99001853-retained-disk-window", "epoch": 229, "unit": UNIT,
            "run_root": str(ROOT), "invocation_id": invocation, "main_pid": pid,
            "process_start_ticks": identity["main_pid_start_ticks"], "bootstrap_slot": 98_978_468,
            "first_replay_slot": 98_978_469, "target_slot": 99_001_853, "terminal_slot": 99_001_853,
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
            "--property=AllowedCPUs=7", "--property=CPUAffinity=7", "--property=MemoryMax=2G",
            "--property=MemorySwapMax=0", "--property=RuntimeMaxSec=14640", "--property=NoNewPrivileges=yes",
            "--property=KillMode=control-group", "--property=TimeoutStopSec=10", "--property=Restart=no",
            "--property=UMask=0077", collector["path"], MONITOR, registration["sha256"], timeout=15)
        owner = props(TERMINAL, "ActiveState,InvocationID,MainPID,AllowedCPUs,MemoryMax,MemorySwapMax")
        assert owner["ActiveState"] == "active" and owner["AllowedCPUs"] == "7"
        watcher = publish(STATE / "terminal-watcher.json", {
            "schema": "foundation-epoch229-hourly-terminal-watcher-v1", "unit": TERMINAL,
            "registration": registration, "artifact": collector, "watcher": owner, "publication_authorized": False,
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
    release_ref, release, profile, fixture = standing(ops, sys.argv[2])
    if sys.argv[1] == "check":
        assert not ROOT.exists() and not (STATE / "admission.json").exists()
        plan = {
            "schema": "foundation-epoch229-99001853-retained-disk-startup-v1",
            "unit": UNIT, "profile": PROFILE, "run_root": str(ROOT), "guard": profile["guard"],
            "maximum_root_physical_bytes": profile["disk_bytes_whole_tree"],
            "node_sha256": profile["node"]["sha256"], "argv": profile["argv"],
            "guard_plan_path": str(STATE / "guard-plan.json"), "minimum_free_bytes": 1,
            "release_root": str(STATE / "startup"), "disk_layout_sha256": profile["ext4_layout_helper"]["sha256"],
        }
        startup = runpy.run_path(STARTUP["path"])
        startup["scope"](plan)
        try:
            startup["scope"](plan | {"unit": PREDECESSOR_UNIT})
        except AssertionError:
            pass
        else:
            raise ValueError("startup accepted a foreign producer")
        require_turnover(ops, {"focused_229_quote": profile})
        print(json.dumps({"startup_scope_verified": True, "predecessor_drained": True,
                          "mounts": len(profile["readonly_bindings"]), "worker_started": False}))
        return
    folder = BASE / f"horizon262-foundation-roster-229-99001853-retained-ext4-{time.time_ns()}"
    quote_ref = json.loads(ops["run"](release["roster"]["path"], str(folder), FLAG, timeout=70))
    assert quote_ref == ops["reference"](folder / "roster.json")
    quote = ops["bound"](quote_ref)
    protected_floor(quote, profile)
    turnover, predecessor_poh = require_turnover(ops, quote)
    if sys.argv[1] == "quote":
        fit = match_live(ops, quote, fixture)
        print(json.dumps({"quote": quote_ref, "release": release_ref, "predecessor_terminal": turnover, "predecessor_poh_drain": predecessor_poh,
                          "fit": fit, "production_admitted": False}, sort_keys=True))
        return
    with ops["cycle_lock"]():
        assert standing(ops, sys.argv[2])[0] == release_ref
        fit = match_live(ops, quote, fixture)
        # Before this point the bounded operator must not hide a pin on the
        # candidate's CPUs from the disjoint-placement check.
        os.sched_setaffinity(0, {4})
        print(json.dumps(start(ops, release, profile, quote_ref, quote, fit), sort_keys=True))


if __name__ == "__main__":
    main()
