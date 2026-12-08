"""Verify the exact drained epoch 227 checkpoint without copying or publishing it."""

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
PRODUCTION = BASE / "horizon227-checkpoint-98241655-retained-production-v1"
STATE = BASE / "horizon227-98241655-private-verification-v1"
OUTPUT = Path("/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98241655-v1/output")
ARCHIVE = OUTPUT / "epoch-227-through-98241655.jet"
MANIFEST = ARCHIVE.with_name(ARCHIVE.name + ".segment.json")
TERMINAL = PRODUCTION / "terminal.json"
ACTOR = Path(__file__).resolve()
SOURCE = "scripts/horizon_foundation_delivery247_20261124/epoch227_98241655_retained/verify.py"
HELPER = BASE / "horizon212-91635541-private-verification-v1/dispatch.py"
HELPER_SHA = "dd87bca8ef1e9c2e717903b9b4e27c57ab5b887724bca7cb07b61d1869af03b4"
READER_PROOF = {
    "path": str(BASE / "horizon212-91635541-post-exit-verification-preparation-v1/reader-source-equivalence.json"),
    "sha256": "252d8f02255ce36c968b4bd708ac2620b6c90569be6305d92b1d304bd0014e19",
}
LAUNCH_SHA = "a399d73cc64ab5b2f4f89d5719e3ed5ec64a48131178b608fba5f11f233bf71e"
PROFILE_SHA = "2fa907860a8b7cf2d736cf2bb26310470ceb988d0ab81b78f5bf3c0ef7443627"
CONTROLLER_IID = "5afd09529bff48d6ad5098f33193c0d1"
INVOCATION = "a4071d4c9d0a4058909efd97c773ad4c"
PREDECESSOR_SHA = "9defe9e054cab83ea6f11f8d50c6a7ffa348b6465481feaf1b81ddf37249a3eb"
GENESIS = "5eykt4UsFv8P8NJdTREpY1vzqKqZKvdpKuc147dw2N9d"
ANCHOR = "94ZrM3DhWKJxH7wKcEKFLbNLmWi6sJbrtRuscD1DY24F"
TERMINAL_BLOCK = "HJfPTKk9VGiecEovDuhY7KQ9HjwHKyLy2thwyWTMmzk7"
TERMINAL_ACCOUNTS = "13vB72uCUtzSN123HA2EGt9foP3Y8hMfd7YtUxL2bQuB"
BOOTSTRAP, FIRST, LAST, POSITIONS, BLOCKS = 98_217_355, 98_217_356, 98_241_655, 24_300, 22_800
CAP = 10 << 30
PRODUCER = "horizon-qualify-227-v1625-checkpoint-retained-98241655-v1.service"
CONTROLLER = "qa-227-checkpoint-98241655-retained-controller-v1.service"
GUARD = "horizon-227-checkpoint-98241655-retained-protective-v1.service"
TIMER = GUARD.removesuffix(".service") + ".timer"
UNIT = "qa-foundation-227-98241655-private-verification-v1.service"
DISPATCH = "checkpoint-foundation-227-98241655-private-verification.service"
CADENCE = "foundation-publication-cadence-v222.service"
CADENCE_FIELDS = "ActiveState,Job,InvocationID,Result,ExecStart"
OWNER = "Id,ActiveState,InvocationID,MainPID,ControlGroup,AllowedCPUs,MemoryMax,MemorySwapMax"
CPUS = {12, 13}
DISPATCH_CPU = 8
RAM = 8 << 30
DISK = 64 << 20
TIMEOUT = 900
PLAN_SCHEMA = "foundation-epoch227-98241655-private-verification-plan-v1"
ADMISSION_SCHEMA = "foundation-epoch227-98241655-private-verification-admission-v1"
BOOTSTRAP_FIELDS = ("slot", "bank_hash", "accounts_hash", "last_blockhash", "capitalization",
                    "transaction_count", "tick_height", "slot_complete")


def helpers():
    assert hashlib.sha256(HELPER.read_bytes()).hexdigest() == HELPER_SHA
    meta = HELPER.lstat()
    assert HELPER.resolve() == HELPER and meta.st_uid == 0 and not meta.st_mode & 0o222
    return runpy.run_path(str(HELPER))


def launch_inputs(common):
    ref, bound = common["reference"], common["bound"]
    launch_ref = ref(PRODUCTION / "launch.json")
    assert launch_ref["sha256"] == LAUNCH_SHA
    launch = bound(launch_ref)
    assert (launch["unit"], launch["invocation_id"]) == (PRODUCER, INVOCATION)
    assert launch["publication_authorized"] is False
    assert launch["profile"] == ref(PRODUCTION / "profile.json")
    assert launch["profile"]["sha256"] == PROFILE_SHA
    profile = bound(launch["profile"])
    assert (profile["bootstrap_slot"], profile["first_archive_slot"], profile["terminal_slot"]) == (BOOTSTRAP, FIRST, LAST)
    assert (profile["output_positions"], profile["finalized_blocks"], profile["archive_output_cap_bytes"]) == (POSITIONS, BLOCKS, CAP)
    assert launch["argv"] == profile["argv"]
    assert f"--horizon-output={ARCHIVE}" in launch["argv"] and f"--qualification-end-slot={LAST}" in launch["argv"]
    assert profile["publication_authorized"] is False
    controller = bound(launch["controller_launch"])["owner"]
    assert controller["Id"] == CONTROLLER and controller["InvocationID"] == CONTROLLER_IID
    guard = bound(launch["guard_plan"])
    assert (guard["unit"], guard["invocation_id"]) == (PRODUCER, INVOCATION)
    initial = bound(launch["active_guard"])
    assert initial["producer_invocation_id"] == INVOCATION and initial["plan_sha256"] == launch["guard_plan"]["sha256"]
    assert initial["guard_sha256"] == profile["guard"]["sha256"] and initial["trip_reason"] is None and initial["workers"]
    predecessor = bound(profile["predecessor_verification"])
    assert profile["predecessor_verification"]["sha256"] == PREDECESSOR_SHA
    assert predecessor["verified"] is predecessor["full_poh_verified"] is True
    assert predecessor["publication_authorized"] is False
    assert (predecessor["positions"], predecessor["blocks"]) == (15_869, 14_800)
    prior_manifest = bound(predecessor["manifest"], sealed=False)
    assert prior_manifest["bootstrap"]["last_blockhash"] == ANCHOR
    capability = bound(profile["capability"])
    assert prior_manifest["terminal"] == capability["overlap_checkpoint"]
    assert capability["terminal_accounts_hash"] == TERMINAL_ACCOUNTS
    assert capability["terminal_blockhash"] == TERMINAL_BLOCK
    return launch_ref, launch, profile, prior_manifest


def reader_proof(common, check_install):
    result = common["qualify_reader"](dict(qualified_reader=READER_PROOF, argv=[
        common["bound"](READER_PROOF)["reader"]["path"],
    ]))
    if check_install:
        merged = common["git"]("show", f"{result['tip']}:{SOURCE}")
        assert hashlib.sha256(merged).hexdigest() == common["reference"](ACTOR)["sha256"]
    return result


def validate_terminal(terminal, launch_ref):
    assert terminal["schema"] == f"foundation-epoch227-checkpoint-{LAST}-terminal-v1"
    assert (terminal["epoch"], terminal["unit"], terminal["invocation_id"]) == (227, PRODUCER, INVOCATION)
    assert terminal["launch"] == launch_ref and terminal["exit_status"] == 0
    assert terminal["terminal_checkpoint_verified"] is terminal["producer_drained"] is terminal["guard_drained"] is True
    assert terminal["protective_stop"] is None and terminal["publication_authorized"] is False
    assert (terminal["terminal_accounts_hash"], terminal["terminal_blockhash"]) == (TERMINAL_ACCOUNTS, TERMINAL_BLOCK)
    assert terminal["private_output"]["path"] == str(ARCHIVE)


def closed_output(common, launch_ref, launch, profile, prior_manifest):
    ref, bound, props = (common[k] for k in ("reference", "bound", "props"))
    terminal_ref = ref(TERMINAL)
    terminal = bound(terminal_ref)
    validate_terminal(terminal, launch_ref)
    for unit in (PRODUCER, CONTROLLER):
        common["drained"](unit)
    guard_fields = "ActiveState,MainPID,ControlGroup,Job"
    guard = props(GUARD, guard_fields)
    assert guard == terminal["guard_drain"] and guard["ActiveState"] in ("inactive", "failed")
    assert all(guard[key] == value for key, value in (("MainPID", "0"), ("ControlGroup", ""), ("Job", "")))
    assert props(TIMER, "ActiveState,Job") == {"ActiveState": "inactive", "Job": ""}
    assert not (PRODUCTION / "guard-receipts/stop-completion.json").exists()
    assert not (Path("/sys/fs/cgroup/system.slice") / GUARD).exists()
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip().replace("-", "")
    success = {unit: common["clean_success"](unit, iid, boot)
               for unit, iid in ((PRODUCER, INVOCATION), (CONTROLLER, CONTROLLER_IID))}
    journal = Path(terminal["pid1"]["path"])
    assert journal == PRODUCTION / "pid1.jsonl" and ref(journal) == terminal["pid1"]
    assert any(json.loads(line)["__CURSOR"] == success[PRODUCER] for line in journal.read_text().splitlines())
    assert ref(terminal["replay_log"]["path"]) == terminal["replay_log"]
    assert {key: launch["append_log"][key] for key in ("device", "inode")} == {
        "device": Path(terminal["replay_log"]["path"]).stat().st_dev,
        "inode": Path(terminal["replay_log"]["path"]).stat().st_ino,
    }
    custody = OUTPUT.lstat()
    assert OUTPUT.resolve() == OUTPUT and stat.S_ISDIR(custody.st_mode) and custody.st_uid == 0 and not custody.st_mode & 0o222
    stamp = ARCHIVE.lstat()
    assert ARCHIVE.resolve() == ARCHIVE and stat.S_ISREG(stamp.st_mode) and stamp.st_nlink == 1
    assert stamp.st_uid == 0 and not stamp.st_mode & 0o222 and 0 < stamp.st_size <= CAP
    manifest_stamp = MANIFEST.lstat()
    assert (manifest_stamp.st_uid, stat.S_IMODE(manifest_stamp.st_mode), manifest_stamp.st_nlink) == (1000, 0o600, 1)
    manifest_ref = ref(MANIFEST, sealed=False)
    manifest = bound(manifest_ref, sealed=False)
    assert common["ident"](MANIFEST.lstat()) == common["ident"](manifest_stamp)
    validate_manifest(manifest, terminal, profile, prior_manifest)
    assert ref(TERMINAL) == terminal_ref
    return dict(terminal=terminal_ref, manifest=manifest_ref, pid1_success=success, boot_id=boot,
                archive=terminal["private_output"] | {"identity": common["ident"](stamp)})


def validate_manifest(manifest, terminal, profile, prior_manifest):
    assert (manifest["epoch"], manifest["output_slot_start"], manifest["output_slot_count"]) == (227, FIRST, POSITIONS)
    assert manifest["archive_sha256"] == terminal["private_output"]["sha256"]
    assert manifest["worker_executable_sha256"] == profile["worker"]["sha256"]
    assert manifest["bootstrap_archive_sha256"] is None
    runtime = manifest["runtime"]
    assert (runtime["runtime_profile"], runtime["runtime_admission"], runtime["genesis_hash"]) == ("solana-v1.6.25", "candidate", GENESIS)
    bootstrap = manifest["bootstrap"]
    assert all(bootstrap[key] == prior_manifest["bootstrap"][key] for key in BOOTSTRAP_FIELDS)
    assert bootstrap["write_count"] == 0 and bootstrap["slot"] == BOOTSTRAP
    end = manifest["terminal"]
    assert (end["slot"], end["accounts_hash"], end["last_blockhash"], end["slot_complete"]) == (
        LAST, TERMINAL_ACCOUNTS, TERMINAL_BLOCK, True,
    )


def exact_poh(text, positions=POSITIONS, blocks=BLOCKS, last=LAST, blockhash=TERMINAL_BLOCK):
    for label, expected in (("slots (blk+skipped)", positions), ("slot frames visited", positions), ("blocks", blocks)):
        values = re.findall(rf"^  {re.escape(label)}:\s+([0-9,]+)$", text, re.M)
        assert len(values) == 1 and int(values[0].replace(",", "")) == expected, label
    assert re.search(rf"^  PoH recompute: {blocks:,} OK, 0 mismatched$", text, re.M)
    assert "RESULT: OK: every block's PoH recomputes" in text
    assert f"CANONICAL TERMINAL OK: expected slot={last} blockhash={blockhash}" in text


def reader_argv(reader):
    return [reader["path"], str(ARCHIVE), "--full", "--threads", "2", "--anchor", str(BOOTSTRAP), ANCHOR,
            "--expected-terminal", str(LAST), TERMINAL_BLOCK]


def fresh_fit(common, closed, dispatch):
    ref, bound, props = (common[k] for k in ("reference", "bound", "props"))
    manager = props(CADENCE, CADENCE_FIELDS)
    if (manager["ActiveState"], manager["Job"], manager["Result"]) != ("inactive", "", "success"):
        raise common["RetryFit"]("standing cadence is active or failed")
    if common["time_to_cadence"]() <= TIMEOUT + 90:
        raise common["RetryFit"]("the current roster cannot account for this verifier across the next cadence")
    install, release_ref, release = common["live_release"](manager)
    folder = BASE / f"horizon262-foundation-roster-227-98241655-verify-{time.time_ns()}"
    census = json.loads(common["run"](release["roster"]["path"], str(folder), "--active-census", timeout=75))
    assert census == ref(folder / "roster.json")
    roster = bound(census)
    shared = common["support_tools"]()
    running = shared["running"]()
    supplemental = {DISPATCH: (Path(dispatch["path"]), "owner", 0),
        "qa-229-hourly-98977565-token-trial-controller-v1.service": (
            BASE / "horizon229-98977565-token-trial-fleet-v1/controller-launch.json", "owner", 128 << 20)}
    peers = (
        ("qa-foundation-212-91635541-verification-dispatch-v1.service",
         "qa-foundation-212-91635541-private-verification-v1.service",
         "horizon212-91635541-private-verification-v1"),
        ("qa-foundation-230-99633916-overlap-dispatch-v1.service",
         "qa-foundation-230-99633916-private-overlap-v1.service",
         "horizon230-99633916-private-overlap-v1"),
        ("qa-foundation-266-115114663-verification-dispatch-v1.service",
         "foundation-266-through-115114663-full-poh-v1.service",
         "horizon266-through-115114663-full-poh-v1"),
    )
    for dispatcher, verifier, directory in peers:
        state = BASE / directory
        if dispatcher in running:
            invocation = running[dispatcher]["InvocationID"]
            assert re.fullmatch("[0-9a-f]{32}", invocation), dispatcher
            supplemental[dispatcher] = (state / f"dispatch-{invocation}.json", "owner", 0)
        supplemental[verifier] = (state / "launch.json", "owner", 64 << 20)
    owners, guards, support, support_disk, support_ram = shared["live_scope"](roster, supplemental)
    assert {PRODUCER, CONTROLLER, GUARD, UNIT}.isdisjoint(owners.keys() | guards)
    siblings = CPUS | {cpu + 64 for cpu in CPUS}
    for cpu in CPUS:
        mask = Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list").read_text()
        assert shared["cpus"](mask) == {cpu, cpu + 64}
    for owner in owners.values():
        assert owner["AllowedCPUs"] and not shared["cpus"](owner["AllowedCPUs"]) & siblings, owner["Id"]
    for unit in guards:
        assert not shared["cpus"](props(unit, "AllowedCPUs")["AllowedCPUs"]) & siblings, unit
    for task in Path("/proc").glob("[0-9]*/task/[0-9]*"):
        try:
            mask = os.sched_getaffinity(int(task.name))
            assert len(mask) == os.cpu_count() or not mask & siblings or not (task / "cmdline").read_bytes(), task
        except (FileNotFoundError, ProcessLookupError):
            continue
    cap = roster["capacity"]
    assert cap["fits"]
    if cap["protected_226_suffix_state"] == "outside-quote":
        assert cap["pending_suffix226_disk_bytes"] == cap["pending_suffix226_memory_bytes"] == 0
        assert roster["active_suffix_226_registration"] is None
        fleet = bound(roster["fleet"], sealed=False)
        ready, = [row for row in fleet["inventory"]["entries"] if row["epoch"] == 226]
        assert ready["state"] == "ready-pair" and ready["archive_length"] > 0
        assert ready["archive_metadata_sha256"] == ready["sidecar_sha256"]
    else:
        assert cap["protected_226_suffix_state"] == "verified-closed"
    assert STATE.stat().st_dev == closed["archive"]["identity"]["device"] == roster["filesystem_device"]
    info = os.statvfs(STATE)
    available = next(int(line.split()[1]) << 10 for line in Path("/proc/meminfo").read_text().splitlines()
                     if line.startswith("MemAvailable:"))
    margins = {
        "home": min(info.f_bavail * info.f_frsize, cap["available_disk_bytes"]) - cap["required_disk_bytes"] - support_disk - DISK,
        "hard_ram": cap["host_total_memory_bytes"] - cap["required_hard_memory_bytes"] - support_ram - RAM,
        "live_ram": min(available, cap["available_memory_bytes"]) - cap["required_remaining_memory_bytes"] - support_ram - RAM,
    }
    assert min(margins.values()) >= 0, margins
    return dict(census=census, release=release_ref, installation=install, owners=owners, support=support,
                margins=margins, manager=manager), roster, shared


def collect(common):
    ref, bound = common["reference"], common["bound"]
    launch = ref(STATE / "launch.json")
    completion = ref(PRODUCTION / "verification-run-v1/completion.json")
    result = bound(completion)
    actor = bound(launch)
    admission = bound(actor["admission"])
    iid = actor["owner"]["InvocationID"]
    assert result["launch"] == launch and result["verifier_invocation"] == iid
    assert result["full_poh_verified"] is result["verified"] is True and result["publication_authorized"] is False
    common["drained"](UNIT)
    cursor = common["clean_success"](UNIT, iid, admission["closure"]["boot_id"])
    return common["publish"](STATE / "verified-drain.json", dict(completion=completion, launch=launch,
                             verifier_invocation=iid, pid1_success_cursor=cursor, publication_authorized=False))


def dispatch(common, inputs, plan_ref):
    ref, publish = common["reference"], common["publish"]
    if not TERMINAL.exists():
        return {"waiting": "producer terminal receipt pending"}
    if common["props"](CONTROLLER, "ActiveState")["ActiveState"] == "active":
        return {"waiting": "terminal controller still draining"}
    closed = closed_output(common, *inputs)
    owner = common["verify_owner"](DISPATCH, str(DISPATCH_CPU), 1 << 30)
    if (PRODUCTION / "verification-run-v1/completion.json").exists():
        return collect(common)
    reader = reader_proof(common, check_install=True)
    dispatch_ref = publish(STATE / f"dispatch-{owner['InvocationID']}.json", dict(owner=owner, publication_authorized=False))
    try:
        fit, roster, shared = fresh_fit(common, closed, dispatch_ref)
    except (AssertionError, subprocess.CalledProcessError) as error:
        raise common["RetryFit"](f"fresh verification fit refused: {error}") from error
    with common["cycle_lock"]():
        common["drained"](UNIT)
        assert not (STATE / "admission.json").exists(), "recorded verification admission requires exact reconciliation"
        shared["assert_same_running"](fit["owners"], roster)
        assert 0 <= time.time() - roster["recorded_unix_seconds"] < 90
        assert common["props"](CADENCE, CADENCE_FIELDS) == fit["manager"] and common["time_to_cadence"]() > TIMEOUT + 30
        assert ref(fit["installation"]["path"]) == fit["installation"]
        assert ref(fit["release"]["path"]) == fit["release"] and ref(TERMINAL) == closed["terminal"]
        admission = publish(STATE / "admission.json", dict(schema=ADMISSION_SCHEMA, plan=plan_ref, closure=closed,
                            actor=ref(ACTOR), fit=fit, reader=reader, publication_authorized=False))
        result_dir = PRODUCTION / "verification-run-v1"
        result_dir.mkdir(mode=0o700)
        flags = ("AllowedCPUs=12-13", "CPUAffinity=12-13", "MemoryMax=8G", "MemorySwapMax=0", "TasksMax=40",
                 f"RuntimeMaxSec={TIMEOUT}", "ProtectSystem=strict", "ProtectHome=read-only", "PrivateNetwork=yes",
                 "NoNewPrivileges=yes", "UMask=0077", "OOMPolicy=kill", "Restart=no", "KillMode=control-group",
                 "LimitFSIZE=24M", f"ReadWritePaths={STATE} {result_dir}",
                 "CapabilityBoundingSet=CAP_DAC_OVERRIDE", "AmbientCapabilities=CAP_DAC_OVERRIDE")
        child = subprocess.Popen(["systemd-run", "--quiet", "--wait", "--service-type=exec", f"--unit={UNIT}",
            *("--property=" + flag for flag in flags), "--", "/usr/bin/python3", "-IB", str(ACTOR),
            "verify", admission["sha256"]])
        for _ in range(80):
            if (STATE / "launch.json").exists() or child.poll() is not None:
                break
            time.sleep(0.25)
        assert (STATE / "launch.json").exists(), "verifier did not issue its invocation-bound launch receipt"
    assert child.wait(timeout=TIMEOUT + 10) == 0, "private verifier exited unsuccessfully"
    return collect(common)


def verify(common, inputs, plan_ref, admission_sha):
    ref, bound, publish = (common[k] for k in ("reference", "bound", "publish"))
    owner = common["verify_owner"](UNIT, "12-13", RAM)
    assert os.sched_getaffinity(0) == CPUS
    admission_ref = ref(STATE / "admission.json")
    assert admission_ref["sha256"] == admission_sha
    admission = bound(admission_ref)
    assert admission["schema"] == ADMISSION_SCHEMA and admission["actor"] == ref(ACTOR) and admission["plan"] == plan_ref
    assert admission["publication_authorized"] is False and min(admission["fit"]["margins"].values()) >= 0
    closed = closed_output(common, *inputs)
    assert admission["closure"] == closed
    image = admission["reader"]["reader"]
    assert ref(image["path"]) == image
    launch = publish(STATE / "launch.json", dict(admission=admission_ref, owner=owner, publication_authorized=False))
    stdout, stderr = (PRODUCTION / "verification-run-v1" / name for name in ("full.stdout", "full.stderr"))
    fd = os.open(ARCHIVE, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, "rb") as stream:
        identity = common["ident"](os.fstat(stream.fileno()))
        assert identity == closed["archive"]["identity"] == common["ident"](ARCHIVE.lstat())
        assert hashlib.file_digest(stream, "sha256").hexdigest() == closed["archive"]["sha256"]
        with stdout.open("xb") as out, stderr.open("xb") as err:
            subprocess.run(reader_argv(image), stdout=out, stderr=err, timeout=TIMEOUT - 30, check=True,
                           env={"PATH": "/usr/bin:/bin", "RUST_MIN_STACK": "67108864", "RAYON_NUM_THREADS": "2"})
            for handle in (out, err):
                handle.flush()
                os.fsync(handle.fileno())
                os.fchmod(handle.fileno(), 0o400)
        exact_poh(stdout.read_text())
        assert identity == common["ident"](os.fstat(stream.fileno())) == common["ident"](ARCHIVE.lstat())
    assert ref(MANIFEST, sealed=False) == closed["manifest"] and ref(TERMINAL) == closed["terminal"]
    return publish(PRODUCTION / "verification-run-v1/completion.json", dict(
        schema="foundation-epoch227-adjacent-private-verification-completion-v1", epoch=227,
        producer_invocation=INVOCATION, verifier_invocation=owner["InvocationID"], launch=launch,
        terminal=closed["terminal"], manifest=closed["manifest"], archive=closed["archive"], verifier=image,
        qualified_reader_revision=admission["reader"]["tip"], stdout=ref(stdout), stderr=ref(stderr),
        positions=POSITIONS, blocks=BLOCKS, terminal_blockhash=TERMINAL_BLOCK,
        full_poh_verified=True, verified=True, publication_authorized=False,
    ))


def main():
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    common = helpers()
    inputs = launch_inputs(common)
    if sys.argv[1:] == ["check-live"]:
        result = reader_proof(common, check_install=False)
        producer = common["props"](PRODUCER, OWNER)
        controller = common["props"](CONTROLLER, OWNER)
        assert producer["ActiveState"] == controller["ActiveState"] == "active"
        assert (producer["InvocationID"], controller["InvocationID"]) == (INVOCATION, CONTROLLER_IID)
        assert producer["MainPID"] == str(inputs[1]["main_pid"])
        assert controller == common["bound"](inputs[1]["controller_launch"])["owner"]
        guard = common["props"](TIMER, "ActiveState,InvocationID,Unit")
        assert guard["ActiveState"] == "active" and guard["Unit"] == GUARD and guard["InvocationID"]
        latest = max((PRODUCTION / "guard-receipts").glob("sample-*.json"), key=lambda path: path.stat().st_mtime_ns)
        sampled = common["reference"](latest, sealed=False)
        live_guard = common["bound"](sampled, sealed=False)
        assert live_guard["producer_invocation_id"] == INVOCATION and live_guard["trip_reason"] is None
        assert live_guard["plan_sha256"] == inputs[1]["guard_plan"]["sha256"] and live_guard["workers"]
        assert 0 <= time.time() - live_guard["recorded_unix_seconds"] <= 35
        installation, release, _ = common["live_release"](common["props"](CADENCE, CADENCE_FIELDS))
        print(json.dumps(dict(schema=PLAN_SCHEMA, launch=inputs[0], reader=result, actor=str(ACTOR),
                              producer=producer, controller=controller, active_guard=sampled,
                              standing_installation=installation, standing_release=release,
                              guard_timer=guard, positions=POSITIONS, blocks=BLOCKS,
                              verification_admitted=False, publication_authorized=False)))
        return
    original_actor = STATE / "verify.py"
    assert ACTOR in (original_actor, STATE / "verify-closed-peers-v2.py")
    plan_ref = common["reference"](STATE / "plan.json")
    plan = common["bound"](plan_ref)
    assert plan["schema"] == PLAN_SCHEMA and plan["launch"] == inputs[0]
    assert plan["actor"] == common["reference"](original_actor) and plan["publication_authorized"] is False
    try:
        if sys.argv[1:] == ["dispatch"]:
            result = dispatch(common, inputs, plan_ref)
        else:
            assert len(sys.argv) == 3 and sys.argv[1] == "verify"
            result = verify(common, inputs, plan_ref, sys.argv[2])
    except common["RetryFit"] as error:
        result = {"waiting": str(error), "publication_authorized": False}
    print(json.dumps(result))


if __name__ == "__main__":
    main()
