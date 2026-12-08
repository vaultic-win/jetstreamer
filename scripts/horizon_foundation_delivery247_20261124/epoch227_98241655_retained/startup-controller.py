"""Qualify the exact epoch 227 inert guarded layout and seal its replay profile."""
import fcntl
import json
import os
from pathlib import Path
import runpy
import stat
import subprocess
import sys
import time

KIT = Path(__file__).resolve().parent
BASE = Path("/var/lib/jetstreamer")
DEPLOYED = BASE / "horizon227-checkpoint-98241655-retained-fixture-tools-v1"
FIXTURE = BASE / "horizon227-checkpoint-98241655-retained-startup-fixture-v1"
PROFILE = BASE / "horizon227-checkpoint-98241655-retained-production-v1"
RUNTIME_INPUTS = BASE / "horizon227-checkpoint-98241655-retained-runtime-inputs-v1"
GUARD = {
    "path": str(BASE / "horizon227-checkpoint-98241655-retained-guard-build-v1/output/guard"),
    "sha256": "d77c3dd1ed37cf691965e363a3aab6340d97f366a807c4c64b556ecf7268e33f",
}
NAMESPACE = {
    "path": '/var/lib/jetstreamer/horizon227-98241655-retained-namespace-v2/verified-drain.json',
    "sha256": "910d2ed6e53703473baa7a1988c3819fbb0c8d81b9280a9d7bdc25256a246dad",
}
HELPER = BASE / "horizon224-231-retained-overlap-actors-v1/overlap-v16.py"
PEER = BASE / "horizon230-99633916-retained-worker-preparation-v1/admit.py"
LINK_ADMIT = KIT / "linked-admission.py"
PREFIX = "foundation-epoch227-checkpoint-98241655"
UNIT = "horizon-qualify-227-v1625-checkpoint-retained-98241655-v1.service"
TIMER = "qa-227-checkpoint-98241655-retained-fixture-guard-v1.timer"
GUARD_UNIT = TIMER.removesuffix(".timer") + ".service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98241655-v1")
HOME = 16 << 20
PRODUCER_RAM = 512 << 20
GUARD_RAM = 256 << 20
FIXTURE_CPUS = {10, 16}
STARTUP_DEADLINE = 90
RUNTIME = 120
WINDOW = 195


class Waiting(Exception):
    """Wait for a complete accepted observation or the sealed fixture artifacts."""


def identity(path, stable=True):
    info = path.lstat()
    fields = [info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid]
    if stable:
        fields.extend((info.st_size, info.st_mtime_ns, info.st_ctime_ns))
    return fields


def stamp(path):
    info = path.stat()
    return [info.st_dev, info.st_ino, info.st_size, info.st_ctime_ns, info.st_mtime_ns]


def state_inventory(root):
    state = root / "state"
    assert stat.S_ISDIR(state.lstat().st_mode) and state.resolve() == state, state
    return {str(path.relative_to(root)): identity(path) for path in (state, *sorted(state.rglob("*")))}


def validate_home(layout, root):
    assert layout["root"] == str(root)
    assert stat.S_ISDIR(root.lstat().st_mode) and root.resolve() == root
    assert identity(root, stable=False) == layout["root_identity"], "fixture root identity changed"
    assert state_inventory(root) == layout["preserved_state"], "workerless state changed"
    for name in layout["initial_empty"]:
        path = root / name
        assert path.is_relative_to(root) and path.resolve() == path
        assert path.is_dir() and not list(path.iterdir()), path
    assert not (root / "receipts").exists()
    assert not (root / "ledger/historical-worker").exists()


def validate_bindings(inputs, root, checkpoint_names, bootstrap):
    assert len(inputs) == 7 and len({row["target"] for row in inputs}) == 7
    assert all(Path(row["source"]).resolve() == Path(row["source"]) for row in inputs)
    assert all(stamp(Path(row["source"])) == row["stamp"] for row in inputs)
    for row in inputs:
        target, source = (Path(row[key]) for key in ("target", "source"))
        if source == target:
            assert target == bootstrap, target
        else:
            metadata = {checkpoint_names, checkpoint_names.with_name("predecessor-segment.json")}
            assert target in metadata or target.is_relative_to(root / "ledger"), target
            assert target.parent.resolve() == target.parent and target.parent.is_dir(), target
            assert not target.is_symlink(), target
            if target in metadata:
                assert target.is_file() and target.stat().st_uid == 0 and not target.stat().st_mode & 0o222
                assert target.read_bytes() == source.read_bytes()
            else:
                assert not target.exists(), target


def observed_mounts(proc, inputs):
    mounts = {
        line.split()[4]: line.split()[5].split(",")
        for line in (proc / "mountinfo").read_text().splitlines()
    }
    for row in inputs:
        target = row["target"]
        assert "ro" in mounts[target] and "rw" not in mounts[target], target
        assert stamp(proc / "root" / target.lstrip("/")) == row["stamp"], target


def checked_assets(ops, support):
    ref, bound = ops["ref"], ops["bound"]
    asset_ref = ref(KIT / "asset-bindings.json")
    assets = bound(asset_ref)
    for name, expected in assets.items():
        path = KIT / name
        assert path.parent == KIT and not path.stat().st_mode & 0o222, path
        assert ref(path)["sha256"] == expected, path
    assert ref(GUARD["path"]) == GUARD and not Path(GUARD["path"]).stat().st_mode & 0o222
    namespace = bound(NAMESPACE)
    report = namespace["preflight"]
    assert report["scratch_tmpfs_noswap"] is True
    assert report["archive_written"] is report["worker_started"] is namespace["publication_authorized"] is False
    profile = bound(ref(KIT / "profile-inputs.json"))
    layout = bound(ref(KIT / "fixture-layout.json"))
    assert layout["schema"] == "foundation-epoch227-98241655-retained-fixture-layout-v1"
    assert profile["namespace_preflight"] == NAMESPACE
    assert (profile["node"], profile["worker"]) == (report["node"], report["worker"])
    assert support["read"](ref(KIT / "capability.json")) == report["capability"]
    assert layout["inputs"] == profile["inputs"]
    expected_mounts = ["genesis", "bootstrap", "checkpoint_names", "index", "index", "index", "predecessor_manifest"]
    assert [row["role"] for row in report["mounts"]] == expected_mounts
    assert [row["destination"] for row in report["mounts"]] == [row["target"] for row in layout["inputs"]]
    return asset_ref, profile, layout


def standing_window(ops, peer, release):
    status = ops["props"](ops["CADENCE"], peer["CADENCE_FIELDS"])
    if (status["ActiveState"], status["Job"], status["Result"]) != ("inactive", "", "success"):
        raise Waiting("standing cadence has not drained successfully")
    if release["cadence_entry"]["path"] + " run ;" not in status["ExecStart"]:
        raise Waiting("installed cadence entry differs from the supplied release")
    timer = ops["props"](ops["TIMER"], "ActiveState,InvocationID")
    if timer != {"ActiveState": "active", "InvocationID": ops["TIMER_IID"]}:
        raise Waiting("standing cadence timer identity changed")
    raw = ops["run"]("busctl", "get-property", "org.freedesktop.systemd1",
        "/org/freedesktop/systemd1/unit/foundation_2dpublication_2dcadence_2dv222_2etimer",
        "org.freedesktop.systemd1.Timer", "NextElapseUSecMonotonic")
    cutoff = int(raw.split()[1])
    if cutoff / 1e6 - time.monotonic() <= WINDOW:
        raise Waiting("the inert fixture needs 195 seconds before the next cadence")
    return status, cutoff


def producer_drained(ops, invocation):
    fields = ops["props"](UNIT, "ActiveState,MainPID,ControlGroup,Job")
    assert fields == {"ActiveState": "inactive", "MainPID": "0", "ControlGroup": "", "Job": ""}
    assert not (Path("/sys/fs/cgroup/system.slice") / UNIT).exists()
    item = json.loads(ops["run"]("/usr/bin/journalctl", "-b", "--no-pager", "-n", "1", "-o", "json",
        "_PID=1", "_UID=0", f"UNIT={UNIT}", f"INVOCATION_ID={invocation}",
        "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448", timeout=20))
    assert (item["UNIT"], item["INVOCATION_ID"]) == (UNIT, invocation)
    return item["__CURSOR"]


def assert_drained(ops):
    fields = "ActiveState,MainPID,ControlGroup,Job"
    for unit in (UNIT, GUARD_UNIT):
        assert ops["props"](unit, fields) == {"ActiveState": "inactive", "MainPID": "0", "ControlGroup": "", "Job": ""}, unit
        assert not (Path("/sys/fs/cgroup/system.slice") / unit).exists()
    assert ops["props"](TIMER, "ActiveState,Job") == {"ActiveState": "inactive", "Job": ""}


def run_fixture(ops, support, fit_ref, layout):
    fit = ops["bound"](fit_ref)
    assert fit["fixture_assets"] == ops["ref"](KIT / "asset-bindings.json")
    assert fit["schema"] == "foundation-epoch227-98241655-retained-inert-fixture-fit-v1"
    assert 0 <= time.time() - fit["recorded_unix_seconds"] < 90
    assert fit["admission_issued"] is True and fit["guard"] == GUARD
    assert fit["replay_admitted"] is fit["publication_authorized"] is False
    assert min(fit["margins"].values()) >= 0
    validate_home(layout, ROOT)
    assert_drained(ops)

    (FIXTURE / "startup").mkdir(mode=0o755)
    (FIXTURE / "startup").chmod(0o755)
    (FIXTURE / "guard-receipts").mkdir(mode=0o700)
    receipts = ROOT / "receipts"
    receipts.mkdir(mode=0o700)
    os.chown(receipts, 1000, 1000)
    worker = ROOT / "ledger/historical-worker"
    worker_ref = support["publish"](worker, (KIT / "inert").read_bytes(), 0o555)
    artifacts = {}
    for row in layout["inputs"]:
        target = Path(row["target"])
        if row["source"] != row["target"] and not target.exists():
            target.touch(mode=0o444, exist_ok=False)
            artifacts[target] = identity(target)

    runner = ops["ref"](KIT / "epoch227_checkpoint_startup.py")
    issuer_ref = ops["ref"](KIT / "epoch227_split_startup.py")
    issuer = support["load_issuer"]({"issuer": issuer_ref})
    command = [
        "/usr/bin/bash", "-euc",
        'test -z "$(ls -A "$1/output")"; test -z "$(ls -A "$1/scratch")"; '
        'mkdir -p "$1/scratch/.historical-runtime"; '
        'cp "$1/ledger/historical-worker" "$1/scratch/.historical-runtime/historical-worker"; '
        '"$1/scratch/.historical-runtime/historical-worker" 8; printf "closed\n" >"$1/output/finished"',
        "fixture", str(ROOT),
    ]
    plan = support["document"](FIXTURE / "runner-plan.json", {
        "schema": PREFIX + "-retained-startup-v1", "unit": UNIT, "run_root": str(ROOT),
        "startup_seconds": STARTUP_DEADLINE, "argv": command, "node_sha256": ops["ref"]("/usr/bin/bash")["sha256"],
        "minimum_free_bytes": fit["minimum_free_bytes"], "guard_plan_path": str(FIXTURE / "guard-plan.json"),
        "guard_sha256": GUARD["sha256"], "release_root": str(FIXTURE / "startup"),
    }, 0o444)
    settings = support["startup_settings"]() + [
        "--property=PrivateNetwork=yes", f"--property=MemoryMax={PRODUCER_RAM}",
        f"--property=RuntimeMaxSec={RUNTIME}", "--property=KillMode=control-group",
        f"--property=ReadOnlyPaths={ROOT}/ledger/compact-indexes",
        *(f"--property=BindReadOnlyPaths={row['source']}:{row['target']}" for row in layout["inputs"]),
    ]
    child = None
    timer_armed = False
    try:
        child = subprocess.Popen(["/usr/bin/systemd-run", "--quiet", "--wait", "--collect", f"--unit={UNIT}",
            *settings, "--", "/usr/bin/python3", "-IB", runner["path"], plan["path"], plan["sha256"]])
        support["wait"]((receipts / "startup-ready.json").is_file, 12, "inert runner did not announce readiness")
        inv = issuer.producer_identity(UNIT)
        iid = inv["producer_invocation_id"]
        proc = Path("/proc") / str(inv["main_pid"])
        observed_mounts(proc, layout["inputs"])
        assert state_inventory(ROOT) == layout["preserved_state"]
        guard_plan = support["guard_plan"](proc, inv, fit["minimum_free_bytes"])
        release_dir = FIXTURE / "startup" / iid
        release_dir.mkdir(mode=0o755)
        release_dir.chmod(0o755)
        assert not list((ROOT / "output").iterdir())
        floor = os.statvfs(ROOT)
        assert floor.f_bavail * floor.f_frsize >= fit["minimum_free_bytes"]
        support["run"]("/usr/bin/systemd-run", "--quiet", f"--unit={TIMER.removesuffix('.timer')}",
            "--on-active=150ms", "--on-unit-inactive=1s", "--timer-property=AccuracySec=100ms",
            "--property=Type=oneshot", "--property=AllowedCPUs=10", "--property=CPUAffinity=10",
            f"--property=MemoryMax={GUARD_RAM}", "--property=MemorySwapMax=0",
            "--property=RuntimeMaxSec=20", "--property=StartLimitIntervalSec=0",
            GUARD["path"], guard_plan["path"], "--plan-sha256", guard_plan["sha256"], "--self-sha256", GUARD["sha256"])
        timer_armed = True
        released = issuer.issue(guard_plan, GUARD, runner, plan, TIMER, FIXTURE / "startup")
        assert released["producer"] == inv
        sample = support["wait"](lambda: support["worker_sample"](iid, guard_plan, issuer, {"worker": worker_ref}),
                                 12, "guard did not sample the exact inert executable")
        assert child.wait(timeout=25) == 0
        cursor = producer_drained(ops, iid)
        support["run"]("/usr/bin/systemctl", "stop", TIMER)
        support["wait"](support["guard_drained"], 25, "fixture guard did not drain")
        timer_armed = False
        assert_drained(ops)
        paths = (receipts / "startup-ready.json", receipts / "startup-consumed.json", ROOT / "output/finished")
        assert paths[-1].read_bytes() == b"closed\n"
        for path in paths:
            support["publish"](FIXTURE / path.name, path.read_bytes())
            path.unlink()
        assert worker_ref == ops["ref"](worker)
        worker.unlink()
        for path, expected in artifacts.items():
            assert identity(path) == expected and path.stat().st_size == 0
            path.unlink()
        receipts.rmdir()
        validate_home(layout, ROOT)
        return support["document"](FIXTURE / "startup-fixture.json", {
            "schema": PREFIX + "-retained-startup-fixture-v1",
            "runner_sha256": runner["sha256"], "issuer_sha256": issuer_ref["sha256"], "guard": GUARD,
            "fixture_drained": True, "actual_historical_worker_started": False, "initial_output_empty": True,
            "invocation": iid, "guard_plan": guard_plan, "first_protected_worker": sample, "release": released,
            "readonly_input_count": len(layout["inputs"]), "fixture_layout": ops["ref"](KIT / "fixture-layout.json"),
            "original_run_root_reusable": True, "fixture_fit": fit_ref, "producer_pid1_success_cursor": cursor,
        })
    finally:
        if child is not None and child.poll() is None:
            support["run"]("/usr/bin/systemctl", "stop", UNIT)
            child.wait(timeout=30)
        if timer_armed:
            support["run"]("/usr/bin/systemctl", "stop", TIMER)
            support["wait"](support["guard_drained"], 25, "fixture guard did not drain")


def profile_from_fixture(ops, support, fixture_ref, draft, layout):
    name = PREFIX + "-retained-startup-fixture-v1"
    fixture = ops["bound"](fixture_ref)
    assert fixture_ref["path"] == str(FIXTURE / "startup-fixture.json")
    assert fixture["schema"] == name and fixture["guard"] == GUARD
    assert fixture["fixture_drained"] is fixture["original_run_root_reusable"] is True
    assert fixture["actual_historical_worker_started"] is False and fixture["readonly_input_count"] == 7
    assert fixture["fixture_layout"] == ops["ref"](KIT / "fixture-layout.json")
    assert fixture["producer_pid1_success_cursor"] == producer_drained(ops, fixture["invocation"])
    validate_home(layout, ROOT)
    assert_drained(ops)
    runner = ops["ref"](KIT / "epoch227_checkpoint_startup.py")
    issuer = ops["ref"](KIT / "epoch227_split_startup.py")
    assert (fixture["runner_sha256"], fixture["issuer_sha256"]) == (runner["sha256"], issuer["sha256"])
    release = fixture["release"]
    plan_ref = fixture["guard_plan"]
    assert release["guard_plan"] == plan_ref
    assert release["producer"]["unit"] == UNIT
    assert release["producer"]["producer_invocation_id"] == fixture["invocation"]
    assert plan_ref["path"] == str(FIXTURE / "guard-plan.json")
    plan = ops["bound"](plan_ref)
    assert plan["unit"] == UNIT and plan["invocation_id"] == fixture["invocation"]
    assert plan["worker_root"] == str(ROOT)
    assert release["source_sample"]["sha256"] == release["published_sample"]["sha256"]
    for binding in (release["published_sample"], fixture["first_protected_worker"]):
        sample = ops["bound"](binding)
        assert sample["plan"] == plan_ref["path"] and sample["plan_sha256"] == plan_ref["sha256"]
        assert sample["producer_invocation_id"] == fixture["invocation"]
        assert sample["guard_sha256"] == GUARD["sha256"] and sample["trip_reason"] is None
        assert sample["epoch227_split_storage"]["error"] is None
        assert sample["epoch227_split_storage"]["binding"] == plan["epoch227_split_storage"]

    if not PROFILE.exists():
        PROFILE.mkdir(mode=0o700)
    assert PROFILE.resolve() == PROFILE and PROFILE.stat().st_uid == 0
    capability_path = PROFILE / "capability.json"
    capability_raw = (KIT / "capability.json").read_bytes()
    if capability_path.exists():
        capability = ops["ref"](capability_path)
        assert capability_path.read_bytes() == capability_raw
    else:
        capability = support["publish"](capability_path, capability_raw)
    profile = draft | {
        "runner": runner, "issuer": issuer, "guard": GUARD,
        "startup_fixture": fixture_ref, "capability": capability,
    }
    assert profile["production_authorized"] is profile["publication_authorized"] is profile["launch_admitted"] is False
    target = PROFILE / "profile.json"
    if target.exists():
        reference = ops["ref"](target)
        assert ops["bound"](reference) == profile
        return reference
    return support["document"](target, profile)


def admit_fixture(action, ops, peer, support, linked, release_ref, inputs):
    ref, bound, props = (ops[key] for key in ("ref", "bound", "props"))
    assets, draft, layout = inputs
    release = bound(release_ref)
    assert release["publication_authorized"] is False
    assert bound(release["qualification"])["same_cutoff_equivalent"] is True
    assert release["roster"] == ref(release["roster"]["path"])
    assert release["cadence_entry"] == ref(release["cadence_entry"]["path"])
    before = standing_window(ops, peer, release)
    quote = BASE / f"horizon262-foundation-roster-227-98241655-retained-inert-{time.time_ns()}"
    census = json.loads(ops["run"](release["roster"]["path"], str(quote), "--active-census", timeout=75))
    assert census == ref(quote / "roster.json")
    roster = bound(census)
    _, fleet = peer["standing_sample"](ops, roster)
    cap = roster["capacity"]
    assert cap["fits"] and roster["admission_issued"] is roster["publication_authorized"] is False
    linked["protect_226"](roster, fleet)

    def refreshed():
        if standing_window(ops, peer, release) != before or not 0 <= time.time() - roster["recorded_unix_seconds"] < 90:
            raise Waiting("standing cutoff or native census changed")
        owners, guards, terminal231 = linked["protected"](ops, peer, roster)
        return owners, guards, linked["live_support"](ops, peer, owners, guards, terminal231, roster)

    with (ops["CONTROL"] / "cycle.lock").open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        owners, guards, supplemental = refreshed()
        linked["check_cpus"](ops, FIXTURE_CPUS, owners, guards, supplemental)
        assert ROOT.stat().st_dev == KIT.stat().st_dev == roster["filesystem_device"]
        store = os.statvfs(ROOT)
        available_ram = next(
            int(line.split()[1]) * 1024 for line in Path("/proc/meminfo").read_text().splitlines()
            if line.startswith("MemAvailable:")
        )
        margins = linked["margins"](
            cap, store.f_bavail * store.f_frsize, available_ram, HOME, PRODUCER_RAM + GUARD_RAM, supplemental
        )
        intent = {
            "schema": "foundation-epoch227-98241655-retained-inert-fixture-fit-v1",
            "recorded_unix_seconds": time.time(), "census": census, "release": release_ref,
            "standing_completion": roster["completion"], "cadence_invocation_id": before[0]["InvocationID"],
            "next_cutoff_monotonic_usec": before[1], "fixture_assets": assets,
            "minimum_free_bytes": cap["guard_floor_bytes"], "margins": margins,
            "guard": GUARD, "owners": owners, "guard_units": guards, "support": supplemental,
            "producer_memory_bytes": PRODUCER_RAM, "guard_memory_bytes": GUARD_RAM, "home_bytes": HOME,
            "physical_cpus": sorted(linked["physical_group"](FIXTURE_CPUS)),
            "admission_issued": action == "qualify", "replay_admitted": False, "publication_authorized": False,
        }
        if action == "quote":
            return intent
        if min(margins.values()) < 0:
            raise Waiting(f"native fixture margins are short: {margins}")
        assert not FIXTURE.exists()
        assert props(UNIT, "LoadState,ActiveState,Job") == {"LoadState": "not-found", "ActiveState": "inactive", "Job": ""}
        assert_drained(ops)
        validate_home(layout, ROOT)
        validate_bindings(layout["inputs"], ROOT, RUNTIME_INPUTS / "epoch-hashes.txt", Path(draft["bootstrap"]["path"]))
        if refreshed() != (owners, guards, supplemental):
            raise Waiting("a protected owner changed before fixture admission")
        FIXTURE.mkdir(mode=0o755)
        FIXTURE.chmod(0o755)
        fit = support["document"](FIXTURE / "fixture-fit.json", intent)
        fixture = run_fixture(ops, support, fit, layout)
        profile = profile_from_fixture(ops, support, fixture, draft, layout)
        return {"fit": fit, "fixture": fixture, "profile": profile, "replay_admitted": False}


def main():
    assert os.geteuid() == 0 and __debug__ and KIT == DEPLOYED
    os.umask(0o077)
    action, *args = sys.argv[1:]
    assert (action in {"quote", "qualify"} and len(args) == 2) or (action == "profile" and not args)
    support = runpy.run_path(str(KIT / "fixture_support.py"))
    assert support["ref"](HELPER)["sha256"] == "31ac82e5f96ad654a896247001e468921e248a45a7a30e171794613e169b5f0b"
    ops = runpy.run_path(str(HELPER))
    inputs = checked_assets(ops, support)
    linked = runpy.run_path(str(LINK_ADMIT))
    peer_waiting = Waiting
    if action != "profile":
        peer_ref = support["ref"](PEER)
        assert peer_ref["sha256"] == "7427b2bfe7957114ddcab2aefb73cd9f17c382354e0804d51365206d30aec835"
        peer = runpy.run_path(str(PEER))
        peer_waiting = peer["Waiting"]
    with (KIT / "controller.lock").open("ab") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            if action == "profile":
                _, draft, layout = inputs
                result = profile_from_fixture(ops, support, ops["ref"](FIXTURE / "startup-fixture.json"), draft, layout)
            else:
                result = admit_fixture(action, ops, peer, support, linked, {"path": args[0], "sha256": args[1]}, inputs)
        except (Waiting, BlockingIOError, linked["Waiting"], peer_waiting) as issue:
            result = {"waiting": str(issue), "admission_issued": False, "replay_admitted": False}
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
