"""Admit and collect read-only epoch 296 verification after the assembler drains."""

import fcntl
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import time

from launch_v4_assembly import (
    CADENCE, CONTROL, CPUS, OWNER, UNIT as ASSEMBLER, cpu_scope, current_release,
    assert_same_running, live_scope, props, run,
)
from prepare_v4_on_drain import BASE, STATE as ASSEMBLY, bound, publish, reference
from verify_v4 import (
    ASSEMBLY_RETRY, EVIDENCE_BYTES as EVIDENCE, MEMORY_BYTES as RAM, READER, STATE, UNIT, archive_bytes, prepare_plan,
)

RUNTIME = 28_800
DISPATCH_UNIT = "qa-foundation-296-v4-verification-dispatch-v1.service"
DISPATCH_MEMORY = 1 << 30
DISPATCH_EVIDENCE = 64 << 20
COLLECT_UNIT = "qa-foundation-296-v4-verification-collect-v1.service"
VERIFIER_ROSTER_SOURCE = "tools/singleton211-launch/src/native262/foundation_roster/verification296.rs"
VERIFIER_ROSTER_SOURCE_SHA = "fca6d984020ab3bfc633fac756f2ce6099b05d6de2f3f304a0f6e4ac297d0d92"


def qualify_reader():
    build = bound(reference(READER))
    checkout = "/home/ubuntu/workspace/jetstreamer"
    env = {"PATH": "/usr/bin:/bin", "GIT_OPTIONAL_LOCKS": "0"}
    git = ["/usr/bin/git", "-c", f"safe.directory={checkout}", "-C", checkout]
    tip = subprocess.check_output([*git, "rev-parse", "origin/account-updates"], env=env, text=True).strip()
    for path, expected_sha in build["compiled_sources"].items():
        blob = subprocess.check_output([*git, "show", f"{tip}:{path}"], env=env, timeout=10)
        assert hashlib.sha256(blob).hexdigest() == expected_sha, path
    resolution = ["Cargo.toml", "Cargo.lock", "jetstreamer-horizon/Cargo.toml",
                  "jetstreamer-firehose/Cargo.toml", "jetstreamer-plugin/Cargo.toml"]
    subprocess.run([*git, "diff", "--exit-code", build["revision"], tip, "--", *resolution],
                   env=env, timeout=20, check=True)
    return {"revision": build["revision"], "account_updates": tip,
            "compiled_sources": len(build["compiled_sources"]), "resolution": resolution}


def geometry(roster, archive, support_bindings=None):
    owners, guards, support, support_disk, support_ram = live_scope(roster, support_bindings)
    assert ASSEMBLER not in owners and ASSEMBLER.replace("-v1.service", "-v2.service") not in owners
    assert UNIT not in owners
    cpu_scope(owners, guards)
    cap = roster["capacity"]
    assert cap["fits"] and cap["protected_226_suffix_state"] == "verified-closed"
    assert cap["inherited_non_guard_disk_bytes"] == 0
    stamp = archive_bytes(archive)
    assert STATE.stat().st_dev == stamp["device"] == roster["filesystem_device"]
    fs = os.statvfs(STATE)
    available_ram = next(int(line.split()[1]) << 10 for line in Path("/proc/meminfo").read_text().splitlines()
                         if line.startswith("MemAvailable:"))
    margins = {
        "home": min(fs.f_bavail * fs.f_frsize, cap["available_disk_bytes"])
            - cap["required_disk_bytes"] - support_disk - EVIDENCE,
        "hard_ram": cap["host_total_memory_bytes"] - cap["required_hard_memory_bytes"] - support_ram - RAM,
        "live_ram": min(available_ram, cap["available_memory_bytes"])
            - cap["required_remaining_memory_bytes"] - support_ram - RAM,
    }
    assert min(margins.values()) >= 0, margins
    return owners, support, margins


def standing_verification_release(registered, service):
    entry = bound(registered)
    release_ref = entry["release"]
    release = bound(release_ref)
    if release["cadence_entry"]["path"] + " run ;" in service["ExecStart"]:
        from launch_v4_retry import route

        live, manager = route(registered)
        assert manager == service and live["release"] == release_ref
        return release, service, release_ref

    matches = []
    for install_path in BASE.glob("horizon*/installation.json"):
        metadata = install_path.lstat()
        if (not stat.S_ISREG(metadata.st_mode) or not 0 < metadata.st_size <= 1 << 20
                or metadata.st_uid != 0 or metadata.st_mode & 0o222):
            continue
        install_ref = reference(install_path)
        install = bound(install_ref)
        if install.get("same_timer_and_hooks") is not True or install.get("publication_authorized") is not False:
            continue
        binding = install.get("standing_binding")
        if binding and binding["path"] + " run ;" in service["ExecStart"]:
            matches.append((install, binding))
    [(install, binding)] = matches
    live_ref = install["acceptance"]
    live = bound(live_ref)
    assert live["cadence_entry"] == binding == reference(binding["path"])
    assert live["admission_authorized"] is live["publication_authorized"] is False
    assert install["admission_authorized"] is False

    child_ref, child = live_ref, live
    seen = set()
    while child_ref != release_ref:
        predecessor_ref = child["previous_release"]
        assert predecessor_ref["path"] not in seen
        seen.add(predecessor_ref["path"])
        predecessor = bound(predecessor_ref)
        proof = bound(child["qualification"])
        assert proof["same_cutoff_equivalent"] is True and proof["previous_release"] == predecessor_ref
        assert child["previous_binding"] == predecessor["cadence_entry"]
        assert child["previous_roster"] == predecessor["roster"] and proof["roster"] == child["roster"]
        assert proof["admission_issued"] is proof["publication_authorized"] is False
        assert child["admission_authorized"] is child["publication_authorized"] is False
        child_ref, child = predecessor_ref, predecessor

    build = bound(bound(live["build_drain"])["build"])
    assert build["artifacts"]["horizon-native262-foundation-roster"] == live["roster"]
    assert build["compiled_sources"][VERIFIER_ROSTER_SOURCE] == VERIFIER_ROSTER_SOURCE_SHA
    assert reference(live["roster"]["path"]) == live["roster"]
    return live, service, live_ref


def verification_release(plan):
    if Path(plan["assembly"]["path"]).parent == ASSEMBLY_RETRY:
        completed = bound(plan["assembly"])["assembly"]
        admission = bound(completed["admission"])
        service = props(CADENCE, "ActiveState,InvocationID,Job,Result,ExecStart,OnSuccess")
        assert (service["ActiveState"], service["Job"], service["Result"]) == ("inactive", "", "success")
        return standing_verification_release(admission["native_registry"], service)

    registration = reference(ASSEMBLY / "native-assembly-registration.json")
    _, release, service, release_ref = current_release(registration)
    return release, service, release_ref


def launch(support_bindings=None):
    plan_ref = reference(STATE / "plan.json")
    plan = bound(plan_ref)
    assert plan == prepare_plan()
    release, service, release_ref = verification_release(plan)
    reader = qualify_reader()
    folder = BASE / f"horizon262-foundation-roster-296-v4-verify-{time.time_ns()}"
    census = json.loads(run(release["roster"]["path"], str(folder), "--active-census", timeout=60))
    assert census == reference(folder / "roster.json")
    roster = bound(census)
    with (CONTROL / "cycle.lock").open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        assert props(CADENCE, "ActiveState,InvocationID,Job,Result,ExecStart,OnSuccess") == service
        assert reference(release_ref["path"]) == release_ref
        assert props(UNIT, "LoadState,ActiveState,Job") == {"LoadState": "not-found", "ActiveState": "inactive", "Job": ""}
        for name in ("admission.json", "launch.json", "full.log", "plugin.log", "plugin-report.json", "completion.json"):
            assert not (STATE / name).exists(), name
        owners, support, margins = geometry(roster, plan["archive"], support_bindings)
        assert_same_running(owners, roster)
        image = reference(Path(__file__).resolve().with_name("verify_v4.py"))
        admission = publish(STATE / "admission.json", {
            "schema": "foundation-epoch296-v4-private-verification-admission-v1", "unit": UNIT,
            "plan": plan_ref, "census": census, "roster_release": release_ref, "reader_source_match": reader,
            "image": image, "owners": owners, "supplemental": support, "margins": margins,
            "cpus": sorted(CPUS), "memory_bytes": RAM, "evidence_bytes": EVIDENCE,
            "recorded_unix_seconds": int(time.time()), "verification_admitted": True,
            "publication_authorized": False,
        })
        properties = [
            "AllowedCPUs=18-21", "CPUAffinity=18-21", "MemoryMax=32G", "MemorySwapMax=0",
            f"RuntimeMaxSec={RUNTIME}", "PrivateNetwork=yes", "NoNewPrivileges=yes", "TasksMax=128",
            "ProtectHome=read-only", "ProtectSystem=strict", f"ReadWritePaths={STATE}",
            f"ReadOnlyPaths={Path(plan['archive']['path']).parent}", "LimitFSIZE=64M", "UMask=0077", "Restart=no",
            "KillMode=control-group", "OOMPolicy=kill", "UnsetEnvironment=PYTHONPATH PYTHONHOME",
            f"OnSuccess={COLLECT_UNIT}",
        ]
        command = ["/usr/bin/python3", "-sB", image["path"], "--run", admission["sha256"]]
        run("systemd-run", "--quiet", "--service-type=exec", f"--unit={UNIT}",
            *(f"--property={prop}" for prop in properties), "--", *command)
        owner = props(UNIT, OWNER)
        process = Path("/proc") / owner["MainPID"]
        ticks = int((process / "stat").read_text().rsplit(")", 1)[1].split()[19])
        assert owner["ActiveState"] == "active" and owner["AllowedCPUs"] == "18-21"
        assert owner["MemoryMax"] == str(RAM) and owner["MemorySwapMax"] == "0"
        assert (process / "exe").samefile(command[0]) and props(UNIT, OWNER) == owner
        assert (process / "cmdline").read_bytes() == ("\0".join(command) + "\0").encode()
        return publish(STATE / "launch.json", {
            "schema": "foundation-epoch296-v4-private-verification-launch-v1", "admission": admission,
            "owner": owner, "process_start_ticks": ticks, "argv": command, "publication_authorized": False,
        })


def dispatch():
    owner = props(DISPATCH_UNIT, OWNER)
    iid = os.environ["INVOCATION_ID"]
    assert owner["InvocationID"] == iid and int(owner["MainPID"]) == os.getpid()
    assert owner["ActiveState"] == "active" and owner["AllowedCPUs"] == "63"
    assert owner["MemoryMax"] == str(DISPATCH_MEMORY) and owner["MemorySwapMax"] == "0"
    assert owner["ControlGroup"] == f"/system.slice/{DISPATCH_UNIT}"
    assert Path("/proc/self/cgroup").read_text().strip() == f"0::{owner['ControlGroup']}"
    actor = publish(STATE / f"dispatch-{iid}.json", {
        "schema": "foundation-epoch296-v4-verification-dispatch-v1",
        "owner": owner, "publication_authorized": False,
    })
    plan_ref = publish(STATE / "plan.json", prepare_plan())
    if (STATE / "launch.json").is_file():
        started = reference(STATE / "launch.json")
        assert bound(bound(started)["admission"])["plan"] == plan_ref
        return started
    return launch({DISPATCH_UNIT: (Path(actor["path"]), "owner", DISPATCH_EVIDENCE)})


def collect():
    launch_ref = reference(STATE / "launch.json")
    started = bound(launch_ref)
    iid = started["owner"]["InvocationID"]
    manager = props(UNIT, "ActiveState,MainPID,ControlGroup,ExecMainStatus,Result")
    assert manager == {"ActiveState": "inactive", "MainPID": "0", "ControlGroup": "",
                       "ExecMainStatus": "0", "Result": "success"}
    assert not (Path("/sys/fs/cgroup/system.slice") / UNIT).exists()
    journal = json.loads(run("journalctl", "-b", "-n", "1", "--no-pager", "-o", "json", "_PID=1", "_UID=0",
                             f"UNIT={UNIT}", f"INVOCATION_ID={iid}", "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448"))
    assert journal["UNIT"] == UNIT and journal["INVOCATION_ID"] == iid
    result_ref = reference(STATE / "completion.json")
    result = bound(result_ref)
    assert result["schema"] == "foundation-epoch296-v4-private-verification-completion-v1"
    assert result["invocation_id"] == iid and result["admission"] == started["admission"]
    assert result["independent_full_verified"] is result["plugin_verified"] is True
    assert result["publication_authorized"] is False
    archive_bytes(result["archive"])
    return publish(STATE / "verified-drain.json", {
        "schema": "foundation-epoch296-v4-private-verification-drain-v1", "verification": result_ref,
        "launch": launch_ref, "pid1_success_cursor": journal["__CURSOR"], "archive": result["archive"],
        "publication_authorized": False,
    })


def main():
    assert __debug__ and os.geteuid() == 0
    os.umask(0o077)
    match sys.argv[1:]:
        case ["dispatch"]:
            result = dispatch()
        case ["launch"]:
            result = launch()
        case ["collect"]:
            result = collect()
        case _:
            raise AssertionError("unknown epoch 296 verification action")
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
