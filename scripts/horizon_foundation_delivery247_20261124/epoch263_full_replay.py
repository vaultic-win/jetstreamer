"""Run the exact epoch 263 cohort after a fresh Foundation admission."""

import fcntl
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile

from epoch260_full_replay import CONTROL, HOOK, SOURCE, V, activate_guarded, check_fit, git, inventory, load_existing

EPOCH = 263
STATE = V / "horizon263-full-static-replay-v1"
TOKENS = V / "horizon263-full-replay-tokens-v1"
ROSTER_DEPLOYMENT = V / "horizon263-full-registration-roster-v1"
ROSTER_BUILD_SHA = "80c25e555f0d2c6ddf0cffc99a4fb4b228f40a06b94e9d14fdf17b21d7b97493"
ADAPTERS = ("full_replay_observer.py", "replay263.py", "native260262_status.py")
PREVIOUS = {
    "native260262_status.py": "0b798d9974386d0f0863247a73bf3de4e2571d53404dfc68780d53843c179080",
    "guarded_replays.py": "ac3a33b4307ebeed0a2f4d848a64c53215a646501f18af1fc6798d815af45b8d",
}


def registry_with_263(data):
    replacements = (
        (b"import replay262\n", b"import replay262\nimport replay263\n"),
        (b"262: replay262, 271: replay271", b"262: replay262, 263: replay263, 271: replay271"),
    )
    for before, after in replacements:
        assert data.count(before) == 1
        data = data.replace(before, after)
    return data


def replace_control_file(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        try:
            stream.write(data)
            os.fchmod(stream.fileno(), 0o400)
            stream.flush()
            os.fsync(stream.fileno())
            os.replace(temp, path)
            directory = os.open(path.parent, os.O_DIRECTORY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
        finally:
            temp.unlink(missing_ok=True)


def install_cadence(ops, remote):
    receipt = STATE / "cadence-installation.json"
    registry = CONTROL / "guarded_replays.py"
    updated = {name: git("show", f"{remote}:{SOURCE / name}") for name in ADAPTERS}
    source = registry.read_bytes()
    if hashlib.sha256(source).hexdigest() == PREVIOUS[registry.name]:
        updated[registry.name] = registry_with_263(source)
    else:
        original = source.replace(b"import replay262\nimport replay263\n", b"import replay262\n", 1)
        original = original.replace(b"262: replay262, 263: replay263, 271: replay271",
                                    b"262: replay262, 271: replay271", 1)
        assert hashlib.sha256(original).hexdigest() == PREVIOUS[registry.name]
        assert registry_with_263(original) == source
        updated[registry.name] = source
    for name, data in updated.items():
        compile(data, name, "exec")
        target = CONTROL / name
        if target.exists():
            info = target.lstat()
            assert stat.S_ISREG(info.st_mode) and info.st_uid == 0 and not info.st_mode & 0o222
            actual = target.read_bytes()
            assert actual == data or hashlib.sha256(actual).hexdigest() == PREVIOUS.get(name)
        else:
            assert name in ADAPTERS and name not in PREVIOUS and not target.is_symlink()
    if receipt.exists():
        installed = ops.bound(ops.ref(receipt))
        assert all((CONTROL / name).read_bytes() == data for name, data in updated.items())
        assert installed["registry"] == ops.ref(registry)
        assert installed["adapters"] == {name: ops.ref(CONTROL / name) for name in ADAPTERS}
        return ops.ref(receipt)
    for name, data in updated.items():
        target = CONTROL / name
        if not target.exists() or target.read_bytes() != data:
            replace_control_file(target, data)
    return ops.funds.put(receipt, {
        "schema": "foundation-epoch263-full-replay-cadence-installation-v1",
        "epoch": EPOCH, "source_commit": remote, "previous_sha256": PREVIOUS,
        "registry": ops.ref(registry), "adapters": {name: ops.ref(CONTROL / name) for name in ADAPTERS},
        "workers_restarted": False, "publication_authorized": False,
    })


def static_inputs(ops, lane, rehash_bootstrap):
    profile_ref = ops.ref(lane.PROFILE)
    namespace_ref = ops.ref(STATE / "namespace.json")
    assert profile_ref["sha256"] == lane.PROFILE_SHA and namespace_ref["sha256"] == lane.NAMESPACE_SHA
    profile, namespace = ops.bound(profile_ref), ops.bound(namespace_ref)
    assert profile["schema"] == "foundation-epoch263-full-static-producer-profile-v1"
    assert (profile["epoch"], profile["unit"], profile["worker_root"]) == (EPOCH, lane.UNIT, str(lane.ROOT))
    assert not profile["admission_issued"] and not profile["publication_authorized"]
    assert namespace["profile"] == profile_ref and namespace["private_state_writable"]
    assert namespace["host_guard_sees_empty_placeholders"] and not namespace["worker_started"]
    parser = ops.bound(profile["node_parser"])
    packet = ops.bound(profile["input_packet"])
    restore = ops.bound(profile["bootstrap_restore"])
    assert restore["units_drained"] and restore["terminal"]["native_input_qualified"]
    assert not restore["entry_replay"] and parser["node"] == profile["replay_node"]
    for name in ("replay_node", "worker", "guard"):
        ops.checked_image(profile[name])
    ops.checked_image(HOOK)
    ops.bound(parser["preflight"])
    ops.bound(parser["slot_ranges_override"])
    template = ops.bound(profile["static_guard_plan"])
    validation = ops.bound(profile["static_guard_validation"])
    assert validation["validated"] and not validation["producer_signaled"]
    assert validation["plan_sha256"] == profile["static_guard_plan"]["sha256"]
    assert template["unit"] == lane.UNIT and template["worker_root"] == str(lane.ROOT)
    assert template["maximum_root_physical_bytes"] == profile["maximum_root_physical_bytes"]
    bind_args = []
    for rule, mounted in zip(profile["namespace_mounts"], namespace["mounts"], strict=True):
        source, alias = (Path(rule[key]) for key in ("path", "destination"))
        assert source.resolve(strict=True) == source and alias.resolve(strict=True) == alias
        info, empty = source.lstat(), alias.lstat()
        assert empty.st_size == 0 and empty.st_nlink == 1 and empty.st_uid == 1000
        identity = (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)
        assert identity == tuple(rule[key] for key in ("device", "inode", "bytes", "mtime_ns", "ctime_ns"))
        assert info.st_uid == 0 and not info.st_mode & 0o222
        assert mounted["mount_read_only"]
        assert all(mounted[key] == rule[key] for key in ("destination", "device", "inode", "bytes"))
        if rule["path"] != packet["files"][0]["path"] or rehash_bootstrap:
            with source.open("rb") as stream:
                assert hashlib.file_digest(stream, "sha256").hexdigest() == rule["sha256"]
            after = source.lstat()
            assert identity == (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns)
        bind_args.append(f"{source}:{alias}")
    assert len(bind_args) == 4
    return profile_ref, namespace_ref, profile, template, bind_args


def launch(kit, lane, roster_ref, roster_build):
    ops = kit.ops
    profile_ref, namespace_ref, profile, template, binds = static_inputs(ops, lane, rehash_bootstrap=False)
    roster = ops.bound(roster_ref)
    full = roster["full_replay_quote"]
    assert full["bootstrap_restore"] == profile["bootstrap_restore"]
    assert template["minimum_free_bytes"] == roster["capacity"]["guard_floor_bytes"]
    assert roster["capacity"]["disk_shortfall_bytes"] == 0
    assert roster["capacity"]["fits"] is True
    unit, guard = profile["unit"], profile["guard_unit"]
    assert not (STATE / "admission.json").exists() and not TOKENS.exists()
    assert not any((STATE / "guard-receipts").iterdir())
    for name in (unit, guard, guard.removesuffix(".service") + ".timer"):
        assert ops.props(name, ["LoadState", "ActiveState", "Job"]) == {
            "LoadState": "not-found", "ActiveState": "inactive", "Job": ""}
    remote = inventory(kit, epoch=EPOCH, unit="foundation-263-full-replay-inventory")
    capacity = check_fit(kit, roster, profile)
    properties = dict(profile["properties"], BindReadOnlyPaths=" ".join(binds), ReadOnlyPaths=str(TOKENS))
    props = [f"--property={key}={value}" for key, value in properties.items()]
    props.extend(f"--setenv={key}={value}" for key, value in profile["environment"].items())
    TOKENS.mkdir(mode=0o755)
    TOKENS.chmod(0o755)
    admission = ops.funds.put(STATE / "admission.json", {
        "schema": "foundation-epoch263-full-replay-admission-v1", "epoch": EPOCH,
        "profile": profile_ref, "namespace": namespace_ref, "roster": roster_ref, "roster_build": roster_build,
        "fit": capacity, "inventory": remote, "guard_minimum_free_bytes": template["minimum_free_bytes"],
        "publication_authorized": False,
    })

    def record_held(row):
        ops.funds.put(STATE / "held-producer.json", dict(
            unit=unit, invocation_id=row["InvocationID"], admission=admission))

    owner, plan, token, active_guard = activate_guarded(
        kit, EPOCH, STATE, TOKENS, unit, guard, profile["guard"], template, admission, props,
        f"ExecStartPre=/usr/bin/bash {HOOK['path']} 60 {TOKENS}", profile["argv"], on_held=record_held)
    iid = owner["invocation_id"]
    handoff = ops.funds.put(STATE / "handoff.json", {
        "producer": unit, "invocation_id": iid, "guard_plan": plan, "launch_token": token,
        "admission": admission, "ready": False,
    })
    return ops.funds.put(lane.REGISTRATION, {
        "schema": "foundation-epoch263-replay-cadence-registration-v1", "epoch": EPOCH,
        "unit": unit, "invocation_id": iid, "main_pid": owner["main_pid"], "run_root": profile["worker_root"],
        "profile": profile_ref, "admission": admission, "handoff": handoff, "active_guard": active_guard,
        "worker": profile["worker"], "ready": False, "publication_authorized": False,
    })


def main():
    assert __debug__ and os.geteuid() == 0
    kit = load_existing()
    assert os.environ["CODEX_THREAD_ID"] == kit.replay.THREAD
    os.umask(0o077)
    sys.path.append(str(CONTROL))
    import replay263

    args = sys.argv[1:]
    if args in (["--check"], ["--verify-inputs"]):
        profile, namespace, _, _, aliases = static_inputs(
            kit.ops, replay263, rehash_bootstrap=args == ["--verify-inputs"])
        print(json.dumps(dict(profile=profile, namespace=namespace, aliases=len(aliases), replay_launched=False)))
        return
    remote = git("rev-parse", "origin/account-updates").decode().strip()
    package = Path(__file__).parent
    startup = Path(sys.modules[activate_guarded.__module__].__file__)
    assert startup == package / "epoch230_checkpoint_continuation_launch.py"
    for candidate in (Path(__file__), package / "epoch260_full_replay.py", startup):
        assert candidate.read_bytes() == git("show", f"{remote}:{SOURCE / candidate.name}")
    if args != ["--install-cadence"]:
        flag, output = args
        quote_root = Path(output)
        assert flag == "--apply" and quote_root.parent == V
        assert quote_root.name.startswith("horizon262-foundation-roster-263-admission-")
        roster_build = kit.ops.ref(ROSTER_DEPLOYMENT / "build-receipt.json")
        build = kit.ops.bound(roster_build)
        assert build["artifact"]["sha256"] == ROSTER_BUILD_SHA
        git("merge-base", "--is-ancestor", build["source_commit"], remote)
        image = kit.ops.checked_image(build["artifact"])
        # The native quote takes and releases the cadence lock itself.
        fit = json.loads(subprocess.check_output([image, quote_root, "--full263-quote"], timeout=80))
        assert fit == kit.ops.ref(quote_root / "roster.json")
    with kit.partition.take(), (CONTROL / "cycle.lock").open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        assert kit.ops.props("foundation-publication-cadence-v222.service", ["ActiveState", "Job"]) == {
            "ActiveState": "inactive", "Job": ""}
        if args == ["--install-cadence"]:
            print(json.dumps(install_cadence(kit.ops, remote)))
            return
        activation = STATE / "cadence-installation-v2.json"
        if not activation.is_file():
            activation = STATE / "cadence-installation.json"
        installation = kit.ops.bound(kit.ops.ref(activation))
        assert installation["epoch"] == EPOCH and installation["registry"] == kit.ops.ref(CONTROL / "guarded_replays.py")
        for name in ADAPTERS:
            assert (CONTROL / name).read_bytes() == git("show", f"{remote}:{SOURCE / name}")
            assert installation["adapters"][name] == kit.ops.ref(CONTROL / name)
        # Freshness, owners, guard timer identities and capacity are checked again in launch.
        print(json.dumps(launch(kit, replay263, fit, roster_build)))


if __name__ == "__main__":
    main()
