"""Seal the stock successor from the verified 99,657,573 terminal, frozen Bank and private namespace."""

import json
import os
import runpy
from hashlib import file_digest
from pathlib import Path

BASE = Path("/var/lib/jetstreamer")
STATE = BASE / "horizon230-99673304-stock-disk-v1"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-230-99673304-stock-v1")
UNIT = "horizon-qualify-230-99673304-stock-disk-v1.service"
GUARD = "horizon-230-99673304-stock-disk-protective-v1"
TERMINAL = "epoch230-99673304-stock-disk-terminal-v1.service"
FIRST, LAST = 99_665_645, 99_673_304
GIB = 1 << 30


def load(path, expected):
    path = Path(path)
    assert path.resolve() == path and path.is_file()
    with path.open("rb") as handle:
        assert file_digest(handle, "sha256").hexdigest() == expected
    return json.loads(path.read_bytes())


old_seal = BASE / "horizon230-99641735-corrected-disk-v1/seal_profile.py"
with old_seal.open("rb") as f:
    assert (
        file_digest(f, "sha256").hexdigest()
        == "d379122c128ca15f93ae18d6634661ee9a33c0141cd37875f95226653705c407"
    )
shared = runpy.run_path(str(old_seal))
reference, document, save, identity = [shared[k] for k in ("reference", "document", "save", "identity")]


def render(state, fixture_sha256):
    folder = BASE / "horizon230-99673304-stock-frozen-bank-dec10-v1"
    config = document(reference(BASE / "horizon230-99673304-stock-workerless-dec10-v1/source.json"))
    held = config["prospective_inputs"]
    assert held["path"] == str(BASE / "horizon230-99673304-stock-replay-preparation-dec10-v1/prospective-inputs.json")
    freeze = document(held)["frozen_bank"]
    assert freeze["path"] == str(folder / "verified-drain.json")
    fixture = reference(
        BASE / "horizon230-99673304-stock-workerless-dec10-v1/verified-drain.json",
        fixture_sha256,
    )
    plan, bank, verified = map(document, (held, freeze, fixture))
    old = document(plan["previous_profile"])
    assert plan["previous_profile"]["path"] == str(BASE / "horizon230-99665644-stock-disk-v1/profile.json")
    source_review = old["compiled_source"]
    compiled = document(source_review)
    assert (compiled["stock_node"], compiled["stock_worker"]) == (plan["node"], plan["worker"])
    scope = document(verified["scope"])
    stdout = document(verified["stdout"])
    checked_bank = document(bank["scope"])
    assert (
        bank["producer_drained"]
        and bank["guard_drained"]
        and bank["result"]["replay_entries_processed"] == 0
        and not bank["publication_authorized"]
    )
    assert bank["result"]["comparison"] == {
        "consensus_match": True,
        "differing_consensus_fields": [],
        "write_version_cursor_match": bank["result"]["checkpoint"]["next_write_version"] == bank["result"]["reference"]["next_write_version"],
    }
    cold = bank["result"]["checkpoint"]
    warm = bank["result"]["reference"]
    assert (
        cold["slot"] == warm["slot"] == FIRST - 1
        and cold == plan["cold_checkpoint"]
        and type(cold["next_write_version"]) is int and cold["next_write_version"] > 0
        and cold["write_count"] == 0
    )
    assert warm == plan["retained_checkpoint"] and type(warm["next_write_version"]) is int and warm["next_write_version"] > 0
    for key in ("slot", "bank_hash", "accounts_hash", "last_blockhash", "capitalization", "transaction_count", "tick_height", "slot_complete"):
        assert type(cold[key]) is type(warm[key]) and cold[key] == warm[key]
    assert (
        scope["inputs"] == held
        and scope["freeze"] == freeze
        and verified["guard_drained"]
        and verified["producer_drained"]
    )
    assert (
        stdout["returncode"] == 1
        and stdout["readonly_inputs"] == 4
        and stdout["kernel_worker_execve_errno"] == "EACCES"
        and stdout["bound_worker_noexec"]
        and not stdout["worker_started"]
    )
    assert stdout["invocation"] == verified["invocation"] and verified["pid1_success_cursor"]
    assert (
        verified["node"] == plan["node"] == scope["node"] == old["node"]
        and verified["worker"] == plan["worker"] == scope["worker"] == old["worker"]
    )
    assert (
        stdout["worker_source_sha256"] == plan["worker"]["sha256"]
        and bank["result"]["worker_handshake"]["backend_id"] == "solana-v1.6.20"
    )
    for asset in (
        plan["node"],
        plan["worker"],
        plan["checkpoint_names"],
        scope["guard"],
        old["guard_fixture"],
        old["ext4_layout_helper"],
        old["producer_deployment"],
    ):
        reference(asset["path"], asset["sha256"])
    previous = document(plan["predecessor_terminal"])
    poh = document(plan["predecessor_full_poh_drain"])
    completion = document(poh["completion"])
    assert (
        previous["state"] == "checkpoint-verified"
        and previous["last_slot"] == FIRST - 1
        and previous["private_output"]["terminal_checkpoint"] == warm
    )
    assert (
        previous["producer_drained"]
        and previous["guard_drained"]
        and previous["publication_authorized"] is False
    )
    assert (
        completion["full_poh_verified"]
        and completion["terminal"] == plan["predecessor_terminal"]
        and completion["archive"] == previous["private_output"]["archive"]
        and not completion["publication_authorized"]
    )
    proposal = document(plan["source"])
    assert proposal["raw_index_used_for_runtime"] is False and proposal["raw_index_census_verified"]
    assert proposal["fresh_gcs_metadata_authenticated"] and proposal["finalized_rpc_census_checked"]
    assert plan["retained_index_strategy"] == "stock compact indexes"
    assert {row["kind"] for row in plan["read_only_source_bindings"]} == {"bootstrap", "genesis", "slot-to-cid", "cid-to-offset-and-size"}
    funds = checked_bank["bootstrap_custody"]
    custody = document(funds)
    slots = proposal["finalized_slots"]
    assert slots == sorted(set(slots)) and (slots[0], slots[-1]) == (FIRST, LAST) and len(slots) == 7200
    assert (
        proposal["first_slot"],
        proposal["last_slot"],
        proposal["positions"],
        proposal["skipped_slots"],
    ) == (FIRST, LAST, 7660, 460)
    src = proposal["input_metadata"]
    assert int(src["bootstrap"]["generation"]) == int(custody["generation"]) == 1633495976349826
    assert (
        int(src["terminal"]["generation"]) == 1633495975239384
        and src["bootstrap"]["accounts_hash"] == cold["accounts_hash"]
    )
    assert proposal["edges"][str(FIRST)]["previousBlockhash"] == cold["last_blockhash"]
    assert proposal["checkpoint_names"]["sha256"] == plan["checkpoint_names"]["sha256"]
    assert Path(plan["checkpoint_names"]["path"]).read_text().splitlines() == [
        src[k]["name"].rsplit("/", 1)[1] for k in ("bootstrap", "terminal")
    ]
    fixture_root = ROOT.with_name(ROOT.name + "-fixture-v1")
    rows = plan["read_only_source_bindings"]
    for production, probe in zip(rows, scope["bindings"], strict=True):
        assert Path(production["destination"]).relative_to(ROOT) == Path(probe["destination"]).relative_to(
            fixture_root
        )
        for k in (*identity(Path(production["path"])), "kind", "sha256", "path"):
            assert production[k] == probe[k]
        assert identity(Path(production["path"])) == {
            k: production[k] for k in identity(Path(production["path"]))
        }
    bootstrap = next(row for row in rows if row["kind"] == "bootstrap")
    assert funds == plan["bootstrap_custody"]
    assert all(bootstrap[k] == custody[k] for k in ("path", "device", "inode", "sha256"))
    assert custody["schema"] == "foundation-epoch230-99665644-direct-bootstrap-custody-v1"
    assert custody["bytes"] == bootstrap["size"] and custody["generation"] == 1633495976349826
    assert custody["single_copy"] and custody["mounts_created"] is False and custody["source"]["sha256"] == plan["source"]["sha256"]
    assert custody["producer_drained"] and custody["readback_drained"] and custody["readback_pid1_success"]
    for ref in (custody["independent_readback"], custody["intake_drain"], custody["restore"]):
        reference(ref["path"], ref["sha256"])
    assert proposal["indexed_bytes"] == plan["indexed_bytes"] == 6244078299
    assert (
        bootstrap["size"] == 10500982787
        and bootstrap["sha256"] == "ef01265dae180f0c9eab165a63d609f69b9e94969387873e19c45b33b48f04a9"
    )
    assert [a.replace(str(fixture_root), str(ROOT)) for a in scope["argv"]] == plan["argv"]
    assert {k: v.replace(str(fixture_root), str(ROOT)) for k, v in scope["environment"].items()} == plan[
        "environment"
    ]
    extent = {
        "schema": "foundation-epoch230-99673304-stock-recorded-extent-v1",
        "source": plan["source"],
        "recorded_start_slot": FIRST,
        "recorded_end_slot": LAST,
        "recorded_positions": 7660,
        "recorded_poh_blocks": 7200,
        "recorded_skips": 460,
        "indexed_bytes": 6244078299,
        "warmup_blocks": 0,
        "warmup_positions": 0,
        "publication_authorized": False,
    }
    extent_ref = save(state / "recorded-extent.json", extent)
    extent_ref["path"] = str(STATE / "recorded-extent.json")
    archive = ROOT / "output" / f"epoch-230-slots-{FIRST}-{LAST}.jet"
    assert "--horizon-output=" + str(archive) in plan["argv"]
    profile = {
        "schema": "foundation-epoch230-99673304-stock-disk-runtime-profile-v1",
        "epoch": 230,
        "unit": UNIT,
        "guard_unit": GUARD,
        "terminal_unit": TERMINAL,
        "state": str(STATE),
        "run_root": str(ROOT),
        "slots": [FIRST, LAST],
        "first_slot": FIRST,
        "last_slot": LAST,
        "bootstrap_slot": FIRST - 1,
        "recorded_first_slot": FIRST,
        "expected_positions": 7660,
        "expected_poh_blocks": 7200,
        "expected_recorded_positions": 7660,
        "expected_recorded_poh_blocks": 7200,
        "expected_warmup_positions": 0,
        "expected_warmup_blocks": 0,
        "expected_terminal_blockhash": proposal["edges"][str(LAST)]["blockhash"],
        "expected_terminal_accounts_hash": src["terminal"]["accounts_hash"],
        "retained_predecessor_write_cursor": warm["next_write_version"],
        "expected_restored_write_cursor": cold["next_write_version"],
        "archive": str(archive),
        "argv": plan["argv"],
        "environment": plan["environment"],
        "node": plan["node"],
        "worker": plan["worker"],
        "compiled_source": source_review,
        "source": plan["source"],
        "prepared_source": plan["source"],
        "extent": extent_ref,
        "producer_deployment": old["producer_deployment"],
        "exact_disk_namespace_fixture": fixture,
        "fixture_pid1_drain": fixture,
        "guard_fixture": old["guard_fixture"],
        "bootstrap_bank_witness": freeze,
        "bootstrap_custody": funds,
        "predecessor_terminal": plan["predecessor_terminal"],
        "predecessor_poh_drain": plan["predecessor_full_poh_drain"],
        "checkpoint_names": plan["checkpoint_names"],
        "readonly_bindings": rows,
        "readonly_directories": ["ledger/compact-indexes"],
        "ext4_layout_helper": old["ext4_layout_helper"],
        "guard": scope["guard"],
        "scratch_fstype": "ext4",
        "kernel_tree_quota": False,
        "tmpfs_bytes": 0,
        "swap_bytes": 0,
        "disk_bytes_whole_tree": 192 * GIB,
        "filesystem_guard_sampling_allowance_bytes": 10 * GIB,
        "disk_bytes_evidence": 128 << 20,
        "placement_home_bytes": 202 * GIB + (128 << 20),
        "producer_ram_bytes": 144 * GIB,
        "guard_ram_bytes": GIB,
        "terminal_ram_bytes": 2 * GIB,
        "startup_controller_ram_bytes": 512 << 20,
        "cpu_selection": {"producer": list(range(32, 38)), "guard": 38, "terminal": 39},
        "guard_cpu": 38,
        "terminal_cpu": 39,
        "exclusive_cpus": [*range(32, 40), *range(96, 104)],
        "properties": {
            "AllowedCPUs": "32-37",
            "CPUAffinity": "32-37",
            "MemoryMax": str(144 * GIB),
            "MemorySwapMax": "0",
            "RuntimeMaxSec": "21600",
            "NoNewPrivileges": "yes",
            "ProtectHome": "read-only",
            "ProtectSystem": "strict",
        },
        "filesystem_device": ROOT.parent.stat().st_dev,
        "retained_input_bytes_to_transfer": 0,
        "runtime_maximum_seconds": 21600,
        "production_admitted": False,
        "publication_authorized": False,
    }
    prof = save(state / "profile.json", profile)
    prof["path"] = str(STATE / "profile.json")
    preflight = {
        "schema": "foundation-epoch230-99673304-stock-disk-preflight-v1",
        "profile": prof,
        "first_slot": FIRST,
        "last_slot": LAST,
        "restored_bank": freeze,
        "bootstrap_custody": funds,
        "predecessor_terminal": plan["predecessor_terminal"],
        "predecessor_poh_drain": plan["predecessor_full_poh_drain"],
        "verified_predecessor": poh["completion"],
        "compiled_source": source_review,
        "exact_disk_namespace_fixture": fixture,
        "fixture_pid1_drain": fixture,
        "qualified_namespace_stdout": verified["stdout"],
        "fixture_inputs": scope["bindings"],
        "fixture_scope": verified["scope"],
        "native_mount_and_cli_preflight_passed": True,
        "worker_started": False,
        "production_admitted": False,
        "publication_authorized": False,
    }
    pre = save(state / "preflight.json", preflight)
    pre["path"] = str(STATE / "preflight.json")
    return {"profile": prof, "preflight": pre, "extent": extent_ref}


if __name__ == "__main__":
    import sys

    assert __debug__ and os.geteuid() == 0 and len(sys.argv) == 3 and sys.argv[1] == "seal"
    assert len(sys.argv[2]) == 64 and all(char in "0123456789abcdef" for char in sys.argv[2])
    if not STATE.exists():
        STATE.mkdir(mode=0o750)
        os.chown(STATE, 0, 1000)
        os.chmod(STATE, 0o750)
    assert STATE.resolve() == STATE and STATE.stat().st_uid == 0 and not STATE.stat().st_mode & 0o022
    print(json.dumps(render(STATE, sys.argv[2])))
