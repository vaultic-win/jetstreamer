"""Build the retained epoch 230 worker, parent or guard inside a protected window."""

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
RELEASE = BASE / "horizon264-114065309-split-fleet-v1/acceptance.json"
HELPER = BASE / "horizon224-231-retained-overlap-actors-v1/overlap-v16.py"
SELECTOR = "qa-foundation-296-restored-prefix-selection-v1.service"
SELECTOR_RUN = BASE / "horizon296-virtual-assembly-inputs-v1/prefix-selection-run-v1"
HOLDER = "foundation-296-retained-prefix-restore-v1.service"
CPUS = {56, 57}
PHYSICAL = CPUS | {cpu + 64 for cpu in CPUS}
CADENCE_FIELDS = "ActiveState,Job,ExecStart,Result"
GUARD_KIT = BASE / "horizon230-99625903-retained-guard-build-v1"
FIXTURE_ASSETS = BASE / "horizon230-99625903-retained-guard-tools-v1"
FIXTURE_STATE = BASE / "horizon230-99625903-retained-startup-fixture-v1"
FIXTURE_ACCEPTANCE = FIXTURE_STATE / "startup-fixture.json"


class Waiting(Exception):
    pass


def main():
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    arguments = sys.argv[1:]
    component = "worker"
    if arguments[:1] in (["--parent"], ["--guard"], ["--fixture"]):
        component, arguments = arguments[0][2:], arguments[1:]
    assert arguments in (["--check"], ["--await"])
    parent, guard_build = component == "parent", component == "guard"
    startup_fixture = component == "fixture"
    component_folder = {"guard": "guard-build", "fixture": "fixture-preflight"}.get(
        component, f"{component}-preparation",
    )
    kit = BASE / f"horizon230-99625903-retained-{component_folder}-v1"
    unit = f"qa-foundation-230-99625903-retained-{component}-build-v1.service"
    ram, disk, runtime = {
        "parent": (28 << 30, 256 << 20, 520),
        "worker": (24 << 30, 64 << 20, 690),
        "guard": (8 << 30, 64 << 20, 220),
        "fixture": (768 << 20, 64 << 20, 190),
    }[component]
    ops = runpy.run_path(str(HELPER))
    ref, bound, props, run, seal, cpus = (ops[key] for key in ("ref", "bound", "props", "run", "seal", "cpus"))
    assert ref(HELPER)["sha256"] == "31ac82e5f96ad654a896247001e468921e248a45a7a30e171794613e169b5f0b"
    recipe_path = (FIXTURE_ASSETS / "static-fixture-preparation.json" if startup_fixture else kit / "recipe.json")
    recipe_ref = ref(recipe_path)
    expected = {
        "parent": "b2039bd43930b177456bd117ad5fc533ae7993708bd3759f11cfb4ec3ded660e",
        "worker": "3f12d451333bcb676a655c255302d888602df25d9e161c47da8c17e8512bf329",
        "guard": "7e5582e189dfb643ed5b9308c6dae71fd36022b2151d4b9918d01e55be360249",
        "fixture": "91dc618c48ab391cc5701e705c018fe15edec23bf897a97d6503a50cf26a2b5c",
    }
    assert recipe_ref["sha256"] == expected[component]
    recipe = bound(recipe_ref)
    if startup_fixture:
        scope_ref, revision = recipe["scope"], recipe["source_revision"]
        guard_drain = ref(GUARD_KIT / "verified-drain.json")
        accepted_guard = bound(guard_drain)
        guard_launch = bound(accepted_guard["launch"])
        guard_build_record = bound(accepted_guard["build_record"])
        guard_admission = bound(guard_launch["admission"])
        assert accepted_guard["pid1_success_cursor"]
        assert accepted_guard["replay_admitted"] is accepted_guard["publication_authorized"] is False
        assert guard_build_record["schema"] == "foundation-epoch230-99625903-retained-guard-build-v1"
        assert guard_build_record["invocation_id"] == guard_launch["owner"]["InvocationID"]
        assert guard_build_record["revision"].startswith(revision)
        assert guard_build_record["recipe_sha256"] == expected["guard"] == guard_admission["recipe"]["sha256"]
        assert bound(guard_admission["recipe"])["diagnostic_source"] == scope_ref
        guard = accepted_guard["guard"]
        assert guard == ref(GUARD_KIT / "output/guard")
        assert guard["sha256"] == guard_build_record["artifacts"]["guard"]
        assert not Path(guard["path"]).stat().st_mode & 0o222
        build = ref(kit / "startup_fixture.py")
        assert not Path(build["path"]).stat().st_mode & 0o222
        fixture = None
    elif parent:
        prepared = bound(ref(kit / "static-preparation.json"))
        build = ref(kit / "parent-build.py")
        assert prepared["parent_builder"] == build and prepared["source"] == recipe["diagnostic_source"]
        worker_drain = bound(recipe["worker_drain"])
        acceptance = bound(recipe["worker_acceptance"])
        assert worker_drain["pid1_success_cursor"] and worker_drain["worker"]["sha256"] == recipe["worker"]["sha256"]
        assert recipe["worker"] == acceptance["worker"] == ref(recipe["worker"]["path"])
        assert not acceptance["replay_admitted"] and not acceptance["publication_authorized"]
        assert acceptance["worker_drain"] == recipe["worker_drain"]
        scope_ref, revision = recipe["diagnostic_source"], recipe["source"]
        fixture = None
    elif guard_build:
        build = ref(kit / "build.py")
        assert recipe["actor"] == build and recipe["publication_authorized"] is False
        scope_ref, revision = recipe["diagnostic_source"], recipe["revision"]
        fixture = None
    else:
        build, fixture = (ref(kit / name) for name in ("build.sh", "preflight.py"))
        assert (build["sha256"], fixture["sha256"]) == (recipe["actor_sha256"], recipe["preflight_sha256"])
        scope_ref, revision = recipe["source"], recipe["revision"]
    scope = bound(scope_ref)
    assert component != "worker" or scope["exact_source_revision"] == revision
    assert (scope["epoch"], scope["first_slot"], scope["last_slot"]) == (230, 99603084, 99625903)
    assert not scope["replay_admitted"] and not scope["publication_authorized"]
    drain = bound(scope["predecessor_drain"])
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
        if remaining <= runtime + 65:
            raise Waiting(f"next standing observation is too close for the {component}")
        # The current selector requires 900 seconds plus 100 seconds of cadence clearance.
        if (remaining > 1000 and props(HOLDER, "ActiveState")["ActiveState"] == "active"
                and not (SELECTOR_RUN / "launch.json").is_file()):
            raise Waiting("epoch 296 has priority in a window that can fit its selector")
        return cadence

    def admit():
        before = window()
        if guard_build:
            parent_drain = ref(BASE / "horizon230-99625903-retained-parent-preparation-v1/verified-drain.json")
            accepted = bound(parent_drain)
            assert accepted["pid1_success_cursor"] and accepted["publication_authorized"] is False
            assert accepted["node"] == ref(accepted["node"]["path"])
            capability = bound(accepted["capability"])
            assert (capability["epoch"], capability["terminal_slot"]) == (230, 99625903)
        path = BASE / f"horizon262-foundation-roster-230-99625903-{component}-{time.time_ns()}"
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
            for periodic_guard in roster["periodic_guards"].values():
                assert props(periodic_guard["timer"], "ActiveState,InvocationID,Unit") == {
                    "ActiveState": "active", "InvocationID": periodic_guard["timer_invocation_id"],
                    "Unit": periodic_guard["unit"],
                }
                guards[periodic_guard["unit"]] = props(periodic_guard["unit"], "AllowedCPUs")
            running = {line.split()[0] for line in run(
                "systemctl", "list-units", "--type=service", "--state=running,activating",
                "--plain", "--no-pager", "--no-legend",
            ).splitlines() if line.startswith(("epoch", "qa-", "horizon-", "foundation-", "archive-",
                                               "jetstreamer-", "gent-foundation"))}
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
            fs = os.statvfs(kit)
            assert kit.stat().st_dev == roster["filesystem_device"]
            reserved_disk = disk + sum(row["disk_bytes"] for row in support.values())
            reserved_ram = ram + sum(int(row["owner"]["MemoryMax"]) for row in support.values())
            margins = {
                "home": min(cap["available_disk_bytes"], fs.f_bavail * fs.f_frsize) - cap["required_disk_bytes"] - reserved_disk,
                "hard_ram": cap["host_total_memory_bytes"] - cap["required_hard_memory_bytes"] - reserved_ram,
                "live_ram": cap["available_memory_bytes"] - cap["required_remaining_memory_bytes"] - reserved_ram,
            }
            if min(margins.values()) < 0:
                raise Waiting(f"protected compiler margins {margins}")
            assert props(unit, "LoadState,ActiveState,Job") == {"LoadState": "not-found", "ActiveState": "inactive", "Job": ""}
            assert ref(RELEASE) == release_ref and ref(build["path"]) == build
            if fixture is not None:
                assert ref(fixture["path"]) == fixture
            assert ref(recipe_path) == recipe_ref
            if startup_fixture:
                assert ref(GUARD_KIT / "verified-drain.json") == guard_drain
                fixture_fit = seal(kit / "fixture-fit.json", {
                    "schema": "foundation-epoch230-99625903-inert-fixture-fit-v1",
                    "recorded_unix_seconds": time.time(),
                    "margins": margins,
                    "guard": guard,
                    "guard_drain": guard_drain,
                    "census": fit,
                    "fixture_assets": recipe["assets"],
                    "minimum_free_bytes": cap["guard_floor_bytes"] + reserved_disk,
                    "production_authorized": False,
                    "owners": {
                        name: {key: actor[key] for key in ("ActiveState", "InvocationID", "MainPID", "ControlGroup")}
                        for name, actor in (owners | {name: row["owner"] for name, row in support.items()}).items()
                    },
                })
                subprocess.run(
                    ["/usr/bin/python3", "-IB", build["path"], recipe["assets"]["fixture_support.py"]["path"],
                     fixture_fit["sha256"], str(lock.fileno())],
                    pass_fds=(lock.fileno(),), check=True, timeout=runtime,
                )
                return fixture_fit
            assert not list((kit / "output").iterdir())
            admission = seal(kit / "admission.json", {
                "schema": f"foundation-epoch230-99625903-retained-{component}-build-admission-v1",
                "release": release_ref, "census": fit, "support": support, "margins": margins,
                "recipe": recipe_ref, "actor": build, "preflight": fixture, "cpus": sorted(CPUS),
                "ram_bytes": ram, "home_bytes": disk, "revision": revision,
                "guard_floor_bytes": cap["guard_floor_bytes"],
                "parent_drain": parent_drain if guard_build else None,
                "replay_admitted": False, "publication_authorized": False,
            })
            settings = (
                "AllowedCPUs=56-57", "CPUAffinity=56-57", f"MemoryMax={ram}", "MemorySwapMax=0", "TasksMax=160",
                f"RuntimeMaxSec={runtime}", "ProtectSystem=strict", "ProtectHome=read-only", "PrivateNetwork=yes",
                "NoNewPrivileges=yes", "UMask=0077", "OOMPolicy=kill", "Restart=no", "KillMode=control-group",
                "TemporaryFileSystem=/tmp:size=8G,noswap,mode=1777", f"ReadWritePaths={kit / 'output'}",
                f"StandardOutput=append:{kit / 'build.log'}", f"StandardError=append:{kit / 'build.log'}",
            )
            if parent or guard_build:
                command = ("/usr/bin/python3", "-IB", build["path"], str(kit / "output"))
                if guard_build:
                    settings += ("LimitFSIZE=67108864:1099511627776",)
            else:
                settings += ("User=ubuntu", "Group=ubuntu", f"LoadCredential=admission.json:{admission['path']}")
                command = ("/usr/bin/bash", build["path"])
            run("systemd-run", "--quiet", "--service-type=exec", "--unit=" + unit,
                *("--property=" + setting for setting in settings), "--", *command)
            owner = props(unit)
            assert owner["InvocationID"] and owner["ActiveState"] == "active" and owner["AllowedCPUs"] == "56-57"
            assert int(owner["MemoryMax"]) == ram and owner["MemorySwapMax"] == "0"
            launch = seal(kit / "launch.json", {"admission": admission, "owner": owner})
            print(json.dumps(launch), flush=True)
            return launch

    def finish(launch):
        owner = bound(launch)["owner"]
        deadline = time.monotonic() + runtime + 20
        while props(unit, "ActiveState")["ActiveState"] in ("active", "activating", "deactivating"):
            assert time.monotonic() < deadline
            time.sleep(5)
        _, cursor = ops["closed"](unit, owner["InvocationID"])
        output = kit / "output"
        if parent:
            result = ref(output / "build.json")
            record = bound(result)
            assert record["schema"] == "foundation-epoch230-99625903-retained-parent-build-v1"
            assert record["source"] == revision and record["invocation_id"] == owner["InvocationID"]
            assert record["recipe_sha256"] == recipe_ref["sha256"] and record["worker"] == recipe["worker"]
            assert record["tests_passed"] == len(recipe["test_names"])
            assert record["replay_admitted"] is record["publication_authorized"] is False
            assert record["node"] == ref(output / "jetstreamer-node")
            assert record["native_tests"] == ref(output / "native-tests.txt")
            assert record["capability"] == ref(output / "capability.json")
            capability = bound(record["capability"])
            assert (capability["epoch"], capability["bootstrap_slot"], capability["terminal_slot"]) == (230, 99603083, 99625903)
            assert capability["worker_sha256"] == recipe["worker"]["sha256"]
            assert capability["worker_spawned"] is capability["publication_authorized"] is False
            closed = seal(kit / "verified-drain.json", {
                "launch": launch, "build_record": result, "node": record["node"],
                "capability": record["capability"], "pid1_success_cursor": cursor,
                "replay_admitted": False, "publication_authorized": False,
            })
            print(json.dumps(closed), flush=True)
            return
        if guard_build:
            result = ref(output / "build.json")
            record = bound(result)
            assert record["schema"] == "foundation-epoch230-99625903-retained-guard-build-v1"
            assert record["revision"] == revision and record["invocation_id"] == owner["InvocationID"]
            assert record["recipe_sha256"] == recipe_ref["sha256"]
            for name in ("guard", "guard-tests.log", "guard.d"):
                assert record["artifacts"][name] == ref(output / name)["sha256"]
            closed = seal(kit / "verified-drain.json", {
                "launch": launch, "build_record": result, "guard": ref(output / "guard"),
                "pid1_success_cursor": cursor, "replay_admitted": False, "publication_authorized": False,
            })
            print(json.dumps(closed), flush=True)
            return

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
        assert proof["schema"] == "foundation-epoch230-99625903-retained-worker-build-v1"
        assert proof["invocation_id"] == owner["InvocationID"] and proof["source"] == recipe["revision"]
        assert proof["admission_sha256"] == bound(launch)["admission"]["sha256"]
        assert proof["worker_sha256"] == worker["sha256"] and proof["worker_bytes"] == Path(worker["path"]).stat().st_size
        assert proof["native_tests_passed"] == 3 and proof["publication_authorized"] is False
        assert artifact("native-tests.txt")["sha256"] == proof["native_tests_sha256"]
        result = seal(kit / "verified-drain.json", {
            "launch": launch, "build_record": build_record, "worker": worker, "pid1_success_cursor": cursor,
            "replay_admitted": False, "publication_authorized": False,
        })
        print(json.dumps(result), flush=True)

    if arguments == ["--check"]:
        print(json.dumps({"recipe": recipe_ref, "input_scope": scope_ref, "build_admitted": False}))
        return
    with (kit / "controller.lock").open("ab") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if startup_fixture and FIXTURE_ACCEPTANCE.is_file():
            print(json.dumps(ref(FIXTURE_ACCEPTANCE)), flush=True)
            return
        if (kit / "verified-drain.json").is_file():
            print(json.dumps(ref(kit / "verified-drain.json")), flush=True)
            return
        if (kit / "launch.json").is_file():
            finish(ref(kit / "launch.json"))
            return
        assert not (kit / "admission.json").exists()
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
        if startup_fixture:
            result = ref(FIXTURE_ACCEPTANCE)
            proof = bound(result)
            assert proof["fixture_drained"] and not proof["actual_historical_worker_started"]
            assert proof["guard"] == guard and proof["fit_sha256"] == launch["sha256"]
            print(json.dumps(result), flush=True)
        else:
            finish(launch)


if __name__ == "__main__":
    main()
