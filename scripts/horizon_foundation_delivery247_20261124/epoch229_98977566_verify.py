"""Verify the drained epoch 229 trace with its independent PoH boundaries."""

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
STATE = BASE / "horizon229-98977566-trace-verification-v1"
RUNTIME = BASE / "horizon229-98977566-trace-runtime-v1"
TERMINAL = RUNTIME / "terminal.json"
PLAN = {
    "path": str(BASE / "horizon229-98977566-trace-post-exit-preparation-v1/verify-segment-plan.json"),
    "sha256": "7be2f1e61e73a512f13379ba181f045d11832b657b105e94b873f7faecf123aa",
}
COMMON = BASE / "horizon212-91635541-private-verification-v1/dispatch.py"
COMMON_SHA = "dd87bca8ef1e9c2e717903b9b4e27c57ab5b887724bca7cb07b61d1869af03b4"
SOURCE = "scripts/horizon_foundation_delivery247_20261124/epoch229_98977566_verify.py"
ACTOR = Path(__file__).resolve()
PRODUCER = "horizon-qualify-229-hourly-98978468-bank98977566-trace-v1.service"
CONTROLLER = "qa-229-hourly-98977566-disk-trace-controller-v1.service"
GUARD = "horizon-229-hourly-98978468-bank98977566-trace-protective-v1.service"
TIMER = GUARD.removesuffix(".service") + ".timer"
DISPATCH = "qa-foundation-229-98977566-verification-dispatch-v1.service"
UNIT = "qa-foundation-229-98977566-private-verification-v1.service"
COLLECT = "qa-foundation-229-98977566-verification-collect-v1.service"
FIRST, LAST = 98_939_267, 98_978_468
TERMINAL_HASH = "Adgo4RsPymVJnqGyRhZZXTrgE2gqt3AkpVjo66XizrGZ"
ACCOUNTS_HASH = "45jwrZwMPRPuTS3KLE9wLn8tj5Cf3mTskzu5qAoxALGU"
TIMEOUT = 750
DISPATCH_RAM = 1 << 30

assert hashlib.sha256(COMMON.read_bytes()).hexdigest() == COMMON_SHA
helper = runpy.run_path(str(COMMON))
bound, reference, publish = (helper[name] for name in ("bound", "reference", "publish"))
props, run, ident = (helper[name] for name in ("props", "run", "ident"))
RetryFit = helper["RetryFit"]


def ready_plan():
    plan = bound(PLAN)
    assert plan["schema"] == "foundation-epoch229-98977566-post-exit-poh-preparation-v1"
    assert plan["epoch"] == 229 and plan["terminal_receipt"] == str(TERMINAL)
    assert plan["admission_issued"] is plan["publication_authorized"] is False
    assert (plan["first"], plan["last"], plan["positions"]) == (FIRST, LAST, LAST - FIRST + 1)
    producer = bound(plan["producer_launch"])
    controller = bound(plan["controller"])
    guard = bound(plan["guard"])
    assert producer["unit"] == PRODUCER and controller["owner"]["Id"] == CONTROLLER
    assert producer["invocation_id"] == guard["producer_invocation_id"]
    old = bound(plan["prior_independent_boundary_expectation"])
    assert old["full_poh_positions"] == plan["positions"]
    assert plan["argv"] == [plan["reader"]["path"], plan["archive"], *old["full_poh_argv"][2:]]
    assert plan["argv"][-4:] == [str(LAST), TERMINAL_HASH, "--threads", "2"]
    assert plan["proposed_cpus"] == [4, 5] and plan["proposed_memory_bytes"] == 5 << 30
    assert plan["proposed_evidence_bytes"] == 64 << 20
    return plan


def qualify_reader(plan):
    build = bound(plan["reader_build"])
    git = helper["git"]
    assert len(build["compiled_sources"]) == 77
    assert plan["reader"] == build["artifacts"]["verify_archive"] == reference(plan["reader"]["path"])
    revision = git("rev-parse", "origin/account-updates").decode().strip()
    for path, digest in build["compiled_sources"].items():
        assert hashlib.sha256(git("show", f"{revision}:{path}")).hexdigest() == digest, path
    git("diff", "--exit-code", build["revision"], revision, "--", "Cargo.toml", "Cargo.lock", ".cargo",
        "jetstreamer-horizon/Cargo.toml", "jetstreamer-utils/Cargo.toml")
    assert hashlib.sha256(git("show", f"{revision}:{SOURCE}")).hexdigest() == reference(ACTOR)["sha256"]
    return {"source": revision, "reader": plan["reader"], "compiled_paths": len(build["compiled_sources"])}


def check_terminal(plan, sealed):
    launch = bound(plan["producer_launch"])
    assert sealed["schema"] == "foundation-epoch229-hourly-demotion-terminal-v1"
    assert sealed["epoch"] == 229 and sealed["invocation_id"] == launch["invocation_id"]
    assert sealed["launch"] == plan["producer_launch"]
    assert sealed["publication_authorized"] is False and sealed["guard_drained"] is True
    assert sealed["terminal_checkpoint_verified"] is True and sealed["exit_status"] == 0
    assert sealed["protective_stop"] is None and sealed["private_output"]["path"] == plan["archive"]
    for key in ("pid1", "terminal_journal_tail", "vote_boundary_trace"):
        assert reference(sealed[key]["path"]) == sealed[key]
    lines = Path(sealed["terminal_journal_tail"]["path"]).read_text().splitlines()
    assert any(f"historical checkpoint slot={LAST} " in line and f"accounts_hash={ACCOUNTS_HASH} " in line
               and f"last_blockhash={TERMINAL_HASH} " in line and " complete=true " in line for line in lines)


def closed_inputs(plan):
    terminal_ref = reference(TERMINAL)
    sealed = bound(terminal_ref)
    check_terminal(plan, sealed)
    for unit in (PRODUCER, CONTROLLER, GUARD):
        manager = props(unit, "ActiveState,MainPID,ControlGroup,Job")
        if manager["ActiveState"] in ("active", "activating", "deactivating") or manager["Job"]:
            raise RetryFit(f"{unit} still owns its cgroup")
        assert manager["ActiveState"] in ("inactive", "failed")
        assert (manager["MainPID"], manager["ControlGroup"]) == ("0", "")
        assert not (Path("/sys/fs/cgroup/system.slice") / unit).exists()
    assert props(TIMER, "ActiveState,Job") == {"ActiveState": "inactive", "Job": ""}
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip().replace("-", "")
    success = {
        PRODUCER: helper["clean_success"](PRODUCER, sealed["invocation_id"], boot),
        CONTROLLER: helper["clean_success"](CONTROLLER, bound(plan["controller"])["owner"]["InvocationID"], boot),
    }
    artifact = sealed["private_output"]
    archive = Path(artifact["path"])
    info = archive.lstat()
    assert archive.resolve() == archive and info.st_nlink == 1
    assert stat.S_ISREG(info.st_mode) and info.st_uid == 0 and stat.S_IMODE(info.st_mode) == 0o400
    assert ident(info)["bytes"] == sealed["output_bytes"] > 0
    assert re.fullmatch("[0-9a-f]{64}", artifact["sha256"])
    return {"terminal": terminal_ref, "archive": artifact | {"identity": ident(info)},
            "pid1_success": success, "boot": boot, "publication_authorized": False}


def take_census():
    cadence = helper["CADENCE"]
    fields = helper["CADENCE_FIELDS"]
    manager = props(cadence, fields)
    if (manager["ActiveState"], manager["Job"], manager["Result"]) != ("inactive", "", "success"):
        raise RetryFit("standing cadence is closing")
    if helper["time_to_cadence"]() <= TIMEOUT + 90:
        raise RetryFit("wait for the next standing sample before this bounded verification")
    installation, release_ref, release = helper["live_release"](manager)
    folder = BASE / f"horizon262-foundation-roster-229-98977566-verify-{time.time_ns()}"
    result = subprocess.run([release["roster"]["path"], str(folder), "--active-census"],
                            capture_output=True, text=True, timeout=60)
    if result.returncode and any(gate in result.stderr for gate in
                                 ("Foundation cadence lock is busy", "stale/future evidence")):
        raise RetryFit(result.stderr.strip())
    result.check_returncode()
    census = reference(folder / "roster.json")
    assert json.loads(result.stdout) == census
    return cadence, fields, manager, installation, release_ref, census


def decide_fit(plan, closure, actor, snapshot):
    cadence, fields, manager, installation, release_ref, census = snapshot
    if props(cadence, fields) != manager or helper["time_to_cadence"]() <= TIMEOUT + 40:
        raise RetryFit("standing cadence changed since the native fit")
    assert reference(installation["path"]) == installation and reference(release_ref["path"]) == release_ref
    native = bound(census)
    shared = helper["support_tools"]()
    try:
        owners, guards, support, disk_charge, memory_charge = shared["live_scope"](
            native, {DISPATCH: (Path(actor["path"]), "owner", plan["proposed_evidence_bytes"])}
        )
        assert {PRODUCER, CONTROLLER, GUARD, UNIT}.isdisjoint(owners.keys() | guards)
        cpus = set(plan["proposed_cpus"])
        siblings = cpus | {cpu + 64 for cpu in cpus}
        for candidate in owners.values():
            mask = shared["cpus"](candidate["AllowedCPUs"])
            assert mask and not mask & siblings, candidate["Id"]
        for guard in guards:
            assert not shared["cpus"](props(guard, "AllowedCPUs")["AllowedCPUs"]) & siblings, guard
        for cpu in cpus:
            topology = Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list")
            assert shared["cpus"](topology.read_text()) == {cpu, cpu + 64}
        for task in Path("/proc").glob("[0-9]*/task/[0-9]*"):
            try:
                mask = os.sched_getaffinity(int(task.name))
                assert len(mask) == os.cpu_count() or not mask & siblings or not (task / "cmdline").read_bytes(), task
            except (FileNotFoundError, ProcessLookupError):
                continue
        cap = native["capacity"]
        assert cap["fits"] and cap["protected_226_suffix_state"] == "verified-closed"
        assert cap["inherited_non_guard_disk_bytes"] == 0
        assert STATE.stat().st_dev == closure["archive"]["identity"]["device"] == native["filesystem_device"]
        fs = os.statvfs(STATE)
        available = next(int(line.split()[1]) << 10 for line in Path("/proc/meminfo").read_text().splitlines()
                         if line.startswith("MemAvailable:"))
        ram = plan["proposed_memory_bytes"]
        margins = {
            "disk": min(fs.f_bavail * fs.f_frsize, cap["available_disk_bytes"]) -
                    cap["required_disk_bytes"] - disk_charge - plan["proposed_evidence_bytes"],
            "hard_ram": cap["host_total_memory_bytes"] - cap["required_hard_memory_bytes"] - memory_charge - ram,
            "live_ram": min(available, cap["available_memory_bytes"]) -
                        cap["required_remaining_memory_bytes"] - memory_charge - ram,
        }
        assert min(margins.values()) >= 0, margins
        shared["assert_same_running"](owners, native)
    except (AssertionError, KeyError) as error:
        raise RetryFit(f"fresh native fit rejected: {error!r}") from error
    return {"census": census, "release": release_ref, "owners": owners, "support": support, "margins": margins,
            "cpus": sorted(cpus), "memory_bytes": ram, "runtime_seconds": TIMEOUT}


def dispatch(plan):
    dispatch_owner = helper["verify_owner"](DISPATCH, "9", DISPATCH_RAM)
    if not TERMINAL.is_file():
        return {"state": "waiting", "terminal": str(TERMINAL)}
    if (STATE / "verified-drain.json").is_file():
        return reference(STATE / "verified-drain.json")
    terminal = bound(reference(TERMINAL))
    if terminal["terminal_checkpoint_verified"] is False:
        assert terminal["launch"] == plan["producer_launch"] and terminal["publication_authorized"] is False
        return publish(STATE / "replay-failed.json", {
            "state": "checkpoint-failed", "terminal": reference(TERMINAL),
            "trace": terminal["vote_boundary_trace"], "publication_authorized": False,
        })
    closure = closed_inputs(plan)
    reader = qualify_reader(plan)
    actor = publish(STATE / f"dispatch-{dispatch_owner['InvocationID']}.json",
                    {"owner": dispatch_owner, "publication_authorized": False})
    # The native census takes the cadence lock itself. Revalidate its owners
    # and sample under the lock before issuing the separate verifier admission.
    snapshot = take_census()
    with helper["cycle_lock"]():
        assert not (STATE / "admission.json").exists(), "existing admission requires exact reconciliation"
        helper["drained"](UNIT)
        fit = decide_fit(plan, closure, actor, snapshot)
        assert reference(TERMINAL) == closure["terminal"]
        admission = publish(STATE / "admission.json", {
            "plan": PLAN, "actor": reference(ACTOR), "closure": closure, "reader": reader,
            "fit": fit, "publication_authorized": False,
        })
        settings = (
            "AllowedCPUs=4-5", "CPUAffinity=4-5", "MemoryMax=5G", "MemorySwapMax=0", "TasksMax=64",
            f"RuntimeMaxSec={TIMEOUT}", f"OnSuccess={COLLECT}", "ProtectSystem=strict", "ProtectHome=read-only", "PrivateNetwork=yes",
            "NoNewPrivileges=yes", "UMask=0077", "OOMPolicy=kill", "Restart=no", "KillMode=control-group",
            "LimitFSIZE=24M", f"ReadWritePaths={STATE}", "CapabilityBoundingSet=CAP_DAC_OVERRIDE",
            "AmbientCapabilities=CAP_DAC_OVERRIDE",
        )
        command = ["systemd-run", "--quiet", "--service-type=exec", f"--unit={UNIT}",
                   *(f"--property={value}" for value in settings), "--",
                   "/usr/bin/python3", "-IB", str(ACTOR), "verify", admission["sha256"]]
        run(*command, timeout=20)
        for _ in range(80):
            if (STATE / "launch.json").exists():
                return reference(STATE / "launch.json")
            if props(UNIT, "ActiveState")["ActiveState"] in ("inactive", "failed"):
                break
            time.sleep(0.25)
        raise AssertionError("private verifier never bound its PID 1 invocation")


def collect():
    helper["drained"](UNIT)
    launch_ref = reference(STATE / "launch.json")
    launch = bound(launch_ref)
    result_ref = reference(STATE / "completion.json")
    completion = bound(result_ref)
    closure = bound(launch["admission"])["closure"]
    assert completion["full_poh_verified"] is True and completion["publication_authorized"] is False
    assert completion["launch"] == launch_ref and completion["archive"] == closure["archive"]
    success = helper["clean_success"](UNIT, launch["owner"]["InvocationID"], closure["boot"])
    return publish(STATE / "verified-drain.json", {
        "launch": launch_ref, "completion": result_ref, "producer_terminal": closure["terminal"],
        "pid1_success": success, "full_poh_verified": True, "publication_authorized": False,
    })


def verify(plan, admission_sha):
    owner = helper["verify_owner"](UNIT, "4-5", plan["proposed_memory_bytes"])
    assert os.sched_getaffinity(0) == set(plan["proposed_cpus"])
    admission_ref = {"path": str(STATE / "admission.json"), "sha256": admission_sha}
    admission = bound(admission_ref)
    assert admission["plan"] == PLAN and admission["actor"] == reference(ACTOR)
    assert admission["publication_authorized"] is False and min(admission["fit"]["margins"].values()) >= 0
    assert reference(plan["reader"]["path"]) == plan["reader"] == admission["reader"]["reader"]
    closure = admission["closure"]
    assert reference(TERMINAL) == closure["terminal"]
    launch = publish(STATE / "launch.json", {
        "admission": admission_ref, "owner": owner, "publication_authorized": False,
    })
    archive = closure["archive"]
    path = Path(archive["path"])
    assert str(path) == plan["archive"]
    stdout, stderr = STATE / "full.stdout", STATE / "full.stderr"
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC), "rb") as stream:
        assert ident(os.fstat(stream.fileno())) == archive["identity"]
        assert hashlib.file_digest(stream, "sha256").hexdigest() == archive["sha256"]
        with stdout.open("xb") as out, stderr.open("xb") as err:
            subprocess.run(plan["argv"], stdout=out, stderr=err, check=True, timeout=TIMEOUT - 40,
                           env={**os.environ, "RUST_MIN_STACK": str(plan["minimum_thread_stack_bytes"]),
                                "RAYON_NUM_THREADS": "2", "MALLOC_ARENA_MAX": "2"})
            for transcript in (out, err):
                transcript.flush()
                os.fsync(transcript.fileno())
        text = stdout.read_text()
        [blocks] = re.findall(r"^  blocks:\s+([0-9,]+)$", text, re.M)
        count = int(blocks.replace(",", ""))
        assert 0 < count <= plan["positions"]
        helper["verify_transcript"](text, {"positions": plan["positions"], "blocks": count,
                                           "skipped_slots": plan["positions"] - count,
                                           "last_slot": LAST, "terminal_blockhash": TERMINAL_HASH})
        assert ident(os.fstat(stream.fileno())) == ident(path.lstat()) == archive["identity"]
        assert reference(TERMINAL) == closure["terminal"]
    for transcript in (stdout, stderr):
        transcript.chmod(0o400)
    return publish(STATE / "completion.json", {
        "launch": launch, "archive": archive, "stdout": reference(stdout), "stderr": reference(stderr),
        "positions": plan["positions"], "blocks": count, "full_poh_verified": True,
        "publication_authorized": False,
    })


def main():
    assert __debug__ and os.geteuid() == 0
    os.umask(0o077)
    plan = ready_plan()
    match sys.argv[1:]:
        case ["qualify"]:
            result = {"reader": qualify_reader(plan), "plan": PLAN,
                      "terminal_present": TERMINAL.is_file(), "verification_admitted": False}
        case ["dispatch"]:
            result = dispatch(plan)
        case ["verify", digest]:
            result = verify(plan, digest)
        case ["collect"]:
            result = collect()
        case _:
            raise AssertionError("unknown epoch 229 verification action")
    print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    try:
        main()
    except RetryFit as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(75) from error
