"""Dispatch epoch 296's ordinary publisher from matching verified receipts."""

import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import stat
import subprocess
import sys
import time

from launch_v4_assembly import CADENCE, CONTROL, CPUS, OWNER, checked_guard_timers, cpu_scope, live_scope, props, run, running
from launch_v4_retry import SUCCEEDED, manager_cursor
from prepare_v4_on_drain import BASE, bound, publish, reference
from verify_v4 import ASSEMBLY_RETRY, STATE as VERIFICATION, UNIT as VERIFIER, archive_bytes
from verify_v4 import verify_full_log, verify_plugin_report

STATE = BASE / "horizon296-v4-publication-v1"
UNIT = "horizon-upload-296-current-reader-v1.service"
DISPATCH_UNIT = "qa-foundation-296-v4-publication-dispatch-v1.service"
COLLECT_UNIT = "qa-foundation-296-v4-publication-collect-v1.service"
ASSEMBLER = "foundation-296-v4-private-assembly-v2.service"
ASSEMBLY_INVOCATION = "502e155c67f742568523b67e17c51a78"
VERIFIER_IMAGE = BASE / "horizon296-v4-private-verification-tools-v5/verify_v4.py"
VERIFIER_IMAGE_SHA = "9c15bfe98049fc555ad83d56d7283386669337fbe0969f4133362e0913e11bbd"
CREDENTIALS = Path("/etc/jetstreamer/horizon-r2-upload.env")
BUCKET = "solana-archive-with-accounts-data"
READER_PLAN = STATE / "reader-plan.json"
READER_PLAN_SHA = "f2f0107ac6cb3456925a65c0f2320a48beada2e71a67f04a8c6f5027c59bead2"
VERIFICATION_DRAIN = VERIFICATION / "verified-drain.json"
ROSTER_SOURCE = "tools/singleton211-launch/src/native262/foundation_roster/publication296.rs"
READY_226_SOURCE = "tools/singleton211-launch/src/native262/foundation_roster/suffix226.rs"
READY_226_SHA = "a1ce32a2c14f8c7a53e13f6c8c090a181ad39a17f4aa8036bcac9865be016739"
ROSTER_LINEAGE = {
    "path": str(BASE / "horizon212-91635541-private-verification-v1/dispatch.py"),
    "sha256": "dd87bca8ef1e9c2e717903b9b4e27c57ab5b887724bca7cb07b61d1869af03b4",
}
VIEW = STATE / "view"
PROJECTED = VIEW / "epoch-296.jet"
SIDECAR = VIEW / "epoch-296.jet.sha256"
RECEIPTS = STATE / "receipts"
CAPACITY = 1 << 30
RAM = 32 << 30
RUNTIME = 86_400
DISPATCH_CPU = "63"
DISPATCH_RAM = 1 << 30
DISPATCH_DISK = 64 << 20
TOKEN_CONTROLLER = "qa-229-hourly-98977565-token-trial-controller-v1.service"
TOKEN_CONTROLLER_LAUNCH = BASE / "horizon229-98977565-token-trial-fleet-v1/controller-launch.json"
CLOSED_CHECKPOINT_PEERS = (
    ("qa-foundation-212-91635541-verification-dispatch-v1.service",
     "qa-foundation-212-91635541-private-verification-v1.service",
     BASE / "horizon212-91635541-private-verification-v1"),
    ("checkpoint-foundation-227-98241655-private-verification.service",
     "qa-foundation-227-98241655-private-verification-v1.service",
     BASE / "horizon227-98241655-private-verification-v1"),
    ("qa-foundation-227-98241655-overlap-dispatch-v1.service",
     "qa-foundation-227-98241655-strict-overlap-v1.service",
     BASE / "horizon227-checkpoint-98241655-retained-production-v1/strict-overlap-run-v1"),
    ("qa-foundation-230-99633916-overlap-dispatch-v1.service",
     "qa-foundation-230-99633916-private-overlap-v1.service",
     BASE / "horizon230-99633916-private-overlap-v1"),
    ("qa-foundation-266-115114663-verification-dispatch-v1.service",
     "foundation-266-through-115114663-full-poh-v1.service",
     BASE / "horizon266-through-115114663-full-poh-v1"),
)
CADENCE_FIELDS = "ActiveState,InvocationID,Job,Result,ExecStart,OnSuccess"
LAST = 128_303_999
BLOCKS = 418_343


class RetryLater(Exception):
    """A current resource or control transition prevented admission."""


def member(row, key, path):
    binding = row[key]
    assert binding["path"] == str(path), (key, binding["path"])
    return bound(binding)


def build_directory(registry):
    entry = bound(registry)
    folder = Path(entry["publisher_build_directory"])
    assert folder.parent == BASE and folder.resolve() == folder
    assert re.fullmatch(r"horizon296-publication-linked-build-v[1-9][0-9]*", folder.name)
    return folder


def build_input(folder):
    unit = f"qa-foundation-296-publication-linked-build-{folder.name.rsplit('-', 1)[1]}.service"
    output = reference(folder / "output/build.json")
    built = bound(output)
    launch = reference(folder / "launch.json")
    started = bound(launch)
    admission = member(started, "admission", folder / "admission.json")
    owner = started["owner"]
    assert owner["Id"] == unit and owner["InvocationID"] == built["invocation_id"]
    assert built["schema"] == "foundation-epoch296-publisher-build-v1"
    assert built["revision"] == admission["revision"] and built["publication_authorized"] is False
    assert built["artifact"] == reference(folder / "output/jetstreamer-r2")
    fixture = member(built, "four_worker_fixture", folder / "output/four-worker-fixture.json")
    assert fixture["full_epoch_verified"] is True and fixture["report"]["worker_count"] == 4
    return output, built["artifact"], launch, successful_exit(unit, built["invocation_id"])


def successful_exit(unit, invocation):
    assert re.fullmatch(r"[0-9a-f]{32}", invocation)
    manager = props(unit, "ActiveState,MainPID,ControlGroup,ExecMainStatus,Result,Job")
    if manager["ActiveState"] in ("active", "activating", "deactivating"):
        raise RetryLater(f"{unit} is still closing")
    assert manager == {
        "ActiveState": "inactive", "MainPID": "0", "ControlGroup": "",
        "ExecMainStatus": "0", "Result": "success", "Job": "",
    }, manager
    assert not (Path("/sys/fs/cgroup/system.slice") / unit).exists()
    return manager_cursor(unit, invocation, SUCCEEDED)


def verification_input(reader):
    drain_ref = reference(VERIFICATION_DRAIN)
    drain = bound(drain_ref)
    result = member(drain, "verification", VERIFICATION / "completion.json")
    launch = member(drain, "launch", VERIFICATION / "launch.json")
    admission = member(result, "admission", VERIFICATION / "admission.json")
    plan = member(result, "plan", VERIFICATION / "plan.json")
    assert drain["schema"] == "foundation-epoch296-v4-private-verification-drain-v1"
    assert result["schema"] == "foundation-epoch296-v4-private-verification-completion-v1"
    assert launch["schema"] == "foundation-epoch296-v4-private-verification-launch-v1"
    assert admission["schema"] == "foundation-epoch296-v4-private-verification-admission-v1"
    assert plan["schema"] == "foundation-epoch296-v4-private-verification-plan-v1"
    assert not any(row["publication_authorized"] for row in (drain, result, launch, admission, plan))
    assert result["epoch"] == plan["epoch"] == 296 and plan["blocks"] == BLOCKS
    assert result["independent_full_verified"] is result["plugin_verified"] is True
    assert admission["verification_admitted"] is True and admission["unit"] == VERIFIER
    assert admission["image"] == reference(VERIFIER_IMAGE)
    assert admission["image"]["sha256"] == VERIFIER_IMAGE_SHA
    assert launch["admission"] == result["admission"] and admission["plan"] == result["plan"]
    iid = result["invocation_id"]
    assert launch["owner"]["Id"] == VERIFIER and launch["owner"]["InvocationID"] == iid
    assert launch["argv"] == [
        "/usr/bin/python3", "-sB", str(VERIFIER_IMAGE), "--run", result["admission"]["sha256"],
    ]
    assert successful_exit(VERIFIER, iid) == drain["pid1_success_cursor"]
    assembly = member(plan, "assembly", ASSEMBLY_RETRY / "completion.json")
    assembly_launch = member(assembly, "launch", ASSEMBLY_RETRY / "launch.json")
    assembled = assembly["assembly"]
    assert assembly["schema"] == "foundation-epoch296-v4-private-assembly-verified-drain-v2"
    assert assembly_launch["owner"]["Id"] == ASSEMBLER
    assert assembly_launch["owner"]["InvocationID"] == assembled["invocation_id"] == ASSEMBLY_INVOCATION
    assert assembled["compression"] == {"algorithm": "zstd", "level": 3}
    assert assembled["admission"] == assembly_launch["admission"]
    assert successful_exit(ASSEMBLER, ASSEMBLY_INVOCATION) == assembly["pid1_success_cursor"]
    archive = result["archive"]
    assert archive == drain["archive"] == plan["archive"] == assembled["archive"]
    assert archive["path"] == str(ASSEMBLY_RETRY / "output/epoch-296.jet")
    assert archive_bytes(archive) == archive["identity"]
    assert 0 < archive["bytes"] <= reader["maximum_archive_bytes"]
    assert re.fullmatch(r"[a-f0-9]{64}", archive["sha256"])
    assert plan["minimum_thread_stack_bytes"] == 64 << 20 and reader["threads"] == 4
    assert plan["artifacts"]["horizon_pipeline"] == reader["pipeline"]
    assert plan["artifacts"]["verify_archive"] == reader["full_verifier"]
    expectation = bound(reader["epoch_expectations"]["296"])
    assert expectation["terminal_slot"] == LAST and expectation["provenance_sha256"] == plan["provenance_sha256"]
    plugin = member(result, "plugin_report", VERIFICATION / "plugin-report.json")
    verify_plugin_report(plugin, plan["plugin_argv"], BLOCKS)
    for key, name in (("full", "full.log"), ("plugin", "plugin.log")):
        path = VERIFICATION / name
        assert path.stat().st_size <= 64 << 20 and result[key] == reference(path)
    verify_full_log((VERIFICATION / "full.log").read_text(), BLOCKS)
    return drain_ref, archive


def publication_release(registration, release, roster_build, manager):
    if release["cadence_entry"]["path"] + " run ;" in manager["ExecStart"]:
        return release

    path = Path(ROSTER_LINEAGE["path"])
    assert reference(path) == ROSTER_LINEAGE
    lineage = runpy.run_path(str(path))
    try:
        _, live_ref, live = lineage["live_release"](manager)
    except lineage["RetryFit"] as exc:
        raise RetryLater(str(exc)) from exc

    current_ref, current = live_ref, live
    # live_release verified the entire sealed chain and rejected cycles.
    while current_ref != registration["release"]:
        current_ref = current.get("previous_release")
        assert current_ref is not None, "Foundation cadence lacks the epoch 296 delivery enrollment"
        current = bound(current_ref)

    new_build = bound(bound(live["build_drain"])["build"])
    assert live["roster"] == new_build["artifacts"]["horizon-native262-foundation-roster"]
    assert new_build["compiled_sources"][ROSTER_SOURCE] == roster_build["compiled_sources"][ROSTER_SOURCE]
    return live


def route(registry):
    entry = bound(registry)
    assert entry["schema"] == "foundation-epoch296-publication-registration-v1"
    assert entry["unit"] == UNIT and entry["publication_authorized"] is False
    release = bound(entry["release"])
    installed = bound(entry["installation"])
    roster_build = bound(entry["roster_build"])
    assert release["publication_authorized"] is False
    assert installed["acceptance"] == entry["release"]
    assert installed["standing_binding"] == release["cadence_entry"]
    assert installed["same_timer_and_hooks"] is True
    assert installed["admission_authorized"] is installed["publication_authorized"] is False
    assert release["roster"] == roster_build["artifacts"]["horizon-native262-foundation-roster"]
    assert ROSTER_SOURCE in roster_build["compiled_sources"]
    for key in ("roster", "cadence_entry"):
        assert release[key] == reference(release[key]["path"])
    manager = props(CADENCE, CADENCE_FIELDS)
    if manager["ActiveState"] in ("active", "activating", "deactivating") or manager["Job"]:
        raise RetryLater("Foundation cadence is running")
    assert manager["ActiveState"] == "inactive" and manager["Result"] == "success"
    return publication_release(entry, release, roster_build, manager), manager


def runner_binding():
    owner = props(DISPATCH_UNIT, OWNER)
    assert owner["Id"] == DISPATCH_UNIT and owner["InvocationID"] == os.environ["INVOCATION_ID"]
    assert owner["ActiveState"] == "active" and int(owner["MainPID"]) == os.getpid()
    assert owner["AllowedCPUs"] == DISPATCH_CPU
    assert owner["MemoryMax"] == str(DISPATCH_RAM) and owner["MemorySwapMax"] == "0"
    assert owner["ControlGroup"] == f"/system.slice/{DISPATCH_UNIT}"
    assert Path("/proc/self/cgroup").read_text().strip() == f"0::{owner['ControlGroup']}"
    actor = publish(STATE / f"dispatch-{owner['InvocationID']}.json", {
        "schema": "foundation-epoch296-publication-dispatch-v1",
        "owner": owner, "publication_authorized": False,
    })
    return {DISPATCH_UNIT: (Path(actor["path"]), "owner", DISPATCH_DISK)}


def native_census_flag(release):
    drain = release.get("build_drain")
    if drain:
        build = bound(bound(drain)["build"])
        if build["compiled_sources"].get(READY_226_SOURCE) == READY_226_SHA:
            return "--active-census-ready-226"
    return "--active-census"


def native_census(release):
    folder = BASE / f"horizon262-foundation-roster-296-publish-{time.time_ns()}"
    result = subprocess.run(
        [release["roster"]["path"], str(folder), native_census_flag(release)],
        text=True, capture_output=True, timeout=60, check=False,
    )
    if result.returncode and any(
        gate in result.stderr for gate in ("Foundation cadence lock is busy", "stale/future evidence",
                                            "lacks an authenticated ready epoch 226 pair")
    ):
        raise RetryLater(result.stderr.strip())
    result.check_returncode()
    receipt = json.loads(result.stdout)
    assert receipt == reference(folder / "roster.json")
    return receipt


def checkpoint_peers(actor):
    owners = running()
    bindings = dict(actor or {})
    bindings[TOKEN_CONTROLLER] = (TOKEN_CONTROLLER_LAUNCH, "owner", 128 << 20)
    delayed = {}
    for dispatcher, verifier, state in CLOSED_CHECKPOINT_PEERS:
        bindings[verifier] = (state / "launch.json", "owner", 64 << 20)
        owner = owners.get(dispatcher)
        if owner is None:
            continue
        invocation = owner["InvocationID"]
        assert re.fullmatch(r"[0-9a-f]{32}", invocation), dispatcher
        if owner["ActiveState"] == "activating" and owner["MainPID"] == "0" and not owner["ControlGroup"]:
            before = props(dispatcher, "ActiveState,SubState,MainPID,ControlPID,ControlGroup,Job,InvocationID")
            if before == {"ActiveState": "activating", "SubState": "auto-restart", "MainPID": "0",
                          "ControlPID": "0", "ControlGroup": "", "Job": "", "InvocationID": invocation}:
                assert not (Path("/sys/fs/cgroup/system.slice") / dispatcher).exists(), dispatcher
                delayed[dispatcher] = before
                del owners[dispatcher]
                continue
        bindings[dispatcher] = (state / f"dispatch-{invocation}.json", "owner", 0)
    return owners, bindings, delayed


def capacity(roster, archive, reader, actor=None):
    try:
        peers, bindings, delayed = checkpoint_peers(actor)
        owners, guards, support, support_disk, support_ram = live_scope(roster, bindings, owners=peers)
        assert {ASSEMBLER, VERIFIER, UNIT}.isdisjoint(owners), "epoch 296 prior stage still owns a unit"
        cpu_scope(owners, guards)
        current, _, after_delayed = checkpoint_peers(actor)
        assert checked_guard_timers(roster) == guards
        assert {unit: row for unit, row in owners.items() if unit not in guards} == {
            unit: row for unit, row in current.items() if unit not in guards
        }, "Foundation owners changed during epoch 296 publication fit"
        assert delayed == after_delayed, "a delayed checkpoint dispatcher changed during the fit"
    except (AssertionError, FileNotFoundError, KeyError) as error:
        raise RetryLater(f"epoch 296 publication owner fit: {error!r}") from error
    available_ram = next(int(line.split()[1]) << 10 for line in Path("/proc/meminfo").read_text().splitlines()
                         if line.startswith("MemAvailable:"))
    stamp = archive_bytes(archive)
    assert STATE.stat().st_dev == stamp["device"] == roster["filesystem_device"]
    assert Path(reader["scratch_directory"]).stat().st_dev == stamp["device"]
    assert (Path(reader["repository"]) / ".git").stat().st_dev == stamp["device"]
    fs = os.statvfs(STATE)
    cap = roster["capacity"]
    if cap["protected_226_suffix_state"] != "verified-closed":
        raise RetryLater(f"epoch 296 publication census does not prove closed epoch 226 readiness: "
                         f"{cap['protected_226_suffix_state']}")
    assert cap["fits"], "epoch 296 native roster reports a capacity shortfall"
    assert cap["inherited_non_guard_disk_bytes"] == 0
    margins = {
        "home": min(fs.f_bavail * fs.f_frsize, cap["available_disk_bytes"])
            - cap["required_disk_bytes"] - support_disk - CAPACITY,
        "hard_ram": cap["host_total_memory_bytes"] - cap["required_hard_memory_bytes"] - support_ram - RAM,
        "live_ram": min(available_ram, cap["available_memory_bytes"])
            - cap["required_remaining_memory_bytes"] - support_ram - RAM,
    }
    if min(margins.values()) < 0:
        raise RetryLater(f"epoch 296 delivery capacity: {margins}")
    return owners, support, delayed, margins


def private_directory(path):
    md = path.lstat()
    assert path.resolve() == path and stat.S_ISDIR(md.st_mode) and md.st_uid == 0
    assert stat.S_IMODE(md.st_mode) == 0o700


def create_or_match(path, payload):
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o400)
    except FileExistsError:
        assert path == path.resolve() and reference(path) == {
            "path": str(path), "sha256": hashlib.sha256(payload).hexdigest(),
        }
    else:
        with os.fdopen(fd, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
    return reference(path)


def projection(archive):
    VIEW.mkdir(mode=0o700, exist_ok=True)
    private_directory(VIEW)
    placeholder = create_or_match(PROJECTED, b"")
    sidecar = create_or_match(SIDECAR, f'{archive["sha256"]}  epoch-296.jet\n'.encode("ascii"))
    fd = os.open(VIEW, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    return placeholder, sidecar


def command(artifact, reader, verification):
    return [
        artifact["path"], "sync", str(VIEW), "--epochs", "296-296",
        "--current-reader-plan", reader["path"], "--current-reader-plan-sha256", reader["sha256"],
        "--receipt-directory", str(RECEIPTS), "--concurrency", "1",
        "--foundation-296-verification-sha256", verification["sha256"],
    ]


def pid_ticks(process):
    return int((process / "stat").read_text().rsplit(")", 1)[1].split()[19])


def claim(launch):
    record = bound(launch)
    owner = record["owner"]
    return publish(STATE / "pipeline-claim.json", {
        "epoch": 296, "phase": "upload-readback", "unit": UNIT,
        "invocation_id": owner["InvocationID"], "expected_exec_start": owner["ExecStart"],
        "evidence": [record["admission"], launch],
    })


def owns_fleet(row, fleet):
    owner = row.get("unit") or {}
    if owner.get("Id") != UNIT:
        return False
    claim_ref = reference(STATE / "pipeline-claim.json")
    claimed = bound(claim_ref)
    assert row["epoch"] == claimed["epoch"] == 296
    assert row["phase"] == claimed["phase"] == "upload-readback"
    assert owner == fleet["unit_census"][UNIT] and owner["InvocationID"] == claimed["invocation_id"]
    return True


def register_fleet(plan, add):
    path = STATE / "pipeline-claim.json"
    if not path.is_file():
        return
    claim_ref = reference(path)
    row = bound(claim_ref)
    assert (row["epoch"], row["phase"], row["unit"]) == (296, "upload-readback", UNIT)
    assert row["evidence"] == [reference(STATE / name) for name in ("admission.json", "launch.json")]
    matching = [old for old in plan["pipeline_claims"] if old["unit"] == UNIT]
    if matching:
        assert matching == [row] and plan["tracked_units"].count(UNIT) == 1
    else:
        assert UNIT not in plan["tracked_units"]
        plan["tracked_units"].append(UNIT)
        plan["pipeline_claims"].append(row)
    gate = plan["gates"]["296"]
    add(gate, claim_ref, *row["evidence"])
    owner = props(UNIT, "ActiveState,InvocationID")
    if owner["ActiveState"] == "active":
        assert owner["InvocationID"] == row["invocation_id"]
        gate.update(state="post-replay-pipeline",
                    next_action="Complete epoch 296 authenticated R2 delivery and current-reader playback.")


def dispatch(registry, preview=False):
    folder = build_directory(registry)
    for dependency in (folder / "output/build.json", VERIFICATION_DRAIN):
        if not dependency.is_file():
            return {"state": "waiting", "receipt": str(dependency)}
    reader_ref = reference(READER_PLAN)
    assert reader_ref["sha256"] == READER_PLAN_SHA
    reader = bound(reader_ref)
    assert reader["schema"] == "horizon-current-reader-plan-v1"
    build, artifact, build_launch, build_exit = build_input(folder)
    verification, archive = verification_input(reader)
    if (STATE / "launch.json").is_file():
        existing = reference(STATE / "launch.json")
        recorded = member(bound(existing), "admission", STATE / "admission.json")
        assert recorded["verification"] == verification and recorded["artifact"] == artifact
        if not preview:
            claim(existing)
        return existing

    release, manager = route(registry)
    actor = None if preview else runner_binding()
    census = native_census(release)
    with (CONTROL / "cycle.lock").open("rb") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise RetryLater("Foundation cadence lock changed during delivery fit") from exc
        assert (release, manager) == route(registry)
        owners, support, delayed, margins = capacity(bound(census), archive, reader, actor)
        if preview:
            return {"admission_issued": False, "census": census, "margins": margins,
                    "archive": archive, "copy_bytes": 0, "verification": verification, "build": build}
        assert not (STATE / "admission.json").exists()
        assert props(UNIT, "LoadState,ActiveState,Job") == {
            "LoadState": "not-found", "ActiveState": "inactive", "Job": "",
        }
        private_directory(STATE)
        private_directory(RECEIPTS)
        private_directory(Path(reader["scratch_directory"]))
        env = CREDENTIALS.lstat()
        assert CREDENTIALS.resolve() == CREDENTIALS and stat.S_ISREG(env.st_mode)
        assert env.st_uid == 0 and stat.S_IMODE(env.st_mode) == 0o600
        placeholder, sidecar = projection(archive)
        argv = command(artifact, reader_ref, verification)
        assert archive_bytes(archive) == archive["identity"] and reference(VERIFICATION_DRAIN) == verification
        admission = publish(STATE / "admission.json", {
            "schema": "foundation-epoch296-publication-admission-v1", "unit": UNIT, "epoch": 296,
            "registry": registry, "release": bound(registry)["release"], "active_roster": release["roster"],
            "census": census,
            "verification": verification, "archive": archive, "build": build, "artifact": artifact,
            "build_launch": build_launch, "build_pid1_success_cursor": build_exit, "reader_plan": reader_ref,
            "sidecar": sidecar, "mount_target": placeholder["path"], "archive_copy_bytes": 0,
            "ram_bytes": RAM, "home_bytes": CAPACITY, "cpus": sorted(CPUS), "runtime_seconds": RUNTIME,
            "argv": argv, "owners": owners, "supplemental": support, "delayed_dispatches": delayed,
            "margins": margins,
            "recorded_unix_seconds": int(time.time()), "ordinary_sync_admitted": True,
        })
        assert archive_bytes(archive) == archive["identity"]
        properties = [
            "AllowedCPUs=18-21", "CPUAffinity=18-21", "MemoryMax=32G", "MemorySwapMax=0",
            f"RuntimeMaxSec={RUNTIME}", f"OnSuccess={COLLECT_UNIT}", f"EnvironmentFile={CREDENTIALS}",
            "ProtectHome=read-only", "ProtectSystem=strict", "NoNewPrivileges=yes",
            f"ReadWritePaths={RECEIPTS} {reader['scratch_directory']} {reader['repository']}/.git",
            f"BindReadOnlyPaths={archive['path']}:{PROJECTED}", f"ReadOnlyPaths={VIEW}",
            "KillMode=control-group", "Restart=no", "UMask=0077", "TasksMax=256",
            "Environment=RUST_MIN_STACK=67108864 RAYON_NUM_THREADS=4 TOKIO_WORKER_THREADS=2 "
            "MALLOC_ARENA_MAX=2 GIT_TERMINAL_PROMPT=0",
        ]
        run("systemd-run", "--quiet", "--service-type=exec", f"--unit={UNIT}",
            *(f"--property={item}" for item in properties), "--", *argv)
        fields = OWNER + ",ExecStart"
        owner = props(UNIT, fields)
        assert owner["ActiveState"] == "active" and owner["AllowedCPUs"] == "18-21"
        assert owner["MemoryMax"] == str(RAM) and owner["MemorySwapMax"] == "0"
        process = Path("/proc") / owner["MainPID"]
        ticks = pid_ticks(process)
        assert (process / "exe").samefile(artifact["path"])
        assert (process / "cmdline").read_bytes() == b"\0".join(os.fsencode(arg) for arg in argv) + b"\0"
        projected = process / "root" / str(PROJECTED).lstrip("/")
        assert projected.samefile(archive["path"])
        assert props(UNIT, fields) == owner and archive_bytes(archive) == archive["identity"]
        launch = publish(STATE / "launch.json", {
            "schema": "foundation-epoch296-publication-launch-v1", "owner": owner,
            "process_start_ticks": ticks, "admission": admission, "argv": argv, "artifact": artifact,
        })
        claim(launch)
        return launch


def sealed_receipt(path):
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), "rb") as stream:
        md = os.fstat(stream.fileno())
        assert path.resolve() == path and os.path.samestat(md, path.lstat())
        assert md.st_uid == 0 and md.st_nlink == 1 and stat.S_ISREG(md.st_mode)
        assert stat.S_IMODE(md.st_mode) in (0o400, 0o600) and 0 < md.st_size <= 1 << 20
        os.fchmod(stream.fileno(), 0o400)
        os.fsync(stream.fileno())
        assert os.path.samestat(md, path.lstat())
    return reference(path)


def collect():
    launch = reference(STATE / "launch.json")
    active = bound(launch)
    iid = active["owner"]["InvocationID"]
    cursor = successful_exit(UNIT, iid)
    assert active["schema"] == "foundation-epoch296-publication-launch-v1"
    assert active["owner"]["Id"] == UNIT
    booking = member(active, "admission", STATE / "admission.json")
    assert booking["ordinary_sync_admitted"] is True and booking["archive_copy_bytes"] == 0
    archive = booking["archive"]
    receipt_ref = sealed_receipt(RECEIPTS / "epoch-296.r2.json")
    receipt = bound(receipt_ref)
    assert receipt["schema"] == "jetstreamer-horizon-r2-receipt-v1"
    assert receipt["bucket"] == BUCKET and receipt["epoch"] == 296
    assert receipt["archive_key"] == "epoch-296.jet" and receipt["checksum_key"] == "epoch-296.jet.sha256"
    assert receipt["archive_length"] == archive["bytes"] and receipt["archive_sha256"] == archive["sha256"]
    assert receipt["remote_sha256_readback"] is True
    assert re.fullmatch(r"[a-f0-9]{32}(?:-[1-9][0-9]*)?", receipt["archive_etag"])
    assert receipt["verified_unix_seconds"] >= booking["recorded_unix_seconds"]
    playback = bound(receipt["current_reader_playback"])
    assert playback["schema"] == "horizon-r2-current-reader-playback-acceptance-v1"
    assert playback["epoch"] == 296 and playback["reader_plan"] == booking["reader_plan"]
    remote = playback["remote_playback"]["object"]
    assert remote == {
        "bucket": BUCKET, "key": receipt["archive_key"], "etag": receipt["archive_etag"],
        "length": archive["bytes"], "sha256": archive["sha256"],
    }
    assert archive_bytes(archive) == archive["identity"]
    return publish(STATE / "completion.json", {
        "schema": "foundation-epoch296-publication-verified-drain-v1", "epoch": 296,
        "launch": launch, "claim": claim(launch), "invocation_id": iid, "pid1_success_cursor": cursor,
        "r2_receipt": receipt_ref, "archive": archive, "verification": booking["verification"],
    })


def unit_definitions(registry, script):
    folder = build_directory(registry)
    assert re.fullmatch(r"/[A-Za-z0-9/_.-]+", registry["path"])
    assert re.fullmatch(r"/[A-Za-z0-9/_.-]+", str(script)) and script.name == "launch_publish_v4.py"
    assert re.fullmatch(r"[0-9a-f]{64}", registry["sha256"])
    dispatch = f"""[Unit]
Description=Admit current-reader delivery of verified epoch 296
ConditionPathExists=!{STATE / "admission.json"}

[Service]
Type=exec
ExecStart=/usr/bin/python3 -sB {script} dispatch {registry["path"]} {registry["sha256"]}
RestartForceExitStatus=75
RestartSec=90s
RuntimeMaxSec=180s
AllowedCPUs={DISPATCH_CPU}
CPUAffinity={DISPATCH_CPU}
MemoryMax=1G
MemorySwapMax=0
LimitFSIZE=64M
UMask=0077
PrivateNetwork=yes
ProtectHome=read-only
ProtectSystem=strict
ReadWritePaths={BASE}
NoNewPrivileges=yes
UnsetEnvironment=PYTHONPATH PYTHONHOME
"""
    watch = f"""[Unit]
Description=Watch the epoch 296 verification and publisher build receipts

[Path]
PathChanged={folder / "output/build.json"}
PathChanged={VERIFICATION_DRAIN}
Unit={DISPATCH_UNIT}

[Install]
WantedBy=multi-user.target
"""
    collect = f"""[Unit]
Description=Seal the authenticated epoch 296 publication after a successful exit

[Service]
Type=oneshot
ExecStart=/usr/bin/python3 -sB {script} collect
TimeoutStartSec=180s
AllowedCPUs={DISPATCH_CPU}
CPUAffinity={DISPATCH_CPU}
MemoryMax=1G
MemorySwapMax=0
LimitFSIZE=64M
UMask=0077
PrivateNetwork=yes
ProtectHome=read-only
ProtectSystem=strict
ReadWritePaths={STATE}
NoNewPrivileges=yes
UnsetEnvironment=PYTHONPATH PYTHONHOME
"""
    return {
        DISPATCH_UNIT: dispatch,
        DISPATCH_UNIT.removesuffix(".service") + ".path": watch,
        COLLECT_UNIT: collect,
    }


def main():
    assert __debug__ and os.geteuid() == 0
    os.umask(0o077)
    if sys.argv[1:] == ["collect"]:
        result = collect()
    elif len(sys.argv) == 5 and sys.argv[1] == "render-units":
        result = unit_definitions({"path": sys.argv[2], "sha256": sys.argv[3]}, Path(sys.argv[4]))
    else:
        assert len(sys.argv) == 4 and sys.argv[1] in ("preview", "dispatch")
        result = dispatch({"path": sys.argv[2], "sha256": sys.argv[3]}, preview=sys.argv[1] == "preview")
    print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    try:
        main()
    except RetryLater as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(75)
