"""Bridge the sealed epoch 170 native admission tool into the existing writer and price."""

from hashlib import file_digest
import json
from pathlib import Path
import stat
import subprocess

OPERATOR = None
FIELD = "current_private170_mixed_assembly"
UNIT = "horizon-170-private-mixed-assembly-20261202-v1.service"


def run(action, payload=None):
    path = Path(OPERATOR["path"])
    with path.open("rb") as file:
        metadata = path.lstat()
        if (path.resolve(strict=True) != path or not stat.S_ISREG(metadata.st_mode)
                or metadata.st_uid != 0 or metadata.st_nlink != 1 or metadata.st_mode & 0o222
                or file_digest(file, "sha256").hexdigest() != OPERATOR["sha256"]):
            raise ValueError("different sealed epoch 170 admission tool")
    return json.loads(subprocess.check_output(
        [str(path), action], input=None if payload is None else json.dumps(payload),
        text=True, timeout=35,
    ))


def observe():
    row = run("observe")
    if row["unit"] != UNIT or row["resource_credit_bytes"] != 0:
        raise ValueError("different private epoch 170 assembly")
    return row


def identity(row):
    return (row["unit"], row["phase"], row.get("invocation"), row.get("pid"),
            row.get("fit"), row.get("native_started"))


def install(fleet, row):
    fleet[FIELD] = row
    actions = {
        "booked": "Start the admitted private assembly.",
        "running": "Assemble the qualified epoch sources.",
        "assembled": "Independently verify the private archive before upload.",
        "failed": "Diagnose the private assembly failure.",
    }
    action = actions.get(row["phase"])
    if action:
        epoch, = (entry for entry in fleet["epochs"] if entry["epoch"] == 170)
        if epoch["inventory_state"] == "missing":
            epoch["next_action"] = action


def account(whole):
    return run("account", whole)


def physical(writes):
    row = observe()
    if row["unit"] != UNIT or row["resource_credit_bytes"] != 0 or UNIT in writes:
        raise ValueError("different or duplicate private epoch 170 physical claim")
    if row["remaining_home_bytes"]:
        writes[UNIT] = row["remaining_home_bytes"]
