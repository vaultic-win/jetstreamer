"""Qualify, admit, and close the private epoch 231 repair comparison."""

import fcntl
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time
from contextlib import contextmanager

BINDING = Path(__file__).resolve().with_name("epoch231_99919374_repair_overlap_cadence.py")
binding = runpy.run_path(str(BINDING))
BASE, CONTROL, OVERLAP, PREVIOUS, RELEASE = (
    binding[key] for key in ("BASE", "CONTROL", "OVERLAP", "PREVIOUS", "RELEASE")
)
SUPPORT, SUPPORT_SHA, UNIT, checked_release = (
    binding[key] for key in ("SUPPORT", "SUPPORT_SHA", "UNIT", "checked_release")
)

BUILD = BASE / "horizon231-99919374-repair-overlap-roster-build-v2"
SCOPE = BASE / "horizon231-99919374-repair-strict-overlap-preparation-v1/scope.json"
SCOPE_SHA = "443fcded703969ee1d25033ad8214cda356fdb9d394255451e5f72cccac6630c"
SERVICE = "foundation-publication-cadence-v222.service"
TIMER = "foundation-publication-cadence-v222.timer"
CONTROLLER = "qa-227-checkpoint-98201772-controller-v1.service"
OPS = runpy.run_path(str(SUPPORT))
ref, bound, props, run, seal = (OPS[key] for key in ("ref", "bound", "props", "run", "seal"))
assert ref(SUPPORT)["sha256"] == SUPPORT_SHA
OWNER_FIELDS = "Id,ActiveState,InvocationID,MainPID,ControlGroup"


@contextmanager
def cycle_lock():
    with (CONTROL / "cycle.lock").open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def census(roster, flag="--active-census"):
    name = BASE / f"horizon262-foundation-roster-231-repair-overlap-{time.time_ns()}"
    reference = json.loads(run(roster["path"], str(name), flag, timeout=75))
    assert reference == ref(name / "roster.json")
    return reference, bound(reference)


def accepted_status(version):
    directory = Path(f"/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v{version}")
    reference = ref(directory / "native-status/completion.json")
    native = bound(reference)
    published = bound(ref(directory / "completion.json"))
    assert native["fleet"] == published["fleet"] and native["observer"] == published["observer"]
    fleet = bound(native["fleet"], sealed=False)
    assert (fleet["first_epoch"], fleet["last_epoch"], fleet["inventory"]["anomalies"]) == (201, 300, 0)
    return reference


def cadence_snapshot(binding):
    controller = props(SERVICE, "ActiveState,Job,Result,ExecStart,OnSuccess")
    assert controller["ActiveState"] == "inactive" and not controller["Job"]
    assert controller["Result"] == "success" and binding["path"] + " run" in controller["ExecStart"]
    timer = props(TIMER, "ActiveState,InvocationID,Unit,NextElapseUSecMonotonic")
    assert timer["ActiveState"] == "active" and timer["InvocationID"] == OPS["TIMER_IID"]
    raw = run("busctl", "get-property", "org.freedesktop.systemd1",
              "/org/freedesktop/systemd1/unit/foundation_2dpublication_2dcadence_2dv222_2etimer",
              "org.freedesktop.systemd1.Timer", "NextElapseUSecMonotonic")
    assert int(raw.split()[1]) / 1e6 - time.monotonic() > 125
    return controller, timer


def qualify(version):
    observed = accepted_status(version)
    previous = bound(ref(PREVIOUS))
    build = ref(BUILD / "output/build.json")
    built = bound(build)
    assert built["invocation_id"] == bound(ref(BUILD / "launch.json"))["owner"]["InvocationID"]
    _, cursor = OPS["closed"]("qa-foundation-231-99919374-repair-overlap-roster-build-v2.service",
                             built["invocation_id"])
    image = built["roster"]
    assert ref(Path(image["path"])) == image
    cutoff, _ = cadence_snapshot(previous["binding"])
    older, old = census(previous["roster"])
    newer, new = census(image)
    quote, trial = census(image, "--verify231-99919374-repair-overlap-quote")
    assert props(SERVICE, "ActiveState,Job,Result,ExecStart,OnSuccess") == cutoff
    def identity(value):
        return {unit: {key: owner["systemd"][key] for key in
                       ("InvocationID", "MainPID", "ControlGroup", "MemoryMax", "AllowedCPUs")}
                for unit, owner in value["owners"].items()}
    assert identity(old) == identity(new) == identity(trial)
    assert old["periodic_guards"].keys() == new["periodic_guards"].keys() == trial["periodic_guards"].keys()
    for key in ("guard_floor_bytes", "required_hard_memory_bytes", "protected_226_suffix_state"):
        assert old["capacity"][key] == new["capacity"][key], key
    for epoch in old["periodic_guards"]:
        for key in ("timer", "timer_invocation_id", "unit"):
            assert old["periodic_guards"][epoch][key] == new["periodic_guards"][epoch][key], (epoch, key)
    assert old["active_verification_231_launch"] is new["active_verification_231_launch"] is None
    assert trial["capacity"]["fits"] and not trial["admission_issued"]
    scope = ref(SCOPE)
    assert scope["sha256"] == SCOPE_SHA
    assert trial["epoch231_overlap_quote"]["source_qualification"] == scope
    result = seal(BUILD / f"cutoff-v{version}-qualification.json", {
        "schema": "foundation-epoch231-99919374-repair-overlap-roster-shadow-v1",
        "scope": scope, "collector": previous["collector"], "previous_release": ref(PREVIOUS),
        "build": build, "roster": image, "accepted_status": observed, "compiler_exit_cursor": cursor,
        "baseline_census": older, "candidate_census": newer, "prospective_quote": quote,
        "same_cutoff_equivalent": True, "admission_issued": False, "publication_authorized": False,
    })
    print(json.dumps(result), flush=True)


def git(tree, *args):
    return subprocess.check_output(["runuser", "-u", "ubuntu", "--", "/usr/bin/git",
                                    "-C", str(tree), *args], timeout=20)


def install(version, tree):
    proof = ref(BUILD / f"cutoff-v{version}-qualification.json")
    qualified = bound(proof)
    previous = bound(ref(PREVIOUS))
    assert qualified["previous_release"] == ref(PREVIOUS) and qualified["same_cutoff_equivalent"]
    assert not qualified["admission_issued"] and not qualified["publication_authorized"]
    assert accepted_status(version) == qualified["accepted_status"]
    built = bound(qualified["build"])
    recipe = bound(ref(BUILD / "recipe.json"))
    assert built["revision"] == recipe["revision"] and built["roster"] == qualified["roster"]
    branch = git(tree, "rev-parse", "origin/account-updates").decode().strip()
    git(tree, "merge-base", "--is-ancestor", built["revision"], branch)
    for path, expected in recipe["sources"].items():
        assert hashlib.sha256(git(tree, "show", f"{branch}:{path}")).hexdigest() == expected, path
    binding = CONTROL / BINDING.name
    staged = BINDING.read_bytes()
    assert staged == git(tree, "show", f"{branch}:scripts/horizon_foundation_delivery247_20261124/{binding.name}")
    assert not binding.exists() and not RELEASE.exists()
    controller, timer = cadence_snapshot(previous["binding"])
    sampled = bound(qualified["candidate_census"])
    owners = {name: props(name, OWNER_FIELDS) for name in sampled["owners"]}
    guards = {row["timer"]: props(row["timer"], "ActiveState,InvocationID,Unit")
              for row in sampled["periodic_guards"].values()}
    dropins = Path("/etc/systemd/system") / f"{SERVICE}.d"
    dropin = dropins / ("z" * 247 + "-49.conf")
    assert all(path.name < dropin.name for path in dropins.glob("*.conf"))
    RELEASE.parent.mkdir(mode=0o700)
    with binding.open("xb") as file:
        os.fchmod(file.fileno(), 0o400)
        file.write(staged)
        file.flush()
        os.fsync(file.fileno())
    release = seal(RELEASE, {
        "schema": "foundation-epoch231-99919374-repair-overlap-roster-release-v1",
        "previous_release": ref(PREVIOUS), "previous_binding": previous["binding"], "binding": ref(binding),
        "qualification": proof, "scope": qualified["scope"], "roster": qualified["roster"],
        "publication_authorized": False,
    })
    assert runpy.run_path(str(binding))["checked_release"](OPS) == bound(release)
    try:
        with dropin.open("x") as file:
            os.fchmod(file.fileno(), 0o644)
            file.write(f"[Service]\nExecStart=\nExecStart=/usr/bin/python3 -B {binding} run\n")
            file.flush()
            os.fsync(file.fileno())
        run("systemctl", "daemon-reload", timeout=35)
        replaced, unchanged_timer = cadence_snapshot(ref(binding))
        assert set(replaced["OnSuccess"].split()) == set(controller["OnSuccess"].split())
        assert unchanged_timer == timer
        assert guards == {name: props(name, "ActiveState,InvocationID,Unit") for name in guards}
        assert owners == {name: props(name, OWNER_FIELDS) for name in owners}
    except BaseException:
        if dropin.exists():
            dropin.rename(BUILD / f"disabled-overlap-dropin-{time.time_ns()}.conf")
            run("systemctl", "daemon-reload", timeout=35)
        raise
    print(json.dumps(seal(BUILD / "cadence-installed.json", {
        "schema": "foundation-epoch231-99919374-repair-overlap-cadence-install-v1",
        "release": release, "dropin": ref(dropin), "timer": timer,
        "guards": guards, "incumbents": owners, "publication_authorized": False,
    })), flush=True)


def launch_overlap():
    release = checked_release(OPS)
    cutoff = cadence_snapshot(release["binding"])
    requested, roster = census(release["roster"], "--verify231-99919374-repair-overlap-quote")
    with cycle_lock():
        assert cadence_snapshot(release["binding"]) == cutoff
        assert checked_release(OPS) == release
        launched, owner, margins = admit_overlap(release, requested, roster)
    _, live = census(release["roster"])
    assert live["active_verification_231_launch"] == launched
    assert not live["admission_issued"]
    print(json.dumps({"launch": launched, "owner": owner, "margins": margins}), flush=True)


def admit_overlap(release, requested, roster):
    scope = roster["epoch231_overlap_quote"]
    cap = roster["capacity"]
    assert roster["schema"] == scope["roster_schema"] and not roster["admission_issued"]
    assert scope["unit"] == UNIT and scope["positions"] == 38_152
    assert scope["source_qualification"] == release["scope"]
    assert (scope["cpus"], scope["exclusive_cpus"], scope["memory_bytes"], scope["disk_bytes"]) == (
        "0-3", "0-3,64-67", 16 << 30, 128 << 20)
    assert cap["fits"] and cap["protected_226_suffix_state"] == "verified-closed"
    owners = {name: props(name) for name in roster["owners"]}
    assert all(all(row[key] == roster["owners"][name]["systemd"][key] for key in row)
               for name, row in owners.items())
    guards = {}
    for item in roster["periodic_guards"].values():
        assert props(item["timer"], "Unit,ActiveState,InvocationID") == {
            "Unit": item["unit"], "ActiveState": "active", "InvocationID": item["timer_invocation_id"]}
        guards[item["unit"]] = props(item["unit"], "AllowedCPUs")
    related = {line.split()[0] for line in run(
        "systemctl", "list-units", "--type=service", "--state=running,activating",
        "--no-legend", "--plain", "--no-pager").splitlines()
        if line.startswith(("horizon-", "epoch", "foundation-", "qa-", "archive-", "jetstreamer-", "gent-foundation"))}
    support = OPS["supplemental"](related - {CONTROLLER}, owners, guards)
    if CONTROLLER in related - owners.keys():
        state = BASE / "horizon227-checkpoint-98201772-production-v1"
        receipt = ref(state / "controller-launch.json")
        controller = bound(receipt)
        owner = props(CONTROLLER)
        assert controller["fit"] == ref(state / "precontroller-fit.json")
        assert all(owner[key] == value for key, value in controller["owner"].items() if key in owner)
        assert owner["AllowedCPUs"] == "8" and owner["MemoryMax"] == str(512 << 20)
        assert owner["MemorySwapMax"] == "0"
        support[CONTROLLER] = {"owner": owner, "disk_bytes": 64 << 20, "receipt": receipt}
    physical = OPS["cpus"](scope["exclusive_cpus"])
    for entry in support.values():
        assert OPS["cpus"](entry["owner"]["AllowedCPUs"]).isdisjoint(physical)
    extra_ram = sum(int(row["owner"]["MemoryMax"]) for row in support.values())
    extra_disk = sum(row["disk_bytes"] for row in support.values())
    fs = os.statvfs(OVERLAP.parent)
    assert OVERLAP.parent.stat().st_dev == roster["filesystem_device"]
    margins = {
        "home": min(fs.f_bavail * fs.f_frsize, cap["available_disk_bytes"]) - cap["required_disk_bytes"] - extra_disk,
        "hard_ram": cap["host_total_memory_bytes"] - cap["required_hard_memory_bytes"] - extra_ram,
        "live_ram": cap["available_memory_bytes"] - cap["required_remaining_memory_bytes"] - extra_ram,
    }
    assert min(margins.values()) >= 0, margins
    assert props(UNIT, "ActiveState,LoadState,Job") == {"ActiveState": "inactive", "LoadState": "not-found", "Job": ""}
    OVERLAP.mkdir(mode=0o700)
    admission = seal(OVERLAP / "admission.json", {
        "schema": "foundation-epoch231-99919374-repair-overlap-admission-v1",
        "unit": UNIT, "scope": scope, "roster": requested, "release": ref(RELEASE),
        "support": support, "margins": margins, "publication_authorized": False,
    })
    options = ("AllowedCPUs=0-3", "CPUAffinity=0-3", "MemoryMax=16G", "MemorySwapMax=0",
               "TasksMax=64", "RuntimeMaxSec=2400", "LimitFSIZE=8M", "PrivateNetwork=yes",
               "ProtectSystem=strict", "ProtectHome=read-only", "NoNewPrivileges=yes", "UMask=0077",
               "OOMPolicy=kill", "Restart=no", "KillMode=control-group",
               f"StandardOutput=append:{OVERLAP}/compare.log", f"StandardError=append:{OVERLAP}/compare.stderr")
    run("systemd-run", "--quiet", "--service-type=exec", "--unit=" + UNIT,
        *("--property=" + item for item in options), "--", *scope["argv"])
    owner = props(UNIT, OWNER_FIELDS)
    assert owner["ActiveState"] == "active" and int(owner["MainPID"]) > 1
    proc = Path("/proc") / owner["MainPID"]
    start_ticks = int((proc / "stat").read_text().rsplit(")", 1)[1].split()[19])
    launched = seal(OVERLAP / "launch.json", {
        "schema": "foundation-epoch231-99919374-repair-overlap-launch-v1",
        "admission": admission, "owner": owner, "process_start_ticks": start_ticks,
        "publication_authorized": False,
    })
    return launched, owner, margins


def finish():
    launched = ref(OVERLAP / "launch.json")
    launch = bound(launched)
    admission = bound(launch["admission"])
    invocation = launch["owner"]["InvocationID"]
    current = props(UNIT, "ActiveState,ControlGroup,ExecMainStatus,InvocationID,MainPID,Result,Job")
    if current["ActiveState"] == "failed":
        assert current["InvocationID"] == invocation and current["MainPID"] == "0"
        assert not current["ControlGroup"] and not current["Job"]
        raw = run("journalctl", "-b", "--no-pager", "-n", "1", "-o", "json", "_PID=1",
                  f"UNIT={UNIT}", f"INVOCATION_ID={invocation}",
                  "MESSAGE_ID=be02cf6855d2428ba40df7e9d022f03d", timeout=15)
        event = json.loads(raw)
        assert event["UNIT"] == UNIT and event["INVOCATION_ID"] == invocation
        print(json.dumps(seal(OVERLAP / "failed-closure.json", {
            "schema": "foundation-epoch231-99919374-repair-overlap-failure-v1",
            "launch": launched, "manager": current, "pid1_failure_cursor": event["__CURSOR"],
            "stdout": ref(OVERLAP / "compare.log"), "stderr": ref(OVERLAP / "compare.stderr"),
            "strict_overlap_accepted": False, "publication_authorized": False,
        })), flush=True)
        raise SystemExit(4)
    manager, cursor = OPS["closed"](UNIT, invocation)
    parsed = json.loads((OVERLAP / "compare.log").read_bytes())
    scope = admission["scope"]
    assert parsed["schema"] == "foundation-epoch231-99919374-private-overlap-v1"
    assert parsed["successor"] == scope["terminal"] and parsed["successor_verification"] == scope["verification"]
    assert parsed["predecessor_verification"] == scope["predecessor_verification"]
    assert parsed["successor_archive"] == bound(scope["terminal"])["private_output"]["archive"]
    assert parsed["successor_invocation"] == bound(scope["terminal"])["invocation_id"]
    assert (parsed["first"], parsed["last"], parsed["positions"]) == (99_873_491, 99_911_642, 38_152)
    assert len(parsed["normalized_sha256"]) == 64 and not parsed["publication_authorized"]
    result = seal(OVERLAP / "result.json", parsed)
    print(json.dumps(seal(OVERLAP / "completion.json", {
        "schema": "foundation-epoch231-99919374-repair-strict-overlap-completion-v1",
        "launch": launched, "result": result, "manager": manager, "pid1_success_cursor": cursor,
        "strict_overlap_accepted": True, "publication_authorized": False,
    })), flush=True)


if __name__ == "__main__":
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    match sys.argv[1:]:
        case ["qualify", version] if version.isdigit():
            qualify(version)
        case ["install", version, tree] if version.isdigit():
            with cycle_lock():
                install(version, Path(tree))
        case ["launch"]:
            launch_overlap()
        case ["finish"]:
            with cycle_lock():
                finish()
        case _:
            raise SystemExit("expected qualify, install, launch, or finish")
