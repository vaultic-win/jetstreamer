"""Admit the Foundation epoch 230 retained replay in a larger private workspace through slot 99,579,782."""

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

STATE = BASE / "horizon230-retained-99579782-retry-runtime-v1"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-230-retained-99579782-retry-v1")
UNIT = "horizon-qualify-230-retained-99579782-retry-v1.service"
GUARD = "horizon-230-retained-99579782-retry-protective-v1.service"
TIMER = GUARD.removesuffix(".service") + ".timer"
WATCHER = "epoch230-retained-99579782-retry-terminal-v1.service"
TOKENS = STATE / "tokens"
CADENCE = "foundation-publication-cadence-v222.service"
KIND = "epoch230-private-retained-99579782-window"
FIRST, RECORDED, LAST = 99_556_008, 99_556_008, 99_579_782
CPUS = set(range(18, 26))
EXCLUSIVE = CPUS | {26, 27, *range(82, 92)}
DISK = (112 << 30) + (256 << 20)
MEMORY = 147 << 30
OWNER_FIELDS = ["ActiveState", "InvocationID", "MainPID", "ControlGroup", "AllowedCPUs",
                "MemoryMax", "MemorySwapMax"]
SUPPORT_RECEIPTS = {
    "epoch231-99904088-retained-terminal-v1.service": (
        BASE / "horizon231-99904088-retained-runtime-v1/terminal-watcher.json", "watcher", 2 << 30, "9",
    ),
    "epoch266-window-115100605-retained-terminal-v1.service": (
        BASE / "horizon266-window-115063170-115100605-retained-runtime-v1/terminal-watcher-live.json", "watcher", 1 << 30, "15",
    ),
    "qa-foundation-212-91621382-retained-overlap-parallel-v1.service": (
        BASE / "horizon212-hourly-91621382-runtime-v1/overlap-comparison-parallel-v1/launch.json", "owner", 16 << 30, "28-31",
    ),
    "qa-foundation-212-91621382-boundary-witness-v1.service": (
        BASE / "horizon212-hourly-91621382-runtime-v1/overlap-boundary-parallel-v1/launch.json", "owner", 16 << 30, "28-31",
    ),
}
SUPPORT_CONTROLLER = "qa-227-checkpoint-98186081-controller-v1.service"
SUPPORTED_CONTROLLER_INVOCATION = "246f023a85564179a9860dd837276e94"
PRIOR_STATE = BASE / "horizon230-retained-99571829-runtime-v1"
PRIOR_UNIT = "horizon-qualify-230-retained-99571829-v1.service"
PRIOR_GUARD = "horizon-230-retained-99571829-protective-v1"
PRIOR_VERIFIER = "qa-foundation-230-99571829-private-verification-v1.service"
PRIOR_WATCHER = "epoch230-retained-99571829-terminal-v1.service"


def current_fit(kit, roster, preflight, *, held=False):
    ops = kit.ops
    assert roster["schema"] == "foundation-epoch230-99579782-hourly-replay-roster-binding-v1"
    assert roster["admission_issued"] is roster["candidate_held"] is False
    assert 0 <= time.time() - roster["recorded_unix_seconds"] <= 90
    fit = roster["capacity"]
    quote = roster["focused_230_quote"]
    assert fit["fits"] and fit["protected_226_suffix_state"] == "verified-closed"
    assert fit["guard_floor_bytes"] == 3_770_104_987_645
    assert fit["candidate_disk_bytes"] == DISK and fit["candidate_total_memory_bytes"] == MEMORY
    assert quote["preflight"] == preflight
    assert quote["exclusive_online_cpus"] == sorted(EXCLUSIVE)
    assert (quote["guard_cpu"], quote["control_cpu"]) == (26, 27)
    assert (quote["first_slot"], quote["first_recorded_slot"], quote["last_slot"]) == (FIRST, RECORDED, LAST)
    parse = kit.measure.source.helper.cpus
    for cpu in CPUS | {26, 27}:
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
        path, field, ram, cpus = SUPPORT_RECEIPTS[name]
        report = ops.bound(ops.ref(path))
        recorded = report[field]
        assert report.get("unit", recorded.get("Id")) == name
        if field == "owner":
            evidence = ops.bound(report["admission"])
        else:
            evidence = report
            ops.bound(report["registration"])
        assert evidence["publication_authorized"] is False
        required = {"AllowedCPUs": cpus, "MemoryMax": str(ram), "MemorySwapMax": "0"}
        assert all(recorded[key] == value for key, value in required.items() if key in recorded)
        assert ops.props(name, ["InvocationID", *required]) == {
            "InvocationID": recorded["InvocationID"], **required,
        }
        support[name] = recorded["InvocationID"]

    parent = "qa-foundation-231-99904088-retained-node-v1.service"
    if parent in other:
        path = BASE / "horizon231-99904088-retained-parent-preparation-v1/launch.json"
        evidence = ops.ref(path)
        assert evidence["sha256"] == "5c3dac3753fc4a4a1604bb91df25996acd54e035aa69b9ecdadeb9ea2f61c8e7"
        owner = ops.bound(evidence)["owner"]
        assert owner["ControlGroup"] == f"/system.slice/{parent}"
        assert owner["AllowedCPUs"] == "56-59" and int(owner["MemoryMax"]) == 28 << 30
        support[parent] = owner["InvocationID"]
    assert other <= support.keys() and roster["owners"].keys() <= live, other
    booked_support = {}
    for name in sorted(other):
        sys_state = ops.props(name, sample_fields)
        assert sys_state["InvocationID"] == support[name] and sys_state["MemorySwapMax"] == "0", name
        assert sys_state["AllowedCPUs"] and parse(sys_state["AllowedCPUs"]).isdisjoint(EXCLUSIVE), name
        if name == parent:
            assert sys_state["AllowedCPUs"] == "56-59" and int(sys_state["MemoryMax"]) == 28 << 30
        booked_support[name] = sys_state
    hard = fit["required_hard_memory_bytes"] + sum(int(s["MemoryMax"]) for s in booked_support.values())
    remaining += sum(max(0, int(s["MemoryMax"]) - int(s["MemoryCurrent"])) for s in booked_support.values())
    fs = os.statvfs(ROOT)
    assert ROOT.stat().st_dev == roster["filesystem_device"]
    disk = min(fs.f_bavail * fs.f_frsize, fit["available_disk_bytes"])
    mem = next(int(line.split()[1]) << 10 for line in Path("/proc/meminfo").read_text().splitlines()
               if line.startswith("MemAvailable:"))
    available = min(mem, fit["available_memory_bytes"])
    extra_disk = sum((256 if name == parent else 128 if "comparison" in name or "overlap" in name or "witness" in name else 64) << 20
                     for name in booked_support)
    assert disk >= fit["required_disk_bytes"] + extra_disk
    assert hard <= fit["host_total_memory_bytes"] and available >= remaining
    return {"support": booked_support, "available_disk_bytes": disk,
            "disk_margin_bytes": disk - fit["required_disk_bytes"] - extra_disk,
            "available_memory_bytes": available, "required_remaining_memory_bytes": remaining,
            "hard_memory_margin_bytes": fit["host_total_memory_bytes"] - hard}


def check_views(profile, *, mount_root=None):
    for row in profile["readonly_bindings"]:
        source = Path(row["path"])
        target = Path(row["destination"])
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
    source = ops.bound(profile["source_window"])
    assert preflight["source"] == profile["source_window"]
    assert source["predecessor_terminal"] == profile["prior_terminal"]
    assert source["predecessor_verification"] == profile["prior_playback"]
    stopped = ops.bound(profile["previous_guard_stop"])
    retired = ops.bound(profile["closed_accounts_retirement"])
    assert stopped["invocation"] == "97f2a0531a1b4419baa2bcc23b944e56"
    assert retired["epoch"] == 230 and retired["verified_allocated_bytes_removed"] == 77_314_375_680
    assert retired["empty_root_retained"] and retired["publication_authorized"] is False
    failed_unit = "horizon-qualify-230-retained-99579782-v1.service"
    failed_guard = "horizon-230-retained-99579782-protective-v1"
    for unit in (failed_unit, failed_guard + ".service", "epoch230-retained-99579782-terminal-v1.service"):
        manager = ops.props(unit, ["ActiveState", "Job", "MainPID", "ControlGroup"])
        assert manager["ActiveState"] in {"inactive", "failed"} and manager["Job"] == ""
        assert manager["MainPID"] in {"", "0"} and manager["ControlGroup"] == ""
    assert ops.props(failed_guard + ".timer", ["ActiveState", "Job"]) == {"ActiveState": "inactive", "Job": ""}
    prior = ops.bound(profile["prior_terminal"])
    verification = ops.bound(profile["prior_playback"])
    verify_launch = ops.bound(source["predecessor_verifier_launch"])
    assert prior["guard_drained"] and prior["failure"] is None
    assert prior["producer"]["Id"] == PRIOR_UNIT and prior["producer"]["ExecMainStatus"] == "0"
    assert prior["invocation_id"] == source["predecessor_invocation"]
    assert prior["private_output"]["terminal_checkpoint"] == source["prior_full_bank"]
    assert source["prior_full_bank"]["slot"] == 99_571_829
    assert verification["terminal"] == profile["prior_terminal"]
    assert verification["archive"] == prior["private_output"]["archive"]
    assert verification["verified"] and (verification["positions"], verification["blocks"]) == (15_822, 14_800)
    assert verification["verifier_invocation"] == verify_launch["owner"]["InvocationID"]
    assert all(item["publication_authorized"] is False for item in (source, prior, verification))
    recovery = ops.bound(ops.ref(PRIOR_STATE / "terminal-watcher-recovery-launch-v1.json"))
    for name in (PRIOR_UNIT, PRIOR_VERIFIER, PRIOR_WATCHER, recovery["unit"], PRIOR_GUARD + ".service"):
        manager = ops.props(name, ["ActiveState", "Job", "MainPID", "ControlGroup"])
        assert manager["ActiveState"] in {"failed", "inactive"}, (name, manager)
        assert not manager["Job"] and manager["MainPID"] in {"", "0"} and not manager["ControlGroup"]
        assert not (Path("/sys/fs/cgroup/system.slice") / name).exists()
    assert ops.props(PRIOR_GUARD + ".timer", ["ActiveState", "Job"]) == {
        "ActiveState": "inactive", "Job": "",
    }
    assert preflight["profile"] == profile_ref and preflight["worker_execution"] is False
    token_proof = ops.bound(preflight["token_access"])
    assert token_proof["same_hook_reached_projected_token"] is True
    hook = ops.checked_image(token_proof["hook"])
    fixture = token_proof["fixture_invocation"]
    assert len(fixture) == 32 and all(char in "0123456789abcdef" for char in fixture)
    assert ops.ref(TOKENS / "qualification" / fixture / fixture / "guard-admission.json") == token_proof["qualification_token"]
    node, worker, guard = (ops.checked_image({key: profile[name][key] for key in ("path", "sha256")}) for name in ("node", "worker", "guard"))
    monitor = ops.checked_image(release["terminal_collector"])
    argv = profile["argv"]
    assert argv[:4] == [node, "230", str(ROOT / "work/output"), "--verify"]
    archive = ROOT / "work/output/epoch-230-slots-99556008-99579782.jet"
    assert f"--horizon-output={archive}" in argv and not archive.exists()
    assert f"--replay-scratch={ROOT / 'work/scratch'}" in argv
    assert profile["control_memory_bytes"] == 2 << 30
    assert profile["guarded_whole_tree_cap_bytes"] == 112 << 30
    assert profile["properties"]["MemorySwapMax"] == "0"
    assert profile["environment"]["JETSTREAMER_HISTORICAL_WORKER_V1_6_20"] == worker
    assert (profile["first_slot"], profile["first_recorded_slot"], profile["last_slot"]) == (FIRST, RECORDED, LAST) and "--qualification-end-slot=99579782" in argv
    assert remote["epoch"] == 230 and remote["state"] == "missing"
    check_views(profile)
    roster = ops.bound(quote_ref)
    measured = current_fit(kit, roster, preflight_ref)
    admission = ops.funds.put(STATE / "admission.json", {
        "epoch": 230, "schema": "foundation-epoch230-focused-admission-v1", "profile": profile_ref,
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
        assert ops.props(GUARD, ["AllowedCPUs", "MemoryMax"]) == {"AllowedCPUs": "26", "MemoryMax": str(1 << 30)}
        process = Path("/proc") / owner["ControlPID"]
        check_views(profile, mount_root=process / "root")
        scratch = ROOT / "work/scratch"
        output = ROOT / "work/output"
        view = process / "root"
        device = ROOT.stat().st_dev
        for path in (scratch, output):
            mounted = view / path.relative_to("/")
            assert mounted.stat().st_dev == device
            assert not os.statvfs(mounted).f_flag & os.ST_RDONLY
        observed["release"] = ops.funds.put(STATE / "guard-release-fit.json", {
            "filesystem_device": device,
            "schema": "foundation-epoch230-hourly-guard-release-fit-v1", "invocation_id": owner["InvocationID"],
            "roster": quote_ref, "guard_plan": plan, "fit": current_fit(kit, roster, preflight_ref, held=True),
            "publication_authorized": False,
        })

    def capture(owner):
        observed["iid"] = owner["InvocationID"]

    try:
        owner, guard_plan, token, active_guard = activate_guarded(
            kit, 230, STATE, TOKENS, UNIT, GUARD, profile["guard"], template, admission, prop_args,
            f"ExecStartPre=/usr/bin/bash {hook} 60 {TOKENS}", argv, on_held=capture,
            before_release=confirm, guard_cpuset="26", active_timeout=180,
            active_sample=lambda sample: len(sample["workers"]) == 1)
        registration = ops.funds.put(STATE / "cadence-registration.json", {
            "schema": "jetstreamer-historical-performance-launch-receipt-v1", "kind": KIND,
            "epoch": 230, "unit": UNIT, "run_root": str(ROOT), "invocation_id": owner["invocation_id"],
            "main_pid": owner["main_pid"], "node_path": node, "worker": profile["worker"],
            "bootstrap_custody": profile["bootstrap_custody"], "profile": profile_ref, "admission": admission,
            "guard_plan": guard_plan, "active_guard": active_guard, "launch_token": token,
            "guard_release_fit": observed["release"], "evidence": {"units": [owner]}, "launched": True,
            "canonical_epoch_publication_authorized": False, "remote_mutations": False, "r2_mutations": False,
        })
        subprocess.run(["systemd-run", "--quiet", "--service-type=exec", f"--unit={WATCHER}",
            "--property=AllowedCPUs=27", "--property=MemoryMax=2G", "--property=MemorySwapMax=0",
            "--property=RuntimeMaxSec=21900s", "--property=TasksMax=64", "--property=LimitCORE=0",
            "--property=UMask=0077", "--property=ProtectSystem=strict", "--property=ProtectHome=read-only",
            "--property=PrivateNetwork=yes", "--property=NoNewPrivileges=yes", f"--property=ReadWritePaths={STATE}",
            "--", monitor, "monitor-hourly230-99579782-retry-terminal", registration["sha256"]], check=True, timeout=15)
        watcher = ops.props(WATCHER, ["ActiveState", "InvocationID", "MainPID", "AllowedCPUs", "MemoryMax", "MemorySwapMax"])
        assert watcher["ActiveState"] == "active" and int(watcher["MainPID"]) > 0
        assert (watcher["AllowedCPUs"], watcher["MemoryMax"], watcher["MemorySwapMax"]) == ("27", str(2 << 30), "0")
        ops.funds.put(STATE / "terminal-watcher.json", {
            "schema": "foundation-epoch230-hourly-terminal-watcher-v1", "unit": WATCHER,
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
    import epoch230_99579782_retry_cadence as cadence

    os.umask(0o077)
    kit = load_existing()
    ops = kit.ops
    assert os.environ["CODEX_THREAD_ID"] == kit.replay.THREAD
    release = cadence.checked_release()
    launcher = ops.ref(Path(__file__))
    if launcher != release["launcher230"]:
        repair = BASE / "horizon230-99579782-retry-launch-repair-v1/acceptance.json"
        assert ops.bound(ops.ref(repair)) == {
            "schema": "foundation-epoch230-99579782-retry-launcher-repair-v1",
            "release": ops.ref(cadence.RELEASE), "previous_launcher": release["launcher230"],
            "launcher": launcher, "admission_issued": False, "publication_authorized": False,
        }
    remote = git("rev-parse", "origin/account-updates").decode().strip()
    for file in (Path(__file__), Path(activate_guarded.__code__.co_filename),
                 Path(load_existing.__code__.co_filename), Path(cadence.__file__)):
        assert file.read_bytes() == git("show", f"{remote}:{SOURCE / file.name}")
    with kit.partition.take():
        row = inventory(kit, epoch=230, unit="foundation-230-retained-99579782-retry-inventory-v1")
        roster = ops.checked_image(release["roster"])
        quotedir = BASE / f"horizon262-foundation-roster-230-99579782-retry-admission-{time.time_ns()}"
        subprocess.run([roster, str(quotedir), "--retained230-99579782-retry-replay-quote"], check=True, timeout=35)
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
