"""Mount the four held 230 inputs and exercise the stock CLI through its kernel-denied worker exec."""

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
PREPARATION = BASE / "horizon230-99649822-stock-replay-preparation-dec10-v1/prospective-inputs.json"
FREEZE = BASE / "horizon230-99649822-stock-frozen-bank-dec10-v1/verified-drain.json"
ROSTER = BASE / "horizon-frozen-bank-probe-roster-dec10-v1/native-roster-release.json"
COMMON = BASE / "horizon230-99641735-corrected-workerless-dec10-v1/fixture.py"
KIT = BASE / "horizon230-99649822-stock-workerless-dec10-v3"
PRODUCTION = Path("/home/ubuntu/.jetstreamer-private/qualification-230-99649822-stock-v1")
FIXTURE = PRODUCTION.with_name(PRODUCTION.name + "-fixture-v3")
UNIT = "horizon-qualify-230-99649822-stock-workerless-dec10-v3.service"
GUARD_UNIT = UNIT.removesuffix(".service") + "-guard.service"
CPU, GUARD_CPU = 32, 38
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
    plan = checked(PREPARATION, "fcdd42f9cf594ed918f2383594cff0bc7d032d7261d7eeed3b9979fd0bb1d7fa")
    cold = checked(FREEZE, "d213ecc03368c56ee1390480de9a1852cba9dbaea26c92110a26b08767ff7018")
    assert (
        cold["producer_drained"] and cold["guard_drained"] and cold["result"]["comparison"]["consensus_match"]
    )
    assert cold["result"]["checkpoint"]["slot"] == plan["first"] - 1 == 99641735
    assert plan["last"] == 99649822 and plan["positions"] == 8087 and not plan["production_admitted"]
    bank_scope = bound(cold["scope"])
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
    assert {r["kind"] for r in bindings} == {"bootstrap", "slot-to-cid", "cid-to-offset-and-size", "genesis"}
    translate = lambda path: path.replace(str(PRODUCTION), str(FIXTURE))
    return {
        "schema": "foundation-230-stock-workerless-namespace-v1",
        "inputs": ref(PREPARATION),
        "freeze": ref(FREEZE),
        "guard": bank_scope["guard"],
        "node": plan["node"],
        "worker": plan["worker"],
        "checkpoint_names": plan["checkpoint_names"],
        "argv": [translate(s) for s in plan["argv"]],
        "environment": {k: translate(v) for k, v in plan["environment"].items()},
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
    for name in ("scratch", "state", "output"):
        p = FIXTURE / name
        assert {"noexec", "rw"} <= flags(p) and cmd(["findmnt", "-T", p, "-n", "-o", "FSTYPE"]) == "ext4"
    assert "ro" in flags(FIXTURE / "ledger" / "compact-indexes")
    assert d["environment"]["JETSTREAMER_HISTORICAL_WORKER_V1_6_20"] == d["worker"]["path"]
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
        "bootstrap 99641735",
        "99641736..=99649822",
        "snapshot verification: 2 snapshot hash(es)",
        "selected execution profile solana-v1.6.20 (Candidate) for slots 99641736..99649823",
        "1 post-bootstrap checkpoint(s) in replay range",
        "starting isolated solana-v1.6.20 worker " + d["worker"]["path"],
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
    release = checked(ROSTER, "1042067ec5d3f640c805108a9ac5e8e01a7a789f8985a2fc56cada55d08ce646")
    image = release["roster"]
    assert ref(image["path"]) == image
    folder = BASE / f"horizon262-foundation-roster-230-99649822-namespace-{time.time_ns()}"
    census = json.loads(cmd([image["path"], folder, "--active-census-ready-226"], 90))
    assert census == ref(folder / "roster.json")
    with (BASE / "horizon-seven-publication-controller-v222/cycle.lock").open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        fit = common["fit"]
        fit.__globals__.update(CPU=CPU, GUARD_CPU=GUARD_CPU, KIT=KIT)
        quote = fit(census, ref(ROSTER))
        admission = save(KIT / "fit.json", quote)
        for unit in (UNIT, GUARD_UNIT):
            assert props(unit, ["LoadState", "ActiveState", "Job"]) == {
                "LoadState": "not-found",
                "ActiveState": "inactive",
                "Job": "",
            }
        mkdir(FIXTURE)
        for leaf in ("ledger", "input", "state", "scratch", "output", "receipts"):
            mkdir(FIXTURE / leaf)
        index = FIXTURE / "ledger/compact-indexes"
        mkdir(index, 0o555, 0, 0)
        mkdir(index / "230", 0o555, 0, 0)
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
            f"ReadOnlyPaths={index}",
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
        FIXTURE.rename(KIT / "consumed-fixture-root")
        for file in ("stdout", "stderr"):
            (KIT / file).chmod(0o400)
        print(
            json.dumps(
                save(
                    KIT / "verified-drain.json",
                    {
                        "schema": "foundation-230-99649822-stock-namespace-drain-v1",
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
