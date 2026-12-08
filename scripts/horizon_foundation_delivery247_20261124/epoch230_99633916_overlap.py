"""Admit the retained epoch 230 comparison after the original full-PoH drain."""

import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import time

BASE = Path("/var/lib/jetstreamer")
POH = BASE / "horizon230-99633916-private-verification-v1"
STATE = BASE / "horizon230-99633916-private-overlap-v1"
BUILD = BASE / "horizon230-99633916-private-overlap-build-v2"
ACTOR = Path(__file__).resolve()
DISPATCH_IMAGE = STATE / "dispatch-manifest-recovery.py"
VERIFY = POH / "dispatch-manifest-recovery.py"
VERIFY_SHA = "31a29cd03b461025b8034a78d401b4da778dd9a6ca9f5299c8355bebddb947e2"
SOURCE = "scripts/horizon_foundation_delivery247_20261124/epoch230_99633916_overlap.py"
ROSTER_SOURCE = "tools/singleton211-launch/src/native262/foundation_roster/overlap230_99633916.rs"
COMPARATOR_SOURCE = "tools/horizon266-overlap-compare/src/terminal/hourly230_99633916.rs"
COMPARATOR_SHA = "64350fb3d70cf944d3188ad68954d26f63d94985468d8c40960fdd3752df73b0"
PREFIX = "foundation-epoch230-99633916-private-overlap"
COMMAND = "compare-hourly230-99633916-retained-overlap"
UNIT = "qa-foundation-230-99633916-private-overlap-v1.service"
DISPATCH = "qa-foundation-230-99633916-overlap-dispatch-v1.service"
COLLECT = "qa-foundation-230-99633916-overlap-collect-v1.service"
CPUS, SIBLINGS = {26, 27}, {90, 91}
RAM, DISK, TIMEOUT = 16 << 30, 64 << 20, 55 * 60
SUPPORT_CPU, SUPPORT_RAM = "63", 1 << 30
SUPPORT_SIBLING = 127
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
    ("qa-foundation-266-115114663-verification-dispatch-v1.service",
     "foundation-266-through-115114663-full-poh-v1.service",
     BASE / "horizon266-through-115114663-full-poh-v1"),
)
OWNER_FIELDS = "Id,ActiveState,InvocationID,MainPID,ControlGroup,AllowedCPUs,MemoryMax,MemorySwapMax"
PRIOR_COMPARISON = {
    "path": str(BASE / "horizon230-99625903-retained-overlap-prospect-v1/comparison-v2/verified-drain.json"),
    "sha256": "1e1cff2190c0b2bfe0975948f2269c01fa12af2b83197f01516e64b4e674858f",
}


def helpers():
    info = VERIFY.lstat()
    assert VERIFY.resolve() == VERIFY and info.st_uid == 0 and not info.st_mode & 0o222
    assert hashlib.sha256(VERIFY.read_bytes()).hexdigest() == VERIFY_SHA
    poh = runpy.run_path(str(VERIFY))
    return poh, poh["load_helpers"]()


def file_sha(data):
    return hashlib.sha256(data).hexdigest()


def qualify_binary(common, require_installed):
    ref, bound, git = (common[name] for name in ("reference", "bound", "git"))
    drain_ref = ref(BUILD / "verified-drain.json")
    drain = bound(drain_ref)
    assert drain["schema"] == "foundation-epoch230-99633916-overlap-build-drain-v2"
    assert drain["build"] == ref(BUILD / "output/build.json")
    build = bound(drain["build"])
    artifact = drain["artifact"]
    assert artifact == build["artifacts"]["horizon266-overlap-compare"] == ref(BUILD / "output/horizon266-overlap-compare")
    assert build["publication_authorized"] is drain["publication_authorized"] is False
    assert build["invocation_id"] == drain["invocation_id"] and drain["pid1_success_cursor"]
    assert re.fullmatch("[0-9a-f]{32}", drain["invocation_id"])
    tip = git("rev-parse", "origin/account-updates").decode().strip()
    revision = build["revision"]
    git("merge-base", "--is-ancestor", revision, tip)
    sources = build["compiled_sources"]
    assert sources[COMPARATOR_SOURCE] == COMPARATOR_SHA
    for name, digest in sources.items():
        assert file_sha(git("show", f"{revision}:{name}")) == digest, name
    if require_installed:
        assert ACTOR == DISPATCH_IMAGE
        assert file_sha(git("show", f"{tip}:{SOURCE}")) == ref(ACTOR)["sha256"]
    return artifact, drain_ref


def validate_poh(poh, closure, drain, launch, result, admission):
    assert drain["producer_terminal"] == closure["terminal"]
    assert drain["full_poh_verified"] is True and drain["publication_authorized"] is False
    assert drain["pid1_success_cursor"]
    owner = launch["owner"]
    assert owner["Id"] == poh["UNIT"] and re.fullmatch("[0-9a-f]{32}", owner["InvocationID"])
    assert launch["publication_authorized"] is admission["publication_authorized"] is False
    assert admission["closure"] == closure and admission["plan"] == poh["PLAN"]
    assert result["schema"] == poh["RESULT_SCHEMA"] and result["epoch"] == 230
    assert result["preparation"] == poh["PLAN"] and result["launch"] == drain["launch"]
    assert result["producer_invocation"] == poh["INVOCATION"]
    assert result["verifier_invocation"] == owner["InvocationID"]
    assert (result["positions"], result["blocks"]) == (poh["POSITIONS"], poh["BLOCKS"])
    assert result["verified"] is result["full_poh_verified"] is True
    assert result["publication_authorized"] is False
    assert all(result[key] == closure[key] for key in ("terminal", "archive", "manifest"))


def closed_inputs(poh, common):
    ref, bound = (common[name] for name in ("reference", "bound"))
    plan, _, profile, anchor = poh["ready_plan"](common)
    drain_ref = ref(POH / "verified-drain.json")
    drain = bound(drain_ref)
    terminal_ref = drain["producer_terminal"]
    assert terminal_ref["path"] in (str(poh["TERMINAL"]), str(poh["RECOVERED"]))
    assert terminal_ref == ref(terminal_ref["path"])
    closure = poh["closed_inputs"](common, plan, profile, anchor, terminal_ref)
    assert drain["launch"] == ref(POH / "launch.json")
    assert drain["completion"] == ref(POH / "completion.json")
    launch = bound(drain["launch"])
    result = bound(drain["completion"])
    assert launch["admission"] == ref(POH / "admission.json")
    validate_poh(poh, closure, drain, launch, result, bound(launch["admission"]))
    common["drained"](poh["UNIT"])
    invocation = launch["owner"]["InvocationID"]
    assert common["clean_success"](poh["UNIT"], invocation, closure["boot"]) == drain["pid1_success_cursor"]
    bound(PRIOR_COMPARISON)
    return closure, drain_ref


def take_census(common):
    cadence, fields = common["CADENCE"], common["CADENCE_FIELDS"]
    before = common["props"](cadence, fields)
    if (before["ActiveState"], before["Job"], before["Result"]) != ("inactive", "", "success"):
        raise common["RetryFit"]("standing cadence is closing")
    installation, release_ref, release = common["live_release"](before)
    bound, ref = common["bound"], common["reference"]
    build = bound(bound(release["build_drain"])["build"])
    assert build["artifacts"]["horizon-native262-foundation-roster"] == release["roster"]
    expected = file_sha(common["git"]("show", f"origin/account-updates:{ROSTER_SOURCE}"))
    if build["compiled_sources"].get(ROSTER_SOURCE) != expected:
        raise common["RetryFit"]("standing roster has not enrolled the exact epoch 230 comparison")
    folder = BASE / f"horizon262-foundation-roster-230-99633916-overlap-{time.time_ns()}"
    result = subprocess.run(
        [release["roster"]["path"], str(folder), "--active-census"], capture_output=True, text=True, timeout=75,
    )
    if result.returncode and any(gate in result.stderr for gate in
                                 ("lock is busy", "stale/future evidence", "changed across")):
        raise common["RetryFit"](result.stderr.strip())
    result.check_returncode()
    census = ref(folder / "roster.json")
    assert json.loads(result.stdout) == census
    return before, installation, release_ref, census


def fit_margins(capacity, filesystem, available, extra_disk, extra_ram):
    assert capacity["fits"] is True, "native capacity does not fit"
    assert capacity["inherited_non_guard_disk_bytes"] == 0, "native capacity still includes inherited disk"
    margins = {
        "home": min(filesystem, capacity["available_disk_bytes"]) - capacity["required_disk_bytes"] - extra_disk - DISK,
        "hard_ram": capacity["host_total_memory_bytes"] - capacity["required_hard_memory_bytes"] - extra_ram - RAM,
        "live_ram": min(available, capacity["available_memory_bytes"]) - capacity["required_remaining_memory_bytes"] - extra_ram - RAM,
    }
    assert min(margins.values()) >= 0, margins
    return margins


def suffix_226_binding(roster, bound):
    capacity = roster["capacity"]
    state = capacity["protected_226_suffix_state"]
    if state == "verified-closed":
        return None
    assert state == "outside-quote", f"epoch 226 suffix is {state}"
    assert capacity["pending_suffix226_disk_bytes"] == capacity["pending_suffix226_memory_bytes"] == 0
    for key in ("active_delivery_226_claim", "active_suffix_226_registration", "active_assembly_226_registration",
                "active_verification_226_launch", "active_holding_226_launch"):
        assert roster[key] is None, key
    fleet_ref = roster["fleet"]
    fleet = bound(fleet_ref, sealed=False)
    [pair] = [row for row in fleet["inventory"]["entries"] if row["epoch"] == 226]
    assert pair["state"] == "ready-pair" and pair["archive_length"] > 0, "epoch 226 lacks the authenticated ready pair"
    digest = pair["sidecar_sha256"]
    assert pair["archive_metadata_sha256"] == digest
    assert isinstance(digest, str) and re.fullmatch("[0-9a-f]{64}", digest)
    return fleet_ref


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


def execution_scope(tools, props):
    """Use the sealed owner validator for units that currently have an execution."""
    delayed = {}
    raw_running = tools["running"]

    def running():
        units = raw_running()
        parked = {}
        for dispatcher, _, _ in CLOSED_CHECKPOINT_PEERS:
            owner = units.get(dispatcher)
            if not owner or (owner["ActiveState"], owner["MainPID"], owner["ControlGroup"]) != ("activating", "0", ""):
                continue
            info = props(dispatcher, "ActiveState,SubState,MainPID,ControlPID,ControlGroup,Job,InvocationID")
            if info == {"ActiveState": "activating", "SubState": "auto-restart", "MainPID": "0",
                        "ControlPID": "0", "ControlGroup": "", "Job": "", "InvocationID": owner["InvocationID"]}:
                assert not (Path("/sys/fs/cgroup/system.slice") / dispatcher).exists(), dispatcher
                parked[dispatcher] = info
                del units[dispatcher]
        delayed.clear()
        delayed.update(parked)
        return units

    # Both helpers use the same globals in this private, runpy-loaded module.
    tools["live_scope"].__globals__["running"] = running
    return running, delayed


def admit(poh, common, closure, verification, binary, build_drain, dispatch, snapshot):
    props, ref, bound, publish = (common[name] for name in ("props", "reference", "bound", "publish"))
    before, installation, release, census = snapshot
    if props(common["CADENCE"], common["CADENCE_FIELDS"]) != before:
        raise common["RetryFit"]("standing cadence changed after the native census")
    assert ref(installation["path"]) == installation and ref(release["path"]) == release
    roster = bound(census)
    support_tools = common["support_tools"]()
    try:
        suffix_proof = suffix_226_binding(roster, bound)
        running, delayed = execution_scope(support_tools, props)
        bindings = support_bindings(dispatch, running())
        owners, guards, support, extra_disk, extra_ram = support_tools["live_scope"](roster, bindings)
        parked = dict(delayed)
        closed = {poh[key] for key in ("PRODUCER", "WATCHER", "CONTROLLER", "GUARD", "UNIT")} | {UNIT}
        assert closed.isdisjoint(owners.keys() | guards), "epoch 230 predecessor, guard or PoH still owns a live unit"
        cpulist = support_tools["cpus"]
        support_cpu = int(SUPPORT_CPU)
        support_physical = {support_cpu, SUPPORT_SIBLING}
        excluded = CPUS | SIBLINGS | support_physical
        for unit, owner in owners.items():
            mask = cpulist(owner["AllowedCPUs"])
            if unit == DISPATCH:
                assert mask == {support_cpu}, unit
            else:
                assert mask and not mask & excluded, unit
        for unit in guards:
            assert not cpulist(props(unit, "AllowedCPUs")["AllowedCPUs"]) & excluded, unit
        for cpu in CPUS:
            topology = Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list")
            assert cpulist(topology.read_text()) == {cpu, cpu + 64}
        topology = Path(f"/sys/devices/system/cpu/cpu{support_cpu}/topology/thread_siblings_list")
        assert cpulist(topology.read_text()) == support_physical
        dispatch_pid = owners[DISPATCH]["MainPID"]
        for task in Path("/proc").glob("[0-9]*/task/[0-9]*"):
            try:
                mask = os.sched_getaffinity(int(task.name))
                if task.parents[1].name == dispatch_pid:
                    assert mask == {support_cpu}, task
                    continue
                assert len(mask) == os.cpu_count() or not mask & excluded or not (task / "cmdline").read_bytes(), task
            except (FileNotFoundError, ProcessLookupError):
                continue
        assert STATE.stat().st_dev == roster["filesystem_device"] == closure["archive"]["identity"]["device"], "filesystem identity changed"
        fs = os.statvfs(STATE)
        available = next(int(line.split()[1]) << 10 for line in Path("/proc/meminfo").read_text().splitlines()
                         if line.startswith("MemAvailable:"))
        margins = fit_margins(roster["capacity"], fs.f_bavail * fs.f_frsize, available, extra_disk, extra_ram)
        support_tools["assert_same_running"](owners, roster)
        assert parked == delayed, "a parked checkpoint dispatch changed during the fit"
    except (AssertionError, FileNotFoundError, KeyError, ValueError) as error:
        raise common["RetryFit"](f"fresh epoch 230 comparison fit refused: {error!r}") from error

    terminal = closure["terminal"]
    assert ref(terminal["path"]) == terminal and ref(POH / "verified-drain.json") == verification
    if suffix_proof:
        assert ref(suffix_proof["path"], sealed=False) == suffix_proof
    argv = [binary["path"], COMMAND, verification["sha256"]]
    return publish(STATE / "admission.json", {
        "schema": PREFIX + "-admission-v1", "unit": UNIT, "roster": census,
        "terminal": terminal, "verification": verification, "build_drain": build_drain,
        "binary": binary, "argv": argv, "cpus": sorted(CPUS), "memory_bytes": RAM, "disk_bytes": DISK,
        "runtime_seconds": TIMEOUT, "margins": margins, "actor": ref(ACTOR), "release": release,
        "installation": installation, "support": support, "parked_dispatches": parked,
        "ready_226_fleet": suffix_proof, "boot": closure["boot"], "publication_authorized": False,
    })


def launch(common, admission):
    bound, publish, props, run = (common[name] for name in ("bound", "publish", "props", "run"))
    book = bound(admission)
    settings = (
        "AllowedCPUs=26-27", "CPUAffinity=26-27", "MemoryMax=16G", "MemorySwapMax=0",
        "TasksMax=64", f"RuntimeMaxSec={TIMEOUT}", f"OnSuccess={COLLECT}", "PrivateNetwork=yes",
        "ProtectSystem=strict", "ProtectHome=read-only", f"ReadWritePaths={STATE}",
        "NoNewPrivileges=yes", "UMask=0077", "OOMPolicy=kill", "Restart=no", "KillMode=control-group",
        "LimitFSIZE=8M", "CapabilityBoundingSet=CAP_DAC_OVERRIDE", "AmbientCapabilities=CAP_DAC_OVERRIDE",
        f"StandardOutput=append:{STATE / 'stdout.json'}", f"StandardError=append:{STATE / 'stderr.log'}",
    )
    run("systemd-run", "--quiet", "--service-type=exec", f"--unit={UNIT}",
        *(f"--property={setting}" for setting in settings), "--", *book["argv"], timeout=20)
    owner = props(UNIT, OWNER_FIELDS)
    assert (owner["Id"], owner["ActiveState"], owner["ControlGroup"]) == (UNIT, "active", f"/system.slice/{UNIT}")
    pid = int(owner["MainPID"])
    assert pid > 0 and re.fullmatch("[0-9a-f]{32}", owner["InvocationID"])
    assert (owner["AllowedCPUs"], owner["MemoryMax"], owner["MemorySwapMax"]) == ("26-27", str(RAM), "0")
    effective = props(UNIT, "RuntimeMaxUSec,PrivateNetwork,LimitFSIZE,OnSuccess")
    assert (effective["RuntimeMaxUSec"], effective["PrivateNetwork"], effective["LimitFSIZE"]) == ("55min", "yes", str(8 << 20))
    assert effective["OnSuccess"] == COLLECT
    assert os.sched_getaffinity(pid) == CPUS
    process = Path("/proc") / str(pid)
    assert (process / "cgroup").read_text().strip() == f"0::{owner['ControlGroup']}"
    assert (process / "exe").samefile(book["binary"]["path"])
    assert (process / "cmdline").read_bytes() == b"\0".join(os.fsencode(arg) for arg in book["argv"]) + b"\0"
    group = Path("/sys/fs/cgroup") / owner["ControlGroup"].lstrip("/")
    assert (group / "memory.max").read_text().strip() == str(RAM)
    assert (group / "memory.swap.max").read_text().strip() == "0"
    fields = (process / "stat").read_text().rsplit(")", 1)[1].split()
    assert props(UNIT, OWNER_FIELDS) == owner
    return publish(STATE / "launch.json", {
        "schema": PREFIX + "-launch-v1", "admission": admission, "owner": owner,
        "process_start_ticks": int(fields[19]), "publication_authorized": False,
    })


def dispatch(poh, common):
    owner = common["verify_owner"](DISPATCH, SUPPORT_CPU, SUPPORT_RAM)
    ref, publish = common["reference"], common["publish"]
    if not (POH / "verified-drain.json").is_file():
        return {"state": "waiting", "receipt": str(POH / "verified-drain.json")}
    if (STATE / "verified-drain.json").is_file():
        return ref(STATE / "verified-drain.json")
    require_empty_attempt()
    closure, verification = closed_inputs(poh, common)
    try:
        artifact, build_drain = qualify_binary(common, require_installed=True)
    except FileNotFoundError as error:
        raise common["RetryFit"](f"comparator build or receipt is pending: {error.filename}") from error
    actor = publish(STATE / f"dispatch-{owner['InvocationID']}.json",
                    {"owner": owner, "publication_authorized": False})
    snapshot = take_census(common)
    with common["cycle_lock"]():
        require_empty_attempt()
        common["drained"](UNIT)
        admission = admit(poh, common, closure, verification, artifact, build_drain, actor, snapshot)
        return launch(common, admission)


def require_empty_attempt():
    for member in ("admission.json", "launch.json", "stdout.json", "stderr.log"):
        assert not (STATE / member).exists(), "existing comparison attempt requires reconciliation"


def validate_result(result, closure, verification, prior):
    assert result["schema"] == PREFIX + "-v1"
    assert (result["epoch"], result["first"], result["last"], result["positions"], result["blocks"]) == (
        230, 99_603_084, 99_625_903, 22_820, 21_200,
    )
    assert result["successor"] == closure["terminal"]
    assert result["successor_verification_drain"] == verification
    assert result["prior_comparison"] == PRIOR_COMPARISON
    assert result["predecessor"] == prior["successor"] and result["predecessor_verification"] == prior["successor_verification"]
    assert result["strict_overlap_accepted"] is True and result["publication_authorized"] is False
    assert re.fullmatch("[0-9a-f]{64}", result["normalized_sha256"])


def collect(poh, common):
    ref, bound, publish = (common[name] for name in ("reference", "bound", "publish"))
    launch_ref = ref(STATE / "launch.json")
    completed = bound(launch_ref)
    assert completed["schema"] == PREFIX + "-launch-v1" and completed["publication_authorized"] is False
    assert completed["admission"] == ref(STATE / "admission.json")
    admission = bound(completed["admission"])
    assert admission["schema"] == PREFIX + "-admission-v1" and admission["publication_authorized"] is False
    assert completed["owner"]["Id"] == admission["unit"] == UNIT
    common["drained"](UNIT)
    invocation = completed["owner"]["InvocationID"]
    cursor = common["clean_success"](UNIT, invocation, admission["boot"])
    closure, verification = closed_inputs(poh, common)
    assert admission["verification"] == verification and admission["terminal"] == closure["terminal"]
    assert ref(admission["binary"]["path"]) == admission["binary"]
    assert ref(BUILD / "verified-drain.json") == admission["build_drain"]
    stdout, stderr = STATE / "stdout.json", STATE / "stderr.log"
    result = bound(ref(stdout, sealed=False), sealed=False)
    assert result["successor_verification"] == bound(verification)["completion"]
    prior = bound(bound(PRIOR_COMPARISON)["completion"])
    validate_result(result, closure, verification, prior)
    for path in (stdout, stderr):
        with path.open("rb") as output:
            os.fchmod(output.fileno(), 0o400)
            os.fsync(output.fileno())
    return publish(STATE / "verified-drain.json", {
        "schema": PREFIX + "-drain-v1", "launch": launch_ref, "verification": verification,
        "result": ref(stdout), "stderr": ref(stderr), "pid1_success_cursor": cursor,
        "publication_authorized": False,
    })


def main():
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    poh, common = helpers()
    try:
        match sys.argv[1:]:
            case ["qualify"]:
                binary, drain = qualify_binary(common, require_installed=False)
                result = {"binary": binary, "build_drain": drain, "ready": (POH / "verified-drain.json").is_file()}
            case ["dispatch"]:
                result = dispatch(poh, common)
            case ["collect"]:
                result = collect(poh, common)
            case _:
                raise AssertionError("unknown epoch 230 overlap action")
    except common["RetryFit"] as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(75) from None
    print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
