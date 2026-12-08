"""Verify the closed Foundation epoch 266 window and then compare its retained prefix."""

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
RUNTIME = BASE / "horizon266-window-115063170-115114663-retained-runtime-v1"
TERMINAL = RUNTIME / "terminal.json"
STATE = BASE / "horizon266-through-115114663-full-poh-v1"
PLAN = {"path": str(BASE / "horizon266-115114663-post-exit-verification-preparation-v1/verify-segment-plan.json"),
        "sha256": "a294cd9b97b1eed258fda5b86c74c5a7cf838404aaf7b21a63ebbbf5638669fa"}
COMMON = BASE / "horizon212-91635541-private-verification-v1/dispatch.py"
COMMON_SHA = "dd87bca8ef1e9c2e717903b9b4e27c57ab5b887724bca7cb07b61d1869af03b4"
COMPARE = {"path": str(BASE / "horizon229-98977566-private-overlap-build-v1/verified-drain.json"),
           "sha256": "f0025d76d64ea43cf51b674764e400ccd7834afc33e6b7d90fef8095305d38bc"}
SOURCE = "scripts/horizon_foundation_delivery247_20261124/epoch266_115114663_verify.py"
ACTOR = Path(__file__).resolve()
ACTOR_PATH = STATE / "dispatch-worker-result-ready-v3.py"
TOKEN_CONTROLLER = "qa-229-hourly-98977565-token-trial-controller-v1.service"
TOKEN_CONTROLLER_LAUNCH = BASE / "horizon229-98977565-token-trial-fleet-v1/controller-launch.json"
CLOSED_CHECKPOINT_PEERS = (
    ("qa-foundation-212-91635541-verification-dispatch-v1.service",
     "qa-foundation-212-91635541-private-verification-v1.service",
     BASE / "horizon212-91635541-private-verification-v1"),
    ("checkpoint-foundation-227-98241655-private-verification.service",
     "qa-foundation-227-98241655-private-verification-v1.service",
     BASE / "horizon227-98241655-private-verification-v1"),
    ("qa-foundation-230-99633916-verification-dispatch-v1.service",
     "qa-foundation-230-99633916-private-verification-v1.service",
     BASE / "horizon230-99633916-private-verification-v1"),
    ("qa-foundation-230-99633916-overlap-dispatch-v1.service",
     "qa-foundation-230-99633916-private-overlap-v1.service",
     BASE / "horizon230-99633916-private-overlap-v1"),
)
PRODUCER = "horizon-qualify-checkpoint-continuation-266-window-115114663-retained-v1.service"
WATCHER = "epoch266-window-115114663-retained-terminal-v1.service"
GUARD = "horizon-266-window-115114663-retained-protective-v1.service"
TIMER = GUARD.removesuffix(".service") + ".timer"
DISPATCH = "qa-foundation-266-115114663-verification-dispatch-v1.service"
COLLECT = "qa-foundation-266-115114663-verification-collect-v1@{}.service"
INVOCATION = "0bd03d9550244a2db1b4801976405983"
WATCHER_IID = "d1221c30068a4f11ba4656d133d24107"
BOOTSTRAP, FIRST, OVERLAP_LAST, LAST = 115_063_169, 115_063_170, 115_107_409, 115_114_663
POSITIONS, BLOCKS, OVERLAP_POSITIONS = 51_494, 45_400, 44_240
ANCHOR_HASH = "7i9mkA1yZ4HgjUW3u6N146R1idp7pEztNkicJsoFPHQ8"
TERMINAL_HASH = "7Wdon3qSjz7Ln6WHTY6s1hpLYqShdAGeYtiHoTMrhTkm"
ACCOUNTS_HASH = "FMwq43eoQ74Ypx6fnMvjiR5cafxeiQWU2pzZgtEsNMPd"
CPUS = {32, 33, 34, 35}
CPU_MASK, DISPATCH_CPU = "32-35", "14"
DISPATCH_RAM, EVIDENCE = 1 << 30, 64 << 20
ROUTES = {
    "poh": ("foundation-266-through-115114663-full-poh-v1.service", 8 << 30, 900),
    "overlap": ("qa-foundation-266-115114663-private-overlap-v1.service", 24 << 30, 3600),
}


def helpers():
    meta = COMMON.lstat()
    assert COMMON.resolve() == COMMON and meta.st_uid == 0 and not meta.st_mode & 0o222
    assert hashlib.sha256(COMMON.read_bytes()).hexdigest() == COMMON_SHA
    return runpy.run_path(str(COMMON))


def ready_plan(helper):
    bound, ident = (helper[k] for k in ("bound", "ident"))
    plan = bound(PLAN)
    assert plan["schema"] == "foundation-epoch266-115114663-post-exit-poh-plan-v1" and plan["epoch"] == 266
    assert plan["publication_authorized"] is plan["verification_admitted"] is False
    assert plan["terminal_receipt"] == str(TERMINAL)
    assert (plan["first_slot"], plan["last_slot"], plan["positions"], plan["blocks"]) == (FIRST, LAST, POSITIONS, BLOCKS)
    assert plan["proposed_fit"] == {"cpus": sorted(CPUS), "memory_bytes": ROUTES["poh"][1]}
    assert plan["minimum_thread_stack_bytes"] == 67_108_864
    assert (plan["terminal_accounts_hash"], plan["terminal_blockhash"]) == (ACCOUNTS_HASH, TERMINAL_HASH)
    assert plan["argv"] == [plan["reader"]["path"], plan["archive"], "--full", "--threads", "4", "--anchor",
                            str(BOOTSTRAP), ANCHOR_HASH, "--expected-terminal", str(LAST), TERMINAL_HASH]
    source, launch, watcher = (bound(plan[key]) for key in ("source", "producer", "watcher"))
    assert (launch["unit"], launch["invocation_id"], launch["profile"]) == (PRODUCER, INVOCATION, plan["source_scope"])
    assert launch["canonical_epoch_publication_authorized"] is launch["remote_mutations"] is False
    assert (watcher["owner"]["Id"], watcher["owner"]["InvocationID"], watcher["registration"]) == (WATCHER, WATCHER_IID, plan["producer"])
    assert watcher["publication_authorized"] is False
    profile = bound(launch["profile"])
    assert (profile["first_slot"], profile["last_slot"], profile["run_root"]) == (FIRST, LAST, launch["run_root"])
    assert profile["publication_authorized"] is False and profile["worker"] == launch["worker"]
    guard = bound(launch["guard_plan"])
    sample = bound(launch["active_guard"], sealed=False)
    assert (guard["unit"], guard["invocation_id"]) == (PRODUCER, INVOCATION)
    assert sample["producer_invocation_id"] == INVOCATION and sample["plan_sha256"] == launch["guard_plan"]["sha256"]
    assert sample["trip_reason"] is None and sample["guard_sha256"] == profile["guard"]["sha256"]
    assert (source["first_slot"], source["last_slot"], source["positions"], source["expected_poh_blocks"]) == (FIRST, LAST, POSITIONS, BLOCKS)
    assert (source["terminal_accounts_hash"], source["finalized_terminal_blockhash"]) == (ACCOUNTS_HASH, TERMINAL_HASH)
    assert source["previous_archive"] == plan["predecessor"] and source["previous_verification"] == plan["predecessor_verified"]
    prior = bound(plan["predecessor_verified"])
    assert prior["publication_authorized"] is False and prior["archive"] == plan["predecessor"]
    assert (prior["first_slot"], prior["last_slot"], prior["positions"], prior["poh_blocks"]) == (FIRST, OVERLAP_LAST, OVERLAP_POSITIONS, 39_100)
    predecessor = Path(prior["archive"]["path"])
    assert predecessor.resolve() == predecessor and ident(predecessor.lstat()) == prior["archive"]["identity"]
    assert prior["native_terminal"] == source["previous_native_terminal"]
    anchor = bound(plan["anchor"])["terminal"]
    assert (anchor["slot"], anchor["last_blockhash"], anchor["slot_complete"]) == (BOOTSTRAP, ANCHOR_HASH, True)
    bound(source["previous_strict_overlap"])
    assert len(source["full_intermediate_checkpoints"]) == 7
    assert source["full_intermediate_checkpoints"][-1] == source["full_intermediate_checkpoint"]
    assert bound(prior["native_terminal"])["terminal_checkpoint"] == source["full_intermediate_checkpoint"]
    return plan, source, launch, anchor


def qualify_images(helper, plan, phase, check_install=False):
    git, bound, ref = (helper[k] for k in ("git", "bound", "reference"))
    tip = git("rev-parse", "origin/account-updates").decode().strip()
    if check_install:
        assert hashlib.sha256(git("show", f"{tip}:{SOURCE}")).hexdigest() == ref(ACTOR)["sha256"]
    if phase == "overlap":
        drained = bound(COMPARE)
        build = bound(drained["build"])
        assert drained["pid1_success_cursor"] and drained["invocation_id"] == build["invocation_id"]
        assert drained["publication_authorized"] is build["publication_authorized"] is False
        binary = drained["artifact"]
        assert binary == build["artifacts"]["horizon266-overlap-compare"] == ref(binary["path"])
        revision = build["revision"]
        git("merge-base", "--is-ancestor", revision, tip)
        assert len(build["compiled_sources"]) == 28
        for path, expected in build["compiled_sources"].items():
            assert hashlib.sha256(git("show", f"{revision}:{path}")).hexdigest() == expected, path
        return dict(image=binary, revision=revision, build=drained["build"], verified_drain=COMPARE)
    build = bound(plan["reader_build"])
    assert plan["reader"] == build["artifacts"]["verify_archive"] == ref(plan["reader"]["path"])
    assert len(build["compiled_sources"]) == 77
    for path, expected in build["compiled_sources"].items():
        assert hashlib.sha256(git("show", f"{tip}:{path}")).hexdigest() == expected, path
    git("diff", "--exit-code", build["revision"], tip, "--", "Cargo.toml", "Cargo.lock", ".cargo",
        "jetstreamer-horizon/Cargo.toml", "jetstreamer-firehose/Cargo.toml", "jetstreamer-plugin/Cargo.toml",
        "jetstreamer-utils/Cargo.toml")
    return dict(image=plan["reader"], revision=tip, build=plan["reader_build"])


def check_terminal(plan, source, launch, anchor, drain, native):
    assert drain["schema"] == "foundation-epoch266-private-window-drain-v1" and drain["epoch"] == 266
    assert drain["state"] == "local-segment-committed" and drain["guard_drained"] is True
    assert (drain["unit"], drain["invocation_id"], drain["launch"]) == (PRODUCER, INVOCATION, plan["producer"])
    assert drain["publication_authorized"] is False
    assert native["schema"] == "foundation-epoch266-private-window-terminal-evidence-v1" and native["epoch"] == 266
    assert (native["unit"], native["invocation_id"], native["launch"], native["pid1_exit"], native["producer_pid"]) == (
        PRODUCER, INVOCATION, plan["producer"], drain["pid1_exit"], launch["main_pid"],
    )
    assert native["producer_drained"] is native["native_manifest_complete_verified"] is True
    assert native["predecessor_consensus_fields_match"] is native["original_epoch_root_still_required"] is True
    assert type(native["producer_exit_status"]) is int and native["producer_exit_status"] == 0
    assert native["publication_authorized"] is False
    assert (native["first_slot"], native["last_slot"], native["slot_count"]) == (FIRST, LAST, POSITIONS)
    start = native["bootstrap_checkpoint"]
    fields = ("slot", "bank_hash", "accounts_hash", "last_blockhash", "capitalization", "transaction_count", "tick_height", "slot_complete")
    assert all(start[key] == anchor[key] for key in fields)
    end = native["terminal_checkpoint"]
    assert (end["slot"], end["accounts_hash"], end["last_blockhash"], end["slot_complete"]) == (
        LAST, source["terminal_accounts_hash"], source["finalized_terminal_blockhash"], True,
    )
    archive, manifest = native["archive"], native["segment_manifest"]
    assert archive["path"] == plan["archive"] and manifest["path"] == plan["archive"] + ".segment.json"
    assert all(re.fullmatch("[0-9a-f]{64}", item["sha256"]) for item in (archive, manifest))
    return archive, manifest


def check_worker_result(helper, source, launch, anchor, native):
    reference = native["producer_result"]
    path = Path(launch["run_root"]) / "receipts/window.json"
    assert reference["path"] == str(path) and re.fullmatch("[0-9a-f]{64}", reference["sha256"])
    metadata = path.lstat()
    assert stat.S_IMODE(metadata.st_mode) == 0o600
    proof = reference | {"identity": helper["ident"](metadata)}
    artifact_identity(helper, proof)
    result = helper["bound"](reference, sealed=False)
    assert result["schema"] == "foundation-epoch266-private-window-result-v1"
    assert (result["epoch"], result["invocation_id"], result["plan"]) == (266, INVOCATION, launch["node_plan"])
    assert (result["first_slot"], result["last_slot"]) == (FIRST, LAST)
    assert result["archive"] == native["archive"]["path"] and result["archive_sha256"] == native["archive"]["sha256"]
    assert result["native_bootstrap"] == native["bootstrap_checkpoint"]
    assert result["native_terminal"] == native["terminal_checkpoint"]
    consensus = ("slot", "bank_hash", "accounts_hash", "last_blockhash", "capitalization",
                 "transaction_count", "tick_height", "slot_complete")
    assert all(result["predecessor_terminal"][key] == anchor[key] for key in consensus)
    checkpoints = [{"slot": row["slot"], "accounts_hash": row["accounts_hash"]}
                   for row in source["full_intermediate_checkpoints"]]
    assert len(checkpoints) == 7 and result["verified_intermediate_accounts_checkpoints"] == checkpoints
    assert result["verified_finalized_terminal_blockhash"] == source["finalized_terminal_blockhash"]
    for field in ("actual_native_restart_verified", "canonical_terminal_verified",
                  "whole_prefix_reread", "original_epoch_root_still_required"):
        assert result[field] is True, field
    assert result["publication_authorized"] is False
    artifact_identity(helper, proof)
    return reference


def artifact_identity(helper, artifact):
    path = Path(artifact["path"])
    info = path.lstat()
    assert path.resolve() == path and stat.S_ISREG(info.st_mode) and info.st_uid == 1000 and info.st_nlink == 1
    assert helper["ident"](info) == artifact["identity"]
    return path, info


def check_manifest(helper, native, launch, manifest):
    path, _ = artifact_identity(helper, manifest)
    exact = {key: manifest[key] for key in ("path", "sha256")}
    data = helper["bound"](exact, sealed=False)
    assert (data["epoch"], data["output_slot_start"], data["output_slot_count"]) == (266, FIRST, POSITIONS)
    assert data["archive_sha256"] == native["archive"]["sha256"] and data["worker_executable_sha256"] == launch["worker"]["sha256"]
    assert data["bootstrap"] == native["bootstrap_checkpoint"] and data["terminal"] == native["terminal_checkpoint"]
    artifact_identity(helper, manifest)
    return path


def closed_inputs(helper, inputs):
    plan, source, launch, anchor = inputs
    props, bound, ref, run = (helper[k] for k in ("props", "bound", "reference", "run"))
    terminal_ref = ref(TERMINAL)
    drain = bound(terminal_ref)
    assert drain["native_terminal"]["path"] == str(BASE / "horizon266-window-115114663-retained-terminal-v1/evidence/terminal-evidence.json")
    native = bound(drain["native_terminal"])
    archive, manifest = check_terminal(plan, source, launch, anchor, drain, native)
    worker_result = check_worker_result(helper, source, launch, anchor, native)
    for unit in (PRODUCER, WATCHER):
        if props(unit, "ActiveState")["ActiveState"] in ("active", "activating", "deactivating"):
            raise helper["RetryFit"](f"{unit} has yet to drain")
        helper["drained"](unit)
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip().replace("-", "")
    exit_data = bound(drain["pid1_exit"])
    check_producer_exit(exit_data, native, drain, launch, boot)
    cursors = {unit: helper["clean_success"](unit, iid, boot)
               for unit, iid in ((PRODUCER, INVOCATION), (WATCHER, WATCHER_IID))}
    intent = bound(drain["intent"])
    assert intent["schema"] == "foundation-epoch266-private-window-drain-intent-v1"
    assert (intent["launch"], intent["pid1_exit"], intent["native_terminal"], intent["guard_plan"]) == (
        plan["producer"], drain["pid1_exit"], drain["native_terminal"], launch["guard_plan"],
    )
    assert intent["guard_timer_invocation"] == bound(launch["launch_token"])["guard_timer_invocation"]
    assert intent["invocation_id"] == INVOCATION and intent["publication_authorized"] is False
    timer_after = {"InvocationID": "", "ActiveState": "inactive", "Job": ""}
    assert drain["timer_after"]["Id"] == TIMER
    assert props(TIMER, ",".join(timer_after)) == {key: drain["timer_after"][key] for key in timer_after} == timer_after
    guard = drain["guard_after"]
    assert guard["Id"] == GUARD and guard["ActiveState"] in ("inactive", "failed")
    assert all(guard[k] == value for k, value in helper["EMPTY"].items() if k != "ActiveState")
    keys = helper["EMPTY"].keys() | {"InvocationID", "Result", "ExecMainStatus"}
    helper["drained"](GUARD, {key: guard[key] for key in keys})
    if guard["ActiveState"] == "failed":
        assert (guard["Result"], guard["ExecMainStatus"]) == ("exit-code", "1")
        event = json.loads(run("journalctl", "-b", "-n", "1", "--no-pager", "-o", "json", f"_SYSTEMD_UNIT={GUARD}",
                               f"_SYSTEMD_INVOCATION_ID={guard['InvocationID']}",
                               "--grep=^guarded producer disappeared without a stop intent$"))
        assert event["_BOOT_ID"] == boot
        assert 0 < int(exit_data["properties"]["ExecMainExitTimestampMonotonic"]) < int(guard["ExecMainStartTimestampMonotonic"])
        assert int(guard["ExecMainStartTimestampMonotonic"]) <= int(event["__MONOTONIC_TIMESTAMP"]) <= int(guard["ExecMainExitTimestampMonotonic"])
    assert not (RUNTIME / "guard-receipts/stop-completion.json").exists()
    artifact_identity(helper, archive)
    check_manifest(helper, native, launch, manifest)
    assert ref(TERMINAL) == terminal_ref
    return dict(terminal=terminal_ref, native_terminal=drain["native_terminal"], archive=archive, manifest=manifest,
                worker_result=worker_result, pid1_success=cursors, boot=boot)


def check_producer_exit(exit_data, native, drain, launch, boot):
    props = exit_data["properties"]
    assert exit_data["launch"] == drain["launch"] and exit_data["producer_invocation"] == INVOCATION
    assert exit_data["producer_pid"] == launch["main_pid"] and exit_data["boot_id"] == native["boot_id"] == boot
    assert (props["Id"], props["InvocationID"], props["Result"], props["ExecMainStatus"]) == (PRODUCER, INVOCATION, "success", "0")


def folder(phase):
    return STATE if phase == "poh" else STATE / "overlap"


OVERLAP_ROSTER_SOURCE = "tools/singleton211-launch/src/native262/foundation_roster/overlap266_115114663.rs"
OVERLAP_ROSTER_SHA = "25e5f5c1f77e77c7c6f2dd60c4da2e39c1400ae3e54511287baa82e78461d9ac"


def admit_window(helper, phase, remaining, minimum):
    if phase == "poh" and remaining <= ROUTES[phase][2] + minimum:
        raise helper["RetryFit"]("bounded PoH needs a full window before the next standing sample")


def take_census(helper, phase):
    manager = helper["props"](helper["CADENCE"], helper["CADENCE_FIELDS"])
    if (manager["ActiveState"], manager["Job"], manager["Result"]) != ("inactive", "", "success"):
        raise helper["RetryFit"]("standing cadence is still closing")
    admit_window(helper, phase, helper["time_to_cadence"](), 90)
    install, release_ref, release = helper["live_release"](manager)
    if phase == "overlap":
        bound = helper["bound"]
        build = bound(bound(release["build_drain"])["build"])
        assert build["artifacts"]["horizon-native262-foundation-roster"] == release["roster"]
        if build["compiled_sources"].get(OVERLAP_ROSTER_SOURCE) != OVERLAP_ROSTER_SHA:
            raise helper["RetryFit"]("standing roster has not enrolled the versioned epoch 266 overlap actor")
    output = BASE / f"horizon262-foundation-roster-266-115114663-{phase}-{time.time_ns()}"
    proc = subprocess.run([release["roster"]["path"], str(output), "--active-census"], capture_output=True, text=True, timeout=75)
    if proc.returncode and any(reason in proc.stderr for reason in ("Foundation cadence lock is busy", "stale/future evidence")):
        raise helper["RetryFit"](proc.stderr.strip())
    proc.check_returncode()
    census = helper["reference"](output / "roster.json")
    assert json.loads(proc.stdout) == census
    return manager, install, release_ref, census


def support_bindings(dispatch, running):
    bindings = {
        DISPATCH: (Path(dispatch["path"]), "owner", 0),
        TOKEN_CONTROLLER: (TOKEN_CONTROLLER_LAUNCH, "owner", 128 << 20),
    }
    for dispatcher, verifier, state in CLOSED_CHECKPOINT_PEERS:
        if dispatcher in running:
            invocation = running[dispatcher]["InvocationID"]
            assert re.fullmatch("[0-9a-f]{32}", invocation), dispatcher
            bindings[dispatcher] = (state / f"dispatch-{invocation}.json", "owner", 0)
        bindings[verifier] = (state / "launch.json", "owner", 64 << 20)
    return bindings


def decide_fit(helper, phase, closed, dispatch, snapshot):
    props, ref = (helper[k] for k in ("props", "reference"))
    unit, ram, timeout = ROUTES[phase]
    manager, install, release, census = snapshot
    if props(helper["CADENCE"], helper["CADENCE_FIELDS"]) != manager:
        raise helper["RetryFit"]("standing custody changed after the native census")
    admit_window(helper, phase, helper["time_to_cadence"](), 40)
    assert ref(install["path"]) == install and ref(release["path"]) == release
    native = helper["bound"](census)
    shared = helper["support_tools"]()
    try:
        bindings = support_bindings(dispatch, shared["running"]())
        owners, guards, support, extra_disk, extra_ram = shared["live_scope"](native, bindings)
        assert {PRODUCER, WATCHER, GUARD, unit}.isdisjoint(owners.keys() | guards)
        siblings = CPUS | {cpu + 64 for cpu in CPUS}
        for cpu in CPUS:
            topology = Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list")
            assert shared["cpus"](topology.read_text()) == {cpu, cpu + 64}
        for owner in owners.values():
            cpus = shared["cpus"](owner["AllowedCPUs"])
            assert cpus and not cpus & siblings, owner["Id"]
        for guard in guards:
            assert not shared["cpus"](props(guard, "AllowedCPUs")["AllowedCPUs"]) & siblings, guard
        for task in Path("/proc").glob("[0-9]*/task/[0-9]*"):
            try:
                cpus = os.sched_getaffinity(int(task.name))
                assert len(cpus) == os.cpu_count() or not cpus & siblings or not (task / "cmdline").read_bytes(), task
            except (FileNotFoundError, ProcessLookupError):
                continue
        cap = native["capacity"]
        assert cap["fits"]
        if cap["protected_226_suffix_state"] == "outside-quote":
            assert cap["pending_suffix226_disk_bytes"] == cap["pending_suffix226_memory_bytes"] == 0
            assert native["active_suffix_226_registration"] is None
            fleet = helper["bound"](native["fleet"], sealed=False)
            ready, = [row for row in fleet["inventory"]["entries"] if row["epoch"] == 226]
            assert ready["state"] == "ready-pair" and ready["archive_length"] > 0
            assert ready["archive_metadata_sha256"] == ready["sidecar_sha256"]
        else:
            assert cap["protected_226_suffix_state"] == "verified-closed"
        assert STATE.stat().st_dev == closed["archive"]["identity"]["device"] == native["filesystem_device"]
        info = os.statvfs(STATE)
        ram_now = next(int(line.split()[1]) << 10 for line in Path("/proc/meminfo").read_text().splitlines()
                       if line.startswith("MemAvailable:"))
        margins = {
            "disk": min(info.f_bavail * info.f_frsize, cap["available_disk_bytes"]) - cap["required_disk_bytes"] - extra_disk - EVIDENCE,
            "hard_ram": cap["host_total_memory_bytes"] - cap["required_hard_memory_bytes"] - extra_ram - ram,
            "live_ram": min(ram_now, cap["available_memory_bytes"]) - cap["required_remaining_memory_bytes"] - extra_ram - ram,
        }
        assert min(margins.values()) >= 0, margins
        shared["assert_same_running"](owners, native)
    except (AssertionError, FileNotFoundError, KeyError) as error:
        raise helper["RetryFit"](f"fresh native fit rejected: {error!r}") from error
    return dict(census=census, release=release, owners=owners, support=support, margins=margins,
                cpus=sorted(CPUS), memory_bytes=ram, evidence_bytes=EVIDENCE, runtime_seconds=timeout)


def pending_phase():
    if not TERMINAL.is_file() or (folder("overlap") / "verified-drain.json").is_file():
        return None
    phase = "overlap" if (STATE / "verified-drain.json").is_file() else "poh"
    return None if (folder(phase) / "admission.json").exists() else phase


def poh_proof(helper, closed):
    ref, bound = (helper[k] for k in ("reference", "bound"))
    drain_ref = ref(STATE / "verified-drain.json")
    drain = bound(drain_ref)
    proof = bound(drain["result"])
    assert drain["phase"] == "poh" and drain["terminal"] == closed["terminal"] and drain["pid1_success_cursor"]
    assert drain["result"]["path"] == str(STATE / "receipt.json")
    assert proof["archive"] == closed["archive"] and proof["native_terminal"] == closed["native_terminal"]
    assert (proof["positions"], proof["poh_blocks"]) == (POSITIONS, BLOCKS)
    assert drain["publication_authorized"] is proof["publication_authorized"] is False
    return dict(drain=drain_ref, proof=drain["result"])


def dispatch(helper, inputs):
    phase = pending_phase()
    if phase is None:
        return {"waiting": "terminal or an already admitted verification stage"}
    ref, publish, props = (helper[k] for k in ("reference", "publish", "props"))
    owner = helper["verify_owner"](DISPATCH, DISPATCH_CPU, DISPATCH_RAM)
    closed = closed_inputs(helper, inputs)
    verified = poh_proof(helper, closed) if phase == "overlap" else None
    image = qualify_images(helper, inputs[0], phase, check_install=True)
    dispatcher = publish(STATE / f"dispatch-{owner['InvocationID']}.json", dict(owner=owner, publication_authorized=False))
    # The native census acquires the cycle lock itself.
    snapshot = take_census(helper, phase)
    unit, ram, timeout = ROUTES[phase]
    directory = folder(phase)
    with helper["cycle_lock"]():
        assert pending_phase() == phase, "a recorded admission requires reconciliation"
        helper["drained"](unit)
        fit = decide_fit(helper, phase, closed, dispatcher, snapshot)
        assert ref(TERMINAL) == closed["terminal"]
        if verified:
            assert poh_proof(helper, closed) == verified
        directory.mkdir(mode=0o700, exist_ok=True)
        admission = publish(directory / "admission.json", dict(phase=phase, plan=PLAN, actor=ref(ACTOR), closure=closed,
                            prior_poh=verified, image=image, fit=fit, publication_authorized=False))
        flags = (f"AllowedCPUs={CPU_MASK}", f"CPUAffinity={CPU_MASK}", f"MemoryMax={ram}", "MemorySwapMax=0",
            "TasksMax=96", f"RuntimeMaxSec={timeout}", f"OnSuccess={COLLECT.format(phase)}", "ProtectSystem=strict",
            "ProtectHome=read-only", "PrivateNetwork=yes", "NoNewPrivileges=yes", "UMask=0077", "OOMPolicy=kill",
            "Restart=no", "KillMode=control-group", "LimitFSIZE=24M", f"ReadWritePaths={directory}",
            "CapabilityBoundingSet=CAP_DAC_OVERRIDE", "AmbientCapabilities=CAP_DAC_OVERRIDE")
        helper["run"]("systemd-run", "--quiet", "--service-type=exec", f"--unit={unit}",
                      *("--property=" + flag for flag in flags), "--", "/usr/bin/python3", "-IB", str(ACTOR),
                      "verify", phase, admission["sha256"], timeout=20)
        for _ in range(80):
            if (directory / "launch.json").exists():
                return ref(directory / "launch.json")
            if props(unit, "ActiveState")["ActiveState"] in ("inactive", "failed"):
                break
            time.sleep(0.25)
        raise AssertionError("verifier did not record its invocation-bound launch")


def check_overlap(result, closed, previous, proof):
    assert result["schema"] == "foundation-epoch266-115114663-private-overlap-v1" and result["epoch"] == 266
    assert (result["first_slot"], result["last_slot"], result["positions"]) == (FIRST, OVERLAP_LAST, OVERLAP_POSITIONS)
    assert result["successor_invocation"] == INVOCATION and result["publication_authorized"] is False
    assert result["overlap_blockhash"] == previous["full_intermediate_checkpoint"]["last_blockhash"]
    assert result["predecessor"] == previous["previous_terminal"] and result["predecessor_archive"] == previous["previous_archive"]
    assert result["predecessor_full_poh"] == previous["previous_verification"]
    assert result["successor"] == closed["terminal"] and result["successor_archive"] == closed["archive"]
    assert result["successor_full_poh"] == proof["proof"]
    assert re.fullmatch("[0-9a-f]{64}", result["normalized_sha256"])


def verify(helper, inputs, phase, digest):
    plan, source, launch, _ = inputs
    ref, bound, publish = (helper[k] for k in ("reference", "bound", "publish"))
    unit, ram, timeout = ROUTES[phase]
    directory = folder(phase)
    owner = helper["verify_owner"](unit, CPU_MASK, ram)
    assert os.sched_getaffinity(0) == CPUS
    admission = {"path": str(directory / "admission.json"), "sha256": digest}
    booking = bound(admission)
    assert booking["phase"] == phase and booking["plan"] == PLAN and booking["actor"] == ref(ACTOR)
    assert booking["publication_authorized"] is False and min(booking["fit"]["margins"].values()) >= 0
    image = booking["image"]["image"]
    assert ref(image["path"]) == image
    closed = booking["closure"]
    assert ref(TERMINAL) == closed["terminal"] and ref(closed["native_terminal"]["path"]) == closed["native_terminal"]
    archive, _ = artifact_identity(helper, closed["archive"])
    check_manifest(helper, bound(closed["native_terminal"]), launch, closed["manifest"])
    if phase == "poh":
        assert image == plan["reader"]
    else:
        assert booking["prior_poh"] == poh_proof(helper, closed)
        artifact_identity(helper, source["previous_archive"])
    stdout, stderr = directory / "verify.stdout", directory / "verify.stderr"
    with os.fdopen(os.open(archive, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC), "rb") as stream:
        assert helper["ident"](os.fstat(stream.fileno())) == closed["archive"]["identity"]
        passed_fds = ()
        if phase == "poh":
            passed_fds = (stream.fileno(),)
            argv = [plan["argv"][0], f"/proc/self/fd/{stream.fileno()}", *plan["argv"][2:]]
        else:
            argv = [image["path"], "compare-266-115114663-retained-overlap", closed["terminal"]["sha256"], booking["prior_poh"]["proof"]["sha256"]]
        fields = Path("/proc/self/stat").read_text().rsplit(")", 1)[1].split()
        launch_ref = publish(directory / "launch.json", dict(admission=admission, owner=owner, argv=argv,
                             process_start_ticks=int(fields[19]), publication_authorized=False))
        if phase == "poh":
            assert hashlib.file_digest(stream, "sha256").hexdigest() == closed["archive"]["sha256"]
        with stdout.open("xb") as out, stderr.open("xb") as err:
            subprocess.run(argv, stdout=out, stderr=err, timeout=timeout - 40, check=True, pass_fds=passed_fds,
                           env={"PATH": "/usr/bin:/bin", "RUST_MIN_STACK": str(plan["minimum_thread_stack_bytes"]),
                                "RAYON_NUM_THREADS": "4", "MALLOC_ARENA_MAX": "2"})
            for handle in (out, err):
                handle.flush()
                os.fsync(handle.fileno())
                os.fchmod(handle.fileno(), 0o400)
        assert helper["ident"](os.fstat(stream.fileno())) == helper["ident"](archive.lstat()) == closed["archive"]["identity"]
    assert ref(TERMINAL) == closed["terminal"]
    check_manifest(helper, bound(closed["native_terminal"]), launch, closed["manifest"])
    if phase == "overlap":
        result = json.loads(stdout.read_bytes())
        check_overlap(result, closed, source, booking["prior_poh"])
        artifact_identity(helper, source["previous_archive"])
        return publish(directory / "result.json", result | {"launch": launch_ref})
    helper["verify_transcript"](stdout.read_text(), dict(positions=POSITIONS, blocks=BLOCKS, skipped_slots=POSITIONS-BLOCKS,
                                                          last_slot=LAST, terminal_blockhash=TERMINAL_HASH))
    return publish(directory / "receipt.json", dict(
        schema="foundation-epoch266-115114663-full-poh-v1", unit=unit, invocation_id=owner["InvocationID"],
        producer_invocation=INVOCATION, first_slot=FIRST, last_slot=LAST, positions=POSITIONS, poh_blocks=BLOCKS,
        source=plan["source"], archive=closed["archive"], native_terminal=closed["native_terminal"],
        reader=booking["image"], start=launch_ref, stdout=ref(stdout), stderr=ref(stderr), publication_authorized=False,
    ))


def collect(helper, inputs, phase):
    ref, bound, publish = (helper[k] for k in ("reference", "bound", "publish"))
    unit = ROUTES[phase][0]
    directory = folder(phase)
    helper["drained"](unit)
    launch = ref(directory / "launch.json")
    invocation = bound(launch)
    booking = bound(invocation["admission"])
    assert booking["phase"] == phase and booking["plan"] == PLAN
    closed = booking["closure"]
    assert ref(TERMINAL) == closed["terminal"]
    artifact_identity(helper, closed["archive"])
    result = ref(directory / ("receipt.json" if phase == "poh" else "result.json"))
    row = bound(result)
    iid = invocation["owner"]["InvocationID"]
    if phase == "poh":
        assert row["invocation_id"] == iid and row["start"] == launch
        assert row["archive"] == closed["archive"] and row["native_terminal"] == closed["native_terminal"]
        assert (row["poh_blocks"], row["positions"], row["publication_authorized"]) == (BLOCKS, POSITIONS, False)
        for transcript in ("stdout", "stderr"):
            assert ref(row[transcript]["path"]) == row[transcript]
    else:
        assert row["launch"] == launch
        check_overlap(row, closed, inputs[1], poh_proof(helper, closed))
    cursor = helper["clean_success"](unit, iid, closed["boot"])
    return publish(directory / "verified-drain.json", dict(phase=phase, launch=launch, result=result,
                   terminal=closed["terminal"], verifier_invocation=iid, pid1_success_cursor=cursor,
                   publication_authorized=False))


def qualify_live(helper, inputs):
    plan, _, launch, _ = inputs
    props = helper["props"]
    producer, watcher = (props(unit, helper["OWNER"]) for unit in (PRODUCER, WATCHER))
    assert (producer["ActiveState"], producer["InvocationID"], producer["MainPID"]) == ("active", INVOCATION, str(launch["main_pid"]))
    assert watcher == helper["bound"](plan["watcher"])["owner"]
    timer = props(TIMER, "ActiveState,InvocationID,Unit")
    token = helper["bound"](launch["launch_token"])
    assert timer == {"ActiveState": "active", "InvocationID": token["guard_timer_invocation"], "Unit": GUARD}
    latest = max((RUNTIME / "guard-receipts").glob("sample-*.json"), key=lambda path: path.stat().st_mtime_ns)
    guard_ref = helper["reference"](latest, sealed=False)
    guard = helper["bound"](guard_ref, sealed=False)
    assert guard["producer_invocation_id"] == INVOCATION and guard["plan_sha256"] == launch["guard_plan"]["sha256"]
    assert guard["trip_reason"] is None and guard["workers"] and 0 <= time.time() - guard["recorded_unix_seconds"] <= 35
    return dict(plan=PLAN, producer=producer, watcher=watcher, guard_timer=timer, guard=guard_ref,
                reader=qualify_images(helper, plan, "poh"), comparator=qualify_images(helper, plan, "overlap"),
                terminal_present=TERMINAL.is_file(), verification_admitted=False, publication_authorized=False)


def main():
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    common = helpers()
    inputs = ready_plan(common)
    try:
        if sys.argv[1:] == ["qualify"]:
            result = qualify_live(common, inputs)
        elif sys.argv[1:] == ["qualify-closed"]:
            result = dict(closure=closed_inputs(common, inputs), reader=qualify_images(common, inputs[0], "poh"),
                          verification_admitted=False, publication_authorized=False)
        else:
            assert ACTOR == ACTOR_PATH
            match sys.argv[1:]:
                case ["dispatch"]:
                    result = dispatch(common, inputs)
                case ["verify", phase, digest] if phase in ROUTES:
                    result = verify(common, inputs, phase, digest)
                case ["collect", phase] if phase in ROUTES:
                    result = collect(common, inputs, phase)
                case _:
                    raise AssertionError("unknown epoch 266 verifier action")
    except common["RetryFit"] as error:
        print(json.dumps(dict(waiting=str(error), publication_authorized=False)), flush=True)
        raise SystemExit(75) from None
    print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
