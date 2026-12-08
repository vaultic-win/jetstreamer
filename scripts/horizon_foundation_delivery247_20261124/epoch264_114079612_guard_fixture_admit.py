"""Admit the inert retained-264 startup fixture after a successful Foundation sample."""

import fcntl
import json
import os
from pathlib import Path
import runpy
import subprocess
import time

BASE = Path("/var/lib/jetstreamer")
ASSETS = BASE / "horizon264-114079612-retained-split-fixture-tools-v1"
STATE = BASE / "horizon264-114079612-retained-split-fixture-preflight-v1"
FIXTURE = BASE / "horizon264-114079612-retained-split-fixture-v1"
HELPER = BASE / "horizon224-231-retained-overlap-actors-v1/overlap-v16.py"
RELEASE = BASE / "horizon231-99934488-retained-fleet-v1/acceptance.json"
WATCHER = BASE / "horizon231-99934488-retained-runtime-v1/terminal-watcher.json"
GUARD = BASE / "horizon264-114079612-retained-guard-build-v1/build-drain.json"
FIELDS = "ActiveState,InvocationID,MainPID,ControlGroup,AllowedCPUs,MemoryMax"

ops = runpy.run_path(str(HELPER))
ref, bound, props, cpus, seal, run = (ops[key] for key in ("ref", "bound", "props", "cpus", "seal", "run"))
assert ref(HELPER)["sha256"] == "31ac82e5f96ad654a896247001e468921e248a45a7a30e171794613e169b5f0b"


def main():
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    fixture_assets = bound(ref(ASSETS / "assets.json"))
    assert all(ref(artifact["path"]) == artifact for artifact in fixture_assets.values())

    guard_build = ref(GUARD)
    guard = bound(guard_build)["guard"]
    assert guard == ref(guard["path"])
    release_ref = ref(RELEASE)
    release = bound(release_ref)
    cadence = props(ops["CADENCE"], "ActiveState,Job,Result")
    if cadence != {"ActiveState": "inactive", "Job": "", "Result": "success"}:
        print("Waiting for the standing capacity sample")
        return
    request = BASE / f"horizon262-foundation-roster-264-114079612-inert-{time.time_ns()}"
    quote = json.loads(run(release["roster"]["path"], str(request), "--active-census", timeout=70))
    assert quote == ref(request / "roster.json")
    roster = bound(quote)
    cap = roster["capacity"]
    assert cap["fits"] and roster["admission_issued"] is roster["publication_authorized"] is False
    assert 0 <= time.time() - roster["recorded_unix_seconds"] <= 90
    owners = {unit: props(unit, FIELDS) for unit in roster["owners"]}
    for unit, owner in owners.items():
        assert owner == {key: roster["owners"][unit]["systemd"][key] for key in owner}
    watcher_ref = ref(WATCHER)
    watcher = bound(watcher_ref)
    w = props(watcher["unit"], FIELDS)
    assert int(w["MemoryMax"]) == 2 << 30 and all(w[k] == v for k, v in watcher["watcher"].items())
    owners[watcher["unit"]] = w
    guards = {}
    for row in roster["periodic_guards"].values():
        assert props(row["timer"], "ActiveState,InvocationID,Unit") == {
            "ActiveState": "active", "InvocationID": row["timer_invocation_id"], "Unit": row["unit"],
        }
        guards[row["unit"]] = props(row["unit"], "AllowedCPUs")
    live = {row.split()[0] for row in run("systemctl", "list-units", "--type=service", "--state=running,activating",
            "--plain", "--no-legend", "--no-pager").splitlines()
            if row.startswith(("qa-", "epoch", "horizon-", "foundation-", "archive-", "jetstreamer-", "gent-foundation"))}
    assert not (live - owners.keys() - guards.keys()), live
    assert all(cpus(row["AllowedCPUs"]).isdisjoint({40, 44, 104, 108}) for row in (*owners.values(), *guards.values()))
    fs = os.statvfs(ASSETS)
    margin = {
        "home": min(cap["available_disk_bytes"], fs.f_bavail * fs.f_frsize) - cap["required_disk_bytes"] - (128 << 20),
        "hard": cap["host_total_memory_bytes"] - cap["required_hard_memory_bytes"] - (5 << 30),
        "live": cap["available_memory_bytes"] - cap["required_remaining_memory_bytes"] - (5 << 30),
    }
    assert min(margin.values()) > 0, margin

    with (ops["CONTROL"] / "cycle.lock").open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        assert props(ops["CADENCE"], "ActiveState,Job,Result") == cadence
        assert owners == {unit: props(unit, FIELDS) for unit in owners}
        assert not FIXTURE.exists()
        fit = seal(STATE / "fixture-fit.json", {
            "schema": "foundation-epoch264-114079612-retained-inert-fixture-fit-v1",
            "recorded_unix_seconds": time.time(), "guard": guard, "guard_build": guard_build,
            "fit": quote, "owners": owners, "fixture_assets": fixture_assets, "margins": margin,
            "watcher": watcher_ref, "guard_source_equivalence": ref(STATE / "guard-source-equivalence.json"),
            "proposed_production": {"cpus": "40-45", "home_bytes": (8 << 30) + (128 << 20), "memory_bytes": 323 << 30},
            "minimum_free_bytes": cap["guard_floor_bytes"], "production_authorized": False,
        })
        args = ["/usr/bin/python3", "-IB", fixture_assets["qualify-startup.py"]["path"],
                fixture_assets["fixture_support.py"]["path"], fit["sha256"], str(lock.fileno())]
        with (STATE / "startup.stdout").open("xb") as out, (STATE / "startup.stderr").open("xb") as err:
            subprocess.run(args, pass_fds=(lock.fileno(),), stdout=out, stderr=err, check=True, timeout=150)
        fixture = ref(FIXTURE / "startup-fixture.json")
        proof = bound(fixture)
        assert proof["fixture_drained"] and not proof["actual_historical_worker_started"]
        cli = ref(FIXTURE / "cli-preflight.json")
        verified = seal(STATE / "verified-drain.json", {
            "fixture": fixture, "namespace": cli, "fit": fit, "guard": guard, "publication_authorized": False,
        })
        print(json.dumps(verified), flush=True)


if __name__ == "__main__":
    main()
