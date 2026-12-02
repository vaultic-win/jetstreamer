"""Bind the existing P180/V189 census to the prepared epoch 166 capture registration."""

import hashlib
import json
from pathlib import Path
import stat
import subprocess
import time


RUNTIME = Path("/var/lib/jetstreamer/horizon_runtime_data")
CADENCE = RUNTIME / "survivor172-cadence-20261122-v1"
WRITER = CADENCE / "tools-cold168-retry5-failed166-v189-entry146"
PROVIDER = RUNTIME / "epoch162-first-hourly-completion-20261127-v2/issued-price-v180"
ACTIVE = CADENCE / "FAILED166_CADENCE_V189_ACTIVE.json"
READY = CADENCE / "FAILED166_CADENCE_V189_READY.json"
P180_SHA = "e4f17ebd57b7633822b0bd9068ec3b319b9251f1bdde0f8ef23d862fcdb05348"
V189_SHA = "b96227d1b956648ece077b07465e42d8235a0d8de834119fd4be92d25996e08c"
ACTIVE_SHA = "c789d4922c7ae3d0b855b177cfc425114e4b3e9a413cc73211f90d1d0b4d7e58"
READY_SHA = "eb517265de8c21e6c0c5ba5cc6f37b6343a840428931c7ccce8ef64cf05d8f61"
UNIT = "horizon-archive-status-cadence-after172-20261120-v1.service"
PRODUCER = "horizon-qualify-166-write-capture-20261202-v1.service"
PID = 3809236
INVOCATION = "f8a8d9cebc874a52ab2c138ce0eb4f6a"


def require(condition, cause):
    if not condition:
        raise ValueError(cause)


def reference(path, sha):
    return {"path": str(path), "sha256": sha}


def read(ref):
    path = Path(ref["path"])
    before = path.lstat()
    require(path.resolve(strict=True) == path and stat.S_ISREG(before.st_mode)
            and before.st_uid == 0 and before.st_nlink == 1
            and before.st_mode & 0o022 == 0, f"unsealed authority {path}")
    data = path.read_bytes()
    after = path.lstat()
    require((before.st_dev, before.st_ino, before.st_size, before.st_ctime_ns)
            == (after.st_dev, after.st_ino, len(data), after.st_ctime_ns)
            and hashlib.sha256(data).hexdigest() == ref["sha256"], f"changed authority {path}")
    return json.loads(data)


def manager():
    props = ("Id", "InvocationID", "MainPID", "ActiveState", "SubState")
    raw = subprocess.check_output(["/usr/bin/systemctl", "show", UNIT,
                                   *(f"-p{field}" for field in props)], text=True)
    return dict(row.split("=", 1) for row in raw.splitlines())


def verify_active(active, shown):
    actor = active["new"]
    require(active["ready"] == reference(READY, READY_SHA)
            and actor["unit"] == UNIT and actor["program"] == str(WRITER / "status_cycle.py")
            and actor["pid"] == PID and actor["invocation_id"] == INVOCATION
            and actor["lock"]["inode"] == 100222432,
            "wrong V189 active cadence receipt")
    require(shown == {"Id": UNIT, "InvocationID": INVOCATION, "MainPID": str(PID),
                      "ActiveState": "active", "SubState": "running"},
            "the V189 manager owner changed")
    return actor


def current_binding():
    provider = reference(PROVIDER / "deployment-seal-receipt.json", P180_SHA)
    writer_seal = reference(WRITER / "deployment-seal-receipt.json", V189_SHA)
    active_ref = reference(ACTIVE, ACTIVE_SHA)
    for ref, root in ((provider, PROVIDER), (writer_seal, WRITER)):
        require(read(ref)["destination"] == str(root), "foreign issued package")
    active = read(active_ref)
    read(reference(READY, READY_SHA))
    shown = manager()
    actor = verify_active(active, shown)
    proc = Path("/proc") / str(PID)
    lock = actor["lock"]
    identity = (proc / "fd" / str(lock["fd"])).stat()
    ticks = int((proc / "stat").read_text().rsplit(")", 1)[1].split()[19])
    require((identity.st_dev, identity.st_ino, ticks) == (lock["device"], lock["inode"], actor["start_ticks"])
            and actor["program"].encode() in (proc / "cmdline").read_bytes().split(b"\0")
            and manager() == shown, "V189 writer or lock changed during binding")
    return {"provider": provider, "writer": active_ref, "writer_seal": writer_seal,
            "producer_unit": PRODUCER, "capture_epoch": 166,
            "expected_first_slot": 71998052, "terminal_slot": 72004310,
            "whole_lane_cap_bytes": 288 << 30, "maximum_worker_vmas": 3500000}


def price_basis(roster):
    """Check the provider's native price result before an enrollment layer adds this candidate."""
    binding = current_binding()
    require(roster["package"] == binding["provider"] and roster["writer"] == binding["writer"]
            and roster["resource_credit_bytes"] == 0 and roster["preparation_only"] is False
            and 0 <= time.time() - roster["recorded_unix_seconds"] <= 90,
            "stale or foreign P180/V189 roster")
    fleet = read(roster["fleet"])
    inventory = read(fleet["authenticated_inventory"])
    row, = [row for row in inventory["entries"] if row["epoch"] == 166]
    require(row["state"] == "missing" and fleet["all_active_status_reports_authenticated_readback"]
            and not any(row["epoch"] == 166 for row in roster["base_169"]["native"]["observed_actors"]),
            "epoch 166 is not vacant and missing in the authenticated roster")
    require(current_binding() == binding, "P180/V189 authority changed during projection")
    return {**binding, "fleet": roster["fleet"], "inventory": fleet["authenticated_inventory"],
            "resource_credit_bytes": 0, "producer_reserved": False,
            "admission_eligible": False}


if __name__ == "__main__":
    print(json.dumps(current_binding(), sort_keys=True))
