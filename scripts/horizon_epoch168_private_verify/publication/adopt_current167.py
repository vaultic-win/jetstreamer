"""Carry an exact current-reader 167 invocation through later cadence cutovers."""
from datetime import datetime, timezone

import adopt167_original as original
import publication167
from evidence import checked, need


def current(fleet):
    sample = publication167.sample(datetime.now(timezone.utc))
    if sample and sample["actor"] == original.ACTOR:
        return original.from_sample(fleet, sample, checked, need)

    need(sample and sample["phase"] in ("running", "awaiting_verified_receipt", "failed_drained", "closed"),
         "epoch 167 successor is between native admission and actor capture")
    actor = checked(sample["actor"])
    attempt = checked(actor["attempt"])
    need(attempt["operator"] == publication167.current_registration()["operator"]
         and attempt["successor_reader"] == publication167.current_registration()["reader_acceptance"]
         and actor["attempt"] != original.ATTEMPT and actor["invocation"] != original.IID,
         "foreign epoch 167 successor")
    row, = (item for item in fleet["epochs"] if item["epoch"] == 167)
    published = row["epoch167_publication"]
    if published["stage"] == "ready":
        completion = checked(published["completion"])
        owner = completion["publisher"]
        closure = checked(owner["native_closure"])
        need(sample["phase"] == "closed" and row["inventory_state"] == "ready-pair"
             and published["completion"] == row["publication_completion"]
             and owner == published["publisher"] and owner["unit"] == original.UNIT
             and owner["invocation_id"] == actor["invocation"]
             and closure["event"] == sample["terminal"] and closure["actor"] == sample["actor"]
             and closure["attempt"] == actor["attempt"] and closure["verified_native_ready_pair"],
             "different epoch 167 successor ready pair")
    else:
        need(published["actor"] == sample["actor"] and published["invocation"] == actor["invocation"]
             and checked(published["status"])["publisher_actor"] == sample["actor"],
             "epoch 167 successor has yet to appear in the accepted cadence")
    return dict(unit=original.UNIT, invocation=actor["invocation"], pid=actor["pid"],
                boot=actor["boot"], actor=sample["actor"], attempt=actor["attempt"])


def accounting(allocation, owner, checked, need):
    registration = publication167.current_registration()
    if allocation["operator"] == publication167.REGISTRATION["operator"]:
        return original.accounting(allocation, owner, checked, need)

    native = allocation["owner"]
    phase = native["phase"]
    actor = checked(owner["actor"])
    attempt = checked(owner["attempt"])
    original_actor = owner["actor"] == original.ACTOR
    expected = {k: actor[k] for k in ("unit", "invocation", "pid", "boot", "attempt")}
    need(owner == dict(expected, actor=owner["actor"]) and actor["unit"] == original.UNIT == allocation["unit"]
         and allocation["operator"] == registration["operator"] and allocation["epoch"] == 167
         and ((original_actor and phase == "failed_drained" and attempt["operator"] == publication167.REGISTRATION["operator"])
              or (not original_actor and attempt["operator"] == registration["operator"]
                  and attempt["successor_reader"] == registration["reader_acceptance"]))
         and allocation["memory_max"] == 8 << 30 and allocation["cpu_micros_per_second"] == 2_000_000
         and allocation["metadata_bytes"] == 16 << 20
         and not any(allocation[k] for k in ("swap_max", "resource_credit_bytes", "archive_scratch_bytes",
                                            "additional_ram", "additional_cpu", "replay_lane",
                                            "canonical_writes_authorized_by_account")),
         "different epoch 167 publication reservation")
    if phase == "closed":
        event = checked(native["closure"])
        need(event["actor"] == owner["actor"] and event["attempt"] == owner["attempt"]
             and event["verified_native_ready_pair"] and native["credit"] == 0
             and event["event"]["invocation"] == owner["invocation"] and event["event"]["boot"] == owner["boot"]
             and event["event"]["id"] == original.GOOD and native["closure"]["path"] == original.ADMISSION + "CLOSED.json",
             "different current-reader epoch 167 recorded closure")
    else:
        need(native["actor"] == owner["actor"] and native["attempt"] == owner["attempt"],
             "different current-reader epoch 167 allocation")
        if phase == "running":
            state = native["native"]
            need(state["Id"] == original.UNIT and state["InvocationID"] == owner["invocation"]
                 and state["MainPID"] == str(owner["pid"]) and state["ActiveState"] == "active",
                 "different current-reader epoch 167 live process")
        else:
            event = native["event"]
            need(phase in ("awaiting_verified_receipt", "failed_drained")
                 and event["invocation"] == owner["invocation"] and event["boot"] == owner["boot"]
                 and (event["id"] == original.GOOD) == (phase == "awaiting_verified_receipt"),
                 "different current-reader epoch 167 native terminal")
    need(allocation["charged"] is (phase != "closed")
         and allocation["additional_home"] == (0 if phase == "closed" else 16 << 20),
         "incorrect epoch 167 publication charge")
    return dict(owner=owner, phase=phase, charged=allocation["charged"], additional_home=allocation["additional_home"])
