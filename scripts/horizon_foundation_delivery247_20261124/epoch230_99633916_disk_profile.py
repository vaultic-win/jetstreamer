"""Seal the native profile for the qualified epoch 230 ext4 trial."""
import hashlib
import json
import os
from pathlib import Path
import tempfile

STATE = Path("/var/lib/jetstreamer/horizon230-99633916-disk-preparation-v1")
TRIAL_DIGEST = "48cfd576b3b6d72eba36496dd960c3100c8a16c2081ac61f14b13b5b6f113fda"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-230-retained-99633916-split-v1")
UNIT = "horizon-qualify-230-retained-99633916-disk-v1.service"


def ref(path):
    path = Path(path)
    assert path.resolve() == path
    return {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def reference(path, digest):
    result = ref(path)
    assert result["sha256"] == digest, path
    return result


def verified(proof):
    path = Path(proof["path"])
    raw = path.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == proof["sha256"], path
    return json.loads(raw)


def record(path, raw):
    with tempfile.NamedTemporaryFile(dir=path.parent) as pending:
        pending.write(raw)
        pending.flush()
        os.fchmod(pending.fileno(), 0o400)
        os.fsync(pending.fileno())
        os.link(pending.name, path)
    directory = os.open(path.parent, os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)
    return ref(path)


def main():
    assert os.geteuid() == 0 and __debug__
    trial = reference(STATE / "profile.json", TRIAL_DIGEST)
    row = verified(trial)
    tiny = verified(row["whole_tree_guard_fixture"])
    exact = verified(row["exact_disk_namespace_fixture"])
    parent = verified(row["parent_drain"])
    source = verified(row["source_readback"])
    assert tiny["fixture_drained"] and tiny["historical_worker_started"] is False
    assert exact["namespace_drained"] and exact["worker_spawned"] is False
    assert source["source"] == row["source"] and source["bootstrap_payload_transfer_bytes"] == 0
    assert row["epoch"] == 230 and row["slots"] == [99_603_084, 99_633_916]
    assert row["production_admitted"] is row["publication_authorized"] is False
    expected = exact["observed"]["capability"]
    worker, = [item for item in row["readonly_bindings"] if item.get("kind") == "historical-worker"]
    assert expected["worker_sha256"] == worker["sha256"] and expected["run_root"] == str(ROOT)
    assert (expected["bootstrap_slot"], expected["terminal_slot"]) == (99_603_083, 99_633_916)
    node = reference(row["argv"][0], parent["node"]["sha256"])
    image = reference(worker["path"], worker["sha256"])
    original_readback = Path(row["source_readback"]["path"])
    readback = record(STATE / "source-readback.json", original_readback.read_bytes())
    assert readback["sha256"] == row["source_readback"]["sha256"]
    body = row | {
        "schema": "foundation-epoch230-99633916-disk-runtime-profile-v1",
        "trial": trial,
        "unit": UNIT,
        "run_root": str(ROOT),
        "node": node,
        "worker": image,
        "guard": row["guard_binary"],
        "source_readback": readback,
        "bootstrap_custody": row["consumer_chain"]["bootstrap_custody"],
        "first_slot": 99_603_084,
        "first_recorded_slot": 99_603_084,
        "last_slot": 99_633_916,
        "guard_cpu": 46,
        "terminal_cpu": 47,
        "controller_cpu": 63,
        "properties": {"AllowedCPUs": "26-27,56-57,59-62", "MemorySwapMax": "0"},
    }
    receipt = record(STATE / "runtime-profile.json", (json.dumps(body, indent=2, sort_keys=True) + "\n").encode())
    print(json.dumps(receipt, sort_keys=True))


if __name__ == "__main__":
    main()
