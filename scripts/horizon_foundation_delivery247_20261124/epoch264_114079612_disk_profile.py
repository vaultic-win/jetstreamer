"""Prepare the measured Foundation ext4 alternative for the epoch 264 OOM retry.

This command writes a draft and relocated slot-range manifest to stdout. It does
not create the run tree, mount inputs, reserve resources or launch a service.
"""

import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys

BASE = Path("/var/lib/jetstreamer")
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-264-114079612-retained-disk-v1")
STATE = BASE / "horizon264-114079612-retained-disk-preparation-v1"
UNIT = "horizon-qualify-264-114079612-retained-disk-v1.service"
GUARD = "horizon-264-114079612-retained-disk-protective-v1"
TERMINAL = "epoch264-114079612-retained-disk-terminal-v1.service"
ORIGINAL_PROFILE = {
    "path": str(BASE / "horizon264-114079612-retained-split-v2/profile.json"),
    "sha256": "0b4c4dc9d37695f196428f6cd5da84f4eac23d58ffbef23c274b0df6084955c1",
}
OOM_TERMINAL = {
    "path": str(BASE / "horizon264-114079612-retained-split-v1/terminal.json"),
    "sha256": "8a3408dd1d737ce3618e60936a92cde2a9242a813d615bafa8b6b2f959011db1",
}
EXT4_FIXTURE = {
    "path": str(BASE / "horizon230-99633916-disk-layout-fixture-v2/acceptance.json"),
    "sha256": "ac612c81f8ed3b196eb5fa4713d8014868d1ed81572d21f492d63d97bef14b5a",
}
LAYOUT = {
    "path": str(BASE / "horizon230-99633916-disk-actors-v2/disk_layout.py"),
    "sha256": "844e0de64832a271200cd73caa1110f3263625a3375dcadf61f7c72e4f937c1b",
}
GUARD_IMAGE = {
    "path": str(BASE / "horizon229-98947168-scratch96-guard-v1/guard"),
    "sha256": "12ac337d91cc66e53c1b1038a48205cf161adf21aa7c2734316afdc18bc98da9",
}
DEVICE = 66305
FIRST, LAST = 114_058_311, 114_079_612
CPUS = (56, 57, 59, 60)
GUARD_CPU, TERMINAL_CPU = 46, 47
WHOLE_TREE = 424 << 30
SAMPLING = 10 << 30
EVIDENCE = 128 << 20
PRODUCER_MEMORY = 144 << 30
GUARD_MEMORY = 1 << 30
TERMINAL_MEMORY = 2 << 30
STARTUP_MEMORY = 512 << 20

TURNOVER_229 = "horizon-qualify-229-hourly-98978468-bank98977566-trace-v1.service"
TURNOVER_230 = "horizon-qualify-230-retained-99633916-disk-v1.service"
WATCHER_230 = "epoch230-retained-99633916-disk-terminal-v1.service"
ASSEMBLY_296 = "foundation-296-v4-private-assembly-v2.service"
COMPARE_229 = "qa-foundation-229-98977566-trace-overlap-v1.service"
VERIFY_230 = "qa-foundation-230-99633916-private-verification-v1.service"
VERIFY_296 = "foundation-296-v4-private-verification-v1.service"


def bind(reference, decode=True, executable=False):
    path = Path(reference["path"])
    metadata = path.lstat()
    assert path.resolve() == path and stat.S_ISREG(metadata.st_mode), path
    assert metadata.st_uid == 0 and not metadata.st_mode & 0o222, path
    if executable:
        assert metadata.st_mode & 0o100, path
    with path.open("rb") as data:
        assert hashlib.file_digest(data, "sha256").hexdigest() == reference["sha256"], path
    return json.loads(path.read_bytes()) if decode else path


def json_bytes(document):
    return (json.dumps(document, indent=2, sort_keys=True) + "\n").encode()


def relocate(value, previous, target):
    if value == str(previous) or value.startswith(str(previous) + "/"):
        return str(target) + value[len(str(previous)):]
    if "=" in value:
        option, parameter = value.split("=", 1)
        if parameter == str(previous) or parameter.startswith(str(previous) + "/"):
            return option + "=" + relocate(parameter, previous, target)
    return value


def binding_kind(path, root):
    leaf = path.relative_to(root)
    if leaf.parts[0] == "input" and leaf.name.startswith("snapshot-114058310-"):
        return "bootstrap"
    if leaf == Path("ledger/genesis.tar.bz2"):
        return "genesis"
    if leaf.parts[0] == "index" and leaf.name in ("epoch-263-slot-ranges.raw", "epoch-264-slot-ranges.raw"):
        return "raw-slot-range"
    if leaf.parts[:2] == ("ledger", "compact-indexes"):
        if leaf.name.endswith("-mainnet-slot-to-cid.index"):
            return "slot-to-cid"
        if leaf.name.endswith("-mainnet-cid-to-offset-and-size.index"):
            return "cid-to-offset-and-size"
    raise AssertionError(f"foreign retained input target {leaf}")


def project_inputs(rows, original_root):
    bindings = []
    seen = set()
    for row in rows:
        source, target = Path(row["path"]), Path(row["destination"])
        assert source.resolve() == source and target.is_relative_to(original_root), row["destination"]
        assert not source.is_relative_to(ROOT) and target not in seen
        seen.add(target)
        observed = source.lstat()
        assert stat.S_ISREG(observed.st_mode)
        assert (
            observed.st_dev, observed.st_ino, observed.st_size, observed.st_ctime_ns,
            observed.st_mtime_ns, observed.st_uid, observed.st_gid, stat.S_IMODE(observed.st_mode),
        ) == tuple(row[k] for k in ("device", "inode", "size", "ctime_ns", "mtime_ns", "uid", "gid", "mode"))
        assert observed.st_dev == DEVICE
        bindings.append(row | {"destination": relocate(str(target), original_root, ROOT),
                               "kind": binding_kind(target, original_root)})
    assert sorted(row["kind"] for row in bindings) == [
        "bootstrap", "cid-to-offset-and-size", "genesis", "raw-slot-range", "raw-slot-range",
        "slot-to-cid", "slot-to-cid",
    ]
    return bindings


def source_profile():
    assert not ROOT.exists(), "new root must remain uncreated before admission"
    mount = subprocess.check_output(["findmnt", "-n", "-T", str(ROOT.parent), "-o", "FSTYPE"],
                                    text=True, timeout=10).strip()
    assert mount == "ext4" and ROOT.parent.stat().st_dev == DEVICE
    for cpu in (*CPUS, GUARD_CPU, TERMINAL_CPU):
        topology = Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list")
        assert topology.read_text().strip() == f"{cpu},{cpu+64}", topology
    previous = bind(ORIGINAL_PROFILE)
    failure = bind(OOM_TERMINAL)
    fixture = bind(EXT4_FIXTURE)
    assert failure["invocation_id"] == "db160f76284043629a03d42d3bff3784"
    assert failure["producer"]["Result"] == "oom-kill" and failure["producer"]["ExecMainStatus"] == "9"
    assert failure["guard_drained"] and failure["producer_drained"] and failure["private_output"] is None
    assert fixture["guard"] == GUARD_IMAGE and fixture["scratch_fstype"] == "ext4"
    assert fixture["fixture_drained"] is True and fixture["historical_worker_started"] is False
    assert fixture["unlinked_open_file_probe"]["included_in_tree_sample"] is False
    bind(GUARD_IMAGE, decode=False, executable=True)
    bind(LAYOUT, decode=False)
    for key in ("node", "worker"):
        bind(previous[key], decode=False, executable=True)
    for key in ("source", "extent", "bootstrap_custody", "retained_compact_indexes", "predecessor_poh_drain"):
        bind(previous[key])
    bind(previous["checkpoint_names"], decode=False)
    assert (previous["epoch"], previous["first_slot"], previous["last_slot"],
            previous["expected_positions"], previous["expected_poh_blocks"]) == (
        264, FIRST, LAST, LAST - FIRST + 1, 20_000)
    assert previous["publication_authorized"] is previous["replay_admitted"] is False
    assert not previous["memory_swap_max_bytes"]
    old_root = Path(previous["run_root"])
    rows = project_inputs(previous["readonly_bindings"], old_root)
    manifest = bind(previous["slot_ranges_manifest"])
    for row in manifest["entries"]:
        assert Path(row["path"]).is_relative_to(old_root / "index")
        row["path"] = relocate(row["path"], old_root, ROOT)
    raw = json_bytes(manifest)
    manifest_ref = {
        "path": str(STATE / "slot-ranges-override.json"),
        "sha256": hashlib.sha256(raw).hexdigest(),
    }
    env = {key: relocate(value, old_root, ROOT) for key, value in previous["environment"].items()}
    env.update(JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST=manifest_ref["path"],
               JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST_SHA256=manifest_ref["sha256"])
    assert env["JETSTREAMER_HISTORICAL_WORKER_V1_7_15"] == previous["worker"]["path"]
    assert env["JETSTREAMER_SKIP_SNAPSHOT_VERIFY"] == "0"
    assert env["JETSTREAMER_ENFORCE_ARCHIVE_HASH"] == "1"
    assert all(env[key] == "2" for key in ("RAYON_NUM_THREADS", "SOLANA_RAYON_THREADS", "TOKIO_WORKER_THREADS"))
    draft = {key: previous[key] for key in (
        "epoch", "bootstrap_slot", "first_slot", "recorded_first_slot", "last_slot", "expected_positions",
        "expected_recorded_positions", "expected_poh_blocks", "expected_recorded_poh_blocks",
        "expected_terminal_accounts_hash", "expected_terminal_blockhash", "expected_warmup_positions",
        "expected_warmup_blocks", "node", "worker", "source", "extent", "checkpoint_names",
        "bootstrap_custody", "retained_compact_indexes", "predecessor_poh_drain",
        "predecessor_terminal", "runtime_maximum_seconds",
    )}
    draft.update(
        schema="foundation-epoch264-114079612-retained-disk-profile-draft-v1",
        unit=UNIT, guard_unit=GUARD + ".service", terminal_unit=TERMINAL,
        run_root=str(ROOT), guard=GUARD_IMAGE, oom_predecessor=OOM_TERMINAL, source_profile=ORIGINAL_PROFILE,
        guard_fixture=EXT4_FIXTURE, ext4_layout_helper=LAYOUT, native_cli_qualified=False,
        readonly_bindings=rows, readonly_directories=["ledger/compact-indexes"],
        argv=[relocate(argument, old_root, ROOT) for argument in previous["argv"]],
        environment=env, archive=relocate(previous["archive"], old_root, ROOT),
        slot_ranges_manifest=manifest_ref, scratch_fstype="ext4", filesystem_device=DEVICE,
        retained_input_bytes_to_transfer=0, tmpfs_bytes=0, swap_bytes=0,
        cpu_selection={"producer": CPUS, "guard": GUARD_CPU, "terminal": TERMINAL_CPU},
        exclusive_cpus=sorted({*CPUS, GUARD_CPU, TERMINAL_CPU} | {
            cpu + 64 for cpu in (*CPUS, GUARD_CPU, TERMINAL_CPU)
        }),
        producer_ram_bytes=PRODUCER_MEMORY, guard_ram_bytes=GUARD_MEMORY, terminal_ram_bytes=TERMINAL_MEMORY,
        startup_controller_ram_bytes=STARTUP_MEMORY,
        disk_bytes_whole_tree=WHOLE_TREE, filesystem_guard_sampling_allowance_bytes=SAMPLING,
        disk_bytes_evidence=EVIDENCE, placement_home_bytes=WHOLE_TREE + SAMPLING + EVIDENCE,
        properties={"AllowedCPUs": "56-57,59-60", "CPUAffinity": "56-57,59-60",
                    "MemoryMax": str(PRODUCER_MEMORY), "MemorySwapMax": "0", "RuntimeMaxSec": "21600",
                    "ProtectSystem": "strict", "ProtectHome": "read-only", "NoNewPrivileges": "yes"},
        kernel_tree_quota=False, production_admitted=False, publication_authorized=False,
    )
    assert draft["argv"][0] == draft["node"]["path"]
    assert str(ROOT / "scratch") == draft["environment"]["TMPDIR"]
    return {"profile": draft, "relocated_slot_range_manifest": manifest,
            "workerless_preflight": workerless_preflight(draft, manifest)}


def workerless_preflight(profile, manifest):
    fixture = ROOT.with_name(ROOT.name + "-fixture")
    fixture_manifest = STATE.with_name(STATE.name + "-fixture") / "slot-ranges-override.json"
    bindings = [
        row | {"destination": relocate(row["destination"], ROOT, fixture)}
        for row in profile["readonly_bindings"]
    ]
    fixture_manifest_body = manifest | {
        "entries": [row | {"path": relocate(row["path"], ROOT, fixture)} for row in manifest["entries"]]
    }
    env = {key: relocate(value, ROOT, fixture) for key, value in profile["environment"].items()}
    missing_worker = fixture / "worker-intentionally-absent"
    env.update(
        JETSTREAMER_HISTORICAL_WORKER_V1_7_15=str(missing_worker),
        JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST=str(fixture_manifest),
        JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST_SHA256=hashlib.sha256(
            json_bytes(fixture_manifest_body)
        ).hexdigest(),
    )
    return {
        "schema": "foundation-epoch264-114079612-retained-ext4-preflight-plan-v1",
        "fixture": str(fixture), "bindings": bindings, "environment": env,
        "argv": [relocate(arg, ROOT, fixture) for arg in profile["argv"]],
        "manifest_path": str(fixture_manifest), "manifest": fixture_manifest_body,
        "expected_missing_worker": str(missing_worker),
        "expected_log_markers": [
            "bootstrap 114058310", "114058311..=114079612", "snapshot verification: 4 snapshot hash(es)",
            "solana-v1.7.15", str(missing_worker), "No such file or directory",
        ],
        "fixture_constraints": {
            "uid": 1000, "swap_bytes": 0, "private_network": True, "scratch_fstype": "ext4",
            "memory_bytes": 2 << 30, "timeout_seconds": 60, "scratch_and_output_empty_after_probe": True,
        },
        "require_exact_readonly_inode_bindings": True,
        "preflight_executed": False, "historical_worker_started": False,
    }


def turnover_quote(census, support_memory_bytes, support_disk_bytes):
    capacity = census["capacity"]
    owners = census["owners"]
    assert census["schema"] == "foundation-active-capacity-census-v1" and census["admission_issued"] is False
    assert capacity["fits"] and capacity["protected_226_suffix_state"] == "verified-closed"
    assert census["filesystem_device"] == DEVICE and support_memory_bytes >= 0 and support_disk_bytes >= 0
    released = {}
    for unit in (TURNOVER_229, TURNOVER_230, WATCHER_230, ASSEMBLY_296):
        if unit in owners:
            observed = owners[unit]
            hard = int(observed["systemd"]["MemoryMax"])
            assert hard > 0 and observed["systemd"]["Id"] == unit
            released[unit] = {"invocation_id": observed["systemd"]["InvocationID"], "hard_bytes": hard,
                              "remaining_bytes": max(0, hard - observed["memory_current_bytes"])}
    successors = {COMPARE_229: 16 << 30, VERIFY_230: 6 << 30, VERIFY_296: 32 << 30}
    successors = {unit: cap for unit, cap in successors.items() if unit not in owners}
    memory = PRODUCER_MEMORY + GUARD_MEMORY + TERMINAL_MEMORY + STARTUP_MEMORY
    home = WHOLE_TREE + SAMPLING + EVIDENCE
    hard = capacity["host_total_memory_bytes"] - capacity["required_hard_memory_bytes"] - support_memory_bytes - memory
    live = capacity["available_memory_bytes"] - capacity["required_remaining_memory_bytes"] - support_memory_bytes - memory
    next_hard = hard + sum(row["hard_bytes"] for row in released.values()) - sum(successors.values())
    next_live = live + sum(row["remaining_bytes"] for row in released.values()) - sum(successors.values())
    # Current disk obligations and the 296 holder stay charged pending custody.
    # Additional verification receipts are budgeted without crediting archive deletion.
    successor_disk = (64 + 64 + 256) << 20
    return {
        "candidate": {"memory_bytes": memory, "home_bytes": home},
        "current_before_turnover": {"hard_memory_margin_bytes": hard, "live_memory_margin_bytes": live,
                                    "home_margin_bytes": capacity["disk_margin_bytes"] - support_disk_bytes - home},
        "projected_after_measured_turnover": {
            "hard_memory_margin_bytes": next_hard, "live_memory_margin_bytes": next_live,
            "home_margin_bytes": capacity["disk_margin_bytes"] - support_disk_bytes - home - successor_disk,
            "released_only_after_clean_drain": released, "successor_memory_bytes": successors,
            "successor_disk_evidence_bytes": successor_disk, "observed_available_ram_credit_bytes": 0,
            "measured_available_ram_needed_bytes": capacity["available_memory_bytes"] - next_live,
            "live_ram_margin_by_producer_gib": {
                str(gib): next_live + PRODUCER_MEMORY - (gib << 30) for gib in (128, 144, 160)
            },
        },
        "production_admitted": False,
    }


def main():
    assert os.geteuid() == 0 and __debug__
    match sys.argv[1:]:
        case ["draft"]:
            result = source_profile()
        case ["quote", census_path, census_sha, support_ram, support_disk]:
            census = bind({"path": census_path, "sha256": census_sha})
            result = turnover_quote(census, int(support_ram), int(support_disk))
        case _:
            raise AssertionError("choose draft or quote with a sealed census and supplemental charges")
    print(json.dumps(result, indent=2, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
