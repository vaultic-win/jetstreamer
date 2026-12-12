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
KIT = BASE / "horizon230-99689371-retained-workerless-dec12-v2"
PREPARATION = KIT / "namespace-plan.json"
PLAN_SHA = "__SEALED_NAMESPACE_PLAN_SHA__"

COMMON = BASE / "horizon230-99641735-corrected-workerless-dec10-v1/fixture.py"
PRODUCTION = Path("/home/ubuntu/.jetstreamer-private/qualification-230-99689371-retained-v2")
FIXTURE = PRODUCTION.with_name(PRODUCTION.name + "-fixture-v1")
UNIT = "horizon-qualify-230-99689371-retained-workerless-dec12-v2.service"
GUARD_UNIT = UNIT.removesuffix(".service") + "-guard.service"
CPU, GUARD_CPU = 32, 46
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


def same_identity(row):
    path = Path(row["path"])
    meta = path.lstat()
    assert path.resolve() == path and path.is_file() and meta.st_nlink == 1, path
    observed = identity(path) | {"mode": meta.st_mode & 0o7777, "uid": meta.st_uid, "gid": meta.st_gid}
    assert all(observed[key] == row[key] for key in observed), path


def static_scope(plan, prospect):
    # The Rust deployment sealer pins the complete plan, source packet and names.
    # Bind existing successful Rust replay, Bank and full-PoH products by digest.
    assert (plan["worker_cpu"], plan["guard_cpu"]) == (CPU, GUARD_CPU) == (32, 46)
    for item in plan["static_evidence"]:
        assert ref(item["path"]) == item
    for key in ("guard", "node", "worker", "checkpoint_names", "native_release", "fit_helper"):
        item = plan[key]
        assert ref(item["path"]) == item
    assert plan["node"] == prospect["node"] and plan["worker"] == prospect["worker"]
    for row in plan["bindings"]:
        assert {k: v for k, v in row.items() if k != "destination"} == prospect["held_inputs"][row["kind"]]
        same_identity(row)
    assert plan["source_candidate"] in plan["static_evidence"]
    assert prospect["closed_predecessor"]["terminal"] in plan["static_evidence"]
    assert prospect["cold"]["slot"] == 99665644 and prospect["intermediate"]["slot"] == 99673304
    assert prospect["seam"]["slot"] == 99681184 and prospect["last_slot"] == 99689371
    assert (prospect["full"]["positions"], prospect["overlap"]["positions"], prospect["new"]["positions"]) == (23727, 15540, 8187)
    assert prospect["fresh_gcs_metadata"] is False and prospect["raw_write_translation"] is False
    # Preserve the closed predecessor's custody without opening the archive.
    for name in ("archive", "manifest"):
        item = prospect["verified_" + name]
        ident = item["identity"]
        observed = identity(Path(item["path"]))
        assert observed == dict(device=ident["device"], inode=ident["inode"], size=ident["bytes"],
                                mtime_ns=ident["mtime_ns"], ctime_ns=ident["ctime_ns"])
        path = Path(item["path"])
        meta = path.lstat()
        assert path.resolve() == path and (meta.st_nlink, meta.st_uid, meta.st_gid, meta.st_mode & 0o7777) == (1, 1000, 1000, 0o600)
    mf = prospect["verified_manifest"]
    assert ref(mf["path"])["sha256"] == mf["sha256"]
    metadata_aliases(plan)


def scope():
    d = checked(PREPARATION, PLAN_SHA)
    prospect = bound(d["source_prospect"])
    assert d["source_prospect"]["sha256"] == d["source_candidate"]["sha256"]
    static_scope(d, prospect)
    # The plan pins the successful Bank, predecessor verifier and native compiler.
    for item in d["pid1_drains"]:
        event = json.loads(cmd(["journalctl", "-b", "--cursor", item["cursor"], "-n", "1", "-o", "json", "--no-pager"]))
        assert event["_PID"] == "1" and event["INVOCATION_ID"] == item["invocation"]
        assert event["__CURSOR"] == item["cursor"] and event["UNIT"] == item["unit"]
        assert event["MESSAGE"].endswith("Deactivated successfully.")
    for item in d["pid1_drains"] + [d["closed_producer"]]:
        assert props(item["unit"], ["ActiveState", "MainPID", "ControlPID", "Job", "ControlGroup"]) == {
            "ActiveState": "inactive", "MainPID": "0", "ControlPID": "0", "Job": "", "ControlGroup": "",
        }
        assert not Path("/sys/fs/cgroup/system.slice", item["unit"]).exists()
    d["source"] = {
        "runner": ref(KIT / "fixture.py"), "plan": ref(PREPARATION), "prospect": d["source_prospect"],
        "native_release": d["native_release"], "fit_helper": d["fit_helper"],
    }
    return d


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
        same_identity(dict(row, path=str(p)))
        assert {"ro", "noexec"} <= flags(p), p
    for name in ("scratch", "state", "output"):
        p = FIXTURE / name
        assert {"noexec", "rw"} <= flags(p) and cmd(["findmnt", "-T", p, "-n", "-o", "FSTYPE"]) == "ext4"
    assert "ro" in flags(FIXTURE / "ledger" / "compact-indexes")
    assert d["environment"]["JETSTREAMER_HISTORICAL_WORKER_V1_6_20"] == d["worker"]["path"]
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
        "bootstrap 99665644",
        "99665645..=99689371",
        "snapshot verification: 4 snapshot hash(es)",
        "selected execution profile solana-v1.6.20 (Candidate) for slots 99665645..99689372",
        "3 post-bootstrap checkpoint(s) in replay range",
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
                "metadata_aliases": d["metadata_aliases"],
                "uid1000_input_opens": True,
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
    roster = Path(d["source"]["native_release"]["path"])
    assert d["source"]["native_release"] == ref(roster)
    image = release["roster"]
    assert ref(image["path"]) == image
    folder = BASE / f"horizon262-foundation-roster-230-99689371-namespace-{time.time_ns()}"
    census = json.loads(cmd([image["path"], folder, "--active-census-ready-226"], 90))
    assert census == ref(folder / "roster.json")
    with (BASE / "horizon-seven-publication-controller-v222/cycle.lock").open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        # The stock compiler fitter also checks held noswap bootstrap mounts and all live SMT siblings.
        pricer = Path(d["source"]["fit_helper"]["path"])
        assert ref(pricer) == d["source"]["fit_helper"]
        native = bound(census)
        assert ref(pricer)["sha256"] == "e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8"
        projector = BASE / "horizon212-91671049-controls-dec12-v3-native/account_controller.py"
        assert ref(projector)["sha256"] == "8a3e00b47adfa83aa0bc4db34fca1c0c8898bef5b53cda0104ff813d296e60ab"
        project = runpy.run_path(str(projector))["projected"]
        snapshot, controller = project(native)
        assert snapshot["capacity"] == native["capacity"]
        live = runpy.run_path(str(pricer))["live"]
        live.__globals__["KIT"] = pricer.parent
        quote = live(snapshot, KIT, {CPU, GUARD_CPU}, 3 << 30, 144 << 20)
        assert project(native)[1] == controller
        quote["registered_controller_227"] = controller
        quote.update(census=census, release=ref(roster), minimum_free_bytes=native["capacity"]["required_disk_bytes"],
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
        mkdir(index / "230", 0o555, 0, 0)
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
            f"NoExecPaths={FIXTURE} {d['worker']['path']} {metadata_noexec} "
            + " ".join(r["destination"] for r in d["bindings"]) + " /tmp /var/tmp",
            f"BindReadOnlyPaths={binds} {metadata_binds} {d['worker']['path']}:{d['worker']['path']}",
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
        FIXTURE.rename(KIT / "consumed-fixture-root")
        for file in ("stdout", "stderr"):
            (KIT / file).chmod(0o400)
        print(
            json.dumps(
                save(
                    KIT / "verified-drain.json",
                    {
                        "schema": "foundation-230-99689371-retained-namespace-drain-v1",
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
