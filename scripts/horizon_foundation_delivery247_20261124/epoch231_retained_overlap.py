"""Admit and verify the drained epoch 231 retained-bootstrap overlap."""

from dataclasses import dataclass
import fcntl
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

from epoch266_extension_overlap import BASE, LOCK, binding, bound, properties, record, ticks


IMAGE = BASE / "horizon231-hourly-99819190-overlap-build-v2/output/horizon266-overlap-compare"
ROSTER = BASE / "horizon231-hourly-99819190-overlap-roster-build-v2/horizon-native262-foundation-roster"
ROSTER_SHA256 = "c5d6542841507cd0ae34bec89d04eb4d23ec3c6bc344673837a87a7ffa4d7d40"
TERMINAL = BASE / "horizon231-hourly-99819190-runtime-v1/terminal.json"
RETRY_STATE = BASE / "horizon231-hourly-99819190-runtime-v2"
RETRY_IMAGE = BASE / "horizon231-99819190-retry-overlap-build-v1/output/horizon266-overlap-compare"
RETRY_LAUNCH = {
    "path": str(RETRY_STATE / "cadence-registration.json"),
    "sha256": "ea3cf5a639d3b4bfddff362859e536d4d51855055d4e8b2a131210997c10483f",
}
RETRY_ROSTER = BASE / "horizon231-99819190-retry-overlap-roster-v1/horizon-native262-foundation-roster"
SOURCE = BASE / "horizon231-hourly-99819190-overlap-source-v2/source-qualification.json"
SITE = Path("/home/ubuntu")
MEMORY = 4 << 30
DISK = 16 << 20
CPUS = "48-49"
INVOCATION = "3778f57ff60c4c6eb38739497e3deac1"
SUCCESS_MESSAGE = "7ad2d189f7e94e70a38c781354912448"
SCOPE = "epoch231_overlap_quote"


@dataclass(frozen=True)
class Overlap:
    checkpoint: int
    last_shared: int
    source: Path
    memory: int = MEMORY
    runtime_seconds: int = 1800

    @property
    def state(self):
        return BASE / f"horizon231-hourly-{self.checkpoint}-overlap-production-v1"

    @property
    def unit(self):
        return f"foundation-231-{self.checkpoint}-private-overlap-v1.service"

    def schema(self, kind):
        return f"foundation-epoch231-{self.checkpoint}-overlap-{kind}-v1"

    @property
    def span(self):
        first = 99_803_090
        return first, self.last_shared, self.last_shared - first + 1


EXTENSION = Overlap(99_819_190, 99_811_168, SOURCE)
FOLLOWING = Overlap(99_826_585, 99_819_190, EXTENSION.state / "completion.json")
FOLLOWING_RUNTIME = BASE / "horizon231-hourly-99826585-runtime-v1"
FOLLOWING_IMAGE = BASE / "horizon231-99826585-terminal-build-v1/output/horizon266-overlap-compare"
FOLLOWING_LAUNCH = {
    "path": str(FOLLOWING_RUNTIME / "cadence-registration.json"),
    "sha256": "7e421e886650d5da55357023550e0e8c83a09ddad1cd4d23cea7a38b92b30064",
}


THROUGH = Overlap(99_834_333, 99_826_585, FOLLOWING.state / "completion.json", 8 << 30, 3000)
THROUGH_RUNTIME = BASE / "horizon231-hourly-99834333-runtime-v1"
THROUGH_IMAGE = BASE / "horizon231-99834333-overlap-build-v2/output/horizon266-overlap-compare"
THROUGH_LAUNCH = {
    "path": str(THROUGH_RUNTIME / "cadence-registration.json"),
    "sha256": "7b93e05c6844cf7ececb362b4cb547659757f18f1b8503c49e2daa1543176886",
}
WINDOW_99841973 = Overlap(99_841_973, 99_834_333, THROUGH.state / "completion.json", 8 << 30, 4200)
WINDOW_99841973_RUNTIME = BASE / "horizon231-hourly-99841973-runtime-v1"
WINDOW_99841973_IMAGE = BASE / "horizon231-99841973-terminal-build-v1/output/horizon266-overlap-compare"
WINDOW_99841973_LAUNCH = {
    "path": str(WINDOW_99841973_RUNTIME / "cadence-registration.json"),
    "sha256": "32fe2e67e94b6e2473072da2ef0c10ba1b23ec3cf8fe4f1554f57b4ff32ef788",
}
RETAINED_WINDOWS = {
    WINDOW_99841973: (
        THROUGH, WINDOW_99841973_RUNTIME, WINDOW_99841973_IMAGE,
        WINDOW_99841973_LAUNCH, "compare-hourly231-99841973-overlap",
    ),
    FOLLOWING: (EXTENSION, FOLLOWING_RUNTIME, FOLLOWING_IMAGE, FOLLOWING_LAUNCH, "compare-hourly231-following-overlap"),
    THROUGH: (FOLLOWING, THROUGH_RUNTIME, THROUGH_IMAGE, THROUGH_LAUNCH, "compare-hourly231-99834333-overlap"),
}


def checked_scope(reference, route=EXTENSION):
    fit = bound(reference)
    scope = fit[SCOPE]
    capacity = fit["capacity"]
    assert fit["schema"] == route.schema("roster") and fit["epoch"] == 231
    assert fit["admission_issued"] is False and fit["publication_authorized"] is False
    assert capacity["fits"] is True and capacity["cpus"] == "48 49"
    assert capacity["candidate_total_memory_bytes"] == scope["memory_bytes"] == route.memory
    assert capacity["candidate_disk_bytes"] == scope["disk_bytes"] == DISK
    assert scope["cpus"] == CPUS and scope["exclusive_cpus"] == "48-49,112-113" and scope["unit"] == route.unit
    assert scope["publication_authorized"] is False
    assert (scope["first_slot"], scope["last_slot"], scope["positions"]) == route.span
    assert scope["source_qualification"] == binding(route.source)
    terminal_sha = scope["terminal"]["sha256"]
    retry = scope["terminal"]["path"] == str(RETRY_STATE / "terminal.json")
    launch = None
    retained = RETAINED_WINDOWS.get(route)
    if retained:
        _, runtime, image, launch, command = retained
        terminal = runtime / "terminal.json"
        argv = [str(image), command, terminal_sha, launch["sha256"]]
    elif retry:
        launch = RETRY_LAUNCH
        terminal = RETRY_STATE / "terminal.json"
        image = RETRY_IMAGE
        argv = [str(image), "compare-hourly231-retry-overlap", terminal_sha, RETRY_LAUNCH["sha256"]]
    else:
        terminal, image = TERMINAL, IMAGE
        argv = [str(image), "compare-hourly231-retained-overlap", terminal_sha]
    assert scope["binary"] == binding(image) and scope["terminal"] == binding(terminal)
    assert scope["argv"] == argv
    source = bound(scope["source_qualification"])
    if retained:
        earlier = retained[0]
        assert source["schema"] == earlier.schema("completion") and source["compared_slots"] == earlier.span[2]
        assert source["publication_authorized"] is False
        result = bound(source["result"])
        prior_terminal = result["successor"]
        assert result["last"] == earlier.last_shared and result["publication_authorized"] is False
        prior_archive = result["successor_archive"]
    else:
        prior_terminal = source["result"]["terminal"]
        prior_archive = source["result"]["archive"]
    predecessor = bound(prior_terminal)["private_output"]
    successor = bound(scope["terminal"])
    assert prior_archive == predecessor["archive"]
    invocation = bound(launch)["invocation_id"] if launch else INVOCATION
    assert successor["invocation_id"] == invocation and successor["guard_drained"] is True
    assert successor["failure"] is None and successor["publication_authorized"] is False
    if launch:
        assert successor["launch"] == launch
    return fit, scope, prior_terminal, predecessor, successor["private_output"]


def check_live_fit(fit):
    assert 0 <= time.time() - fit["recorded_unix_seconds"] <= 90
    for unit, saved in fit["owners"].items():
        current = properties(unit)
        assert all(value == saved["systemd"][name] for name, value in current.items()), unit
        assert ticks(current["MainPID"]) == saved["process_start_ticks"], unit
    for guard in fit["periodic_guards"].values():
        raw = subprocess.check_output(
            ["/usr/bin/systemctl", "show", guard["timer"], "-p", "ActiveState,InvocationID,Unit"],
            text=True, timeout=12,
        )
        assert dict(line.split("=", 1) for line in raw.splitlines()) == {
            "ActiveState": "active", "InvocationID": guard["timer_invocation_id"], "Unit": guard["unit"],
        }
    free = os.statvfs(SITE)
    capacity = fit["capacity"]
    assert SITE.stat().st_dev == BASE.stat().st_dev == fit["filesystem_device"]
    assert free.f_bavail * free.f_frsize >= capacity["required_disk_bytes"]
    memory = next(line.split()[1] for line in Path("/proc/meminfo").read_text().splitlines()
                  if line.startswith("MemAvailable:"))
    assert int(memory) * 1024 >= capacity["required_remaining_memory_bytes"]


def launch(reference, route=EXTENSION):
    state, unit = route.state, route.unit
    finish_unit = f"qa-231-{route.checkpoint}-private-overlap-finish-v1.service"
    with LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        fit, scope, _, prior, current = checked_scope(reference, route)
        admission = dict(
            schema=route.schema("admission"), roster=reference,
            unit=unit, memory_bytes=route.memory, disk_bytes=DISK, binary=scope["binary"],
            terminal=scope["terminal"], source_qualification=scope["source_qualification"],
            publication_authorized=False,
        )
        if state.exists():
            assert bound(binding(state / "admission.json")) == admission
            if (state / "launch.json").exists():
                return binding(state / "launch.json")
            assert properties(unit)["ActiveState"] == "active", "Reconcile the existing admission"
        else:
            check_live_fit(fit)
            assert properties(unit)["ActiveState"] == "inactive"
            state.mkdir(mode=0o700)
            record(state, "admission.json", admission)
            settings = [
                "Type=exec", "User=root", "UMask=0077", "Restart=no", "KillMode=control-group",
                f"MemoryMax={route.memory}", "MemorySwapMax=0", f"AllowedCPUs={CPUS}", f"CPUAffinity={CPUS}",
                "CPUQuota=200%", "TasksMax=64", "LimitFSIZE=8M", f"RuntimeMaxSec={route.runtime_seconds}", "TimeoutStopSec=30",
                "NoNewPrivileges=yes", "ProtectControlGroups=yes", "ProtectSystem=strict",
                "ProtectHome=read-only", "PrivateNetwork=yes", "PrivateTmp=yes",
                "CapabilityBoundingSet=CAP_DAC_OVERRIDE CAP_FOWNER", f"ReadWritePaths={state}",
                f"StandardOutput=append:{state / ('compare.log' if route in RETAINED_WINDOWS else 'result.json')}",
                f"OnSuccess={finish_unit}",
            ]
            for assets in (prior, current):
                settings.extend(f"BindReadOnlyPaths={assets[key]['path']}" for key in ("archive", "manifest"))
            subprocess.run(
                ["/usr/bin/systemd-run", "--quiet", "--no-block", f"--unit={unit}",
                 *(f"--property={value}" for value in settings), "--setenv=RUST_MIN_STACK=67108864",
                 *scope["argv"]], check=True, timeout=18,
            )
        deadline = time.monotonic() + 12
        while True:
            owner = properties(unit)
            pid = owner["MainPID"]
            proc = Path("/proc") / pid
            if owner["ActiveState"] == "active" and (proc / "exe").resolve() == Path(scope["binary"]["path"]):
                break
            assert time.monotonic() < deadline, "Epoch 231 overlap process identity was not observed"
            time.sleep(0.2)
        assert owner["AllowedCPUs"] == CPUS and owner["MemoryMax"] == str(route.memory) and owner["MemorySwapMax"] == "0"
        assert re.fullmatch("[0-9a-f]{32}", owner["InvocationID"])
        started = ticks(pid)
        assert (proc / "cmdline").read_bytes() == b"\0".join(map(os.fsencode, scope["argv"])) + b"\0"
        assert ticks(pid) == started
        return record(state, "launch.json", dict(
            schema=route.schema("launch"), owner=owner,
            admission=binding(state / "admission.json"), process_start_ticks=started,
            publication_authorized=False,
        ))


def dispatch(roster=ROSTER, sha256=ROSTER_SHA256, route=EXTENSION):
    state = route.state
    assert binding(roster)["sha256"] == sha256
    deadline = time.monotonic() + 90
    while True:
        if state.exists():
            admission = bound(binding(state / "admission.json"))
            return launch(admission["roster"], route)
        destination = BASE / f"horizon262-foundation-roster-231-{route.checkpoint}-overlap-{time.time_ns()}"
        result = subprocess.run(
            [roster, destination, f"--verify231-{route.checkpoint}-overlap-quote"],
            capture_output=True, text=True, timeout=55,
        )
        if result.returncode == 0:
            quote = json.loads(result.stdout)
            assert quote == binding(destination / "roster.json")
            try:
                return launch(quote, route)
            except BlockingIOError:
                pass
        elif "Foundation cadence lock is busy" not in result.stderr:
            raise RuntimeError(f"Epoch 231 overlap admission blocked at {destination}: {result.stderr.strip()}")
        if time.monotonic() >= deadline:
            raise RuntimeError("Epoch 231 overlap could not acquire the Foundation cadence lock")
        time.sleep(2)


def finish(route=EXTENSION):
    state, unit = route.state, route.unit
    launch_ref = binding(state / "launch.json")
    launched = bound(launch_ref)
    admission = bound(launched["admission"])
    _, scope, predecessor, prior, current = checked_scope(admission["roster"], route)
    invocation = launched["owner"]["InvocationID"]
    owner = properties(unit)
    assert owner["ActiveState"] == "inactive" and owner["MainPID"] == "0" and owner["ControlGroup"] == ""
    assert owner["InvocationID"] in ("", invocation)
    exit_receipt = json.loads(subprocess.check_output(
        ["/usr/bin/journalctl", "-b", "--no-pager", "-o", "json", "_PID=1", "_UID=0",
         f"UNIT={unit}", f"INVOCATION_ID={invocation}", f"MESSAGE_ID={SUCCESS_MESSAGE}"], timeout=12,
    ))
    assert exit_receipt["MESSAGE"] == f"{unit}: Deactivated successfully."
    result_path = state / "result.json"
    if route in RETAINED_WINDOWS:
        stdout = (state / "compare.log").read_text()
        start = stdout.rfind("\n{")
        result = json.loads(stdout[start + 1:])
    else:
        result = bound(binding(result_path))
    assert result["schema"] == f"foundation-epoch231-{route.checkpoint}-private-overlap-v1" and result["epoch"] == 231
    assert result["predecessor"] == predecessor and result["successor"] == scope["terminal"]
    assert result["predecessor_archive"] == prior["archive"] and result["successor_archive"] == current["archive"]
    assert (result["first"], result["last"], result["positions"]) == route.span
    assert result["successor_invocation"] == bound(scope["terminal"])["invocation_id"]
    assert result["publication_authorized"] is False
    assert re.fullmatch("[0-9a-f]{64}", result["normalized_sha256"])
    if route in RETAINED_WINDOWS:
        result_ref = record(state, "result.json", result)
    else:
        with result_path.open("rb") as stream:
            os.fchmod(stream.fileno(), 0o400)
            os.fsync(stream.fileno())
        result_ref = binding(result_path)
    return record(state, "completion.json", dict(
        schema=route.schema("completion"), launch=launch_ref,
        result=result_ref, invocation_id=invocation, pid1_success_cursor=exit_receipt["__CURSOR"],
        compared_slots=result["positions"], normalized_sha256=result["normalized_sha256"],
        original_epoch_root_still_required=True, publication_authorized=False,
    ))


if __name__ == "__main__":
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    if sys.argv[1:] == ["--finish"]:
        outcome = finish()
    elif sys.argv[1:] == ["--finish-following"]:
        outcome = finish(FOLLOWING)
    elif sys.argv[1:] == ["--finish-through"]:
        outcome = finish(THROUGH)
    elif sys.argv[1:] == ["--finish-window-99841973"]:
        outcome = finish(WINDOW_99841973)
    elif len(sys.argv) == 4 and sys.argv[1] in (
        "--dispatch-following", "--dispatch-through", "--dispatch-window-99841973",
    ):
        image, digest = sys.argv[2:]
        assert Path(image).resolve(strict=True) == Path(image)
        assert re.fullmatch("[0-9a-f]{64}", digest)
        route = {
            "--dispatch-following": FOLLOWING,
            "--dispatch-through": THROUGH,
            "--dispatch-window-99841973": WINDOW_99841973,
        }[sys.argv[1]]
        outcome = dispatch(Path(image), digest, route)
    elif sys.argv[1:] == ["--dispatch"]:
        outcome = dispatch()
    elif len(sys.argv) == 3 and sys.argv[1] == "--dispatch-retry":
        roster_sha256 = sys.argv[2]
        assert re.fullmatch("[0-9a-f]{64}", roster_sha256)
        outcome = dispatch(RETRY_ROSTER, roster_sha256)
    else:
        path, sha256 = sys.argv[1:]
        assert Path(path).parent.parent == BASE and Path(path).name == "roster.json"
        assert re.fullmatch("[0-9a-f]{64}", sha256)
        outcome = launch({"path": path, "sha256": sha256})
    print(json.dumps(outcome, sort_keys=True))
