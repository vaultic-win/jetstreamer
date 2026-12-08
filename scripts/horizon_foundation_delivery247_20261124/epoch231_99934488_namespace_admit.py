"""Qualify the retained epoch 231 mount and cgroup scope after the Node build."""

import fcntl
from hashlib import file_digest
import json
import os
from pathlib import Path
import runpy
import shutil
import stat
import subprocess
import time


BASE = Path("/var/lib/jetstreamer")
KIT = Path(__file__).resolve().parent
PARENT = BASE / "horizon231-99934488-retained-parent-preparation-v4"
STATE = BASE / "horizon231-99934488-retained-static-v1"
RELEASE = BASE / "horizon264-114072666-retained-split-fleet-v1/acceptance.json"
HELPER = BASE / "horizon224-231-retained-overlap-actors-v1/overlap-v16.py"
UNIT = "qa-foundation-231-99934488-retained-namespace-fixture-v2.service"
BUILD_UNIT = "qa-foundation-231-99934488-retained-parent-build-v4.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99934488-retained-v1")
CPU = 7
RAM = 128 << 20
CADENCE_FIELDS = "ActiveState,Job,Result,ExecStart"


class Waiting(Exception):
    pass


def main():
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    with HELPER.open("rb") as stream:
        assert file_digest(stream, "sha256").hexdigest() == "31ac82e5f96ad654a896247001e468921e248a45a7a30e171794613e169b5f0b"
    ops = runpy.run_path(str(HELPER))
    ref, bound, props, run, seal, cpus, closed = (ops[key] for key in ("ref", "bound", "props", "run", "seal", "cpus", "closed"))
    forecast = ref(STATE / "runtime-input-prospect.json")
    assert forecast["sha256"] == "6b1fbf9ce2824aea14ff9d68fc17abaf71177185f920bd71f000d383c4e33d01"
    prospect = bound(forecast)
    assert prospect["run_root"] == str(ROOT) and prospect["replay_admitted"] is False
    assert prospect["publication_authorized"] is False
    drain_ref = ref(PARENT / "verified-drain.json")
    drain = bound(drain_ref)
    launch = bound(drain["launch"])
    report = bound(drain["build_record"])
    assert drain["launch"] == ref(PARENT / "launch.json")
    assert drain["build_record"] == ref(PARENT / "output/build.json")
    assert launch["owner"]["Id"] == BUILD_UNIT and report["invocation_id"] == launch["owner"]["InvocationID"]
    assert report["source"] == prospect["source"]
    assert report["admission_sha256"] == launch["admission"]["sha256"]
    assert report["revision"] == "931899eefe325522bf7fb2c566482a2f7097207a"
    assert len(report["tests_passed"]) == 5 and report["native_tests"] == ref(PARENT / "output/native-tests.txt")
    worker = prospect["historical_worker"]
    assert drain["worker"] == report["worker"] == worker
    assert drain["worker_drain"] == report["worker_drain"] == prospect["worker_drain"]
    assert drain["replay_admitted"] is report["replay_admitted"] is False
    assert drain["publication_authorized"] is report["publication_authorized"] is False
    _, cursor = closed(BUILD_UNIT, launch["owner"]["InvocationID"])
    assert cursor == drain["pid1_success_cursor"]
    compiled = {"node": report["node"], "worker": worker}
    assert drain["node"] == compiled["node"] == ref(PARENT / "output/jetstreamer-node")
    disk = (32 << 20) + sum(Path(item["path"]).stat().st_size for item in compiled.values())
    small = {key: prospect[key] for key in ("source", "checkpoint_table", "genesis", "projection",
                                           "bootstrap_terminal", "bootstrap_verification")}
    assert all(ref(item["path"]) == item for item in small.values())
    fixture = ref(KIT / "fixture.py")
    release_ref = ref(RELEASE)
    release = bound(release_ref)
    assert release["roster"] == ref(release["roster"]["path"])
    assert bound(release["qualification"])["same_cutoff_equivalent"]

    def window():
        cadence = props(ops["CADENCE"], CADENCE_FIELDS)
        if cadence["ActiveState"] != "inactive" or cadence["Job"] or cadence["Result"] != "success":
            raise Waiting("standing observation is active")
        assert release["binding"]["path"] + " run" in cadence["ExecStart"]
        assert props(ops["TIMER"], "ActiveState,InvocationID") == {
            "ActiveState": "active", "InvocationID": ops["TIMER_IID"],
        }
        tick = run("busctl", "get-property", "org.freedesktop.systemd1",
                   "/org/freedesktop/systemd1/unit/foundation_2dpublication_2dcadence_2dv222_2etimer",
                   "org.freedesktop.systemd1.Timer", "NextElapseUSecMonotonic")
        if int(tick.split()[1]) / 1e6 - time.monotonic() <= 155:
            raise Waiting("standing observation is too close")
        return cadence

    def qualify():
        before = window()
        quote = BASE / f"horizon262-foundation-roster-231-99934488-namespace-{time.time_ns()}"
        result = subprocess.run([release["roster"]["path"], str(quote), "--active-census"],
                                capture_output=True, text=True, timeout=75)
        if result.returncode:
            if any(phrase in result.stderr for phrase in ("lock is busy", "changed across", "stale/future evidence")):
                raise Waiting(result.stderr.strip())
            result.check_returncode()
        fit = json.loads(result.stdout)
        assert fit == ref(quote / "roster.json")
        roster = bound(fit)
        cap = roster["capacity"]
        if not cap["fits"]:
            raise Waiting(f"protected roster shortfall in {fit}")
        assert roster["admission_issued"] is roster["publication_authorized"] is False
        if cap["protected_226_suffix_state"] != "verified-closed":
            assert cap["protected_226_suffix_state"] == "outside-quote"
            assert cap["pending_suffix226_disk_bytes"] == cap["pending_suffix226_memory_bytes"] == 0
            assert all(roster[key] is None for key in (
                "active_delivery_226_claim", "active_suffix_226_registration",
                "active_assembly_226_registration", "active_verification_226_launch", "active_holding_226_launch",
            ))
            fleet = bound(roster["fleet"], sealed=False)
            assert (fleet["first_epoch"], fleet["last_epoch"]) == (201, 300)
            [pair] = [row for row in fleet["inventory"]["entries"] if row["epoch"] == 226]
            assert pair["state"] == "ready-pair" and pair["sidecar_sha256"] == pair["archive_metadata_sha256"]
        with (ops["CONTROL"] / "cycle.lock").open("rb") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise Waiting("standing observation holds the operation lock") from None
            if window() != before or not 0 <= time.time() - roster["recorded_unix_seconds"] < 90:
                raise Waiting("standing observation changed during the quote")
            owners = {name: props(name) for name in roster["owners"]}
            if any(owner != {key: roster["owners"][name]["systemd"][key] for key in owner}
                   for name, owner in owners.items()):
                raise Waiting("protected owner changed during the quote")
            guards = {}
            for guard in roster["periodic_guards"].values():
                assert props(guard["timer"], "ActiveState,InvocationID,Unit") == {
                    "ActiveState": "active", "InvocationID": guard["timer_invocation_id"], "Unit": guard["unit"],
                }
                guards[guard["unit"]] = props(guard["unit"], "AllowedCPUs")
            live = {line.split()[0] for line in run(
                "systemctl", "list-units", "--type=service", "--state=running,activating",
                "--plain", "--no-pager", "--no-legend",
            ).splitlines() if line.startswith(("horizon-", "epoch", "foundation-", "qa-", "archive-",
                                               "jetstreamer-", "gent-foundation"))}
            if "gent-foundation-dashboard.service" in live:
                raise Waiting("dashboard publisher is still active")
            if "qa-foundation-264-114072666-retained-private-verification-v1.service" in live - owners.keys():
                raise Waiting("epoch 264 PoH verification is still active")
            support = ops["supplemental"](live, owners, guards)
            physical = {CPU, CPU + 64}
            assert cpus(Path(f"/sys/devices/system/cpu/cpu{CPU}/topology/thread_siblings_list").read_text()) == physical
            if any(not cpus(owner["AllowedCPUs"]).isdisjoint(physical)
                   for owner in (*owners.values(), *guards.values(), *(item["owner"] for item in support.values()))):
                raise Waiting("fixture CPU siblings are occupied")
            for task in Path("/proc").glob("[0-9]*/task/[0-9]*"):
                try:
                    mask = os.sched_getaffinity(int(task.name))
                    if len(mask) != os.cpu_count() and not mask.isdisjoint(physical) and (task / "cmdline").read_bytes():
                        raise Waiting(f"fixture CPU siblings have affine task {task}")
                except (FileNotFoundError, ProcessLookupError):
                    continue
            fs = os.statvfs(ROOT.parent)
            assert ROOT.parent.stat().st_dev == KIT.stat().st_dev == roster["filesystem_device"]
            reserve_disk = disk + sum(item["disk_bytes"] for item in support.values())
            reserve_ram = RAM + sum(int(item["owner"]["MemoryMax"]) for item in support.values())
            margins = {
                "home": min(cap["available_disk_bytes"], fs.f_bavail * fs.f_frsize) - cap["required_disk_bytes"] - reserve_disk,
                "hard_ram": cap["host_total_memory_bytes"] - cap["required_hard_memory_bytes"] - reserve_ram,
                "live_ram": cap["available_memory_bytes"] - cap["required_remaining_memory_bytes"] - reserve_ram,
            }
            if min(margins.values()) < 0:
                raise Waiting(f"protected namespace margins {margins}")
            assert ref(PARENT / "verified-drain.json") == drain_ref and ref(RELEASE) == release_ref
            assert props(UNIT, "LoadState,ActiveState,Job") == {"LoadState": "not-found", "ActiveState": "inactive", "Job": ""}
            admission = seal(KIT / "admission.json", {
                "schema": "foundation-epoch231-99934488-retained-namespace-admission-v1",
                "fit": fit, "prospect": forecast, "parent_drain": drain_ref, "fixture": fixture,
                "release": release_ref, "support": support, "margins": margins, "disk_bytes": disk,
                "ram_bytes": RAM, "cpus": [CPU], "replay_admitted": False, "publication_authorized": False,
            })
            layout_ref = prepare(prospect, forecast, compiled, small, ref)
            layout = bound(layout_ref)
            result = run_fixture(layout, layout_ref, fixture)
            _, success = closed(UNIT, result["invocation_id"])
            assert set(ROOT.iterdir()) == {ROOT / "ledger", ROOT / "scratch"}
            assert not list((ROOT / "scratch").iterdir())
            print(json.dumps(seal(KIT / "completion.json", {
                "schema": "foundation-epoch231-99934488-retained-namespace-completion-v1",
                "admission": admission, "layout": layout_ref, "fixture": result,
                "parent_drain": drain_ref, "pid1_success_cursor": success, "replay_admitted": False,
                "publication_authorized": False,
            })), flush=True)

    with (KIT / "controller.lock").open("ab") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        if (KIT / "completion.json").exists():
            assert bound(ref(KIT / "completion.json"))["parent_drain"] == drain_ref
            return
        assert not (KIT / "admission.json").exists()
        deadline = time.monotonic() + 3300
        last = None
        while time.monotonic() < deadline:
            try:
                qualify()
                return
            except Waiting as reason:
                if str(reason) != last:
                    print(str(reason), flush=True)
                    last = str(reason)
                time.sleep(12)
        raise TimeoutError(f"no protected namespace window: {last}")


def prepare(prospect, forecast, compiled, small, ref):
    assets = KIT / "images"
    assets.mkdir(mode=0o700, exist_ok=True)
    assert assets.resolve(strict=True) == assets and assets.stat().st_uid == 0
    os.chown(assets, 0, 1000)
    os.chmod(assets, 0o750)
    path = KIT / "layout.json"
    if path.is_file():
        layout_ref = ref(path)
        layout = json.loads(path.read_bytes())
        assert layout["prospect"] == forecast and layout["run_root"] == str(ROOT)
        assert layout["indices"] == prospect["compact_readonly_indices"]
        assert layout["snapshot"] == {"target": prospect["snapshot"]["path"], "identity": prospect["snapshot"]}
        assert layout["small_inputs"] == small
        assert set(layout["images"]) == set(compiled)
        for name, image in layout["images"].items():
            target = assets / Path(compiled[name]["path"]).name
            assert target.resolve(strict=True) == target
            details = target.stat()
            assert stat.S_ISREG(details.st_mode) and details.st_nlink == 1
            assert (details.st_uid, details.st_gid, stat.S_IMODE(details.st_mode)) == (0, 1000, 0o550)
            assert ref(target) == image and image["sha256"] == compiled[name]["sha256"]
        return layout_ref
    images = {}
    for name, item in compiled.items():
        source = Path(item["path"])
        assert source.resolve(strict=True) == source
        details = source.stat()
        assert stat.S_ISREG(details.st_mode) and not details.st_mode & 0o222
        assert details.st_uid == (1000 if name == "worker" else 0)
        target = assets / source.name
        with source.open("rb") as src, target.open("xb") as dst:
            os.fchown(dst.fileno(), 0, 1000)
            os.fchmod(dst.fileno(), 0o550)
            shutil.copyfileobj(src, dst)
            dst.flush()
            os.fsync(dst.fileno())
        images[name] = ref(target)
        assert images[name]["sha256"] == item["sha256"]
    directory = os.open(assets, os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)
    for folder in (ROOT, ROOT / "scratch", ROOT / "ledger", ROOT / "ledger/compact-indexes",
                   ROOT / "ledger/compact-indexes/230", ROOT / "ledger/compact-indexes/231"):
        folder.mkdir(mode=0o700)
        os.chown(folder, 1000, 1000)
    indices = prospect["compact_readonly_indices"]
    assert len(indices) == 3
    for item in indices:
        dest = Path(item["target"])
        assert dest.is_relative_to(ROOT / "ledger/compact-indexes")
        dest.touch(mode=0o400, exist_ok=False)
    snapshot = prospect["snapshot"]
    with path.open("x") as file:
        os.fchmod(file.fileno(), 0o444)
        json.dump({"run_root": str(ROOT), "prospect": forecast, "indices": indices, "images": images,
                   "snapshot": {"target": snapshot["path"], "identity": snapshot}, "small_inputs": small},
                  file, sort_keys=True)
        file.write("\n")
        file.flush()
        os.fsync(file.fileno())
    directory = os.open(KIT, os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)
    return ref(path)


def run_fixture(layout, layout_ref, fixture):
    mounts = [f"{row['source']}:{row['target']}" for row in layout["indices"]]
    mounts.extend((layout["snapshot"]["target"], layout_ref["path"], fixture["path"]))
    mounts.extend(item["path"] for item in (*layout["small_inputs"].values(), *layout["images"].values()))
    options = ("User=1000", "Group=1000", f"AllowedCPUs={CPU}", f"CPUAffinity={CPU}", f"MemoryMax={RAM}",
               "MemorySwapMax=0", "RuntimeMaxSec=35", "TasksMax=14", "ProtectHome=read-only",
               "ProtectSystem=strict", "PrivateNetwork=yes", "NoNewPrivileges=yes", "Restart=no", "UMask=0077",
               f"TemporaryFileSystem={ROOT}/scratch:rw,size=96G,noswap,nosuid,nodev,mode=0700,uid=1000,gid=1000",
               "BindReadOnlyPaths=" + " ".join(mounts))
    result = subprocess.run(["systemd-run", "--quiet", "--wait", "--pipe", "--service-type=exec", "--unit=" + UNIT,
                             *("--property=" + opt for opt in options), "--", "/usr/bin/python3", "-IB",
                             fixture["path"], layout_ref["path"], layout_ref["sha256"]],
                            capture_output=True, timeout=60)
    for name, body in (("stdout", result.stdout), ("stderr", result.stderr)):
        with (KIT / f"fixture.{name}").open("xb") as file:
            os.fchmod(file.fileno(), 0o400)
            file.write(body)
            file.flush()
            os.fsync(file.fileno())
    if result.returncode:
        raise RuntimeError(result.stderr.decode(errors="replace"))
    observed = json.loads(result.stdout)
    assert observed["schema"] == "foundation-epoch231-99934488-retained-namespace-fixture-v1"
    assert observed["uid"] == 1000 and observed["cpus"] == [CPU] and observed["scratch_no_swap_bytes"] == 96 << 30
    assert observed["layout_sha256"] == layout_ref["sha256"] and observed["images"] == layout["images"]
    assert observed["indices"] == 3 and observed["replay_started"] is observed["publication_authorized"] is False
    return observed


if __name__ == "__main__":
    main()
