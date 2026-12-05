"""Qualify the sealed epoch 266 namespace and startup hook without a replay."""

import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

BASE = Path("/var/lib/jetstreamer")
STATE = BASE / "horizon266-window-115063170-115100605-retained-runtime-v1"
BUILD = BASE / "horizon266-window-115100605-retained-node-build-v2"
EVIDENCE = STATE / "evidence"
CADENCE = "foundation-publication-cadence-v222"
ROSTER = BASE / "horizon227-98186081-fleet-build-v1/output/horizon-native262-foundation-roster"
ROSTER_SHA = "54fd7d04dfbcc028731f8f2d5be89cf4c3c33b7179ea0e67b2758f1484fad43e"
FIELDS = ("Id", "ActiveState", "InvocationID", "ControlGroup", "MainPID",
          "AllowedCPUs", "MemoryMax", "MemorySwapMax")
SUPPORT = {
    "epoch224-hourly-96821478-terminal-v1.service":
        ("horizon224-hourly-96821478-runtime-v1/terminal-watcher.json", "watcher"),
    "epoch231-99904088-retained-terminal-v1.service":
        ("horizon231-99904088-retained-runtime-v1/terminal-watcher.json", "watcher"),
    "qa-227-checkpoint-98186081-controller-v1.service":
        ("horizon227-checkpoint-98186081-production-v1/controller-launch.json", "owner"),
    "qa-foundation-212-91621382-private-verification-v1.service":
        ("horizon212-hourly-91621382-runtime-v1/verification-run-v1/launch.json", "owner"),
    "qa-foundation-212-91621382-retained-overlap-parallel-v1.service":
        ("horizon212-hourly-91621382-runtime-v1/overlap-comparison-parallel-v1/launch.json", "owner"),
}


def run(*args, timeout=20):
    return subprocess.check_output(args, text=True, timeout=timeout).strip()


def props(unit, fields):
    return dict(line.split("=", 1) for line in run("systemctl", "show", unit, "-p", ",".join(fields)).splitlines())


def reference(path):
    path = Path(path)
    metadata = path.lstat()
    assert path.resolve() == path and metadata.st_uid == 0 and not metadata.st_mode & 0o222
    with path.open("rb") as stream:
        return {"path": str(path), "sha256": hashlib.file_digest(stream, "sha256").hexdigest()}


def bound(ref):
    assert reference(ref["path"]) == ref
    return json.loads(Path(ref["path"]).read_bytes())


def seal(path, data, mode=0o400, group=0):
    with path.open("x") as stream:
        os.fchown(stream.fileno(), 0, group)
        os.fchmod(stream.fileno(), mode)
        json.dump(data, stream, sort_keys=True, indent=2)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    fd = os.open(path.parent, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    return reference(path)


def cpu_set(raw):
    cpus = set()
    for part in raw.replace(",", " ").split():
        start, _, end = part.partition("-")
        cpus.update(range(int(start), int(end or start) + 1))
    return cpus


def current_census():
    return json.loads(run(str(ROSTER), str(BASE / f"horizon262-foundation-roster-266-fixture-{time.time_ns()}"),
                          "--active-census", timeout=80))


def fixture_fit(census, profile, path, cpus, memory):
    roster = bound(census)
    cap = roster["capacity"]
    assert cap["fits"] and cap["protected_226_suffix_state"] == "verified-closed"
    assert 0 <= time.time() - roster["recorded_unix_seconds"] <= 90
    assert not roster["admission_issued"]
    protected = cpus | {cpu + 64 for cpu in cpus}
    for cpu in cpus:
        topology = Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list").read_text()
        assert cpu_set(topology) == {cpu, cpu + 64}
    for name, row in roster["owners"].items():
        current = props(name, FIELDS)
        assert current == {key: row["systemd"][key] for key in FIELDS}
        assert protected.isdisjoint(cpu_set(current["AllowedCPUs"]))
    guards = set()
    for row in roster["periodic_guards"].values():
        assert props(row["timer"], ("ActiveState", "InvocationID", "Unit")) == {
            "ActiveState": "active", "InvocationID": row["timer_invocation_id"], "Unit": row["unit"],
        }
        assert protected.isdisjoint(cpu_set(props(row["unit"], ("AllowedCPUs",))["AllowedCPUs"]))
        guards.add(row["unit"])
    listed = {row.split()[0] for row in run("systemctl", "list-units", "--type=service",
        "--state=running,activating", "--plain", "--no-legend", "--no-pager").splitlines()
        if row.startswith(("horizon-", "epoch", "foundation-", "qa-", "archive-", "jetstreamer-", "gent-foundation"))}
    extra = listed - roster["owners"].keys() - guards
    assert extra <= SUPPORT.keys(), extra
    actors = {}
    for name in sorted(extra):
        pathname, role = SUPPORT[name]
        proof = reference(BASE / pathname)
        observed = props(name, (*FIELDS, "MemoryCurrent"))
        sealed = bound(proof)[role]
        static = tuple(key for key in FIELDS if key in sealed)
        assert all(observed[key] == sealed[key] for key in static)
        assert observed["ActiveState"] == "active" and observed["MemorySwapMax"] == "0"
        assert protected.isdisjoint(cpu_set(observed["AllowedCPUs"]))
        actors[name] = {"receipt": proof, "owner": observed}
    for task in Path("/proc").glob("[0-9]*/task/[0-9]*"):
        try:
            assigned = os.sched_getaffinity(int(task.name))
            assert (len(assigned) == os.cpu_count() or assigned.isdisjoint(protected)
                    or not (task / "cmdline").read_bytes()), task
        except (FileNotFoundError, ProcessLookupError):
            continue
    home = cap["disk_margin_bytes"] - ((16 + 64 * len(actors)) << 20)
    hard = cap["host_total_memory_bytes"] - cap["required_hard_memory_bytes"] - memory
    available = cap["available_memory_bytes"] - cap["required_remaining_memory_bytes"] - memory
    for value in actors.values():
        owner = value["owner"]
        hard -= int(owner["MemoryMax"])
        available -= max(0, int(owner["MemoryMax"]) - int(owner["MemoryCurrent"]))
    assert min(home, hard, available) >= 0, (home, hard, available)
    assert props(CADENCE + ".service", ("ActiveState", "Job")) == {"ActiveState": "inactive", "Job": ""}
    assert props(CADENCE + ".timer", ("ActiveState", "InvocationID")) == {
        "ActiveState": "active", "InvocationID": "cc1f707a14444b70a3e0b19c134c044f",
    }
    deadline = int(run("busctl", "get-property", "org.freedesktop.systemd1",
        "/org/freedesktop/systemd1/unit/foundation_2dpublication_2dcadence_2dv222_2etimer",
        "org.freedesktop.systemd1.Timer", "NextElapseUSecMonotonic").split()[1])
    assert deadline / 1_000_000 - time.monotonic() > 70
    return seal(path, {"profile": profile, "fit": census, "support": actors, "cpus": sorted(cpus),
                       "hard_ram_bytes": memory, "margins": {"home": home, "hard_ram": hard, "available_ram": available},
                       "publication_authorized": False, "replay_launch_authorized": False})


def fixture(name, args, properties, admission):
    unit = f"qa-foundation-266-115100605-{name}-v1.service"
    stdout = EVIDENCE / f"{name}.stdout"
    stderr = EVIDENCE / f"{name}.stderr"
    assert not stdout.exists() and not stderr.exists()
    assert props(unit, ("LoadState", "Job")) == {"LoadState": "not-found", "Job": ""}
    command = ["systemd-run", "--quiet", "--wait", "--service-type=exec", "--unit=" + unit,
               "--property=RuntimeMaxSec=40", "--property=StandardOutput=append:" + str(stdout),
               "--property=StandardError=append:" + str(stderr)]
    command += [f"--property={key}={value}" for key, value in properties.items()]
    run(*command, "--", *args, timeout=50)
    value = json.loads(stdout.read_bytes())
    finished = json.loads(run("journalctl", "_PID=1", f"UNIT={unit}", "INVOCATION_ID=" + value["invocation_id"],
        "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448", "-n", "1", "-o", "json", "--no-pager"))
    assert finished["INVOCATION_ID"] == value["invocation_id"]
    assert not (Path("/sys/fs/cgroup/system.slice") / unit).exists()
    assert props(unit, ("ActiveState", "Job")) == {"ActiveState": "inactive", "Job": ""}
    return value | {"admission": admission, "pid1_success_cursor": finished["__CURSOR"]}


def main():
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    assert reference(ROSTER)["sha256"] == ROSTER_SHA
    profile_ref = reference(STATE / "profile.json")
    profile = bound(profile_ref)
    assert (profile["epoch"], profile["first_slot"], profile["last_slot"]) == (266, 115_063_170, 115_100_605)
    node_seal = reference(STATE / "node-deployment/qualification.json")
    node_qualification = bound(node_seal)
    assert node_qualification["schema"] == "foundation-epoch266-115100605-retained-node-seal-v1"
    assert node_qualification["pid1_success_cursor"]
    assert node_qualification["publication_authorized"] is node_qualification["replay_admitted"] is False
    build_path = BUILD / "output/build.json"
    build = node_qualification["build"]
    assert build["path"] == str(build_path) and build_path.resolve() == build_path
    build_bytes = build_path.read_bytes()
    assert hashlib.sha256(build_bytes).hexdigest() == build["sha256"]
    build_input = bound(reference(BUILD / "build-inputs.json"))
    assert json.loads(build_bytes)["revision"] == build_input["revision"]
    assert reference(profile["node"]["path"]) == profile["node"] == node_qualification["node"]
    assert build_input["source_window"] == profile["node_plan_inputs"]["source_window"] == node_qualification["source_window"]
    profile_fixture = STATE / "fixture-profile.json"
    assert reference(profile_fixture)["sha256"] == profile_ref["sha256"]
    assert reference(STATE / "namespace-probe.py")["sha256"] == "d7f35161eb502a1a7f2bb44a651cf7c13404d005a2d86dd6b4c58c52ddc68ef1"
    assert reference(EVIDENCE / "qualify-266-token.py")["sha256"] == "f5cb59e1836a258183e7b626b24eba92a8d7a9dd89cd7e3bc7f5f280dce87ab9"
    guard = reference(EVIDENCE / "static-guard-validation.json")
    scope_plan = profile["node_plan_inputs"] | {
        "schema": "foundation-epoch266-private-window-plan-v1",
        "admission": {"path": str(STATE / "nonexistent-admission.json"), "sha256": "f" * 64},
        "minimum_free_bytes": 3_770_104_987_645,
    }
    assert not Path(scope_plan["admission"]["path"]).exists()
    assert props(profile["unit"], ("LoadState", "ActiveState", "Job")) == {
        "LoadState": "not-found", "ActiveState": "inactive", "Job": "",
    }
    with (BASE / "horizon-seven-publication-controller-v222/cycle.lock").open("rb") as lock:
        mount_census = current_census()
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        mount_fit = fixture_fit(mount_census, profile_ref, EVIDENCE / "mount-fixture-admission.json", set(range(40, 48)), 256 << 30)
        mounted = fixture("namespace", ("/usr/bin/python3", "-IB", str(STATE / "namespace-probe.py"),
                                       str(STATE / "fixture-profile.json")),
                          {key: value for key, value in profile["properties"].items() if key not in ("RuntimeMaxSec", "Type")}, mount_fit)
        mount_ref = seal(EVIDENCE / "mount-preflight.json", mounted)
        fcntl.flock(lock, fcntl.LOCK_UN)
        token_census = current_census()
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        token_fit = fixture_fit(token_census, profile_ref, EVIDENCE / "token-fixture-admission.json", {14}, 128 << 20)
        token = fixture("token", ("/usr/bin/python3", "-IB", str(EVIDENCE / "qualify-266-token.py")),
                        {"AllowedCPUs": "14", "CPUAffinity": "14", "MemoryMax": "128M", "MemorySwapMax": "0"}, token_fit)
        assert (token["missing"], token["stale"], token["matching"]) == (1, 1, 0)
        token_ref = seal(EVIDENCE / "prestart-token-probe.json", {
            "admission": token_fit, "trial": {key: value for key, value in token.items() if key not in ("admission", "pid1_success_cursor")},
            "pid1_success_cursor": token["pid1_success_cursor"], "token_root": str(STATE / "tokens"),
            "prestart_hook": reference(BASE / "horizon230-final-tail-tokens-v1/pre-start.sh"),
            "same_hook_reached_projected_token": True, "missing_token_rejected": True,
            "stale_token_rejected": True, "qualification_only": True,
        })
        inert = seal(STATE / "inert-window-plan.json", scope_plan, mode=0o440, group=1000)
        argv = [profile["node"]["path"], "266", profile["run_root"] + "/ledger", "--verify",
                "--checkpoint-continuation-plan=" + inert["path"],
                "--checkpoint-continuation-plan-sha256=" + inert["sha256"]]
        env = os.environ.copy()
        env.pop("INVOCATION_ID", None)
        errors = []
        for prefix, expected in (([], "epoch 266 requires isolated UID 1000"),
                                 (["/usr/sbin/runuser", "-u", "ubuntu", "--"],
                                  "continuation must run in its persistent systemd service")):
            result = subprocess.run([*prefix, *argv], env=env, capture_output=True, text=True, timeout=15)
            assert result.returncode != 0 and expected in result.stderr, result.stderr
            errors.append(result.stderr)
        scope = seal(EVIDENCE / "scope-preflight.json", {"argv": argv, "plan": inert, "root_error": errors[0],
            "owner_error": errors[1], "outside_systemd_rejected": True, "root_rejected": True, "worker_execution": False})
        assert not (Path(profile["run_root"]) / "output").exists()
        sealed = seal(STATE / "preflight.json", {
            "schema": "foundation-epoch266-retained-115100605-preflight-v1",
            "epoch": 266, "first_slot": 115_063_170, "last_slot": 115_100_605,
            "profile": profile_ref, "mount_preflight": mount_ref, "prestart_token_probe": token_ref,
            "scope_preflight": scope, "static_guard_validation": guard, "node_build": build,
            "node_seal": node_seal,
            "exact_scope_denied_outside_service": True, "worker_execution": False,
            "publication_authorized": False,
            "replay_launch_authorized": False,
        })
    print(json.dumps(sealed))


if __name__ == "__main__":
    main()
