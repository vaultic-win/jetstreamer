"""Mount the four held 212 inputs and exercise the stock CLI through its kernel-denied worker exec."""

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
PREPARATION = BASE / "horizon212-91677935-replay-preparation-dec12-v1/prospective-inputs.json"
FREEZE = BASE / "horizon212-91642648-frozen-bank-dec11-v1/verified-drain.json"
ROSTER = BASE / "horizon212-91677935-workerless-dec12-v1/native-roster-release.json"
COMMON = BASE / "horizon230-99641735-corrected-workerless-dec10-v1/fixture.py"
KIT = BASE / "horizon212-91677935-workerless-dec12-v1"
PRODUCTION = Path("/home/ubuntu/.jetstreamer-private/qualification-212-91677935-retained-v1")
FIXTURE = PRODUCTION.with_name(PRODUCTION.name + "-fixture-v1")
UNIT = "horizon-qualify-212-91677935-workerless-dec12-v1.service"
GUARD_UNIT = UNIT.removesuffix(".service") + "-guard.service"
CPU, GUARD_CPU = 20, 24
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


def scope():
    # Receipt, input identity and Bank reuse decisions are owned by the Rust consumer.
    operator = bound(ref(KIT / "source.json"))
    consumer = operator["runtime_consumer"]
    assert consumer["path"] == str(KIT / "runtime-consumer") and ref(consumer["path"]) == consumer
    payload = json.dumps({"operator": ref(KIT / "source.json")})
    result = subprocess.run([consumer["path"], "namespace"], input=payload, text=True,
                            capture_output=True, check=True, timeout=60)
    prepared = json.loads(result.stdout)
    assert (prepared["worker_cpu"], prepared["guard_cpu"]) == (CPU, GUARD_CPU)
    # Retain the donor admission's recorded PID1 and physical-drain checks.
    plan = bound(operator["prospective_inputs"])
    bank = bound(plan["frozen_bank"])
    bank_owner = bound(bank["launch"])["owner"]
    parent = bound(plan["parent_verified_drain"])
    overlap = plan["verified_overlap"]
    prior_drain = bound(overlap["drain"])
    prior_owner = bound(prior_drain["launch"])["owner"]
    fleet_drain = bound(operator["native_route"]["fleet_drain"])
    assert prior_owner["InvocationID"] == overlap["full_poh_invocation"] == prior_drain["verifier_invocation"]
    drains = [dict(unit=prior_owner["Id"], invocation=prior_owner["InvocationID"], cursor=prior_drain["pid1_success_cursor"]),dict(unit=bank_owner["Id"], invocation=bank_owner["InvocationID"], cursor=bank["pid1_success_cursor"]),
              dict(unit=parent["unit"], invocation=parent["invocation"], cursor=parent["pid1_success_cursor"]),
              prepared["native_compiler_drain"],
              dict(unit=fleet_drain["unit"], invocation=fleet_drain["invocation_id"], cursor=fleet_drain["pid1_success"])]
    for item in drains:
        event = json.loads(cmd(["journalctl", "-b", "--cursor", item["cursor"], "-n", "1", "-o", "json", "--no-pager"]))
        assert event["_PID"] == "1" and event["INVOCATION_ID"] == item["invocation"]
        assert event["__CURSOR"] == item["cursor"] and event["UNIT"] == item["unit"]
        assert event["MESSAGE"].endswith("Deactivated successfully.")
        assert props(item["unit"], ["ActiveState", "MainPID", "ControlPID", "Job", "ControlGroup"]) == {
            "ActiveState": "inactive", "MainPID": "0", "ControlPID": "0", "Job": "", "ControlGroup": "",
        }
        assert not Path("/sys/fs/cgroup/system.slice", item["unit"]).exists()
    return prepared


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


def metadata_aliases(d):
    expected = [{"original": d["checkpoint_names"], "destination": str(FIXTURE / "metadata/epoch-hashes.txt")}]
    assert d["metadata_aliases"] == expected
    assert d["checkpoint_names"]["path"] == str(PREPARATION.parent / "epoch-hashes.txt")
    assert d["argv"][5] == "--epoch-hashes=" + expected[0]["destination"]
    return expected


def inside(expected):
    d = checked(KIT / "scope.json", expected)
    metadata_aliases(d)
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
        assert identity(p) == {k: row[k] for k in identity(p)} and {"ro", "noexec"} <= flags(p), p
    for name in ("scratch", "state", "output"):
        p = FIXTURE / name
        assert {"noexec", "rw"} <= flags(p) and cmd(["findmnt", "-T", p, "-n", "-o", "FSTYPE"]) == "ext4"
    assert "ro" in flags(FIXTURE / "ledger" / "compact-indexes")
    assert d["environment"]["JETSTREAMER_HISTORICAL_WORKER_V1_6_16"] == d["worker"]["path"]
    worker_flags = flags(d["worker"]["path"])
    assert {"ro", "noexec"} <= worker_flags, worker_flags
    assert ref(d["worker"]["path"]) == d["worker"]
    assert ref(d["argv"][0]) == d["node"] and ref(d["checkpoint_names"]["path"]) == d["checkpoint_names"]
    # Actual UID1000 opens in the final namespace precede ready/guard release.
    assert len(d["metadata_aliases"]) == 1
    for alias in d["metadata_aliases"]:
        p = Path(alias["destination"])
        assert str(p) == str(FIXTURE / "metadata/epoch-hashes.txt")
        assert {"ro", "noexec"} <= flags(p) and sha(p) == alias["original"]["sha256"]
        with p.open("rb") as readable:
            assert readable.read() == Path(d["checkpoint_names"]["path"]).read_bytes()
    for row in d["bindings"]:
        with Path(row["destination"]).open("rb") as readable:
            assert readable.fileno() >= 0  # Zero payload bytes read.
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
        "bootstrap 91635541",
        "91635542..=91677935",
        "snapshot verification: 7 snapshot hash(es)",
        "selected execution profile solana-v1.6.16 (Candidate) for slots 91635542..91677936",
        "6 post-bootstrap checkpoint(s) in replay range",
        "starting isolated solana-v1.6.16 worker " + d["worker"]["path"],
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
                "metadata_aliases": d["metadata_aliases"],
                "uid1000_input_opens": True,
                "readonly_inputs_noexec": True,
                "metadata_readonly_noexec": True,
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
    metadata_aliases(d)
    assert not PRODUCTION.exists() and not FIXTURE.exists() and d["source"]["runner"] == ref(__file__)
    release = bound(d["source"]["native_release"])
    assert d["source"]["native_release"] == ref(ROSTER)
    assert ref(d["source"]["native_route"]["release"]["path"]) == d["source"]["native_route"]["release"]
    image = release["roster"]
    assert ref(image["path"]) == image
    folder = BASE / f"horizon262-foundation-roster-212-91677935-namespace-{time.time_ns()}"
    census = json.loads(cmd([image["path"], folder, "--active-census-ready-226"], 90))
    assert census == ref(folder / "roster.json")
    with (BASE / "horizon-seven-publication-controller-v222/cycle.lock").open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        # The stock compiler fitter also checks held noswap bootstrap mounts and all live SMT siblings.
        pricer = Path(d["source"]["fit_helper"]["path"])
        assert ref(pricer) == d["source"]["fit_helper"]
        native = bound(census)
        supplement_path = Path(d["source"]["controller227"]["path"])
        assert ref(supplement_path) == d["source"]["controller227"]
        assert ref(Path(d["source"]["controller227_binding"]["path"])) == d["source"]["controller227_binding"]
        supplement = runpy.run_path(str(supplement_path))
        assert native["checkpoint_227_controllers"] == [] and supplement["CONTROLLER"] not in native["owners"]
        projected, witness = supplement["projected"](native)
        assert projected is native and witness is None
        fit = runpy.run_path(str(pricer))["live"]
        fit.__globals__["KIT"] = pricer.parent
        quote = fit(projected, KIT, {CPU, GUARD_CPU}, 3 << 30, 144 << 20)
        assert supplement["projected"](native)[1] == witness
        assert projected["capacity"] == native["capacity"]
        assert quote["owners"] == sorted(native["owners"])
        assert quote["cpus"] == [20, 24] and quote["siblings"] == [84, 88]
        assert quote["ram_bytes"] == 3 << 30 and quote["persistent_bytes"] == 144 << 20
        quote["controller227"] = witness
        quote.update(census=census, release=ref(ROSTER), minimum_free_bytes=native["capacity"]["required_disk_bytes"],
                     memory=3 << 30, disk=144 << 20)
        admission = save(KIT / "fit.json", quote)
        for unit in (UNIT, GUARD_UNIT):
            assert props(unit, ["LoadState", "ActiveState", "Job"]) == {
                "LoadState": "not-found",
                "ActiveState": "inactive",
                "Job": "",
            }
        mkdir(FIXTURE)
        for leaf in ("ledger", "input", "state", "scratch", "output", "receipts", "metadata"):
            mkdir(FIXTURE / leaf)
        index = FIXTURE / "ledger/compact-indexes"
        mkdir(index, 0o555, 0, 0)
        mkdir(index / "212", 0o555, 0, 0)
        for r in d["bindings"]:
            Path(r["destination"]).touch(mode=0o400, exist_ok=False)
        for alias in d["metadata_aliases"]:
            assert alias["original"] == d["checkpoint_names"]
            assert alias["destination"] == str(FIXTURE / "metadata/epoch-hashes.txt")
            Path(alias["destination"]).touch(mode=0o400, exist_ok=False)
        guarddir = KIT / "guard"
        mkdir(guarddir, 0o700, 0, 0)
        sealed = save(KIT / "scope.json", d)
        binds = " ".join(f"{r['path']}:{r['destination']}" for r in d["bindings"])
        metadata_binds = " ".join(f"{r['original']['path']}:{r['destination']}" for r in d['metadata_aliases'])
        held_noexec = " ".join(row["destination"] for row in d["bindings"])
        metadata_noexec = " ".join(r['destination'] for r in d['metadata_aliases'])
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
            f"ReadOnlyPaths={index}",
            f"NoExecPaths={FIXTURE} {d['worker']['path']} {metadata_noexec} {held_noexec} /tmp /var/tmp",
            f"BindReadOnlyPaths={binds} {metadata_binds} {d['worker']['path']}:{d['worker']['path']}",
            "LimitFSIZE=16M",
            "UMask=0077",
            "Restart=no",
            f"StandardOutput=append:{KIT}/stdout",
            f"StandardError=append:{KIT}/stderr",
        ]
        try:
            assert supplement["projected"](native)[1] == witness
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
        FIXTURE.rename(KIT / "consumed-fixture-root")
        for file in ("stdout", "stderr"):
            (KIT / file).chmod(0o400)
        print(
            json.dumps(
                save(
                    KIT / "verified-drain.json",
                    {
                        "schema": "foundation-212-91677935-retained-namespace-drain-v1",
                        "utc": datetime.datetime.now(datetime.UTC).isoformat(),
                        "scope": sealed,
                        "fit": admission,
                        "invocation": ready["invocation"],
                        "guard": ref(sample_path),
                        "guard_drained": True,
                        "producer_drained": True,
                        "pid1_success_cursor": success["__CURSOR"],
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
