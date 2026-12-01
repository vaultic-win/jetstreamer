"""Apply the single epoch 147 allocation to the incumbent provider's physical and complete rosters."""
from pathlib import Path
import stat
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from production_launch import DATA, HELD, PROFILE_REF, GUARD_QA_REF, active_observer
from production_profile import CONTROL_CAP, GUARD_CPU, GUARD_MEMORY, PRODUCER_CPU, WORKER_MEMORY, WORKSPACE_CAP, UNIT
from following_prepare import need, read, reference

DISK = WORKSPACE_CAP + CONTROL_CAP
RAM = WORKER_MEMORY + GUARD_MEMORY
CPU = PRODUCER_CPU + GUARD_CPU


def guarded_owner():
    assignment = active_observer()
    if assignment is None:
        return None
    held = reference(HELD)
    document = read(held)
    actor = document["actor"]
    need(document["observer_config"] == assignment and actor["unit"] == UNIT
         and actor["invocation"] == assignment["expected_producer_invocation_id"], "different 147 observer assignment")
    return dict(unit=UNIT, invocation_id=actor["invocation"], pid=actor["pid"], phase="released",
                held=held, guard_plan=document["guard_plan"])


def guarded_plan(owner):
    path = DATA / "GUARD_PLAN.json"
    pin = owner["guard_plan"]
    need(pin["path"] == str(path) and path.resolve(strict=True) == path,
         "different epoch 147 guard path")
    metadata = path.stat()
    need(stat.S_ISREG(metadata.st_mode) and metadata.st_uid == 0
         and not metadata.st_mode & 0o222 and metadata.st_size <= 65536,
         "untrusted epoch 147 guard plan")
    plan = read(pin)
    need(plan["unit"] == owner["unit"] == UNIT and plan["invocation_id"] == owner["invocation_id"]
         and type(plan["minimum_free_bytes"]) is int and plan["minimum_free_bytes"] > 0
         and owner == guarded_owner(), "different live epoch 147 guard plan")
    return plan


def declared(native, rows, owner):
    registered = [row for row in rows if row["epoch"] == 147]
    need(len(registered) <= 1, "more than one epoch 147 in the accepted observation")
    if registered:
        invocation = owner["invocation_id"] if owner else read(reference(HELD))["actor"]["invocation"]
        need((native[147]["Id"], native[147]["InvocationID"]) == (UNIT, invocation),
             "different accepted epoch 147 actor")
        del native[147]


def physical(auxiliaries, lanes):
    existing = [lane for lane in lanes if lane.get("epoch") == 147 or lane.get("unit") == UNIT]
    need(len(existing) <= 1 and all(lane.get("epoch") == 147 and lane["unit"] == UNIT and lane["cap"] == WORKSPACE_CAP
         and 0 <= lane["remaining_cap"] <= WORKSPACE_CAP for lane in existing), "foreign physical epoch 147")
    amount = CONTROL_CAP if existing else DISK
    prior = auxiliaries.setdefault("epoch147_first_hourly", amount)
    need(prior == amount, "conflicting epoch 147 physical reserve")


def allocation(whole, owner):
    need("production147_allocation" not in whole and whole["resource_credit_bytes"] == 0
         and whole["fits"] == (whole["home_margin"] >= 0 and whole["ram_margin"] >= 0),
         "unrecognized or duplicate production allocation")
    actors = [row for row in whole["base_169"]["native"]["observed_actors"] if row["epoch"] == 147]
    expected = [] if owner is None else [dict(epoch=147, unit=UNIT, invocation_id=owner["invocation_id"])]
    need(actors == expected, "registered epoch 147 changed during the complete roster")
    charge = dict(profile=PROFILE_REF, guard_qa=GUARD_QA_REF, scratch=WORKSPACE_CAP, control=CONTROL_CAP,
                  producer_ram=WORKER_MEMORY, guard_ram=GUARD_MEMORY, producer_cpu=PRODUCER_CPU, guard_cpu=GUARD_CPU)
    result = dict(whole, production147_allocation=charge, production147_accounting=dict(owner=owner),
                  required_home=whole["required_home"] + DISK, required_ram=whole["required_ram"] + RAM,
                  home_margin=whole["home_margin"] - DISK, ram_margin=whole["ram_margin"] - RAM)
    result["fits"] = result["home_margin"] >= 0 and result["ram_margin"] >= 0
    for key in ("third143_exit_recorder", "fifth162_exit_recorder"):
        previous = whole[key]
        result[key] = dict(previous, remaining_donor_cpu_micros=previous["remaining_donor_cpu_micros"] - CPU)
    return result


def reserved(method):
    from functools import wraps

    @wraps(method)
    def price(*args, **kwargs):
        actor = guarded_owner()
        whole = method(*args, **kwargs)
        need(actor == guarded_owner(), "epoch 147 custody changed during pricing")
        return allocation(whole, actor)

    return price
