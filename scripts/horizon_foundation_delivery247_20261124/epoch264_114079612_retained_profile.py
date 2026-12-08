"""Seal the next retained epoch 264 profile from the fixture and predecessor receipts."""

import json
import os
from pathlib import Path
import runpy


BASE = Path("/var/lib/jetstreamer")
ASSETS = BASE / "horizon264-114079612-retained-split-fixture-tools-v1"
QUALIFICATION = BASE / "horizon264-114079612-retained-split-fixture-preflight-v1"
STATE = BASE / "horizon264-114079612-retained-split-v1"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-264-114079612-retained-split-v1")
PROSPECT = BASE / "horizon264-114079612-retained-source-prospect-v1/source.json"


def main():
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    helper = BASE / "horizon224-231-retained-overlap-actors-v1/overlap-v16.py"
    ops = runpy.run_path(str(helper))
    ref, bound, seal = (ops[k] for k in ("ref", "bound", "seal"))
    assert ref(helper)["sha256"] == "31ac82e5f96ad654a896247001e468921e248a45a7a30e171794613e169b5f0b"
    prospect_ref = ref(PROSPECT)
    assert prospect_ref["sha256"] == "5c9887724bff4fe3a17fa659a913c1d8c33cbb06d775b913a7c28ea1352c9037"
    prospect = bound(prospect_ref)
    cutoff = bound(ref(QUALIFICATION / "verified-drain.json"))
    fit = bound(cutoff["fit"])
    fixture = bound(cutoff["fixture"])
    cli = bound(cutoff["namespace"])
    scope_ref = ref(ASSETS / "scope.json")
    scope = bound(scope_ref)
    assert cli["scope"] == scope_ref and cli["closed"] and cli["native_mount_and_cli_preflight_passed"]
    assert cli["worker_started"] is fixture["actual_historical_worker_started"] is False
    assert fixture["fixture_drained"] and fixture["first_protected_worker"]
    assert fixture["readonly_input_count"] == cli["read_only_projections"] == len(scope["bindings"]) == 7
    assert scope["extent"] == prospect_ref and cli["scratch_tmpfs_noswap_bytes"] == 288 << 30
    assert fixture["guard"] == cutoff["guard"] == fit["guard"] == ref(fit["guard"]["path"])
    proof = bound(fit["guard_build"])
    assert proof["guard"] == fit["guard"] and proof["publication_authorized"] is False
    assert (prospect["first_slot"], prospect["last_slot"], prospect["positions"], prospect["finalized_blocks"]) == (
        114_058_311, 114_079_612, 21_302, 20_000)
    prior = bound(prospect["predecessor_profile"])
    terminal = bound(prospect["predecessor_terminal"])
    drain = bound(prospect["predecessor_poh_drain"])
    poh = bound(drain["completion"])
    assert terminal["guard_drained"] and terminal["producer_drained"] and terminal["failure"] is None
    assert terminal["private_output"]["terminal_checkpoint"] == prospect["seam"]
    assert poh["verified"] and poh["full_poh_verified"] and drain["pid1_success_cursor"]
    assert poh["terminal"] == prospect["predecessor_terminal"] and poh["producer_invocation"] == terminal["invocation_id"]
    assert poh["archive"] == terminal["private_output"]["archive"]
    assert scope["node"] == prior["node"] == prospect["node"] and scope["worker"] == prior["worker"] == prospect["worker"]
    assert scope["custody"] == prior["bootstrap_custody"] == prospect["bootstrap_custody"]
    assert scope["retained_compact_indexes"] == prior["retained_compact_indexes"]
    assert ROOT.exists() is False
    STATE.mkdir(mode=0o750)
    os.chown(STATE, 0, 1000)
    STATE.chmod(0o750)

    def publish(name, data):
        path = STATE / name
        with path.open("xb") as stream:
            os.fchown(stream.fileno(), 0, 1000)
            os.fchmod(stream.fileno(), 0o440)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        return ref(path)

    checkpoints = publish("epoch-hashes.txt", Path(scope["checkpoint"]["path"]).read_bytes())
    assert checkpoints["sha256"] == prospect["checkpoint_names"]["sha256"]
    source_ref = seal(STATE / "source.json", {
        **prospect, "schema": "foundation-epoch264-114079612-retained-source-preparation-v1",
        "prospect": prospect_ref, "bootstrap_slot": prospect["retained_bootstrap_slot"],
        "node_candidate": scope["node"], "historical_worker": scope["worker"],
        "prior_profile": prospect["predecessor_profile"], "predecessor_frozen_bank": prospect["seam"],
        "expected_finalized_blocks": prospect["finalized_blocks"], "guard_and_native_profile_qualified": True,
    })
    manifest = bound(scope["manifest"])
    for row in manifest["entries"]:
        row["path"] = str(ROOT / Path(row["path"]).relative_to(scope["fixture"]))
    manifest_ref = publish("slot-ranges-override.json", (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode())
    bindings = []
    for qualified, original in zip(scope["bindings"], prior["readonly_bindings"], strict=True):
        assert all(qualified[key] == original[key] for key in ("path", "device", "inode", "sha256", "size", "ctime_ns", "mtime_ns"))
        bindings.append({**original, "destination": str(ROOT / Path(qualified["destination"]).relative_to(scope["fixture"]))})
    extent = seal(STATE / "recorded-extent.json", {
        "schema": "foundation-epoch264-114079612-retained-recorded-extent-v1", "source": source_ref,
        "recorded_start_slot": prospect["first_slot"], "recorded_end_slot": prospect["last_slot"],
        "recorded_positions": prospect["positions"], "recorded_poh_blocks": prospect["finalized_blocks"],
        "warmup_positions": 0, "warmup_blocks": 0, "publication_authorized": False,
    })
    argv = [arg.replace(scope["fixture"], str(ROOT)).replace(scope["checkpoint"]["path"], checkpoints["path"]) for arg in scope["argv"]]
    env = {key: str(value).replace(scope["fixture"], str(ROOT)) for key, value in scope["env"].items()}
    env.update({
        "JETSTREAMER_HISTORICAL_WORKER_V1_7_15": scope["worker"]["path"],
        "JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST": manifest_ref["path"],
        "JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST_SHA256": manifest_ref["sha256"],
        "JETSTREAMER_ENFORCE_ARCHIVE_HASH": "1", "JETSTREAMER_PRUNE_EPOCH_SNAPSHOTS": "0",
    })
    runner = ref(ASSETS / "epoch227_checkpoint_startup.py")
    issuer = ref(ASSETS / "epoch227_split_startup.py")
    assert runner["sha256"] == fixture["runner_sha256"] and issuer["sha256"] == fixture["issuer_sha256"]
    profile = {
        **prior, "schema": "foundation-epoch264-114079612-retained-split-profile-v1",
        "unit": "horizon-qualify-264-114079612-retained-split-v1.service",
        "guard_unit": "horizon-264-114079612-retained-split-protective-v1.service",
        "terminal_unit": "epoch264-114079612-retained-split-terminal-v1.service",
        "run_root": str(ROOT), "state": str(STATE), "source": source_ref, "extent": extent,
        "predecessor_terminal": prospect["predecessor_terminal"], "predecessor_poh_drain": prospect["predecessor_poh_drain"],
        "last_slot": prospect["last_slot"], "expected_positions": prospect["positions"],
        "expected_recorded_positions": prospect["positions"], "expected_poh_blocks": prospect["finalized_blocks"],
        "expected_recorded_poh_blocks": prospect["finalized_blocks"],
        "expected_terminal_accounts_hash": prospect["terminal_accounts_hash"],
        "expected_terminal_blockhash": prospect["terminal_blockhash"],
        "checkpoint_names": checkpoints, "slot_ranges_manifest": manifest_ref, "readonly_bindings": bindings,
        "argv": argv, "environment": env, "archive": str(ROOT / "output/epoch-264-slots-114058311-114079612.jet"),
        "guard": fit["guard"], "guard_build": proof["build"], "runner": runner, "issuer": issuer,
        "startup_fixture": cutoff["fixture"], "native_cli_qualification": cutoff["namespace"],
    }
    assert profile["replay_admitted"] is profile["publication_authorized"] is False
    profile_ref = seal(STATE / "profile.json", profile)
    keys = ("epoch", "unit", "source", "first_slot", "recorded_first_slot", "last_slot", "startup_fixture", "native_cli_qualification")
    preflight = seal(STATE / "preflight.json", {**{key: profile[key] for key in keys},
        "schema": "foundation-epoch264-114079612-retained-split-preflight-v1", "profile": profile_ref,
        "worker_execution": False, "publication_authorized": False,
    })
    print(json.dumps({"profile": profile_ref, "preflight": preflight}), flush=True)


if __name__ == "__main__":
    main()
