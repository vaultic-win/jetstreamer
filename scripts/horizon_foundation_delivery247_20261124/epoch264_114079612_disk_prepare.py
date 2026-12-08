"""Render the root-sealed epoch 264 production files from the drained ext4 fixture."""

import hashlib
import json
import os
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
STATE = BASE / "horizon264-114079612-retained-disk-v1"
UNIT = "horizon-qualify-264-114079612-retained-disk-v1.service"
GUARD = "horizon-264-114079612-retained-disk-protective-v1"
TERMINAL = "epoch264-114079612-retained-disk-terminal-v1.service"
MONITOR = "monitor-hourly264-114079612-disk-terminal"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-264-114079612-retained-disk-v1")
FIXTURE = BASE / "horizon264-114079612-retained-disk-preparation-v1-fixture"
FIXTURE_DRAIN = {
    "path": str(FIXTURE / "verified-drain.json"),
    "sha256": "2a1f0b4ae0245ee2345fb3b317bfdef7f46ef3b005e7ce3cc5ca842ca8fb43cd",
}
FIXTURE_PID1 = {
    "path": str(FIXTURE / "pid1-drain-proof.json"),
    "sha256": "d393bcf6e57ee73d56fa4a7e3527dfae5cae07601b7e0744582f868929b0befc",
}
COMMON = BASE / "horizon212-91635541-private-verification-v1/dispatch-v2.py"
COMMON_SHA = "c07d3c22dc345023817301fe3870811d303984231039c4374187496dd542e1ba"
ACTORS = BASE / "horizon230-99633916-disk-actors-v2"
ASSETS = {
    "disk_startup.py": "a6d62651c07650c46ee91e6caa0f78935d7a78f43209b3d9f5b881969ca71540",
    "disk_layout.py": "844e0de64832a271200cd73caa1110f3263625a3375dcadf61f7c72e4f937c1b",
    "epoch227_split_startup.py": "c6e2738e244055bfb095a8cc2c710f1402009c7cf87524d90e53c7b2f126ccb5",
    "epoch229_demotion_startup.py": "6a8ce44b084c2efdd3b6972b453bb63daac8333a30f4d26aa69610eed66c17bf",
}
PROFILE_SCHEMA = "foundation-epoch264-114079612-disk-runtime-profile-v1"
PREFLIGHT_SCHEMA = "foundation-epoch264-114079612-disk-preflight-v1"
STATE230 = "/var/lib/jetstreamer/horizon230-99633916-disk-production-v1"


def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def reference(path, data):
    return {"path": str(path), "sha256": sha(data)}


def common():
    assert sha(COMMON.read_bytes()) == COMMON_SHA
    return runpy.run_path(str(COMMON))


def render_startup(raw, profile, profile_sha):
    assert sha(raw) == ASSETS["disk_startup.py"]
    text = raw.decode()
    substitutions = {
        "horizon-qualify-230-retained-99633916-disk-v1.service": UNIT,
        "/home/ubuntu/.jetstreamer-private/qualification-230-retained-99633916-split-v1": str(ROOT),
        STATE230: str(STATE),
        "/var/lib/jetstreamer/horizon230-99633916-disk-preparation-v1/runtime-profile.json": str(STATE / "profile.json"),
        "73d67a29327c050bb1f98d06af6e62dcf2300c4d8985167c7a15d67b18d24b93": profile_sha,
        "horizon-230-retained-99633916-disk-protective-v1.timer": GUARD + ".timer",
        "464 << 30": "424 << 30",
        "/var/lib/jetstreamer/horizon230-99633916-retained-namespace-fixture-v1/jetstreamer-node":
            profile["node"]["path"],
        "foundation-epoch230-99633916-disk-": "foundation-epoch264-114079612-disk-",
        "[99603084, 99633916]": "[114058311, 114079612]",
    }
    for old, new in substitutions.items():
        assert old in text, old
        text = text.replace(old, new)
    assert STATE230 not in text and "99633916" not in text
    compile(text, str(STATE / "assets/disk_startup.py"), "exec")
    return text.encode()


def bundle():
    ops = common()
    ref, bound = ops["reference"], ops["bound"]
    drain = bound(FIXTURE_DRAIN)
    pid1 = bound(FIXTURE_PID1)
    scope = bound(drain["fixture_scope"])
    observed = bound(drain["stdout"])
    original, fixture = scope["profile"], scope["workerless_preflight"]
    assert pid1["verified_drain"] == FIXTURE_DRAIN and len(pid1["pid1"]) == 2
    assert drain["fixture_drained"] is drain["namespace_preflight_passed"] is True
    assert drain["worker_started"] is drain["production_admitted"] is drain["publication_authorized"] is False
    assert observed["fixture_invocation"] == drain["producer"]["InvocationID"]
    assert observed["worker_started"] is False and observed["node_exit"] != 0
    assert observed["scratch_fstype"] == "ext4" and observed["scratch_device"] == original["filesystem_device"]
    assert observed["tmpfs_bytes"] == original["tmpfs_bytes"] == original["swap_bytes"] == 0
    assert all(marker in observed["node_log"] for marker in fixture["expected_log_markers"])
    assert len(original["readonly_bindings"]) == len(fixture["bindings"]) == len(observed["bindings"]) == 7
    for source, bind, inode in zip(original["readonly_bindings"], fixture["bindings"], observed["bindings"], strict=True):
        assert bind["destination"] == inode["destination"]
        assert Path(bind["destination"]).relative_to(fixture["fixture"]) == Path(source["destination"]).relative_to(ROOT)
        meta = Path(source["path"]).lstat()
        for key, actual in (
            ("device", meta.st_dev), ("inode", meta.st_ino), ("size", meta.st_size),
            ("ctime_ns", meta.st_ctime_ns), ("mtime_ns", meta.st_mtime_ns),
        ):
            assert source[key] == bind[key] == inode["identity"][key] == actual
    for asset in ("node", "worker", "guard", "checkpoint_names"):
        assert ref(original[asset]["path"]) == original[asset]
    previous = bound(original["oom_predecessor"])
    assert previous["state"] == "failed-needs-repair" and previous["producer"]["Result"] == "oom-kill"
    assert previous["guard_drained"] is previous["producer_drained"] is True
    manifest = encoded(scope["relocated_slot_range_manifest"])
    manifest_ref = reference(STATE / "slot-ranges-override.json", manifest)
    assert manifest_ref["sha256"] == original["slot_ranges_manifest"]["sha256"]
    profile = original | {
        "schema": PROFILE_SCHEMA, "state": str(STATE), "slots": [114_058_311, 114_079_612],
        "guard_cpu": 46, "terminal_cpu": 47, "exact_disk_namespace_fixture": FIXTURE_DRAIN,
        "fixture_pid1_drain": FIXTURE_PID1, "slot_ranges_manifest": manifest_ref,
        "environment": original["environment"] | {
            "JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST": manifest_ref["path"],
        },
    }
    profile_bytes = encoded(profile)
    profile_ref = reference(STATE / "profile.json", profile_bytes)
    preflight = encoded({
        "schema": PREFLIGHT_SCHEMA, "profile": profile_ref, "exact_disk_namespace_fixture": FIXTURE_DRAIN,
        "fixture_pid1_drain": FIXTURE_PID1, "fixture_inputs": observed["bindings"],
        "bootstrapped_from": profile["bootstrap_custody"], "first_slot": profile["first_slot"],
        "last_slot": profile["last_slot"], "native_mount_and_cli_preflight_passed": True,
        "worker_started": False, "production_admitted": False, "publication_authorized": False,
    })
    files = {"profile.json": profile_bytes, "preflight.json": preflight, "slot-ranges-override.json": manifest}
    for name, expected in ASSETS.items():
        raw = (ACTORS / name).read_bytes()
        assert sha(raw) == expected
        files[f"assets/{name}"] = render_startup(raw, profile, profile_ref["sha256"]) if name == "disk_startup.py" else raw
    return files


def main():
    assert __debug__ and os.geteuid() == 0 and len(sys.argv) == 2
    destination = Path(sys.argv[1])
    assert destination.is_absolute() and destination.is_relative_to("/home/ubuntu/.jetstreamer-private")
    assert not destination.exists()
    files = bundle()
    destination.mkdir(mode=0o700)
    (destination / "assets").mkdir(mode=0o700)
    for name, data in files.items():
        with (destination / name).open("xb") as stream:
            os.fchmod(stream.fileno(), 0o400)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
    for directory in (destination / "assets", destination):
        fd = os.open(directory, os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    print(json.dumps({name: reference(STATE / name, data) for name, data in files.items()}, sort_keys=True))


if __name__ == "__main__":
    main()
