"""Admit and seal the inert epoch 231 startup-token fixture."""

import fcntl
import json
import os
from pathlib import Path
import runpy
import subprocess
import time

BASE = Path("/var/lib/jetstreamer")
STATE = BASE / "horizon231-99934488-retained-runtime-v1"
LINKED = BASE / "horizon231-99934488-retained-linked-controls-v2"
HELPER = BASE / "horizon224-231-retained-overlap-actors-v1/overlap-v16.py"
RELEASE = BASE / "horizon264-114072666-retained-split-fleet-v1/acceptance.json"
UNIT = "qa-foundation-231-99934488-retained-token-fixture-v1.service"
COMPILER = "qa-foundation-231-99934488-retained-linked-controls-v2.service"
CADENCE_FIELDS = "ActiveState,Job,Result,ExecStart"


class WaitForFit(Exception):
    pass


def main():
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    ops = runpy.run_path(str(HELPER))
    ref, bound, props, run, seal, closed, cpus = (
        ops[key] for key in ("ref", "bound", "props", "run", "seal", "closed", "cpus"))
    assert ref(HELPER)["sha256"] == "31ac82e5f96ad654a896247001e468921e248a45a7a30e171794613e169b5f0b"
    profile, preflight = (ref(STATE / name) for name in ("profile.json", "preflight.json"))
    scope = bound(preflight)
    assert scope["profile"] == profile and not scope["production_admission"]
    fixture = bound(scope["namespace"])["fixture"]
    assert fixture["uid"] == 1000 and not fixture["replay_started"]
    guard = bound(scope["guard_qualification"])
    assert guard["namespace"] == scope["namespace"] and guard["layout"] == scope["layout"]
    actor = ref(STATE / "qualify-token.py")
    assert actor["sha256"] == "f45e9a011bb3c672e6d4c955cb2421a5a1d6a927abfce7e22c9781389cbecef8"
    release = bound(ref(RELEASE))
    assert release["roster"] == ref(release["roster"]["path"])
    hook = ref(BASE / "horizon230-final-tail-tokens-v1/pre-start.sh")
    assert hook["sha256"] == "14c316bf3fc8ff28800c9b7bb673f42f95995a2a2b1ac0b9654c36c0a83832e0"

    def attempt():
        cadence = props(ops["CADENCE"], CADENCE_FIELDS)
        if (cadence["ActiveState"], cadence["Job"], cadence["Result"]) != ("inactive", "", "success"):
            raise WaitForFit("standing observation has not closed successfully")
        assert release["binding"]["path"] + " run" in cadence["ExecStart"]
        path = BASE / f"horizon262-foundation-roster-231-99934488-token-{time.time_ns()}"
        result = subprocess.run([release["roster"]["path"], str(path), "--active-census"],
                                capture_output=True, text=True, timeout=75)
        if result.returncode and any(
            text in result.stderr for text in ("stale/future", "lock is busy", "changed across")):
            raise WaitForFit(result.stderr.strip())
        result.check_returncode()
        census = json.loads(result.stdout)
        assert census == ref(path / "roster.json")
        roster = bound(census)
        capacity = roster["capacity"]
        assert not roster["admission_issued"] and not roster["publication_authorized"]
        assert capacity["protected_226_suffix_state"] in ("verified-closed", "outside-quote")
        if capacity["protected_226_suffix_state"] == "outside-quote":
            fleet = bound(roster["fleet"], sealed=False)
            [pair] = [row for row in fleet["inventory"]["entries"] if row["epoch"] == 226]
            assert pair["state"] == "ready-pair" and pair["archive_metadata_sha256"] == pair["sidecar_sha256"]
            assert capacity["pending_suffix226_disk_bytes"] == capacity["pending_suffix226_memory_bytes"] == 0
            assert all(roster[key] is None for key in ("active_delivery_226_claim", "active_suffix_226_registration",
                "active_assembly_226_registration", "active_verification_226_launch", "active_holding_226_launch"))
        with (ops["CONTROL"] / "cycle.lock").open("rb") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise WaitForFit("standing operation lock is held") from None
            if props(ops["CADENCE"], CADENCE_FIELDS) != cadence:
                raise WaitForFit("standing producer set changed during the quote")
            assert props(ops["TIMER"], "ActiveState,InvocationID") == {
                "ActiveState": "active", "InvocationID": ops["TIMER_IID"],
            }
            tick = run("busctl", "get-property", "org.freedesktop.systemd1",
                       "/org/freedesktop/systemd1/unit/foundation_2dpublication_2dcadence_2dv222_2etimer",
                       "org.freedesktop.systemd1.Timer", "NextElapseUSecMonotonic")
            if int(tick.split()[1]) / 1e6 - time.monotonic() < 85:
                raise WaitForFit("next standing observation is too close")
            if not 0 <= time.time() - roster["recorded_unix_seconds"] < 90:
                raise WaitForFit("token fixture roster expired")
            owners = {name: props(name) for name in roster["owners"]}
            if any(row != {key: roster["owners"][name]["systemd"][key] for key in row} for name, row in owners.items()):
                raise WaitForFit("protected owner changed during the quote")
            guards = {}
            for row in roster["periodic_guards"].values():
                assert props(row["timer"], "ActiveState,InvocationID,Unit") == {
                    "ActiveState": "active", "InvocationID": row["timer_invocation_id"], "Unit": row["unit"],
                }
                guards[row["unit"]] = props(row["unit"], "AllowedCPUs")
            live = {line.split()[0] for line in run("systemctl", "list-units", "--type=service",
                    "--state=running,activating", "--plain", "--no-legend", "--no-pager").splitlines()
                    if line.startswith(("horizon-", "epoch", "foundation-", "qa-", "archive-",
                                        "jetstreamer-", "gent-foundation"))}
            if "gent-foundation-dashboard.service" in live:
                raise WaitForFit("standing dashboard publication is active")
            support = ops["supplemental"](live - {COMPILER}, owners, guards)
            if COMPILER in live:
                if not (LINKED / "launch.json").is_file():
                    raise WaitForFit("linked compiler launch receipt is being written")
                launched = ref(LINKED / "launch.json")
                recorded = bound(launched)
                compiler = props(COMPILER)
                if compiler != recorded["actor"]:
                    raise WaitForFit("linked compiler changed during the quote")
                booking = bound(recorded["admission"])
                assert booking["cpus"] == [28, 29] and booking["memory_bytes"] == 28 << 30
                assert booking["home_bytes"] == 512 << 20 and compiler["MemorySwapMax"] == "0"
                support[COMPILER] = {"owner": compiler, "disk_bytes": booking["home_bytes"], "receipt": launched}
            assert not any(not cpus(row["AllowedCPUs"]).isdisjoint({7, 71})
                for row in (*owners.values(), *guards.values(), *(part["owner"] for part in support.values())))
            ram = (128 << 20) + sum(int(row["owner"]["MemoryMax"]) for row in support.values())
            disk = (16 << 20) + sum(row["disk_bytes"] for row in support.values())
            fs = os.statvfs(STATE)
            assert STATE.stat().st_dev == roster["filesystem_device"]
            margins = {
                "home": min(capacity["available_disk_bytes"], fs.f_bavail * fs.f_frsize)
                        - capacity["required_disk_bytes"] - disk,
                "hard_ram": capacity["host_total_memory_bytes"] - capacity["required_hard_memory_bytes"] - ram,
                "live_ram": capacity["available_memory_bytes"] - capacity["required_remaining_memory_bytes"] - ram,
            }
            if min(margins.values()) < 0:
                raise WaitForFit(f"token fixture shortfall {margins}")
            for task in Path("/proc").glob("[0-9]*/task/[0-9]*"):
                try:
                    affinity = os.sched_getaffinity(int(task.name))
                    if len(affinity) != os.cpu_count() and not affinity.isdisjoint({7, 71}) and (task / "cmdline").read_bytes():
                        raise WaitForFit("token fixture CPU siblings are occupied")
                except (FileNotFoundError, ProcessLookupError):
                    continue
            assert STATE.resolve() == STATE and STATE.stat().st_uid == 0
            root = STATE / "tokens/qualification"
            for directory in (root.parent, root):
                directory.mkdir(mode=0o700)
                directory.chmod(0o711)
            STATE.chmod(0o711)
            ticket = seal(STATE / "token-fixture-admission.json", {
                "census": census, "profile": profile, "preflight": preflight,
                "guard_qualification": scope["guard_qualification"], "actor": actor,
                "cpu": 7, "ram_bytes": 128 << 20, "home_bytes": 16 << 20, "support": support,
                "margins": margins, "publication_authorized": False,
            })
            result = subprocess.run(["systemd-run", "--quiet", "--wait", "--pipe",
                "--service-type=exec", "--unit=" + UNIT, "--property=AllowedCPUs=7",
                "--property=CPUAffinity=7", "--property=MemoryMax=128M", "--property=MemorySwapMax=0",
                "--property=PrivateNetwork=yes", "--property=ProtectSystem=strict", "--property=ProtectHome=read-only",
                "--property=RuntimeMaxSec=35", "--property=UMask=0077", f"--property=ReadWritePaths={root}",
                "--", "/usr/bin/python3", "-IB", actor["path"]], capture_output=True, timeout=60)
            for name, payload in (("stdout", result.stdout), ("stderr", result.stderr)):
                with (STATE / f"token-fixture.{name}").open("xb") as stream:
                    os.fchmod(stream.fileno(), 0o400)
                    stream.write(payload)
                    stream.flush()
                    os.fsync(stream.fileno())
            if result.returncode:
                raise RuntimeError(result.stderr.decode(errors="replace"))
            observed = json.loads(result.stdout)
            assert (observed["missing"], observed["stale"], observed["matching"]) == (1, 1, 0)
            _, cursor = closed(UNIT, observed["invocation_id"])
            print(json.dumps(seal(STATE / "token-access-validation.json", {
                "admission": ticket, "observed": observed, "pid1_success_cursor": cursor,
                "guard_qualification": scope["guard_qualification"], "hook": hook,
                "cgroup_drained": True, "worker_execution": False, "publication_authorized": False,
            })), flush=True)

    with (STATE / "token-controller.lock").open("ab") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if (STATE / "token-access-validation.json").is_file():
            return
        assert not (STATE / "token-fixture-admission.json").exists()
        deadline = time.monotonic() + 3600
        last = None
        while time.monotonic() < deadline:
            try:
                attempt()
                return
            except WaitForFit as error:
                if str(error) != last:
                    print(error, flush=True)
                    last = str(error)
                time.sleep(12)
        raise TimeoutError(f"no token fixture resource window: {last}")


if __name__ == "__main__":
    main()
