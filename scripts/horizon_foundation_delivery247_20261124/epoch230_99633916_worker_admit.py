"""Admit the epoch 230 worker after a successful Foundation observation."""
import fcntl
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import runpy
import stat
import subprocess
import sys
import time

BASE = Path("/var/lib/jetstreamer")
KIT = BASE / "horizon230-99633916-retained-worker-preparation-v1"
HELPER = BASE / "horizon224-231-retained-overlap-actors-v1/overlap-v16.py"
HELPER_SHA = "31ac82e5f96ad654a896247001e468921e248a45a7a30e171794613e169b5f0b"
RELEASE = BASE / "horizon264-114079612-retained-split-fleet-v1/acceptance.json"
RELEASE_SHA = "6c85188d6f90f1666c06a06cbe3ba4fcb8a409b8dc1c6eb264425abaa318517e"
RECIPE_SHA = "fefcb00bdbe5bd253bd16366750c54c014c32d3a5b999ab757fb47e9f2fd3ac1"
UNIT = "qa-foundation-230-99633916-retained-worker-build-v1.service"
DISPATCH = "checkpoint-foundation-230-99633916-worker.service"
ADMISSION = "foundation-epoch230-99633916-retained-worker-build-admission-v1"
SCRIPT = "scripts/horizon_foundation_delivery247_20261124/epoch230_99633916_worker_admit.py"
CPU_SET = {56, 57}
PHYSICAL_CPUS = CPU_SET | {120, 121}
HOME, RAM, RUNTIME, CLEARANCE = 64 << 20, 24 << 30, 690, 65
MIN_SAMPLE = 851
PREFIX = Path("/home/ubuntu/.codex/diagnostics")
WATCHER = "epoch231-99934488-retained-terminal-v1.service"
STATE231 = BASE / "horizon231-99934488-retained-runtime-v1"
STATE264 = BASE / "horizon264-114079612-retained-split-v1"
INCUMBENTS = {
    "231": ("horizon-qualify-checkpoint-continuation-231-99934488-retained-v1.service", STATE231),
    "264": ("horizon-qualify-264-114079612-retained-split-v1.service", STATE264),
}
CADENCE_FIELDS = "ActiveState,Job,ExecStart,Result,InvocationID,ExecMainExitTimestampMonotonic"


class Waiting(Exception):
    """The standing cadence should try another eligible window."""


def checksum(path):
    with Path(path).open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def check_inputs(ops, kit, require_deployment):
    ref, bound = ops["ref"], ops["bound"]
    release_ref = {"path": str(RELEASE), "sha256": RELEASE_SHA}
    release = bound(release_ref)
    assert release["schema"] == "foundation-epoch264-114079612-retained-split-fleet-release-v1"
    assert release["binding"] == release["cadence_entry"] == ref(release["binding"]["path"])
    qualification = bound(release["qualification"])
    assert qualification["same_cutoff_equivalent"]
    assert qualification["roster"] == release["roster"] == ref(release["roster"]["path"])
    assert not release["publication_authorized"] and not qualification["admission_issued"]

    recipe_path = kit / "recipe.json"
    assert checksum(recipe_path) == RECIPE_SHA
    recipe = json.loads(recipe_path.read_bytes())
    recipe_ref = {"path": str(recipe_path), "sha256": RECIPE_SHA}
    assert recipe["schema"] == "foundation-epoch230-99633916-retained-worker-recipe-v1"
    assert recipe["replay_admitted"] is recipe["publication_authorized"] is recipe["worker_qualified"] is False
    terms = recipe["admission_terms"]
    assert (terms["unit"], terms["home_bytes"], terms["ram_bytes"], terms["runtime_maximum_seconds"],
            terms["cadence_margin_from_prior_seconds"], terms["logical_cpus"]) == (UNIT, HOME, RAM, RUNTIME, CLEARANCE, 2)
    for name, digest in recipe["files"].items():
        expected = {"path": str(kit / name), "sha256": digest}
        assert checksum(kit / name) == digest
        if require_deployment:
            assert ref(kit / name) == expected and not (kit / name).stat().st_mode & 0o222
    if require_deployment:
        assert ref(recipe_path) == recipe_ref and not recipe_path.stat().st_mode & 0o222
        assert kit.resolve() == kit and kit.stat().st_uid == 0 and not kit.stat().st_mode & 0o022
        output = kit / "output"
        assert output.resolve() == output and output.is_dir() and output.stat().st_uid == 1000
        assert stat.S_IMODE(output.stat().st_mode) == 0o700
    source = recipe["source"]
    assert checksum(source["path"]) == source["sha256"]
    scope = json.loads(Path(source["path"]).read_bytes())
    assert (scope["epoch"], scope["first_slot"], scope["last_slot"]) == (230, 99_603_084, 99_633_916)
    assert scope["exact_source_revision"] == recipe["revision"] and scope["new_snapshot_payload_bytes"] == 0
    assert scope["replay_admitted"] is scope["publication_authorized"] is False
    drain = bound(scope["predecessor_verification_drain"])
    assert drain["pid1_success_cursor"] and bound(drain["completion"])["full_poh_verified"]
    overlap_drain = bound(scope["predecessor_overlap_drain"])
    assert overlap_drain["pid1_success_cursor"] and overlap_drain["completion"] == scope["predecessor_strict_overlap"]
    for commit in (recipe["revision"], recipe["worker_control_revision"]):
        subprocess.run(["runuser", "-u", "ubuntu", "--", "/usr/bin/git", "-C", recipe["tree"],
                        "merge-base", "--is-ancestor", commit, "origin/account-updates"], check=True)
    if require_deployment:
        tracked = subprocess.check_output(
            ["runuser", "-u", "ubuntu", "--", "/usr/bin/git", "-C", recipe["tree"],
             "show", f"origin/account-updates:{SCRIPT}"],
        )
        assert sha256(tracked).hexdigest() == checksum(Path(__file__).resolve())
    return release_ref, release, recipe_ref, recipe


def window(ops, release):
    props, run = ops["props"], ops["run"]
    cadence = props(ops["CADENCE"], CADENCE_FIELDS)
    if cadence["ActiveState"] != "inactive" or cadence["Job"] or cadence["Result"] != "success":
        raise Waiting("standing Foundation observation has not finished successfully")
    if release["cadence_entry"]["path"] + " run ;" not in cadence["ExecStart"]:
        raise Waiting("the standing cadence moved to a different qualified release")
    timer = props(ops["TIMER"], "ActiveState,InvocationID")
    if timer != {"ActiveState": "active", "InvocationID": ops["TIMER_IID"]}:
        raise Waiting("the standing timer identity changed")
    tick = run("busctl", "get-property", "org.freedesktop.systemd1",
               "/org/freedesktop/systemd1/unit/foundation_2dpublication_2dcadence_2dv222_2etimer",
               "org.freedesktop.systemd1.Timer", "NextElapseUSecMonotonic")
    remaining = int(tick.split()[1]) / 1e6 - time.monotonic()
    if remaining <= RUNTIME + CLEARANCE:
        raise Waiting(f"next cadence is in {remaining:.1f}s, build needs more than {RUNTIME + CLEARANCE}s")
    return cadence, int(tick.split()[1])


def standing_sample(ops, roster):
    bound = ops["bound"]
    completion = roster["completion"]
    path = Path(completion["path"])
    stem = path.parent.name.removeprefix("horizon-foundation-seven-lane-v")
    if path.parent.parent != PREFIX or path.name != "completion.json" or not stem.isdecimal():
        raise Waiting("native census lacks a Foundation standing completion")
    if int(stem) < MIN_SAMPLE:
        raise Waiting(f"native census still uses standing sample v{stem}, need at least v{MIN_SAMPLE}")
    accepted = bound(completion)
    assert accepted["observer"] == roster["observer"] and accepted["fleet"] == roster["fleet"]
    fleet = bound(roster["fleet"], sealed=False)
    assert (fleet["first_epoch"], fleet["last_epoch"]) == (201, 300)
    assert fleet["observer_sha256"] == roster["observer"]["sha256"]
    return accepted, fleet


def protected(ops, roster):
    props, ref, bound = ops["props"], ops["ref"], ops["bound"]
    owners = {name: props(name) for name in roster["owners"]}
    if any(actor != {key: roster["owners"][name]["systemd"][key] for key in actor}
           for name, actor in owners.items()):
        raise Waiting("a protected owner changed during the census")
    for epoch, (unit, state) in INCUMBENTS.items():
        registration_ref = ref(state / "cadence-registration.json")
        registration = bound(registration_ref)
        assert registration["unit"] == unit
        if unit in owners:
            assert roster[f"active_hourly_{epoch}_registration"] == registration_ref
            assert owners[unit]["InvocationID"] == registration["invocation_id"]
            assert owners[unit]["MainPID"] == str(registration["main_pid"])
            guard = roster["periodic_guards"][epoch]
            assert guard["producer"]["InvocationID"] == registration["invocation_id"]
            assert guard["plan"] == registration["guard_plan"]
            continue
        terminal_path = state / "terminal.json"
        if not terminal_path.is_file():
            raise Waiting(f"epoch {epoch} is missing from the census without a terminal receipt")
        terminal = bound(ref(terminal_path))
        if (terminal["invocation_id"] != registration["invocation_id"] or
                not terminal["producer_drained"] or not terminal["guard_drained"]):
            raise Waiting(f"epoch {epoch} producer or guard has not proven drain")
        manager = props(unit, "ActiveState,MainPID,ControlGroup,Job")
        if manager["ActiveState"] not in {"inactive", "failed"} or manager["MainPID"] != "0" or manager["ControlGroup"] or manager["Job"]:
            raise Waiting(f"epoch {epoch} manager has an undrained producer")
    guards = {}
    for guard in roster["periodic_guards"].values():
        if props(guard["timer"], "ActiveState,InvocationID,Unit") != {
            "ActiveState": "active", "InvocationID": guard["timer_invocation_id"], "Unit": guard["unit"],
        }:
            raise Waiting(f"guard timer changed during census: {guard['timer']}")
        guards[guard["unit"]] = props(guard["unit"], "AllowedCPUs")
    return owners, guards


def live_support(ops, owners, guards):
    props, ref, bound = ops["props"], ops["ref"], ops["bound"]
    lines = ops["run"]("systemctl", "list-units", "--type=service", "--state=running,activating",
                       "--plain", "--no-pager", "--no-legend").splitlines()
    units = {line.split()[0] for line in lines if line.startswith((
        "epoch", "qa-", "horizon-", "foundation-", "archive-", "jetstreamer-", "gent-foundation",
    ))}
    units.update(line.split()[0] for line in lines if line.startswith("checkpoint-foundation-264-114079612-first-progress.service"))
    units.discard(DISPATCH)
    try:
        support = ops["supplemental"](units - {WATCHER}, owners, guards)
    except AssertionError as problem:
        raise Waiting(f"a live supplemental owner needs an exact receipt: {problem}") from problem
    dispatcher = props(DISPATCH)
    if dispatcher["ActiveState"] == "active":
        assert dispatcher["InvocationID"] == os.environ["INVOCATION_ID"]
        assert (dispatcher["MemoryMax"], dispatcher["MemorySwapMax"]) == (str(512 << 20), "0")
        support[DISPATCH] = {"owner": dispatcher, "disk_bytes": 0}
    if WATCHER in units - owners.keys():
        binding = ref(STATE231 / "terminal-watcher.json")
        receipt = bound(binding)
        actor = props(WATCHER)
        assert receipt["registration"] == ref(STATE231 / "cadence-registration.json")
        assert receipt["unit"] == WATCHER and receipt["publication_authorized"] is False
        if not all(actor[key] == value for key, value in receipt["watcher"].items()):
            raise Waiting("epoch 231 terminal watcher changed after its receipt")
        assert (actor["AllowedCPUs"], actor["MemoryMax"], actor["MemorySwapMax"]) == (
            "9", str(2 << 30), "0",
        )
        support[WATCHER] = {"owner": actor, "disk_bytes": 64 << 20, "receipt": binding}
    return support


def margins(cap, live_home_bytes, support):
    extra_home = HOME + sum(row["disk_bytes"] for row in support.values())
    extra_ram = RAM + sum(int(row["owner"]["MemoryMax"]) for row in support.values())
    return {
        "home": min(cap["available_disk_bytes"], live_home_bytes) - cap["required_disk_bytes"] - extra_home,
        "hard_ram": cap["host_total_memory_bytes"] - cap["required_hard_memory_bytes"] - extra_ram,
        "live_ram": cap["available_memory_bytes"] - cap["required_remaining_memory_bytes"] - extra_ram,
    }


def available_cpu(ops, owners, guards, support):
    cpus = ops["cpus"]
    actors = (*owners.values(), *guards.values(), *(row["owner"] for row in support.values()))
    if any(not cpus(actor["AllowedCPUs"]).isdisjoint(PHYSICAL_CPUS) for actor in actors):
        raise Waiting("a protected owner uses the requested cores or their SMT siblings")
    for cpu in CPU_SET:
        path = Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list")
        assert cpus(path.read_text()) == {cpu, cpu + 64}
    for path in Path("/proc").glob("[0-9]*/task/[0-9]*"):
        try:
            mask = os.sched_getaffinity(int(path.name))
            if len(mask) != os.cpu_count() and not mask.isdisjoint(PHYSICAL_CPUS) and (path / "cmdline").read_bytes():
                raise Waiting(f"candidate cores have an affine task at {path}")
        except (FileNotFoundError, ProcessLookupError):
            continue


def admit(ops, inputs):
    release_ref, release, recipe_ref, recipe = inputs
    ref, bound, props, run, seal = (ops[key] for key in ("ref", "bound", "props", "run", "seal"))
    before = window(ops, release)
    dest = BASE / f"horizon262-foundation-roster-230-99633916-worker-{time.time_ns()}"
    census = subprocess.run([release["roster"]["path"], str(dest), "--active-census"],
                            capture_output=True, text=True, timeout=75)
    if census.returncode:
        if any(term in census.stderr for term in ("lock is busy", "changed across", "stale/future evidence")):
            raise Waiting(census.stderr.strip())
        raise RuntimeError(census.stderr.strip())
    quote = json.loads(census.stdout)
    assert quote == ref(dest / "roster.json")
    roster = bound(quote)
    _, fleet = standing_sample(ops, roster)
    cap = roster["capacity"]
    assert not roster["admission_issued"] and not roster["publication_authorized"]
    if not cap["fits"]:
        raise Waiting(f"incumbent capacity is short: {quote}")
    if cap["protected_226_suffix_state"] != "verified-closed":
        assert cap["protected_226_suffix_state"] == "outside-quote"
        assert cap["pending_suffix226_disk_bytes"] == cap["pending_suffix226_memory_bytes"] == 0
        assert all(roster[key] is None for key in (
            "active_delivery_226_claim", "active_suffix_226_registration",
            "active_assembly_226_registration", "active_verification_226_launch", "active_holding_226_launch",
        ))
        [pair] = [row for row in fleet["inventory"]["entries"] if row["epoch"] == 226]
        assert pair["state"] == "ready-pair" and pair["sidecar_sha256"] == pair["archive_metadata_sha256"]
    with (ops["CONTROL"] / "cycle.lock").open("rb") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as problem:
            raise Waiting("standing observation holds the operation lock") from problem
        if window(ops, release) != before or not 0 <= time.time() - roster["recorded_unix_seconds"] < 90:
            raise Waiting("the cadence or capacity census changed before admission")
        owners, guards = protected(ops, roster)
        support = live_support(ops, owners, guards)
        available_cpu(ops, owners, guards, support)
        fs = os.statvfs(KIT)
        assert KIT.stat().st_dev == roster["filesystem_device"]
        headroom = margins(cap, fs.f_bavail * fs.f_frsize, support)
        if min(headroom.values()) < 0:
            raise Waiting(f"protected compiler margins {headroom} from {quote}")
        assert props(UNIT, "LoadState,ActiveState,Job") == {"LoadState": "not-found", "ActiveState": "inactive", "Job": ""}
        assert ref(RELEASE) == release_ref and ref(recipe_ref["path"]) == recipe_ref
        assert not list((KIT / "output").iterdir())
        actor, preflight = (ref(KIT / name) for name in ("build.sh", "preflight.py"))
        assert (actor["sha256"], preflight["sha256"]) == (recipe["files"]["build.sh"], recipe["files"]["preflight.py"])
        if window(ops, release) != before:
            raise Waiting("the cadence changed before starting the compiler")
        admission = seal(KIT / "admission.json", {
            "schema": ADMISSION, "release": release_ref, "standing_completion": roster["completion"],
            "cadence_invocation_id": before[0]["InvocationID"], "next_cutoff_monotonic_usec": before[1],
            "census": quote, "guards": roster["periodic_guards"], "support": support, "margins": headroom,
            "recipe": recipe_ref, "actor": actor, "preflight": preflight, "cpus": sorted(CPU_SET),
            "ram_bytes": RAM, "home_bytes": HOME, "revision": recipe["revision"],
            "replay_admitted": False, "publication_authorized": False,
        })
        settings = (
            "AllowedCPUs=56-57", "CPUAffinity=56-57", f"MemoryMax={RAM}", "MemorySwapMax=0",
            "TasksMax=160", f"RuntimeMaxSec={RUNTIME}", "ProtectSystem=strict", "ProtectHome=read-only",
            "PrivateNetwork=yes", "NoNewPrivileges=yes", "UMask=0077", "OOMPolicy=kill", "Restart=no",
            "KillMode=control-group", "User=ubuntu", "Group=ubuntu",
            "TemporaryFileSystem=/tmp:size=8G,noswap,mode=1777", f"ReadWritePaths={KIT / 'output'}",
            f"LoadCredential=admission.json:{admission['path']}",
            f"StandardOutput=append:{KIT / 'build.log'}", f"StandardError=append:{KIT / 'build.log'}",
        )
        run("systemd-run", "--quiet", "--service-type=exec", "--unit=" + UNIT,
            *("--property=" + rule for rule in settings), "--", "/usr/bin/bash", actor["path"])
        owner = props(UNIT)
        assert owner["InvocationID"] and owner["AllowedCPUs"] == "56-57"
        assert int(owner["MemoryMax"]) == RAM and owner["MemorySwapMax"] == "0"
        return seal(KIT / "launch.json", {"admission": admission, "owner": owner})


def finish(ops, launch_ref, recipe_ref, recipe):
    props, bound, seal = (ops[key] for key in ("props", "bound", "seal"))
    launch = bound(launch_ref)
    owner = launch["owner"]
    admission = bound(launch["admission"])
    assert admission["recipe"] == recipe_ref and owner["Id"] == UNIT
    deadline = time.monotonic() + RUNTIME + 20
    while props(UNIT, "ActiveState")["ActiveState"] in {"active", "activating", "deactivating"}:
        assert time.monotonic() < deadline
        time.sleep(5)
    _, cursor = ops["closed"](UNIT, owner["InvocationID"])

    def artifact(name):
        path = KIT / "output" / name
        assert path.resolve() == path
        with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), "rb") as stream:
            info = os.fstat(stream.fileno())
            assert stat.S_ISREG(info.st_mode) and info.st_uid == 1000
            if name == "worker.json" and stat.S_IMODE(info.st_mode) == 0o600:
                os.fchmod(stream.fileno(), 0o400)
                os.fsync(stream.fileno())
            assert not os.fstat(stream.fileno()).st_mode & 0o222
            return {"path": str(path), "sha256": file_digest(stream, "sha256").hexdigest()}

    build_record = artifact("worker.json")
    proof = json.loads(Path(build_record["path"]).read_bytes())
    worker = artifact(recipe["package"])
    native_tests = artifact("native-tests.txt")
    assert proof["schema"] == "foundation-epoch230-99633916-retained-worker-build-v1"
    assert proof["invocation_id"] == owner["InvocationID"] and proof["source"] == recipe["revision"]
    assert proof["admission_sha256"] == launch["admission"]["sha256"] and proof["recipe_sha256"] == recipe_ref["sha256"]
    assert proof["source_manifest_sha256"] == recipe["files"]["source.SHA256SUMS"]
    assert proof["features"] == recipe["features"] and proof["backend"] == recipe["backend"]
    assert proof["worker_sha256"] == worker["sha256"] and proof["worker_bytes"] == Path(worker["path"]).stat().st_size
    assert proof["native_tests_passed"] == 3 and proof["native_tests_sha256"] == native_tests["sha256"]
    assert proof["publication_authorized"] is False
    return seal(KIT / "verified-drain.json", {
        "launch": launch_ref, "build_record": build_record, "worker": worker, "native_tests": native_tests,
        "pid1_success_cursor": cursor, "replay_admitted": False, "publication_authorized": False,
    })


def main():
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    assert checksum(HELPER) == HELPER_SHA
    ops = runpy.run_path(str(HELPER))
    args = sys.argv[1:]
    assert args in (["--check"], ["--dispatch"]) or len(args) == 2 and args[0] == "--check"
    deployment = len(args) == 1
    inputs = check_inputs(ops, KIT if deployment else Path(args[1]).resolve(), deployment)
    if args[0] == "--check":
        try:
            _, cutoff = window(ops, inputs[1])
            gate = {"next_cutoff_monotonic_usec": cutoff}
        except Waiting as problem:
            gate = {"waiting": str(problem)}
        print(json.dumps({"recipe": inputs[2], "release": inputs[0], "required_window_seconds": RUNTIME + CLEARANCE,
                          "replay_admitted": False, "build_admitted": False, **gate}))
        return
    with (KIT / "controller.lock").open("ab") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        closed = KIT / "verified-drain.json"
        prior = KIT / "launch.json"
        if closed.is_file():
            result = ops["ref"](closed)
            assert ops["bound"](result)["launch"] == ops["ref"](prior)
        elif prior.is_file():
            result = finish(ops, ops["ref"](prior), inputs[2], inputs[3])
        else:
            assert not (KIT / "admission.json").exists(), "A previous admission needs reconciliation"
            for attempt in range(3):
                try:
                    launch = admit(ops, inputs)
                except Waiting as problem:
                    if attempt == 2 or "supplemental owner" not in str(problem):
                        print(json.dumps({"waiting": str(problem), "build_admitted": False}), flush=True)
                        return
                    time.sleep(10)
                else:
                    break
            result = finish(ops, launch, inputs[2], inputs[3])
        print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
