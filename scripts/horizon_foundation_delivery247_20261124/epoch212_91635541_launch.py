"""Admit the private Foundation epoch 212 replay through slot 91,635,541."""

import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import time

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
RETRY = sys.argv[1:] == ["--four-cpu-retry"]
VERSION = "v2" if RETRY else "v1"
STATE = BASE / f"horizon212-hourly-91635541-runtime-{VERSION}"
CORRECTION = STATE / "launcher-correction-v1/binding.json"

sys.path.insert(0, str(CONTROL))
sys.path.append(str(STATE))

from epoch230_checkpoint_continuation_launch import activate_guarded, git, inventory, SOURCE
from epoch288_shrink_debt_comparison import load_existing

ROOT = Path(f"/home/ubuntu/.jetstreamer-private/qualification-212-hourly-91635541-{VERSION}")
UNIT = f"horizon-qualify-212-hourly-91635541-{VERSION}.service"
GUARD = f"horizon-212-hourly-91635541-protective-{VERSION}.service"
TIMER = GUARD.removesuffix(".service") + ".timer"
WATCHER = f"epoch212-hourly-91635541-terminal-{VERSION}.service"
TOKENS = STATE / "tokens"
CADENCE = "foundation-publication-cadence-v222.service"
KIND = "epoch212-private-retained-hourly-overlap"
FIRST, RECORDED, LAST = 91_583_513, 91_584_000, 91_635_541
CPUS = {40, 41, 42, 43}
EXCLUSIVE = CPUS | {44, 45, *range(104, 110)}
DISK = (104 << 30) + (256 << 20)
MEMORY = 134 << 30
OWNER_FIELDS = ["Id", "ActiveState", "InvocationID", "MainPID", "ControlGroup", "AllowedCPUs",
                "MemoryMax", "MemorySwapMax"]
SUPPORT = {
    "epoch266-window-115114663-retained-terminal-v1.service": (
        BASE / "horizon266-window-115063170-115114663-retained-runtime-v1/terminal-watcher-live.json",
        "owner", 64 << 20,
    ),
    "epoch230-retained-99633916-disk-terminal-v1.service": (
        BASE / "horizon230-99633916-disk-production-v1/terminal-watcher.json",
        "watcher", 128 << 20,
    ),
    "qa-229-hourly-98977566-disk-trace-controller-v1.service": (
        BASE / "horizon229-98977566-trace-fleet-v1/controller-launch.json",
        "owner", 128 << 20,
    ),
}
PREFIXES = ("qa-", "epoch", "horizon-", "foundation-", "archive-", "jetstreamer-", "checkpoint-foundation-", "gent-foundation")


def current_fit(kit, roster, preflight, *, held=False):
    ops = kit.ops
    parse = kit.measure.source.helper.cpus
    fit = roster["capacity"]
    quote = roster["focused_212_quote"]
    assert roster["schema"] == f"foundation-epoch212-91635541-hourly-replay-roster-binding-{VERSION}"
    assert roster["admission_issued"] is roster["candidate_held"] is False
    assert 0 <= time.time() - roster["recorded_unix_seconds"] <= 120
    assert fit["fits"] and fit["protected_226_suffix_state"] == "verified-closed"
    assert fit["inherited_non_guard_disk_bytes"] == 0
    assert fit["candidate_disk_bytes"] == DISK and fit["candidate_total_memory_bytes"] == MEMORY
    assert quote["preflight"] == preflight and quote["exclusive_online_cpus"] == sorted(EXCLUSIVE)
    assert quote["candidate_cpus"] == sorted(CPUS) and parse(fit["cpus"]) == CPUS
    assert (quote["guard_cpu"], quote["control_cpu"]) == (44, 45)
    assert (quote["first_slot"], quote["first_recorded_slot"], quote["last_slot"]) == (FIRST, RECORDED, LAST)
    assert quote["minimum_free_bytes"] >= max(1, fit["live_guard_floor_bytes"])

    for cpu in CPUS | {44, 45}:
        siblings = Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list")
        assert parse(siblings.read_text().replace(",", " ")) == {cpu, cpu + 64}
    pending = fit["required_remaining_memory_bytes"]
    for name, row in roster["owners"].items():
        live = ops.props(name, [*OWNER_FIELDS, "MemoryCurrent"])
        assert all(live[key] == row["systemd"][key] for key in OWNER_FIELDS), name
        assert parse(live["AllowedCPUs"]).isdisjoint(EXCLUSIVE), name
        pending += max(0, row["memory_current_bytes"] - int(live["MemoryCurrent"]))
    guards = set()
    for guard in roster["periodic_guards"].values():
        name = guard["unit"]
        guards.add(name)
        assert ops.props(guard["timer"], ["ActiveState", "InvocationID", "Unit"]) == {
            "ActiveState": "active", "InvocationID": guard["timer_invocation_id"], "Unit": name,
        }
        assert parse(ops.props(name, ["AllowedCPUs"])["AllowedCPUs"]).isdisjoint(EXCLUSIVE), name
    listing = subprocess.check_output(["systemctl", "list-units", "--type=service",
        "--state=running,activating", "--no-legend", "--plain", "--no-pager"], text=True, timeout=12)
    active = {line.split()[0] for line in listing.splitlines() if line.startswith(PREFIXES)}
    legacy_guards = active & {"horizon-import-239-protective-20261117-v3.service",
                             "horizon-import-244-protective-20261117-v2.service"}
    for name in legacy_guards:
        cpus = ops.props(name, ["AllowedCPUs"])["AllowedCPUs"]
        assert cpus and parse(cpus).isdisjoint(EXCLUSIVE), name
    accepted = set(roster["owners"])
    assert accepted <= active and (UNIT in active) == held
    other = active - accepted - guards - legacy_guards
    if held:
        other -= {UNIT, GUARD}
    assert other <= SUPPORT.keys(), sorted(other)
    additional_disk = additional_memory = 0
    support = {}
    for name in sorted(other):
        path, field, disk = SUPPORT[name]
        proof = ops.bound(ops.ref(path))
        owner = proof[field]
        assert proof["publication_authorized"] is False
        live = ops.props(name, [*owner.keys(), "MemoryMax", "MemorySwapMax", "AllowedCPUs"])
        assert all(live[key] == value for key, value in owner.items()), name
        assert live["MemorySwapMax"] == "0" and parse(live["AllowedCPUs"]).isdisjoint(EXCLUSIVE), name
        additional_disk += disk
        additional_memory += int(live["MemoryMax"])
        support[name] = live
    if not held:
        for task in Path("/proc").glob("[0-9]*/task/[0-9]*"):
            try:
                mask = os.sched_getaffinity(int(task.name))
                assert len(mask) == os.cpu_count() or mask.isdisjoint(EXCLUSIVE) or not (task / "cmdline").read_bytes(), task
            except (FileNotFoundError, ProcessLookupError):
                continue
    fs = os.statvfs(ROOT)
    assert ROOT.stat().st_dev == roster["filesystem_device"]
    available = min(fs.f_bavail * fs.f_frsize, fit["available_disk_bytes"])
    mem = next(int(line.split()[1]) << 10 for line in Path("/proc/meminfo").read_text().splitlines()
               if line.startswith("MemAvailable:"))
    margins = {
        "disk_margin_bytes": available - fit["required_disk_bytes"] - additional_disk,
        "hard_memory_margin_bytes": fit["host_total_memory_bytes"] - fit["required_hard_memory_bytes"] - additional_memory,
        "live_memory_margin_bytes": min(mem, fit["available_memory_bytes"]) - pending - additional_memory,
    }
    assert min(margins.values()) >= 0, margins
    return {"support": support, "available_disk_bytes": available,
            "additional_support_disk_bytes": additional_disk, "available_memory_bytes": mem, **margins}


def check_views(profile, *, mount_root=None):
    for row in profile["readonly_bindings"]:
        source = Path(row["source"])
        target = Path(row["target"])
        assert source.resolve() == source and target.resolve() == target and target.is_relative_to(ROOT)
        if mount_root is None:
            if not row["name"].startswith(("slot-index-", "cid-index-")):
                assert target.lstat().st_size == 0 and target.lstat().st_uid == 0
            else:
                assert not target.exists() and target.parent.is_dir()
            viewed = source
        else:
            viewed = mount_root / target.relative_to("/")
            assert os.statvfs(viewed).f_flag & os.ST_RDONLY
        stat = viewed.stat()
        assert (stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns) == tuple(
            row[key] for key in ("device", "inode", "bytes", "mtime_ns", "ctime_ns"))


def launch(kit, release, quote_ref, remote):
    ops = kit.ops
    for unit in (UNIT, GUARD, TIMER, WATCHER):
        assert ops.props(unit, ["ActiveState", "Job"]) == {"ActiveState": "inactive", "Job": ""}
    assert not (STATE / "admission.json").exists() and not (STATE / "cadence-registration.json").exists()
    assert not list((STATE / "guard-receipts").iterdir()) and {p.name for p in TOKENS.iterdir()} == {"qualification"}
    profile_ref = release["profile"]
    preflight_ref = release["preflight"]
    profile = ops.bound(profile_ref)
    preflight = ops.bound(preflight_ref)
    assert preflight["profile"] == profile_ref and preflight["worker_execution"] is False
    prior = ops.bound(preflight["predecessor_terminal"])
    previous = ops.bound(preflight["predecessor_full_poh"])
    witness = ops.bound(preflight["boundary_witness"])
    assert (prior["state"], prior["last_slot"], prior["producer_drained"], prior["guard_drained"]) == (
        "checkpoint-verified", 91_628_579, True, True)
    assert witness["boundary_account_history_verified"] is True and witness["strict_overlap_accepted"] is False
    assert previous["archive"] == prior["private_output"]["archive"] and previous["full_poh_verified"]
    assert profile["guarded_whole_tree_cap_bytes"] == 104 << 30
    token_proof = ops.bound(preflight["token_access"])
    assert token_proof["same_hook_reached_projected_token"] and token_proof["cgroup_drained"]
    assert token_proof["worker_execution"] is False and token_proof["matching"] == 0
    assert token_proof["missing"] == token_proof["stale"] == 1
    hook = ops.checked_image(token_proof["hook"])
    assert ops.ref(Path(token_proof["tested_token"]["path"])) == token_proof["tested_token"]
    node, worker, guard = (ops.checked_image(profile[name]) for name in ("node", "worker", "guard"))
    monitor = ops.checked_image(release["collector"])
    argv = profile["argv"]
    assert argv[:4] == [node, "212", str(ROOT / "output"), "--verify"]
    assert profile["environment"]["JETSTREAMER_HISTORICAL_WORKER_V1_6_16"] == worker
    assert profile["environment"]["JETSTREAMER_HISTORICAL_POH_THREADS"] == ("4" if RETRY else "8")
    if RETRY:
        qualification = ops.bound(profile["retry_worker_qualification"])
        assert qualification["logical_cpus"] == 4 and qualification["cgroup_drained"]
        assert qualification["corrected_setting_reached_snapshot_gate"]
        failure = ops.bound(profile["previous_failed_invocation"])
        assert failure["producer_drained"] and failure["guard_drained"]
        assert failure["first_protected_progress"] is False
    assert profile["range"] == [FIRST, LAST] and "--qualification-end-slot=91635541" in argv
    assert profile["properties"]["RuntimeMaxSec"] == "43200s"
    assert remote["epoch"] == 212 and remote["state"] == "missing"
    check_views(profile)
    roster = ops.bound(quote_ref)
    measured = current_fit(kit, roster, preflight_ref)
    floor = roster["focused_212_quote"]["minimum_free_bytes"] + measured["additional_support_disk_bytes"]
    admission = ops.funds.put(STATE / "admission.json", {
        "epoch": 212, "schema": "foundation-epoch212-focused-admission-v1", "profile": profile_ref,
        "preflight": preflight_ref, "roster": quote_ref, "bootstrap_custody": profile["source"],
        "first_slot": FIRST, "first_recorded_slot": RECORDED, "last_slot": LAST,
        "minimum_free_bytes": floor,
        "fit": measured, "inventory": remote, "admitted": True, "publication_authorized": False,
    })
    template = ops.bound(profile["static_guard_plan"]) | {"minimum_free_bytes": floor}
    assert template["unit"] == UNIT and template["worker_root"] == str(ROOT)
    options = {**profile["properties"], "ReadOnlyPaths": str(TOKENS), "Delegate": "no", "OOMPolicy": "kill",
               "UnsetEnvironment": "HORIZON_S3_ENDPOINT HORIZON_ACCESS_KEY_ID HORIZON_SECRET_ACCESS_KEY HORIZON_TOKEN HORIZON_PUBLIC_BASE_URL"}
    prop_args = [f"--property={key}={value}" for key, value in options.items()]
    prop_args.extend(f"--setenv={key}={value}" for key, value in profile["environment"].items())
    observed = {}

    def confirm(owner, plan, sample, timer, next_tick):
        assert sample["producer_invocation_id"] == owner["InvocationID"] and not sample["trip_reason"]
        assert timer["ActiveState"] == "active" and time.monotonic_ns() // 1000 < next_tick
        assert ops.props(GUARD, ["AllowedCPUs", "MemoryMax"]) == {"AllowedCPUs": "44", "MemoryMax": str(1 << 30)}
        check_views(profile, mount_root=Path("/proc") / owner["ControlPID"] / "root")
        live_fit = current_fit(kit, roster, preflight_ref, held=True)
        assert live_fit["support"] == measured["support"]
        observed["release"] = ops.funds.put(STATE / "guard-release-fit.json", {
            "schema": "foundation-epoch212-hourly-guard-release-fit-v1", "invocation_id": owner["InvocationID"],
            "roster": quote_ref, "guard_plan": plan, "fit": live_fit,
            "publication_authorized": False,
        })

    def capture(owner):
        observed["iid"] = owner["InvocationID"]

    try:
        owner, guard_plan, token, active_guard = activate_guarded(
            kit, 212, STATE, TOKENS, UNIT, GUARD, profile["guard"], template, admission, prop_args,
            f"ExecStartPre=/usr/bin/bash {hook} 60 {TOKENS}", argv, on_held=capture,
            before_release=confirm, guard_cpuset="44", active_timeout=180,
            active_sample=lambda sample: len(sample["workers"]) == 1)
        registration = ops.funds.put(STATE / "cadence-registration.json", {
            "schema": "jetstreamer-historical-performance-launch-receipt-v1", "kind": KIND,
            "epoch": 212, "unit": UNIT, "run_root": str(ROOT), "invocation_id": owner["invocation_id"],
            "main_pid": owner["main_pid"], "node_path": node, "worker": profile["worker"],
            "bootstrap_custody": profile["source"], "profile": profile_ref, "admission": admission,
            "guard_plan": guard_plan, "active_guard": active_guard, "launch_token": token,
            "guard_release_fit": observed["release"], "evidence": {"units": [owner]}, "launched": True,
            "canonical_epoch_publication_authorized": False, "remote_mutations": False, "r2_mutations": False,
        })
        subprocess.run(["systemd-run", "--quiet", "--service-type=exec", f"--unit={WATCHER}",
            "--property=AllowedCPUs=45", "--property=MemoryMax=1G", "--property=MemorySwapMax=0",
            "--property=RuntimeMaxSec=46800s", "--property=TasksMax=64", "--property=LimitCORE=0",
            "--property=UMask=0077", "--property=ProtectSystem=strict", "--property=ProtectHome=read-only",
            "--property=PrivateNetwork=yes", "--property=NoNewPrivileges=yes", f"--property=ReadWritePaths={STATE}",
            "--", monitor, ("monitor-hourly212-91635541-retry-terminal" if RETRY else "monitor-hourly212-91635541-terminal"),
            registration["sha256"]], check=True, timeout=15)
        watcher = ops.props(WATCHER, ["ActiveState", "InvocationID", "MainPID", "AllowedCPUs", "MemoryMax", "MemorySwapMax"])
        assert (watcher["AllowedCPUs"], watcher["MemoryMax"], watcher["MemorySwapMax"]) == ("45", str(1 << 30), "0")
        assert watcher["ActiveState"] == "active" and int(watcher["MainPID"]) > 0
        ops.funds.put(STATE / "terminal-watcher.json", {
            "schema": "foundation-epoch212-hourly-terminal-watcher-v1", "unit": WATCHER,
            "registration": registration, "artifact": release["collector"],
            "watcher": watcher, "publication_authorized": False,
        })
        return registration
    except BaseException as error:
        iid = observed.get("iid")
        current = ops.props(UNIT, ["InvocationID", "ActiveState", "ControlGroup"])
        if iid and current["InvocationID"] == iid and current["ActiveState"] in ("active", "activating"):
            subprocess.run(["systemctl", "stop", UNIT], check=True, timeout=45)
        ops.funds.put(STATE / "launch-failure.json", {
            "unit": UNIT, "producer_invocation": iid, "observed_producer": current,
            "reason": repr(error), "publication_authorized": False,
        })
        raise


def main():
    assert __debug__ and os.geteuid() == 0 and (RETRY or len(sys.argv) == 1)
    if RETRY:
        import epoch212_91635541_retry_cadence as cadence
    else:
        import epoch212_91635541_cadence as cadence

    os.umask(0o077)
    sys.path.append(str(BASE / "horizon249-delivery-v214-tools"))
    kit = load_existing()
    ops = kit.ops
    assert os.environ["CODEX_THREAD_ID"] == kit.replay.THREAD
    release = cadence.checked_release()
    launcher = ops.ref(Path(__file__))
    if RETRY:
        assert launcher == release["launcher"]
    else:
        correction = ops.bound(ops.ref(CORRECTION))
        assert correction["schema"] == "foundation-epoch212-91635541-launcher-correction-v1"
        assert correction["release"] == ops.ref(cadence.RELEASE)
        assert correction["previous_launcher"] == release["launcher"]
        assert correction["launcher"] == launcher
        assert correction["publication_authorized"] is False
    remote = git("rev-parse", "origin/account-updates").decode().strip()
    for file in (Path(__file__), Path(activate_guarded.__code__.co_filename),
                 Path(load_existing.__code__.co_filename), Path(cadence.__file__)):
        assert file.read_bytes() == git("show", f"{remote}:{SOURCE / file.name}")
    with kit.partition.take():
        row = inventory(kit, epoch=212, unit=f"foundation-212-hourly-91635541-inventory-{VERSION}")
        roster = ops.checked_image(release["roster"])
        quotedir = BASE / f"horizon262-foundation-roster-212-91635541-admission-{time.time_ns()}"
        flag = "--hourly212-91635541-four-cpu-retry-quote" if RETRY else "--hourly212-91635541-quote"
        subprocess.run([roster, str(quotedir), flag], check=True, timeout=65)
        quote = ops.ref(quotedir / "roster.json")
        with (CONTROL / "cycle.lock").open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            props = ops.props(CADENCE, ["ActiveState", "Job", "ExecStart"])
            assert (props["ActiveState"], props["Job"]) == ("inactive", "")
            assert f"argv[]=/usr/bin/python3 -B {release['binding']['path']} run ;" in props["ExecStart"]
            cutoff = subprocess.check_output([
                "busctl", "get-property", "org.freedesktop.systemd1",
                "/org/freedesktop/systemd1/unit/foundation_2dpublication_2dcadence_2dv222_2etimer",
                "org.freedesktop.systemd1.Timer", "NextElapseUSecMonotonic",
            ], text=True, timeout=5)
            assert int(cutoff.split()[1]) / 1_000_000 - time.monotonic() > 290
            print(json.dumps(launch(kit, release, quote, row)))


if __name__ == "__main__":
    main()
