"""Qualify compiled epoch 231 controls after the compiler's verified drain."""

import fcntl
from hashlib import file_digest
import json
import os
from pathlib import Path
import runpy
import shlex
import subprocess
import tempfile
import time

BASE = Path("/var/lib/jetstreamer")
KIT = Path(__file__).resolve().parent
HELPER = BASE / "horizon224-231-retained-overlap-actors-v1/overlap-v16.py"
ATOMIC = BASE / "horizon-foundation-release-selection-v1/foundation_successor_source.py"
RECOVERY = BASE / "horizon264-v846-fleet-validation-recovery-v1"
COMPILER = "qa-foundation-231-99934488-retained-linked-controls-v3.service"
SELF = "checkpoint-foundation-231-99934488-linked-qualify.service"
VERIFY230 = "qa-foundation-230-99625903-retained-private-verification-v1.service"
PROOF230 = BASE / "horizon230-99625903-retained-runtime-v1/verification-run-v1"
CADENCE_FIELDS = "ActiveState,Job,Result,ExecStart"
STABLE_FIELDS = (
    "active", "epochs", "inventory", "admission_transition_guard",
    "auxiliary_diagnostics", "diagnostics", "pipelines", "sampled_at_utc",
    "terminal_replays", "transitions", "memory_target",
)
CPU_GROUP = {46, 47, 110, 111}
DISK_BYTES = 64 << 20
RAM_BYTES = 4 << 30


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def main():
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    assert digest(HELPER) == "31ac82e5f96ad654a896247001e468921e248a45a7a30e171794613e169b5f0b"
    assert digest(ATOMIC) == "a2d9a5a3ddee578c1afa5ad6bfa263ee85440408c61a914acd4afee2877f7338"
    ops = runpy.run_path(str(HELPER))
    atomic_seal = runpy.run_path(str(ATOMIC))["seal"]
    ref, bound, props, run, seal, cpus = (ops[name] for name in ("ref", "bound", "props", "run", "seal", "cpus"))
    drain = ref(KIT / "build-drain.json")
    drained = bound(drain)
    state = KIT / "qualified-controls.json"

    with (KIT / "qualify.lock").open("ab") as controller:
        fcntl.flock(controller, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if state.is_file():
            recorded = bound(ref(state))
            assert recorded["drain"] == drain and recorded["same_cutoff_equivalent"]
            return
        launch = bound(drained["launch"])
        admission = bound(launch["admission"])
        build = bound(drained["build"])
        recipe = bound(admission["recipe"])
        owner = launch["actor"]
        assert owner["Id"] == COMPILER and owner["InvocationID"] == build["invocation_id"]
        assert ops["closed"](COMPILER, owner["InvocationID"])[1] == drained["cursor"]
        assert build["recipe_sha256"] == admission["recipe"]["sha256"]
        assert build["revision"] == recipe["revision"] == admission["revision"]
        assert build["profile"] == recipe["qualified_profile"]
        assert build["preflight"] == recipe["qualified_preflight"]
        assert bound(build["preflight"])["profile"] == build["profile"]
        assert build["replay_admitted"] is build["publication_authorized"] is False
        artifacts = build["artifacts"]
        assert all(ref(KIT / "output" / name) == data for name, data in artifacts.items())
        release = bound(admission["release"])
        recovered = bound(ref(RECOVERY / "recovered.json"))
        installed = bound(ref(RECOVERY / "installed.json"))
        assert installed["alias"] == ref(installed["alias"]["path"])
        assert recovered["previous_release"] == admission["release"]
        assert installed["build"] == recovered["build"]
        baseline = recovered["fleet_image"]
        assert baseline == ref(baseline["path"]) == bound(recovered["build"])["image"]
        census_root = BASE / f"horizon262-foundation-roster-231-99934488-shadow-{time.time_ns()}"

        cadence = ops["CADENCE"]
        before = props(cadence, CADENCE_FIELDS)
        if before["ActiveState"] != "inactive" or before["Job"] or before["Result"] != "success":
            print("waiting for the standing observation to finish", flush=True)
            return
        assert release["binding"]["path"] + " run" in before["ExecStart"]
        census_process = subprocess.run([release["roster"]["path"], str(census_root), "--active-census"],
                                        capture_output=True, text=True, timeout=75)
        if census_process.returncode:
            diagnostic = census_process.stderr.strip()
            if any(transient in diagnostic for transient in ("stale/future", "lock is busy", "changed across", "unaccounted or missing Foundation owners")):
                print(diagnostic, flush=True)
                return
            if diagnostic == "No such file or directory (os error 2)" and not (PROOF230.parent / "terminal.json").is_file():
                print("waiting for epoch 230 to seal its terminal and drain", flush=True)
                return
            raise RuntimeError(diagnostic)
        result = json.loads(census_process.stdout)
        census = ref(census_root / "roster.json")
        assert result == census
        full = bound(census)
        assert full["admission_issued"] is full["publication_authorized"] is False
        owner = props(SELF)
        assert owner["AllowedCPUs"] == "46-47" and int(owner["MemoryMax"]) == RAM_BYTES
        assert owner["MemorySwapMax"] == "0"

        cycle = ops["CONTROL"] / "cycle.lock"
        with cycle.open("rb") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                print("waiting for the Foundation operation lock", flush=True)
                return
            if props(cadence, CADENCE_FIELDS) != before:
                print("standing observation changed during the resource check", flush=True)
                return
            timer = run("busctl", "get-property", "org.freedesktop.systemd1",
                        "/org/freedesktop/systemd1/unit/foundation_2dpublication_2dcadence_2dv222_2etimer",
                        "org.freedesktop.systemd1.Timer", "NextElapseUSecMonotonic")
            if int(timer.split()[1]) / 1e6 - time.monotonic() < 250:
                print("waiting for the next standing observation to leave a verification window", flush=True)
                return
            cap = full["capacity"]
            assert cap["protected_226_suffix_state"] in ("verified-closed", "outside-quote")
            catalogued = {unit: props(unit) for unit in full["owners"]}
            for unit, live in catalogued.items():
                assert live == {key: full["owners"][unit]["systemd"][key] for key in live}
            guards = {row["unit"]: props(row["unit"], "AllowedCPUs")
                      for row in full["periodic_guards"].values()}
            running = {line.split()[0] for line in run("systemctl", "list-units", "--type=service",
                       "--state=running,activating", "--plain", "--no-legend", "--no-pager").splitlines()
                       if line.startswith(("horizon-", "epoch", "foundation-", "qa-", "archive-",
                                           "jetstreamer-", "gent-foundation", "checkpoint-foundation-"))}
            support = {}
            if VERIFY230 in running - catalogued.keys():
                evidence = PROOF230 / "launch.json"
                if not evidence.is_file():
                    print("waiting for the epoch 230 verifier launch receipt", flush=True)
                    return
                launch = bound(ref(evidence))
                terms = bound(launch["admission"])
                verifier = props(VERIFY230)
                if verifier != launch["owner"]:
                    print("epoch 230 verifier changed during the census", flush=True)
                    return
                assert terms["schema"] == "foundation-epoch230-99625903-retained-private-verification-admission-v1"
                assert terms["cpus"] == [32, 33, 34, 35] and terms["ram_bytes"] == 8 << 30
                assert terms["disk_bytes"] == 64 << 20 and terms["publication_authorized"] is False
                assert (verifier["AllowedCPUs"], verifier["MemoryMax"], verifier["MemorySwapMax"]) == ("32-35", str(8 << 30), "0")
                support[VERIFY230] = {"owner": verifier, "home_bytes": terms["disk_bytes"]}
            unknown = running - catalogued.keys() - guards.keys() - support.keys() - {SELF}
            if unknown:
                print(f"waiting for uncatalogued resource owners {sorted(unknown)}", flush=True)
                return
            if any(not cpus(live["AllowedCPUs"]).isdisjoint(CPU_GROUP)
                   for live in (*catalogued.values(), *guards.values(), *(row["owner"] for row in support.values()))):
                print("waiting for CPU siblings for the linked controls verification", flush=True)
                return
            scratch = DISK_BYTES + sum(row["home_bytes"] for row in support.values())
            memory = RAM_BYTES + sum(int(row["owner"]["MemoryMax"]) for row in support.values())
            if min(cap["disk_margin_bytes"] - scratch,
                   cap["host_total_memory_bytes"] - cap["required_hard_memory_bytes"] - memory,
                   cap["available_memory_bytes"] - cap["required_remaining_memory_bytes"] - memory) < 0:
                print("waiting for protected disk and memory fit for the linked controls verification", flush=True)
                return

            diagnostics = Path("/home/ubuntu/.codex/diagnostics")
            completed = [p for p in diagnostics.glob("horizon-foundation-seven-lane-v*")
                         if p.name.rsplit("-v", 1)[-1].isdigit() and (p / "completion.json").is_file()
                         and (p / "native-status/completion.json").is_file()]
            cutoff = max(completed, key=lambda p: int(p.name.rsplit("-v", 1)[-1]))
            completion = ref(cutoff / "completion.json")
            native = ref(cutoff / "native-status/completion.json")
            observed, reconciled = bound(completion), bound(native)
            assert observed["fleet"] == reconciled["fleet"] and observed["observer"] == reconciled["observer"]
            accepted = bound(observed["fleet"], sealed=False)
            source_plan = {"path": accepted["plan"], "sha256": accepted["plan_sha256"]}
            plan = bound(source_plan)
            assert plan["observer"] == observed["observer"] and (plan["first_epoch"], plan["last_epoch"]) == (201, 300)
            assert not any(row["unit"] == bound(build["profile"])["unit"] for row in plan["diagnostics"])
            [pair] = [row for row in accepted["inventory"]["entries"] if row["epoch"] == 226]
            assert pair["state"] == "ready-pair" and pair["sidecar_sha256"] == pair["archive_metadata_sha256"]

            allowed = {"HORIZON_S3_ENDPOINT", "HORIZON_ACCESS_KEY_ID", "HORIZON_SECRET_ACCESS_KEY"}
            settings = run("systemctl", "show", cadence, "--value", "-p", "Environment")
            env = {key: value for key, _, value in (part.partition("=") for part in shlex.split(settings))
                   if key in allowed}
            assert env.keys() == allowed and all(env.values())
            attempt = Path(tempfile.mkdtemp(prefix="shadow-", dir=KIT))
            snapshots = {}
            for name, image in (("baseline", baseline), ("candidate", artifacts["jetstreamer-r2"])):
                output = attempt / f"{name}.json"
                request = seal(attempt / f"{name}-plan.json", plan | {"output": str(output)})
                with (attempt / f"{name}.log").open("xb") as log:
                    subprocess.run([image["path"], "fleet-reconcile", request["path"],
                                    "--plan-sha256", request["sha256"]], stdout=log,
                                   stderr=subprocess.STDOUT, env=os.environ | env, timeout=95, check=True)
                snapshots[name] = ref(output)
            prior, next_fleet = (bound(snapshots[name], sealed=False) for name in ("baseline", "candidate"))
            mismatches = [key for key in STABLE_FIELDS if prior[key] != next_fleet[key]]
            assert not mismatches, mismatches
            assert all(not snapshot[key] for snapshot in (prior, next_fleet)
                       for key in ("producer_mutations", "remote_mutations", "publication_authorized"))
            assert props(cadence, CADENCE_FIELDS) == before
            atomic_seal(state, {
                "schema": "foundation-epoch231-99934488-retained-controls-shadow-v1",
                "drain": drain, "build": drained["build"], "preflight": build["preflight"],
                "completion": completion, "native_status": native, "source_plan": source_plan,
                "census": census, "support": support, "baseline_image": baseline, "artifacts": artifacts,
                **snapshots, "same_cutoff_equivalent": True, "admission_issued": False,
                "publication_authorized": False,
            })
            print(json.dumps(ref(state)), flush=True)


if __name__ == "__main__":
    main()
