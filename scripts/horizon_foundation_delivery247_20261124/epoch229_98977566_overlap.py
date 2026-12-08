"""Dispatch the private epoch 229 comparison from the drained full PoH receipt."""

from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

BASE = Path("/var/lib/jetstreamer")
POH = BASE / "horizon229-98977566-trace-verification-v1"
STATE = BASE / "horizon229-98977566-trace-overlap-v1"
BUILD = {
    "path": str(BASE / "horizon229-98977566-private-overlap-build-v1/verified-drain.json"),
    "sha256": "f0025d76d64ea43cf51b674764e400ccd7834afc33e6b7d90fef8095305d38bc",
}
VERIFY = POH / "dispatch.py"
VERIFY_DRAIN = POH / "verified-drain.json"
ACTOR = Path(__file__).resolve()
SOURCE = "scripts/horizon_foundation_delivery247_20261124/epoch229_98977566_overlap.py"
DISPATCH = "qa-foundation-229-98977566-trace-overlap-dispatch-v1.service"
UNIT = "qa-foundation-229-98977566-trace-overlap-v1.service"
COLLECT = "qa-foundation-229-98977566-trace-overlap-collect-v1.service"
CPUS = {4, 5}
RAM = 16 << 30
DISK = 64 << 20
TIMEOUT = 3300
INVOCATION = "f39d7f526fbd4eac9e1645fa4a9df383"
ROSTER_SOURCE = "tools/singleton211-launch/src/native262/foundation_roster/trace_overlap229.rs"
ROSTER_SHA = "e18ab1ef8b7f4d47cfce1aa1d380dc2dcf6cefc00d27e1012e41acdc3a49849a"

assert sha256(VERIFY.read_bytes()).hexdigest() == "ac55de99dd2f2f6729b80d599eaec0456ed28a69d7cee9a26ec65b798608ab7f"
poh = runpy.run_path(str(VERIFY))
common = poh["helper"]
ref, bound, publish, props, run = (common[name] for name in ("reference", "bound", "publish", "props", "run"))
RetryFit = common["RetryFit"]


def qualify_binary(require_installed=True):
    drain = bound(BUILD)
    assert drain["schema"] == "foundation-epoch229-98977566-overlap-build-drain-v1"
    build = bound(drain["build"])
    binary = drain["artifact"]
    path = Path(binary["path"])
    assert path == Path(BUILD["path"]).parent / "output/horizon266-overlap-compare"
    assert ref(path) == build["artifacts"]["horizon266-overlap-compare"] == binary
    assert build["publication_authorized"] is drain["publication_authorized"] is False
    assert build["invocation_id"] == drain["invocation_id"] and drain["pid1_success_cursor"]
    git = common["git"]
    tip = git("rev-parse", "origin/account-updates").decode().strip()
    revision = build["revision"]
    git("merge-base", "--is-ancestor", revision, tip)
    for name, digest in build["compiled_sources"].items():
        assert sha256(git("show", f"{revision}:{name}")).hexdigest() == digest, name
    if require_installed:
        assert sha256(git("show", f"{tip}:{SOURCE}")).hexdigest() == ref(ACTOR)["sha256"]
    return binary


def closed_inputs():
    closure = poh["closed_inputs"](poh["ready_plan"]())
    verification = ref(VERIFY_DRAIN)
    drain = bound(verification)
    assert drain["producer_terminal"] == closure["terminal"]
    assert drain["full_poh_verified"] is True and drain["publication_authorized"] is False
    assert drain["launch"] == ref(POH / "launch.json") and drain["completion"] == ref(POH / "completion.json")
    launch = bound(drain["launch"])
    assert launch["owner"]["Id"] == poh["UNIT"]
    common["drained"](poh["UNIT"])
    assert common["clean_success"](poh["UNIT"], launch["owner"]["InvocationID"], closure["boot"]) == drain["pid1_success"]
    return closure, verification


def census():
    cadence, fields = common["CADENCE"], common["CADENCE_FIELDS"]
    before = props(cadence, fields)
    if (before["ActiveState"], before["Job"], before["Result"]) != ("inactive", "", "success"):
        raise RetryFit("standing cadence is closing")
    installation, release_ref, release = common["live_release"](before)
    build = bound(bound(release["build_drain"])["build"])
    assert build["artifacts"]["horizon-native262-foundation-roster"] == release["roster"]
    if build["compiled_sources"].get(ROSTER_SOURCE) != ROSTER_SHA:
        raise RetryFit("standing roster has not enrolled the exact epoch 229 comparison")
    folder = BASE / f"horizon262-foundation-roster-229-98977566-overlap-{time.time_ns()}"
    result = subprocess.run([release["roster"]["path"], str(folder), "--active-census"],
                            capture_output=True, text=True, timeout=70)
    if result.returncode and any(reason in result.stderr for reason in
                                 ("lock is busy", "stale/future evidence", "changed across")):
        raise RetryFit(result.stderr.strip())
    result.check_returncode()
    roster = ref(folder / "roster.json")
    assert json.loads(result.stdout) == roster
    return before, installation, release_ref, roster


def admit(closure, verification, binary, dispatch, snapshot):
    before, installation, release, roster = snapshot
    if props(common["CADENCE"], common["CADENCE_FIELDS"]) != before:
        raise RetryFit("standing cadence changed")
    assert ref(installation["path"]) == installation and ref(release["path"]) == release
    native = bound(roster)
    support = common["support_tools"]()
    try:
        owners, guards, extra, disk, ram = support["live_scope"](
            native, {DISPATCH: (Path(dispatch["path"]), "owner", DISK)}
        )
        assert {poh["PRODUCER"], poh["CONTROLLER"], poh["UNIT"], UNIT}.isdisjoint(owners)
        twins = CPUS | {cpu + 64 for cpu in CPUS}
        for unit, owner in owners.items():
            assert owner["AllowedCPUs"] and not support["cpus"](owner["AllowedCPUs"]) & twins, unit
        for guard in guards:
            assert not support["cpus"](props(guard, "AllowedCPUs")["AllowedCPUs"]) & twins, guard
        for cpu in CPUS:
            topology = Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list")
            assert support["cpus"](topology.read_text()) == {cpu, cpu + 64}
        for task in Path("/proc").glob("[0-9]*/task/[0-9]*"):
            try:
                affinity = os.sched_getaffinity(int(task.name))
                assert len(affinity) == os.cpu_count() or not affinity & twins or not (task / "cmdline").read_bytes(), task
            except (FileNotFoundError, ProcessLookupError):
                continue
        cap = native["capacity"]
        assert cap["fits"] and cap["protected_226_suffix_state"] == "verified-closed"
        assert cap["inherited_non_guard_disk_bytes"] == 0
        assert STATE.stat().st_dev == native["filesystem_device"] == closure["archive"]["identity"]["device"]
        fs = os.statvfs(STATE)
        available = next(int(row.split()[1]) << 10 for row in Path("/proc/meminfo").read_text().splitlines()
                         if row.startswith("MemAvailable:"))
        margins = {
            "home": min(fs.f_bavail * fs.f_frsize, cap["available_disk_bytes"]) - cap["required_disk_bytes"] - disk - DISK,
            "hard_ram": cap["host_total_memory_bytes"] - cap["required_hard_memory_bytes"] - ram - RAM,
            "live_ram": min(available, cap["available_memory_bytes"]) - cap["required_remaining_memory_bytes"] - ram - RAM,
        }
        assert min(margins.values()) >= 0, margins
        support["assert_same_running"](owners, native)
    except (AssertionError, KeyError) as error:
        raise RetryFit(f"fresh comparison fit refused: {error!r}") from error

    terminal = closure["terminal"]
    assert ref(terminal["path"]) == terminal and ref(VERIFY_DRAIN) == verification
    argv = [binary["path"], "compare-229-98977566-trace-retained-overlap",
            terminal["sha256"], verification["sha256"]]
    return publish(STATE / "admission.json", {
        "schema": "foundation-epoch229-98977566-trace-overlap-admission-v1",
        "unit": UNIT, "roster": roster, "terminal": terminal, "verification": verification,
        "binary": binary, "argv": argv, "cpus": sorted(CPUS), "memory_bytes": RAM, "disk_bytes": DISK,
        "runtime_seconds": TIMEOUT, "margins": margins, "actor": ref(ACTOR), "release": release,
        "installation": installation, "support": extra, "boot": closure["boot"], "publication_authorized": False,
    })


def dispatch():
    owner = common["verify_owner"](DISPATCH, "9", 1 << 30)
    if not VERIFY_DRAIN.is_file():
        return {"state": "waiting", "receipt": str(VERIFY_DRAIN)}
    if (STATE / "verified-drain.json").is_file():
        return ref(STATE / "verified-drain.json")
    assert not (STATE / "admission.json").exists(), "existing admission requires exact reconciliation"
    closure, verification = closed_inputs()
    binary = qualify_binary()
    actor = publish(STATE / f"dispatch-{owner['InvocationID']}.json",
                    {"owner": owner, "publication_authorized": False})
    snapshot = census()
    with common["cycle_lock"]():
        common["drained"](UNIT)
        assert not (STATE / "admission.json").exists()
        admission = admit(closure, verification, binary, actor, snapshot)
        argv = bound(admission)["argv"]
        settings = (
            "AllowedCPUs=4-5", "CPUAffinity=4-5", "MemoryMax=16G", "MemorySwapMax=0",
            "TasksMax=64", f"RuntimeMaxSec={TIMEOUT}", f"OnSuccess={COLLECT}", "PrivateNetwork=yes",
            "ProtectSystem=strict", "ProtectHome=read-only", f"ReadWritePaths={STATE}",
            "NoNewPrivileges=yes", "UMask=0077", "OOMPolicy=kill", "Restart=no", "KillMode=control-group",
            "LimitFSIZE=8M", "CapabilityBoundingSet=CAP_DAC_OVERRIDE", "AmbientCapabilities=CAP_DAC_OVERRIDE",
            f"StandardOutput=append:{STATE / 'stdout.json'}", f"StandardError=append:{STATE / 'stderr.log'}",
        )
        run("systemd-run", "--quiet", "--service-type=exec", f"--unit={UNIT}",
            *(f"--property={setting}" for setting in settings), "--", *argv, timeout=20)
        owner_fields = "Id,InvocationID,MainPID,ControlGroup,AllowedCPUs,MemoryMax,MemorySwapMax"
        live = props(UNIT, owner_fields)
        pid = live["MainPID"]
        process = Path("/proc") / pid
        assert live["Id"] == UNIT and live["InvocationID"] and int(pid) > 0
        assert live["ControlGroup"] == f"/system.slice/{UNIT}"
        assert (process / "cgroup").read_text().strip() == f"0::{live['ControlGroup']}"
        assert live["AllowedCPUs"] == "4-5" and live["MemoryMax"] == str(RAM) and live["MemorySwapMax"] == "0"
        assert set(os.sched_getaffinity(int(pid))) == CPUS
        assert (process / "exe").samefile(binary["path"])
        assert (process / "cmdline").read_bytes() == b"\0".join(os.fsencode(item) for item in argv) + b"\0"
        group = Path("/sys/fs/cgroup") / live["ControlGroup"].lstrip("/")
        assert (group / "memory.max").read_text().strip() == str(RAM)
        assert (group / "memory.swap.max").read_text().strip() == "0"
        fields = (process / "stat").read_text().rsplit(")", 1)[1].split()
        assert fields and props(UNIT, owner_fields) == live
        return publish(STATE / "launch.json", {
            "schema": "foundation-epoch229-98977566-trace-overlap-launch-v1",
            "admission": admission, "owner": live, "process_start_ticks": int(fields[19]),
            "publication_authorized": False,
        })


def collect():
    launch_ref = ref(STATE / "launch.json")
    launch = bound(launch_ref)
    admission = bound(launch["admission"])
    assert launch["owner"]["Id"] == admission["unit"] == UNIT
    common["drained"](UNIT)
    invocation = launch["owner"]["InvocationID"]
    cursor = common["clean_success"](UNIT, invocation, admission["boot"])
    closure, verification = closed_inputs()
    assert admission["verification"] == verification and admission["terminal"] == closure["terminal"]
    assert ref(admission["binary"]["path"]) == admission["binary"]
    stdout, stderr = STATE / "stdout.json", STATE / "stderr.log"
    for path in (stdout, stderr):
        path.chmod(0o400)
    output = ref(stdout)
    result = bound(output)
    assert result["schema"] == "foundation-epoch229-98977566-trace-private-retained-overlap-v1"
    assert (result["epoch"], result["first_slot"], result["last_slot"], result["positions"]) == (229, 98_939_267, 98_970_796, 31_530)
    assert result["successor_invocation"] == INVOCATION and result["successor_terminal"] == closure["terminal"]
    assert result["successor_verifier_drain"] == verification
    assert result["original_epoch_root_still_required"] is True and result["publication_authorized"] is False
    return publish(STATE / "verified-drain.json", {
        "schema": "foundation-epoch229-98977566-trace-overlap-drain-v1", "launch": launch_ref,
        "verification": verification, "result": output, "stderr": ref(stderr), "pid1_success_cursor": cursor,
        "publication_authorized": False,
    })


def main():
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    match sys.argv[1:]:
        case ["qualify"]:
            result = {"binary": qualify_binary(), "ready": VERIFY_DRAIN.is_file(), "publication_authorized": False}
        case ["qualify-source"]:
            result = {"binary": qualify_binary(require_installed=False), "ready": VERIFY_DRAIN.is_file()}
        case ["dispatch"]:
            result = dispatch()
        case ["collect"]:
            result = collect()
        case _:
            raise AssertionError("unknown epoch 229 overlap action")
    print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    try:
        main()
    except RetryFit as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(75) from None
