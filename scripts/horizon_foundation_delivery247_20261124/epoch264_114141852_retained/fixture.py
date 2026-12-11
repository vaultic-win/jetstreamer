"""Mount the seven held 264 inputs and exercise the stock CLI through its kernel-denied worker exec."""

import datetime
import fcntl
import hashlib
import json
import os
import re
import resource
import runpy
import socket
import subprocess
import sys
import time
from pathlib import Path

BASE = Path("/var/lib/jetstreamer")
PREPARATION = BASE / "horizon264-114141852-retained-workerless-dec11-v1/prospective-inputs.json"
FREEZE = BASE / "horizon264-114135306-frozen-bank-dec10-v1/verified-drain.json"
ROSTER = BASE / "horizon264-114141852-retained-workerless-dec11-v1/native-roster-release.json"
COMMON = BASE / "horizon230-99641735-corrected-workerless-dec10-v1/fixture.py"
KIT = BASE / "horizon264-114141852-retained-workerless-dec11-v1"
PRODUCTION = Path("/home/ubuntu/.jetstreamer-private/qualification-264-114141852-retained-v1")
FIXTURE = PRODUCTION.with_name(PRODUCTION.name + "-fixture-v1")
UNIT = "horizon-qualify-264-114141852-retained-workerless-dec11-v1.service"
GUARD_UNIT = UNIT.removesuffix(".service") + "-guard.service"
CPU, GUARD_CPU = 60, 61
LIMIT = 16 << 20


def sha(p):
    with Path(p).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def checked(p, expected):
    assert sha(p) == expected, p
    return json.loads(Path(p).read_bytes())


assert sha(COMMON) == "cbbb4681ab1371e600650279f7b528f5c202d1f3abc1d5c2a376b009851f08e9"
common = runpy.run_path(str(COMMON))
ref, bound, save = [common[k] for k in ("ref", "bound", "save")]
cmd, props, until, flags, identity, mkdir, systemd = [
    common[k] for k in ("cmd", "props", "until", "flags", "identity", "mkdir", "systemd")
]


def retained_source(plan):
    build = bound(plan["source_acceptance"])
    source = bound(plan["source"])
    assert plan["source_acceptance"]["sha256"] == "8d48f5784f27d50dc210f90d1b2783d9c6c6e81e7da0abb04f9fb45f62643e9c"
    assert build["proposal"] == plan["source"] and build["tests_passed"] and build["normal_test_count"] == 8
    assert build["actual_source_validation_succeeded"] and build["cgroup_drained"] and build["pid1_success"]
    assert [source[k] for k in ("first_slot","last_slot","positions","blocks","skips","indexed_bytes")] == [114128537,114141852,13316,12600,716,14630977057]
    assert [plan[k] for k in ("first", "last", "positions", "blocks", "skips", "indexed_bytes")] == [
        source[k] for k in ("first_slot", "last_slot", "positions", "blocks", "skips", "indexed_bytes")
    ]
    assert not plan["terminal_object_custody_claimed"] and not plan["fresh_terminal_metadata_authenticated"]
    assert plan["overlap"] == source["overlap"] and plan["new_segment"] == source["new_segment"]
    assert source["new_segment"]["positions"] == 6546 and source["overlap"]["positions"] == 6770
    assert not source["new_snapshot_payload_bytes"] and not source["terminal_object_custody_claimed"]
    assert plan["bootstrap_bank_witness"] == source["cold_bank"] and plan["bootstrap_custody"] == source["bootstrap_custody"]
    assert plan["node"] == source["prior_node"] and plan["worker"] == source["prior_worker"]
    assert Path(plan["checkpoint_names"]["path"]).read_text().splitlines() == source["checkpoint_names"]
    predecessor = source["closed_predecessor"]
    assert plan["predecessor_terminal"] == predecessor["terminal"]
    assert plan["predecessor_full_poh_drain"] == predecessor["drain"]
    assert plan["predecessor_full_poh_completion"] == predecessor["completion"]
    terminal, drain, completion = (bound(predecessor[k]) for k in ("terminal", "drain", "completion"))
    assert drain["completion"] == predecessor["completion"] and completion["terminal"] == predecessor["terminal"]
    assert drain["guarded_producer_closed"] and terminal["producer_drained"] and terminal["guard_drained"]
    assert terminal["state"] == "checkpoint-verified" and terminal["private_output"]["terminal_checkpoint"] == source["overlap"]["checkpoint"]
    assert terminal["private_output"]["bootstrap_checkpoint"] == source["bootstrap_checkpoint"]
    assert terminal["invocation_id"] == completion["producer_invocation"] and re.fullmatch("[0-9a-f]{32}",terminal["invocation_id"])
    assert drain["verifier_invocation"] == completion["verifier_invocation"] and re.fullmatch("[0-9a-f]{32}",drain["verifier_invocation"])
    assert [completion[k] for k in ("full_poh_verified","positions","blocks","skipped_slots")] == [True,6770,6300,470]
    assert source["bootstrap_checkpoint"]["next_write_version"] == 182944945730
    assert source["overlap"]["checkpoint"]["next_write_version"] == 182977348015 and source["overlap"]["checkpoint"]["write_count"] == 1533
    for key in ("manifest", "archive"):
        recorded = predecessor[key]
        assert recorded == terminal["private_output"][key] == completion[key]
        meta = Path(recorded["path"]).stat()
        assert recorded["identity"] == dict(bytes=meta.st_size,ctime_ns=meta.st_ctime_ns,device=meta.st_dev,inode=meta.st_ino,mtime_ns=meta.st_mtime_ns)
    donor_root = bound(plan["previous_profile"])["run_root"]
    assert plan["read_only_source_bindings"] == [dict(row,destination=str(PRODUCTION/Path(row["destination"]).relative_to(donor_root))) for row in source["readonly_bindings"]]
    assert source["overlap"]["strict_comparison_required"] and not source["strict_overlap_verified"]
    return source

def scope():
    operator = bound(ref(KIT / "source.json"))
    assert operator["prospective_inputs"]["path"] == str(PREPARATION)
    plan = bound(operator["prospective_inputs"])
    assert plan["source"]["sha256"] == "eeb986f6b1ef6b29bd132a1d9f1468f1363f78050247580c6feba62f2d00d733"
    assert plan["bootstrap_custody"]["sha256"] == "03f83850bf0015d9fdbae62d1903c7a0fbffcb8b032507e54073eb460422ff90"
    assert plan["bootstrap_bank_witness"]["path"] == str(FREEZE)
    cold = bound(plan["bootstrap_bank_witness"])
    source = retained_source(plan)
    bank_launch = bound(cold["launch"])
    assert cold["launch"] == plan["guarded_probe_launch"]
    assert cold["scope"]["path"] == str(FREEZE.parent / "scope.json")
    owner = bank_launch["owner"]
    assert owner["Id"] == "horizon-qualify-264-114135306-frozen-bank-dec10-v1.service"
    assert re.fullmatch("[0-9a-f]{32}", owner["InvocationID"])
    assert cold["result"]["invocation_id"] == owner["InvocationID"]
    cursor = cold["pid1_success_cursor"]
    [bank_boot] = re.findall(r"(?:^|;)b=([0-9a-f]{32})(?:;|$)", cursor)
    event = json.loads(cmd(["journalctl", "-b", bank_boot, "--cursor", cursor, "-n", "1", "-o", "json", "--no-pager"]))
    assert event["_BOOT_ID"] == bank_boot and event["UNIT"] == owner["Id"]
    assert event["_PID"] == "1" and event["INVOCATION_ID"] == owner["InvocationID"]
    assert event["__CURSOR"] == cold["pid1_success_cursor"] and event["MESSAGE"].endswith("Deactivated successfully.")
    assert props(owner["Id"], ["ActiveState", "MainPID", "Job", "ControlGroup"]) == {
        "ActiveState": "inactive", "MainPID": "0", "Job": "", "ControlGroup": "",
    }
    assert cold["result"]["replay_entries_processed"] == 0 and cold["publication_authorized"] is False
    assert (
        cold["producer_drained"] and cold["guard_drained"] and cold["result"]["comparison"]["consensus_match"]
    )
    assert cold["result"]["checkpoint"]["slot"] == plan["first"] - 1 == 114128536
    assert (plan["last"], plan["positions"], plan["blocks"], plan["skips"]) == (114141852, 13316, 12600, 716) and not plan["production_admitted"]
    bank_scope = bound(cold["scope"])
    assert bank_scope["protected_inputs"]["intake"] == plan["bootstrap_custody"]
    original = bound(plan["donor_plan"])
    assert bank_scope["protected_inputs"]["drain"] == original["predecessor_full_poh_drain"]
    assert original["bootstrap_bank_witness"] == plan["bootstrap_bank_witness"]
    assert cold["result"]["checkpoint"] == source["bootstrap_checkpoint"]
    predecessor = bound(bound(plan["predecessor_full_poh_drain"])["completion"])
    assert predecessor["full_poh_verified"] and predecessor["terminal"] == plan["predecessor_terminal"]
    assert ref(bank_scope["worker_source"]) == plan["worker"]
    for asset in ("node", "checkpoint_names", "worker"):
        assert ref(plan[asset]["path"]) == plan[asset]
    assert ref(bank_scope["guard"]["path"]) == bank_scope["guard"]
    bindings = []
    for row in plan["read_only_source_bindings"]:
        src = Path(row["path"])
        assert src.resolve() == src and src.is_file() and identity(src) == {k: row[k] for k in identity(src)}
        relative = Path(row["destination"]).relative_to(PRODUCTION)
        bindings.append(dict(row, destination=str(FIXTURE / relative)))
    assert len(bindings) == 7 and {r["kind"] for r in bindings} == {"bootstrap", "slot-to-cid", "cid-to-offset-and-size", "genesis", "raw-slot-range"}
    translate = lambda path: path.replace(str(PRODUCTION), str(FIXTURE))
    production_manifest = bound(plan["slot_ranges"])
    fixture_manifest = bound(ref(KIT / "slot-ranges-override.json"))
    assert fixture_manifest == dict(production_manifest, entries=[dict(row, path=translate(row["path"])) for row in production_manifest["entries"]])
    environment = {k: translate(v) for k, v in plan["environment"].items()}
    environment["JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST"] = str(KIT / "slot-ranges-override.json")
    environment["JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST_SHA256"] = sha(KIT / "slot-ranges-override.json")
    return {
        "schema": "foundation-264-114141852-retained-workerless-namespace-v1",
        "inputs": ref(PREPARATION),
        "freeze": ref(FREEZE),
        "guard": bank_scope["guard"],
        "node": plan["node"],
        "worker": plan["worker"],
        "checkpoint_names": plan["checkpoint_names"],
        "argv": [translate(s) for s in plan["argv"]],
        "environment": environment,
        "slot_ranges": ref(KIT / "slot-ranges-override.json"),
        "bindings": bindings,
        "worker_cpu": CPU,
        "guard_cpu": GUARD_CPU,
        "source": bound(ref(KIT / "source.json")),
        "worker_authorized": False,
        "publication_authorized": False,
    }


def denied_worker_exec(log, trace, root):
    """Require the terminal diagnostic and the one kernel exec attempt to name the same path."""
    pattern = (
        re.escape(str(root)) + r"/jetstreamer-historical-parent-[a-zA-Z0-9_-]+/bound-worker/historical-worker"
    )
    [error] = [line for line in log.splitlines() if line.startswith("error:")]
    match = re.fullmatch(
        r"error: historical worker startup failed: failed to spawn historical worker ("
        + pattern
        + r"): Permission denied \(os error 13\)",
        error,
    )
    assert match and error == log.rstrip().splitlines()[-1], error
    executable = match.group(1)
    [attempt] = [
        line for line in trace.splitlines() if 'execve("' in line and '/bound-worker/historical-worker"' in line
    ]
    assert 'execve("' + executable + '",' in attempt and attempt.endswith("= -1 EACCES (Permission denied)"), (
        attempt
    )
    return executable


def inside(expected):
    d = checked(KIT / "scope.json", expected)
    assert (
        os.getuid() == 1000
        and os.sched_getaffinity(0) == {CPU}
        and {i for _, i in socket.if_nameindex()} == {"lo"}
    )
    assert Path("/proc/self/cgroup").read_text().strip() == "0::/system.slice/" + UNIT
    group = Path("/sys/fs/cgroup/system.slice") / UNIT
    assert (group / "memory.max").read_text().strip() == str(2 << 30) and (
        group / "memory.swap.max"
    ).read_text().strip() == "0"
    assert resource.getrlimit(resource.RLIMIT_FSIZE) == (LIMIT, LIMIT)
    for row in d["bindings"]:
        p = Path(row["destination"])
        assert identity(p) == {k: row[k] for k in identity(p)} and "ro" in flags(p), p
        fd = os.open(p, os.O_RDONLY | os.O_NOFOLLOW); os.close(fd)
    for name in ("scratch", "state", "output"):
        p = FIXTURE / name
        assert {"noexec", "rw"} <= flags(p) and cmd(["findmnt", "-T", p, "-n", "-o", "FSTYPE"]) == "ext4"
    assert "ro" in flags(FIXTURE / "ledger" / "compact-indexes")
    assert d["environment"]["JETSTREAMER_HISTORICAL_WORKER_V1_7_15"] == d["worker"]["path"]
    worker_flags = flags(d["worker"]["path"])
    assert {"ro", "noexec"} <= worker_flags, worker_flags
    assert ref(d["worker"]["path"]) == d["worker"]
    assert ref(d["argv"][0]) == d["node"] and ref(d["checkpoint_names"]["path"]) == d["checkpoint_names"]
    ready = {
        "invocation": os.environ["INVOCATION_ID"],
        "pid": os.getpid(),
        "scope_sha256": expected,
        "namespace": Path("/proc/self/ns/mnt").stat().st_ino,
    }
    save(FIXTURE / "receipts/ready.json", ready, 0o400)
    until(lambda: (KIT / "release.json").exists(), 35)
    assert json.loads((KIT / "release.json").read_bytes())["ready"] == ready
    env = dict(d["environment"], PATH="/usr/bin:/bin", HOME=str(FIXTURE / "scratch"))
    trace = FIXTURE / "receipts/exec.trace"
    tracer = ["/usr/bin/strace", "-f", "-qq", "-e", "trace=execve", "-s", "512", "-o", str(trace), "--"]
    cli = subprocess.run(tracer + d["argv"], check=False, capture_output=True, timeout=40, env=env, text=True)
    log = cli.stdout + cli.stderr
    save(FIXTURE / "receipts/node.json", {"returncode": cli.returncode, "log": log}, 0o400)
    assert cli.returncode == 1, (cli.returncode, log[-1800:])
    for marker in (
        "bootstrap 114128536",
        "114128537..=114141852",
        "snapshot verification: 3 snapshot hash(es)",
        "selected execution profile solana-v1.7.15 (Candidate) for slots 114128537..114141853",
        "2 post-bootstrap checkpoint(s) in replay range",
        "starting isolated solana-v1.7.15 worker " + d["worker"]["path"],
    ):
        assert marker in log, marker
    exec_root = FIXTURE / "scratch/.historical-runtime"
    denied_path = denied_worker_exec(log, trace.read_text(), exec_root)
    assert not list((FIXTURE / "output").iterdir()) and not list(exec_root.iterdir())
    assert ref(d["worker"]["path"]) == d["worker"] and "noexec" in flags(exec_root)
    print(
        json.dumps(
            {
                "invocation": ready["invocation"],
                "node_log": log,
                "returncode": cli.returncode,
                "readonly_inputs": len(d["bindings"]),
                "uid1000_input_opens": True,
                "worker_source_sha256": d["worker"]["sha256"],
                "kernel_worker_execve_errno": "EACCES",
                "denied_bound_executable": denied_path,
                "bound_worker_noexec": True,
                "exec_trace_sha256": sha(trace),
                "worker_started": False,
            }
        ),
        flush=True,
    )


def launch():
    assert os.geteuid() == 0 and Path(__file__).resolve() == KIT / "fixture.py"
    d = scope()
    assert not PRODUCTION.exists() and not FIXTURE.exists() and d["source"]["runner"] == ref(__file__)
    release_ref = bound(ref(KIT / "source.json"))["native_release"]
    assert release_ref["path"] == str(ROSTER)
    release = bound(release_ref)
    assert release_ref["sha256"] == "09ad158dc4b0f5385c33cb94978f19d8fa82fbd1b4abeadf20fa1c3dc8c83225"
    build = bound(release["build"])
    assert release["build"]["sha256"] == "eaf886fb3b9f3b3eee2bd1ae0db172a3860c47c47cefc793a4c69eea09960fde"
    assert build["artifact"] == release["roster"] and build["tests_passed"] and build["pid1_success"]
    image = release["roster"]
    assert ref(image["path"]) == image
    folder = BASE / f"horizon262-foundation-roster-264-114141852-retained-namespace-{time.time_ns()}"
    census = json.loads(cmd([image["path"], folder, "--active-census-ready-226"], 90))
    assert census == ref(folder / "roster.json")
    with (BASE / "horizon-seven-publication-controller-v222/cycle.lock").open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        # Reuse the qualified Bank-aware full fitter, retaining all held RAM.
        fitter = BASE / "horizon230-99681184-retained-controls-native-build-dec11-v2/admit.py"
        assert sha(fitter) == "9421e35238cc2d5ec9374b1c0a25fa5a394651938c21ee21ae50718563a5ebd8"
        native = bound(census)
        controller = BASE / "horizon230-99681184-retained-disk-dec11-v1/account_controller.py"
        assert sha(controller) == "49ea435d569eb2c8fad8e4595eb459b52b734198d1d594117809bf8466c832f5"
        project = runpy.run_path(str(controller))["projected"]
        owners, witness = project(native)
        actual = runpy.run_path(str(fitter))["live"](owners, KIT, {CPU, GUARD_CPU}, 3 << 30, 144 << 20)
        assert project(native)[1] == witness
        actual["controller227"] = witness
        quote = dict(census=census, release=ref(ROSTER), margins=actual["margins"],
                     held_ram_fit=actual, additional_retained_or_live_ram_bytes=actual["held_and_auxiliary_ram_bytes"],
                     minimum_free_bytes=native["capacity"]["required_disk_bytes"], memory=3 << 30, disk=144 << 20)
        admission = save(KIT / "fit.json", quote)
        for unit in (UNIT, GUARD_UNIT):
            assert props(unit, ["LoadState", "ActiveState", "Job"]) == {
                "LoadState": "not-found",
                "ActiveState": "inactive",
                "Job": "",
            }
        mkdir(FIXTURE)
        for leaf in ("ledger", "input", "index", "state", "scratch", "output", "receipts"):
            mkdir(FIXTURE / leaf)
        index = FIXTURE / "ledger/compact-indexes"
        mkdir(index, 0o555, 0, 0)
        mkdir(index / "263", 0o555, 0, 0)
        mkdir(index / "264", 0o555, 0, 0)
        for r in d["bindings"]:
            Path(r["destination"]).touch(mode=0o400, exist_ok=False)
        guarddir = KIT / "guard"
        mkdir(guarddir, 0o700, 0, 0)
        sealed = save(KIT / "scope.json", d)
        binds = " ".join(f"{r['path']}:{r['destination']}" for r in d["bindings"])
        settings = [
            "Type=exec",
            "RemainAfterExit=yes",
            "User=1000",
            "Group=1000",
            f"AllowedCPUs={CPU}",
            f"CPUAffinity={CPU}",
            "MemoryMax=2G",
            "MemorySwapMax=0",
            "TasksMax=48",
            "RuntimeMaxSec=90",
            "KillMode=control-group",
            "OOMPolicy=kill",
            "PrivateNetwork=yes",
            "NoNewPrivileges=yes",
            "ProtectSystem=strict",
            "ProtectHome=read-only",
            "PrivateDevices=yes",
            f"ReadWritePaths={FIXTURE}",
            f"ReadOnlyPaths={index} {FIXTURE / 'index'}",
            f"NoExecPaths={FIXTURE} {d['worker']['path']} /tmp /var/tmp",
            f"BindReadOnlyPaths={binds} {d['worker']['path']}:{d['worker']['path']}",
            "LimitFSIZE=16M",
            "UMask=0077",
            "Restart=no",
            f"StandardOutput=append:{KIT}/stdout",
            f"StandardError=append:{KIT}/stderr",
        ]
        try:
            systemd(UNIT, settings, ["/usr/bin/python3", "-IB", __file__, "inside", sealed["sha256"]])
            ready_file = FIXTURE / "receipts/ready.json"
            ready = until(lambda: json.loads(ready_file.read_bytes()) if ready_file.exists() else None, 15)
            owner = props(
                UNIT,
                [
                    "ActiveState",
                    "InvocationID",
                    "MainPID",
                    "AllowedCPUs",
                    "MemoryMax",
                    "MemorySwapMax",
                    "ControlGroup",
                ],
            )
            assert owner == {
                "ActiveState": "active",
                "InvocationID": ready["invocation"],
                "MainPID": str(ready["pid"]),
                "AllowedCPUs": str(CPU),
                "MemoryMax": str(2 << 30),
                "MemorySwapMax": "0",
                "ControlGroup": "/system.slice/" + UNIT,
            }
            plan = save(
                KIT / "guard-plan.json",
                {
                    "schema": "jetstreamer-horizon-standalone-guard-plan-v1",
                    "unit": UNIT,
                    "invocation_id": ready["invocation"],
                    "filesystem": "/home/ubuntu",
                    "minimum_free_bytes": quote["minimum_free_bytes"],
                    "worker_root": str(FIXTURE),
                    "maximum_root_physical_bytes": 64 << 20,
                    "maximum_worker_vmas": 3500000,
                    "receipt_directory": str(guarddir),
                },
            )
            guard = d["guard"]
            argv = [
                guard["path"],
                plan["path"],
                "--plan-sha256",
                plan["sha256"],
                "--self-sha256",
                guard["sha256"],
            ]
            cmd(argv + ["--validate-plan-only"])
            systemd(
                GUARD_UNIT,
                [
                    "Type=exec",
                    f"AllowedCPUs={GUARD_CPU}",
                    f"CPUAffinity={GUARD_CPU}",
                    "MemoryMax=1G",
                    "MemorySwapMax=0",
                    "RuntimeMaxSec=20",
                ],
                argv,
                wait=True,
            )
            [sample_path] = guarddir.glob("sample-*.json")
            sample = bound(ref(sample_path))
            assert (sample["producer_invocation_id"], sample["plan_sha256"], sample["guard_sha256"]) == (
                ready["invocation"],
                plan["sha256"],
                guard["sha256"],
            )
            assert (
                sample["producer_stop_enabled"]
                and sample["trip_reason"] is None
                and sample["workers"] == []
                and not sample["root_physical_observation"]["exceeds_budget"]
            )
            save(KIT / "release.json", {"ready": ready, "guard_sample": ref(sample_path)})

            def result():
                fields = props(UNIT, ["SubState", "ExecMainStatus", "Result", "InvocationID", "MainPID"])
                return fields if fields["SubState"] in ("exited", "failed", "dead") else None

            done = until(result, 50)
            assert done == {
                "SubState": "exited",
                "ExecMainStatus": "0",
                "Result": "success",
                "InvocationID": ready["invocation"],
                "MainPID": "0",
            }, done
        finally:
            for unit in (UNIT, GUARD_UNIT):
                if props(unit, ["ActiveState"])["ActiveState"] not in ("inactive", "failed"):
                    cmd(["systemctl", "stop", unit])
        for unit in (UNIT, GUARD_UNIT):
            assert props(unit, ["MainPID", "ControlGroup", "Job"]) == {
                "MainPID": "0",
                "ControlGroup": "",
                "Job": "",
            }
            assert not Path("/sys/fs/cgroup/system.slice", unit).exists()
        observed = bound(ref(KIT / "stdout"))
        assert observed["invocation"] == owner["InvocationID"] and not observed["worker_started"]
        assert not PRODUCTION.exists() and not list((FIXTURE / "output").iterdir())
        assert not any(
            str(FIXTURE) in line.split()[4] for line in Path("/proc/self/mountinfo").read_text().splitlines()
        )
        events = [
            json.loads(line)
            for line in cmd(
                [
                    "journalctl",
                    "--no-pager",
                    "-o",
                    "json",
                    "_PID=1",
                    f"UNIT={UNIT}",
                    f"INVOCATION_ID={ready['invocation']}",
                ]
            ).splitlines()
        ]
        [success] = [
            event for event in events if event.get("MESSAGE", "").endswith("Deactivated successfully.")
        ]
        guard_invocation = sample["guard_invocation_id"]
        assert re.fullmatch("[0-9a-f]{32}", guard_invocation)
        guard_events = cmd(["journalctl", "-b", "-o", "json", "--no-pager", "_PID=1",
                            f"UNIT={GUARD_UNIT}", f"INVOCATION_ID={guard_invocation}"]).splitlines()
        [guard_success] = [e for e in map(json.loads, guard_events)
                           if e.get("MESSAGE", "").endswith("Deactivated successfully.")]
        assert guard_success["_BOOT_ID"] == success["_BOOT_ID"] and guard_success["UNIT"] == GUARD_UNIT
        FIXTURE.rename(KIT / "consumed-fixture-root")
        for file in ("stdout", "stderr"):
            (KIT / file).chmod(0o400)
        print(
            json.dumps(
                save(
                    KIT / "verified-drain.json",
                    {
                        "schema": "foundation-264-114141852-retained-namespace-drain-v1",
                        "utc": datetime.datetime.now(datetime.UTC).isoformat(),
                        "scope": sealed,
                        "fit": admission,
                        "invocation": ready["invocation"],
                        "guard": ref(sample_path),
                        "guard_drained": True,
                        "producer_drained": True,
                        "pid1_success_cursor": success["__CURSOR"],
                        "guard_invocation": guard_invocation,
                        "guard_pid1_success_cursor": guard_success["__CURSOR"],
                        "node": d["node"],
                        "worker": d["worker"],
                        "stdout": ref(KIT / "stdout"),
                        "stderr": ref(KIT / "stderr"),
                        "worker_started": False,
                        "production_admitted": False,
                        "publication_authorized": False,
                    },
                    0o400,
                )
            )
        )


if __name__ == "__main__":
    assert __debug__
    if sys.argv[1:] == ["qualify"]:
        launch()
    elif len(sys.argv) == 3 and sys.argv[1] == "inside":
        inside(sys.argv[2])
    else:
        raise SystemExit("qualify or inside SCOPE_SHA")
