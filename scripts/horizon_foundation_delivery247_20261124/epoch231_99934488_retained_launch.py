"""Start the retained epoch 231 replay from its admitted native roster."""

import fcntl
from hashlib import file_digest
import json
import os
from pathlib import Path
import runpy
import stat
import subprocess
import sys
import tempfile
import time

sys.path.insert(1, "/var/lib/jetstreamer/horizon-seven-publication-controller-v222")

from epoch231_99934488_retained_cadence import BASE, CONTROL, KIND, ROOT, STATE, UNIT, checked_release

HELPER = BASE / "horizon224-231-retained-overlap-actors-v1/overlap-v16.py"
STARTUP = BASE / "horizon231-99926737-direct-controls-build-v2"
KIT_LOADER = BASE / "horizon296-meter-launcher-v3/epoch288_shrink_debt_comparison.py"
HOOK = {"path": str(BASE / "horizon230-final-tail-tokens-v1/pre-start.sh"),
        "sha256": "14c316bf3fc8ff28800c9b7bb673f42f95995a2a2b1ac0b9654c36c0a83832e0"}
SEALER = {"path": str(BASE / "horizon251-published-sealer-20261118-v1/horizon251-sealer"),
          "sha256": "faf7aa8270b3472969bf394d4486cdf94445e30e4f15bc6acd38bed56880877a"}
WATCHER = "epoch231-99934488-retained-terminal-v1.service"
FLAG = "--retained231-99934488-quote"
CADENCE_FIELDS = "ActiveState,Job,Result,ExecStart"
RETIRED_INVOCATION = "64ad83f035914edf8a80208a22efc73f"
RETIRED_TERMINAL_SHA = "6484b1ac2ddcc0cf41fcb4e1f155053082bca4f03b76f86676bbbf449f3745d3"


def digest(path):
    with Path(path).open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def asset_scope(ops):
    ref, bound = ops["ref"], ops["bound"]
    profile_ref, preflight_ref = (ref(STATE / name) for name in ("profile.json", "preflight.json"))
    profile, preflight = bound(profile_ref), bound(preflight_ref)
    assert preflight["profile"] == profile_ref and not preflight["production_admission"]
    assert (profile["epoch"], profile["first_slot"], profile["last_slot"]) == (231, 99_919_375, 99_934_488)
    assert profile["unit"] == UNIT and profile["run_root"] == str(ROOT)
    assert profile["scratch_tmpfs_bytes"] == 96 << 30 and profile["guarded_whole_tree_cap_bytes"] == 8 << 30
    assert (profile["producer_cpus"], profile["guard_cpu"], profile["watcher_cpu"]) == ("0-5", 7, 9)
    assert not preflight["publication_authorized"] and not profile["publication_authorized"]
    assert preflight["namespace"] == profile["namespace"] and preflight["layout"] == profile["adjacent_layout"]
    qualification = bound(preflight["guard_qualification"])
    assert qualification["guard"] == profile["guard"] and qualification["guard_plan"] == profile["static_guard_plan"]
    assert qualification["layout"] == preflight["layout"] and qualification["namespace"] == preflight["namespace"]
    assert qualification["replay_admitted"] is False
    namespace, layout = bound(preflight["namespace"]), bound(preflight["layout"])
    fixture = namespace["fixture"]
    assert namespace["layout"] == preflight["layout"] and namespace["pid1_success_cursor"]
    assert fixture["uid"] == 1000 and fixture["scratch_no_swap_bytes"] == 96 << 30
    assert fixture["replay_started"] is namespace["replay_admitted"] is False
    assert layout["images"] == fixture["images"] == {"node": profile["node"], "worker": profile["worker"]}
    assert len(layout["indices"]) == 3 and layout["indices"] == profile["readonly_bindings"]
    assert layout["run_root"] == str(ROOT)
    assert all(ref(item["path"]) == item for item in (*layout["images"].values(), *layout["small_inputs"].values()))
    assert ref(profile["guard"]["path"]) == profile["guard"] and ref(HOOK["path"]) == HOOK
    assert ref(SEALER["path"]) == SEALER
    for key, source in (("genesis", "genesis"), ("hourly_source", "source"), ("index_projection", "projection"),
                        ("predecessor_terminal", "bootstrap_terminal"),
                        ("predecessor_verification", "bootstrap_verification")):
        assert profile["node_plan_inputs"][key] == layout["small_inputs"][source]
    snapshot = layout["snapshot"]
    assert profile["node_plan_inputs"]["snapshot"] == {"path": snapshot["target"],
                                                       "sha256": snapshot["identity"]["sha256"]}
    identity(Path(snapshot["target"]), snapshot["identity"])
    for row in layout["indices"]:
        identity(Path(row["source"]), row["identity"])
        assert Path(row["target"]).is_relative_to(ROOT / "ledger/compact-indexes")
    terminal = bound(layout["small_inputs"]["bootstrap_terminal"])
    verification = bound(layout["small_inputs"]["bootstrap_verification"])
    assert terminal["private_output"]["terminal_checkpoint"]["slot"] == profile["first_slot"] - 1
    assert terminal["guard_drained"] and terminal["failure"] is None
    assert verification["producer_invocation"] == terminal["invocation_id"]
    assert verification["archive"] == terminal["private_output"]["archive"]
    assert verification["full_poh_verified"] and verification["verified"] and not verification["publication_authorized"]
    return profile_ref, preflight_ref, profile, layout


def identity(path, expected):
    metadata = path.stat()
    assert stat.S_ISREG(metadata.st_mode)
    assert (metadata.st_dev, metadata.st_ino, metadata.st_size, metadata.st_ctime_ns, metadata.st_mtime_ns) == tuple(
        expected[key] for key in ("device", "inode", "bytes", "ctime_ns", "mtime_ns")
    )


def check_fit(ops, roster, profile, release, held=False):
    props, run, cpus = ops["props"], ops["run"], ops["cpus"]
    capacity = roster["capacity"]
    assert not roster["admission_issued"] and not roster["candidate_held"]
    assert 0 <= time.time() - roster["recorded_unix_seconds"] < 90
    assert roster["focused_231_quote"]["preflight"] == release["preflight"]
    assert capacity["fits"] and capacity["candidate_disk_bytes"] == (8 << 30) + (128 << 20)
    assert capacity["candidate_total_memory_bytes"] == 195 << 30
    stage = capacity["protected_226_suffix_state"]
    assert stage in ("verified-closed", "outside-quote")
    if stage == "outside-quote":
        fleet = ops["bound"](roster["fleet"], sealed=False)
        [pair] = [row for row in fleet["inventory"]["entries"] if row["epoch"] == 226]
        assert pair["state"] == "ready-pair" and pair["sidecar_sha256"] == pair["archive_metadata_sha256"]
        assert capacity["pending_suffix226_disk_bytes"] == capacity["pending_suffix226_memory_bytes"] == 0
        assert all(roster[key] is None for key in ("active_delivery_226_claim", "active_suffix_226_registration",
            "active_assembly_226_registration", "active_verification_226_launch", "active_holding_226_launch"))
    selected = {*range(6), 7, 9}
    physical = selected | {cpu + 64 for cpu in selected}
    assert cpus(capacity["cpus"]) == selected
    assert set(roster["focused_231_quote"]["candidate_cpus"]) == selected
    for cpu in selected:
        assert cpus(Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list").read_text()) == {cpu, cpu + 64}
    owners = {unit: props(unit) for unit in roster["owners"]}
    for unit, owner in owners.items():
        assert owner == {key: roster["owners"][unit]["systemd"][key] for key in owner}
    guards = {}
    for guard in roster["periodic_guards"].values():
        assert props(guard["timer"], "ActiveState,InvocationID,Unit") == {
            "ActiveState": "active", "InvocationID": guard["timer_invocation_id"], "Unit": guard["unit"],
        }
        guards[guard["unit"]] = props(guard["unit"], "AllowedCPUs")
    if held:
        guards[profile["guard_unit"]] = props(profile["guard_unit"], "AllowedCPUs")
        assert guards[profile["guard_unit"]]["AllowedCPUs"] == str(profile["guard_cpu"])
    live = {row.split()[0] for row in run("systemctl", "list-units", "--type=service",
            "--state=running,activating", "--plain", "--no-pager", "--no-legend").splitlines()
            if row.startswith(("horizon-", "epoch", "foundation-", "qa-", "archive-", "jetstreamer-", "gent-foundation"))}
    if held:
        live.discard(UNIT)
    assert all(cpus(row["AllowedCPUs"]).isdisjoint(physical)
               for unit, row in (*owners.items(), *guards.items()) if unit != profile["guard_unit"])
    support = ops["supplemental"](live, owners, guards)
    assert all(cpus(row["owner"]["AllowedCPUs"]).isdisjoint(physical) for row in support.values())
    held_groups = {f"0::/system.slice/{unit}" for unit in (UNIT, profile["guard_unit"])} if held else set()
    for task in Path("/proc").glob("[0-9]*/task/[0-9]*"):
        try:
            affinity = os.sched_getaffinity(int(task.name))
            if len(affinity) == os.cpu_count() or affinity.isdisjoint(physical) or not (task / "cmdline").read_bytes():
                continue
            cgroup = (task / "cgroup").read_text().strip()
            assert cgroup in held_groups, f"unbooked task on an epoch 231 CPU sibling: {task}"
        except (FileNotFoundError, ProcessLookupError):
            continue
    extra_disk = sum(row["disk_bytes"] for row in support.values())
    extra_ram = sum(int(row["owner"]["MemoryMax"]) for row in support.values())
    fs = os.statvfs(ROOT)
    assert ROOT.stat().st_dev == roster["filesystem_device"]
    available = {line.split()[0]: int(line.split()[1]) * 1024 for line in Path("/proc/meminfo").read_text().splitlines()
                 if line.startswith(("MemAvailable:", "MemTotal:"))}
    margins = {
        "home": min(fs.f_bavail * fs.f_frsize, capacity["available_disk_bytes"]) - capacity["required_disk_bytes"] - extra_disk,
        "hard_ram": available["MemTotal:"] - capacity["required_hard_memory_bytes"] - extra_ram,
        "live_ram": min(available["MemAvailable:"], capacity["available_memory_bytes"]) - capacity["required_remaining_memory_bytes"] - extra_ram,
    }
    assert min(margins.values()) >= 0, margins
    return margins


def write_plan(ops, profile, release, quote, roster, remote):
    floor = roster["capacity"]["guard_floor_bytes"]
    inputs = profile["node_plan_inputs"]
    assert floor > 0 and remote["epoch"] == 231 and remote["state"] == "missing"
    fit = {
        "schema": "jetstreamer-epoch231-adjacent-admission-v1", "epochs": [231],
        "first_slot": profile["first_slot"], "last_slot": profile["last_slot"],
        "recorded_unix_seconds": int(time.time()), "producer_unit": UNIT, "run_root": str(ROOT),
        "node_sha256": profile["node"]["sha256"], "minimum_free_bytes": floor,
        "hourly_source_sha256": inputs["hourly_source"]["sha256"],
        "scratch_mount_bytes": profile["scratch_tmpfs_bytes"], "snapshot_sha256": inputs["snapshot"]["sha256"],
        "worker_sha256": profile["worker"]["sha256"], "index_projection_sha256": inputs["index_projection"]["sha256"],
        "predecessor_terminal": inputs["predecessor_terminal"],
        "predecessor_verification": inputs["predecessor_verification"],
        "adjacent_prestart_qualification": release["token"], "profile": release["profile"],
        "preflight": release["preflight"], "roster": quote, "remote_inventory": remote,
        "index_projection_namespace": profile["namespace"], "admitted": True,
        "complete_fleet_and_century_floor_bound": True, "actual_guard_and_owner_qualified": True,
        "publication_authorized": False,
    }
    dest = STATE / "admitted"
    assert not dest.exists()
    with tempfile.TemporaryDirectory(dir=STATE) as directory:
        stage = Path(directory)
        stage_fit = ops["seal"](stage / "admission.json", fit)
        admission = stage_fit | {"path": str(dest / "admission.json")}
        stage_node = ops["seal"](stage / "node_plan.json", inputs | {
            "schema": "jetstreamer-private-epoch231-adjacent-plan-v1",
            "producer_unit": UNIT, "run_root": str(ROOT), "node_sha256": profile["node"]["sha256"],
            "admission": admission, "minimum_free_bytes": floor,
        })
        deployment = ops["seal"](stage / "seal-plan.json", {
            "schema": "jetstreamer-sealed-deployment-plan-v1", "destination": str(dest),
            "members": [{"source": item["path"], "name": Path(item["path"]).name,
                         "sha256": item["sha256"], "mode": 0o444} for item in (stage_fit, stage_node)],
        })
        subprocess.run([SEALER["path"], deployment["path"], "--plan-sha256", deployment["sha256"],
                        "--self-sha256", SEALER["sha256"]], check=True, timeout=20, umask=0o022)
        node_plan = stage_node | {"path": str(dest / "node_plan.json")}
    assert ops["ref"](admission["path"]) == admission and ops["ref"](node_plan["path"]) == node_plan
    return admission, node_plan


def start(ops, kit, activate_guarded, release, profile, layout, quote, roster, remote):
    instance = {}
    props, run = ops["props"], ops["run"]
    guard_unit = profile["guard_unit"]
    timer = guard_unit.removesuffix(".service") + ".timer"
    scratch, tokens = ROOT / "scratch", STATE / "tokens"
    assert {child.name for child in tokens.iterdir()} == {"qualification"}
    assert {child.name for child in ROOT.iterdir()} == {"ledger", "scratch"} and not list(scratch.iterdir())
    assert not (STATE / "guard-plan.json").exists() and not (STATE / "cadence-registration.json").exists()
    for name in (UNIT, guard_unit, timer, WATCHER):
        assert props(name, "ActiveState,Job") == {"ActiveState": "inactive", "Job": ""}
    scan = check_fit(ops, roster, profile, release)
    assert min(scan.values()) >= 0
    admission, node_plan = write_plan(ops, profile, release, quote, roster, remote)
    template = ops["bound"](profile["static_guard_plan"]) | {
        "minimum_free_bytes": roster["capacity"]["guard_floor_bytes"],
    }
    bindings = [f"{row['source']}:{row['target']}" for row in layout["indices"]]
    immutable = [row["path"] for row in (*layout["small_inputs"].values(), *layout["images"].values())]
    bindings.extend((layout["snapshot"]["target"], *immutable, str(STATE / "admitted")))
    limits = {
        "Type": "exec", "User": "ubuntu", "Group": "ubuntu", "UMask": "0077", "Restart": "no",
        "KillMode": "control-group", "Delegate": "no", "TimeoutStartSec": "180",
        "ProtectSystem": "strict", "ProtectHome": "read-only", "LimitCORE": "0",
        "NoNewPrivileges": "yes", "OOMPolicy": "kill",
        "ReadWritePaths": str(ROOT), "ReadOnlyPaths": str(tokens), "BindReadOnlyPaths": " ".join(bindings),
        "TemporaryFileSystem": f"{scratch}:rw,nosuid,nodev,exec,noswap,size=96G,mode=0700,uid=1000,gid=1000",
        "UnsetEnvironment": "HORIZON_S3_ENDPOINT HORIZON_ACCESS_KEY_ID HORIZON_SECRET_ACCESS_KEY HORIZON_PUBLIC_BASE_URL",
    } | profile["properties"] | {"PrivateNetwork": "no"}
    environment = {
        "JETSTREAMER_HISTORICAL_WORKER_EPOCH231_CONTINUATION": profile["worker"]["path"],
        "JETSTREAMER_ALLOW_CANDIDATE_RUNTIME": "1", "TMPDIR": str(scratch),
        "CLOUDSDK_CONFIG": str(scratch / "isolated-empty-gcloud"),
        "RAYON_NUM_THREADS": "6", "TOKIO_WORKER_THREADS": "2", "MALLOC_ARENA_MAX": "2", "RUST_MIN_STACK": "67108864",
    }
    arguments = [f"--property={key}={value}" for key, value in limits.items()]
    arguments.extend(f"--setenv={key}={value}" for key, value in environment.items())
    argv = [profile["node"]["path"], "231", str(ROOT / "ledger"), "--verify",
            "--checkpoint-continuation-plan=" + node_plan["path"],
            "--checkpoint-continuation-plan-sha256=" + node_plan["sha256"]]

    def confirm(held, guard_plan, sample, clock, next_tick):
        assert sample["producer_invocation_id"] == held["InvocationID"] and sample["trip_reason"] is None
        assert clock["ActiveState"] == "active" and time.monotonic_ns() // 1000 < next_tick
        child = Path("/proc") / held["ControlPID"]
        assert props(UNIT, "PrivateNetwork") == {"PrivateNetwork": "no"}
        assert (child / "ns/net").readlink() == Path("/proc/1/ns/net").readlink()
        view = child / "root"
        for row in layout["indices"]:
            target = view / Path(row["target"]).relative_to("/")
            identity(target, row["identity"])
            assert os.statvfs(target).f_flag & os.ST_RDONLY
        snapshot = view / Path(layout["snapshot"]["target"]).relative_to("/")
        identity(snapshot, layout["snapshot"]["identity"])
        assert os.statvfs(snapshot).f_flag & os.ST_RDONLY
        for item in (*layout["small_inputs"].values(), *layout["images"].values(), admission, node_plan):
            target = view / Path(item["path"]).relative_to("/")
            assert os.statvfs(target).f_flag & os.ST_RDONLY and digest(target) == item["sha256"]
        mounted, = (line.split(" - ", 1)[1].split() for line in (child / "mountinfo").read_text().splitlines()
                    if line.split()[4] == str(scratch))
        isolated = view / scratch.relative_to("/")
        fs = os.statvfs(isolated)
        assert mounted[0] == "tmpfs" and "noswap" in mounted[2].split(",")
        assert fs.f_blocks * fs.f_frsize == 96 << 30 and not list(isolated.iterdir())
        assert (isolated.stat().st_uid, stat.S_IMODE(isolated.stat().st_mode)) == (1000, 0o700)
        fit = check_fit(ops, roster, profile, release, held=True)
        instance["release"] = ops["seal"](STATE / "guard-release-fit.json", {
            "schema": "foundation-epoch231-hourly-guard-release-fit-v1", "invocation_id": held["InvocationID"],
            "roster": quote, "guard_plan": guard_plan, "node_plan": node_plan, "fit": fit,
            "publication_authorized": False,
        })

    try:
        owner, plan, token, active_guard = activate_guarded(
            kit, 231, STATE, tokens, UNIT, guard_unit, profile["guard"], template, admission,
            arguments, f"ExecStartPre=/usr/bin/bash {HOOK['path']} 60 {tokens}", argv,
            on_held=lambda held: instance.update(invocation=held["InvocationID"]),
            before_release=confirm, guard_cpuset=str(profile["guard_cpu"]),
        )
        registration = ops["seal"](STATE / "cadence-registration.json", {
            "schema": "jetstreamer-historical-performance-launch-receipt-v1", "kind": KIND,
            "epoch": 231, "unit": UNIT, "run_root": str(ROOT), "invocation_id": owner["invocation_id"],
            "main_pid": owner["main_pid"], "node_path": profile["node"]["path"], "worker": profile["worker"],
            "profile": release["profile"], "admission": admission, "node_plan": node_plan,
            "guard_plan": plan, "active_guard": active_guard, "launch_token": token,
            "guard_release_fit": instance["release"], "evidence": {"units": [owner]},
            "launched": True, "diagnostic_only": True, "canonical_epoch_publication_authorized": False,
            "remote_mutations": False, "r2_mutations": False,
        })
        run("systemd-run", "--quiet", "--service-type=exec", "--unit=" + WATCHER,
            "--property=AllowedCPUs=9", "--property=MemoryMax=2G", "--property=MemorySwapMax=0",
            "--property=RuntimeMaxSec=32700", "--property=Restart=on-failure", "--property=RestartSec=15",
            "--property=StartLimitIntervalSec=600", "--property=StartLimitBurst=4", "--property=TasksMax=32",
            "--property=LimitCORE=0", "--property=UMask=0077", "--property=ProtectSystem=strict",
            "--property=ProtectHome=read-only", "--property=PrivateNetwork=yes", "--property=NoNewPrivileges=yes",
            f"--property=ReadWritePaths={STATE}", "--", release["collector"]["path"],
            "monitor-retained231-99934488-terminal", registration["sha256"], timeout=20)
        watcher = props(WATCHER, "ActiveState,InvocationID,MainPID")
        assert watcher["ActiveState"] == "active" and int(watcher["MainPID"]) > 0
        ops["seal"](STATE / "terminal-watcher.json", {
            "schema": "foundation-epoch231-hourly-terminal-watcher-v1", "unit": WATCHER,
            "registration": registration, "artifact": release["collector"], "watcher": watcher,
            "acceptance": release["qualification"], "publication_authorized": False,
        })
        return registration
    except BaseException:
        invocation = instance.get("invocation")
        if invocation and props(UNIT, "InvocationID")["InvocationID"] == invocation:
            run("systemctl", "stop", UNIT, timeout=35)
        if invocation and (STATE / "guard-plan.json").exists():
            for member in (timer, guard_unit):
                if props(member, "LoadState")["LoadState"] != "not-found":
                    run("systemctl", "stop", member, timeout=35)
        raise


def main():
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    assert digest(HELPER) == "31ac82e5f96ad654a896247001e468921e248a45a7a30e171794613e169b5f0b"
    ops = runpy.run_path(str(HELPER))
    profile_ref, preflight_ref, profile, layout = asset_scope(ops)
    if sys.argv[1:] == ["--check-static"]:
        print(json.dumps({"profile": profile_ref, "preflight": preflight_ref, "index_bindings": len(layout["indices"]),
                          "replay_admitted": False, "publication_authorized": False}))
        return
    assert sys.argv[1:] in (["--launch"], ["--retry-network"])
    release = checked_release()
    assert (profile_ref, preflight_ref) == (release["profile"], release["preflight"])
    actor = ops["ref"](Path(__file__).resolve())
    if sys.argv[1:] == ["--retry-network"]:
        retry = ops["bound"](ops["ref"](STATE / "network-readmission.json"))
        assert retry["launcher"] == actor and retry["profile"] == profile_ref
        assert retry["publication_authorized"] is False
        terminal = ops["bound"](retry["terminal"])
        assert retry["terminal"]["sha256"] == RETIRED_TERMINAL_SHA
        assert terminal["invocation_id"] == RETIRED_INVOCATION and terminal["guard_drained"]
        assert terminal["failure"] is not None and terminal["private_output"] is None
        assert retry["fixture"]["http_status"] == 206 and retry["fixture"]["bytes"] == 16
    else:
        assert actor == release["launcher"]
    assert digest(KIT_LOADER) == "d5be0f7857ac1b7e757a1cf94fa6d2aab288bec952ceb8306e94cae8ba933a0d"
    startup = STARTUP / "epoch230_checkpoint_continuation_launch.py"
    assert digest(startup) == "c2e59448f6f918ce2e59caba3e17cd19a75de6740df41ad4bac66e2bde3e1c24"
    sys.path[:0] = [str(STARTUP), str(CONTROL), str(KIT_LOADER.parent), str(BASE / "horizon249-delivery-v214-tools")]
    from epoch288_shrink_debt_comparison import load_existing
    from epoch230_checkpoint_continuation_launch import activate_guarded, inventory

    kit = load_existing()
    assert os.environ["CODEX_THREAD_ID"] == kit.replay.THREAD
    assert not (STATE / "cadence-registration.json").exists()
    run, props = ops["run"], ops["props"]
    with kit.partition.take():
        remote = inventory(kit, epoch=231, unit="foundation-231-retained-99934488-inventory-v1")
        observed = props(ops["CADENCE"], CADENCE_FIELDS)
        assert (observed["ActiveState"], observed["Job"], observed["Result"]) == ("inactive", "", "success")
        assert release["binding"]["path"] + " run" in observed["ExecStart"]
        path = BASE / f"horizon262-foundation-roster-231-99934488-launch-{time.time_ns()}"
        quote = json.loads(run(release["roster"]["path"], str(path), FLAG, timeout=75))
        assert quote == ops["ref"](path / "roster.json")
        roster = ops["bound"](quote)
        with (CONTROL / "cycle.lock").open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            assert props(ops["CADENCE"], CADENCE_FIELDS) == observed
            assert props(ops["TIMER"], "ActiveState,InvocationID") == {
                "ActiveState": "active", "InvocationID": ops["TIMER_IID"],
            }
            tick = run("busctl", "get-property", "org.freedesktop.systemd1",
                       "/org/freedesktop/systemd1/unit/foundation_2dpublication_2dcadence_2dv222_2etimer",
                       "org.freedesktop.systemd1.Timer", "NextElapseUSecMonotonic")
            assert int(tick.split()[1]) / 1e6 - time.monotonic() > 175
            print(json.dumps(start(ops, kit, activate_guarded, release, profile, layout, quote, roster, remote)), flush=True)


if __name__ == "__main__":
    main()
