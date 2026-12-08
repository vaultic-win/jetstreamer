"""Seal the drained private epoch 229 Token-trial node and its native tests."""

import json
import os
from pathlib import Path
import runpy
import stat

BASE = Path("/var/lib/jetstreamer")
STATE = BASE / "horizon229-98977565-candidate-worker-build-v1"
COMMON = BASE / "horizon212-91635541-private-verification-v1/dispatch.py"
UNIT = "qa-foundation-229-98977565-candidate-parent-build-v1.service"
REVISION = "2c52f1e34231c639342df173835e4ea47b8afbe1"
FEATURE = "epoch229-hourly-window-98978468-bank98977565-qualification"
RUN_ROOT = "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98978468-bank98977565-v1"
TESTS = (
    "longer_epoch229_window_requires_the_exact_overlap_registry",
    "rejects_foreign_cli_and_mismatched_work_paths",
    "exact_transaction_and_real_root_are_required_before_natural_completion",
)


def collect(core):
    ref, bound = core["reference"], core["bound"]
    launch = ref(STATE / "parent-launch.json")
    started = bound(launch)
    admission = bound(started["admission"])
    owner = started["owner"]
    assert owner["Id"] == admission["unit"] == UNIT
    assert admission["revision"] == REVISION
    assert admission["publication_authorized"] is started["publication_authorized"] is False
    assert owner["ControlGroup"] == f"/system.slice/{UNIT}"
    invocation = owner["InvocationID"]
    core["drained"](UNIT)
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip().replace("-", "")
    cursor = core["clean_success"](UNIT, invocation, boot)

    worker = bound(admission["worker_drain"])
    worker_record = bound(worker["receipt"])
    assert ref(worker["worker"]["path"]) == worker["worker"]
    assert worker_record["source"] == REVISION and worker_record["native_tests_passed"] == 5
    assert worker_record["worker_sha256"] == worker["worker"]["sha256"]
    assert worker["publication_authorized"] is False

    directory = STATE / "handbacks/parent"
    parent = directory / "jetstreamer-node"
    receipt, capability = directory / "parent.json", directory / "capability.json"
    tests = [directory / f"native-test-{index}.txt" for index in range(len(TESTS))]
    expected = {parent, receipt, capability, *tests}
    assert directory.is_dir() and directory.resolve() == directory
    assert set(directory.iterdir()) == expected
    for path in expected:
        info = path.lstat()
        assert stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_uid in {0, 1000}

    record = bound(ref(receipt, sealed=False), sealed=False)
    caps = bound(ref(capability, sealed=False), sealed=False)
    assert record["schema"] == "foundation-epoch229-hourly-native-parent-v1"
    assert record["source"] == REVISION and record["feature"] == FEATURE
    assert record["invocation_id"] == invocation
    assert record["admission_sha256"] == started["admission"]["sha256"]
    assert record["recipe_sha256"] == admission["recipe"]["sha256"]
    assert record["worker_receipt_sha256"] == worker["receipt"]["sha256"]
    assert record["worker_sha256"] == caps["worker_sha256"] == worker["worker"]["sha256"]
    assert caps["worker_executable"] == worker["worker"]["path"]
    assert (caps["epoch"], caps["bootstrap_slot"], caps["output_slot_start"], caps["terminal_slot"]) == (
        229, 98_939_266, 98_939_267, 98_978_468,
    )
    assert caps["run_root"] == RUN_ROOT and caps["output_leaf"] == "epoch-229-98939267-98978468.jet"
    assert record["replay_started"] is record["publication_authorized"] is False
    assert caps["worker_spawned"] is caps["runtime_promotion_authorized"] is caps["publication_authorized"] is False
    assert 0 < parent.stat().st_size <= 96 << 20
    assert ref(parent, sealed=False)["sha256"] == record["parent_sha256"]
    assert ref(capability, sealed=False)["sha256"] == record["capability_sha256"]
    assert len(record["native_tests"]) == len(TESTS)
    for trial, path, detail in zip(TESTS, tests, record["native_tests"], strict=True):
        name = f"called_program_demotion::tests::{trial}"
        assert path.stat().st_size <= 65_536
        assert detail["name"] == name and detail["transcript_sha256"] == ref(path, sealed=False)["sha256"]
        log = path.read_text()
        assert f"test {name} ... ok" in log and "test result: ok. 1 passed; 0 failed" in log

    for path in (directory, parent, receipt, capability, *tests):
        os.chown(path, 0, 0)
        path.chmod(0o555 if path in {directory, parent} else 0o444)
    assert ref(parent)["sha256"] == record["parent_sha256"]
    assert ref(capability)["sha256"] == record["capability_sha256"]
    transcripts = [ref(path) for path in tests]
    assert [item["sha256"] for item in transcripts] == [item["transcript_sha256"] for item in record["native_tests"]]
    return core["publish"](STATE / "parent-drain.json", {
        "schema": "foundation-epoch229-98977565-candidate-parent-drain-v1",
        "launch": launch, "admission": started["admission"], "worker_drain": admission["worker_drain"],
        "parent": ref(parent), "receipt": ref(receipt), "capability": ref(capability),
        "native_tests": transcripts, "invocation_id": invocation, "pid1_success_cursor": cursor,
        "publication_authorized": False,
    })


if __name__ == "__main__":
    assert __debug__ and os.geteuid() == 0
    os.umask(0o077)
    print(json.dumps(collect(runpy.run_path(str(COMMON))), sort_keys=True), flush=True)
