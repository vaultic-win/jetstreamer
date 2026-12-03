"""Project the native short repair alongside the failed bridge record."""

from hashlib import file_digest
import json
from pathlib import Path
import stat
import subprocess

OPERATOR = None
FIELD = "current_private169_short_repair"
UNIT = "horizon-qualify-169-repair-73231504-20261203-v1.service"
RANGE = [73_231_505, 73_238_440]


def native(action, value=None):
    path = Path(OPERATOR["path"])
    if path.resolve(strict=True) != path:
        raise ValueError("indirect sealed epoch 169 repair tool")
    with path.open("rb") as stream:
        meta = path.lstat()
        if (not stat.S_ISREG(meta.st_mode) or meta.st_uid != 0 or meta.st_nlink != 1
                or meta.st_mode & 0o222 or file_digest(stream, "sha256").hexdigest() != OPERATOR["sha256"]):
            raise ValueError("different sealed epoch 169 repair tool")
    return json.loads(subprocess.check_output(
        [str(path), action], text=True, input=None if value is None else json.dumps(value), timeout=35,
    ))


def observe():
    row = native("observe")
    if row["unit"] != UNIT or row["range"] != RANGE or row["resource_credit_bytes"] != 0:
        raise ValueError("different native epoch 169 repair observation")
    return row


def identity(row):
    return tuple(row.get(key) for key in ("unit", "phase", "booking", "invocation", "pid", "grant", "terminal"))


def census_owner(row):
    if row["phase"] == "replaying":
        return dict(epoch=169, unit=row["native_unit"], actor=row["actor"])
    return None


def account(whole):
    return native("account", whole)


def physical(writes):
    return native("physical", writes)


def install(fleet, row):
    if row["unit"] != UNIT or FIELD in fleet:
        raise ValueError("foreign or repeated epoch 169 repair observation")
    fleet[FIELD] = row
    if row["phase"] == "vacant":
        return
    epoch, = (item for item in fleet["epochs"] if item["epoch"] == 169)
    if epoch["inventory_state"] != "missing":
        raise ValueError("private repair overlaps the canonical epoch 169 archive")
    epoch["epoch169_short_repair"] = row
    if row["phase"] in ("held", "replaying"):
        if any(item["epoch"] == 169 for section in ("actual_executing_replays",
                "actual_active_private_diagnostics", "actual_active_bootstraps") for item in fleet[section]):
            raise ValueError("epoch 169 already has a replay owner")
        worker = row["worker_count"] == 1
        fleet["actual_active_private_diagnostics"].append(
            dict(epoch=169, unit=row["native_unit"], actor=row["actor"],
                 producer_invocation_id=row["invocation"], observer_config=row["observer_config"],
                 worker=worker, transaction_replay_claimed=row["transaction_replay_claimed"],
                 phase="worker" if worker else "bootstrap")
        )
        fleet["active_private_diagnostic_count"] += 1
        fleet["active_producer_count"] += 1
    if row["transaction_replay_claimed"]:
        epoch["next_action"] = f"Continue protected short repair after slot {row['progress']['slot']:,}."
    if row["phase"] == "closed":
        epoch["next_action"] = "Verify the retained overlap against the exact short repair."


def prior_fleet(fleet):
    row = fleet.get(FIELD)
    if not row or row["phase"] not in ("held", "replaying"):
        return fleet
    active = fleet["actual_active_private_diagnostics"]
    repair, = (actor for actor in active if actor["unit"]["Id"] == UNIT)
    if (repair["epoch"] != 169 or repair["actor"] != row["actor"] or repair["unit"] != row["native_unit"]
            or repair["producer_invocation_id"] != row["invocation"]):
        raise ValueError("capacity and cadence disagree about the epoch 169 repair")
    view = {key: value for key, value in fleet.items() if key != FIELD}
    return dict(view, actual_active_private_diagnostics=[actor for actor in active if actor != repair],
                active_private_diagnostic_count=fleet["active_private_diagnostic_count"] - 1,
                active_producer_count=fleet["active_producer_count"] - 1)


def forecast(context, live, sample, prior):
    from evidence import need, utc

    previous = prior["after_status"]
    age = round((context.now - utc(previous["sampled_at_utc"])).total_seconds() * 1000)
    need(prior["authenticated_readback"] and previous["epoch"] == 169 and age >= 0
         and sample["unit"] == UNIT and identity(sample) == identity(live),
         "different short repair status owner or sample")
    progress = sample.get("progress") if sample["transaction_replay_claimed"] else None
    remaining = previous["estimated_remaining_millis"] - age
    model = "Carry the current whole-epoch planning estimate through this repair phase."
    if progress:
        seconds = (73_439_999 - progress["slot"]) / 1.17 + 7_200
        remaining = round(seconds * 1000)
        model = "Observed repair slot, 1.17 slots per second planning baseline and two hours for verification and delivery."
    elif remaining <= 0:
        remaining = round(((73_439_999 - RANGE[0]) / 1.17 + 14_400) * 1000)
        model = "Resume from the admitted repair start with a planning baseline and four hours for repair and delivery."
    return dict(previous, sampled_at_utc=context.stamp,
                elapsed_execution_millis=previous["elapsed_execution_millis"] + age,
                phase="replay" if progress else "verification", estimated_remaining_millis=remaining), dict(
        short_repair169_sample=sample, producer_invocation_id=sample.get("invocation"),
        measured_canonical_progress=False, current_repair_owner="/root", estimate_model=model)
