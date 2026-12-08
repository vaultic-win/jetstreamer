"""Receipt-triggered private PoH verification of Foundation's epoch 230 checkpoint."""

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


BASE = Path("/var/lib/jetstreamer")
RUNTIME = BASE / "horizon230-99633916-disk-production-v1"
STATE = BASE / "horizon230-99633916-private-verification-v1"
TERMINAL = RUNTIME / "terminal.json"
RECOVERED = RUNTIME / "terminal-manifest-recovery.json"
REJECTION = {
    "path": str(TERMINAL),
    "sha256": "88867f9a0d36065c658f8b1d0de7fca6694cc75594c33123e94c79fe5928a780",
}
DIAGNOSIS = {
    "path": str(RUNTIME / "manifest-revision-diagnosis.json"),
    "sha256": "479aec6229f362c1782947deeaa3d5a1ad6b40275b1ae7e50f25e797839f73a8",
}
PRIOR_COMPARISON = {
    "path": str(BASE / "horizon230-99625903-retained-overlap-prospect-v1/comparison-v2/verified-drain.json"),
    "sha256": "1e1cff2190c0b2bfe0975948f2269c01fa12af2b83197f01516e64b4e674858f",
}
DISPATCH_IMAGE = STATE / "dispatch-manifest-recovery.py"
PLAN = {
    "path": str(BASE / "horizon230-99633916-post-exit-verification-preparation-v1/verify-segment-plan.json"),
    "sha256": "cc3d0f2f5be8b8e3fe922d955721bca31487eaeb2cf8a02b162cc99d8d1eeadd",
}
COMMON = BASE / "horizon212-91635541-private-verification-v1/dispatch.py"
COMMON_SHA = "dd87bca8ef1e9c2e717903b9b4e27c57ab5b887724bca7cb07b61d1869af03b4"
ACTOR = Path(__file__).resolve()
SOURCE = "scripts/horizon_foundation_delivery247_20261124/epoch230_99633916_verify.py"
PRODUCER = "horizon-qualify-230-retained-99633916-disk-v1.service"
WATCHER = "epoch230-retained-99633916-disk-terminal-v1.service"
CONTROLLER = "qa-230-retained-99633916-disk-controller-v1.service"
GUARD = "horizon-230-retained-99633916-disk-protective-v1.service"
TIMER = GUARD.removesuffix(".service") + ".timer"
DISPATCH = "qa-foundation-230-99633916-verification-dispatch-v1.service"
UNIT = "qa-foundation-230-99633916-private-verification-v1.service"
COLLECT = "qa-foundation-230-99633916-verification-collect-v1.service"
INVOCATION = "3774ef6c9dec4343a37029ac01e29af4"
WATCHER_IID = "92c9b52e090248b385a07100a4135e24"
CONTROLLER_IID = "569ec27fbffc476f9f9ff0f99f41e8e6"
BOOTSTRAP, FIRST, LAST = 99_603_083, 99_603_084, 99_633_916
POSITIONS, BLOCKS = 30_833, 28_800
ANCHOR = "235iqRrC5WwEXVMLqihf5ByLH8yAuesYRNTppTMHNp1B"
TERMINAL_HASH = "2YD7KLvR792VeJpkxhcLrjnNFViYkGgT212RYmaE74Fe"
ACCOUNTS_HASH = "8NFJpEqj2JyfjuUj94KheJgL7vHunVEX6KhZezF38p3F"
CPUS = {26, 27}
RAM, EVIDENCE, DISPATCH_RAM = 5 << 30, 64 << 20, 1 << 30
DISPATCH_CPU, TIMEOUT = "63", 750
RESULT_SCHEMA = "foundation-epoch230-99633916-retained-private-verification-completion-v1"
BOOTSTRAP_FIELDS = ("slot", "bank_hash", "accounts_hash", "last_blockhash", "capitalization",
                    "transaction_count", "tick_height", "slot_complete")


def load_helpers():
    meta = COMMON.lstat()
    assert COMMON.resolve() == COMMON and meta.st_uid == 0 and not meta.st_mode & 0o222
    assert hashlib.sha256(COMMON.read_bytes()).hexdigest() == COMMON_SHA
    return runpy.run_path(str(COMMON))


def ready_plan(helper):
    bound, ref, ident = (helper[k] for k in ("bound", "reference", "ident"))
    plan = bound(PLAN)
    assert plan["schema"] == "foundation-epoch230-99633916-post-exit-poh-plan-v1" and plan["epoch"] == 230
    assert plan["terminal_receipt"] == str(TERMINAL)
    assert plan["verification_admitted"] is plan["publication_authorized"] is False
    assert (plan["first_slot"], plan["last_slot"], plan["positions"], plan["blocks"]) == (FIRST, LAST, POSITIONS, BLOCKS)
    assert plan["proposed_fit"] == {"cpus": sorted(CPUS), "memory_bytes": RAM}
    assert plan["minimum_thread_stack_bytes"] == 67_108_864
    assert (plan["terminal_accounts_hash"], plan["terminal_blockhash"]) == (ACCOUNTS_HASH, TERMINAL_HASH)
    assert plan["argv"] == [plan["reader"]["path"], plan["archive"], "--full", "--threads", "2", "--anchor",
                            str(BOOTSTRAP), ANCHOR, "--expected-terminal", str(LAST), TERMINAL_HASH]
    launch = bound(plan["producer"])
    assert (launch["unit"], launch["invocation_id"], launch["terminal_slot"]) == (PRODUCER, INVOCATION, LAST)
    assert launch["canonical_epoch_publication_authorized"] is launch["remote_mutations"] is False
    profile = bound(launch["profile"])
    assert f'--horizon-output={plan["archive"]}' in profile["argv"] and f"--qualification-end-slot={LAST}" in profile["argv"]
    watcher = bound(plan["watcher"])
    assert watcher["unit"] == WATCHER and watcher["watcher"]["InvocationID"] == WATCHER_IID
    assert watcher["registration"] == plan["producer"] and watcher["publication_authorized"] is False
    guard = bound(launch["guard_plan"])
    assert (guard["unit"], guard["invocation_id"]) == (PRODUCER, INVOCATION)
    sample = bound(launch["active_guard"], sealed=False)
    assert sample["producer_invocation_id"] == INVOCATION and sample["plan_sha256"] == launch["guard_plan"]["sha256"]
    assert sample["trip_reason"] is None and sample["workers"]
    assert plan["source_scope"] == profile["source_readback"]
    scope = bound(plan["source_scope"])
    assert {key: scope["source"][key] for key in ("path", "sha256")} == plan["source"]
    assert Path(plan["source"]["path"]).stat().st_size == scope["source"]["bytes"]
    assert scope["publication_authorized"] is scope["replay_admitted"] is False
    source = bound(plan["source"], sealed=False)
    assert (source["first_slot"], source["last_slot"], source["positions"], source["blocks"]) == (FIRST, LAST, POSITIONS, BLOCKS)
    assert (scope["terminal_accounts_hash"], scope["terminal_blockhash"]) == (ACCOUNTS_HASH, TERMINAL_HASH)

    previous = bound(plan["predecessor_verified"])
    complete = bound(previous["completion"])
    assert previous["publication_authorized"] is complete["publication_authorized"] is False
    assert previous["pid1_success_cursor"] and complete["full_poh_verified"] is complete["verified"] is True
    assert complete["manifest"] == plan["anchor"] and complete["archive"] == plan["predecessor"]
    archive = Path(plan["predecessor"]["path"])
    assert archive.resolve() == archive and ident(archive.lstat()) == plan["predecessor"]["identity"]
    assert ref(plan["anchor"]["path"], sealed=False) == plan["anchor"]
    anchor = bound(plan["anchor"], sealed=False)["bootstrap"]
    assert (anchor["slot"], anchor["last_blockhash"], anchor["slot_complete"]) == (BOOTSTRAP, ANCHOR, True)
    bank = bound(source["bootstrap_bank"])
    witness = bound(bank["native_witness"])
    assert bank["schema"] == "foundation-epoch230-99603083-successor-verified-bank-v1"
    assert bank["reader_drained"] is True and bank["replay_admitted"] is bank["publication_authorized"] is False
    assert bank["custody"] == launch["bootstrap_custody"]
    custody = bound(bank["custody"])
    assert custody["bootstrap_slot"] == BOOTSTRAP
    assert custody["whole_file_sha256_verified_by_restore"] is custody["copy_drained"] is True
    assert bank["matched"] == {field: anchor[field] for field in ("slot", "bank_hash", "capitalization", "tick_height", "transaction_count")}
    assert all(witness[key] == value for key, value in bank["matched"].items())
    assert witness["schema"] == "jetstreamer-private-v1620-snapshot-hard-fork-metadata-v1"
    assert (witness["snapshot"], witness["snapshot_sha256"], witness["snapshot_bytes"]) == tuple(
        custody["input"][key] for key in ("path", "sha256", "bytes")
    )
    assert witness["publication_authorized"] is witness["replay_authorized"] is False
    return plan, launch, profile, anchor


def qualify_reader(helper, plan, require_installed):
    bound, git, ref = (helper[k] for k in ("bound", "git", "reference"))
    build = bound(plan["reader_build"])
    assert plan["reader"] == build["artifacts"]["verify_archive"] == ref(plan["reader"]["path"])
    assert len(build["compiled_sources"]) == 77
    tip = git("rev-parse", "origin/account-updates").decode().strip()
    for path, digest in build["compiled_sources"].items():
        assert hashlib.sha256(git("show", f"{tip}:{path}")).hexdigest() == digest, path
    git("diff", "--exit-code", build["revision"], tip, "--", "Cargo.toml", "Cargo.lock", ".cargo",
        "jetstreamer-horizon/Cargo.toml", "jetstreamer-firehose/Cargo.toml", "jetstreamer-plugin/Cargo.toml",
        "jetstreamer-utils/Cargo.toml")
    if require_installed:
        assert hashlib.sha256(git("show", f"{tip}:{SOURCE}")).hexdigest() == ref(ACTOR)["sha256"]
    return dict(tip=tip, reader=plan["reader"], compiled_paths=77)


def check_terminal_identity(plan, terminal):
    assert terminal["schema"] == "foundation-epoch230-hourly-terminal-v1" and terminal["epoch"] == 230
    assert (terminal["unit"], terminal["invocation_id"], terminal["launch"]) == (PRODUCER, INVOCATION, plan["producer"])
    assert terminal["publication_authorized"] is False
    assert (terminal["bootstrap_slot"], terminal["first_slot"], terminal["first_recorded_slot"], terminal["last_slot"],
            terminal["recorded_positions"]) == (BOOTSTRAP, FIRST, FIRST, LAST, POSITIONS)


def check_terminal(plan, terminal, anchor):
    check_terminal_identity(plan, terminal)
    assert terminal["state"] == "checkpoint-verified" and terminal["failure"] is None
    assert terminal["producer_drained"] is terminal["guard_drained"] is True
    row = terminal["producer"]
    assert (row["Id"], row["InvocationID"], row["Result"], row["ExecMainStatus"]) == (PRODUCER, INVOCATION, "success", "0")
    data = terminal["private_output"]
    assert data["native_manifest_complete_verified"] is True and data["independent_full_poh_verified"] is False
    assert all(data["bootstrap_checkpoint"][field] == anchor[field] for field in BOOTSTRAP_FIELDS)
    end = data["terminal_checkpoint"]
    assert (end["slot"], end["accounts_hash"], end["last_blockhash"], end["slot_complete"]) == (
        LAST, ACCOUNTS_HASH, TERMINAL_HASH, True,
    )
    assert data["archive"]["path"] == plan["archive"]
    assert data["manifest"]["path"] == plan["archive"] + ".segment.json"
    for artifact in (data["archive"], data["manifest"]):
        assert re.fullmatch("[0-9a-f]{64}", artifact["sha256"])
    return data


def check_manifest(manifest, data, profile):
    assert (manifest["epoch"], manifest["output_slot_start"], manifest["output_slot_count"]) == (230, FIRST, POSITIONS)
    assert manifest["bootstrap"] == data["bootstrap_checkpoint"] and manifest["terminal"] == data["terminal_checkpoint"]
    assert manifest["archive_sha256"] == data["archive"]["sha256"]
    assert manifest["worker_executable_sha256"] == profile["worker"]["sha256"]
    if data["manifest"]["sha256"] == "ab5e44f77b084ade24350cf13df066734c1948d1b51cb857c03aeaa670366a4a":
        runtime = manifest["runtime"]
        assert runtime["runtime_revision"] == "77bdb45d4af61fc687161ec06cc0178ff79726d5"
        assert runtime["generation_profile"] == (
            "jetstreamer-node/0.9.0/old-faithful-to-horizon-v2@afbb84baaf053dfd77fc5b54ac9cc7cf34fd8eec"
        )


def validate_recovery(terminal, original, diagnosis):
    assert terminal["supersedes_terminal"] == REJECTION and terminal["manifest_revision_diagnosis"] == DIAGNOSIS
    assert original["state"] == "failed-needs-repair" and original["private_output"] is None
    assert original["failure"] == "hourly replay manifest does not bind the recorded extent, bootstrap, worker and checkpoint"
    assert diagnosis["schema"] == "foundation-epoch230-99633916-manifest-revision-diagnosis-v1"
    assert diagnosis["terminal"] == REJECTION and diagnosis["publication_authorized"] is False
    assert diagnosis["pinned_upstream_runtime_revision"] == "77bdb45d4af61fc687161ec06cc0178ff79726d5"
    assert diagnosis["collector_expected_checkout_revision"] == "afbb84baaf053dfd77fc5b54ac9cc7cf34fd8eec"
    fields = ("schema", "epoch", "unit", "invocation_id", "launch", "pid1_exit", "producer", "producer_pid",
              "boot_id", "bootstrap_slot", "first_slot", "first_recorded_slot", "last_slot", "recorded_positions",
              "producer_drained", "guard_drained", "publication_authorized")
    assert all(original[key] == terminal[key] for key in fields)
    private = terminal["private_output"]
    assert private["archive"]["sha256"] == "69e46868db071dd6d0371920d3ebf85da30b425e686a052a9b24b6c9a267f029"
    assert private["archive"]["identity"]["bytes"] == 9_943_667_064
    assert private["manifest"]["sha256"] == "ab5e44f77b084ade24350cf13df066734c1948d1b51cb857c03aeaa670366a4a"


def selected_terminal(helper, reference, terminal, plan=None):
    bound = helper["bound"]
    if reference["path"] == str(TERMINAL):
        assert terminal.get("supersedes_terminal") is terminal.get("manifest_revision_diagnosis") is None
        return
    assert reference["path"] == str(RECOVERED)
    validate_recovery(terminal, bound(REJECTION), bound(DIAGNOSIS))
    plan = plan if plan is not None else bound(PLAN)
    prior = bound(PRIOR_COMPARISON)
    assert prior["pid1_success_cursor"] and prior["publication_authorized"] is False
    report = bound(prior["completion"])
    verified = bound(plan["predecessor_verified"])
    assert report["schema"] == "foundation-epoch230-99625903-private-overlap-v1"
    assert report["successor"] == bound(verified["completion"])["terminal"] and report["successor_verification"] == verified["completion"]
    assert report["publication_authorized"] is False and (report["positions"], report["blocks"]) == (15_351, 14_200)


def closed_inputs(helper, plan, profile, anchor, terminal_ref):
    bound, props, run, ref, ident = (helper[k] for k in ("bound", "props", "run", "reference", "ident"))
    terminal = bound(terminal_ref)
    selected_terminal(helper, terminal_ref, terminal, plan)
    data = check_terminal(plan, terminal, anchor)
    captured = bound(terminal["pid1_exit"])
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip().replace("-", "")
    assert captured["boot_id"] == terminal["boot_id"] == boot
    assert captured["launch"] == terminal["launch"] and captured["properties"] == terminal["producer"]
    assert captured["producer_invocation"] == INVOCATION and captured["producer_pid"] == terminal["producer_pid"]
    for unit in (PRODUCER, WATCHER, CONTROLLER):
        if props(unit, "ActiveState")["ActiveState"] in ("active", "activating", "deactivating"):
            raise helper["RetryFit"](f"{unit} still owns its cgroup")
        helper["drained"](unit)
    success = {unit: helper["clean_success"](unit, iid, boot) for unit, iid in (
        (PRODUCER, INVOCATION), (WATCHER, WATCHER_IID), (CONTROLLER, CONTROLLER_IID),
    )}
    assert terminal["timer"]["Id"] == TIMER
    timer = {"ActiveState": "inactive", "Job": "", "InvocationID": ""}
    assert props(TIMER, ",".join(timer)) == {key: terminal["timer"][key] for key in timer} == timer
    guard = terminal["guard"]
    assert guard["Id"] == GUARD and guard["ActiveState"] in ("inactive", "failed")
    keys = helper["EMPTY"].keys() | {"InvocationID", "Result", "ExecMainStatus"}
    assert all(guard[key] == helper["EMPTY"][key] for key in helper["EMPTY"] if key != "ActiveState")
    helper["drained"](GUARD, {key: guard[key] for key in keys})
    if guard["ActiveState"] == "failed":
        assert (guard["Result"], guard["ExecMainStatus"]) == ("exit-code", "1")
        row = json.loads(run("journalctl", "-b", "-n", "1", "--no-pager", "-o", "json", f"_SYSTEMD_UNIT={GUARD}",
                             f"_SYSTEMD_INVOCATION_ID={guard['InvocationID']}",
                             "--grep=^guarded producer disappeared without a stop intent$"))
        assert row["_BOOT_ID"] == boot
        assert 0 < int(terminal["producer"]["ExecMainExitTimestampMonotonic"]) < int(guard["ExecMainStartTimestampMonotonic"])
        assert int(guard["ExecMainStartTimestampMonotonic"]) <= int(row["__MONOTONIC_TIMESTAMP"]) <= int(guard["ExecMainExitTimestampMonotonic"])
    assert not (RUNTIME / "guard-receipts/stop-completion.json").exists()
    for field in ("archive", "manifest"):
        artifact = data[field]
        path = Path(artifact["path"])
        info = path.lstat()
        assert path.resolve() == path and stat.S_ISREG(info.st_mode) and info.st_nlink == 1
        assert info.st_uid == 1000 and stat.S_IMODE(info.st_mode) == 0o600 and ident(info) == artifact["identity"]
    assert not Path(plan["archive"]).with_suffix(".jet.sha256").exists()
    manifest = {key: data["manifest"][key] for key in ("path", "sha256")}
    check_manifest(bound(manifest, sealed=False), data, profile)
    assert ref(terminal_ref["path"]) == terminal_ref
    return dict(terminal=terminal_ref, archive=data["archive"], manifest=data["manifest"], pid1_success=success, boot=boot)


def take_census(helper):
    cadence, fields = helper["CADENCE"], helper["CADENCE_FIELDS"]
    manager = helper["props"](cadence, fields)
    if (manager["ActiveState"], manager["Job"], manager["Result"]) != ("inactive", "", "success"):
        raise helper["RetryFit"]("standing cadence is closing")
    if helper["time_to_cadence"]() <= TIMEOUT + 90:
        raise helper["RetryFit"]("bounded verifier needs a full window before the next standing sample")
    install, release_ref, release = helper["live_release"](manager)
    folder = BASE / f"horizon262-foundation-roster-230-99633916-verify-{time.time_ns()}"
    proc = subprocess.run([release["roster"]["path"], str(folder), "--active-census"],
                          capture_output=True, text=True, timeout=75)
    if proc.returncode and any(gate in proc.stderr for gate in ("Foundation cadence lock is busy", "stale/future evidence")):
        raise helper["RetryFit"](proc.stderr.strip())
    proc.check_returncode()
    census = helper["reference"](folder / "roster.json")
    assert json.loads(proc.stdout) == census
    return cadence, fields, manager, install, release_ref, census


def decide_fit(helper, closed, dispatch_ref, snapshot):
    props, ref = helper["props"], helper["reference"]
    cadence, fields, manager, install, release, census = snapshot
    if props(cadence, fields) != manager or helper["time_to_cadence"]() <= TIMEOUT + 40:
        raise helper["RetryFit"]("standing custody changed after the native census")
    assert ref(install["path"]) == install and ref(release["path"]) == release
    roster = helper["bound"](census)
    shared = helper["support_tools"]()
    try:
        owners, guards, support, extra_disk, extra_ram = shared["live_scope"](
            roster, {DISPATCH: (Path(dispatch_ref["path"]), "owner", 0)})
        assert {PRODUCER, WATCHER, GUARD, CONTROLLER, UNIT}.isdisjoint(owners.keys() | guards)
        siblings = CPUS | {cpu + 64 for cpu in CPUS}
        for cpu in CPUS:
            topology = Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list")
            assert shared["cpus"](topology.read_text()) == {cpu, cpu + 64}
        for unit, owner in owners.items():
            mask = shared["cpus"](owner["AllowedCPUs"])
            assert mask and not mask & siblings, unit
        for unit in guards:
            assert not shared["cpus"](props(unit, "AllowedCPUs")["AllowedCPUs"]) & siblings, unit
        for task in Path("/proc").glob("[0-9]*/task/[0-9]*"):
            try:
                mask = os.sched_getaffinity(int(task.name))
                assert len(mask) == os.cpu_count() or not mask & siblings or not (task / "cmdline").read_bytes(), task
            except (FileNotFoundError, ProcessLookupError):
                continue
        cap = roster["capacity"]
        assert cap["fits"] and cap["protected_226_suffix_state"] == "verified-closed"
        assert STATE.stat().st_dev == closed["archive"]["identity"]["device"] == roster["filesystem_device"]
        info = os.statvfs(STATE)
        available = next(int(line.split()[1]) << 10 for line in Path("/proc/meminfo").read_text().splitlines()
                         if line.startswith("MemAvailable:"))
        margins = {
            "disk": min(info.f_bavail * info.f_frsize, cap["available_disk_bytes"]) - cap["required_disk_bytes"] - extra_disk - EVIDENCE,
            "hard_ram": cap["host_total_memory_bytes"] - cap["required_hard_memory_bytes"] - extra_ram - RAM,
            "live_ram": min(available, cap["available_memory_bytes"]) - cap["required_remaining_memory_bytes"] - extra_ram - RAM,
        }
        assert min(margins.values()) >= 0, margins
        shared["assert_same_running"](owners, roster)
    except (AssertionError, KeyError) as error:
        raise helper["RetryFit"](f"fresh native fit rejected: {error!r}") from error
    return dict(census=census, release=release, owners=owners, support=support, margins=margins,
                cpus=sorted(CPUS), memory_bytes=RAM, evidence_bytes=EVIDENCE, runtime_seconds=TIMEOUT)


def dispatch(helper, plan, profile, anchor):
    owner = helper["verify_owner"](DISPATCH, DISPATCH_CPU, DISPATCH_RAM)
    ref, bound, publish, props = (helper[k] for k in ("reference", "bound", "publish", "props"))
    if not TERMINAL.is_file():
        return {"waiting": "terminal receipt pending"}
    terminal_ref = ref(RECOVERED if RECOVERED.is_file() else TERMINAL)
    terminal = bound(terminal_ref)
    check_terminal_identity(plan, terminal)
    if terminal["state"] == "failed-needs-repair":
        assert terminal["private_output"] is None and terminal["failure"]
        return publish(STATE / "replay-failed.json", dict(terminal=terminal_ref, publication_authorized=False))
    if (STATE / "completion.json").is_file():
        return collect(helper)
    closed = closed_inputs(helper, plan, profile, anchor, terminal_ref)
    reader = qualify_reader(helper, plan, require_installed=True)
    dispatch_ref = publish(STATE / f"dispatch-{owner['InvocationID']}.json", dict(owner=owner, publication_authorized=False))
    # Native census acquires the shared lock itself. Revalidate its evidence under the lock before admission.
    snapshot = take_census(helper)
    with helper["cycle_lock"]():
        assert not (STATE / "admission.json").exists(), "existing admission requires exact reconciliation"
        helper["drained"](UNIT)
        fit = decide_fit(helper, closed, dispatch_ref, snapshot)
        assert ref(closed["terminal"]["path"]) == closed["terminal"]
        admission = publish(STATE / "admission.json", dict(plan=PLAN, actor=ref(ACTOR), closure=closed,
                            reader=reader, fit=fit, publication_authorized=False))
        settings = ("AllowedCPUs=26-27", "CPUAffinity=26-27", "MemoryMax=5G", "MemorySwapMax=0", "TasksMax=64",
            f"RuntimeMaxSec={TIMEOUT}", f"OnSuccess={COLLECT}", "ProtectSystem=strict", "ProtectHome=read-only",
            "PrivateNetwork=yes", "NoNewPrivileges=yes", "UMask=0077", "OOMPolicy=kill", "Restart=no",
            "KillMode=control-group", "LimitFSIZE=24M", f"ReadWritePaths={STATE}",
            "CapabilityBoundingSet=CAP_DAC_OVERRIDE", "AmbientCapabilities=CAP_DAC_OVERRIDE")
        helper["run"]("systemd-run", "--quiet", "--service-type=exec", f"--unit={UNIT}",
                      *("--property=" + flag for flag in settings), "--", "/usr/bin/python3", "-IB", str(ACTOR),
                      "verify", admission["sha256"], timeout=20)
        for _ in range(80):
            if (STATE / "launch.json").exists():
                return ref(STATE / "launch.json")
            if props(UNIT, "ActiveState")["ActiveState"] in ("inactive", "failed"):
                break
            time.sleep(0.25)
        raise AssertionError("verifier did not bind its exact PID 1 invocation")


def check_transcript(helper, text):
    helper["verify_transcript"](text, dict(positions=POSITIONS, blocks=BLOCKS, skipped_slots=POSITIONS - BLOCKS,
                                         last_slot=LAST, terminal_blockhash=TERMINAL_HASH))


def verify(helper, plan, digest):
    ref, bound, publish, ident = (helper[k] for k in ("reference", "bound", "publish", "ident"))
    owner = helper["verify_owner"](UNIT, "26-27", RAM)
    assert os.sched_getaffinity(0) == CPUS
    admission_ref = {"path": str(STATE / "admission.json"), "sha256": digest}
    admission = bound(admission_ref)
    assert admission["plan"] == PLAN and admission["actor"] == ref(ACTOR)
    assert admission["publication_authorized"] is False and min(admission["fit"]["margins"].values()) >= 0
    assert ref(plan["reader"]["path"]) == plan["reader"] == admission["reader"]["reader"]
    closure = admission["closure"]
    assert ref(closure["terminal"]["path"]) == closure["terminal"]
    selected_terminal(helper, closure["terminal"], bound(closure["terminal"]), plan)
    manifest = Path(closure["manifest"]["path"])
    manifest_ref = {key: closure["manifest"][key] for key in ("path", "sha256")}
    assert ident(manifest.lstat()) == closure["manifest"]["identity"] and ref(manifest, sealed=False) == manifest_ref
    launch = publish(STATE / "launch.json", dict(admission=admission_ref, owner=owner, publication_authorized=False))
    path = Path(closure["archive"]["path"])
    assert str(path) == plan["archive"]
    stdout, stderr = STATE / "full.stdout", STATE / "full.stderr"
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC), "rb") as stream:
        stamp = ident(os.fstat(stream.fileno()))
        assert stamp == closure["archive"]["identity"] == ident(path.lstat())
        assert hashlib.file_digest(stream, "sha256").hexdigest() == closure["archive"]["sha256"]
        with stdout.open("xb") as out, stderr.open("xb") as err:
            subprocess.run(plan["argv"], stdout=out, stderr=err, check=True, timeout=TIMEOUT - 40,
                           env={"PATH": "/usr/bin:/bin", "RUST_MIN_STACK": str(plan["minimum_thread_stack_bytes"]),
                                "RAYON_NUM_THREADS": "2", "MALLOC_ARENA_MAX": "2"})
            for handle in (out, err):
                handle.flush()
                os.fsync(handle.fileno())
                os.fchmod(handle.fileno(), 0o400)
        check_transcript(helper, stdout.read_text())
        assert stamp == ident(os.fstat(stream.fileno())) == ident(path.lstat())
    assert ident(manifest.lstat()) == closure["manifest"]["identity"] and ref(manifest, sealed=False) == manifest_ref
    assert ref(closure["terminal"]["path"]) == closure["terminal"]
    return publish(STATE / "completion.json", dict(
        schema=RESULT_SCHEMA, epoch=230, launch=launch, preparation=PLAN, verifier=plan["reader"],
        terminal=closure["terminal"], archive=closure["archive"], manifest=closure["manifest"],
        stdout=ref(stdout), stderr=ref(stderr), producer_invocation=INVOCATION, verifier_invocation=owner["InvocationID"],
        positions=POSITIONS, blocks=BLOCKS, verified=True, full_poh_verified=True, publication_authorized=False,
    ))


def collect(helper):
    ref, bound, publish = (helper[k] for k in ("reference", "bound", "publish"))
    helper["drained"](UNIT)
    launch, completion = ref(STATE / "launch.json"), ref(STATE / "completion.json")
    result, actor = bound(completion), bound(launch)
    admission = bound(actor["admission"])
    assert admission["plan"] == PLAN and result["launch"] == launch and result["verifier_invocation"] == actor["owner"]["InvocationID"]
    closure = admission["closure"]
    assert result["schema"] == RESULT_SCHEMA and result["epoch"] == 230
    assert ref(closure["terminal"]["path"]) == closure["terminal"]
    selected_terminal(helper, closure["terminal"], bound(closure["terminal"]))
    assert all(result[key] == closure[key] for key in ("terminal", "archive", "manifest"))
    assert result["producer_invocation"] == INVOCATION and (result["positions"], result["blocks"]) == (POSITIONS, BLOCKS)
    assert result["full_poh_verified"] is result["verified"] is True and result["publication_authorized"] is False
    for key in ("stdout", "stderr"):
        assert ref(result[key]["path"]) == result[key]
    cursor = helper["clean_success"](UNIT, actor["owner"]["InvocationID"], closure["boot"])
    return publish(STATE / "verified-drain.json", dict(launch=launch, completion=completion,
                   producer_terminal=closure["terminal"], pid1_success_cursor=cursor,
                   full_poh_verified=True, publication_authorized=False))


def qualify_live(helper, plan, launch):
    props = helper["props"]
    producer = props(PRODUCER, helper["OWNER"])
    watcher = props(WATCHER, helper["OWNER"])
    timer = props(TIMER, "ActiveState,InvocationID,Unit")
    assert (producer["ActiveState"], producer["InvocationID"], producer["MainPID"]) == ("active", INVOCATION, str(launch["main_pid"]))
    assert watcher == helper["bound"](plan["watcher"])["watcher"]
    assert timer["ActiveState"] == "active" and timer["InvocationID"] and timer["Unit"] == GUARD
    latest = max((RUNTIME / "guard-receipts").glob("sample-*.json"), key=lambda path: path.stat().st_mtime_ns)
    guard_ref = helper["reference"](latest, sealed=False)
    guard = helper["bound"](guard_ref, sealed=False)
    assert guard["producer_invocation_id"] == INVOCATION and guard["plan_sha256"] == launch["guard_plan"]["sha256"]
    assert guard["trip_reason"] is None and guard["workers"] and 0 <= time.time() - guard["recorded_unix_seconds"] <= 35
    return dict(plan=PLAN, reader=qualify_reader(helper, plan, require_installed=False), producer=producer,
                watcher=watcher, timer=timer, active_guard=guard_ref, terminal_present=TERMINAL.is_file(),
                verification_admitted=False, publication_authorized=False)


def main():
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    helper = load_helpers()
    plan, launch, profile, anchor = ready_plan(helper)
    try:
        match sys.argv[1:]:
            case ["qualify"]:
                result = qualify_live(helper, plan, launch)
            case ["dispatch"]:
                assert ACTOR == DISPATCH_IMAGE
                result = dispatch(helper, plan, profile, anchor)
            case ["verify", digest]:
                assert ACTOR == DISPATCH_IMAGE
                result = verify(helper, plan, digest)
            case ["collect"]:
                assert ACTOR in (STATE / "dispatch.py", STATE / "collect-manifest-recovery.py")
                result = collect(helper)
            case _:
                raise AssertionError("unknown epoch 230 verification action")
    except helper["RetryFit"] as error:
        print(json.dumps(dict(waiting=str(error), publication_authorized=False)), flush=True)
        raise SystemExit(75) from None
    print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
