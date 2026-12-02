"""Compatibility adapter for the sealed complete Anza price."""
import os
from pathlib import Path
import runpy

from types import SimpleNamespace

tail = SimpleNamespace(**runpy.run_path(str(Path(__file__).with_name("signed_tail169_account.py"))))


def prior_fleet(peer, fleet):
    row = fleet.get(tail.FIELD)
    registered = [r for r in fleet["actual_active_private_diagnostics"] if r["epoch"] == 169]
    if not row or row["phase"] == "terminal":
        tail.need(not registered, "foreign live epoch 169 on the final-tail reservation")
        return fleet
    tail.need(registered == [row] and row["unit"]["Id"] == tail.UNIT
              and row["actor"] == peer["bound"](row["held_owner"])
              and row["held_owner"]["path"] == str(tail.BASE / "HELD_OWNER.json")
              and row["producer_invocation_id"] == row["unit"]["InvocationID"] == row["actor"]["producer_invocation_id"]
              and not row["canonical_replay_claimed"] and not row["archive_publication_authorized"]
              and not row["resource_credit_bytes"], "foreign signed-tail projection")
    return dict({k: v for k, v in fleet.items() if k != tail.FIELD},
                actual_active_private_diagnostics=[r for r in fleet["actual_active_private_diagnostics"] if r != row])


def registered(peer, writer, launch):
    active = peer["bound"](writer)
    ready = peer["bound"](active["ready"])
    if "signed_tail169_interface" not in ready:
        return False
    for key, ref in dict(interface=tail.INTERFACE, predecessor=tail.PREVIOUS,
                         donor=tail.DONOR, provider=launch["native"], node=launch["node"]).items():
        tail.need(ready["signed_tail169_" + key] == ref, "different signed-tail writer " + key)
    reader = Path(active["new"]["program"]).with_name("signed_tail169_route.py")
    peer["frozen"](reader, ready["signed_tail169_reader"])
    return True


def sample(peer, fleet, writer):
    checked = peer["bound"]
    frozen = lambda path: peer["read"](path)[1]
    tail.predecessor(checked, fleet)
    launch = tail.launch_profile(checked)
    enrolled = registered(peer, writer, launch)
    name = tail.BASE / "SIGNED_TAIL169_ENROLLMENT.json"
    enrollment = frozen(name) if os.path.lexists(name) else None
    if enrollment:
        enroll = checked(enrollment)
        tail.need(enrolled and enroll["interface"] == tail.INTERFACE and enroll["previous"] == tail.PREVIOUS
                  and enroll["donor"] == tail.DONOR and enroll["provider"] == launch["native"]
                  and registered(peer, enroll["writer_active"], launch), "different signed-tail roster enrollment")
    row = tail.current(checked, frozen)
    prior_fleet(peer, fleet)
    if row:
        tail.need(enrolled and enrollment and row["enrollment"] == enrollment,
                  "signed-tail producer is not enrolled")
        intent = checked(row["actor"]["intent"])
        owner = dict(epoch=169, phase=row["phase"], unit=row["unit"], invocation_id=row["producer_invocation_id"],
                     lease=row["lease"], actor=row["held_owner"], guard_plan=row["guard_plan"], release=row["release"],
                     terminal=row["terminal"], worker=row["worker"], guard=row["guard"],
                     signed_terminal=row.get("signed_terminal"), start_intent=row["actor"]["intent"])
        tail.need(intent["enrollment"] == enrollment, "different signed-tail start intent")
    else:
        owner = None
    # Use only retained private files as a lower bound. Cache/index bind mounts
    # stay in their present accounting and mutable output can be truncated.
    remaining = tail.CAP - tail.retained_bytes(checked(launch["source"]))
    return dict(phase=row["phase"] if row else "precharged", owner=owner, enrolled=enrolled,
                enrollment=enrollment, remaining=remaining, floor=row["floor"] if row else 0)


def live(sample):
    owner = sample["owner"]
    if owner and owner["phase"] != "terminal":
        return dict(unit=tail.UNIT, invocation=owner["invocation_id"], pid=int(owner["unit"]["MainPID"]),
                    phase=owner["phase"], guard_plan=owner["guard_plan"], held=owner["actor"], release=owner["release"])
    return None


def apply(native, before, after):
    # The full 49 GiB remains reserved throughout this exact loan. Do not credit
    # an unmeasured resident lower bound from a different namespace layout.
    def identity(sample):
        owner = sample["owner"]
        return dict(sample, owner={k: v for k, v in owner.items() if k != "guard"} if owner else None)

    tail.need(identity(before) == identity(after), "signed-tail invocation changed during census")
    native["signed_tail169_sample"] = after


def checked_reserve(whole, prospective):
    tail.charge(whole, whole["base_169"]["native"]["signed_tail169_sample"], prospective)


def report(whole, bound):
    lane = whole[tail.ACCOUNT]
    owner = lane["owner"]
    if owner is None:
        return None
    tail.need(lane["charged"] and lane["writer_enrolled"] and bound(owner["lease"])["donor"] == tail.DONOR,
              "foreign signed-tail compute lease")
    return dict(phase=owner["phase"], invocation_id=owner["invocation_id"], unit=tail.UNIT,
                held=owner["actor"], lease=owner["lease"], grant=owner["release"], guard_plan=owner["guard_plan"],
                start_intent=owner["start_intent"], guard_floor=lane["observed_floor"],
                remaining_home_and_control=lane["additional_home"], resident_bytes=0)


def sibling_guard(core, whole):
    """Use the exact native sample already charged by the complete roster."""
    lane = whole[tail.ACCOUNT]
    if lane["phase"] not in ("held", "bootstrap", "worker"):
        return None
    owner = lane["owner"]
    plan = core.bound(owner["guard_plan"])
    unit = owner["unit"]["Id"]
    core.need(
        lane["charged"] and lane["writer_enrolled"] and lane["enrollment"]
        and owner["phase"] == lane["phase"] and owner["guard"]
        and unit == plan["unit"] == tail.UNIT
        and owner["unit"]["InvocationID"] == owner["invocation_id"] == plan["invocation_id"]
        and plan["minimum_free_bytes"] == lane["observed_floor"] > 0,
        "different protected signed-tail epoch 169 guard",
    )
    return plan
