"""Build the worker for the retained epoch 231 extension inside a protected window."""

import fcntl
from hashlib import file_digest
import json
import os
from pathlib import Path
import runpy
import stat
import subprocess
import sys
import time

BASE = Path("/var/lib/jetstreamer")
KIT = BASE / "horizon231-99934488-retained-worker-preparation-v1"
UNIT = "qa-foundation-231-99934488-retained-worker-build-v1.service"
RELEASE = BASE / "horizon264-114072666-retained-split-fleet-v1/acceptance.json"
HELPER = BASE / "horizon224-231-retained-overlap-actors-v1/overlap-v16.py"
SELECTOR = "qa-foundation-296-restored-prefix-selection-v1.service"
SELECTOR_RUN = BASE / "horizon296-virtual-assembly-inputs-v1/prefix-selection-run-v1"
HOLDER = "foundation-296-retained-prefix-restore-v1.service"
RAM, DISK, RUNTIME = 24 << 30, 64 << 20, 840
CPUS = {36, 37}
PHYSICAL = CPUS | {cpu + 64 for cpu in CPUS}
CADENCE_FIELDS = "ActiveState,Job,ExecStart,Result"


class Waiting(Exception):
    pass


def main():
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    ops = runpy.run_path(str(HELPER))
    ref, bound, props, run, seal, cpus = (ops[key] for key in ("ref", "bound", "props", "run", "seal", "cpus"))
    assert ref(HELPER)["sha256"] == "31ac82e5f96ad654a896247001e468921e248a45a7a30e171794613e169b5f0b"
    recipe_ref = ref(KIT / "recipe.json")
    assert recipe_ref["sha256"] == "4164b694090291ab46ced35395167e80ba2bbbd4fd1ae97a7bacd8233694277f"
    recipe = bound(recipe_ref)
    build, fixture = (ref(KIT / name) for name in ("build.sh", "preflight.py"))
    assert (build["sha256"], fixture["sha256"]) == (recipe["actor_sha256"], recipe["preflight_sha256"])
    scope = bound(recipe["source"])
    assert recipe["feature"] == "epoch231-retained-99934488"
    assert (scope["epoch"], scope["first_slot"], scope["last_slot"]) == (231, 99919375, 99934488)
    assert not scope["replay_admitted"] and not scope["publication_authorized"]
    drain = bound(scope["predecessor_verified_drain"])
    assert drain["pid1_success_cursor"] and bound(drain["completion"])["full_poh_verified"]
    release_ref = ref(RELEASE)
    release = bound(release_ref)
    assert release["roster"] == ref(release["roster"]["path"])
    assert release["binding"] == ref(release["binding"]["path"])
    qualification = bound(release["qualification"])
    assert qualification["roster"] == release["roster"] and qualification["same_cutoff_equivalent"]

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
        remaining = int(tick.split()[1]) / 1e6 - time.monotonic()
        if remaining <= RUNTIME + 65:
            raise Waiting("next standing observation is too close for the build")
        # The current selector requires 900 seconds plus 100 seconds of cadence clearance.
        if (remaining > 1000 and props(HOLDER, "ActiveState")["ActiveState"] == "active"
                and not (SELECTOR_RUN / "launch.json").is_file()):
            raise Waiting("epoch 296 has priority in a window that can fit its selector")
        return cadence

    def admit():
        before = window()
        path = BASE / f"horizon262-foundation-roster-231-99934488-worker-{time.time_ns()}"
        census = subprocess.run([release["roster"]["path"], str(path), "--active-census"],
                                capture_output=True, text=True, timeout=75)
        if census.returncode:
            if any(term in census.stderr for term in ("lock is busy", "changed across", "stale/future evidence")):
                raise Waiting(census.stderr.strip())
            census.check_returncode()
        fit = json.loads(census.stdout)
        assert fit == ref(path / "roster.json")
        roster = bound(fit)
        cap = roster["capacity"]
        if not cap["fits"]:
            raise Waiting(f"protected roster has a shortfall: {fit}")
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
            [pair] = [entry for entry in fleet["inventory"]["entries"] if entry["epoch"] == 226]
            assert pair["state"] == "ready-pair" and pair["sidecar_sha256"] == pair["archive_metadata_sha256"]
        with (ops["CONTROL"] / "cycle.lock").open("rb") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise Waiting("standing observation holds the operation lock") from None
            if window() != before or not 0 <= time.time() - roster["recorded_unix_seconds"] < 90:
                raise Waiting("standing observation changed during the quote")
            owners = {name: props(name) for name in roster["owners"]}
            if any(actor != {key: roster["owners"][name]["systemd"][key] for key in actor}
                   for name, actor in owners.items()):
                raise Waiting("protected owner changed during the quote")
            guards = {}
            for guard in roster["periodic_guards"].values():
                assert props(guard["timer"], "ActiveState,InvocationID,Unit") == {
                    "ActiveState": "active", "InvocationID": guard["timer_invocation_id"], "Unit": guard["unit"],
                }
                guards[guard["unit"]] = props(guard["unit"], "AllowedCPUs")
            running = {line.split()[0] for line in run(
                "systemctl", "list-units", "--type=service", "--state=running,activating",
                "--plain", "--no-pager", "--no-legend",
            ).splitlines() if line.startswith(("epoch", "qa-", "horizon-", "foundation-", "archive-",
                                               "jetstreamer-", "gent-foundation"))}
            if "gent-foundation-dashboard.service" in running:
                raise Waiting("standing dashboard publisher is completing the accepted observation")
            support = ops["supplemental"](running - {SELECTOR}, owners, guards)
            if SELECTOR in running - owners.keys():
                launch_ref = ref(SELECTOR_RUN / "launch.json")
                launch = bound(launch_ref)
                actor = props(SELECTOR)
                terms = bound(launch["admission"])
                assert launch["admission"] == ref(SELECTOR_RUN / "admission.json") and launch["owner"] == actor
                assert terms["schema"] == "foundation-epoch296-restored-prefix-selection-admission-v1"
                assert terms["cpus"] == [30, 31] and terms["ram_bytes"] == 8 << 30
                assert terms["publication_authorized"] is False and actor["MemorySwapMax"] == "0"
                assert actor["MemoryMax"] == str(terms["ram_bytes"]) and actor["ActiveState"] == "active"
                support[SELECTOR] = {"owner": actor, "disk_bytes": terms["disk_bytes"], "receipt": launch_ref}
            if any(not cpus(actor["AllowedCPUs"]).isdisjoint(PHYSICAL)
                   for actor in (*owners.values(), *guards.values(), *(row["owner"] for row in support.values()))):
                raise Waiting("candidate sibling CPUs are occupied")
            for cpu in CPUS:
                assert cpus(Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list").read_text()) == {cpu, cpu + 64}
            for path in Path("/proc").glob("[0-9]*/task/[0-9]*"):
                try:
                    mask = os.sched_getaffinity(int(path.name))
                    if len(mask) != os.cpu_count() and not mask.isdisjoint(PHYSICAL) and (path / "cmdline").read_bytes():
                        raise Waiting(f"candidate sibling CPUs have affine task {path}")
                except (FileNotFoundError, ProcessLookupError):
                    continue
            fs = os.statvfs(KIT)
            assert KIT.stat().st_dev == roster["filesystem_device"]
            reserved_disk = DISK + sum(row["disk_bytes"] for row in support.values())
            reserved_ram = RAM + sum(int(row["owner"]["MemoryMax"]) for row in support.values())
            margins = {
                "home": min(cap["available_disk_bytes"], fs.f_bavail * fs.f_frsize) - cap["required_disk_bytes"] - reserved_disk,
                "hard_ram": cap["host_total_memory_bytes"] - cap["required_hard_memory_bytes"] - reserved_ram,
                "live_ram": cap["available_memory_bytes"] - cap["required_remaining_memory_bytes"] - reserved_ram,
            }
            if min(margins.values()) < 0:
                raise Waiting(f"protected compiler margins {margins}")
            assert props(UNIT, "LoadState,ActiveState,Job") == {"LoadState": "not-found", "ActiveState": "inactive", "Job": ""}
            assert ref(RELEASE) == release_ref and ref(KIT / "build.sh") == build and ref(KIT / "preflight.py") == fixture
            assert ref(KIT / "recipe.json") == recipe_ref and not list((KIT / "output").iterdir())
            admission = seal(KIT / "admission.json", {
                "schema": "foundation-epoch231-99934488-retained-worker-build-admission-v1",
                "release": release_ref, "census": fit, "support": support, "margins": margins,
                "recipe": recipe_ref, "actor": build, "preflight": fixture, "cpus": sorted(CPUS),
                "ram_bytes": RAM, "home_bytes": DISK, "revision": recipe["revision"],
                "replay_admitted": False, "publication_authorized": False,
            })
            settings = (
                "AllowedCPUs=36-37", "CPUAffinity=36-37", "MemoryMax=24G", "MemorySwapMax=0", "TasksMax=160",
                f"RuntimeMaxSec={RUNTIME}", "ProtectSystem=strict", "ProtectHome=read-only", "PrivateNetwork=yes",
                "NoNewPrivileges=yes", "UMask=0077", "OOMPolicy=kill", "Restart=no", "KillMode=control-group",
                "TemporaryFileSystem=/tmp:size=8G,noswap,mode=1777", f"ReadWritePaths={KIT / 'output'}",
                "User=ubuntu", "Group=ubuntu", f"LoadCredential=admission.json:{admission['path']}",
                f"StandardOutput=append:{KIT / 'build.log'}", f"StandardError=append:{KIT / 'build.log'}",
            )
            run("systemd-run", "--quiet", "--service-type=exec", "--unit=" + UNIT,
                *("--property=" + setting for setting in settings), "--", "/usr/bin/bash", build["path"])
            owner = props(UNIT)
            assert owner["InvocationID"] and owner["ActiveState"] == "active" and owner["AllowedCPUs"] == "36-37"
            assert int(owner["MemoryMax"]) == RAM and owner["MemorySwapMax"] == "0"
            launch = seal(KIT / "launch.json", {"admission": admission, "owner": owner})
            print(json.dumps(launch), flush=True)
            return launch

    def finish(launch):
        owner = bound(launch)["owner"]
        deadline = time.monotonic() + RUNTIME + 20
        while props(UNIT, "ActiveState")["ActiveState"] in ("active", "activating", "deactivating"):
            assert time.monotonic() < deadline
            time.sleep(5)
        _, cursor = ops["closed"](UNIT, owner["InvocationID"])
        output = KIT / "output"

        def artifact(name):
            path = output / name
            assert path.resolve() == path
            descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
            with os.fdopen(descriptor, "rb") as stream:
                info = os.fstat(stream.fileno())
                assert stat.S_ISREG(info.st_mode) and info.st_uid == 1000
                if name == "worker.json" and stat.S_IMODE(info.st_mode) == 0o600:
                    # This is the compiler's private report, written under umask 0077.
                    os.fchmod(stream.fileno(), 0o400)
                    os.fsync(stream.fileno())
                assert not os.fstat(stream.fileno()).st_mode & 0o222
                checksum = file_digest(stream, "sha256").hexdigest()
            return {"path": str(path), "sha256": checksum}

        build_record = artifact("worker.json")
        proof = json.loads(Path(build_record["path"]).read_bytes())
        worker = artifact("jetstreamer-historical-worker-v1-6-20")
        assert proof["schema"] == "foundation-epoch231-99934488-retained-worker-build-v1"
        assert proof["invocation_id"] == owner["InvocationID"] and proof["source"] == recipe["revision"]
        assert proof["admission_sha256"] == bound(launch)["admission"]["sha256"]
        assert proof["worker_sha256"] == worker["sha256"] and proof["worker_bytes"] == Path(worker["path"]).stat().st_size
        assert proof["native_tests_passed"] == 3 and proof["publication_authorized"] is False
        assert artifact("native-tests.txt")["sha256"] == proof["native_tests_sha256"]
        result = seal(KIT / "verified-drain.json", {
            "launch": launch, "build_record": build_record, "worker": worker, "pid1_success_cursor": cursor,
            "replay_admitted": False, "publication_authorized": False,
        })
        print(json.dumps(result), flush=True)

    assert sys.argv[1:] in (["--check"], ["--await"])
    if sys.argv[1:] == ["--check"]:
        print(json.dumps({"recipe": recipe_ref, "input_scope": recipe["source"], "build_admitted": False}))
        return
    with (KIT / "controller.lock").open("ab") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if (KIT / "verified-drain.json").is_file():
            print(json.dumps(ref(KIT / "verified-drain.json")), flush=True)
            return
        if (KIT / "launch.json").is_file():
            finish(ref(KIT / "launch.json"))
            return
        assert not (KIT / "admission.json").exists()
        deadline = time.monotonic() + 3600
        last = None
        while True:
            try:
                launch = admit()
                break
            except Waiting as problem:
                if str(problem) != last:
                    print(str(problem), flush=True)
                    last = str(problem)
                if time.monotonic() >= deadline:
                    raise
                time.sleep(20)
        finish(launch)


if __name__ == "__main__":
    main()
