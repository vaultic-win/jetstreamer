"""Qualify the linked Foundation controls for epoch 264 against the standing cutoff."""

import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import time

from epoch264_114079612_disk_prepare import BASE, common
from epoch264_114079612_disk_launch import PREFLIGHT, PROFILE


SCHEMA = "foundation-epoch264-114079612-disk-linked-controls"
UNIT = "qa-foundation-264-114079612-disk-linked-controls-v1.service"
SOURCE = "scripts/horizon_foundation_delivery247_20261124/epoch264_114079612_disk_qualify.py"
OWNER_FIELDS = ("Id", "InvocationID", "MainPID", "ControlGroup", "AllowedCPUs", "MemoryMax", "MemorySwapMax")
FLEET_FIELDS = (
    "active", "epochs", "inventory", "admission_transition_guard", "auxiliary_diagnostics", "diagnostics",
    "pipelines", "sampled_at_utc", "terminal_replays", "transitions", "memory_target",
)


def owners(census):
    return {name: {key: row["systemd"][key] for key in OWNER_FIELDS}
            for name, row in census["owners"].items()}


def guards(census):
    changing_samples = {"latest_guard_sample", "retained_guard_sample"}
    return {name: {key: value for key, value in row.items() if key not in changing_samples}
            for name, row in census["periodic_guards"].items()}


def compare_native(baseline, candidate):
    for census in (baseline, candidate):
        assert census["schema"] == "foundation-active-capacity-census-v1"
        assert census["admission_issued"] is census["publication_authorized"] is False
        assert census["capacity"]["fits"] is True
    for key in ("fleet", "completion", "observer", "filesystem_device", "active_verification_296_launch",
                "active_assembly_296_launch", "active_diagnostic_227_registration"):
        assert baseline.get(key) == candidate.get(key), key
    assert owners(baseline) == owners(candidate) and guards(baseline) == guards(candidate)
    before, after = (census["capacity"] for census in (baseline, candidate))
    for key in ("required_hard_memory_bytes", "pending_suffix226_disk_bytes", "pending_suffix226_memory_bytes",
                "candidate_disk_bytes", "candidate_total_memory_bytes", "protected_226_suffix_state"):
        assert before[key] == after[key], key
    for key in ("required_disk_bytes", "protected_existing_disk_bytes"):
        assert before[key] - before["remaining_guard_growth_bytes"] == (
            after[key] - after["remaining_guard_growth_bytes"]
        ), key


def native_snapshot(ops, image, label):
    ref = ops["reference"]
    assert ref(image["path"]) == image
    folder = BASE / f"horizon262-foundation-roster-264-ext4-qualification-{label}-{time.time_ns()}"
    result = json.loads(ops["run"](image["path"], str(folder), "--active-census", timeout=75))
    assert result == ref(folder / "roster.json")
    return result, ops["bound"](result)


def fleet_snapshot(ops, image, source_plan, environment, folder, label):
    ref, publish = ops["reference"], ops["publish"]
    assert ref(image["path"]) == image
    output = folder / f"{label}-fleet.json"
    plan = publish(folder / f"{label}-plan.json", source_plan | {"output": str(output)})
    with (folder / f"{label}-fleet.log").open("xb") as log:
        subprocess.run([image["path"], "fleet-reconcile", plan["path"], "--plan-sha256", plan["sha256"]],
                       stdout=log, stderr=subprocess.STDOUT, env=os.environ | environment, timeout=95, check=True)
    return ref(output, sealed=False)


def compile_drain(ops, directory, expected_release):
    ref, bound = ops["reference"], ops["bound"]
    build_ref = ref(directory / "output/build.json")
    build = bound(build_ref)
    assert build["schema"] == SCHEMA + "-result-v1"
    assert build["publication_authorized"] is build["replay_admitted"] is False
    assert build["admission"] == ref(directory / "admission.json")
    assert build["recipe"] == ref(directory / "recipe.json")
    admission, recipe = bound(build["admission"]), bound(build["recipe"])
    assert admission["unit"] == UNIT and admission["admission_issued"] is True
    assert admission["recipe"] == build["recipe"]
    assert admission["release"] == recipe["previous_release"] == expected_release
    assert build["revision"] == recipe["revision"] == admission["revision"]
    assert build["qualified_profile"] == recipe["qualified_profile"]
    start_ref = ref(directory / "output/compiler-start.json")
    start = bound(start_ref)
    assert start["invocation_id"] == build["invocation_id"]
    assert start["admission"] == build["admission"] and start["recipe"] == build["recipe"]
    ops["git"]("merge-base", "--is-ancestor", build["revision"], "origin/account-updates")
    tip = "origin/account-updates"
    assert ops["git"]("show", f"{tip}:{SOURCE}") == Path(__file__).read_bytes()
    ops["drained"](UNIT)
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip().replace("-", "")
    success = ops["clean_success"](UNIT, build["invocation_id"], boot)
    proof = dict(schema=SCHEMA + "-build-drain-v1", build=build_ref, compiler_start=start_ref,
                 invocation_id=build["invocation_id"], pid1_success_cursor=success, publication_authorized=False)
    path = directory / "build-drain.json"
    drain = ref(path) if path.exists() else ops["publish"](path, proof)
    assert bound(drain) == proof
    return drain, build["artifacts"]


def qualify(ops, directory):
    props, ref, bound = (ops[name] for name in ("props", "reference", "bound"))
    cadence, fields = ops["CADENCE"], ops["CADENCE_FIELDS"]
    manager = props(cadence, fields)
    assert (manager["ActiveState"], manager["Job"], manager["Result"]) == ("inactive", "", "success")
    assert ops["time_to_cadence"]() >= 300
    installation, release, incumbent = ops["live_release"](manager)

    drain, images = compile_drain(ops, directory, release)
    proof_path = directory / "qualified-controls.json"
    if proof_path.exists():
        existing = ref(proof_path)
        assert bound(existing)["build_drain"] == drain
        return existing
    roster = images["horizon-native262-foundation-roster"]
    fleet = images["jetstreamer-r2"]
    collector = images["horizon266-overlap-compare"]
    assert ref(collector["path"]) == collector
    assert ref(PROFILE["path"]) == PROFILE and ref(PREFLIGHT["path"]) == PREFLIGHT

    old_ref, old = native_snapshot(ops, incumbent["roster"], "baseline")
    new_ref, new = native_snapshot(ops, roster, "candidate")
    compare_native(old, new)

    with ops["cycle_lock"]():
        def verify_live():
            assert props(cadence, fields) == manager
            assert ops["live_release"](manager) == (installation, release, incumbent)
            for name, row in owners(new).items():
                assert props(name, ",".join(OWNER_FIELDS)) == row, name

        verify_live()
        accepted = bound(new["fleet"], sealed=False)
        standing = bound(new["completion"])
        assert standing["fleet"] == new["fleet"] and standing["observer"] == new["observer"]
        native = ref(Path(new["completion"]["path"]).parent / "native-status/completion.json")
        native_status = bound(native)
        assert native_status["fleet"] == new["fleet"] and native_status["observer"] == new["observer"]
        source_plan = {"path": accepted["plan"], "sha256": accepted["plan_sha256"]}
        plan = bound(source_plan)
        assert plan["observer"] == new["observer"] and (plan["first_epoch"], plan["last_epoch"]) == (201, 300)
        credential_keys = {"HORIZON_S3_ENDPOINT", "HORIZON_ACCESS_KEY_ID", "HORIZON_SECRET_ACCESS_KEY"}
        settings = ops["run"]("systemctl", "show", cadence, "--value", "-p", "Environment")
        credentials = {key: value for key, _, value in (part.partition("=") for part in shlex.split(settings))
                       if key in credential_keys}
        assert credentials.keys() == credential_keys and all(credentials.values())
        work = directory / f"qualification-{time.time_ns()}"
        work.mkdir(mode=0o700)
        snapshots = {label: fleet_snapshot(ops, image, plan, credentials, work, label)
                     for label, image in (("baseline", incumbent["fleet"]), ("candidate", fleet))}
        before, after = (bound(snapshots[label], sealed=False) for label in ("baseline", "candidate"))
        for snapshot in (before, after):
            assert all(snapshot[key] is False for key in ("producer_mutations", "remote_mutations", "publication_authorized"))
        for key in FLEET_FIELDS:
            assert before[key] == after[key], key
            if key != "epochs":
                assert before[key] == accepted[key], key
        for fleet_rows in (before["epochs"], accepted["epochs"]):
            assert [row["epoch"] for row in fleet_rows] == list(range(201, 301))
        verify_live()
        return ops["publish"](proof_path, dict(
            schema="foundation-epoch264-114079612-disk-fleet-qualification-v1",
            previous_release=release, previous_fleet=incumbent["fleet"], build_drain=drain,
            profile=PROFILE, preflight=PREFLIGHT, roster=roster, fleet=fleet, collector=collector,
            completion=new["completion"], native_status=native, source_plan=source_plan,
            native_baseline=old_ref, native_candidate=new_ref, fleet_snapshots=snapshots,
            same_cutoff_equivalent=True, admission_issued=False, publication_authorized=False,
        ))


if __name__ == "__main__":
    assert os.geteuid() == 0 and __debug__ and len(sys.argv) == 2
    os.umask(0o077)
    kit = Path(sys.argv[1])
    assert kit == kit.resolve() and kit.stat().st_uid == 0
    print(json.dumps(qualify(common(), kit), sort_keys=True))
