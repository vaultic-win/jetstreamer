"""Admit and supervise the exact retained epoch 227 checkpoint replay."""
import fcntl
import importlib.util
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import time

BASE = Path("/var/lib/jetstreamer")
KIT = Path(__file__).resolve().parent
STATE = BASE / "horizon227-checkpoint-98241655-retained-production-v1"
ATTEMPT = STATE / "controller-retry-v2"
TOOLS = BASE / "horizon227-checkpoint-98241655-retained-fixture-tools-v1"
INPUTS = BASE / "horizon227-checkpoint-98241655-retained-runtime-inputs-v1"
BUILD = TOOLS
RELEASE = BASE / "horizon227-98241655-retained-fleet-v1/acceptance.json"
OLD_LAUNCH = BASE / "horizon227-98225281-fleet-v1/epoch227_checkpoint_launch.py"
HELPER = BASE / "horizon224-231-retained-overlap-actors-v1/overlap-v16.py"
PEER = BASE / "horizon230-99633916-retained-worker-preparation-v1/admit.py"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98241655-v1")
PRODUCER = "horizon-qualify-227-v1625-checkpoint-retained-98241655-v1.service"
CONTROLLER = "qa-227-checkpoint-98241655-retained-controller-v1.service"
GUARD = "horizon-227-checkpoint-98241655-retained-protective-v1"
END = 98_241_655
FIRST = 98_217_356
DURATION = 21600
HOME = (10 << 30) + (80 << 20)
DISK = HOME + (16 << 20)
MEMORY = 148 << 30
TOTAL_RAM = MEMORY + (1 << 30) + (512 << 20)
PRODUCER_CPUS = "12-13,16-17,22-23,28-29"
CPU_SET = {8, 10, 12, 13, 16, 17, 22, 23, 28, 29}
LOG = STATE / "replay.log"
FLAG = "--checkpoint227-98241655-retained-quote"
SCHEMA = "foundation-epoch227-checkpoint-98241655"


def qualified(ops, assets, release):
    ref, bound = ops["ref"], ops["bound"]
    release_ref = ref(RELEASE)
    assert release == bound(release_ref)
    assert release["schema"] == "foundation-epoch227-98241655-retained-fleet-release-v1"
    assert release["profile"] == ref(STATE / "profile.json")
    assert release["launcher"] == ref(STATE / "launch.py")
    retry = bound(ref(ATTEMPT / "authorization.json"))
    assert retry["schema"] == SCHEMA + "-controller-retry-v2"
    assert retry["release"] == release_ref and retry["launcher"] == ref(Path(__file__).resolve())
    assert retry["initial_controller"] == ref(STATE / "controller-launch.json")
    assert retry["fixture_support"] == ref(TOOLS / "fixture_support.py")
    assert retry["publication_authorized"] is False
    assert release["live_support"] == ref(TOOLS / "linked-admission.py")
    assert release["publication_authorized"] is release["admission_authorized"] is False
    proof = bound(release["qualification"])
    assert proof["same_cutoff_equivalent"] is True and proof["publication_authorized"] is proof["admission_issued"] is False
    assert proof["roster"] == release["roster"] == ref(release["roster"]["path"])
    profile = bound(release["profile"])
    for name in ("node","worker","guard","runner","issuer","genesis","checkpoint_names"):
        assert ref(profile[name]["path"]) == profile[name], name
    layout = bound(ref(TOOLS / "fixture-layout.json"))
    assert layout["inputs"] == profile["inputs"]
    assert profile["first_archive_slot"] == FIRST and profile["terminal_slot"] == END
    assert profile["argv"][-2] == f"--horizon-output={ROOT}/output/epoch-227-through-{END}.jet"
    assets["validate_home"](layout, ROOT)
    assets["validate_bindings"](layout["inputs"], ROOT, INPUTS / "epoch-hashes.txt", Path(profile["bootstrap"]["path"]))
    return release_ref, profile


def date_window(ops, release):
    result = ops["props"](ops["CADENCE"], "Id,ActiveState,Job,ExecStart,Result,InvocationID")
    assert (result["ActiveState"], result["Job"], result["Result"]) == ("inactive", "", "success")
    assert release["cadence_entry"]["path"] + " run ;" in result["ExecStart"]
    assert ops["props"](ops["TIMER"], "ActiveState,InvocationID") == {"ActiveState": "active", "InvocationID": ops["TIMER_IID"]}
    raw = ops["run"]("busctl", "get-property", "org.freedesktop.systemd1",
        "/org/freedesktop/systemd1/unit/foundation_2dpublication_2dcadence_2dv222_2etimer",
        "org.freedesktop.systemd1.Timer", "NextElapseUSecMonotonic")
    cutoff = int(raw.split()[1])
    assert cutoff / 1e6 - time.monotonic() > 220, "cadence window needs 220 seconds for guarded startup"
    return result, cutoff


def quote(ops, release):
    path = BASE / f"horizon262-foundation-roster-227-98241655-production-{time.time_ns()}"
    profile = release["profile"]
    result = json.loads(ops["run"](release["roster"]["path"], str(path), FLAG, profile["path"], profile["sha256"], timeout=75))
    assert result == ops["ref"](path / "roster.json")
    roster = ops["bound"](result)
    cap = roster["capacity"]
    typed = roster["epoch227_checkpoint_quote"]
    assert roster["schema"] == SCHEMA + "-roster-v1"
    assert roster["admission_issued"] is roster["publication_authorized"] is False
    assert typed["unit"] == PRODUCER and typed["inputs"]["profile"] == profile
    assert typed["terminal_slot"] == END and typed["first_replay_slot"] == FIRST
    assert typed["minimum_free_bytes"] == cap["checkpoint_227_worker_guard_floor_bytes"]
    assert cap["candidate_total_memory_bytes"] == TOTAL_RAM and cap["candidate_disk_bytes"] == DISK
    assert ops["cpus"](cap["cpus"]) == CPU_SET
    return result, roster


def check_fit(ops, peer, linked, release, roster, before):
    assert date_window(ops, release) == before and 0 <= time.time()-roster["recorded_unix_seconds"] < 90
    cap = roster["capacity"]
    assert cap["fits"], cap["disk_shortfall_bytes"]
    _, fleet = peer["standing_sample"](ops, roster)
    linked["protect_226"](roster, fleet)
    owners, guards, terminal = linked["protected"](ops, peer, roster)
    own_controller = os.environ.get("INVOCATION_ID") and ops["props"](CONTROLLER)["InvocationID"] == os.environ["INVOCATION_ID"]
    if own_controller:
        # The native quote already charges this exact supervisor in TOTAL_RAM.
        observed = ops["props"](CONTROLLER)
        assert ops["bound"](ops["ref"](ATTEMPT / "controller-launch.json"))["owner"] == observed
        owners = {name: owner for name, owner in owners.items() if name != CONTROLLER}
        supporting = owners | {CONTROLLER: observed}
    else:
        supporting = owners
    supplemental = linked["live_support"](ops, peer, supporting, guards, terminal, roster)
    linked["check_cpus"](ops, CPU_SET - ({8} if own_controller else set()), owners, guards, supplemental)
    disk = os.statvfs(ROOT)
    ram = next(int(line.split()[1])*1024 for line in Path("/proc/meminfo").read_text().splitlines()
               if line.startswith("MemAvailable:"))
    margins = linked["margins"](cap, disk.f_frsize * disk.f_bavail, ram, 0, 0, supplemental)
    assert min(margins.values()) >= 0, margins
    return owners, guards, supplemental, margins


def configure_old_launcher(ops, profile):
    assert ops["ref"](OLD_LAUNCH)["sha256"] == "737822263a1dc383fca68be190b09e96bb20d781357622dc48cc789954841bc1"
    path = TOOLS / "fixture_support.py"
    accepted = ops["bound"](ops["ref"](TOOLS / "asset-bindings.json"))
    assert ops["ref"](path)["sha256"] == accepted["fixture_support.py"]
    spec = importlib.util.spec_from_file_location("split227_mount", path)
    support = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(support)
    support.STATE, support.GUARD = STATE, GUARD
    legacy = runpy.run_path(str(OLD_LAUNCH))
    legacy["finish"].__globals__.update({
        "ROOT": ROOT, "STATE": STATE, "UNIT": PRODUCER, "GUARD": GUARD, "CONTROL": CONTROLLER,
        "END": END, "DURATION": DURATION, "MEMORY": MEMORY, "HOME": HOME, "LOG": LOG,
        "ACCOUNTS": ops["bound"](profile["capability"])["terminal_accounts_hash"],
        "BLOCKHASH": ops["bound"](profile["capability"])["terminal_blockhash"],
        "ARTIFACT": ROOT / f"output/epoch-227-through-{END}.jet", "shared": support,
    })
    return legacy, support


def first_progress(ops, support, issuer, child, launch, invocation, initial_guard):
    rx = re.compile(rf"progress slot (\d+)/{END}\b")
    earlier = None
    with LOG.open() as stream:
        while child.poll() is None:
            line = stream.readline()
            if not line:
                time.sleep(1)
                continue
            match = rx.search(line)
            if match is None:
                continue
            slot = int(match[1])
            assert FIRST <= slot <= END
            if earlier is None:
                earlier = slot
            elif slot > earlier:
                assert ops["props"](PRODUCER,"InvocationID")["InvocationID"] == invocation
                assert ops["props"](GUARD + ".timer","ActiveState")["ActiveState"] == "active"
                guards = sorted((STATE / "guard-receipts").glob("sample-*.json"),
                                key=lambda path: path.stat().st_mtime_ns, reverse=True)
                for path in guards:
                    if not issuer.completed_sample(GUARD + ".service", path.stem.removeprefix("sample-")):
                        continue
                    evidence, receipt, raw = issuer.read_document(path, 0, writable=True)
                    assert receipt["producer_invocation_id"] == invocation
                    assert receipt["plan_sha256"] == ops["bound"](launch)["guard_plan"]["sha256"]
                    assert receipt["trip_reason"] is None and receipt["producer_stop_enabled"] and receipt["workers"]
                    if not 0 <= time.time() - receipt["recorded_unix_seconds"] < 35:
                        break
                    protected_sample = support.publish(STATE / "first-progress-guard.json", raw)
                    assert protected_sample["sha256"] == evidence["sha256"]
                    return support.document(STATE / "first-protected-progress.json", {
                        "schema": SCHEMA + "-first-progress-v1", "epoch": 227, "invocation_id": invocation,
                        "launch": launch, "initial_guard": initial_guard, "progress_guard": protected_sample,
                        "first_slot": earlier, "second_slot": slot, "publication_authorized": False,
                    })


def prepare_run(profile, assets, support):
    layout = support.read(support.ref(TOOLS / "fixture-layout.json"))
    assets["validate_home"](layout, ROOT)
    assets["validate_bindings"](layout["inputs"], ROOT, INPUTS / "epoch-hashes.txt", Path(profile["bootstrap"]["path"]))
    receipts = ROOT / "receipts"
    receipts.mkdir(mode=0o700)
    os.chown(receipts, 1000, 1000)
    for item in profile["inputs"]:
        if item["source"] != item["target"]:
            target = Path(item["target"])
            if target.is_relative_to(ROOT):
                target.touch(mode=0o444, exist_ok=False)
    for directory in ("startup", "guard-receipts"):
        path = STATE / directory
        path.mkdir(mode=0o755 if directory == "startup" else 0o700)
        if directory == "startup":
            path.chmod(0o755)
    # The private sibling state root holds profile and evidence. UID 1000
    # needs traverse access for the sealed runner plan and startup release.
    STATE.chmod(0o711)
    with LOG.open("xb") as stream:
        os.fchmod(stream.fileno(), 0o400)


def run_producer(ops, peer, linked, assets, release, profile):
    legacy, support = configure_old_launcher(ops, profile)
    issuer = support.load_issuer(profile)
    before = date_window(ops, release)
    witness = ops["bound"](ops["ref"](ATTEMPT / "controller-launch.json"))
    controller = ops["props"](CONTROLLER)
    assert witness["owner"] == controller and controller["InvocationID"] == os.environ["INVOCATION_ID"]
    assert controller["MainPID"] == str(os.getpid())
    assert (controller["AllowedCPUs"], controller["MemoryMax"], controller["MemorySwapMax"]) == ("8","536870912","0")
    roster_ref, roster = quote(ops, release)
    with (ops["CONTROL"] / "cycle.lock").open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        check_fit(ops, peer, linked, release, roster, before)
        prepare_run(profile, assets, support)
        floor = roster["epoch227_checkpoint_quote"]["minimum_free_bytes"]
        plan = support.document(STATE / "runner-plan.json", {
            "schema": SCHEMA + "-retained-startup-v1", "unit": PRODUCER, "run_root": str(ROOT),
            "startup_seconds": 90, "argv": profile["argv"], "node_sha256": profile["node"]["sha256"],
            "minimum_free_bytes": floor, "guard_plan_path": str(STATE / "guard-plan.json"),
            "guard_sha256": profile["guard"]["sha256"], "release_root": str(STATE / "startup"),
        }, 0o444)
        # Preserve the accepted previous producer sandbox and runtime options.
        args = [
            arg.replace("AllowedCPUs=24-31", f"AllowedCPUs={PRODUCER_CPUS}").replace(
                "CPUAffinity=24-31", f"CPUAffinity={PRODUCER_CPUS}")
            for arg in legacy["settings"](profile)
        ]
        assert f"--property=AllowedCPUs={PRODUCER_CPUS}" in args
        assert f"--property=CPUAffinity={PRODUCER_CPUS}" in args
        command = ["/usr/bin/systemd-run", "--quiet", "--wait", f"--unit={PRODUCER}",
            *args, "--", "/usr/bin/python3", "-IB", profile["runner"]["path"], plan["path"], plan["sha256"]]
        child = subprocess.Popen(command)
        timer = False
        try:
            support.wait((ROOT / "receipts/startup-ready.json").is_file, 14, "missing retained 227 startup readiness")
            identity = issuer.producer_identity(PRODUCER)
            invocation, pid = identity["producer_invocation_id"], identity["main_pid"]
            proc = Path("/proc") / str(pid)
            assets["observed_mounts"](proc, profile["inputs"])
            guard = support.guard_plan(proc, identity, floor)
            destination = STATE / "startup" / invocation
            destination.mkdir(mode=0o755)
            destination.chmod(0o755)
            support.run("/usr/bin/systemd-run", "--quiet", f"--unit={GUARD}", "--on-active=150ms", "--on-unit-inactive=8s",
                "--timer-property=AccuracySec=100ms", "--property=Type=oneshot", "--property=AllowedCPUs=10",
                "--property=CPUAffinity=10", "--property=MemoryMax=1G", "--property=MemorySwapMax=0",
                "--property=RuntimeMaxSec=20", "--property=StartLimitIntervalSec=0",
                profile["guard"]["path"], guard["path"], "--plan-sha256", guard["sha256"], "--self-sha256", profile["guard"]["sha256"])
            timer = True
            legacy["verify_peers"](roster)
            release_proof = issuer.issue(guard, profile["guard"], profile["runner"], plan, GUARD + ".timer", STATE / "startup")
            assert release_proof["producer"] == identity
            released = support.document(STATE / "startup-release.json", release_proof)

            def protected_worker():
                assert child.poll() is None, f"epoch 227 exited before its worker was protected, see {LOG}"
                return support.worker_sample(invocation, guard, issuer, profile)

            sample = support.wait(protected_worker, 85, "guard did not observe the exact retained worker")
            assert (proc / "cmdline").read_bytes() == b"".join(os.fsencode(arg) + b"\0" for arg in profile["argv"])
            info = LOG.stat()
            launch = support.document(STATE / "launch.json", {
                "schema": SCHEMA + "-launch-v1", "epoch": 227, "unit": PRODUCER, "run_root": str(ROOT),
                "invocation_id": invocation, "main_pid": pid, "process_start_ticks": identity["main_pid_start_ticks"],
                "roster": roster_ref, "profile": release["profile"], "executable": profile["node"], "argv": profile["argv"],
                "startup_release": released, "guard_plan": guard, "active_guard": sample,
                "controller_launch": ops["ref"](ATTEMPT / "controller-launch.json"),
                "controller_retry": ops["ref"](ATTEMPT / "authorization.json"),
                "append_log": {"path": str(LOG), "device": info.st_dev, "inode": info.st_ino},
                "publication_authorized": False,
            })
            print(json.dumps(launch), flush=True)
        except BaseException:
            support.run("/usr/bin/systemctl", "stop", PRODUCER)
            child.wait(timeout=90)
            if timer:
                legacy["stop_guard"]()
            raise
    try:
        progress = first_progress(ops, support, issuer, child, launch, invocation, sample)
        if progress:
            print(json.dumps(progress), flush=True)
    finally:
        print(json.dumps(legacy["finish"](child, launch, identity)), flush=True)


def admit_controller(ops, peer, linked, release_ref, release):
    before = date_window(ops, release)
    roster_ref, roster = quote(ops, release)
    with (ops["CONTROL"] / "cycle.lock").open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        owners, guards, supplemental, margins = check_fit(ops, peer, linked, release, roster, before)
        assert not (STATE / "launch.json").exists()
        assert ops["props"](CONTROLLER, "LoadState,ActiveState,Job") == {"LoadState":"not-found", "ActiveState":"inactive", "Job":""}
        fit = ops["seal"](ATTEMPT / "precontroller-fit.json", {
            "schema": SCHEMA + "-complete-prelaunch-fit-v1", "release": release_ref, "roster": roster_ref,
            "profile": release["profile"], "owners": owners, "guards": guards, "supplemental": supplemental,
            "margins": margins, "publication_authorized": False,
        })
        argv = ["/usr/bin/python3", "-IB", str(Path(__file__).resolve()), "run"]
        ops["run"]("/usr/bin/systemd-run", "--quiet", "--service-type=exec", "--unit=" + CONTROLLER,
            "--property=AllowedCPUs=8", "--property=CPUAffinity=8", "--property=MemoryMax=512M",
            "--property=MemorySwapMax=0", f"--property=RuntimeMaxSec={DURATION+600}", "--property=Restart=no",
            "--property=KillMode=control-group", "--property=UMask=0077", "--", *argv)
        owner = ops["props"](CONTROLLER)
        assert owner["ActiveState"] == "active" and owner["MainPID"] != "0"
        return ops["seal"](ATTEMPT / "controller-launch.json", {
            "unit": CONTROLLER, "owner": owner, "fit": fit, "publication_authorized": False,
        })


def main():
    assert os.geteuid() == 0 and __debug__ and len(sys.argv) == 2
    os.umask(0o077)
    ops = runpy.run_path(str(HELPER))
    peer = runpy.run_path(str(PEER))
    linked = runpy.run_path(str(BUILD / "linked-admission.py"))
    assets = runpy.run_path(str(TOOLS / "startup-controller.py"))
    action = sys.argv[1]
    if action == "run":
        deadline = time.monotonic() + 15
        while not (ATTEMPT / "controller-launch.json").is_file():
            assert time.monotonic() < deadline
            time.sleep(.1)
    release = ops["bound"](ops["ref"](RELEASE))
    release_ref, profile = qualified(ops, assets, release)
    if action == "run":
        run_producer(ops, peer, linked, assets, release, profile)
    elif action == "admit":
        print(json.dumps(admit_controller(ops, peer, linked, release_ref, release)), flush=True)
    elif action == "check":
        legacy, support = configure_old_launcher(ops, profile)
        settings = legacy["settings"](profile)
        assert f"--property=MemoryMax={MEMORY}" in settings
        assert len([flag for flag in settings if flag.startswith("--property=BindReadOnlyPaths=")]) == 7
        assert support.ROOT == ROOT and support.UNIT == PRODUCER
        print(json.dumps({"profile": release["profile"], "launcher": ops["ref"](Path(__file__).resolve())}))
    else:
        assert action == "quote"
        print(json.dumps(quote(ops, release)[0]), flush=True)


if __name__ == "__main__":
    main()
