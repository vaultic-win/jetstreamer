"""Admit the receipt-bound epoch 230 parent at a fresh Foundation cutoff."""
import fcntl
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

BASE = Path("/var/lib/jetstreamer")
KIT = BASE / "horizon230-99633916-retained-parent-preparation-v1"
WORKER_KIT = BASE / "horizon230-99633916-retained-worker-preparation-v1"
WORKER_DISPATCH = "checkpoint-foundation-230-99633916-worker.service"
NATIVE = "qa-foundation-230-99633916-retained-parent-build-v1.service"
WORKER_CONTROL_SHA = "7427b2bfe7957114ddcab2aefb73cd9f17c382354e0804d51365206d30aec835"
PATH_PREFIX = "scripts/horizon_foundation_delivery247_20261124"
HOME, RAM, RUNTIME, CLEARANCE = 256 << 20, 28 << 30, 520, 65


def shared():
    # Reuse the installed worker controller's incumbent and support accounting.
    import hashlib
    pinned = WORKER_KIT / "admit.py"
    with pinned.open("rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == WORKER_CONTROL_SHA
    worker = runpy.run_path(str(pinned))
    helper = worker["HELPER"]
    assert worker["checksum"](helper) == worker["HELPER_SHA"]
    ops = runpy.run_path(str(helper))
    return worker, ops


def window(worker, ops, release):
    props, run = ops["props"], ops["run"]
    cadence = props(ops["CADENCE"], worker["CADENCE_FIELDS"])
    waiting = worker["Waiting"]
    if cadence["ActiveState"] != "inactive" or cadence["Job"] or cadence["Result"] != "success":
        raise waiting("standing Foundation observation has not finished successfully")
    if release["cadence_entry"]["path"] + " run ;" not in cadence["ExecStart"]:
        raise waiting("the standing cadence moved to a different qualified release")
    timer = props(ops["TIMER"], "ActiveState,InvocationID")
    if timer != {"ActiveState": "active", "InvocationID": ops["TIMER_IID"]}:
        raise waiting("the standing timer identity changed")
    dispatcher = props(WORKER_DISPATCH, "ActiveState,Job,Result")
    if dispatcher != {"ActiveState": "inactive", "Job": "", "Result": "success"}:
        raise waiting("worker dispatch has not drained successfully")
    tick = run("busctl", "get-property", "org.freedesktop.systemd1",
               "/org/freedesktop/systemd1/unit/foundation_2dpublication_2dcadence_2dv222_2etimer",
               "org.freedesktop.systemd1.Timer", "NextElapseUSecMonotonic")
    next_tick = int(tick.split()[1])
    remaining = next_tick / 1e6 - time.monotonic()
    if remaining <= RUNTIME + CLEARANCE:
        raise waiting(f"standing timer is in {remaining:.1f}s, parent needs more than {RUNTIME + CLEARANCE}s")
    return cadence, next_tick


def margins(cap, live_home, support):
    disk = HOME + sum(row["disk_bytes"] for row in support.values())
    ram = RAM + sum(int(row["owner"]["MemoryMax"]) for row in support.values())
    return {
        "home": min(cap["available_disk_bytes"], live_home) - cap["required_disk_bytes"] - disk,
        "hard_ram": cap["host_total_memory_bytes"] - cap["required_hard_memory_bytes"] - ram,
        "live_ram": cap["available_memory_bytes"] - cap["required_remaining_memory_bytes"] - ram,
    }


def checked_scripts(ops, draft):
    ref = ops["ref"]
    paths = {
        "parent-build.py": "epoch230_99633916_parent_build.py",
        "prepare.py": "epoch230_99633916_parent_prepare.py",
        "dispatch.py": "epoch230_99633916_parent_dispatch.py",
    }
    git = ["runuser", "-u", "ubuntu", "--", "/usr/bin/git", "-C", draft["tree"]]
    subprocess.run(git + ["merge-base", "--is-ancestor", draft["source"], "origin/account-updates"], check=True)
    from hashlib import sha256
    for target, original in paths.items():
        path = KIT / target
        assert not path.stat().st_mode & 0o222
        tracked = subprocess.check_output(git + ["show", f"origin/account-updates:{PATH_PREFIX}/{original}"])
        assert ref(path)["sha256"] == sha256(tracked).hexdigest()


def live_quote(worker, ops, release_ref, release, prepared, recipe_ref, recipe):
    ref, bound, props, run, seal = (ops[key] for key in ("ref", "bound", "props", "run", "seal"))
    waiting = worker["Waiting"]
    before = window(worker, ops, release)
    dest = BASE / f"horizon262-foundation-roster-230-99633916-parent-{time.time_ns()}"
    census = subprocess.run([release["roster"]["path"], str(dest), "--active-census"], capture_output=True,
                            text=True, timeout=75)
    if census.returncode:
        if any(term in census.stderr for term in ("lock is busy", "changed across", "stale/future evidence")):
            raise waiting(census.stderr.strip())
        raise RuntimeError(census.stderr.strip())
    quote = json.loads(census.stdout)
    assert quote == ref(dest / "roster.json")
    roster = bound(quote)
    _, fleet = worker["standing_sample"](ops, roster)
    cap = roster["capacity"]
    if not cap["fits"]:
        raise waiting(f"incumbent capacity shortfall: {quote}")
    assert not roster["admission_issued"] and not roster["publication_authorized"]
    if cap["protected_226_suffix_state"] != "verified-closed":
        assert cap["protected_226_suffix_state"] == "outside-quote"
        assert cap["pending_suffix226_disk_bytes"] == cap["pending_suffix226_memory_bytes"] == 0
        assert all(roster[key] is None for key in (
            "active_delivery_226_claim", "active_suffix_226_registration", "active_assembly_226_registration",
            "active_verification_226_launch", "active_holding_226_launch",
        ))
        [pair] = [entry for entry in fleet["inventory"]["entries"] if entry["epoch"] == 226]
        assert pair["state"] == "ready-pair" and pair["sidecar_sha256"] == pair["archive_metadata_sha256"]
    with (ops["CONTROL"] / "cycle.lock").open("rb") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as problem:
            raise waiting("standing observation holds the operation lock") from problem
        if window(worker, ops, release) != before or not 0 <= time.time() - roster["recorded_unix_seconds"] < 90:
            raise waiting("the cadence or census changed before parent admission")
        owners, guards = worker["protected"](ops, roster)
        support = worker["live_support"](ops, owners, guards)
        dispatch = props("checkpoint-foundation-230-99633916-parent.service")
        if dispatch["ActiveState"] == "active":
            assert dispatch["InvocationID"] == os.environ["INVOCATION_ID"]
            assert dispatch["MemoryMax"] == str(512 << 20) and dispatch["MemorySwapMax"] == "0"
            support[dispatch["Id"]] = {"owner": dispatch, "disk_bytes": 0}
        worker["available_cpu"](ops, owners, guards, support)
        fs = os.statvfs(KIT)
        assert KIT.stat().st_dev == roster["filesystem_device"]
        headroom = margins(cap, fs.f_bavail * fs.f_frsize, support)
        if min(headroom.values()) < 0:
            raise waiting(f"protected parent margins {headroom} from {quote}")
        assert not list((KIT / "output").iterdir())
        assert props(NATIVE, "LoadState,ActiveState,Job") == {"LoadState": "not-found", "ActiveState": "inactive", "Job": ""}
        assert ref(release_ref["path"]) == release_ref
        actor = ref(KIT / "parent-build.py")
        assert actor == prepared["parent_builder"] and ref(recipe_ref["path"]) == recipe_ref
        assert ref(recipe["worker_drain"]["path"]) == recipe["worker_drain"]
        if window(worker, ops, release) != before:
            raise waiting("cadence moved before parent start")
        admission = seal(KIT / "admission.json", {
            "schema": "foundation-epoch230-99633916-retained-parent-build-admission-v1",
            "release": release_ref, "standing_completion": roster["completion"], "census": quote,
            "guard_floor_bytes": cap["guard_floor_bytes"], "guards": roster["periodic_guards"],
            "support": support, "margins": headroom, "recipe": recipe_ref, "actor": actor,
            "worker_drain": recipe["worker_drain"], "revision": recipe["source"], "cpus": [56, 57],
            "ram_bytes": RAM, "home_bytes": HOME, "replay_admitted": False, "publication_authorized": False,
        })
        settings = (
            "AllowedCPUs=56-57", "CPUAffinity=56-57", f"MemoryMax={RAM}", "MemorySwapMax=0",
            "TasksMax=160", f"RuntimeMaxSec={RUNTIME}", "ProtectSystem=strict", "ProtectHome=read-only",
            "PrivateNetwork=yes", "NoNewPrivileges=yes", "UMask=0077", "OOMPolicy=kill", "Restart=no",
            "KillMode=control-group", "TemporaryFileSystem=/tmp:size=8G,noswap,mode=1777",
            f"ReadWritePaths={KIT / 'output'}", f"StandardOutput=append:{KIT / 'build.log'}",
            f"StandardError=append:{KIT / 'build.log'}",
        )
        run("systemd-run", "--quiet", "--service-type=exec", "--unit=" + NATIVE,
            *("--property=" + item for item in settings), "--", "/usr/bin/python3", "-IB", actor["path"], str(KIT / "output"))
        owner = props(NATIVE)
        assert owner["InvocationID"] and owner["AllowedCPUs"] == "56-57"
        assert int(owner["MemoryMax"]) == RAM and owner["MemorySwapMax"] == "0"
        return seal(KIT / "launch.json", {"admission": admission, "owner": owner})


def finish(ops, launch_ref, recipe_ref, recipe):
    ref, bound, props, seal = (ops[key] for key in ("ref", "bound", "props", "seal"))
    launch = bound(launch_ref)
    owner = launch["owner"]
    assert owner["Id"] == NATIVE and bound(launch["admission"])["recipe"] == recipe_ref
    deadline = time.monotonic() + RUNTIME + 20
    while props(NATIVE, "ActiveState")["ActiveState"] in {"active", "activating", "deactivating"}:
        assert time.monotonic() < deadline
        time.sleep(5)
    _, cursor = ops["closed"](NATIVE, owner["InvocationID"])
    output = KIT / "output"
    build_ref = ref(output / "build.json")
    build = bound(build_ref)
    assert build["schema"] == "foundation-epoch230-99633916-retained-parent-build-v1"
    assert build["source"] == recipe["source"] and build["invocation_id"] == owner["InvocationID"]
    assert build["recipe_sha256"] == recipe_ref["sha256"]
    assert build["worker"] == recipe["worker"] and build["worker_drain"] == recipe["worker_drain"]
    assert build["replay_admitted"] is build["publication_authorized"] is False
    assert build["tests_passed"] == len(recipe["test_names"])
    for key, name in (("node", "jetstreamer-node"), ("native_tests", "native-tests.txt"), ("capability", "capability.json")):
        assert build[key] == ref(output / name) and not (output / name).stat().st_mode & 0o222
    capability = bound(build["capability"])
    assert (capability["epoch"], capability["bootstrap_slot"], capability["terminal_slot"]) == (230, 99603083, 99633916)
    assert capability["worker_sha256"] == recipe["worker"]["sha256"]
    assert capability["worker_spawned"] is capability["publication_authorized"] is capability["runtime_promotion_authorized"] is False
    return seal(KIT / "verified-drain.json", {
        "launch": launch_ref, "build_record": build_ref, "node": build["node"], "capability": build["capability"],
        "worker_drain": build["worker_drain"], "pid1_success_cursor": cursor,
        "replay_admitted": False, "publication_authorized": False,
    })


def main():
    assert os.geteuid() == 0 and __debug__ and sys.argv[1:] in (["--check"], ["--dispatch"])
    os.umask(0o077)
    worker, ops = shared()
    release_ref, release, _, _ = worker["check_inputs"](ops, WORKER_KIT, True)
    prepare = runpy.run_path(str(KIT / "prepare.py"))
    prepared, draft, worker_recipe = prepare["checked_inputs"](ops, KIT, True)
    checked_scripts(ops, draft)
    if sys.argv[1:] == ["--check"]:
        try:
            window(worker, ops, release)
            cutoff = {"window_open": True}
        except worker["Waiting"] as problem:
            cutoff = {"waiting": str(problem)}
        print(json.dumps({"static": ops["ref"](KIT / "static-preparation.json"),
                          "required_window_seconds": RUNTIME + CLEARANCE,
                          "worker_drain_present": (WORKER_KIT / "verified-drain.json").is_file(),
                          "parent_admitted": False, **cutoff}))
        return
    with (KIT / "controller.lock").open("ab") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        drain = KIT / "verified-drain.json"
        if drain.is_file():
            receipt = ops["ref"](drain)
            assert ops["bound"](receipt)["launch"] == ops["ref"](KIT / "launch.json")
        else:
            try:
                if not (WORKER_KIT / "verified-drain.json").is_file():
                    raise worker["Waiting"]("verified worker drain is pending")
                window(worker, ops, release)
                recipe_ref = prepare["bind_worker"](ops, prepared, draft, worker_recipe)
                recipe = ops["bound"](recipe_ref)
                prior = KIT / "launch.json"
                if prior.is_file():
                    launch = ops["ref"](prior)
                else:
                    assert not (KIT / "admission.json").exists(), "A prior parent admission needs reconciliation"
                    launch = live_quote(worker, ops, release_ref, release, prepared, recipe_ref, recipe)
            except worker["Waiting"] as problem:
                print(json.dumps({"waiting": str(problem), "parent_admitted": False}), flush=True)
                return
            receipt = finish(ops, launch, recipe_ref, recipe)
        print(json.dumps(receipt), flush=True)


if __name__ == "__main__":
    main()
