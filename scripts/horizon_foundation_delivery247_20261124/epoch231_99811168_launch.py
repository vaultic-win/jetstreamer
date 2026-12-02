"""Adapt the existing guarded startup to Foundation's sealed epoch 231 scope."""

import fcntl
from hashlib import file_digest
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PRIOR = BASE / "horizon266-window-115052244-extension-fleet-v1"
sys.path[:0] = [str(Path(__file__).resolve().parent), str(CONTROL), str(PRIOR), str(BASE / "horizon296-meter-launcher-v3")]
from epoch296_loader_focused_launch import Scope, current_fit
from epoch230_checkpoint_continuation_launch import activate_guarded, git, inventory, SOURCE
from epoch288_shrink_debt_comparison import load_existing
import epoch231_99811168_cadence as cadence

STATE, UNIT, ROOT = cadence.STATE, cadence.UNIT, cadence.ROOT
GUARD = "horizon-231-hourly-99811168-protective-v1.service"
TIMER = GUARD.replace(".service", ".timer")
WATCHER = "epoch231-hourly-99811168-terminal-v1.service"
TERMINAL = {
    "path": str(BASE / "horizon231-hourly-99811168-terminal-assets-v1/horizon266-overlap-compare"),
    "sha256": "db5d77addb000cb9bf72f9be2d31cb228e3127c533b1f6eae5b9a78e8ab48e87",
}
TERMINAL_ACCEPTANCE = {
    "path": str(BASE / "horizon231-hourly-99811168-terminal-assets-v1/acceptance.json"),
    "sha256": "18210f5d6eccc6559c33b2a2ad60f7ce443b7b489286eb71ee6c00d10e33664e",
}
SCOPE = Scope(231, STATE, UNIT, GUARD, "epoch231-private-hourly-checkpoint",
              "foundation-epoch231-hourly-roster-binding-v1", cadence.PROFILE_SHA, cadence.PREFLIGHT_SHA,
              100 << 30, 4 << 30, 256 << 20, "48-54")
FIXTURE = {"path": str(BASE / "horizon231-hourly-99811168-guard-fixture-v2/acceptance.json"),
           "sha256": "28b2d14d39fc93d78367240e1da17fe3e6d04bf90fe7a72a189a2bfd051b9aa3"}
HOOK = {"path": str(BASE / "horizon230-final-tail-tokens-v1/pre-start.sh"),
        "sha256": "14c316bf3fc8ff28800c9b7bb673f42f95995a2a2b1ac0b9654c36c0a83832e0"}
PROJECTION = {
    "path": str(STATE / "projection-namespace-fixture.json"),
    "sha256": "5683442e94b665a6b5e39c49328ff8f75d600d32779b02d9728a0432307fa3e4",
}
SEALER = {"path": str(BASE / "horizon251-published-sealer-20261118-v1/horizon251-sealer"),
          "sha256": "faf7aa8270b3472969bf394d4486cdf94445e30e4f15bc6acd38bed56880877a"}


def deploy_plan(ops, profile, quote, resources, remote):
    dest = STATE / "admitted"
    floor = resources["guard_floor_bytes"]
    inputs = profile["node_plan_inputs"]
    with tempfile.TemporaryDirectory(dir=STATE) as staging:
        temporary = Path(staging)
        fit = ops.funds.put(temporary / "admission.json", {
            "schema": "jetstreamer-epoch231-hourly-admission-v1", "epochs": [231], "first_slot": 99803090,
            "last_slot": 99811168, "recorded_unix_seconds": int(time.time()), "producer_unit": UNIT,
            "run_root": str(ROOT), "node_sha256": profile["node"]["sha256"], "minimum_free_bytes": floor,
            "hourly_source_sha256": inputs["hourly_source"]["sha256"],
            "scratch_mount_bytes": profile["scratch_tmpfs_bytes"], "snapshot_sha256": inputs["snapshot"]["sha256"],
            "worker_sha256": profile["worker"]["sha256"], "index_projection_sha256": inputs["index_projection"]["sha256"],
            "profile": SCOPE.profile, "preflight": SCOPE.preflight, "roster": quote, "fixture": FIXTURE,
            "index_projection_namespace": PROJECTION,
            "remote_inventory": remote, "admitted": True, "complete_fleet_and_century_floor_bound": True,
            "actual_guard_and_owner_qualified": True, "publication_authorized": False,
        })
        admission = dict(fit, path=str(dest / "admission.json"))
        draft = ops.funds.put(temporary / "node_plan.json", {
            **inputs, "schema": "jetstreamer-private-epoch231-hourly-plan-v1", "producer_unit": UNIT,
            "node_sha256": profile["node"]["sha256"], "admission": admission, "run_root": str(ROOT),
            "minimum_free_bytes": floor,
        })
        node_plan = dict(draft, path=str(dest / "node_plan.json"))
        deployment = ops.funds.put(temporary / "seal-plan.json", {
            "schema": "jetstreamer-sealed-deployment-plan-v1", "destination": str(dest),
            "members": [{"source": row["path"], "name": Path(row["path"]).name,
                         "sha256": row["sha256"], "mode": 0o444} for row in (fit, draft)],
        })
        subprocess.run([ops.checked_image(SEALER), deployment["path"], "--plan-sha256", deployment["sha256"],
                        "--self-sha256", SEALER["sha256"]], check=True, timeout=20, umask=0o022)
    assert ops.ref(Path(admission["path"])) == admission and ops.ref(Path(node_plan["path"])) == node_plan
    return admission, node_plan


def launch(kit, quote, remote):
    ops = kit.ops
    profile = ops.bound(SCOPE.profile)
    preflight = ops.bound(SCOPE.preflight)
    test = ops.bound(FIXTURE)
    monitor = ops.checked_image(TERMINAL)
    terminal_qualification = ops.bound(TERMINAL_ACCEPTANCE)
    assert terminal_qualification["binary_sha256"] == TERMINAL["sha256"]
    assert terminal_qualification["absent_launch_refused"] and terminal_qualification["tests_passed"] == 56
    assert test["guard_drained"] and test["fixture_replay"] is False
    assert preflight["profile"] == SCOPE.profile and preflight["production_admission"] is False
    node = ops.checked_image(profile["node"])
    worker = ops.checked_image(profile["worker"])
    hook = ops.checked_image(HOOK)
    projection = ops.bound(PROJECTION)
    projection_view = Path(profile["node_plan_inputs"]["index_projection"]["path"])
    projection_sha = profile["node_plan_inputs"]["index_projection"]["sha256"]
    assert projection["view"] == str(projection_view) and projection["target"] == str(projection_view.parent)
    assert projection["fixture"]["uid"] == 1000 and projection["fixture"]["readonly"]
    assert projection["fixture"]["sha256"] == projection_sha
    packaged_projection = Path(projection["source"])
    assert ops.ref(packaged_projection / projection_view.name)["sha256"] == projection_sha
    assert ops.ref(packaged_projection / "deployment-seal-receipt.json")["sha256"] == projection["deployment_seal_sha256"]
    ops.checked_image(profile["guard"])
    assert profile["run_root"] == str(ROOT) and profile["unit"] == UNIT
    assert profile["producer_cpus"] == "48-53" and profile["guard_cpu"] == 54
    assert all(ops.props(unit, ["ActiveState", "Job"]) == {"ActiveState": "inactive", "Job": ""}
               for unit in (UNIT, GUARD, TIMER, WATCHER))
    assert not any((STATE / leaf).exists() for leaf in ("cadence-registration.json", "admitted", "guard-plan.json"))
    assert {leaf.name for leaf in ROOT.iterdir()} == {"ledger", "scratch"}
    assert {leaf.name for leaf in (ROOT / "ledger").iterdir()} == {"compact-indexes"}
    proof = ops.bound(quote)
    resources = proof["capacity"]
    assert resources["protected_226_suffix_state"] == "verified-closed"
    current_fit(kit, proof, ROOT, SCOPE)
    admission, node_plan = deploy_plan(ops, profile, quote, resources, remote)
    tokens = STATE / "tokens"
    tokens.mkdir(mode=0o755)
    tokens.chmod(0o755)
    scratch = ROOT / "scratch"
    bindings = [f"{row['source']}:{row['target']}" for row in profile["readonly_bindings"]]
    bindings.append(f"{packaged_projection}:{projection_view.parent}")
    properties = {
        "Type": "exec", "User": "ubuntu", "Group": "ubuntu", "UMask": "0077",
        "Restart": "no", "KillMode": "control-group", "Delegate": "no", "TimeoutStartSec": "180",
        "ProtectSystem": "strict", "ProtectHome": "read-only", "LimitCORE": "0", "NoNewPrivileges": "yes",
        "OOMPolicy": "kill", "ReadWritePaths": str(ROOT), "BindReadOnlyPaths": " ".join(bindings),
        "TemporaryFileSystem": f"{scratch}:rw,nosuid,nodev,exec,noswap,size=96G,mode=0700,uid=1000,gid=1000",
        "UnsetEnvironment": "HORIZON_S3_ENDPOINT HORIZON_ACCESS_KEY_ID HORIZON_SECRET_ACCESS_KEY HORIZON_PUBLIC_BASE_URL",
        **profile["properties"],
    }
    environment = {
        "JETSTREAMER_HISTORICAL_WORKER_EPOCH231_CONTINUATION": worker,
        "JETSTREAMER_ALLOW_CANDIDATE_RUNTIME": "1", "TMPDIR": str(scratch),
        "CLOUDSDK_CONFIG": str(scratch / "isolated-empty-gcloud"),
        "RAYON_NUM_THREADS": "6", "TOKIO_WORKER_THREADS": "2", "MALLOC_ARENA_MAX": "2", "RUST_MIN_STACK": "67108864",
    }
    args = [f"--property={key}={value}" for key, value in properties.items()]
    args.extend(f"--setenv={key}={value}" for key, value in environment.items())
    argv = [node, "231", str(ROOT / "ledger"), "--verify", "--checkpoint-continuation-plan=" + node_plan["path"],
            "--checkpoint-continuation-plan-sha256=" + node_plan["sha256"]]
    observed = {}

    def on_held(owner):
        observed["producer_iid"] = owner["InvocationID"]

    def confirm(held, plan, sample, clock, next_tick):
        assert sample["producer_invocation_id"] == held["InvocationID"] and sample["trip_reason"] is None
        assert clock["ActiveState"] == "active" and time.monotonic_ns() // 1000 < next_tick
        assert ops.props(GUARD, ["AllowedCPUs", "MemoryMax"]) == {"AllowedCPUs": "54", "MemoryMax": str(1 << 30)}
        names = Path("/proc") / held["ControlPID"]
        namespace = names / "root"
        for row in profile["readonly_bindings"]:
            target = namespace / Path(row["target"]).relative_to("/")
            identity = target.stat()
            assert os.statvfs(target).f_flag & os.ST_RDONLY
            assert (identity.st_dev, identity.st_ino, identity.st_size) == tuple(
                row["identity"][key] for key in ("device", "inode", "bytes"))
        viewed_projection = namespace / projection_view.relative_to("/")
        assert os.statvfs(viewed_projection).f_flag & os.ST_RDONLY
        with viewed_projection.open("rb") as stream:
            assert file_digest(stream, "sha256").hexdigest() == projection_sha
            assert os.fstat(stream.fileno()).st_mode & 0o777 == 0o444
        for name in ("snapshot", "prefix_archive"):
            payload = namespace / Path(profile["node_plan_inputs"][name]["path"]).relative_to("/")
            assert os.statvfs(payload).f_flag & os.ST_RDONLY
        view = namespace / scratch.relative_to("/")
        mounted, = (line.split(" - ", 1)[1].split() for line in (names / "mountinfo").read_text().splitlines()
                    if line.split()[4] == str(scratch))
        usage = os.statvfs(view)
        assert mounted[0] == "tmpfs" and "noswap" in mounted[2].split(",")
        assert usage.f_frsize * usage.f_blocks == profile["scratch_tmpfs_bytes"] and not list(view.iterdir())
        assert (view.stat().st_uid, view.stat().st_mode & 0o777) == (1000, 0o700)
        if time.time() - proof["recorded_unix_seconds"] > 90:
            raise RuntimeError("epoch 231 fit expired before guard release")
        confirmation = current_fit(kit, proof, ROOT, SCOPE, held=True)
        observed["guard_release"] = ops.funds.put(STATE / "guard-release-fit.json", {
            "schema": "foundation-epoch231-hourly-guard-release-fit-v1", "invocation_id": held["InvocationID"],
            "roster": quote, "guard_plan": plan, "node_plan": node_plan, "fit": confirmation,
            "publication_authorized": False,
        })

    template = ops.bound(profile["static_guard_plan"])
    try:
        owner, plan, token, guard_sample = activate_guarded(
            kit, 231, STATE, tokens, UNIT, GUARD, profile["guard"], template, admission, args,
            f"ExecStartPre=/usr/bin/bash {hook} 60 {tokens}", argv, on_held=on_held,
            before_release=confirm, guard_cpuset="54")
        registration = ops.funds.put(STATE / "cadence-registration.json", {
            "schema": "jetstreamer-historical-performance-launch-receipt-v1",
            "kind": SCOPE.kind, "epoch": 231, "unit": UNIT, "run_root": str(ROOT), "invocation_id": owner["invocation_id"],
            "main_pid": owner["main_pid"], "node_path": node, "worker": profile["worker"], "profile": SCOPE.profile,
            "admission": admission, "node_plan": node_plan, "guard_plan": plan, "active_guard": guard_sample,
            "launch_token": token, "guard_release_fit": observed["guard_release"], "evidence": {"units": [owner]},
            "launched": True, "diagnostic_only": True, "canonical_epoch_publication_authorized": False,
            "remote_mutations": False, "r2_mutations": False,
        })
    except BaseException:
        iid = observed.get("producer_iid")
        if iid and ops.props(UNIT, ["InvocationID"])["InvocationID"] == iid:
            subprocess.run(["systemctl", "stop", UNIT], check=True, timeout=25)
        if iid and (STATE / "guard-plan.json").is_file():
            for unit in (TIMER, GUARD):
                if ops.props(unit, ["LoadState"])["LoadState"] != "not-found":
                    subprocess.run(["systemctl", "stop", unit], check=True, timeout=25)
        raise
    # The watcher retains PID 1's process reference while the producer executes.
    subprocess.run([
        "systemd-run", "--quiet", "--service-type=exec", f"--unit={WATCHER}",
        "--property=AllowedCPUs=54", "--property=MemoryMax=256M",
        "--property=MemorySwapMax=0", "--property=RuntimeMaxSec=11100",
        "--property=Restart=on-failure", "--property=RestartSec=15",
        "--property=StartLimitIntervalSec=600", "--property=StartLimitBurst=4",
        "--property=TasksMax=32", "--property=LimitCORE=0", "--property=UMask=0077",
        "--property=ProtectSystem=strict", "--property=ProtectHome=read-only",
        "--property=PrivateNetwork=yes", "--property=NoNewPrivileges=yes",
        f"--property=ReadWritePaths={STATE}", "--", monitor, "monitor-hourly231-terminal",
        registration["sha256"],
    ], check=True, timeout=15)
    watcher = ops.props(WATCHER, ["ActiveState", "InvocationID", "MainPID"])
    assert watcher["ActiveState"] == "active" and int(watcher["MainPID"]) > 0
    ops.funds.put(STATE / "terminal-watcher.json", {
        "schema": "foundation-epoch231-hourly-terminal-watcher-v1", "unit": WATCHER,
        "registration": registration, "artifact": TERMINAL, "acceptance": TERMINAL_ACCEPTANCE,
        "watcher": watcher, "publication_authorized": False,
    })
    return registration


def running_owners():
    listed = subprocess.check_output([
        "systemctl", "list-units", "--type=service", "--state=running,activating", "--plain", "--no-legend", "--no-pager",
    ], text=True, timeout=15)
    return {line.split()[0] for line in listed.splitlines()
            if line.startswith(("horizon-", "foundation-", "archive-", "jetstreamer-", "qa-", "epoch"))}


if __name__ == "__main__":
    assert __debug__ and os.geteuid() == 0 and sys.argv[1:] == ["--run"]
    os.umask(0o077)
    kit = load_existing()
    assert os.environ["CODEX_THREAD_ID"] == kit.replay.THREAD
    for source in (Path(__file__), Path(current_fit.__code__.co_filename), Path(activate_guarded.__code__.co_filename)):
        assert source.read_bytes() == git("show", f"origin/account-updates:{SOURCE / source.name}")
    installed = cadence.checked_release()
    assert f"argv[]=/usr/bin/python3 -B {installed['successor_cycle']['path']} run ;" in kit.ops.props(
        "foundation-publication-cadence-v222.service", ["ExecStart"])["ExecStart"]
    with kit.partition.take():
        remote = inventory(kit, epoch=231, unit="foundation-231-hourly-99811168-inventory-v1")
        roster_image = kit.ops.checked_image(installed["roster"])
        quote_dir = BASE / f"horizon262-foundation-roster-231-99811168-admission-{time.time_ns()}"
        before = running_owners()
        # The native tool owns the cadence lock during measurement.
        subprocess.run([roster_image, quote_dir, "--hourly231-99811168-quote"], check=True, timeout=25)
        quote = kit.ops.ref(quote_dir / "roster.json")
        measured = kit.ops.bound(quote)
        guards = {row["unit"] for row in measured["periodic_guards"].values()}
        with (CONTROL / "cycle.lock").open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            assert kit.ops.props("foundation-publication-cadence-v222.service", ["ActiveState", "Job"]) == {
                "ActiveState": "inactive", "Job": ""}
            assert running_owners() - guards == before - guards, "active roster changed after the epoch 231 quote"
            print(launch(kit, quote, remote))
