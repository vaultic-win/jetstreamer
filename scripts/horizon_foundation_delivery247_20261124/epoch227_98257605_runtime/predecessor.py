"""Immutable inputs and semantic obligations for the retained 98,257,605 replay."""
import hashlib
import json
import os
import re
import stat
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = Path("/var/lib/jetstreamer")
OLD_STATE = BASE / "horizon227-checkpoint-98249569-retained-production-v1"
OLD_NAMESPACE = BASE / "horizon227-98249569-retained-workerless-dec11-v2"
OLD_POH = BASE / "horizon227-98249569-private-verification-v1"
OLD_STRICT = BASE / "horizon227-98249569-private-overlap-v1"
PARENT = BASE / "horizon227-98257605-parent-build-dec12-v1"
WORKER = BASE / "horizon227-98257605-worker-build-dec12-v1"
KIT = BASE / "horizon227-98257605-retained-workerless-dec12-v1"
FITTER = BASE / "horizon229-98994104-worker-build-dec12-v1/controls/fit.py"
FIT_SHA = "f95673d2762a6e4e9c3f42dc447b686578739a60183a92599b84638c88ede420"
CHECKS = ["98217355", "98225281", "98233224", "98241655", "98249569"]
SOURCE = HERE.parent / "epoch227_98257605_retained_source/source-preparation.json"
DONOR = HERE.parent / "epoch227_98249569_namespace"
RECIPE = HERE.parent / "epoch227_98257605_parent/recipe-template.json"

def reference(path):
    path = Path(path)
    with path.open("rb") as file:
        return dict(path=str(path), sha256=hashlib.file_digest(file, "sha256").hexdigest())

def checked(ref, path):
    path = Path(path)
    assert Path(ref["path"]) == path == path.resolve()
    meta = path.lstat()
    assert stat.S_ISREG(meta.st_mode) and meta.st_uid == 0 and meta.st_nlink == 1 and not meta.st_mode & 0o222
    assert reference(path) == ref, path
    return json.loads(path.read_bytes())

def validate_predecessor(source, terminal, poh, strict, raw):
    assert source["epoch"] == 227 and source["bootstrap_slot"] == 98217355
    assert sorted(source["observed_checkpoints"]) == CHECKS
    assert all(row["slot"] == int(key) and row["slot_complete"] is True for key,row in source["observed_checkpoints"].items())
    assert terminal["invocation_id"] == "d5adf5a7ad5343d680a435057bb8096a" and terminal["exit_status"] == 0
    assert terminal["producer_drained"] is terminal["guard_drained"] is terminal["terminal_checkpoint_verified"] is True
    assert terminal["publication_authorized"] is False
    assert poh["full_poh_verified"] is True and (poh["positions"],poh["blocks"],poh["skipped_slots"]) == (32214,30300,1914)
    assert poh["terminal_blockhash"] == source["observed_checkpoints"]["98249569"]["last_blockhash"]
    assert strict["successor_invocation"] == terminal["invocation_id"] and strict["strict_overlap_accepted"] is True
    assert strict["normalization_authorized"] is False and (strict["positions"],strict["blocks"],strict["skips"]) == (24300,22800,1500)
    assert raw["bootstrap"] == source["observed_checkpoints"]["98217355"]
    assert raw["terminal"] == source["observed_checkpoints"]["98249569"]
    assert raw["archive_sha256"] == terminal["private_output"]["sha256"]
    assert (raw["bootstrap"]["next_write_version"],raw["terminal"]["next_write_version"]) == (112109474228,112208418753)
    new = source["new_segment"]
    assert (new["first"],new["last"],new["positions"],new["blocks"],new["skips"]) == (98249570,98257605,8036,7500,536)
    assert new["last"] - 98217355 == source["retained_positions"] == 40250 and source["required_strict_overlap_positions"] == 32214

def semantics():
    pins = json.loads((HERE/"predecessor-pins.json").read_bytes())
    v = {key:checked(ref,ref["path"]) for key,ref in pins.items() if key != "manifest"}
    source = json.loads(SOURCE.read_bytes())
    assert reference(SOURCE)["sha256"] == source_sha()
    old_source = json.loads((DONOR/"source-preparation.json").read_bytes())
    manifest = Path(pins["manifest"]["path"])
    assert pins["manifest"] == source["predecessor_manifest"] == reference(manifest)
    assert not manifest.is_symlink() and manifest.stat().st_nlink == 1
    raw = json.loads(manifest.read_bytes())
    for prefix in ("poh","strict"):
        drain = v[prefix+"_drain"]
        assert drain["verifier_drained"] is drain["guarded_producer_closed"] is True and drain["completion"] == pins[prefix]
        assert re.fullmatch("[a-f0-9]{32}",drain["verifier_invocation"]) and drain["pid1_success_cursor"]
    assert v["strict"]["strict_overlap"] == pins["strict_result"]
    assert v["strict"]["full_poh"] == dict(completion=pins["poh"],drain=pins["poh_drain"]) and v["poh"]["terminal"] == pins["terminal"]
    assert v["poh"]["producer_invocation"] == v["terminal"]["invocation_id"] == v["strict"]["producer_invocation"]
    assert v["strict_result"]["successor_verification"] == pins["poh"] and v["strict_result"]["successor_drain"] == pins["poh_drain"]
    assert v["strict_result"]["successor_terminal"] == pins["terminal"]
    assert v["strict"]["strict_overlap_verified"] is v["strict"]["full_poh_verified"] is True
    assert v["namespace"]["scope"] == pins["scope"] and v["namespace"]["producer_drained"] is v["namespace"]["guard_drained"] is True
    assert v["namespace"]["kernel_worker_execve_errno"] == "EACCES" and v["namespace"]["worker_started"] is False
    validate_predecessor(source,v["terminal"],v["poh"],v["strict_result"],raw)
    prior = v["scope"]["semantic_contract"]
    return dict(range=dict(bootstrap_slot=98217355,first_slot=98217356,last_slot=98257605,end_exclusive=98257606,positions=40250,blocks=37800,skips=2450),
                required_strict_overlap=dict(first_slot=98217356,last_slot=98249569,positions=32214,blocks=30300,skips=1914,normalization_authorized=False,
                    predecessor_manifest=pins["manifest"],verified=False,raw_write_versions=dict(start=112109474228,end=112208418753)),
                cursor_lineage=prior["cursor_lineage"] | dict(next_extension_starts_at_raw_cursor=112208418753),
                observed_retained_checkpoints=source["observed_checkpoints"],
                retained_bootstrap=old_source["retained_bootstrap"], evidence=pins, source=dict(git_path="scripts/horizon_foundation_delivery247_20261124/epoch227_98257605_retained_source/source-preparation.json",sha256=source_sha()))

def source_sha():
    return "6650b67b646311580d42c81e92cd7e164d952086cc1e1feb3b84c00d8daf76ec"
