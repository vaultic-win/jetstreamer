"""Run the exact epoch 227 retained comparison after independent PoH closes."""

import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

BASE = Path("/var/lib/jetstreamer")
PRODUCTION = BASE / "horizon227-checkpoint-98241655-retained-production-v1"
POH = BASE / "horizon227-98241655-private-verification-v1"
STATE = PRODUCTION / "strict-overlap-run-v1"
TERMINAL = PRODUCTION / "terminal.json"
VERIFICATION = PRODUCTION / "verification-run-v1/completion.json"
DRAIN = POH / "verified-drain.json"
PREDECESSOR = BASE / "horizon227-checkpoint-98233224-retained-production-v1/verification-run-v1/completion.json"
PREDECESSOR_SHA = "9defe9e054cab83ea6f11f8d50c6a7ffa348b6465481feaf1b81ddf37249a3eb"
BUILD_DRAIN = {
    "path": str(BASE / "horizon227-98241655-private-overlap-build-v1/verified-drain.json"),
    "sha256": "a4b117926a42392dfb6b440d33c2338fbccb863ca9ac33eb1daf1be2a59f1c07",
}
VERIFIER = POH / "verify.py"
VERIFIER_SHA = "429dcb389bfc9b1e41f1ec8a0ef8f3041bec6fcb07c45052eac9c992cbb9abfa"
ACTOR = Path(__file__).resolve()
SOURCE = "scripts/horizon_foundation_delivery247_20261124/epoch227_98241655_retained/overlap.py"
DISPATCH = "qa-foundation-227-98241655-overlap-dispatch-v1.service"
UNIT = "qa-foundation-227-98241655-strict-overlap-v1.service"
COLLECT = "qa-foundation-227-98241655-overlap-collect-v1.service"
DISPATCH_CPU = "8"
CPU_TEXT = "12-13"
CPUS = {12, 13}
RAM = 16 << 30
DISK = 64 << 20
TIMEOUT = 1320
INVOCATION = "a4071d4c9d0a4058909efd97c773ad4c"
FIRST, LAST = 98_217_356, 98_233_224
BLOCKHASH = "AhZdV3aaCZAtWjjpNM3GEy3EmMjkfzSYHR35rPewrfXB"

assert hashlib.sha256(VERIFIER.read_bytes()).hexdigest() == VERIFIER_SHA
poh = runpy.run_path(str(VERIFIER))
common = poh["helpers"]()
ref, bound, publish, props, run = (common[key] for key in ("reference", "bound", "publish", "props", "run"))
RetryFit = common["RetryFit"]


def qualified_binary():
    drain = bound(BUILD_DRAIN)
    assert drain["schema"] == "foundation-epoch227-98241655-overlap-build-drain-v1"
    build = bound(drain["build"])
    binary = drain["artifact"]
    assert drain["publication_authorized"] is build["publication_authorized"] is False
    assert build["artifacts"]["horizon266-overlap-compare"] == binary == ref(binary["path"])
    assert build["invocation_id"] == drain["invocation_id"] and drain["pid1_success_cursor"]
    git = common["git"]
    tip = git("rev-parse", "origin/account-updates").decode().strip()
    # This private comparison consumes the reviewed, invocation-bound build.
    # Other comparator routes can change while this checkpoint is still open.
    revision = build["revision"]
    git("merge-base", "--is-ancestor", revision, tip)
    for path, sha in build["compiled_sources"].items():
        assert hashlib.sha256(git("show", f"{revision}:{path}")).hexdigest() == sha, path
    assert hashlib.sha256(git("show", f"{tip}:{SOURCE}")).hexdigest() == ref(ACTOR)["sha256"]
    return binary


def check_proof(row, terminal, artifact):
    assert row["schema"] == "foundation-epoch227-adjacent-private-verification-completion-v1"
    assert row["epoch"] == 227 and row["producer_invocation"] == INVOCATION
    assert row["terminal"] == terminal and row["archive"] == artifact
    assert (row["positions"], row["blocks"], row["terminal_blockhash"]) == (24_300, 22_800, poh["TERMINAL_BLOCK"])
    assert row["full_poh_verified"] is row["verified"] is True
    assert row["publication_authorized"] is False


def closed_inputs():
    terminal = poh["closed_output"](common, *poh["launch_inputs"](common))
    proof_ref = ref(VERIFICATION)
    proof = bound(proof_ref)
    check_proof(proof, terminal["terminal"], terminal["archive"])
    drain_ref = ref(DRAIN)
    drain = bound(drain_ref)
    assert drain["completion"] == proof_ref and drain["launch"] == proof["launch"]
    assert drain["publication_authorized"] is False
    launch = bound(drain["launch"])
    owner = launch["owner"]
    assert owner["Id"] == poh["UNIT"] and owner["InvocationID"] == drain["verifier_invocation"] == proof["verifier_invocation"]
    common["drained"](owner["Id"])
    assert common["clean_success"](owner["Id"], owner["InvocationID"], terminal["boot_id"]) == drain["pid1_success_cursor"]
    prior = ref(PREDECESSOR)
    assert prior["sha256"] == PREDECESSOR_SHA
    return {"terminal": terminal["terminal"], "archive": terminal["archive"],
            "verification": proof_ref, "poh_drain": drain_ref, "prior": prior, "boot_id": terminal["boot_id"]}


def take_fit(closure, dispatch):
    fields = common["CADENCE_FIELDS"]
    cadence = common["CADENCE"]
    manager = props(cadence, fields)
    if (manager["ActiveState"], manager["Job"], manager["Result"]) != ("inactive", "", "success"):
        raise RetryFit("standing cadence owns the fleet")
    if common["time_to_cadence"]() <= TIMEOUT + 90:
        raise RetryFit("wait for a full short-run window after the next fleet sample")
    installation, release_ref, release = common["live_release"](manager)
    folder = BASE / f"horizon262-foundation-roster-227-98241655-overlap-{time.time_ns()}"
    census_flag = "--active-census"
    if release.get("build_drain"):
        build = bound(bound(release["build_drain"])["build"])
        ready_source = "tools/singleton211-launch/src/native262/foundation_roster/suffix226.rs"
        if build["compiled_sources"].get(ready_source) == "a1ce32a2c14f8c7a53e13f6c8c090a181ad39a17f4aa8036bcac9865be016739":
            census_flag = "--active-census-ready-226"
    result = subprocess.run([release["roster"]["path"], str(folder), census_flag],
                            capture_output=True, text=True, timeout=75)
    if result.returncode and any(gate in result.stderr for gate in
                                 ("lock is busy", "changed across", "stale/future evidence")):
        raise RetryFit(result.stderr.strip())
    result.check_returncode()
    census = ref(folder / "roster.json")
    assert json.loads(result.stdout) == census
    roster = bound(census)
    shared = common["support_tools"]()
    try:
        owners, guards, support, support_disk, support_ram = shared["live_scope"](roster, {
            DISPATCH: (Path(dispatch["path"]), "owner", DISK),
            "qa-229-hourly-98977565-token-trial-controller-v1.service": (
                BASE / "horizon229-98977565-token-trial-fleet-v1/controller-launch.json", "owner", 128 << 20),
        })
        assert {poh["PRODUCER"], poh["CONTROLLER"], poh["UNIT"], UNIT}.isdisjoint(owners)
        siblings = CPUS | {cpu + 64 for cpu in CPUS}
        assert all(owner["AllowedCPUs"] and not shared["cpus"](owner["AllowedCPUs"]) & siblings
                   for owner in owners.values())
        for guard in guards:
            assert not shared["cpus"](props(guard, "AllowedCPUs")["AllowedCPUs"]) & siblings, guard
        for cpu in CPUS:
            topology = Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list")
            assert shared["cpus"](topology.read_text()) == {cpu, cpu + 64}
        for task in Path("/proc").glob("[0-9]*/task/[0-9]*"):
            try:
                mask = os.sched_getaffinity(int(task.name))
                assert len(mask) == os.cpu_count() or not mask & siblings or not (task / "cmdline").read_bytes(), task
            except (FileNotFoundError, ProcessLookupError):
                continue
        cap = roster["capacity"]
        assert cap["fits"] and cap["protected_226_suffix_state"] == "verified-closed"
        assert cap["inherited_non_guard_disk_bytes"] == 0
        assert STATE.stat().st_dev == closure["archive"]["identity"]["device"] == roster["filesystem_device"]
        fs = os.statvfs(STATE)
        available = next(int(line.split()[1]) << 10 for line in Path("/proc/meminfo").read_text().splitlines()
                         if line.startswith("MemAvailable:"))
        margins = {
            "disk": min(fs.f_bavail * fs.f_frsize, cap["available_disk_bytes"]) -
                    cap["required_disk_bytes"] - support_disk - DISK,
            "hard_ram": cap["host_total_memory_bytes"] - cap["required_hard_memory_bytes"] - support_ram - RAM,
            "live_ram": min(available, cap["available_memory_bytes"]) -
                        cap["required_remaining_memory_bytes"] - support_ram - RAM,
        }
        assert min(margins.values()) >= 0, margins
    except (AssertionError, KeyError) as error:
        raise RetryFit(f"fresh overlap fit refused: {error!r}") from error
    return dict(census=census, roster_release=release_ref, installation=installation, manager=manager,
                owners=owners, support=support, margins=margins, cpus=sorted(CPUS), ram=RAM, runtime=TIMEOUT)


def dispatch():
    owner = common["verify_owner"](DISPATCH, DISPATCH_CPU, 1 << 30)
    if not DRAIN.exists():
        return {"state": "waiting", "receipt": str(DRAIN)}
    if (STATE / "verified-drain.json").exists():
        return ref(STATE / "verified-drain.json")
    if (STATE / "completion.json").exists():
        return collect()
    closure = closed_inputs()
    binary = qualified_binary()
    actor = publish(STATE / f"dispatch-{owner['InvocationID']}.json",
                    {"owner": owner, "publication_authorized": False})
    fit = take_fit(closure, actor)
    with common["cycle_lock"]():
        common["drained"](UNIT)
        assert not (STATE / "admission.json").exists(), "existing comparison admission requires reconciliation"
        managers = props(common["CADENCE"], common["CADENCE_FIELDS"])
        if managers != fit["manager"] or common["time_to_cadence"]() <= TIMEOUT + 30:
            raise RetryFit("cadence changed after overlap census")
        for key in ("installation", "roster_release"):
            assert ref(fit[key]["path"]) == fit[key]
        census = bound(fit["census"])
        assert 0 <= time.time() - census["recorded_unix_seconds"] < 90
        common["support_tools"]()["assert_same_running"](fit["owners"], census)
        assert ref(DRAIN) == closure["poh_drain"] and ref(TERMINAL) == closure["terminal"]
        admission = publish(STATE / "admission.json", {"actor": ref(ACTOR), "closure": closure,
                            "binary": binary, "fit": fit, "publication_authorized": False})
        flags = (f"AllowedCPUs={CPU_TEXT}", f"CPUAffinity={CPU_TEXT}", "MemoryMax=16G", "MemorySwapMax=0",
                 "TasksMax=64", f"RuntimeMaxSec={TIMEOUT}", f"OnSuccess={COLLECT}", "PrivateNetwork=yes",
                 "ProtectSystem=strict", "ProtectHome=read-only", f"ReadWritePaths={STATE}", "NoNewPrivileges=yes",
                 "UMask=0077", "OOMPolicy=kill", "Restart=no", "KillMode=control-group", "LimitFSIZE=24M",
                 "CapabilityBoundingSet=CAP_DAC_OVERRIDE", "AmbientCapabilities=CAP_DAC_OVERRIDE")
        run("systemd-run", "--quiet", "--service-type=exec", f"--unit={UNIT}",
            *(f"--property={flag}" for flag in flags), "--", "/usr/bin/python3", "-IB", str(ACTOR),
            "compare", admission["sha256"], timeout=20)
        for _ in range(80):
            if (STATE / "launch.json").exists():
                return ref(STATE / "launch.json")
            if props(UNIT, "ActiveState")["ActiveState"] in ("inactive", "failed"):
                break
            time.sleep(0.25)
        raise AssertionError("overlap comparator failed to bind its live invocation")


def validate_comparison(row, closure):
    assert row["schema"] == "foundation-epoch227-98241655-retained-overlap-v1"
    assert row["epoch"] == 227 and row["successor_invocation"] == INVOCATION
    assert (row["first_slot"], row["last_slot"], row["positions"]) == (FIRST, LAST, LAST - FIRST + 1)
    assert row["terminal_overlap_blockhash"] == BLOCKHASH and len(row["normalized_sha256"]) == 64
    assert row["successor_terminal"] == closure["terminal"] and row["successor_verification"] == closure["verification"]
    assert row["predecessor_verification"] == closure["prior"]
    assert row["strict_overlap_accepted"] is True and row["publication_authorized"] is False


def compare(digest):
    owner = common["verify_owner"](UNIT, CPU_TEXT, RAM)
    assert os.sched_getaffinity(0) == CPUS
    admission_ref = {"path": str(STATE / "admission.json"), "sha256": digest}
    entry = bound(admission_ref)
    assert entry["actor"] == ref(ACTOR) and entry["publication_authorized"] is False
    assert min(entry["fit"]["margins"].values()) >= 0
    closure = closed_inputs()
    assert entry["closure"] == closure
    binary = entry["binary"]
    assert binary == ref(binary["path"]) == bound(BUILD_DRAIN)["artifact"]
    launch = publish(STATE / "launch.json", {"admission": admission_ref, "owner": owner,
                                            "publication_authorized": False})
    result = json.loads(run(binary["path"], "compare-227-98241655-retained-overlap",
                            closure["terminal"]["sha256"], closure["verification"]["sha256"], timeout=TIMEOUT - 35))
    validate_comparison(result, closure)
    assert closed_inputs() == closure
    return publish(STATE / "completion.json", {"launch": launch, "result": publish(STATE / "result.json", result),
                                                "positions": result["positions"], "publication_authorized": False})


def collect():
    completion = ref(STATE / "completion.json")
    result = bound(completion)
    launch = bound(result["launch"])
    admission = bound(launch["admission"])
    closure = admission["closure"]
    validate_comparison(bound(result["result"]), closure)
    common["drained"](UNIT)
    invocation = launch["owner"]["InvocationID"]
    cursor = common["clean_success"](UNIT, invocation, closure["boot_id"])
    return publish(STATE / "verified-drain.json", {"completion": completion, "launch": result["launch"],
                                                  "poh_drain": closure["poh_drain"], "pid1_success_cursor": cursor,
                                                  "publication_authorized": False})


def main():
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    match sys.argv[1:]:
        case ["dispatch"]:
            result = dispatch()
        case ["compare", digest]:
            result = compare(digest)
        case ["collect"]:
            result = collect()
        case ["qualify"]:
            result = {"build": BUILD_DRAIN, "binary": qualified_binary(), "poh_ready": DRAIN.is_file()}
        case _:
            raise AssertionError("unknown epoch 227 overlap action")
    print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    try:
        main()
    except RetryFit as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(75) from error
