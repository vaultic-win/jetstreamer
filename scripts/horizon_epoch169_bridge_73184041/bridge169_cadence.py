"""Call the sealed native bridge admission from the existing price and writer."""

from hashlib import file_digest
import json
from pathlib import Path
import stat
import subprocess

OPERATOR = None
FIELD = "current_private169_bridge"
UNIT = "horizon-qualify-169-bridge-73184041-20261202-v1.service"


def native(action, value=None):
    path = Path(OPERATOR["path"])
    with path.open("rb") as fd:
        meta = path.lstat()
        if (path.resolve(strict=True) != path or not stat.S_ISREG(meta.st_mode)
                or meta.st_uid != 0 or meta.st_nlink != 1 or meta.st_mode & 0o222
                or file_digest(fd, "sha256").hexdigest() != OPERATOR["sha256"]):
            raise ValueError("different sealed epoch 169 bridge tool")
    return json.loads(subprocess.check_output([str(path), action], text=True,
                      input=None if value is None else json.dumps(value), timeout=35))


def observe():
    return native("observe")


def identity(row):
    return tuple(row.get(k) for k in ("unit", "phase", "booking", "invocation", "pid", "grant", "terminal"))


def census_owner(row):
    if row["phase"] == "replaying":
        return dict(epoch=169, unit=row["native_unit"], actor=row["actor"])
    return None


def account(whole):
    return native("account", whole)


def physical(writes):
    return native("physical", writes)


def install(fleet, row):
    fleet[FIELD] = row
    if row["phase"] == "vacant":
        return
    epoch, = (item for item in fleet["epochs"] if item["epoch"] == 169)
    if epoch["inventory_state"] != "missing":
        raise ValueError("private bridge overlaps the canonical epoch 169 archive")
    epoch["epoch169_bridge"] = row
    if row["phase"] in ("held", "replaying"):
        if any(item["epoch"] == 169 for section in ("actual_executing_replays",
                "actual_active_private_diagnostics", "actual_active_bootstraps") for item in fleet[section]):
            raise ValueError("epoch 169 already has a replay owner")
        actor = dict(epoch=169, unit=row["native_unit"], actor=row["actor"],
                     producer_invocation_id=row["invocation"], observer_config=row["observer_config"],
                     worker=row["worker_count"] == 1, transaction_replay_claimed=row["transaction_replay_claimed"],
                     phase="worker" if row["worker_count"] == 1 else "bootstrap")
        fleet["actual_active_private_diagnostics"].append(actor)
        fleet["active_private_diagnostic_count"] += 1
        fleet["active_producer_count"] += 1
    progress = row.get("progress")
    if row["transaction_replay_claimed"]:
        epoch["next_action"] = f"Continue protected bridge replay after slot {progress['slot']:,}."
    if row["phase"] == "closed":
        epoch["next_action"] = "Strictly verify the exact private bridge through slot 73,238,440."


def prior_fleet(fleet):
    row = fleet.get(FIELD)
    if not row or row["phase"] not in ("held", "replaying"):
        return fleet
    active = fleet["actual_active_private_diagnostics"]
    bridge, = (actor for actor in active if actor["unit"]["Id"] == UNIT)
    if (bridge["epoch"] != 169 or bridge["actor"] != row["actor"]
            or bridge["unit"] != row["native_unit"]
            or bridge["producer_invocation_id"] != row["invocation"]):
        raise ValueError("capacity and cadence disagree about the bridge producer")
    # Remove the bridge descriptor with its actor so older readers can reuse this view.
    legacy = {key: value for key, value in fleet.items() if key != FIELD}
    return dict(legacy, actual_active_private_diagnostics=[actor for actor in active if actor != bridge],
                active_private_diagnostic_count=fleet["active_private_diagnostic_count"] - 1,
                active_producer_count=fleet["active_producer_count"] - 1)
