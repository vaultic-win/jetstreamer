"""Admit and collect the private epoch 212 retained overlap."""

from hashlib import sha256
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import time


BASE = Path("/var/lib/jetstreamer")
STATE = BASE / "horizon212-91635541-private-overlap-v1"
BUILD = BASE / "horizon212-91635541-private-overlap-build-v1"
BUILD_RUN = BUILD / "retry-v2"
HELPER = BASE / "horizon212-91635541-private-verification-v1/dispatch-v2.py"
HELPER_SHA = "c07d3c22dc345023817301fe3870811d303984231039c4374187496dd542e1ba"
PEERS = Path("/home/ubuntu/.jetstreamer-private/epoch264-production-current.ttHlrBuH/combined-linked-controls-v6")
CHECKOUT = Path("/home/ubuntu/.jetstreamer-private/epoch212-91635541-overlap.NL4HKTMR/source")
COMPARATOR = BUILD / "output/horizon266-overlap-compare"
SOURCE = "tools/horizon266-overlap-compare/src/terminal/hourly212_91635541.rs"
SOURCE_SHA = "7fd9b8a2af70be8865a377547296cad2e4644a346917372c6dedc3f583bb06ba"
SCOPE = {"path": str(STATE / "scope.json"), "sha256": "1125c167ea47b2e795dcca862ef6d2888dfb38de238ffa6c7b48a8b66ad5832a"}
DRAIN = {"path": str(HELPER.parent / "verified-drain.json"), "sha256": "4946c9945bf33e86a5a08b9211d5c7cc90fab899ed7ca959f100808191829bd9"}
UNIT = "qa-foundation-212-91635541-private-overlap-v1.service"
BUILD_UNIT = "qa-foundation-212-91635541-private-overlap-build-v2.service"
COLLECT = "epoch212-91635541-overlap-collect-v1.service"
PREFIX = "foundation-epoch212-91635541-private-overlap"
ARGV = [str(COMPARATOR), "compare-hourly212-91635541-retained-overlap", DRAIN["sha256"]]
SAVE = {"stdout": STATE / "stdout.json", "stderr": STATE / "stderr.log"}
CPUS = {40, 41, 42, 43}
PHYSICAL = CPUS | {104, 105, 106, 107}
RAM, HOME, TIMEOUT, LOG = 32 << 30, 128 << 20, 3600, 8 << 20
NATIVE_OWNER_SOURCE = "tools/singleton211-launch/src/native262/foundation_roster/overlap212_91635541.rs"
NATIVE_OWNER_SHA = "323ea4296da3d995e711b53e5cc1d1ad4f08c533e1fa0b52d1ea64a60b7f64b6"
COLLECTOR_IMAGE = BASE / "horizon212-91635541-private-overlap-tools-v1/epoch212_91635541_overlap.py"


def boot_id():
    return Path("/proc/sys/kernel/random/boot_id").read_text().strip().replace("-", "")


def helper():
    assert HELPER.resolve() == HELPER and HELPER.lstat().st_uid == 0 and not HELPER.lstat().st_mode & 0o222
    assert sha256(HELPER.read_bytes()).hexdigest() == HELPER_SHA
    return runpy.run_path(str(HELPER))


def source_equivalence(build, tip):
    git = ["/usr/bin/git", "-c", f"safe.directory={CHECKOUT}", "-C", str(CHECKOUT)]
    env = {"PATH": "/usr/bin:/bin", "GIT_OPTIONAL_LOCKS": "0"}
    assert subprocess.check_output([*git, "rev-parse", "origin/account-updates"], env=env, text=True, timeout=15).strip() == tip
    subprocess.run([*git, "merge-base", "--is-ancestor", build["revision"], tip], env=env, check=True, timeout=15)
    for relative, digest in build["compiled_sources"].items():
        contents = subprocess.check_output([*git, "show", f"{tip}:{relative}"], env=env, timeout=15)
        assert sha256(contents).hexdigest() == digest, relative


def build_inputs(ops):
    ref, bound = ops["reference"], ops["bound"]
    launch_ref = ref(BUILD_RUN / "launch.json")
    launch = bound(launch_ref)
    admission_ref = ref(BUILD_RUN / "admission.json")
    assert launch["admission"] == admission_ref and launch["publication_authorized"] is False
    assert bound(admission_ref)["publication_authorized"] is False
    owner = launch["owner"]
    assert owner["Id"] == BUILD_UNIT
    build_ref = ref(BUILD / "output/build.json")
    build = bound(build_ref)
    artifact = ref(COMPARATOR)
    qualification = ref(BUILD / "output/qualification.json")
    assert build["schema"] == "foundation-epoch212-91635541-overlap-build-v1"
    assert build["admission"] == admission_ref and build["invocation_id"] == owner["InvocationID"]
    assert build["artifact"] == artifact and build["qualification"] == qualification
    assert build["compiled_sources"][SOURCE] == SOURCE_SHA and build["publication_authorized"] is False
    result = bound(qualification)
    scope = bound(SCOPE)
    assert result["schema"] == "foundation-epoch212-91635541-private-overlap-preflight-v1"
    assert result["epoch"] == 212 and result["successor_verification_drain"] == DRAIN
    for key in ("predecessor", "successor", "predecessor_archive", "successor_archive", "predecessor_order_witness"):
        assert result[key] == scope[key], key
    assert result["bank"] == scope["predecessor_bank"] and result["successor_bank_event"] == scope["successor_bank_event"]
    assert result["strict_overlap_verified"] is False and result["suffix_bytes_verified"] is False
    assert result["publication_authorized"] is False
    return launch_ref, owner, build_ref, build, qualification, artifact


def close_build(ops):
    launch_ref, owner, build_ref, _, qualification, artifact = build_inputs(ops)
    ops["drained"](BUILD_UNIT)
    cursor = ops["clean_success"](BUILD_UNIT, owner["InvocationID"], boot_id())
    return ops["publish"](BUILD / "verified-drain.json", {
        "schema": "foundation-epoch212-91635541-overlap-build-drain-v1", "launch": launch_ref,
        "result": build_ref, "qualification": qualification, "artifact": artifact,
        "invocation_id": owner["InvocationID"], "pid1_success_cursor": cursor,
        "publication_authorized": False,
    })


def exact_build(ops, tip):
    launch, owner, result, build, qualified, artifact = build_inputs(ops)
    closed = ops["reference"](BUILD / "verified-drain.json")
    evidence = ops["bound"](closed)
    assert evidence["schema"] == "foundation-epoch212-91635541-overlap-build-drain-v1"
    assert evidence["launch"] == launch and evidence["result"] == result and evidence["qualification"] == qualified
    assert evidence["artifact"] == artifact and evidence["invocation_id"] == owner["InvocationID"]
    assert evidence["publication_authorized"] is False and evidence["pid1_success_cursor"]
    source_equivalence(build, tip)
    return closed, artifact


def validate_result(result, scope, verification):
    assert result["schema"] == PREFIX + "-v1" and result["epoch"] == 212
    for key in ("predecessor", "successor", "predecessor_archive", "successor_archive", "predecessor_order_witness"):
        assert result[key] == scope[key], key
    assert result["predecessor_verification"] == scope["predecessor_full_poh"]
    assert result["successor_verification_drain"] == verification
    assert result["strict_overlap_accepted"] is True and result["publication_authorized"] is False
    assert result["bank"] == scope["predecessor_bank"] and result["successor_bank_event"] == scope["successor_bank_event"]
    for key in ("first", "last", "positions", "blocks"):
        assert result[key] == scope["retained_prefix"][key], key
        assert result["suffix"][key] == scope["proposed_suffix"][key], key
    suffix = result["suffix"]
    assert suffix["first"] == result["last"] + 1 and suffix["anchor_slot"] == result["last"]
    assert suffix["anchor_blockhash"] == result["bank"]["last_blockhash"]
    assert suffix["terminal_blockhash"] == "J1ENJgBHz2eMXYZYJ2ugBTvFNdZpNtEsXJSqJNr4m1Js"
    assert suffix["raw_write_start"] == scope["proposed_suffix"]["expected_raw_cursor"]
    assert type(suffix["raw_write_end_exclusive"]) is int and suffix["raw_write_end_exclusive"] > suffix["raw_write_start"]
    for record in (result, suffix):
        assert re.fullmatch(r"[0-9a-f]{64}", record["normalized_sha256"])


def collect(ops):
    ref, bound, props, publish = (ops[key] for key in ("reference", "bound", "props", "publish"))
    for retained in ("verified-drain.json", "failed-drain.json"):
        if (STATE / retained).is_file():
            return ref(STATE / retained)
    launch_ref = ref(STATE / "launch.json")
    launch = bound(launch_ref)
    book = bound(launch["admission"])
    assert launch["schema"] == PREFIX + "-launch-v1" and book["schema"] == PREFIX + "-admission-v1"
    assert launch["admission"] == ref(STATE / "admission.json") and launch["publication_authorized"] is False
    assert launch["owner"]["Id"] == book["unit"] == UNIT and book["argv"] == ARGV
    assert book["scope"] == SCOPE and book["verification_drain"] == DRAIN and book["publication_authorized"] is False
    assert book["comparator"] == ref(COMPARATOR) and book["build_drain"] == ref(BUILD / "verified-drain.json")
    scope = bound(SCOPE)
    bound(DRAIN)
    invocation = launch["owner"]["InvocationID"]
    assert re.fullmatch(r"[0-9a-f]{32}", invocation) and book["boot"] == boot_id()
    fields = "ActiveState,MainPID,ControlPID,ControlGroup,Job,Result"
    manager = props(UNIT, fields)
    assert manager["ActiveState"] in ("inactive", "failed")
    assert manager["MainPID"] == manager["ControlPID"] == "0" and manager["Job"] == manager["ControlGroup"] == ""
    assert not (Path("/sys/fs/cgroup/system.slice") / UNIT).exists()
    success = manager["Result"] == "success"
    if success:
        cursor = ops["clean_success"](UNIT, invocation, book["boot"])
    else:
        records = ops["run"]("/usr/bin/journalctl", "-b", "-n", "1", "--no-pager", "-o", "json", "_PID=1", "_UID=0",
                             f"UNIT={UNIT}", f"INVOCATION_ID={invocation}", f"UNIT_RESULT={manager['Result']}",
                             "MESSAGE_ID=d9b373ed55a64feb8242e02dbe79a49c")
        event = json.loads(records)
        assert event["_BOOT_ID"] == book["boot"] and event["UNIT"] == UNIT and event["INVOCATION_ID"] == invocation
        cursor = event["__CURSOR"]
    for path in SAVE.values():
        assert path.lstat().st_uid == 0 and path.stat().st_size <= LOG
        ref(path, sealed=False)
        with path.open("rb") as stream:
            os.fchmod(stream.fileno(), 0o400)
            os.fsync(stream.fileno())
    stdout, stderr = (ref(SAVE[key]) for key in ("stdout", "stderr"))
    evidence = {"launch": launch_ref, "scope": SCOPE, "verification_drain": DRAIN, "result": stdout,
                "stderr": stderr, "pid1_cursor": cursor, "manager": manager, "publication_authorized": False}
    if success:
        try:
            validate_result(bound(stdout), scope, DRAIN)
        except (AssertionError, ValueError, KeyError, TypeError) as error:
            evidence.update(validation_error=f"{type(error).__name__}: {error}")
            success = False
    else:
        mismatch = re.search(r"normalized event mismatch at slot (\d+)", SAVE["stderr"].read_text(errors="replace"))
        if mismatch:
            evidence["first_mismatch_slot"] = int(mismatch[1])
    stage = "verified-drain" if success else "failed-drain"
    evidence.update(schema=f"{PREFIX}-{stage}-v1", strict_overlap_accepted=success)
    return publish(STATE / f"{stage}.json", evidence)


def live_fit(ops, geometry, census):
    ref, bound, props = (ops[key] for key in ("reference", "bound", "props"))
    policy, compiler_admit = PEERS / "peer-policy.py", PEERS / "admit.py"
    assert ref(policy)["sha256"] == "2337e794a845dc1113628ca8946f2fb2b66ad2953ddab719dab87cdb2fbbad3a"
    assert ref(compiler_admit)["sha256"] == "bd83023257012ca91060056d3d466ae60947fa05e009f2bc22c787985ff61820"
    running, delayed = runpy.run_path(str(policy))["execution_scope"](geometry, props)
    peers = runpy.run_path(str(compiler_admit))["support_bindings"](running())
    native = bound(census)
    owners, guards, supplement, extra_disk, extra_ram = geometry["live_scope"](native, peers)
    parked = dict(delayed)
    closed = {UNIT, BUILD_UNIT, "qa-foundation-212-91635541-private-verification-v1.service",
              "qa-foundation-212-91628579-strict-overlap-v2.service", "qa-foundation-212-91628579-boundary-witness-v1.service",
              "horizon-qualify-212-hourly-91635541-v2.service", "epoch212-hourly-91635541-terminal-v2.service"}
    assert closed.isdisjoint(owners.keys() | guards)
    for name in owners.keys() | guards:
        owner = owners[name] if name in owners else props(name, "AllowedCPUs")
        mask = geometry["cpus"](owner["AllowedCPUs"])
        assert mask and not mask & PHYSICAL, name
    for cpu in CPUS:
        topo = Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list")
        assert geometry["cpus"](topo.read_text()) == {cpu, cpu + 64}
    for task in Path("/proc").glob("[0-9]*/task/[0-9]*"):
        try:
            affinity = os.sched_getaffinity(int(task.name))
            if len(affinity) != os.cpu_count() and affinity & PHYSICAL:
                assert not (task / "cmdline").read_bytes(), task
        except (FileNotFoundError, ProcessLookupError):
            pass
    cap = native["capacity"]
    assert cap["fits"] and cap["protected_226_suffix_state"] == "verified-closed"
    assert cap["candidate_total_memory_bytes"] == cap["candidate_disk_bytes"] == 0
    assert cap["inherited_non_guard_disk_bytes"] == 0
    assert STATE.stat().st_dev == native["filesystem_device"]
    fs = os.statvfs(STATE)
    available = next(int(row.split()[1]) << 10 for row in Path("/proc/meminfo").read_text().splitlines()
                     if row.startswith("MemAvailable:"))
    margins = {
        "home": min(fs.f_bavail * fs.f_frsize, cap["available_disk_bytes"]) - cap["required_disk_bytes"] - extra_disk - HOME,
        "hard_ram": cap["host_total_memory_bytes"] - cap["required_hard_memory_bytes"] - extra_ram - RAM,
        "live_ram": min(available, cap["available_memory_bytes"]) - cap["required_remaining_memory_bytes"] - extra_ram - RAM,
    }
    assert min(margins.values()) >= 0, margins
    protect = BASE / "horizon229-98977565-token-trial-fleet-v1/owners.py"
    assert ref(protect)["sha256"] == "6804365dc50c87b08ea7170602f5987358c6ad37d0517b47993a1be2c781faeb"
    turnover = runpy.run_path(str(protect))["protect_296_turnover"]({f"{key}_bytes": metric for key, metric in margins.items()}, owners)
    assert min(turnover.values()) >= 0, turnover
    geometry["assert_same_running"](owners, native)
    assert parked == delayed
    return {"margins": margins, "owners": owners, "parked_dispatchers": parked, "supplemental": supplement,
            "periodic_guards": sorted(guards), "protected_296_turnover_margins": turnover}


def owner_enrollment(ops, release):
    enrollment = release.get("overlap212_91635541_owner_build")
    if enrollment is None:
        enrollment = ops["reference"](STATE / "owner-enrollment.json")
    build = ops["bound"](enrollment)
    assert build["schema"] == "foundation-epoch212-91635541-overlap-owner-build-v1"
    assert build["roster"] == release["roster"] and build["publication_authorized"] is False
    assert build["compiled_sources"][NATIVE_OWNER_SOURCE] == NATIVE_OWNER_SHA
    assert build["fixtures_passed"] is True
    return enrollment


def launch(ops, geometry, admission):
    run, props, publish = (ops[key] for key in ("run", "props", "publish"))
    collector = props(COLLECT, "LoadState,ActiveState,ExecStart")
    assert collector["LoadState"] == "loaded" and collector["ActiveState"] == "inactive"
    assert f"argv[]=/usr/bin/python3 -IB {COLLECTOR_IMAGE} collect ;" in collector["ExecStart"]
    assert ops["reference"](COLLECTOR_IMAGE)["sha256"] == ops["reference"](Path(__file__).resolve())["sha256"]
    settings = (
        "AllowedCPUs=40-43", "CPUAffinity=40-43", "MemoryMax=32G", "MemorySwapMax=0", "TasksMax=64",
        f"RuntimeMaxSec={TIMEOUT}", f"OnSuccess={COLLECT}", f"OnFailure={COLLECT}",
        "PrivateNetwork=yes", "ProtectSystem=strict", "ProtectHome=read-only", f"ReadWritePaths={STATE}",
        "NoNewPrivileges=yes", "UMask=0077", "OOMPolicy=kill", "Restart=no", "KillMode=control-group",
        "LimitFSIZE=8M", "CapabilityBoundingSet=CAP_DAC_OVERRIDE", "AmbientCapabilities=CAP_DAC_OVERRIDE",
        f"StandardOutput=append:{SAVE['stdout']}", f"StandardError=append:{SAVE['stderr']}",
    )
    run("/usr/bin/systemd-run", "--quiet", "--service-type=exec", f"--unit={UNIT}",
        *(f"--property={option}" for option in settings), "--", *ARGV, timeout=20)
    owner = geometry["props"](UNIT)
    process = Path("/proc") / owner["MainPID"]
    pid = int(owner["MainPID"])
    assert owner["Id"] == UNIT and owner["ActiveState"] == "active" and pid > 0
    assert re.fullmatch(r"[0-9a-f]{32}", owner["InvocationID"])
    assert owner["ControlGroup"] == f"/system.slice/{UNIT}"
    assert (owner["AllowedCPUs"], owner["MemoryMax"], owner["MemorySwapMax"]) == ("40-43", str(RAM), "0")
    effective = props(UNIT, "RuntimeMaxUSec,PrivateNetwork,LimitFSIZE,OnSuccess,OnFailure,ProtectHome,ProtectSystem")
    assert effective == {"RuntimeMaxUSec": "1h", "PrivateNetwork": "yes", "LimitFSIZE": str(LOG),
                         "OnSuccess": COLLECT, "OnFailure": COLLECT, "ProtectHome": "read-only", "ProtectSystem": "strict"}
    assert os.sched_getaffinity(pid) == CPUS and (process / "exe").samefile(COMPARATOR)
    assert (process / "cmdline").read_bytes() == b"\0".join(os.fsencode(argument) for argument in ARGV) + b"\0"
    assert (process / "cgroup").read_text().strip() == f"0::{owner['ControlGroup']}"
    cgroup = Path("/sys/fs/cgroup") / owner["ControlGroup"].lstrip("/")
    assert (cgroup / "memory.max").read_text().strip() == str(RAM)
    assert (cgroup / "memory.swap.max").read_text().strip() == "0"
    ticks = int((process / "stat").read_text().rsplit(")", 1)[1].split()[19])
    assert geometry["props"](UNIT) == owner
    return publish(STATE / "launch.json", {"schema": PREFIX + "-launch-v1", "admission": admission,
                   "owner": owner, "process_start_ticks": ticks, "publication_authorized": False})


def admit(ops, tip, execute):
    bound, ref, props = (ops[key] for key in ("bound", "reference", "props"))
    verified = bound(DRAIN)
    scope = bound(SCOPE)
    assert verified["publication_authorized"] is False and scope["successor_drain"] == DRAIN
    assert scope["comparison_admitted"] is False and scope["publication_authorized"] is False
    build, comparator = exact_build(ops, tip)
    assert not any((STATE / name).exists() for name in ("admission.json", "launch.json", "stdout.json", "stderr.log"))
    service = ops["CADENCE"]
    fields = ops["CADENCE_FIELDS"]
    manager = props(service, fields)
    assert (manager["ActiveState"], manager["Job"], manager["Result"]) == ("inactive", "", "success")
    install, release_ref, release = ops["live_release"](manager)
    enrolled = "overlap212_91635541_owner_build" in release or (STATE / "owner-enrollment.json").is_file()
    enrollment = owner_enrollment(ops, release) if execute or enrolled else None
    folder = BASE / f"horizon262-foundation-roster-212-overlap-run-{time.time_ns()}"
    command = [release["roster"]["path"], str(folder), "--active-census-ready-226"]
    native = json.loads(subprocess.check_output(command, text=True, timeout=75))
    assert native == ref(folder / "roster.json")
    with ops["cycle_lock"]():
        assert props(service, fields) == manager and ops["live_release"](manager) == (install, release_ref, release)
        assert ops["time_to_cadence"]() > 60
        geometry = ops["support_tools"]()
        ops["drained"](UNIT)
        fit = live_fit(ops, geometry, native)
        record = {"schema": PREFIX + "-admission-v1", "unit": UNIT, "argv": ARGV,
                  "census": native, "scope": SCOPE, "verification_drain": DRAIN, "build_drain": build, "comparator": comparator,
                  "ram_bytes": RAM, "home_bytes": HOME, "cpus": sorted(CPUS), "runtime_seconds": TIMEOUT,
                  "owner_enrollment": enrollment, "installation": install, "release": release_ref,
                  "boot": boot_id(), "publication_authorized": False, "admission_issued": execute, **fit}
        assert props(service, fields) == manager and ops["time_to_cadence"]() > 60
        if not execute:
            return record
        assert enrollment is not None
        sealed = ops["publish"](STATE / "admission.json", record)
        return launch(ops, geometry, sealed)


def main():
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    ops = helper()
    match sys.argv[1:]:
        case ["close-build"]:
            outcome = close_build(ops)
        case ["collect"]:
            outcome = collect(ops)
        case [action, tip] if action in ("review", "start") and re.fullmatch(r"[0-9a-f]{40}", tip):
            outcome = admit(ops, tip, execute=action == "start")
        case _:
            raise SystemExit("use close-build, collect, review <current tip>, or start <current tip>")
    print(json.dumps(outcome, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
