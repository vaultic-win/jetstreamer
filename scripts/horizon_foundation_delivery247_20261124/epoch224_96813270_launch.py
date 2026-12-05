"""Admit the private Foundation epoch 224 replay through slot 96,813,270 with a verified scratch inode limit."""

import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from epoch230_checkpoint_continuation_launch import activate_guarded, git, inventory, SOURCE
from epoch288_shrink_debt_comparison import load_existing

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
sys.path.insert(0, str(CONTROL))

STATE = BASE / "horizon224-hourly-96804790-runtime-v2"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-224-hourly-96813270-v1")
UNIT = "horizon-qualify-224-hourly-96813270-v1.service"
GUARD = "horizon-224-hourly-96804790-protective-v2.service"
TIMER = GUARD.removesuffix(".service") + ".timer"
WATCHER = "epoch224-hourly-96804790-terminal-v2.service"
TOKENS = STATE / "tokens"
CADENCE = "foundation-publication-cadence-v222.service"
KIND = "epoch224-private-retained-hourly-overlap"
FIRST, RECORDED, LAST = 96_767_523, 96_768_000, 96_813_270
CPUS = set(range(56, 64))
EXCLUSIVE = CPUS | {16, 17, 80, 81, *range(120, 128)}
DISK = (16 << 30) + (256 << 20)
MEMORY = 230 << 30
OWNER_FIELDS = ["ActiveState", "InvocationID", "MainPID", "ControlGroup", "AllowedCPUs",
                "MemoryMax", "MemorySwapMax"]
SUPPORT_RECEIPTS = {
    "epoch212-hourly-91614338-terminal-v1.service": (
        BASE / "horizon212-hourly-91614338-runtime-v1/terminal-watcher.json", "watcher",
    ),
    "epoch231-99896114-retained-terminal-v1.service": (
        BASE / "horizon231-99896114-retained-runtime-v1/terminal-watcher.json", "watcher",
    ),
    "epoch266-window-115087500-retained-terminal-v1.service": (
        BASE / "horizon266-window-115063170-115087500-retained-runtime-v1/terminal-watcher-live.json", "watcher",
    ),
}
SUPPORT_CONTROLLER = "qa-227-checkpoint-98170549-controller-v1.service"
SUPPORTED_CONTROLLER_INVOCATION = "68828836ea5c423e900be176dee4d947"
PRIOR_UNIT = "horizon-qualify-224-hourly-96804790-v2.service"
PRIOR_WATCHER = "epoch224-hourly-96804790-terminal-v2.service"
PRIOR_VERIFIER = "qa-foundation-224-96804790-private-verification-v1.service"


def current_fit(kit, roster, preflight, *, held=False):
    ops = kit.ops
    assert roster["schema"] == "foundation-epoch224-96813270-hourly-replay-roster-binding-v1"
    assert roster["admission_issued"] is roster["candidate_held"] is False
    assert 0 <= time.time() - roster["recorded_unix_seconds"] <= 90
    fit = roster["capacity"]
    quote = roster["focused_224_quote"]
    assert fit["fits"] and fit["protected_226_suffix_state"] == "verified-closed"
    assert fit["guard_floor_bytes"] == 3_770_104_987_645
    assert fit["candidate_disk_bytes"] == DISK and fit["candidate_total_memory_bytes"] == MEMORY
    assert quote["preflight"] == preflight
    assert quote["exclusive_online_cpus"] == sorted(EXCLUSIVE)
    assert (quote["guard_cpu"], quote["control_cpu"]) == (16, 17)
    assert (quote["first_slot"], quote["first_recorded_slot"], quote["last_slot"]) == (FIRST, RECORDED, LAST)
    parse = kit.measure.source.helper.cpus
    for cpu in CPUS | {16, 17}:
        siblings = Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list")
        assert parse(siblings.read_text().replace(",", " ")) == {cpu, cpu + 64}
    assert quote["candidate_cpus"] == sorted(CPUS) and parse(fit["cpus"]) == CPUS
    sample_fields = [*OWNER_FIELDS, "MemoryCurrent"]
    remaining = fit["required_remaining_memory_bytes"]
    for name, row in roster["owners"].items():
        current = ops.props(name, sample_fields)
        assert all(current[key] == row["systemd"][key] for key in OWNER_FIELDS), name
        assert parse(current["AllowedCPUs"]).isdisjoint(EXCLUSIVE), name
        remaining += max(0, row["memory_current_bytes"] - int(current["MemoryCurrent"]))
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
    live = {line.split()[0] for line in listing.splitlines()
            if line.startswith(("horizon-", "epoch", "foundation-", "qa-", "archive-", "jetstreamer-", "gent-foundation"))}
    legacy_guards = {"horizon-import-239-protective-20261117-v3.service",
                     "horizon-import-244-protective-20261117-v2.service"}
    for name in live & legacy_guards:
        cpu_set = ops.props(name, ["AllowedCPUs"])["AllowedCPUs"]
        assert cpu_set and parse(cpu_set).isdisjoint(EXCLUSIVE), name
    if held:
        assert UNIT in live
        guards.update((UNIT, GUARD))
    other = live - roster["owners"].keys() - guards - legacy_guards
    support = {SUPPORT_CONTROLLER: SUPPORTED_CONTROLLER_INVOCATION}
    for name in other & SUPPORT_RECEIPTS.keys():
        path, field = SUPPORT_RECEIPTS[name]
        report = ops.bound(ops.ref(path))
        assert report.get("unit", report[field].get("Id")) == name
        assert report["publication_authorized"] is False
        support[name] = report[field]["InvocationID"]
    assert other <= support.keys() and roster["owners"].keys() <= live, other
    booked_support = {}
    for name in sorted(other):
        sys_state = ops.props(name, sample_fields)
        assert sys_state["InvocationID"] == support[name] and sys_state["MemorySwapMax"] == "0", name
        assert sys_state["AllowedCPUs"] and parse(sys_state["AllowedCPUs"]).isdisjoint(EXCLUSIVE), name
        booked_support[name] = sys_state
    hard = fit["required_hard_memory_bytes"] + sum(int(s["MemoryMax"]) for s in booked_support.values())
    remaining += sum(max(0, int(s["MemoryMax"]) - int(s["MemoryCurrent"])) for s in booked_support.values())
    fs = os.statvfs(ROOT)
    assert ROOT.stat().st_dev == roster["filesystem_device"]
    disk = min(fs.f_bavail * fs.f_frsize, fit["available_disk_bytes"])
    mem = next(int(line.split()[1]) << 10 for line in Path("/proc/meminfo").read_text().splitlines()
               if line.startswith("MemAvailable:"))
    available = min(mem, fit["available_memory_bytes"])
    extra_disk = (64 << 20) * len(booked_support)
    assert disk >= fit["required_disk_bytes"] + extra_disk
    assert hard <= fit["host_total_memory_bytes"] and available >= remaining
    return {"support": booked_support, "available_disk_bytes": disk,
            "disk_margin_bytes": disk - fit["required_disk_bytes"] - extra_disk,
            "available_memory_bytes": available, "required_remaining_memory_bytes": remaining,
            "hard_memory_margin_bytes": fit["host_total_memory_bytes"] - hard}


def check_views(profile, *, mount_root=None):
    for row in profile["readonly_bindings"]:
        source = Path(row["source"])
        target = Path(row["target"])
        assert source.resolve() == source and target.resolve() == target and target.is_relative_to(ROOT)
        if mount_root is None:
            assert target.lstat().st_size == 0 and target.lstat().st_uid == 0
            viewed = source
        else:
            viewed = mount_root / target.relative_to("/")
            assert os.statvfs(viewed).f_flag & os.ST_RDONLY
        s = viewed.stat()
        assert (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns) == tuple(
            row[key] for key in ("device", "inode", "bytes", "mtime_ns", "ctime_ns"))


def launch(kit, release, quote_ref, remote):
    ops = kit.ops
    for unit in (UNIT, GUARD, TIMER, WATCHER):
        assert ops.props(unit, ["ActiveState", "Job"]) == {"ActiveState": "inactive", "Job": ""}
    assert not (STATE / "admission.json").exists() and not (STATE / "cadence-registration.json").exists()
    assert not list((STATE / "guard-receipts").iterdir()) and {p.name for p in TOKENS.iterdir()} == {"qualification"}
    profile_ref, preflight_ref = release["profile"], release["preflight"]
    profile, preflight = ops.bound(profile_ref), ops.bound(preflight_ref)
    previous = ops.bound(profile["previous_terminal"])
    verification = ops.bound(profile["previous_verification"])
    assert previous["unit"] == PRIOR_UNIT and previous["failure"] is None
    assert previous["producer_drained"] and previous["guard_drained"]
    assert previous["private_output"]["terminal_checkpoint"]["slot"] == 96_804_790
    assert verification["terminal"] == profile["previous_terminal"]
    assert verification["verified"] and verification["full_poh_verified"]
    assert (verification["positions"], verification["blocks"]) == (36_791, 35_343)
    for name in (PRIOR_UNIT, PRIOR_WATCHER, PRIOR_VERIFIER,
                 "horizon-224-hourly-96804790-protective-v2.service"):
        manager = ops.props(name, ["ActiveState", "Job", "MainPID", "ControlGroup"])
        assert manager["ActiveState"] in {"failed", "inactive"}
        assert not manager["Job"] and manager["MainPID"] == "0" and not manager["ControlGroup"]
        assert not (Path("/sys/fs/cgroup/system.slice") / name).exists()
    assert ops.props("horizon-224-hourly-96804790-protective-v2.timer", ["ActiveState", "Job"]) == {
        "ActiveState": "inactive", "Job": "",
    }
    assert preflight["profile"] == profile_ref and preflight["worker_execution"] is False
    token_proof = ops.bound(preflight["token_access"])
    assert token_proof["same_hook_reached_projected_token"] is True
    hook = ops.checked_image(token_proof["hook"])
    assert ops.ref(TOKENS / "qualification/guard-admission.json") == token_proof["qualification_token"]
    node, worker, guard = (ops.checked_image({key: profile[name][key] for key in ("path", "sha256")}) for name in ("node", "worker", "guard"))
    monitor = ops.checked_image(release["terminal_collector"])
    argv = profile["argv"]
    assert argv[:4] == [node, "224", str(ROOT / "output"), "--verify"]
    assert profile["environment"]["JETSTREAMER_HISTORICAL_WORKER_V1_6_25"] == worker
    assert (profile["first_slot"], profile["first_recorded_slot"], profile["last_slot"]) == (FIRST, RECORDED, LAST) and "--qualification-end-slot=96813270" in argv
    assert remote["epoch"] == 224 and remote["state"] == "missing"
    check_views(profile)
    roster = ops.bound(quote_ref)
    measured = current_fit(kit, roster, preflight_ref)
    admission = ops.funds.put(STATE / "admission.json", {
        "epoch": 224, "schema": "foundation-epoch224-focused-admission-v1", "profile": profile_ref,
        "preflight": preflight_ref, "roster": quote_ref, "bootstrap_custody": profile["bootstrap_custody"],
        "first_slot": FIRST, "first_recorded_slot": RECORDED, "last_slot": LAST,
        "minimum_free_bytes": roster["capacity"]["guard_floor_bytes"],
        "fit": measured, "inventory": remote, "admitted": True, "publication_authorized": False,
    })
    template = ops.bound(profile["static_guard_plan"])
    assert template["unit"] == UNIT and template["worker_root"] == str(ROOT)
    options = {**profile["properties"], "ReadOnlyPaths": str(TOKENS), "Delegate": "no", "OOMPolicy": "kill",
               "UnsetEnvironment": "HORIZON_S3_ENDPOINT HORIZON_ACCESS_KEY_ID HORIZON_SECRET_ACCESS_KEY HORIZON_TOKEN HORIZON_PUBLIC_BASE_URL"}
    prop_args = [f"--property={key}={value}" for key, value in options.items()]
    prop_args.extend(f"--setenv={key}={value}" for key, value in profile["environment"].items())
    observed = {}

    def confirm(owner, plan, sample, timer, next_tick):
        assert sample["producer_invocation_id"] == owner["InvocationID"] and not sample["trip_reason"]
        assert timer["ActiveState"] == "active" and time.monotonic_ns() // 1000 < next_tick
        assert ops.props(GUARD, ["AllowedCPUs", "MemoryMax"]) == {"AllowedCPUs": "16", "MemoryMax": str(1 << 30)}
        process = Path("/proc") / owner["ControlPID"]
        check_views(profile, mount_root=process / "root")
        scratch = ROOT / "scratch"
        mount, = (line.split(" - ", 1)[1].split()
                  for line in (process / "mountinfo").read_text().splitlines()
                  if line.split()[4] == str(scratch))
        assert mount[0] == "tmpfs" and "noswap" in mount[2].split(",")
        space = os.statvfs(process / "root" / scratch.relative_to("/"))
        assert space.f_frsize * space.f_blocks == profile["scratch_tmpfs_bytes"] == 96 << 30
        assert space.f_files == profile["scratch_tmpfs_inodes"] == 2_000_000
        assert space.f_ffree > 1_900_000
        observed["release"] = ops.funds.put(STATE / "guard-release-fit.json", {
            "scratch_tmpfs_inodes": space.f_files, "scratch_tmpfs_free_inodes": space.f_ffree,
            "schema": "foundation-epoch224-hourly-guard-release-fit-v1", "invocation_id": owner["InvocationID"],
            "roster": quote_ref, "guard_plan": plan, "fit": current_fit(kit, roster, preflight_ref, held=True),
            "publication_authorized": False,
        })

    def capture(owner):
        observed["iid"] = owner["InvocationID"]

    try:
        owner, guard_plan, token, active_guard = activate_guarded(
            kit, 224, STATE, TOKENS, UNIT, GUARD, profile["guard"], template, admission, prop_args,
            f"ExecStartPre=/usr/bin/bash {hook} 60 {TOKENS}", argv, on_held=capture,
            before_release=confirm, guard_cpuset="16", active_timeout=180,
            active_sample=lambda sample: len(sample["workers"]) == 1)
        registration = ops.funds.put(STATE / "cadence-registration.json", {
            "schema": "jetstreamer-historical-performance-launch-receipt-v1", "kind": KIND,
            "epoch": 224, "unit": UNIT, "run_root": str(ROOT), "invocation_id": owner["invocation_id"],
            "main_pid": owner["main_pid"], "node_path": node, "worker": profile["worker"],
            "bootstrap_custody": profile["bootstrap_custody"], "profile": profile_ref, "admission": admission,
            "guard_plan": guard_plan, "active_guard": active_guard, "launch_token": token,
            "guard_release_fit": observed["release"], "evidence": {"units": [owner]}, "launched": True,
            "canonical_epoch_publication_authorized": False, "remote_mutations": False, "r2_mutations": False,
        })
        subprocess.run(["systemd-run", "--quiet", "--service-type=exec", f"--unit={WATCHER}",
            "--property=AllowedCPUs=17", "--property=MemoryMax=1G", "--property=MemorySwapMax=0",
            "--property=RuntimeMaxSec=21900s", "--property=TasksMax=64", "--property=LimitCORE=0",
            "--property=UMask=0077", "--property=ProtectSystem=strict", "--property=ProtectHome=read-only",
            "--property=PrivateNetwork=yes", "--property=NoNewPrivileges=yes", f"--property=ReadWritePaths={STATE}",
            "--", monitor, "monitor-hourly224-96813270-terminal", registration["sha256"]], check=True, timeout=15)
        watcher = ops.props(WATCHER, ["ActiveState", "InvocationID", "MainPID"])
        assert watcher["ActiveState"] == "active" and int(watcher["MainPID"]) > 0
        ops.funds.put(STATE / "terminal-watcher.json", {
            "schema": "foundation-epoch224-hourly-terminal-watcher-v1", "unit": WATCHER,
            "registration": registration, "artifact": release["terminal_collector"],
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
    assert __debug__ and os.geteuid() == 0 and len(sys.argv) == 1
    import epoch224_96813270_cadence as cadence

    os.umask(0o077)
    kit = load_existing()
    ops = kit.ops
    assert os.environ["CODEX_THREAD_ID"] == kit.replay.THREAD
    release = cadence.checked_release()
    assert ops.ref(Path(__file__)) == release["launcher224"]
    remote = git("rev-parse", "origin/account-updates").decode().strip()
    for file in (Path(__file__), Path(activate_guarded.__code__.co_filename),
                 Path(load_existing.__code__.co_filename), Path(cadence.__file__)):
        assert file.read_bytes() == git("show", f"{remote}:{SOURCE / file.name}")
    with kit.partition.take():
        row = inventory(kit, epoch=224, unit="foundation-224-hourly-96813270-inventory-v1")
        roster = ops.checked_image(release["roster"])
        quotedir = BASE / f"horizon262-foundation-roster-224-96813270-admission-{time.time_ns()}"
        subprocess.run([roster, str(quotedir), "--hourly224-96813270-quote"], check=True, timeout=35)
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
