"""Identify the epoch 167 publication protected by the P73/V105 turnover."""
from datetime import datetime, timezone

UNIT = "horizon-retained-publish-167-20261129-v1.service"
IID = "d1dde540c741446098f917d284a6c0a6"
PID = 2414098
BOOT = "763ea84ca81f4dddad364b1ea2ba36dd"
ADMISSION = "/var/lib/jetstreamer/horizon_runtime_data/epoch167-exact-publication-v1/admission/"
ACTOR = dict(path=ADMISSION+"ACTOR-1795984693797331465.json",
             sha256="97aff27c9be5086fcbc5c79b420c28b40dc5812ae4828367bb7b04bbc15f2aad")
ATTEMPT = dict(path=ADMISSION+"ATTEMPT-1795984646091885301.json",
               sha256="d6137b2f490c644d4b16a27cea86fa12d5138c2146a25841463df02db9ac4a82")
GOOD = "7ad2d189f7e94e70a38c781354912448"
IDENTITY = dict(unit=UNIT, invocation=IID, pid=PID, boot=BOOT, actor=ACTOR, attempt=ATTEMPT)


def from_sample(fleet, sample, checked, need):
    need(sample and sample["actor"] == ACTOR and sample["invocation"] == IID, "different epoch 167 publisher")
    actor = checked(ACTOR)
    native = actor["native"]
    need(actor["unit"] == native["Id"] == UNIT and actor["attempt"] == ATTEMPT and actor["boot"] == BOOT
         and actor["invocation"] == native["InvocationID"] == IID and actor["pid"] == PID and native["MainPID"] == str(PID),
         "different epoch 167 publisher PID or attempt")
    phase, event = sample["phase"], sample["terminal"]
    need((phase == "running" and event is None) or
         (phase in ("awaiting_verified_receipt", "closed", "failed_drained") and event
          and event["boot"] == BOOT and event["invocation"] == IID and event["cursor"] and int(event["time"]) > 0
          and (event["id"] == GOOD) == (phase != "failed_drained")), "unproven epoch 167 publisher terminal")
    entry, = (row for row in fleet["epochs"] if row["epoch"] == 167)
    published = entry["epoch167_publication"]
    if published.get("stage") == "ready":
        completion = checked(published["completion"])
        owner = completion["publisher"]
        closure = checked(owner["native_closure"])
        need(phase == "closed" and entry["inventory_state"] == "ready-pair" and completion["epoch"] == 167
             and published["completion"] == entry["publication_completion"] and published["publisher"] == owner
             and owner["unit"] == UNIT and owner["invocation_id"] == IID and closure["event"] == event
             and closure["actor"] == ACTOR and closure["attempt"] == ATTEMPT and closure["verified_native_ready_pair"],
             "different signed epoch 167 ready pair")
    else:
        need(published["actor"] == ACTOR and published["invocation"] == IID
             and checked(published["status"])["publisher_actor"] == ACTOR, "different signed epoch 167 publisher")
    return IDENTITY.copy()


def current(fleet):
    from evidence import checked, need
    import publication167
    return from_sample(fleet, publication167.sample(datetime.now(timezone.utc)), checked, need)


def accounting(allocation, owner, checked, need):
    native = allocation["owner"]
    phase = native["phase"]
    need(owner == IDENTITY and allocation["epoch"] == 167 and allocation["unit"] == UNIT
         and allocation["operator"]["sha256"] == "c68840b4ee986aa70cc6d56998a282f26a87a52ba0d4a3a2484162ff8403fa76"
         and allocation["memory_max"] == 8<<30 and allocation["cpu_micros_per_second"] == 2_000_000
         and allocation["metadata_bytes"] == 16<<20 and allocation["swap_max"] == allocation["resource_credit_bytes"] == 0
         and not allocation["replay_lane"] and not allocation["canonical_writes_authorized_by_account"]
         and allocation["archive_scratch_bytes"] == allocation["additional_ram"] == allocation["additional_cpu"] == 0,
         "different epoch 167 publication reservation")
    if phase == "closed":
        closure = checked(native["closure"])
        need(closure["actor"] == ACTOR and closure["attempt"] == ATTEMPT and closure["event"]["invocation"] == IID
             and closure["event"]["boot"] == BOOT and closure["event"]["id"] == GOOD and closure["verified_native_ready_pair"]
             and native["closure"]["path"] == ADMISSION+"CLOSED.json" and native["credit"] == 0,
             "different epoch 167 publication closure")
    else:
        need(native["actor"] == ACTOR and native["attempt"] == ATTEMPT, "different funded epoch 167 publisher")
        if phase == "running":
            state = native["native"]
            need(state["Id"] == UNIT and state["InvocationID"] == IID and state["MainPID"] == str(PID)
                 and state["ActiveState"] == "active", "different live epoch 167 publisher")
        else:
            event = native["event"]
            need(phase in ("awaiting_verified_receipt","failed_drained") and event["invocation"] == IID
                 and event["boot"] == BOOT and (event["id"] == GOOD) == (phase != "failed_drained"),
                 "different drained epoch 167 publisher")
    need(allocation["charged"] is (phase != "closed") and allocation["additional_home"] == (0 if phase == "closed" else 16<<20),
         "incorrect epoch 167 publication charge")
    return dict(owner=owner, phase=phase, charged=allocation["charged"], additional_home=allocation["additional_home"])
